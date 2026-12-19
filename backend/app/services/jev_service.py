"""TypeSafe Jev recognition with catalogue-based questions and typed results."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Optional

from pydantic import ValidationError
from typesafe_sdk import AsyncTypeSafeClient, Choice, Image, Noul, RetryPolicy, SystemOneResponse

from backend.app.core.config import settings
from backend.app.data.catalogue import load_catalogue
from backend.app.models.schemas import (
    DishAlternative, PhotoAndDish, PhotoCheck, PortionAndToppings, TokenUsage,
)

logger = logging.getLogger("nutrisync.jev_service")

JevQuestions = dict[str, Choice | Noul]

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


class JevServiceError(Exception):
    """Jev could not produce a usable response for the requested operation."""


class JevAnswerError(JevServiceError):
    """Jev returned an answer outside the options we asked for, or a missing answer."""


# ==============================================================================
# Question builders (from nutrition_ref.json)
# ==============================================================================


def build_photo_and_dish_questions(catalogue: dict[str, dict]) -> JevQuestions:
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


def build_portion_and_toppings_questions(dish: dict) -> JevQuestions:
    """Call 2: portion vs the dish's standard serving, and one yes/no per topping of the dish."""
    grams = dish["base_portion"]["weight_gram"]
    questions: JevQuestions = {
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
        self.timeout_seconds = timeout_seconds
        self._client = client if client is not None else AsyncTypeSafeClient(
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

    async def ask(self, image_bytes: bytes, questions: JevQuestions) -> tuple[SystemOneResponse, float]:
        """Return (SystemOneResponse, latency_ms)."""
        start = time.perf_counter()
        async with asyncio.timeout(self.timeout_seconds):
            response = await self._client.system_one(
                state={STATE_KEY: Image(image_bytes)},
                questions=questions,
                model=self.model,
                extra_headers=IMAGE_HEADER,
            )
        latency_ms = round((time.perf_counter() - start) * 1000, 1)
        logger.info("Jev response model=%s latency_ms=%.1f", response.model, latency_ms)
        return response, latency_ms

    async def aclose(self) -> None:
        await self._client.aclose()


class JevService:
    """Recognize a prepared photo with the configured Jev model."""

    def __init__(self, catalogue: dict[str, dict] | None = None, *, client: JevClient | None = None):
        self._catalogue = catalogue if catalogue is not None else load_catalogue()
        self._client = client

    async def check_photo_and_dish(self, image_bytes: bytes, mime_type: str) -> PhotoAndDish:
        """Check photo usability and choose a catalogue dish or `other` in one call."""
        questions = build_photo_and_dish_questions(self._catalogue)
        response, latency_ms = await self._ask(image_bytes, mime_type, questions)
        parsed = parse_photo_and_dish(response, self._catalogue)
        is_food = parsed["is_food"] >= YES_THRESHOLD
        usable = is_food and parsed["usable_prob"] >= settings.JEV_IMAGE_MIN_SCORE
        quality = parsed["photo_quality"]
        issue = None
        if not is_food:
            issue = "not_food"
        elif not usable and quality != "usable":
            issue = quality

        dish_id = parsed["dish"]
        dish_score = parsed["dish_confidence"]
        probabilities = response.choices["dish"].probabilities
        try:
            result = PhotoAndDish(
                photo=PhotoCheck(
                    is_food=is_food,
                    food_score=parsed["is_food"],
                    is_usable=usable,
                    score=parsed["usable_prob"],
                    issue=issue,
                ),
                dish_id=dish_id,
                dish_score=dish_score,
                is_dish_confident=dish_id != OTHER_DISH and dish_score >= settings.JEV_DISH_MIN_SCORE,
                alternatives=[
                    DishAlternative(
                        dish_id=option,
                        dish_name=self._catalogue[option]["dish_name"],
                        score=probabilities[option],
                    )
                    for option in parsed["alternatives"]
                ],
                model=response.model,
                latency_ms=latency_ms,
                    usage=_reported_usage(response),
            )
        except ValidationError:
            raise JevAnswerError("Jev returned invalid photo or dish scores.") from None
        logger.info(
            "Jev photo and dish scores food=%.3f usable=%.3f dish=%.3f",
            result.photo.food_score, result.photo.score, result.dish_score,
        )
        return result

    async def portion_and_toppings(
        self, image_bytes: bytes, mime_type: str, dish_id: str,
    ) -> PortionAndToppings:
        """Recognize serving size and toppings for the given catalogue dish."""
        dish = self._catalogue.get(dish_id)
        if dish_id == OTHER_DISH or dish is None:
            raise JevServiceError("Jev portion recognition requires a catalogue dish ID.")
        questions = build_portion_and_toppings_questions(dish)
        response, latency_ms = await self._ask(image_bytes, mime_type, questions)
        parsed = parse_portion_and_toppings(response, dish)
        try:
            result = PortionAndToppings(
                portion=parsed["portion"],
                portion_score=parsed["portion_confidence"],
                topping_ids=parsed["toppings"],
                topping_scores=parsed["topping_probs"],
                model=response.model,
                latency_ms=latency_ms,
                usage=_reported_usage(response),
            )
        except ValidationError:
            raise JevAnswerError("Jev returned invalid portion or topping scores.") from None
        logger.info("Jev portion and topping scores portion=%.3f toppings=%s",
                    result.portion_score, result.topping_scores)
        return result

    async def _ask(
        self, image_bytes: bytes, mime_type: str, questions: JevQuestions,
    ) -> tuple[SystemOneResponse, float]:
        if not image_bytes or mime_type not in {"image/jpeg", "image/png"}:
            raise JevServiceError("Jev requires a prepared JPEG or PNG image.")
        try:
            if self._client is None:
                self._client = JevClient(
                    settings.TYPESAFE_API_KEY, settings.JEV_MODEL, settings.JEV_TIMEOUT_SECONDS,
                )
            return await self._client.ask(image_bytes, questions)
        except TimeoutError:
            raise JevServiceError("Jev request timed out.") from None
        except Exception as exc:
            raise JevServiceError(f"Jev request failed ({type(exc).__name__}).") from None

    async def aclose(self) -> None:
        if self._client is not None:
            await self._client.aclose()


def _reported_usage(response: SystemOneResponse) -> TokenUsage | None:
    usage = getattr(response, "usage", None)
    if usage is None:
        return None
    try:
        return TokenUsage.model_validate(usage, from_attributes=True)
    except ValidationError:
        return None
