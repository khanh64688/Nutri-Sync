FROM ghcr.io/astral-sh/uv:0.13.13 AS uv
FROM python:3.12-slim

COPY --from=uv /uv /bin/uv
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY backend ./backend
RUN groupadd --system --gid 10001 nutrisync \
    && useradd --system --uid 10001 --gid 10001 nutrisync \
    && install -d -o nutrisync -g nutrisync /var/lib/nutrisync/uploads

USER nutrisync
EXPOSE 8000
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
