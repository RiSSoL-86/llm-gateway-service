FROM ghcr.io/astral-sh/uv:0.11.17 AS uv

FROM python:3.14-slim

COPY --from=uv /uv /uvx /bin/

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    PORT=8080
WORKDIR /aws
COPY pyproject.toml uv.lock ./
COPY cdk/pyproject.toml cdk/
COPY scripts/pyproject.toml scripts/
COPY layers/common layers/common
COPY servers/mock_open_router/pyproject.toml servers/mock_open_router/
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --package mock-open-router
COPY servers/mock_open_router servers/mock_open_router

WORKDIR /aws/servers/mock_open_router
RUN useradd --uid 1000 --create-home app
USER app
EXPOSE 8080
CMD ["sh", "-c", "exec uvicorn app:app --host 0.0.0.0 --port \"$PORT\" --workers \"$(nproc)\" --no-access-log --timeout-keep-alive 75"]
