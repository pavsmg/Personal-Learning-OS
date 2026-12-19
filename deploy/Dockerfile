# The learning-os MCP server, served over HTTP (decisions.md #87, #88).
# Build from the repository root: docker build -f deploy/Dockerfile .
# Three stages: `build` installs the locked dependencies, `test` runs the
# offline suite (a failing test fails the build), `runtime` is the small,
# non-root image that runs.

FROM ghcr.io/astral-sh/uv:0.12.10 AS uv

FROM python:3.14-slim AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never UV_PYTHON=/usr/local/bin/python3
WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/src ./src
RUN uv sync --frozen --no-dev --no-editable

FROM build AS test
# The suite needs the dev group and the tutor skill (tests/test_agent_boundary.py);
# real-vault tests skip, there is no vault in the build.
RUN uv sync --frozen
COPY skills /app/skills
COPY backend/tests ./tests
RUN VAULT_PATH=/nonexistent uv run --frozen pytest -q -p no:cacheprovider && touch /tests-passed

FROM python:3.14-slim AS runtime
# Ties the runtime to the test stage, so BuildKit can't skip the tests.
COPY --from=test /tests-passed /tests-passed
RUN useradd --uid 10001 --user-group --no-create-home --shell /usr/sbin/nologin learning \
 && mkdir -p /app/backend/data /app/backend/logs /vault \
 && chown learning:learning /app/backend/data /app/backend/logs /vault
COPY --from=build /app/backend/.venv /app/backend/.venv
WORKDIR /app/backend
ENV PATH=/app/backend/.venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VAULT_PATH=/vault \
    MCP_HOST=0.0.0.0 \
    MCP_PORT=8765
USER learning
EXPOSE 8765
CMD ["learning-os-mcp", "--http"]
