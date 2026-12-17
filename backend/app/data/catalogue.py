"""Load dish reference data indexed by catalogue ID."""

import json
from collections.abc import Iterable
from pathlib import Path

from backend.app.core.config import settings


def load_catalogue(path: Path | None = None) -> dict[str, dict]:
    data = json.loads((path or settings.NUTRITION_REF_PATH).read_text(encoding="utf-8"))
    return {dish["dish_id"]: dish for dish in data["dishes"]}


def valid_toppings(
    dish_id: str | None, topping_ids: Iterable[str], catalogue: dict[str, dict],
) -> list[str]:
    """Keep the selected dish's topping IDs and preserve their first occurrence."""
    if dish_id is None or dish_id not in catalogue:
        return []
    allowed = {topping["topping_id"] for topping in catalogue[dish_id]["toppings"]}
    return list(dict.fromkeys(topping for topping in topping_ids if topping in allowed))
