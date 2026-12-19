import type { components } from "@/types/api.generated";

export type DishReviewOption = components["schemas"]["DishReviewOption"];
export type PortionSize = components["schemas"]["PortionSizeEnum"];
type NutritionPreview = Pick<components["schemas"]["NutritionEstimation"], "calories" | "macronutrients">;

function roundCalories(value: number): number {
  const lower = Math.floor(value);
  return value - lower === 0.5 && lower % 2 === 0 ? lower : Math.round(value);
}

function roundMacro(value: number): number {
  // Python rounds exact midpoints to even. At one decimal place, the only
  // positive binary-exact midpoints have a fractional part of .25 or .75.
  const whole = Math.floor(value);
  return value - whole === 0.25 ? whole + 0.2 : Number(value.toFixed(1));
}

function sumAmounts(values: number[]): number {
  // Compensate for floating-point addition as Python's sum does in the resolver.
  let total = 0;
  let correction = 0;
  for (const value of values) {
    const next = total + value;
    correction += total >= value ? (total - next) + value : (value - next) + total;
    total = next;
  }
  return total + correction;
}

export function previewNutrition(
  dish: DishReviewOption,
  portion: PortionSize,
  toppingIds: string[],
): NutritionPreview {
  const multiplier = dish.portion_coefficients[portion];
  const tolerance = dish.tolerance_percentage / 100;
  const toppings = dish.toppings.filter((topping) => toppingIds.includes(topping.topping_id));
  const nominal = dish.base_calories * multiplier
    + toppings.reduce((sum, topping) => sum + topping.additional_calories, 0);

  const base = dish.base_macronutrients;
  const macro = (key: "protein_g" | "carbs_g" | "fat_g") => roundMacro(
    base[key] * multiplier + sumAmounts(toppings.map((topping) => topping.additional_macronutrients?.[key] ?? 0)),
  );

  return {
    calories: {
      min_kcal: roundCalories(nominal * (1 - tolerance)),
      nominal_kcal: roundCalories(nominal),
      max_kcal: roundCalories(nominal * (1 + tolerance)),
      tolerance_percentage: dish.tolerance_percentage,
    },
    macronutrients: {
      protein_g: macro("protein_g"),
      carbs_g: macro("carbs_g"),
      fat_g: macro("fat_g"),
      fiber_g: base.fiber_g == null ? null : roundMacro(base.fiber_g * multiplier),
    },
  };
}
