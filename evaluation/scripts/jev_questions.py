"""Jev (TypeSafe AI) questions built from the catalogue, answer parsing, and a thin client.

Prototype of the jev-service design for the TASK-1.5 validation (ADR 0008). TASK-1.6 moves the
builders into backend/app/services/jev_service.py and this module imports them from there.

- Call 1 (`photo_and_dish`): is it food (yes/no), is the photo usable, which catalogue dish
  (or `other`).
- Call 2 (`portion_and_toppings`): portion vs the dish's standard serving, and one yes/no per
  topping of that dish.

The photo is sent once in `state` as `photo` and questions refer to it as `photo`. Images need
the `TypeSafe-Danger-Zone-Images: true` header (the SDK does not add it).
"""

from __future__ import annotations

import time
from typing import Any, Optional

from typesafe_sdk import AsyncTypeSafeClient, Choice, Image, Noul, RetryPolicy

IMAGE_HEADER = {"TypeSafe-Danger-Zone-Images": "true"}
STATE_KEY = "photo"
OTHER_DISH = "other"
TOPPING_PREFIX = "topping__"
YES_THRESHOLD = 0.5
N_ALTERNATIVES = 3

QUALITY_CRITERIA = {
    "usable": "Sharp, well lit, and one dish is clearly visible.",
    "blurry": "Out of focus or motion-blurred; the food is hard to make out.",
    "dark": "Too dark or too overexposed to see the food.",
    "multiple_dishes": "Several different dishes are in the frame with no single main dish.",
}

PORTION_CRITERIA = {
    "small": "Clearly smaller than a standard serving (about 80% of it or less).",
    "standard": "About one standard serving.",
    "large": "Clearly larger than a standard serving (about 130% of it or more).",
}


class JevAnswerError(Exception):
    """Jev returned an answer outside the options we asked for, or a missing answer."""


# ==============================================================================
# Question builders (from nutrition_ref.json)
# ==============================================================================


def build_photo_and_dish_questions(catalogue: dict[str, dict]) -> dict[str, Any]:
    """Call 1: food? usable photo? which dish (every catalogue dish_id + `other`)?"""
    dish_criteria: dict[str, str] = {
        dish_id: f"{dish['dish_name']}: {dish['description']}" for dish_id, dish in catalogue.items()
    }
    dish_criteria[OTHER_DISH] = "Any other dish or food that is not in this list, or no food at all."
    return {
        "is_food": Noul(instructions=f"Is `{STATE_KEY}` a photo of a meal, dish or drink?"),
        "photo_quality": Choice(
            instructions=f"How usable is `{STATE_KEY}` for recognizing the dish in it?",
            criteria=QUALITY_CRITERIA,
        ),
        "dish": Choice(
            instructions=(
                f"Which Vietnamese dish is the main dish in `{STATE_KEY}`? "
                f"Pick `{OTHER_DISH}` if it is none of the listed dishes."
            ),
            criteria=dish_criteria,
        ),
    }


def build_portion_and_toppings_questions(dish: dict) -> dict[str, Any]:
    """Call 2: portion vs the dish's standard serving, and one yes/no per topping of the dish."""
    grams = dish["base_portion"]["weight_gram"]
    questions: dict[str, Any] = {
        "portion": Choice(
            instructions=(
                f"`{STATE_KEY}` shows {dish['dish_name']}. A standard serving is about {grams} g. "
                "How big is the portion in the photo?"
            ),
            criteria=PORTION_CRITERIA,
        )
    }
    for topping in dish["toppings"]:
        questions[f"{TOPPING_PREFIX}{topping['topping_id']}"] = Noul(
            instructions=(
                f"Does the {dish['dish_name']} in `{STATE_KEY}` include {topping['name']} "
                f"({topping['topping_id']})?"
            )
        )
    return questions


# ==============================================================================
# Answer parsing (works on SystemOneResponse or any object with .nouls / .choices)
# ==============================================================================


def _get(mapping: dict, name: str) -> Any:
    if name not in mapping:
        raise JevAnswerError(f"Jev returned no answer for '{name}'")
    return mapping[name]


def parse_photo_and_dish(response: Any, catalogue: dict[str, dict]) -> dict:
    is_food = _get(response.nouls, "is_food").noul
    quality = _get(response.choices, "photo_quality")
    dish = _get(response.choices, "dish")
    if quality.choice not in QUALITY_CRITERIA:
        raise JevAnswerError(f"photo_quality '{quality.choice}' is not an option")
    if dish.choice != OTHER_DISH and dish.choice not in catalogue:
        raise JevAnswerError(f"dish '{dish.choice}' is not in the catalogue")
    ranked = sorted(dish.probabilities.items(), key=lambda kv: kv[1], reverse=True)
    alternatives = [k for k, _ in ranked if k not in (dish.choice, OTHER_DISH) and k in catalogue]
    return {
        "is_food": is_food,
        "photo_quality": quality.choice,
        "usable_prob": quality.probabilities.get("usable", 0.0),
        "quality_probs": dict(quality.probabilities),
        "dish": dish.choice,
        "dish_confidence": dish.confidence,
        "dish_probs": dict(ranked[:10]),
        "alternatives": alternatives[:N_ALTERNATIVES],
    }


def parse_portion_and_toppings(response: Any, dish: dict) -> dict:
    portion = _get(response.choices, "portion")
    if portion.choice not in PORTION_CRITERIA:
        raise JevAnswerError(f"portion '{portion.choice}' is not an option")
    topping_probs = {
        t["topping_id"]: _get(response.nouls, f"{TOPPING_PREFIX}{t['topping_id']}").noul
        for t in dish["toppings"]
    }
    return {
        "portion": portion.choice,
        "portion_confidence": portion.confidence,
        "portion_probs": dict(portion.probabilities),
        "topping_probs": topping_probs,
        "toppings": [t for t, p in topping_probs.items() if p >= YES_THRESHOLD],
    }


# ==============================================================================
# Client
# ==============================================================================


class JevClient:
    """Thin async wrapper: one photo + questions per request, latency measured, no retries."""

    def __init__(
        self,
        api_key: str,
        model: str,
        timeout_seconds: float,
        client: Optional[Any] = None,
    ):
        self.model = model
        self._client = client or AsyncTypeSafeClient(
            api_key=api_key,
            model=model,
            timeout=timeout_seconds,
            retry=RetryPolicy(max_retries=0),
        )

    async def available_models(self) -> list[dict]:
        """The account's models: name, description, release_date (free, no tokens)."""
        response = await self._client.models.list()
        return [
            {
                "name": m.name,
                "description": getattr(m, "description", None),
                "release_date": getattr(m, "release_date", None),
            }
            for m in response.models
        ]

    async def ask(self, image_bytes: bytes, questions: dict[str, Any]) -> tuple[Any, float]:
        """Return (SystemOneResponse, latency_ms)."""
        start = time.perf_counter()
        response = await self._client.system_one(
            state={STATE_KEY: Image(image_bytes)},
            questions=questions,
            model=self.model,
            extra_headers=IMAGE_HEADER,
        )
        return response, round((time.perf_counter() - start) * 1000, 1)

    async def aclose(self) -> None:
        await self._client.aclose()
