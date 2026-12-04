#!/usr/bin/env bash
#
# Build and smoke-test compiled bamboo-ta wheels on a native macOS host.
#
# Default: build CPython 3.10-3.14 wheels for both Apple Silicon and Intel
# when running on Apple Silicon. Intel build hosts produce Intel wheels only.
# Apple Silicon only override:
#   MACOS_ARCHS=arm64 ./MACOS-CREATE-WHEELS.sh
# One interpreter during development:
#   MACOS_BUILD="cp314-macosx_*" ./MACOS-CREATE-WHEELS.sh
#
# Local cibuildwheel releases require the matching universal2 CPython
# installers from python.org under /Library/Frameworks/Python.framework.
#
# Output:
#   wheelhouse/macos/<version>/wheels/*.whl
#   wheelhouse/macos/<version>/package/*.zip

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VERSION_FILE="${REPO_DIR}/bamboo_ta/__version__.py"
VERSION="$(sed -nE "s/^__version__[[:space:]]*=[[:space:]]*['\"]([^'\"]+)['\"].*/\1/p" "${VERSION_FILE}" | head -n 1)"
HOST_PYTHON="${HOST_PYTHON:-python3}"
MACOS_BUILD="${MACOS_BUILD:-cp310-macosx_* cp311-macosx_* cp312-macosx_* cp313-macosx_* cp314-macosx_*}"
HOST_ARCH="$(uname -m)"
if [[ -z "${MACOS_ARCHS:-}" ]]; then
  if [[ "${HOST_ARCH}" == "arm64" ]]; then
    MACOS_ARCHS="arm64 x86_64"
  else
    MACOS_ARCHS="x86_64"
  fi
fi
CIBUILDWHEEL_SPEC="${CIBUILDWHEEL_SPEC:-cibuildwheel>=4,<5}"
OUTPUT_ROOT="${MACOS_OUTPUT_ROOT:-${REPO_DIR}/wheelhouse/macos/${VERSION}}"
WHEEL_DIR="${OUTPUT_ROOT}/wheels"
PACKAGE_DIR="${OUTPUT_ROOT}/package"
EXPECTED_TYPING_COUNT="$(find "${REPO_DIR}/bamboo_ta" -name '*.pyi' -type f | wc -l | tr -d ' ')"

fail() {
  echo "ERROR: $*" >&2
  exit 1
}

if [[ "$(uname -s)" != "Darwin" ]]; then
  fail "macOS wheels must be built on macOS, not $(uname -s)."
fi

if [[ -z "${VERSION}" ]]; then
  fail "could not read the package version from ${VERSION_FILE}."
fi

if ! command -v "${HOST_PYTHON}" >/dev/null 2>&1; then
  fail "host Python '${HOST_PYTHON}' was not found. Set HOST_PYTHON to a Python 3 executable."
fi

if ! command -v xcode-select >/dev/null 2>&1 || ! xcode-select -p >/dev/null 2>&1; then
  fail "Xcode Command Line Tools are required. Install them with: xcode-select --install"
fi

if ! command -v zip >/dev/null 2>&1 || ! command -v unzip >/dev/null 2>&1; then
  fail "the macOS zip and unzip commands are required."
fi

if [[ "${HOST_ARCH}" == "arm64" && " ${MACOS_ARCHS} " == *" x86_64 "* ]]; then
  if ! /usr/bin/arch -x86_64 /usr/bin/true >/dev/null 2>&1; then
    fail "x86_64 wheels on Apple Silicon require Rosetta 2. Install Rosetta or use MACOS_ARCHS=arm64."
  fi
fi

missing_frameworks=""
for python_minor in 3.10 3.11 3.12 3.13 3.14; do
  python_tag="cp$(echo "${python_minor}" | tr -d '.')"
  case "${MACOS_BUILD}" in
    *"${python_tag}-macosx_"*)
      framework_python="/Library/Frameworks/Python.framework/Versions/${python_minor}/bin/python${python_minor}"
      if [[ ! -x "${framework_python}" ]]; then
        missing_frameworks="${missing_frameworks}\n- CPython ${python_minor}: https://www.python.org/downloads/macos/"
      fi
      ;;
  esac
done
if [[ -n "${missing_frameworks}" ]]; then
  echo "ERROR: local portable builds require the requested official python.org framework installations:" >&2
  printf '%b\n' "${missing_frameworks}" >&2
  echo "Install them with ./MACOS-INSTALL-BUILD-PREREQUISITES.sh, or install the universal2 packages manually, then rerun this script." >&2
  exit 1
fi

if [[ "${ALLOW_DIRTY:-0}" != "1" ]] && [[ -n "$(git -C "${REPO_DIR}" status --porcelain)" ]]; then
  fail "the repository is not clean. Commit the release contents or rerun deliberately with ALLOW_DIRTY=1."
fi

if [[ -e "${OUTPUT_ROOT}" ]]; then
  fail "output already exists at ${OUTPUT_ROOT}. Move or remove it before rebuilding this version."
fi

TEMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/bamboo-ta-macos-wheel.XXXXXX")"
cleanup() {
  rm -rf "${TEMP_ROOT}"
}
trap cleanup EXIT INT TERM

echo "Creating isolated cibuildwheel environment ..."
"${HOST_PYTHON}" -m venv "${TEMP_ROOT}/venv"
BOOTSTRAP_PYTHON="${TEMP_ROOT}/venv/bin/python"
"${BOOTSTRAP_PYTHON}" -m pip install --upgrade pip "${CIBUILDWHEEL_SPEC}"

mkdir -p "${WHEEL_DIR}" "${PACKAGE_DIR}"

export CIBW_BUILD="${MACOS_BUILD}"
export CIBW_ARCHS_MACOS="${MACOS_ARCHS}"
export CIBW_ENVIRONMENT_MACOS="${CIBW_ENVIRONMENT_MACOS:-} BAMBOO_TA_BUILD_COMPILED=1"
export CIBW_TEST_COMMAND_MACOS='python -c "import importlib, bamboo_ta, pandas; module = importlib.import_module(\"bamboo_ta.trend.adaptive_supertrend\"); assert module.__file__.endswith(\".so\"), module.__file__; print(bamboo_ta.__version__, pandas.__version__, module.__file__)" && bta-start-here --help && bta-test-indicators relative_strength_index 1d && PYTHONWARNINGS=error bta-test-all-indicators 1d'

echo "Building bamboo-ta ${VERSION} macOS wheels"
echo "Build selector: ${CIBW_BUILD}"
echo "Architectures: ${CIBW_ARCHS_MACOS}"
echo "Output: ${WHEEL_DIR}"

"${BOOTSTRAP_PYTHON}" -m cibuildwheel \
  --platform macos \
  --output-dir "${WHEEL_DIR}" \
  "${REPO_DIR}"

shopt -s nullglob
wheels=("${WHEEL_DIR}"/*.whl)
if [[ ${#wheels[@]} -eq 0 ]]; then
  fail "cibuildwheel completed without producing a wheel."
fi

echo "Inspecting compiled wheel contents and creating ZIP deliverables ..."
for wheel_path in "${wheels[@]}"; do
  wheel_name="$(basename "${wheel_path}")"
  case "${wheel_name}" in
    *-macosx_*.whl) ;;
    *) fail "wheel does not have a macOS platform tag: ${wheel_name}" ;;
  esac

  extension_count="$(unzip -Z1 "${wheel_path}" | awk '/^bamboo_ta\/.*\.so$/ { count++ } END { print count + 0 }')"
  if [[ "${extension_count}" -eq 0 ]]; then
    fail "wheel contains no compiled bamboo_ta extension modules: ${wheel_name}"
  fi

  typing_count="$(unzip -Z1 "${wheel_path}" | awk '/^bamboo_ta\/.*\.pyi$/ { count++ } END { print count + 0 }')"
  typed_marker_count="$(unzip -Z1 "${wheel_path}" | awk '$0 == "bamboo_ta/py.typed" { count++ } END { print count + 0 }')"
  if [[ "${typing_count}" -ne "${EXPECTED_TYPING_COUNT}" ]] || [[ "${typed_marker_count}" -ne 1 ]]; then
    fail "wheel typing metadata is incomplete: ${wheel_name}"
  fi

  unexpected_sources="$(
    unzip -Z1 "${wheel_path}" | awk '
      /^bamboo_ta\/.*\.py$/ &&
      $0 !~ /(^|\/)__init__\.py$/ &&
      $0 != "bamboo_ta/__version__.py" &&
      $0 != "bamboo_ta/start_here.py" &&
      $0 != "bamboo_ta/test_indicators.py" &&
      $0 != "bamboo_ta/test_all_indicators.py" &&
      $0 != "bamboo_ta/testing.py" { print }
    '
  )"
  if [[ -n "${unexpected_sources}" ]]; then
    echo "${unexpected_sources}" >&2
    fail "wheel contains unexpected Python implementation sources: ${wheel_name}"
  fi

  python_tag="$(echo "${wheel_name}" | awk -F- '{print $3}')"
  platform_tag="$(echo "${wheel_name}" | sed -E 's/^[^-]+-[^-]+-[^-]+-[^-]+-//; s/\.whl$//')"
  readme_path="${PACKAGE_DIR}/README_${python_tag}_${platform_tag}.txt"
  zip_path="${PACKAGE_DIR}/bamboo_ta_${VERSION}_${python_tag}_${platform_tag}.zip"

  cat >"${readme_path}" <<EOF
Package: bamboo-ta
Version: ${VERSION}
Python: ${python_tag}
Platform: ${platform_tag}

This archive contains:
- ${wheel_name}
- $(basename "${readme_path}")

Install:
  python -m pip install ${wheel_name}

Quick test:
  python -c "import bamboo_ta; print(bamboo_ta.__version__)"
EOF

  zip -q -j "${zip_path}" "${wheel_path}" "${readme_path}"
  echo "Verified ${wheel_name}: ${extension_count} compiled modules, ${typing_count} stub files, and py.typed"
  echo "Created ${zip_path}"
done
shopt -u nullglob

echo
echo "Done. macOS wheels:"
ls -lh "${WHEEL_DIR}"/*.whl
echo
echo "ZIP deliverables:"
ls -lh "${PACKAGE_DIR}"/*.zip
