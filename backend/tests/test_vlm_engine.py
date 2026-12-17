"""Unit tests for VLM Engine with Strategy Pattern and Fallback mechanism.

Tests:
- Provider abstract interface & instantiation
- Happy path primary provider inference
- Per-slot provider/model selection (VLM_PRIMARY_* / VLM_FALLBACK_*), incl. same-provider
  fallback and rejection of an identical or invalid fallback
- OpenAI request shape for reasoning models (no temperature, optional reasoning_effort)
- Qwen request shape, response validation, token usage and fallback on invalid output
- Automatic failover on primary timeout and error handling on fallback timeout
- Automatic failover on network exception
- Error propagation when both providers fail
- Live API smoke test (optional if GEMINI_API_KEY is configured in .env)

Phase: 1 (Sprint 2 - TASK-1.3)
"""

import asyncio
import json
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace
from typing import Optional
from unittest.mock import AsyncMock

import httpx2
import pytest
from dotenv import dotenv_values
from openai import AsyncOpenAI

from backend.app.core import config
from backend.app.core.config import settings
from backend.app.models.schemas import DishTypeEnum, PortionSizeEnum, VLMMealAnalysis
from backend.app.services.vlm_engine import (
    BaseVLMProvider,
    GeminiProvider,
    OpenAIProvider,
    QwenProvider,
    TokenUsage,
    VLMEngine,
    VLMEngineError,
    VLMInferenceResult,
    _gemini_usage,
    build_default_providers,
)


# ==============================================================================
# Mock Providers for Deterministic Unit Testing
# ==============================================================================


class MockSuccessProvider(BaseVLMProvider):
    """Mock provider that returns a valid VLMMealAnalysis immediately."""

    def __init__(self, provider_name: str = "mock_primary"):
        super().__init__(model_name="mock-model", api_key="mock-key")
        self._provider_name = provider_name
        self.call_count = 0

    @property
    def provider_id(self) -> str:
        return self._provider_name

    async def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        context_notes: Optional[str] = None,
    ) -> VLMMealAnalysis:
        self.call_count += 1
        return VLMMealAnalysis(
            dish_id="pho_bo_tai",
            dish_name="Phở bò tái",
            dish_type=DishTypeEnum.soup_dish,
            detected_portion=PortionSizeEnum.standard,
            confidence=0.95,
            components=[{"name": "thịt bò tái", "estimated_gram": 80}],
            modifiers_detected=["them_trung_tran"],
        )


class MockTimeoutProvider(BaseVLMProvider):
    """Mock provider that simulates an API timeout by sleeping."""

    def __init__(self, delay_seconds: float = 1.0):
        super().__init__(model_name="timeout-model", api_key="mock-key")
        self.delay = delay_seconds
        self.call_count = 0

    @property
    def provider_id(self) -> str:
        return "mock_timeout"

    async def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        context_notes: Optional[str] = None,
    ) -> VLMMealAnalysis:
        self.call_count += 1
        await asyncio.sleep(self.delay)
        return VLMMealAnalysis(
            dish_id="pho_bo_tai",
            dish_name="Phở bò tái",
            dish_type=DishTypeEnum.soup_dish,
            confidence=0.90,
        )


class MockFailingProvider(BaseVLMProvider):
    """Mock provider that raises an exception simulating network/API failure."""

    def __init__(self, error_msg: str = "Simulated API Connection Error"):
        super().__init__(model_name="fail-model", api_key="mock-key")
        self.error_msg = error_msg
        self.call_count = 0

    @property
    def provider_id(self) -> str:
        return "mock_failing"

    async def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        context_notes: Optional[str] = None,
    ) -> VLMMealAnalysis:
        self.call_count += 1
        raise RuntimeError(self.error_msg)


# ==============================================================================
# Unit Test Cases
# ==============================================================================


class TestVLMEngineStrategyAndFallback:
    """Validate engine routing, timeout handling, and fallback behavior."""

    @pytest.mark.asyncio
    async def test_primary_success(self):
        """Primary provider succeeds -> returns primary result without calling fallback."""
        primary = MockSuccessProvider("primary_luna")
        fallback = MockSuccessProvider("fallback_gemini")

        engine = VLMEngine(
            primary_provider=primary,
            fallback_provider=fallback,
            primary_timeout_seconds=2.0,
        )

        result: VLMInferenceResult = await engine.analyze_meal_image(
            image_bytes=b"dummy_bytes",
            mime_type="image/jpeg",
        )

        assert result.provider_used == "primary_luna"
        assert result.is_fallback is False
        assert result.analysis.dish_id == "pho_bo_tai"
        assert result.latency_ms >= 0
        assert primary.call_count == 1
        assert fallback.call_count == 0  # Fallback was NOT touched

    @pytest.mark.asyncio
    async def test_primary_timeout_triggers_fallback(self):
        """Primary times out -> seamlessly triggers fallback provider without crash."""
        primary = MockTimeoutProvider(delay_seconds=0.5)
        fallback = MockSuccessProvider("fallback_gemini")

        # Set timeout to 0.1s so primary quickly times out
        engine = VLMEngine(
            primary_provider=primary,
            fallback_provider=fallback,
            primary_timeout_seconds=0.1,
            fallback_enabled=True,
        )

        result: VLMInferenceResult = await engine.analyze_meal_image(
            image_bytes=b"dummy_bytes",
        )

        assert result.is_fallback is True
        assert result.provider_used == "fallback_gemini"
        assert result.analysis.dish_id == "pho_bo_tai"
        assert primary.call_count == 1
        assert fallback.call_count == 1

    @pytest.mark.asyncio
    async def test_primary_error_triggers_fallback(self):
        """Primary raises exception -> seamlessly triggers fallback provider."""
        primary = MockFailingProvider("500 Internal Server Error")
        fallback = MockSuccessProvider("fallback_gemini")

        engine = VLMEngine(
            primary_provider=primary,
            fallback_provider=fallback,
            primary_timeout_seconds=2.0,
            fallback_enabled=True,
        )

        result = await engine.analyze_meal_image(b"dummy_bytes")

        assert result.is_fallback is True
        assert result.provider_used == "fallback_gemini"
        assert primary.call_count == 1
        assert fallback.call_count == 1

    @pytest.mark.asyncio
    async def test_both_providers_fail_raises_engine_error(self):
        """Both primary and fallback fail -> raises VLMEngineError with descriptive info."""
        primary = MockFailingProvider("Luna Down")
        fallback = MockFailingProvider("Gemini Down")

        engine = VLMEngine(
            primary_provider=primary,
            fallback_provider=fallback,
            primary_timeout_seconds=2.0,
            fallback_enabled=True,
        )

        with pytest.raises(VLMEngineError) as exc_info:
            await engine.analyze_meal_image(b"dummy_bytes")

        assert "All VLM providers failed" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_fallback_disabled_raises_on_primary_failure(self):
        """When fallback is disabled, primary failure immediately raises error."""
        primary = MockFailingProvider("Luna Quota Exceeded")
        fallback = MockSuccessProvider("fallback_gemini")

        engine = VLMEngine(
            primary_provider=primary,
            fallback_provider=fallback,
            primary_timeout_seconds=2.0,
            fallback_enabled=False,  # Fallback turned OFF
        )

        with pytest.raises(VLMEngineError) as exc_info:
            await engine.analyze_meal_image(b"dummy_bytes")

        assert "fallback is disabled" in str(exc_info.value)
        assert fallback.call_count == 0

    @pytest.mark.asyncio
    async def test_fallback_timeout_raises_engine_error(self):
        """Primary fails and fallback hangs -> fallback timeout stops it with VLMEngineError."""
        primary = MockFailingProvider("Luna Down")
        fallback = MockTimeoutProvider(delay_seconds=0.5)

        engine = VLMEngine(
            primary_provider=primary,
            fallback_provider=fallback,
            primary_timeout_seconds=2.0,
            fallback_timeout_seconds=0.1,
            fallback_enabled=True,
        )

        with pytest.raises(VLMEngineError) as exc_info:
            await engine.analyze_meal_image(b"dummy_bytes")

        assert "fallback timed out" in str(exc_info.value)
        assert fallback.call_count == 1


class TestProviderSelection:
    """Each slot gets its provider and model from VLM_PRIMARY_* / VLM_FALLBACK_*."""

    @pytest.mark.parametrize("use_template", [False, True], ids=["defaults", "env-example"])
    def test_luna_first_settings(self, monkeypatch, use_template):
        template = dotenv_values(config.ROOT_DIR / ".env.example")
        for name in (
            "VLM_PRIMARY_PROVIDER",
            "VLM_PRIMARY_MODEL",
            "VLM_PRIMARY_TIMEOUT_SECONDS",
            "VLM_FALLBACK_ENABLED",
            "VLM_FALLBACK_PROVIDER",
            "VLM_FALLBACK_MODEL",
            "VLM_FALLBACK_TIMEOUT_SECONDS",
            "OPENAI_REASONING_EFFORT",
        ):
            monkeypatch.delenv(name, raising=False)
            if use_template:
                monkeypatch.setenv(name, template[name])
        monkeypatch.setattr("dotenv.load_dotenv", lambda *_: False)

        resolved = run_path(config.__file__)["settings"]
        primary_timeout = float(template["VLM_PRIMARY_TIMEOUT_SECONDS"]) if use_template else 20.0
        fallback_timeout = float(template["VLM_FALLBACK_TIMEOUT_SECONDS"]) if use_template else 20.0

        assert resolved.VLM_PRIMARY_PROVIDER == "openai"
        assert resolved.VLM_PRIMARY_MODEL == "gpt-6-luna"
        assert resolved.VLM_PRIMARY_TIMEOUT_SECONDS == primary_timeout
        assert resolved.VLM_FALLBACK_ENABLED is True
        assert resolved.VLM_FALLBACK_PROVIDER == "qwen"
        assert resolved.VLM_FALLBACK_MODEL == "qwen3.8-flash"
        assert resolved.VLM_FALLBACK_TIMEOUT_SECONDS == fallback_timeout
        assert resolved.OPENAI_REASONING_EFFORT == ""

    def test_luna_primary_gemini_fallback(self):
        primary, fallback = build_default_providers(
            "openai", "gpt-6-luna", "gemini", "gemini-3.8-flash", fallback_enabled=True
        )
        assert isinstance(primary, OpenAIProvider)
        assert primary.model_name == "gpt-6-luna"
        assert isinstance(fallback, GeminiProvider)
        assert fallback.model_name == "gemini-3.8-flash"

    def test_swapped_order(self):
        primary, fallback = build_default_providers(
            "gemini", "gemini-3.8-flash", "openai", "gpt-6-luna", fallback_enabled=True
        )
        assert isinstance(primary, GeminiProvider)
        assert isinstance(fallback, OpenAIProvider)

    def test_same_provider_different_models_allowed(self):
        primary, fallback = build_default_providers(
            "openai", "gpt-6-luna", "openai", "gpt-5-nano", fallback_enabled=True
        )
        assert primary.provider_id == "openai:gpt-6-luna"
        assert fallback.provider_id == "openai:gpt-5-nano"

    def test_identical_fallback_rejected_when_enabled(self):
        with pytest.raises(ValueError, match="same as the primary"):
            build_default_providers(
                "openai", "gpt-6-luna", "openai", "gpt-6-luna", fallback_enabled=True
            )

    def test_identical_fallback_allowed_when_disabled(self):
        primary, fallback = build_default_providers(
            "openai", "gpt-6-luna", "openai", "gpt-6-luna", fallback_enabled=False
        )
        assert primary.provider_id == fallback.provider_id

    def test_unknown_provider_rejected(self):
        with pytest.raises(ValueError, match="VLM_FALLBACK_PROVIDER"):
            build_default_providers(
                "openai", "gpt-6-luna", "claude", "some-model", fallback_enabled=True
            )

    def test_empty_model_rejected(self):
        with pytest.raises(ValueError, match="VLM_PRIMARY_MODEL"):
            build_default_providers(
                "openai", "", "gemini", "gemini-3.8-flash", fallback_enabled=True
            )


class _FakeCompletions:
    """Records the kwargs passed to chat.completions.parse."""

    def __init__(self):
        self.kwargs: dict = {}

    async def parse(self, **kwargs):
        self.kwargs = kwargs
        analysis = VLMMealAnalysis(
            dish_id="pho_bo_tai",
            dish_name="Phở bò tái",
            dish_type=DishTypeEnum.soup_dish,
            confidence=0.9,
        )
        message = type("Msg", (), {"parsed": analysis})()
        choice = type("Choice", (), {"message": message})()
        return type("Completion", (), {"choices": [choice]})()


class _FakeOpenAIClient:
    def __init__(self):
        self.completions = _FakeCompletions()
        self.chat = type("Chat", (), {"completions": self.completions})()


class TestOpenAIProviderRequest:
    """The OpenAI request must work with newer reasoning models such as GPT-6 Luna."""

    def _provider(self, reasoning_effort: str) -> tuple[OpenAIProvider, _FakeOpenAIClient]:
        provider = OpenAIProvider(
            api_key="test-key", model_name="gpt-6-luna", reasoning_effort=reasoning_effort
        )
        fake = _FakeOpenAIClient()
        provider._client = fake
        return provider, fake

    @pytest.mark.asyncio
    async def test_no_temperature_and_no_effort_by_default(self):
        provider, fake = self._provider(reasoning_effort="")
        analysis = await provider.analyze_image(b"img", mime_type="image/webp")

        assert analysis.dish_id == "pho_bo_tai"
        assert fake.completions.kwargs["model"] == "gpt-6-luna"
        assert fake.completions.kwargs["response_format"] is VLMMealAnalysis
        assert "temperature" not in fake.completions.kwargs
        assert "reasoning_effort" not in fake.completions.kwargs

    @pytest.mark.asyncio
    async def test_reasoning_effort_sent_when_configured(self):
        provider, fake = self._provider(reasoning_effort="minimal")
        await provider.analyze_image(b"img")

        assert fake.completions.kwargs["reasoning_effort"] == "minimal"


@pytest.mark.asyncio
async def test_qwen_request_and_usage(monkeypatch):
    base_url = "https://workspace.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1"
    monkeypatch.setattr(settings, "DASHSCOPE_BASE_URL", base_url)
    monkeypatch.setattr(settings, "DASHSCOPE_API_KEY", "test-dashscope-key")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test-openai-key")

    def respond(request: httpx2.Request) -> httpx2.Response:
        assert str(request.url) == f"{base_url}/chat/completions"
        assert request.headers["Authorization"] == "Bearer test-dashscope-key"
        payload = json.loads(request.content)
        assert payload["model"] == "qwen3.8-flash"
        assert payload["response_format"] == {"type": "json_object"}
        assert payload["enable_thinking"] is False
        assert "reasoning_effort" not in payload
        system, user = payload["messages"]
        assert system["role"] == "system"
        assert user["role"] == "user"
        image, prompt = user["content"]
        assert image == {
            "type": "image_url",
            "image_url": {"url": "data:image/webp;base64,aW1n"},
        }
        assert "Không phải bún bò" in prompt["text"]
        schema = json.loads(prompt["text"].split("JSON Schema:\n", 1)[1])
        assert schema == VLMMealAnalysis.model_json_schema()

        analysis = VLMMealAnalysis(
            dish_id="pho_bo_tai",
            dish_name="Phở bò tái",
            dish_type=DishTypeEnum.soup_dish,
            confidence=0.9,
        )
        return httpx2.Response(200, json={
            "id": "test-completion",
            "object": "chat.completion",
            "created": 0,
            "model": "qwen3.8-flash",
            "choices": [{
                "index": 0,
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": analysis.model_dump_json()},
            }],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120},
        })

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(respond)) as http_client:
        def qwen_client(**kwargs):
            assert kwargs["max_retries"] == 0
            return AsyncOpenAI(http_client=http_client, **kwargs)

        monkeypatch.setattr("openai.AsyncOpenAI", qwen_client)
        provider = QwenProvider(model_name="qwen3.8-flash")
        analysis, usage = await provider.analyze_image_with_usage(
            b"img", "image/webp", "Không phải bún bò"
        )

    assert analysis.dish_id == "pho_bo_tai"
    assert usage == TokenUsage(input_tokens=100, output_tokens=20)


@pytest.mark.asyncio
@pytest.mark.parametrize("content", [None, "not JSON", "{}"])
async def test_qwen_invalid_output_falls_back_to_openai(monkeypatch, content):
    monkeypatch.setattr(settings, "DASHSCOPE_BASE_URL", "https://qwen.example/compatible-mode/v1")
    monkeypatch.setattr(settings, "DASHSCOPE_API_KEY", "test-qwen-key")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test-openai-key")
    primary, fallback = build_default_providers(
        "qwen", "qwen3.8-flash", "openai", "gpt-6-luna", fallback_enabled=True
    )
    assert isinstance(primary, QwenProvider)
    assert isinstance(fallback, OpenAIProvider)
    choice = SimpleNamespace(finish_reason="stop", message=SimpleNamespace(content=content))
    create = AsyncMock(return_value=SimpleNamespace(choices=[choice]))
    primary._client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    fallback._client = _FakeOpenAIClient()
    engine = VLMEngine(primary_provider=primary, fallback_provider=fallback, fallback_enabled=True)

    result = await engine.analyze_meal_image(b"img")

    create.assert_awaited_once()
    assert result.is_fallback
    assert result.provider_used == "openai:gpt-6-luna"
    assert result.analysis.dish_id == "pho_bo_tai"


class TestLiveGeminiProvider:
    """Live smoke test with real Gemini API if GEMINI_API_KEY is configured in .env."""

    @pytest.mark.live
    @pytest.mark.asyncio
    async def test_live_gemini_inference_if_key_present(self):
        api_key = settings.GEMINI_API_KEY
        if not api_key or api_key.startswith("your_") or len(api_key) < 15:
            pytest.skip("No valid GEMINI_API_KEY configured in .env, skipping live smoke test.")

        # Test with an actual image from evaluation benchmark
        sample_img = Path("evaluation/dataset/images/com_tam_suon_01.jpg")
        if not sample_img.exists():
            pytest.skip("Sample image not found on disk.")

        # Use the Gemini model configured in whichever slot uses Gemini.
        if settings.VLM_PRIMARY_PROVIDER == "gemini":
            model = settings.VLM_PRIMARY_MODEL
        elif settings.VLM_FALLBACK_PROVIDER == "gemini":
            model = settings.VLM_FALLBACK_MODEL
        else:
            pytest.skip("No slot is configured to use Gemini, skipping live smoke test.")

        image_bytes = sample_img.read_bytes()
        provider = GeminiProvider(model_name=model, api_key=api_key)

        try:
            analysis = await provider.analyze_image(
                image_bytes=image_bytes,
                mime_type="image/jpeg",
            )
        except Exception as e:
            err_str = str(e)
            if "getaddrinfo failed" in err_str or "ConnectError" in type(e).__name__ or "ClientError" in type(e).__name__:
                pytest.skip(f"Live network call unavailable or restricted ({e}), skipping live test.")
            raise

        assert isinstance(analysis, VLMMealAnalysis)
        assert analysis.dish_id is not None
        assert 0.0 <= analysis.confidence <= 1.0
        assert len(analysis.components) > 0
        print(f"\n[LIVE TEST] Gemini recognized: {analysis.dish_name} ({analysis.dish_id}) with confidence {analysis.confidence}")



# ==============================================================================
# Token usage (ADR 0008)
# ==============================================================================


class _UsageProvider(MockSuccessProvider):
    """Mock provider that also reports token usage."""

    async def analyze_image_with_usage(self, image_bytes, mime_type="image/jpeg", context_notes=None):
        analysis = await self.analyze_image(image_bytes, mime_type, context_notes)
        return analysis, TokenUsage(input_tokens=5000, output_tokens=400)


class TestTokenUsage:
    @pytest.mark.asyncio
    async def test_usage_reported_by_primary(self):
        engine = VLMEngine(primary_provider=_UsageProvider("p"), fallback_provider=MockSuccessProvider("f"))
        result = await engine.analyze_meal_image(b"img")
        assert result.usage == TokenUsage(input_tokens=5000, output_tokens=400)

    @pytest.mark.asyncio
    async def test_usage_none_for_providers_without_it(self):
        engine = VLMEngine(primary_provider=MockSuccessProvider("p"), fallback_provider=MockSuccessProvider("f"))
        assert (await engine.analyze_meal_image(b"img")).usage is None

    @pytest.mark.asyncio
    async def test_usage_comes_from_fallback_after_primary_fails(self):
        engine = VLMEngine(
            primary_provider=MockFailingProvider(),
            fallback_provider=_UsageProvider("f"),
            fallback_enabled=True,
        )
        result = await engine.analyze_meal_image(b"img")
        assert result.is_fallback and result.usage.input_tokens == 5000

    @pytest.mark.asyncio
    async def test_openai_reads_completion_usage(self):
        provider = OpenAIProvider(api_key="test-key", model_name="gpt-6-luna", reasoning_effort="")
        fake = _FakeOpenAIClient()
        original = fake.completions.parse

        async def parse_with_usage(**kwargs):
            completion = await original(**kwargs)
            completion.usage = type("U", (), {"prompt_tokens": 1234, "completion_tokens": 56})()
            return completion

        fake.completions.parse = parse_with_usage
        provider._client = fake
        _, usage = await provider.analyze_image_with_usage(b"img")
        assert usage == TokenUsage(input_tokens=1234, output_tokens=56)

    def test_gemini_usage_counts_thinking_as_output(self):
        meta = type("M", (), {"prompt_token_count": 900, "candidates_token_count": 100,
                              "thoughts_token_count": 50})()
        assert _gemini_usage(type("R", (), {"usage_metadata": meta})()) == TokenUsage(
            input_tokens=900, output_tokens=150
        )
        assert _gemini_usage(object()) is None
