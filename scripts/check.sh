#!/usr/bin/env bash
# Local gate: same checks as CI. Set CHECK_WEB=0 to skip the frontend build.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "== ruff =="
python -m ruff check .

echo "== pytest =="
PYTHONPATH=src python -m pytest -q

if [[ "${CHECK_WEB:-1}" == "1" && -f web/package-lock.json ]] && command -v npm >/dev/null 2>&1; then
  echo "== web typecheck + build =="
  npm --prefix web run build
else
  echo "== web checks skipped =="
fi

echo "ALL CHECKS PASSED"
