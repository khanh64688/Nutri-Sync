# NutriSync task runner. Run `just` to list recipes.
# Python deps and the .venv are managed by uv (pyproject.toml + uv.lock).

set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

# List available recipes
default:
    @just --list

# Create/refresh .venv from uv.lock (runtime + dev deps)
setup:
    uv sync

# Start the local backend. Use `just backend 8001` for a different port.
backend port="8000":
    uv run python -m backend.dev_server start {{quote(port)}}

# Stop the backend started by `just backend` on the same port.
backend-stop port="8000":
    uv run python -m backend.dev_server stop {{quote(port)}}

# Start the frontend development server. Use `just frontend 3001` for another port.
frontend port="3000":
    npm --prefix frontend run dev -- --port {{quote(port)}}

# Build the backend Docker image using the build cache.
docker-build:
    docker compose build backend

# Rebuild the backend Docker image without the build cache.
docker-rebuild:
    docker compose build --no-cache backend

# Pull the PostgreSQL image configured in compose.yaml.
docker-pull-db:
    docker compose pull db

# Start the Compose stack in the background. Use `just docker-up --build` to build first.
docker-up *args:
    docker compose up -d {{args}}

# Stop and remove Compose containers while preserving data volumes.
docker-down:
    docker compose down

# Run offline tests (no real API calls). Extra args go to pytest, e.g. `just test -k fallback`
test *args:
    uv run pytest {{args}}

# Measure offline backend coverage and enforce the 80% minimum.
test-coverage:
    uv run pytest --cov --cov-report=term-missing --cov-fail-under=80

# Run live tests that call real, BILLED VLM APIs (needs keys in .env)
test-live *args:
    uv run pytest -m live {{args}}

# Show which primary/fallback models and timeouts the engine will use (no keys printed)
vlm-config:
    uv run python -c "from backend.app.services.vlm_engine import vlm_engine as e; print('primary :', e.primary.provider_id, e.primary_timeout_seconds, 's'); print('fallback:', e.fallback.provider_id, e.fallback_timeout_seconds, 's', '(enabled)' if e.fallback_enabled else '(disabled)')"

# TASK-1.4: VLM check on 10 benchmark photos. BILLED - asks first; `--dry-run` makes no calls
eval-vlm *args:
    uv run python -m evaluation.scripts.test_vlm_standalone {{args}}

# TASK-1.5: Jev vs VLM on the 30 tune photos, suggests thresholds. BILLED - asks first; `--dry-run` makes no calls
eval-jev *args:
    uv run python -m evaluation.scripts.compare_jev_vs_vlm {{args}}

# TASK-4.1: compare both modes on held-out test images. --dry-run makes no API calls.
eval-benchmark *args:
    uv run python -m evaluation.scripts.run_benchmark {{args}}

# TASK-4.2: reproduce final statistics and charts from saved results (offline).
report-charts *args:
    uv run python -m evaluation.scripts.generate_report_charts {{args}}

# Send one billed photo request to Jev after confirmation. `--dry-run` makes no calls.
check-jev *args:
    uv run python -m evaluation.scripts.check_jev {{args}}

# Add a runtime dependency, e.g. `just add fastapi`
add +packages:
    uv add {{packages}}

# Add a dev-only dependency, e.g. `just add-dev ruff`
add-dev +packages:
    uv add --dev {{packages}}

# Upgrade all dependencies within pyproject.toml constraints and re-sync
upgrade:
    uv lock --upgrade
    uv sync
