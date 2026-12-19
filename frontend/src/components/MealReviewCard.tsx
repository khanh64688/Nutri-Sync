"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { previewNutrition, type DishReviewOption, type PortionSize } from "@/services/mealReview";
import type { components } from "@/types/api.generated";

type ScanResponse = components["schemas"]["ScanResponse"];
type ConfirmMealRequest = components["schemas"]["ConfirmMealRequest"];
type ConfirmMealResponse = components["schemas"]["ConfirmMealResponse"];
type MacroNutrients = components["schemas"]["MacroNutrients"];

const RETAKE_REASONS: Record<NonNullable<ScanResponse["retake_reason"]>, string> = {
  blurry: "Ảnh bị mờ",
  dark: "Ảnh quá tối",
  not_food: "Không nhận ra món ăn",
  multiple_dishes: "Có nhiều món trong ảnh",
  unusable: "Ảnh không đủ rõ để nhận diện",
};

const PORTIONS: { value: PortionSize; label: string }[] = [
  { value: "small", label: "Nhỏ" },
  { value: "standard", label: "Vừa" },
  { value: "large", label: "Lớn" },
];

const formatNumber = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 });

function Macronutrients({ macros }: { macros: MacroNutrients }) {
  return (
    <dl className="scan-macros">
      <div><dt>Đạm</dt><dd>{formatNumber.format(macros.protein_g)} g</dd></div>
      <div><dt>Tinh bột</dt><dd>{formatNumber.format(macros.carbs_g)} g</dd></div>
      <div><dt>Chất béo</dt><dd>{formatNumber.format(macros.fat_g)} g</dd></div>
    </dl>
  );
}

export function SavedMeal({ meal }: { meal: ConfirmMealResponse | "already_confirmed" }) {
  const receipt = useRef<HTMLDivElement>(null);
  useEffect(() => { receipt.current?.focus(); }, []);
  return (
    <div ref={receipt} className="scan-result" aria-label="Bữa ăn đã lưu" tabIndex={-1}>
      <p className="save-success"><span className="tip-dot" aria-hidden="true" />Đã lưu bữa ăn</p>
      {meal === "already_confirmed" ? (
        <p className="text-muted mt-2">Bữa ăn trong phiên quét này đã được xác nhận trước đó.</p>
      ) : (
        <>
          <h3 className="section-title mt-2">{meal.dish_name}</h3>
          <p className="text-brand mt-2 text-2xl font-bold">{formatNumber.format(meal.confirmed_calories)} kcal</p>
          {meal.confirmed_macronutrients && <Macronutrients macros={meal.confirmed_macronutrients} />}
        </>
      )}
      <Link href="/nhat-ky" className="primary-action mt-4 w-full">Xem nhật ký bữa ăn</Link>
    </div>
  );
}

function ReviewError({ message }: { message: string | null }) {
  return message ? <p className="scan-error" role="alert">{message}</p> : null;
}

type Props = {
  result: ScanResponse;
  disabled: boolean;
  scanning: boolean;
  rejecting: boolean;
  saving: boolean;
  error: string | null;
  onConfirm: (selection: ConfirmMealRequest) => void;
  onReject: (dishId: string) => void;
  onUsePhoto: () => void;
};

function recognizedToppings(result: ScanResponse): string[] {
  return result.nutrition_estimation?.applied_toppings
    ?? result.available_toppings?.filter((topping) => topping.is_selected).map((topping) => topping.topping_id)
    ?? [];
}

export default function MealReviewCard({
  result, disabled, scanning, rejecting, saving, error, onConfirm, onReject, onUsePhoto,
}: Props) {
  const [dishId, setDishId] = useState(result.dish_id ?? "");
  const [portion, setPortion] = useState<PortionSize>(result.nutrition_estimation?.portion_applied ?? "standard");
  const [toppingIds, setToppingIds] = useState(() => recognizedToppings(result));
  const [showAlternatives, setShowAlternatives] = useState(false);
  const [manualEntry, setManualEntry] = useState(false);
  const [customCalories, setCustomCalories] = useState("");

  if (result.needs_retake || result.status === "needs_retake") {
    return (
      <div className="scan-result">
        <h3 className="section-title">{RETAKE_REASONS[result.retake_reason ?? "unusable"]}</h3>
        <p className="text-muted mt-2">Vui lòng chụp lại ảnh món ăn hoặc tiếp tục với ảnh đã chọn.</p>
        <ReviewError message={error} />
        <button className="primary-action mt-4 w-full" type="button" disabled={disabled} onClick={onUsePhoto}>
          {scanning ? "Đang quét…" : "Dùng ảnh này"}
        </button>
      </div>
    );
  }

  if (result.status === "unsupported") {
    const dishName = result.unsupported_dish_name ?? result.dish_name ?? "Món ăn chưa hỗ trợ";
    const calories = Number(customCalories);
    const validCalories = customCalories.trim() !== "" && Number.isInteger(calories)
      && calories >= 0 && calories <= 5000;
    return (
      <div className="scan-result">
        <h3 className="section-title">{dishName}</h3>
        <p className="text-muted mt-2">Chưa hỗ trợ tính calo</p>
        {!manualEntry ? (
          <button className="secondary-action mt-4 w-full" type="button" disabled={disabled} onClick={() => setManualEntry(true)}>
            Nhập calo thủ công
          </button>
        ) : (
          <div className="mt-4 grid gap-2">
            <label className="font-semibold text-sm" htmlFor="custom-calories">Lượng calo của bạn (kcal)</label>
            <input
              id="custom-calories"
              className="review-input"
              type="number" min={0} max={5000} step={1} inputMode="numeric"
              value={customCalories} disabled={disabled}
              onChange={(event) => setCustomCalories(event.target.value)}
              aria-describedby="custom-calories-help"
            />
            <p id="custom-calories-help" className="text-muted text-sm">Nhập số nguyên từ 0 đến 5.000 kcal.</p>
            <ReviewError message={error} />
            <button
              type="button" className="primary-action mt-2" disabled={disabled || !validCalories}
              onClick={() => onConfirm({ scan_id: result.scan_id, dish_id: null, dish_name: dishName, custom_calories: calories })}
            >
              {saving ? "Đang lưu…" : "Xác nhận & Lưu"}
            </button>
          </div>
        )}
      </div>
    );
  }

  if (result.status === "uncertain" || !result.dish_name || !result.nutrition_estimation) {
    return (
      <div className="scan-result">
        <h3 className="section-title">Chưa xác định được món ăn</h3>
        <p className="text-muted mt-2">{result.note ?? "Vui lòng chọn ảnh khác hoặc chụp lại."}</p>
        <ReviewError message={error} />
      </div>
    );
  }

  const options = result.review_options ?? [];
  const dish = options.find((option) => option.dish_id === dishId);
  const alternatives = options.filter((option) => option.dish_id !== dishId);
  const nutrition = dish ? previewNutrition(dish, portion, toppingIds) : result.nutrition_estimation;
  const dishName = dish?.dish_name ?? result.dish_name;

  function chooseDish(option: DishReviewOption) {
    setDishId(option.dish_id);
    const isOriginal = option.dish_id === result.dish_id;
    setPortion(isOriginal ? result.nutrition_estimation?.portion_applied ?? "standard" : "standard");
    setToppingIds(isOriginal ? recognizedToppings(result) : []);
    setShowAlternatives(false);
  }

  function toggleTopping(toppingId: string) {
    setToppingIds((current) => current.includes(toppingId)
      ? current.filter((id) => id !== toppingId)
      : [...current, toppingId]);
  }

  return (
    <div className="scan-result">
      <div className="review-dish-heading">
        <div>
          <p className="text-muted text-sm">{dishId === result.dish_id ? "Món ăn nhận diện được" : "Món ăn đã chọn"}</p>
          <h3 className="section-title mt-1">{dishName}</h3>
        </div>
        <button
          type="button" className="review-text-action" disabled={disabled || !dishId}
          aria-expanded={showAlternatives} onClick={() => setShowAlternatives((show) => !show)}
        >
          {showAlternatives ? "Đóng" : "Sai món"}
        </button>
      </div>

      {showAlternatives && (
        <div className="review-alternatives">
          <p className="font-semibold text-sm">{alternatives.length > 0 ? "Chọn món ăn đúng" : "Nhận diện lại món ăn"}</p>
          {alternatives.map((option) => (
            <button key={option.dish_id} type="button" className="review-option" disabled={disabled} onClick={() => chooseDish(option)}>
              {option.dish_name}
            </button>
          ))}
          <ReviewError message={error} />
          <button type="button" className="secondary-action" disabled={disabled} onClick={() => onReject(dishId)}>
            {rejecting ? "Đang nhận diện lại…" : alternatives.length > 0 ? "Không phải các món này" : "Nhận diện lại"}
          </button>
        </div>
      )}

      <div aria-live="polite" aria-atomic="true">
        <p className="text-brand mt-2 text-2xl font-bold" aria-label="Dải calo ước tính">
          {formatNumber.format(nutrition.calories.min_kcal)} – {formatNumber.format(nutrition.calories.max_kcal)} kcal
        </p>
        <p className="text-muted mt-1 text-sm">Dinh dưỡng ước tính</p>
        <Macronutrients macros={nutrition.macronutrients} />
      </div>
      {dish?.dish_type === "soup_dish" && (
        <p className="review-notice">Món nước có biên độ sai số rộng hơn (±{dish.tolerance_percentage}%).</p>
      )}

      {dish ? (
        <>
          <fieldset className="review-fieldset" disabled={disabled}>
            <legend>Khẩu phần</legend>
            <div className="portion-options">
              {PORTIONS.map(({ value, label }) => (
                <button
                  key={value} type="button" className="portion-option"
                  aria-pressed={portion === value} onClick={() => setPortion(value)}
                >
                  {label}
                </button>
              ))}
            </div>
          </fieldset>

          {dish.toppings.length > 0 && (
            <fieldset className="review-fieldset" disabled={disabled}>
              <legend>Topping thêm</legend>
              <div className="grid gap-2">
                {dish.toppings.map((topping) => (
                  <label key={topping.topping_id} className="topping-option">
                    <input type="checkbox" checked={toppingIds.includes(topping.topping_id)}
                      onChange={() => toggleTopping(topping.topping_id)} />
                    <span className="topping-name">{topping.name}</span>
                    <span className="topping-calories">+{formatNumber.format(topping.additional_calories)} kcal</span>
                  </label>
                ))}
              </div>
            </fieldset>
          )}
        </>
      ) : (
        <p className="review-notice">Chưa có dữ liệu chỉnh sửa cho món này. Bạn có thể lưu kết quả hiện tại hoặc quét lại ảnh.</p>
      )}

      {!showAlternatives && <ReviewError message={error} />}
      <button
        type="button" className="primary-action mt-5 w-full" disabled={disabled || !dishId || showAlternatives}
        onClick={() => onConfirm({
          scan_id: result.scan_id, dish_id: dishId, dish_name: dishName,
          selected_portion: portion, selected_toppings: toppingIds,
        })}
      >
        {saving ? "Đang lưu…" : "Xác nhận & Lưu"}
      </button>
    </div>
  );
}
