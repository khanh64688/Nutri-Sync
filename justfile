# NutriSync task runner. Run `just` to list recipes.
# Python deps and the .venv are managed by uv (pyproject.toml + uv.lock).

set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

# List available recipes
default:
    @just --list

# Create/refresh .venv from uv.lock (runtime + dev deps)
setup:
    uv sync

# Run offline tests (no real API calls). Extra args go to pytest, e.g. `just test -k fallback`
test *args:
    uv run pytest {{args}}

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
