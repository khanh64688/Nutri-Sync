"""Scan a photo, reject its dish, or confirm the user's meal selection."""

from datetime import UTC, datetime
from time import perf_counter
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, File, Form, UploadFile
from starlette.concurrency import run_in_threadpool

from backend.app.api.errors import ApiError
from backend.app.api.state import Meals, MealState
from backend.app.data.catalogue import valid_toppings
from backend.app.data.meal_store import ScanChangedError
from backend.app.models.db_models import ScanSession
from backend.app.models.schemas import (
    ApiErrorResponse, ConfirmMealRequest, ConfirmMealResponse, DishReviewOption, NutritionSelection,
    RecognitionResult, RejectDishRequest, ScanOutcome, ScanResponse,
)
from backend.app.services.image_service import MAX_UPLOAD_BYTES, ImageTooLargeError, ImageValidationError, prepare_image
from backend.app.services.nutrition_service import resolve_nutrition
from backend.app.services.scan_pipeline import ScanPipelineError

router = APIRouter(
    prefix="/meals", tags=["meals"], max_body_size=64 * 1024,
    responses={413: {"model": ApiErrorResponse}, 422: {"model": ApiErrorResponse}, 500: {"model": ApiErrorResponse}},
)


async def _find_open_scan(state: MealState, scan_id: str) -> ScanSession:
    await state.store.expire_scans()
    session = await state.store.get_scan(scan_id)
    if session is None or session.status == "expired":
        raise ApiError(404, "scan_not_found", "Phiên quét không tồn tại hoặc đã hết hạn.")
    if session.status == "confirmed":
        raise ApiError(409, "scan_confirmed", "Bữa ăn trong phiên quét này đã được xác nhận.")
    return session


async def _scan_conflict(state: MealState, scan_id: str) -> ApiError:
    await _find_open_scan(state, scan_id)
    return ApiError(409, "scan_changed", "Phiên quét đã thay đổi. Vui lòng thử lại.")


def _scan_response(state: MealState, scan_id: str, outcome: ScanOutcome, started: float) -> ScanResponse:
    recognition = outcome.recognition
    dish = state.catalogue.get(recognition.dish_id) if recognition and recognition.dish_id else None
    resolution = resolve_nutrition(recognition, catalogue=state.catalogue) if recognition else None
    needs_retake = outcome.status == "needs_retake"
    photo_check = outcome.telemetry.photo
    source = recognition.source if recognition else "vlm" if outcome.status == "uncertain" else None
    review_options = []
    if dish and recognition:
        candidates = [dish["dish_id"], *(alternative.dish_id for alternative in recognition.alternatives)]
        review_options = [
            DishReviewOption.from_catalogue(state.catalogue[dish_id])
            for dish_id in dict.fromkeys(candidates) if dish_id in state.catalogue
        ]
    return ScanResponse(
        scan_id=scan_id, status=outcome.status, note=outcome.note,
        dish_id=dish["dish_id"] if dish else None,
        dish_name=dish["dish_name"] if dish else None,
        needs_retake=needs_retake,
        retake_reason=(photo_check.issue or "unusable") if needs_retake and photo_check else None,
        source=source,
        provider_used=outcome.telemetry.provider_used,
        vlm_analysis=outcome.vlm_analysis,
        alternatives=recognition.alternatives if recognition else [],
        review_options=review_options,
        nutrition_estimation=resolution.nutrition_estimation if resolution else None,
        available_toppings=resolution.available_toppings if resolution else [],
        unsupported_dish_name=resolution.unsupported_dish_name if resolution else None,
        processing_time_ms=round((perf_counter() - started) * 1000, 1),
    )


@router.post(
    "/scan", max_body_size=MAX_UPLOAD_BYTES + 64 * 1024,
    form_limits={"max_files": 1, "max_fields": 1, "max_part_size": 1024},
    responses={400: {"model": ApiErrorResponse}, 502: {"model": ApiErrorResponse}},
)
async def scan_meal(
    state: Meals, image: Annotated[UploadFile, File()],
    use_photo_anyway: Annotated[bool, Form()] = False,
) -> ScanResponse:
    started = perf_counter()
    await state.store.expire_scans()
    try:
        data = await image.read(MAX_UPLOAD_BYTES + 1)
    finally:
        await image.close()
    try:
        prepared = await run_in_threadpool(prepare_image, data, image.content_type)
    except ImageTooLargeError as exc:
        raise ApiError(413, "image_too_large", "Ảnh vượt giới hạn dung lượng hoặc kích thước.") from exc
    except ImageValidationError as exc:
        raise ApiError(400, "invalid_image", "Ảnh không hợp lệ. Vui lòng chọn ảnh khác.") from exc
    try:
        outcome = await state.pipeline.scan(prepared.data, prepared.mime_type, force_use_photo=use_photo_anyway)
    except ScanPipelineError as exc:
        raise ApiError(502, "recognition_failed", "Không thể nhận dạng món ăn. Vui lòng thử lại.") from exc

    scan_id = str(uuid4())
    response = _scan_response(state, scan_id, outcome, started)
    await state.store.add_scan(scan_id, prepared.data, outcome)
    return response


@router.post(
    "/scan/{scan_id}/reject",
    responses={404: {"model": ApiErrorResponse}, 409: {"model": ApiErrorResponse}, 502: {"model": ApiErrorResponse}},
)
async def reject_dish(state: Meals, scan_id: str, body: RejectDishRequest) -> ScanResponse:
    started = perf_counter()
    session = await _find_open_scan(state, scan_id)
    last_outcome = ScanOutcome.model_validate(session.outcome_json)
    if last_outcome.status == "needs_retake":
        raise ApiError(409, "scan_needs_retake", "Vui lòng chụp lại ảnh hoặc chọn dùng ảnh này.")
    if body.rejected_dish_id not in state.catalogue:
        raise ApiError(404, "dish_not_found", "Không tìm thấy món ăn trong danh mục.")
    try:
        image = await state.store.read_photo(session)
    except FileNotFoundError as exc:
        await _find_open_scan(state, scan_id)
        raise ApiError(404, "scan_image_missing", "Không tìm thấy ảnh. Vui lòng quét lại.") from exc
    try:
        outcome = await state.pipeline.rescan_after_reject(image, "image/jpeg", body.rejected_dish_id)
    except ScanPipelineError as exc:
        raise ApiError(502, "recognition_failed", "Không thể nhận dạng món ăn. Vui lòng thử lại.") from exc
    response = _scan_response(state, scan_id, outcome, started)
    try:
        await state.store.record_rejection(session, body.rejected_dish_id, outcome)
    except ScanChangedError as exc:
        raise await _scan_conflict(state, scan_id) from exc
    return response


def _confirmed_nutrition(
    state: MealState, body: ConfirmMealRequest, recognition: RecognitionResult | None,
) -> ConfirmMealResponse:
    if body.dish_id is None:
        if recognition is None or recognition.unsupported_dish_name is None:
            raise ApiError(404, "dish_not_found", "Không tìm thấy món ăn trong danh mục.")
        if body.custom_calories is None:
            raise ApiError(422, "custom_calories_required", "Chưa hỗ trợ tính calo. Vui lòng nhập lượng calo.")
        if body.selected_toppings:
            raise ApiError(422, "invalid_topping", "Topping đã chọn không phù hợp với món ăn.")
        meal = ConfirmMealResponse(
            meal_id=str(uuid4()), logged_at=datetime.now(UTC).isoformat(),
            dish_id=None, dish_name=recognition.unsupported_dish_name, portion=None,
            confirmed_calories=body.custom_calories, confirmed_macronutrients=None,
        )
    else:
        dish = state.catalogue.get(body.dish_id)
        if dish is None:
            raise ApiError(404, "dish_not_found", "Không tìm thấy món ăn trong danh mục.")
        if set(body.selected_toppings) != set(valid_toppings(body.dish_id, body.selected_toppings, state.catalogue)):
            raise ApiError(422, "invalid_topping", "Topping đã chọn không phù hợp với món ăn.")
        selection = NutritionSelection(
            dish_id=body.dish_id, portion=body.selected_portion, topping_ids=body.selected_toppings,
        )
        estimate = resolve_nutrition(selection, catalogue=state.catalogue).nutrition_estimation
        assert estimate is not None
        calories = body.custom_calories if body.custom_calories is not None else estimate.calories.nominal_kcal
        meal = ConfirmMealResponse(
            meal_id=str(uuid4()), logged_at=datetime.now(UTC).isoformat(),
            dish_id=body.dish_id, dish_name=dish["dish_name"], portion=estimate.portion_applied,
            confirmed_calories=calories, confirmed_macronutrients=estimate.macronutrients,
            applied_toppings=estimate.applied_toppings,
        )
    return meal


@router.post("/confirm", status_code=201, responses={404: {"model": ApiErrorResponse}, 409: {"model": ApiErrorResponse}})
async def confirm_meal(state: Meals, body: ConfirmMealRequest) -> ConfirmMealResponse:
    session = None
    recognition = None
    if body.scan_id is None:
        await state.store.expire_scans()
    else:
        session = await _find_open_scan(state, body.scan_id)
        recognition = ScanOutcome.model_validate(session.outcome_json).recognition
    meal = _confirmed_nutrition(state, body, recognition)
    try:
        await state.store.save_meal(
            meal, session, user_note=body.user_note, calories_overridden=body.custom_calories is not None,
        )
    except ScanChangedError as exc:
        assert body.scan_id is not None
        raise await _scan_conflict(state, body.scan_id) from exc
    return meal
