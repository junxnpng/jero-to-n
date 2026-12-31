#!/usr/bin/env bash
# Tests of skills/making-slides: pytest with the python the skill is configured to use.
# Usage: skills/making-slides/tests/run.sh
# Exit codes: 0 pass, 77 skipped (no python configured: cfg.py python fails), other: fail.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && env pwd -P)"
export PYTHONDONTWRITEBYTECODE=1
if ! PY="$(python3 "$HERE/scripts/cfg.py" python 2>/dev/null)" || [ -z "$PY" ]; then
  echo "skip: no python configured for making-slides (python3 $HERE/scripts/cfg.py --check python)"
  exit 77
fi
if ! "$PY" -c 'import pytest' 2>/dev/null; then
  echo "skip: $PY has no pytest"
  exit 77
fi
cd "$HERE"
exec "$PY" -m pytest -q -rs -p no:cacheprovider --rootdir "$HERE" tests
