"""Check that the configured Jev model answers one photo request."""

import argparse
import asyncio

from backend.app.core.config import settings
from backend.app.data.catalogue import load_catalogue
from backend.app.services import jev_service
from evaluation.scripts import common

TIMEOUT_SECONDS = 20.0


async def _check(image: bytes, catalogue: dict) -> tuple[dict, float, str]:
    questions = jev_service.build_photo_and_dish_questions(catalogue)
    client = jev_service.JevClient(settings.TYPESAFE_API_KEY, settings.JEV_MODEL, TIMEOUT_SECONDS)
    try:
        response, latency_ms = await client.ask(image, questions)
        result = jev_service.parse_photo_and_dish(response, catalogue)
        return result, latency_ms, getattr(response, "model", None) or settings.JEV_MODEL
    finally:
        await client.aclose()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="prepare the photo without calling Jev")
    parser.add_argument("--yes", action="store_true", help="skip confirmation for the billed request")
    args = parser.parse_args(argv)

    sample = common.load_split("tune")[0]
    photo = common.prepare_image(common.sample_image_bytes(sample))
    catalogue = load_catalogue()
    estimate = common.estimate_cost(f"typesafe:{settings.JEV_MODEL}", "jev_call1", 1, common.load_prices())
    print(f"Jev {settings.JEV_MODEL} | {sample['sample_id']} | 1 request | estimated {common.fmt_usd(estimate)}")
    if args.dry_run:
        print("Dry run. No API calls made.")
        return 0
    key = settings.TYPESAFE_API_KEY.strip()
    if not key or key == "your_typesafe_api_key_here":
        print("Set TYPESAFE_API_KEY in .env first.")
        return 1
    if not common.confirm_billed(args.yes):
        return 0

    try:
        result, latency_ms, model = asyncio.run(_check(photo.data, catalogue))
    except Exception as exc:
        status = getattr(exc, "status_code", None)
        detail = f"HTTP {status}" if status is not None else type(exc).__name__
        print(f"Jev check failed ({detail}).")
        return 1

    print(f"Jev OK | {model} | {latency_ms:.0f} ms")
    print(f"Predicted {result['dish']} | expected {sample['true_dish_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
