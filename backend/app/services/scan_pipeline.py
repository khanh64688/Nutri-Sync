"""Route prepared meal photos to Jev or the VLM engine."""

from __future__ import annotations

import logging
import time

from backend.app.core.config import settings
from backend.app.data.catalogue import load_catalogue, valid_toppings
from backend.app.models.schemas import (
    RecognitionResult, ScanOutcome, ScanStage, ScanTelemetry,
)
from backend.app.services.jev_service import OTHER_DISH, JevService, JevServiceError
from backend.app.services.vlm_engine import VLMEngine, VLMEngineError, vlm_engine

logger = logging.getLogger(__name__)


class ScanPipelineError(Exception):
    """Recognition failed after the scan reached the VLM engine."""

    def __init__(self, telemetry: ScanTelemetry):
        super().__init__("Không thể nhận dạng món ăn. Vui lòng thử lại.")
        self.telemetry = telemetry


class ScanPipeline:
    """Recognize one image before the nutrition resolver or user confirmation."""

    def __init__(
        self, *, jev: JevService | None = None, engine: VLMEngine | None = None,
        catalogue: dict[str, dict] | None = None, jev_enabled: bool | None = None,
    ):
        self._catalogue = catalogue if catalogue is not None else load_catalogue()
        self._jev = jev if jev is not None else JevService(self._catalogue)
        self._vlm = engine if engine is not None else vlm_engine
        self._jev_enabled = settings.JEV_ENABLED if jev_enabled is None else jev_enabled

    async def scan(
        self, image_bytes: bytes, mime_type: str, force_use_photo: bool = False,
    ) -> ScanOutcome:
        start = time.perf_counter()
        telemetry = ScanTelemetry(reason="vlm_only", latency_ms=0, stages=[])
        if not self._jev_enabled:
            return await self._scan_vlm(image_bytes, mime_type, start, telemetry)

        try:
            check = await self._jev.check_photo_and_dish(image_bytes, mime_type)
        except (JevServiceError, TimeoutError):
            telemetry.reason = "jev_photo_error"
            telemetry.stages.append(ScanStage(name="jev_photo", latency_ms=_elapsed_ms(start), ok=False))
            return await self._scan_vlm(image_bytes, mime_type, start, telemetry)

        telemetry.photo = check.photo
        telemetry.jev_dish_id = check.dish_id
        telemetry.jev_dish_score = check.dish_score
        telemetry.stages.append(ScanStage(
            name="jev_photo", latency_ms=check.latency_ms, ok=True,
            model=check.model, usage=check.usage,
        ))
        if not force_use_photo and (not check.photo.is_food or not check.photo.is_usable):
            telemetry.reason = "photo_retake"
            telemetry.latency_ms = _elapsed_ms(start)
            return ScanOutcome(status="needs_retake", telemetry=telemetry, note="Vui lòng chụp lại ảnh món ăn.")
        if check.dish_id == OTHER_DISH or check.dish_id not in self._catalogue:
            telemetry.reason = "jev_other"
            return await self._scan_vlm(image_bytes, mime_type, start, telemetry)
        if not check.is_dish_confident:
            telemetry.reason = "jev_low_score"
            return await self._scan_vlm(image_bytes, mime_type, start, telemetry)

        details_start = time.perf_counter()
        try:
            details = await self._jev.portion_and_toppings(image_bytes, mime_type, check.dish_id)
        except (JevServiceError, TimeoutError):
            telemetry.reason = "jev_details_error"
            telemetry.stages.append(ScanStage(
                name="jev_details", latency_ms=_elapsed_ms(details_start), ok=False,
            ))
            return await self._scan_vlm(image_bytes, mime_type, start, telemetry)
        telemetry.stages.append(ScanStage(
            name="jev_details", latency_ms=details.latency_ms, ok=True,
            model=details.model, usage=details.usage,
        ))
        telemetry.reason = "jev_confident"
        recognition = RecognitionResult(
            source="jev", dish_id=check.dish_id, portion=details.portion,
            topping_ids=valid_toppings(check.dish_id, details.topping_ids, self._catalogue),
            confidence=check.dish_score, alternatives=check.alternatives,
        )
        telemetry.latency_ms = _elapsed_ms(start)
        return ScanOutcome(status="recognized", recognition=recognition, telemetry=telemetry)

    async def rescan_after_reject(
        self, image_bytes: bytes, mime_type: str, rejected_dish_id: str,
    ) -> ScanOutcome:
        dish = self._catalogue.get(rejected_dish_id)
        if dish is None:
            raise ValueError("Rejected dish must be in the catalogue.")
        context = f"Người dùng xác nhận đây KHÔNG phải món {dish['dish_name']} ({rejected_dish_id})."
        telemetry = ScanTelemetry(reason="user_rejected", latency_ms=0, stages=[])
        return await self._scan_vlm(
            image_bytes, mime_type, time.perf_counter(), telemetry,
            context_notes=context, rejected_dish_id=rejected_dish_id,
        )

    async def _scan_vlm(
        self, image_bytes: bytes, mime_type: str, start: float, telemetry: ScanTelemetry,
        *, context_notes: str | None = None, rejected_dish_id: str | None = None,
    ) -> ScanOutcome:
        vlm_start = time.perf_counter()
        try:
            result = await self._vlm.analyze_meal_image(image_bytes, mime_type, context_notes=context_notes)
        except VLMEngineError as exc:
            telemetry.stages.append(ScanStage(name="vlm", latency_ms=_elapsed_ms(vlm_start), ok=False))
            telemetry.latency_ms = _elapsed_ms(start)
            raise ScanPipelineError(telemetry) from exc

        telemetry.stages.append(ScanStage(
            name="vlm", latency_ms=result.latency_ms, ok=True,
            model=result.provider_used, usage=result.usage,
        ))
        telemetry.provider_used = result.provider_used
        telemetry.vlm_fallback = result.is_fallback
        telemetry.latency_ms = _elapsed_ms(start)
        analysis = result.analysis
        if rejected_dish_id is not None and analysis.dish_id == rejected_dish_id:
            return ScanOutcome(
                status="uncertain", telemetry=telemetry,
                note="Chưa xác định được món thay thế. Vui lòng kiểm tra lại.",
            )
        if analysis.dish_id not in self._catalogue:
            logger.info("VLM recognized an unsupported dish: %r", analysis.dish_name)
            return ScanOutcome(
                status="unsupported", telemetry=telemetry, note="Chưa hỗ trợ tính calo.",
                unsupported_vlm_dish_id=analysis.dish_id,
                recognition=RecognitionResult(
                    source="vlm", unsupported_dish_name=analysis.dish_name, confidence=analysis.confidence,
                ),
            )
        recognition = RecognitionResult(
            source="vlm", dish_id=analysis.dish_id, portion=analysis.detected_portion,
            topping_ids=valid_toppings(analysis.dish_id, analysis.modifiers_detected, self._catalogue),
            confidence=analysis.confidence,
        )
        return ScanOutcome(
            status="recognized", recognition=recognition, telemetry=telemetry, vlm_analysis=analysis,
        )

    async def aclose(self) -> None:
        await self._jev.aclose()


def _elapsed_ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 1)
