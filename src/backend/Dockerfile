FROM ghcr.io/astral-sh/uv:0.9.30@sha256:538e0b39736e7feae937a65983e49d2ab75e1559d35041f9878b7b7e51de91e4 AS uv

FROM python:3.13-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3 AS python

ENV UV_COMPILE_BYTECODE=1 \
  UV_LINK_MODE=copy \
  UV_NO_DEV=1 \
  UV_PYTHON_DOWNLOADS=0

FROM python AS builder

RUN apt-get update && apt-get install -y --no-install-recommends \
  build-essential \
  git \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN --mount=from=uv,source=/uv,target=/usr/local/bin/uv \
  --mount=type=cache,target=/root/.cache/uv \
  --mount=type=bind,source=uv.lock,target=uv.lock \
  --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
  uv sync --frozen --no-install-workspace --no-dev

FROM python AS runtime

RUN apt-get update && apt-get install -y --no-install-recommends \
  graphviz \
  && rm -rf /var/lib/apt/lists/*

RUN groupadd --system --gid 999 nonroot \
  && useradd --system --uid 999 --gid 999 --create-home nonroot

ENV PATH="/app/.venv/bin:$PATH"
ENV DATA_DIR="/data"
ENV PLUGIN_DIR="/plugins"

COPY --chmod=755 src/backend/entrypoint.sh /entrypoint.sh
COPY --from=data / /data/

WORKDIR /app

COPY --from=builder --chown=nonroot:nonroot /app/.venv /app/.venv

COPY --chown=nonroot:nonroot src/backend /app/src/backend
COPY --chown=nonroot:nonroot src/ocelescope /app/src/ocelescope

RUN --mount=from=uv,source=/uv,target=/usr/local/bin/uv \
  --mount=type=cache,target=/root/.cache/uv \
  --mount=type=bind,source=uv.lock,target=uv.lock \
  --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
  uv sync --frozen --no-dev --all-packages

USER root
ENTRYPOINT ["/entrypoint.sh"]
CMD ["ocelescope-backend", "serve", "--host", "0.0.0.0", "--port", "8000"]
