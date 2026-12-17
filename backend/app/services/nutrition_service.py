"""Calculate nutrition from a catalogue selection."""

import logging

from backend.app.data.catalogue import load_catalogue, valid_toppings
from backend.app.models.schemas import (
    CalorieRange,
    MacroNutrients,
    NutritionEstimation,
    NutritionResolution,
    NutritionSelection,
    PortionSizeEnum,
    ToppingOption,
)

logger = logging.getLogger(__name__)


def resolve_nutrition(
    selection: NutritionSelection,
    *,
    selected_portion: PortionSizeEnum | None = None,
    catalogue: dict[str, dict] | None = None,
) -> NutritionResolution:
    """Resolve the recognized or confirmed portion with the selected toppings."""
    dishes = catalogue if catalogue is not None else load_catalogue()
    dish = dishes.get(selection.dish_id) if selection.dish_id is not None else None
    portion = selected_portion if selected_portion is not None else selection.portion
    if dish is None or portion is None:
        return NutritionResolution(
            unsupported_dish_name=selection.unsupported_dish_name,
            note="Chưa hỗ trợ tính calo.",
        )

    topping_ids = valid_toppings(selection.dish_id, selection.topping_ids, dishes)
    unknown_ids = [
        topping_id for topping_id in dict.fromkeys(selection.topping_ids)
        if topping_id not in topping_ids
    ]
    if unknown_ids:
        logger.warning("Ignoring unknown topping IDs for %s: %r", selection.dish_id, unknown_ids)
    selected_toppings = [topping for topping in dish["toppings"] if topping["topping_id"] in topping_ids]

    base = dish["base_portion"]
    multiplier = dish["portion_coefficients"][portion]
    tolerance = dish["tolerance_percentage"]
    topping_calories = sum(topping["additional_calories"] for topping in selected_toppings)
    nominal = base["calories"] * multiplier + topping_calories
    base_macros = base["macronutrients"]
    extra_macros = [topping.get("additional_macronutrients") or {} for topping in selected_toppings]
    macros = {
        name: base_macros[name] * multiplier + sum(extra.get(name, 0) for extra in extra_macros)
        for name in ("protein_g", "carbs_g", "fat_g")
    }
    fiber = base_macros.get("fiber_g")

    estimate = NutritionEstimation(
        calories=CalorieRange(
            min_kcal=round(nominal * (1 - tolerance / 100)),
            nominal_kcal=round(nominal),
            max_kcal=round(nominal * (1 + tolerance / 100)),
            tolerance_percentage=tolerance,
        ),
        macronutrients=MacroNutrients(
            **macros, fiber_g=fiber * multiplier if fiber is not None else None,
        ),
        weight_gram=round(base["weight_gram"] * multiplier),
        portion_applied=portion,
        portion_multiplier=multiplier,
        applied_toppings=topping_ids,
    )
    return NutritionResolution(
        nutrition_estimation=estimate,
        available_toppings=[
            ToppingOption.model_validate({**topping, "is_selected": topping["topping_id"] in topping_ids})
            for topping in dish["toppings"]
        ],
    )
