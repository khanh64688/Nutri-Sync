"""Run a foreground Uvicorn server with a local shutdown command."""

import argparse
import asyncio
import sys
from contextlib import suppress
from pathlib import Path
from uuid import uuid4

import uvicorn


def _owns_marker(marker: Path, run_id: str) -> bool:
    try:
        return marker.read_text(encoding="ascii") == run_id
    except FileNotFoundError:
        return False


async def _watch_for_stop(server: uvicorn.Server, marker: Path) -> None:
    while not server.started:
        await asyncio.sleep(0.1)

    run_id = uuid4().hex
    marker.write_text(run_id, encoding="ascii")
    try:
        while _owns_marker(marker, run_id):
            await asyncio.sleep(0.2)
        server.should_exit = True
    finally:
        if _owns_marker(marker, run_id):
            marker.unlink(missing_ok=True)


async def _serve(port: int, marker: Path) -> int:
    server = uvicorn.Server(uvicorn.Config("backend.app.main:app", host="127.0.0.1", port=port))
    watcher = asyncio.create_task(_watch_for_stop(server, marker))
    try:
        await server.serve()
    finally:
        watcher.cancel()
        with suppress(asyncio.CancelledError):
            await watcher
    return 0 if server.started else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("start", "stop"))
    parser.add_argument("port", type=int)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")

    marker = Path(sys.prefix) / f".nutrisync-backend-{args.port}.running"
    if args.action == "stop":
        try:
            marker.unlink()
        except FileNotFoundError:
            print(f"No NutriSync backend is registered on port {args.port}.")
        else:
            print(f"Shutdown requested for the NutriSync backend on port {args.port}.")
        return 0
    try:
        return asyncio.run(_serve(args.port, marker))
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
