"""Pydantic v2 Data Contracts for NutriSync Food Vision & Nutrition Pipeline.

Defines schemas for:
- Jev typed decisions (AI Core)
- VLM structured output (AI Core)
- Two-stage Nutrition Resolver data models
- API endpoints (Client-Backend communication: /meals/scan, /meals/confirm)

Author: NutriSync Team (UET-VNU)
Phase: 1 (Sprint 2 - TASK-1.1)
"""

from __future__ import annotations

from datetime import date as CalendarDate
from enum import Enum
from typing import Annotated, Any, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


# ============================================================================
# Enums
# ============================================================================


class PortionSizeEnum(str, Enum):
    """Portion size estimation for Vietnamese dishes.

    Coefficients: small = 0.8x, standard = 1.0x, large = 1.3x.
    """

    small = "small"
    standard = "standard"
    large = "large"


class DishTypeEnum(str, Enum):
    """Vietnamese dish categorization used to determine tolerance ranges.

    - dry_dish: Cơm tấm, bún thịt nướng, bánh mì... (tolerance ±12%)
    - soup_dish: Phở, bún bò, bánh canh, hủ tiếu nước... (tolerance ±20%)
    - snack: Gỏi cuốn, nem rán, bánh tráng trộn... (tolerance ±12%)
    - drink: Trà sữa, cà phê, nước mía... (tolerance ±10%)
    """

    dry_dish = "dry_dish"
    soup_dish = "soup_dish"
    snack = "snack"
    drink = "drink"


class ViewAngleEnum(str, Enum):
    """Camera view angle relative to the plate/bowl."""

    deg_45 = "45_degree"
    deg_90 = "90_degree"
    unknown = "unknown"


# ============================================================================
# VLM (Vision-Language Model) Structured Output Schemas
# ============================================================================


class DetectedComponent(BaseModel):
    """Individual food component or ingredient recognized by VLM in the image."""

    model_config = ConfigDict(extra="ignore")

    name: str = Field(
        ...,
        description="Tên thành phần nhận diện được trong ảnh (ví dụ: 'thịt bò tái', 'sườn nướng', 'bánh phở')",
        min_length=1,
    )
    estimated_gram: Optional[int] = Field(
        None,
        description="Ước lượng khối lượng (gam) nếu mô hình phán đoán được",
        ge=0,
    )
    notes: Optional[str] = Field(
        None,
        description="Ghi chú thêm về trạng thái chế biến hoặc tính chất (ví dụ: 'nướng xém cạnh', 'chần tái')",
    )


class VLMMealAnalysis(BaseModel):
    """Structured response schema extracted directly from Vision-Language Model.

    This represents the qualitative output of the VLM before passing into
    the deterministic nutrition resolver.
    """

    model_config = ConfigDict(
        extra="ignore",
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "dish_id": "com_tam_suon",
                "dish_name": "Cơm tấm sườn nướng",
                "dish_type": "dry_dish",
                "detected_portion": "standard",
                "view_angle": "45_degree",
                "confidence": 0.95,
                "components": [
                    {"name": "cơm tấm", "estimated_gram": 200},
                    {"name": "sườn cốt lết nướng", "estimated_gram": 120},
                    {"name": "mỡ hành", "estimated_gram": 15},
                    {"name": "dưa leo cà chua", "estimated_gram": 50},
                ],
                "modifiers_detected": ["them_trung_op_la"],
                "uncertainty_notes": "Sườn có lớp mỡ mỏng viền ngoài",
                "raw_explanation": "Đĩa sứ tròn góc chụp 45 độ, thấy rõ miếng sườn nướng than và 1 trứng ốp la lòng đào",
            }
        },
    )

    dish_id: str = Field(
        ...,
        description="Mã định danh món ăn chuẩn snake_case khớp với CSDL nutrition_ref.json, ví dụ: 'com_tam_suon', 'pho_bo_tai'",
        min_length=2,
    )
    dish_name: str = Field(
        ...,
        description="Tên tiếng Việt hoàn chỉnh của món ăn (ví dụ: 'Cơm tấm sườn nướng', 'Phở bò tái')",
        min_length=2,
    )
    dish_type: DishTypeEnum = Field(
        ...,
        description="Phân loại tính chất món ăn để áp dụng dải dung sai calo (món khô ±12%, món nước ±20%)",
    )
    detected_portion: PortionSizeEnum = Field(
        default=PortionSizeEnum.standard,
        description="Kích thước khẩu phần ước lượng từ ảnh 2D (small / standard / large)",
    )
    view_angle: Optional[ViewAngleEnum] = Field(
        default=ViewAngleEnum.deg_45,
        description="Góc chụp ảnh (45_degree hoặc 90_degree)",
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Độ tự tin nhận diện món ăn từ mô hình AI (0.0 đến 1.0)",
    )
    components: list[DetectedComponent] = Field(
        default_factory=list,
        description="Danh sách các thành phần / nguyên liệu cấu thành món ăn nhìn thấy được",
    )
    modifiers_detected: list[str] = Field(
        default_factory=list,
        description="Danh sách các topping / phụ gia nhận diện được (ví dụ: 'them_trung_op_la', 'them_cha_cua')",
    )
    uncertainty_notes: Optional[str] = Field(
        None,
        description="Lưu ý nếu có thành phần bị che khuất hoặc ngập dưới nước dùng",
    )
    raw_explanation: Optional[str] = Field(
        None,
        description="Cơ sở suy luận trực quan ngắn gọn của mô hình VLM",
    )

    @field_validator("confidence")
    @classmethod
    def validate_confidence(cls, v: float) -> float:
        """Ensure confidence is rounded and strictly bounded in [0.0, 1.0]."""
        if not (0.0 <= v <= 1.0):
            raise ValueError(f"confidence must be between 0.0 and 1.0, got {v}")
        return round(v, 4)

    @field_validator("dish_id")
    @classmethod
    def validate_dish_id_format(cls, v: str) -> str:
        """Normalize dish_id to lowercase snake_case."""
        cleaned = v.strip().lower()
        if not cleaned:
            raise ValueError("dish_id cannot be empty")
        return cleaned


# ============================================================================
# Jev Recognition Models
# ============================================================================


_JevScore = Annotated[float, Field(ge=0.0, le=1.0)]


class TokenUsage(BaseModel):
    """Token counts reported for a model request."""

    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)


class PhotoCheck(BaseModel):
    """Food and usability decisions made from the first Jev request."""

    is_food: bool
    food_score: _JevScore
    is_usable: bool
    score: _JevScore
    issue: Literal["blurry", "dark", "not_food", "multiple_dishes"] | None = None


class DishAlternative(BaseModel):
    """One other catalogue dish suggested by Jev."""

    dish_id: str
    dish_name: str
    score: _JevScore


class PhotoAndDish(BaseModel):
    """Validated photo and dish decisions from one Jev request."""

    photo: PhotoCheck
    dish_id: str
    dish_score: _JevScore
    is_dish_confident: bool
    alternatives: list[DishAlternative] = Field(max_length=3)
    model: str | None
    latency_ms: float = Field(ge=0)
    usage: TokenUsage | None = None


class PortionAndToppings(BaseModel):
    """Validated portion and topping decisions for a catalogue dish."""

    portion: PortionSizeEnum
    portion_score: _JevScore
    topping_ids: list[str]
    topping_scores: dict[str, _JevScore]
    model: str | None
    latency_ms: float = Field(ge=0)
    usage: TokenUsage | None = None


class NutritionSelection(BaseModel):
    """A catalogue selection or a name for a dish the catalogue cannot resolve."""

    dish_id: str | None = None
    unsupported_dish_name: str | None = None
    portion: PortionSizeEnum | None = None
    topping_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_selection(self) -> NutritionSelection:
        if self.dish_id is not None:
            if self.portion is None or self.unsupported_dish_name is not None:
                raise ValueError("A catalogue dish requires a portion and a single identity.")
        elif not self.unsupported_dish_name or self.portion is not None or self.topping_ids:
            raise ValueError("An unsupported dish requires a name without portion or toppings.")
        return self


class RecognitionResult(NutritionSelection):
    """A model's nutrition selection with recognition metadata."""

    source: Literal["jev", "vlm"]
    confidence: _JevScore
    alternatives: list[DishAlternative] = Field(default_factory=list, max_length=3)


class ScanStage(BaseModel):
    name: Literal["jev_photo", "jev_details", "vlm"]
    latency_ms: float = Field(ge=0)
    ok: bool
    model: str | None = None
    usage: TokenUsage | None = None


class ScanTelemetry(BaseModel):
    reason: Literal[
        "vlm_only", "photo_retake", "jev_confident", "jev_other", "jev_low_score",
        "jev_photo_error", "jev_details_error", "user_rejected",
    ]
    latency_ms: float = Field(ge=0)
    stages: list[ScanStage]
    photo: PhotoCheck | None = None
    jev_dish_id: str | None = None
    jev_dish_score: _JevScore | None = None
    provider_used: str | None = None
    vlm_fallback: bool = False


ScanStatus = Literal["recognized", "unsupported", "needs_retake", "uncertain"]


class ScanOutcome(BaseModel):
    """Output of one recognition attempt before nutrition calculation."""

    status: ScanStatus
    telemetry: ScanTelemetry
    recognition: RecognitionResult | None = None
    vlm_analysis: VLMMealAnalysis | None = None
    unsupported_vlm_dish_id: str | None = None
    note: str | None = None


# ============================================================================
# Nutritional & Resolver Models
# ============================================================================


class MacronutrientAmounts(BaseModel):
    """Unrounded macronutrient amounts in grams."""

    model_config = ConfigDict(extra="ignore")

    protein_g: float = Field(..., ge=0.0, description="Chất đạm (protein) tính bằng gam")
    carbs_g: float = Field(..., ge=0.0, description="Chất đường bột (carbohydrates) tính bằng gam")
    fat_g: float = Field(..., ge=0.0, description="Chất béo (lipid) tính bằng gam")
    fiber_g: Optional[float] = Field(None, ge=0.0, description="Chất xơ tính bằng gam")


class MacroNutrients(MacronutrientAmounts):
    """Macronutrients composition (Protein, Carbs, Fat, Fiber in grams)."""

    @field_validator("protein_g", "carbs_g", "fat_g", "fiber_g")
    @classmethod
    def round_macro_values(cls, v: Optional[float]) -> Optional[float]:
        if v is not None:
            return round(v, 1)
        return v


class CalorieRange(BaseModel):
    """Range estimation of energy value based on dish category tolerance."""

    model_config = ConfigDict(extra="ignore")

    min_kcal: int = Field(..., ge=0, description="Mức calo chặn dưới (min)")
    nominal_kcal: int = Field(..., ge=0, description="Mức calo danh định tiêu chuẩn (nominal)")
    max_kcal: int = Field(..., ge=0, description="Mức calo chặn trên (max)")
    tolerance_percentage: float = Field(
        ...,
        ge=0.0,
        description="Biên độ dung sai áp dụng (ví dụ 12.0 cho món khô, 20.0 cho món nước)",
    )

    @field_validator("max_kcal")
    @classmethod
    def validate_calorie_bounds(cls, v: int, info: Any) -> int:
        data = info.data
        if "nominal_kcal" in data and v < data["nominal_kcal"]:
            raise ValueError(f"max_kcal ({v}) cannot be less than nominal_kcal ({data['nominal_kcal']})")
        if "min_kcal" in data and v < data["min_kcal"]:
            raise ValueError(f"max_kcal ({v}) cannot be less than min_kcal ({data['min_kcal']})")
        return v


class CatalogueTopping(BaseModel):
    """Catalogue topping with unrounded nutrition contributions."""

    model_config = ConfigDict(extra="ignore")

    topping_id: str = Field(..., description="Mã topping trong CSDL dinh dưỡng")
    name: str = Field(..., description="Tên tiếng Việt hiển thị cho người dùng")
    additional_calories: int = Field(..., description="Năng lượng bổ sung khi chọn topping này (kcal)")
    additional_macronutrients: Optional[MacronutrientAmounts] = Field(
        None, description="Macros bổ sung của topping"
    )


class ToppingOption(CatalogueTopping):
    """Topping option presented to the user for interactive confirmation."""

    additional_macronutrients: Optional[MacroNutrients] = Field(
        None, description="Macros bổ sung của topping"
    )
    is_selected: bool = Field(
        default=False,
        description="Trạng thái đã được VLM nhận diện hoặc người dùng chọn",
    )


class NutritionEstimation(BaseModel):
    """Complete nutritional output resolved from FCT database and user portion."""

    model_config = ConfigDict(extra="ignore")

    calories: CalorieRange
    macronutrients: MacroNutrients
    weight_gram: int = Field(..., ge=0, description="Khối lượng ước tính tổng thể (gam)")
    portion_applied: PortionSizeEnum = Field(..., description="Khẩu phần đã áp dụng")
    portion_multiplier: float = Field(..., gt=0.0, description="Hệ số khẩu phần (0.8, 1.0, 1.3)")
    applied_toppings: list[str] = Field(
        default_factory=list,
        description="Danh sách topping_id đã được tính vào calo tổng",
    )


class NutritionResolution(BaseModel):
    """A nutrition estimate and its topping options, or a name-only result."""

    nutrition_estimation: NutritionEstimation | None = None
    available_toppings: list[ToppingOption] = Field(default_factory=list)
    unsupported_dish_name: str | None = None
    note: str | None = None


# ============================================================================
# API Request & Response Models (Client <-> Backend)
# ============================================================================


class PortionCoefficients(BaseModel):
    small: float = Field(gt=0)
    standard: float = Field(gt=0)
    large: float = Field(gt=0)


class DishReviewOption(BaseModel):
    """Catalogue values for local meal review without rounding the base nutrition."""

    dish_id: str
    dish_name: str
    dish_type: DishTypeEnum
    base_calories: int = Field(ge=0)
    base_macronutrients: MacronutrientAmounts
    portion_coefficients: PortionCoefficients
    tolerance_percentage: float = Field(ge=0, le=100)
    toppings: list[CatalogueTopping]

    @classmethod
    def from_catalogue(cls, dish: dict) -> DishReviewOption:
        base = dish["base_portion"]
        return cls.model_validate({
            **dish, "base_calories": base["calories"], "base_macronutrients": base["macronutrients"],
        })


class ScanResponse(BaseModel):
    """Response returned by POST /api/v1/meals/scan."""

    model_config = ConfigDict(extra="ignore")

    scan_id: str = Field(..., description="UUID định danh phiên quét ảnh này")
    status: ScanStatus = "recognized"
    dish_id: str | None = None
    dish_name: str | None = None
    image_url: Optional[str] = Field(
        None,
        description="URL ảnh JPEG đã chuẩn hóa trên máy chủ",
    )
    vlm_analysis: VLMMealAnalysis | None = Field(
        None,
        description="Kết quả nhận diện trực quan từ AI Core",
    )
    nutrition_estimation: NutritionEstimation | None = Field(
        None,
        description="Kết quả suy luận calo & macros từ CSDL FCT chuẩn",
    )
    available_toppings: list[ToppingOption] = Field(
        default_factory=list,
        description="Danh sách topping của món ăn để người dùng bật/tắt trên giao diện",
    )
    processing_time_ms: Optional[float] = Field(
        None,
        ge=0.0,
        description="Tổng thời gian xử lý toàn trình (ms)",
    )
    provider_used: Optional[str] = Field(
        None,
        description="Tên mô hình AI đã xử lý request (ví dụ: 'gemini-2.5-flash', 'openai-fallback')",
    )
    source: Literal["jev", "vlm"] | None = None
    alternatives: list[DishAlternative] = Field(default_factory=list, max_length=3)
    review_options: list[DishReviewOption] = Field(default_factory=list, max_length=4)
    needs_retake: bool = False
    retake_reason: Literal["blurry", "dark", "not_food", "multiple_dishes", "unusable"] | None = None
    unsupported_dish_name: str | None = None
    note: str | None = None


class RejectDishRequest(BaseModel):
    """The catalogue dish the user identified as incorrect."""

    rejected_dish_id: str = Field(min_length=1, max_length=128)


class ConfirmMealRequest(BaseModel):
    """Payload sent by Client when user confirms/adjusts the meal in Human-in-the-Loop screen.

    Endpoint: POST /api/v1/meals/confirm.
    """

    model_config = ConfigDict(extra="ignore")

    scan_id: Optional[str] = Field(
        None,
        description="Mã phiên scan tương ứng (nếu có)",
    )
    dish_id: str | None = Field(
        None,
        description="Mã món ăn trong danh mục, hoặc null nếu món chưa được hỗ trợ",
    )
    dish_name: str = Field(
        ...,
        description="Tên món ăn xác nhận",
    )
    selected_portion: PortionSizeEnum = Field(
        default=PortionSizeEnum.standard,
        description="Kích thước khẩu phần người dùng chốt (small, standard, large)",
    )
    selected_toppings: list[str] = Field(
        default_factory=list,
        description="Danh sách topping_id người dùng đã chọn / bật",
    )
    user_note: Optional[str] = Field(
        None,
        max_length=500,
        description="Ghi chú cá nhân của người dùng về bữa ăn",
    )
    custom_calories: Optional[int] = Field(
        None,
        ge=0,
        le=5000,
        description="Trường hợp người dùng muốn ghi đè calo thủ công",
    )


class ConfirmMealResponse(BaseModel):
    """The confirmed meal returned by POST /api/v1/meals/confirm."""

    model_config = ConfigDict(extra="ignore")

    meal_id: str = Field(..., description="ID bản ghi bữa ăn đã lưu trong CSDL")
    logged_at: str = Field(..., description="Thời điểm ghi nhận ISO 8601")
    dish_id: str | None = Field(..., description="Mã món ăn, hoặc null nếu món chưa được hỗ trợ")
    dish_name: str = Field(..., description="Tên món ăn")
    portion: PortionSizeEnum | None = Field(..., description="Khẩu phần chốt cho món trong danh mục")
    confirmed_calories: int = Field(..., ge=0, description="Lượng calo cuối cùng được lưu")
    confirmed_macronutrients: MacroNutrients | None = Field(..., description="Macros cho món trong danh mục")
    applied_toppings: list[str] = Field(default_factory=list)
    status: str = Field(default="confirmed", description="Trạng thái bữa ăn")


class MealHistoryEntry(ConfirmMealResponse):
    """Saved meal with journal display metadata."""

    topping_names: list[str]
    calories_overridden: bool
    user_note: str | None


class DailySummaryResponse(BaseModel):
    """Saved nutrition totals for one local calendar day."""

    date: CalendarDate
    timezone: str
    meal_count: int = Field(ge=0)
    calories: int = Field(ge=0)
    macronutrients: MacroNutrients
    meals_without_macros: int = Field(ge=0)


class DailyMealLogResponse(BaseModel):
    """Meals and the summary derived from the same saved rows."""

    meals: list[MealHistoryEntry]
    summary: DailySummaryResponse


class CatalogueToppingName(BaseModel):
    topping_id: str
    name: str


class CatalogueDishSummary(BaseModel):
    dish_id: str
    dish_name: str
    dish_type: DishTypeEnum
    toppings: list[CatalogueToppingName]


class ApiErrorDetail(BaseModel):
    code: str
    message: str


class ApiErrorResponse(BaseModel):
    error: ApiErrorDetail

