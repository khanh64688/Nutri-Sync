"""VLM Engine implementing Strategy Pattern with Fallback Resilience.

Providers:
- QwenProvider: Alibaba Cloud Model Studio through its OpenAI-compatible endpoint.
- OpenAIProvider: openai SDK with Structured Outputs.
- GeminiProvider: google-genai SDK with native Structured Output.
- VLMEngine: Coordinator with timeout management and automatic fallback.

Each slot (primary / fallback) is configured independently in settings:
VLM_{PRIMARY,FALLBACK}_PROVIDER, VLM_{PRIMARY,FALLBACK}_MODEL and
VLM_{PRIMARY,FALLBACK}_TIMEOUT_SECONDS. Defaults: Qwen3.8 Flash -> GPT-6 Luna.
Both slots may use the same provider with different models.

Author: NutriSync Team (UET-VNU)
Phase: 1 (Sprint 2 - TASK-1.3)
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import time
from abc import ABC, abstractmethod
from typing import Optional

from pydantic import BaseModel, ValidationError

from backend.app.core.config import settings
from backend.app.core.prompts import get_system_prompt, get_user_prompt
from backend.app.models.schemas import VLMMealAnalysis

logger = logging.getLogger("nutrisync.vlm_engine")


def _image_data_uri(image_bytes: bytes, mime_type: str) -> str:
    encoded = base64.b64encode(image_bytes).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


class VLMEngineError(Exception):
    """Raised when VLM inference fails across all configured providers."""

    pass


class TokenUsage(BaseModel):
    """Token counts reported by a provider for one call (None when not reported)."""

    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None


class VLMInferenceResult(BaseModel):
    """Container for VLM analysis result along with performance metrics."""

    analysis: VLMMealAnalysis
    provider_used: str
    latency_ms: float
    is_fallback: bool = False
    # Usage of the call that produced `analysis` only (a timed-out primary is not counted).
    usage: Optional[TokenUsage] = None


# ==============================================================================
# Strategy Pattern: Base Provider Interface
# ==============================================================================


class BaseVLMProvider(ABC):
    """Abstract Base Class for Vision-Language Model providers."""

    def __init__(self, model_name: str, api_key: str):
        self.model_name = model_name
        self.api_key = api_key

    @property
    @abstractmethod
    def provider_id(self) -> str:
        """Return unique identifier for this provider (e.g. 'gemini', 'openai')."""
        pass

    @abstractmethod
    async def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        context_notes: Optional[str] = None,
    ) -> VLMMealAnalysis:
        """Analyze food image and return structured VLMMealAnalysis.

        Args:
            image_bytes: Raw binary bytes of the food image.
            mime_type: MIME type of the image ('image/jpeg', 'image/png', 'image/webp').
            context_notes: Optional human context notes to guide the model.

        Returns:
            VLMMealAnalysis object conforming to data contract.
        """
        pass

    async def analyze_image_with_usage(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        context_notes: Optional[str] = None,
    ) -> tuple[VLMMealAnalysis, Optional[TokenUsage]]:
        """Like analyze_image, plus token usage. Default: usage not reported (None)."""
        analysis = await self.analyze_image(
            image_bytes=image_bytes, mime_type=mime_type, context_notes=context_notes
        )
        return analysis, None


# ==============================================================================
# Provider: Google Gemini (google-genai SDK)
# ==============================================================================


class GeminiProvider(BaseVLMProvider):
    """Google Gemini VLM Provider using the modern google-genai SDK."""

    def __init__(
        self,
        model_name: str,
        api_key: Optional[str] = None,
    ):
        key = api_key or settings.GEMINI_API_KEY
        super().__init__(model_name=model_name, api_key=key)

        self._client = None
        if self.api_key:
            from google import genai

            self._client = genai.Client(api_key=self.api_key)

    @property
    def provider_id(self) -> str:
        return f"gemini:{self.model_name}"

    async def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        context_notes: Optional[str] = None,
    ) -> VLMMealAnalysis:
        """Call Gemini API with Structured Output."""
        analysis, _ = await self.analyze_image_with_usage(image_bytes, mime_type, context_notes)
        return analysis

    async def analyze_image_with_usage(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        context_notes: Optional[str] = None,
    ) -> tuple[VLMMealAnalysis, Optional[TokenUsage]]:
        """Call Gemini API with Structured Output and return its token usage."""
        if not self.api_key or not self._client:
            raise VLMEngineError("Gemini API key is not configured.")

        from google.genai import types

        system_instruction = get_system_prompt()
        user_prompt = get_user_prompt(context_notes=context_notes)

        # Build inline image part
        image_part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)

        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=VLMMealAnalysis,
            temperature=0.2,
        )

        try:
            # Asynchronous call to Gemini API
            response = await self._client.aio.models.generate_content(
                model=self.model_name,
                contents=[image_part, user_prompt],
                config=config,
            )

            usage = _gemini_usage(response)

            # Extract structured response
            if hasattr(response, "parsed") and response.parsed:
                if isinstance(response.parsed, VLMMealAnalysis):
                    return response.parsed, usage
                return VLMMealAnalysis.model_validate(response.parsed), usage

            if response.text:
                return VLMMealAnalysis.model_validate_json(response.text), usage

            raise VLMEngineError("Gemini returned empty response.")

        except Exception as e:
            logger.error("Gemini VLM inference failed: %s", str(e), exc_info=True)
            raise


# ==============================================================================
# Provider: OpenAI (openai SDK)
# ==============================================================================


class OpenAIProvider(BaseVLMProvider):
    """OpenAI Vision Provider (e.g. gpt-6-luna)."""

    def __init__(
        self,
        model_name: str,
        api_key: Optional[str] = None,
        reasoning_effort: Optional[str] = None,
    ):
        key = api_key or settings.OPENAI_API_KEY
        super().__init__(model_name=model_name, api_key=key)
        self.reasoning_effort = (
            reasoning_effort
            if reasoning_effort is not None
            else settings.OPENAI_REASONING_EFFORT
        )

        self._client = None
        if self.api_key:
            from openai import AsyncOpenAI

            self._client = AsyncOpenAI(api_key=self.api_key)

    @property
    def provider_id(self) -> str:
        return f"openai:{self.model_name}"

    async def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        context_notes: Optional[str] = None,
    ) -> VLMMealAnalysis:
        """Call OpenAI Chat Completions API with Structured Outputs."""
        analysis, _ = await self.analyze_image_with_usage(image_bytes, mime_type, context_notes)
        return analysis

    async def analyze_image_with_usage(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        context_notes: Optional[str] = None,
    ) -> tuple[VLMMealAnalysis, Optional[TokenUsage]]:
        """Call OpenAI with Structured Outputs and return its token usage."""
        if not self.api_key or not self._client:
            raise VLMEngineError("OpenAI API key is not configured.")

        data_uri = _image_data_uri(image_bytes, mime_type)

        system_instruction = get_system_prompt()
        user_prompt = get_user_prompt(context_notes=context_notes)

        messages = [
            {"role": "system", "content": system_instruction},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": user_prompt},
                    {"type": "image_url", "image_url": {"url": data_uri, "detail": "high"}},
                ],
            },
        ]

        # No `temperature`: newer OpenAI reasoning models (GPT-5+/GPT-6 family)
        # reject any non-default value. Reasoning effort is sent only if configured.
        extra_params: dict = {}
        if self.reasoning_effort:
            extra_params["reasoning_effort"] = self.reasoning_effort

        try:
            # Using OpenAI Structured Outputs parse (GA path, not `beta`)
            completion = await self._client.chat.completions.parse(
                model=self.model_name,
                messages=messages,
                response_format=VLMMealAnalysis,
                **extra_params,
            )

            parsed = completion.choices[0].message.parsed
            if not parsed:
                raise VLMEngineError("OpenAI returned no parsed output.")
            return parsed, _openai_usage(completion)

        except Exception as e:
            logger.error("OpenAI VLM inference failed: %s", str(e), exc_info=True)
            raise


# ==============================================================================
# Provider: Alibaba Cloud Model Studio (OpenAI-compatible SDK)
# ==============================================================================


class QwenProvider(BaseVLMProvider):
    """Qwen vision provider using Model Studio Chat Completions."""

    _output_schema = json.dumps(
        VLMMealAnalysis.model_json_schema(), ensure_ascii=False, separators=(",", ":")
    )

    def __init__(self, model_name: str, api_key: Optional[str] = None):
        super().__init__(model_name=model_name, api_key=api_key or settings.DASHSCOPE_API_KEY)
        self._client = None
        if self.api_key and settings.DASHSCOPE_BASE_URL:
            from openai import AsyncOpenAI

            self._client = AsyncOpenAI(
                api_key=self.api_key, base_url=settings.DASHSCOPE_BASE_URL, max_retries=0
            )

    @property
    def provider_id(self) -> str:
        return f"qwen:{self.model_name}"

    async def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        context_notes: Optional[str] = None,
    ) -> VLMMealAnalysis:
        analysis, _ = await self.analyze_image_with_usage(image_bytes, mime_type, context_notes)
        return analysis

    async def analyze_image_with_usage(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        context_notes: Optional[str] = None,
    ) -> tuple[VLMMealAnalysis, Optional[TokenUsage]]:
        """Request JSON for an image and validate it against the meal analysis contract."""
        if not self.api_key:
            raise VLMEngineError("DASHSCOPE_API_KEY is not configured.")
        if self._client is None:
            raise VLMEngineError("DASHSCOPE_BASE_URL is not configured.")

        from openai import APIError

        user_prompt = get_user_prompt(context_notes=context_notes)
        data_uri = _image_data_uri(image_bytes, mime_type)
        # Model Studio supports JSON object mode for images. Include the schema in the prompt.
        messages = [
            {"role": "system", "content": get_system_prompt()},
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": data_uri}},
                    {"type": "text", "text": f"{user_prompt}\n\nJSON Schema:\n{self._output_schema}"},
                ],
            },
        ]
        try:
            completion = await self._client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                response_format={"type": "json_object"},
                extra_body={"enable_thinking": False},
            )
        except APIError as exc:
            raise VLMEngineError(f"Qwen request failed ({type(exc).__name__}).") from None

        if not completion.choices:
            raise VLMEngineError("Qwen returned empty output.")
        choice = completion.choices[0]
        if choice.finish_reason in {"length", "content_filter"}:
            raise VLMEngineError(f"Qwen returned incomplete output ({choice.finish_reason}).")
        content = choice.message.content
        if not content:
            raise VLMEngineError("Qwen returned empty output.")
        try:
            analysis = VLMMealAnalysis.model_validate_json(content)
        except ValidationError:
            raise VLMEngineError("Qwen returned invalid meal analysis JSON.") from None
        return analysis, _openai_usage(completion)


def _openai_usage(completion: object) -> Optional[TokenUsage]:
    """Read token counts from an OpenAI-compatible completion (None if absent)."""
    usage = getattr(completion, "usage", None)
    if usage is None:
        return None
    return TokenUsage(
        input_tokens=getattr(usage, "prompt_tokens", None),
        output_tokens=getattr(usage, "completion_tokens", None),
    )


def _gemini_usage(response: object) -> Optional[TokenUsage]:
    """Read token counts from a Gemini response; thinking tokens are billed as output."""
    meta = getattr(response, "usage_metadata", None)
    if meta is None:
        return None
    candidates = getattr(meta, "candidates_token_count", None)
    thoughts = getattr(meta, "thoughts_token_count", None)
    output = None if candidates is None and thoughts is None else (candidates or 0) + (thoughts or 0)
    return TokenUsage(
        input_tokens=getattr(meta, "prompt_token_count", None),
        output_tokens=output,
    )


# ==============================================================================
# VLMEngine Coordinator
# ==============================================================================


_PROVIDER_FACTORIES: dict[str, type[BaseVLMProvider]] = {
    "qwen": QwenProvider,
    "openai": OpenAIProvider,
    "gemini": GeminiProvider,
}


def build_provider(provider: str, model: str, slot: str = "slot") -> BaseVLMProvider:
    """Create one provider instance for a slot ('primary' or 'fallback')."""
    name = (provider or "").strip().lower()
    model = (model or "").strip()
    if name not in _PROVIDER_FACTORIES:
        raise ValueError(
            f"Unknown VLM_{slot.upper()}_PROVIDER '{provider}'. "
            f"Expected one of: {', '.join(_PROVIDER_FACTORIES)}."
        )
    if not model:
        raise ValueError(f"VLM_{slot.upper()}_MODEL must not be empty.")
    return _PROVIDER_FACTORIES[name](model_name=model)


def build_default_providers(
    primary_provider: Optional[str] = None,
    primary_model: Optional[str] = None,
    fallback_provider: Optional[str] = None,
    fallback_model: Optional[str] = None,
    fallback_enabled: Optional[bool] = None,
) -> tuple[BaseVLMProvider, BaseVLMProvider]:
    """Build (primary, fallback) providers from the VLM_PRIMARY_* / VLM_FALLBACK_* settings.

    Any argument left as None is read from settings. When fallback is enabled, the
    fallback must differ from the primary (a different provider or a different model).
    """
    p_name = primary_provider if primary_provider is not None else settings.VLM_PRIMARY_PROVIDER
    p_model = primary_model if primary_model is not None else settings.VLM_PRIMARY_MODEL
    f_name = fallback_provider if fallback_provider is not None else settings.VLM_FALLBACK_PROVIDER
    f_model = fallback_model if fallback_model is not None else settings.VLM_FALLBACK_MODEL
    enabled = fallback_enabled if fallback_enabled is not None else settings.VLM_FALLBACK_ENABLED

    primary = build_provider(p_name, p_model, slot="primary")
    fallback = build_provider(f_name, f_model, slot="fallback")

    if enabled and (primary.provider_id == fallback.provider_id):
        raise ValueError(
            f"Fallback is the same as the primary ({primary.provider_id}). "
            "Set VLM_FALLBACK_PROVIDER / VLM_FALLBACK_MODEL to a different model, "
            "or set VLM_FALLBACK_ENABLED=false."
        )
    return primary, fallback


class VLMEngine:
    """Coordinator that routes image analysis through primary provider with fallback.

    Each call has its own timeout: the primary call is limited by
    VLM_PRIMARY_TIMEOUT_SECONDS (default 3.5s); the fallback call, which starts only
    after the primary fails, is limited by VLM_FALLBACK_TIMEOUT_SECONDS (default 4.0s).
    Worst-case total = both timeouts added.
    """

    def __init__(
        self,
        primary_provider: Optional[BaseVLMProvider] = None,
        fallback_provider: Optional[BaseVLMProvider] = None,
        primary_timeout_seconds: Optional[float] = None,
        fallback_enabled: Optional[bool] = None,
        fallback_timeout_seconds: Optional[float] = None,
    ):
        self.fallback_enabled = (
            fallback_enabled if fallback_enabled is not None else settings.VLM_FALLBACK_ENABLED
        )
        if primary_provider is None or fallback_provider is None:
            default_primary, default_fallback = build_default_providers(
                fallback_enabled=self.fallback_enabled
            )
            primary_provider = primary_provider or default_primary
            fallback_provider = fallback_provider or default_fallback
        self.primary = primary_provider
        self.fallback = fallback_provider
        self.primary_timeout_seconds = (
            primary_timeout_seconds
            if primary_timeout_seconds is not None
            else settings.VLM_PRIMARY_TIMEOUT_SECONDS
        )
        self.fallback_timeout_seconds = (
            fallback_timeout_seconds
            if fallback_timeout_seconds is not None
            else settings.VLM_FALLBACK_TIMEOUT_SECONDS
        )

    async def analyze_meal_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        context_notes: Optional[str] = None,
    ) -> VLMInferenceResult:
        """Perform robust VLM analysis on the provided image.

        1. Calls primary provider (default: Qwen3.8 Flash) with timeout.
        2. On timeout or exception, fails over to the fallback provider
           (default: OpenAI GPT-6 Luna), which has its own timeout.
        3. Returns parsed VLMMealAnalysis and inference telemetry.
        """
        start_time = time.perf_counter()
        primary_error: Optional[Exception] = None

        # ----------------------------------------------------------------------
        # Step 1: Attempt Primary Provider
        # ----------------------------------------------------------------------
        try:
            logger.info(
                "Calling primary VLM provider: %s (timeout=%.1fs)...",
                self.primary.provider_id,
                self.primary_timeout_seconds,
            )
            analysis, usage = await asyncio.wait_for(
                self.primary.analyze_image_with_usage(
                    image_bytes=image_bytes,
                    mime_type=mime_type,
                    context_notes=context_notes,
                ),
                timeout=self.primary_timeout_seconds,
            )
            latency_ms = round((time.perf_counter() - start_time) * 1000, 1)
            logger.info(
                "Primary VLM succeeded in %.1fms: %s (confidence=%.2f)",
                latency_ms,
                analysis.dish_name,
                analysis.confidence,
            )
            return VLMInferenceResult(
                analysis=analysis,
                provider_used=self.primary.provider_id,
                latency_ms=latency_ms,
                is_fallback=False,
                usage=usage,
            )

        except asyncio.TimeoutError as te:
            primary_error = te
            logger.warning(
                "Primary VLM provider timed out after %.1fs.",
                self.primary_timeout_seconds,
            )
        except Exception as exc:
            primary_error = exc
            logger.warning(
                "Primary VLM provider encountered error: %s",
                str(exc),
            )

        # ----------------------------------------------------------------------
        # Step 2: Attempt Fallback Provider if enabled
        # ----------------------------------------------------------------------
        if not self.fallback_enabled:
            raise VLMEngineError(
                f"Primary provider failed and fallback is disabled: {primary_error}"
            ) from primary_error

        if not self.fallback.api_key:
            logger.warning(
                "Fallback provider %s requested but its API key is not set.",
                self.fallback.provider_id,
            )
            raise VLMEngineError(
                f"Primary provider failed ({primary_error}) and fallback provider has no API key."
            ) from primary_error

        fallback_start = time.perf_counter()
        logger.info(
            "Triggering fallback VLM provider: %s (timeout=%.1fs)...",
            self.fallback.provider_id,
            self.fallback_timeout_seconds,
        )

        try:
            analysis, usage = await asyncio.wait_for(
                self.fallback.analyze_image_with_usage(
                    image_bytes=image_bytes,
                    mime_type=mime_type,
                    context_notes=context_notes,
                ),
                timeout=self.fallback_timeout_seconds,
            )
            total_latency_ms = round((time.perf_counter() - start_time) * 1000, 1)
            logger.info(
                "Fallback VLM succeeded in %.1fms: %s",
                round((time.perf_counter() - fallback_start) * 1000, 1),
                analysis.dish_name,
            )
            return VLMInferenceResult(
                analysis=analysis,
                provider_used=self.fallback.provider_id,
                latency_ms=total_latency_ms,
                is_fallback=True,
                usage=usage,
            )

        except Exception as fb_exc:
            if isinstance(fb_exc, asyncio.TimeoutError):
                fb_exc = TimeoutError(
                    f"fallback timed out after {self.fallback_timeout_seconds:.1f}s"
                )
            logger.error(
                "Both primary and fallback VLM providers failed! Primary: %s | Fallback: %s",
                str(primary_error),
                str(fb_exc),
            )
            raise VLMEngineError(
                f"All VLM providers failed. Primary: {primary_error} | Fallback: {fb_exc}"
            ) from fb_exc


# Global singleton engine instance
vlm_engine = VLMEngine()
