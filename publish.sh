#!/usr/bin/env bash
# Keep the release manager outside the installed library.
set -Eeuo pipefail
cd "$(dirname -- "$0")"
if [[ -n "${BAMBOO_TA_PYTHON:-}" ]]; then
    python_bin="$BAMBOO_TA_PYTHON"
elif [[ -x .venv/bin/python ]]; then
    python_bin=.venv/bin/python
else
    python_bin=python3
fi
exec "$python_bin" -I -B tools/publish.py "$@"
