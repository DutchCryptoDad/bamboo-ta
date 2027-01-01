#!/usr/bin/env bash
set -Eeuo pipefail

repository_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$repository_root"

if [[ -n "${BAMBOO_TA_PYTHON:-}" ]]; then
    python_bin="$BAMBOO_TA_PYTHON"
elif [[ -x "$repository_root/.venv/bin/python" ]]; then
    python_bin="$repository_root/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
    python_bin="$(command -v python3)"
elif command -v python >/dev/null 2>&1; then
    python_bin="$(command -v python)"
else
    echo "Release check failed: no Python interpreter was found." >&2
    exit 1
fi

if ! "$python_bin" -c "import build, mypy, pytest, twine" >/dev/null 2>&1; then
    echo "Release check failed: development dependencies are missing." >&2
    echo "Install them with: $python_bin -m pip install -e '.[dev]'" >&2
    exit 1
fi

release_check_temp="$(mktemp -d /tmp/bamboo-ta-release-check.XXXXXX)"
cleanup() {
    if [[ -d "$release_check_temp" && "$(basename -- "$release_check_temp")" == bamboo-ta-release-check.* ]]; then
        rm -rf -- "$release_check_temp"
    fi
}
trap cleanup EXIT

step() {
    printf '\n[%s] %s\n' "$1" "$2"
}

step 1 "Environment and package version"
"$python_bin" --version
"$python_bin" -m pip check
checkout_version="$("$python_bin" -c 'import bamboo_ta; print(bamboo_ta.__version__)')"
printf 'Bamboo-TA checkout version: %s\n' "$checkout_version"

step 2 "Full deterministic and property test suite"
BAMBOO_TA_HYPOTHESIS_PROFILE=ci "$python_bin" -m pytest -q

step 3 "Authoritative calculation baselines"
"$python_bin" tools/indicator_baselines.py compare
"$python_bin" tools/research_baselines.py
"$python_bin" tools/research_guide.py --check

"$python_bin" tools/validation_pilot.py --output "$release_check_temp/validation"

step 4 "Focused and complete indicator execution"
"$python_bin" tools/test_indicator.py relative_strength_index 1d
"$python_bin" tools/test_all_indicators.py 1d
PYTHONWARNINGS=error "$python_bin" tools/test_all_indicators.py 1d

step 5 "Docstring and executable-example contracts"
"$python_bin" tools/validate_indicator_docstrings.py
"$python_bin" tools/validate_indicator_examples.py

step 6 "Human-readable indicator value export"
"$python_bin" tools/export_indicator_values.py

step 7 "Quick runtime and memory benchmark"
"$python_bin" tools/benchmark_indicators.py run \
    --profile quick \
    --artifact-kind checkout \
    --output "$release_check_temp/benchmark.json"

step 8 "Generated typing metadata and Python compilation"
"$python_bin" tools/generate_type_stubs.py --check
"$python_bin" -m compileall -q \
    bamboo_ta tests tools download-data.py
git diff --check

step 9 "Build and inspect the pure-Python wheel"
"$python_bin" -m build --wheel --outdir "$release_check_temp/dist"
"$python_bin" -m twine check "$release_check_temp"/dist/*.whl

wheel_files=("$release_check_temp"/dist/*.whl)
if [[ ${#wheel_files[@]} -ne 1 || ! -f "${wheel_files[0]}" ]]; then
    echo "Release check failed: expected exactly one wheel artifact." >&2
    exit 1
fi
expected_stub_count="$(find bamboo_ta -name '*.pyi' -type f | wc -l | tr -d ' ')"
"$python_bin" - "${wheel_files[0]}" "${expected_stub_count}" <<'PY'
import sys
import zipfile

with zipfile.ZipFile(sys.argv[1]) as wheel:
    names = set(wheel.namelist())
expected_stub_count = int(sys.argv[2])
required = {"bamboo_ta/CHANGELOG.md", "bamboo_ta/py.typed", "bamboo_ta/__init__.pyi", "bamboo_ta/accessor.pyi", "bamboo_ta/strategy.pyi"}
missing = sorted(required.difference(names))
indicator_stubs = [name for name in names if name.startswith("bamboo_ta/") and name.endswith(".pyi")]
if missing:
    raise SystemExit(f"Wheel metadata is incomplete; missing: {', '.join(missing)}")
if len(indicator_stubs) != expected_stub_count:
    raise SystemExit(f"Wheel contains {len(indicator_stubs)} typing stubs; expected {expected_stub_count}")
print(f"Wheel typing metadata: {len(indicator_stubs)} stub files plus py.typed")
PY

step 10 "Install and test the wheel outside the checkout"
"$python_bin" -m venv "$release_check_temp/smoke"
smoke_python="$release_check_temp/smoke/bin/python"
"$smoke_python" -m pip install "${wheel_files[0]}"

cd "$release_check_temp"
installed_version="$("$smoke_python" -c 'import importlib.metadata; print(importlib.metadata.version("bamboo-ta"))')"
if [[ "$installed_version" != "$checkout_version" ]]; then
    echo "Release check failed: checkout version $checkout_version != installed version $installed_version." >&2
    exit 1
fi
printf 'Installed Bamboo-TA version: %s\n' "$installed_version"
"$smoke_python" - <<'PYTHON'
import bamboo_ta as bta
from pathlib import Path

changelog = Path(bta.__file__).with_name("CHANGELOG.md").read_text(encoding="utf-8")
if f"## [{bta.__version__}]" not in changelog:
    raise SystemExit("Installed changelog does not cover this version")
PYTHON
export BAMBOO_TA_HOME="$release_check_temp/browser"
"$release_check_temp/smoke/bin/bta-start-here" --help >/dev/null
"$release_check_temp/smoke/bin/bta-start-here" --search rsi >/dev/null
"$release_check_temp/smoke/bin/start-here" --run rsi --set length=7 --export "$release_check_temp/rsi.csv" >/dev/null
test -s "$release_check_temp/rsi.csv"
"$smoke_python" -m bamboo_ta.start_here --check rsi
"$smoke_python" -m bamboo_ta.start_here --example research.expected_shortfall --save "$release_check_temp/example.py" >/dev/null
"$smoke_python" "$release_check_temp/example.py"
"$release_check_temp/smoke/bin/bta-test-indicators" relative_strength_index 1d
"$release_check_temp/smoke/bin/bta-test-all-indicators" 1d

printf '\nRelease check passed for Bamboo-TA %s.\n' "$checkout_version"
