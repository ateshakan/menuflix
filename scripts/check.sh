#!/usr/bin/env bash
# The quality gate. Run it before every commit; the pre-commit hook runs it for you.
#   ruff check         mistakes and style (unused imports, wrong import order, ...)
#   ruff format        the code layout (fix it with: uv run ruff format)
#   pyrefly            types: a wrong argument or a typo in a name, before you run anything
#   pytest             the tests
set -euo pipefail
cd "$(dirname "$0")/.."
uv run ruff check
uv run ruff format --check
uv run pyrefly check
uv run pytest
