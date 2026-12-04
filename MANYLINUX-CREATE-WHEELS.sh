#!/usr/bin/env bash
#
# Build bamboo-ta manylinux wheels for CPython 3.10 through 3.14.
# Run from repository root: /opt/bamboo-ta
#
# Output:
#   wheelhouse/raw/*.whl
#   wheelhouse/repaired/*.whl
#

set -euo pipefail

IMAGE="${MANYLINUX_IMAGE:-quay.io/pypa/manylinux2014_x86_64}"
CP314_TEST_IMAGE="${MANYLINUX_CP314_TEST_IMAGE:-quay.io/pypa/manylinux_2_28_x86_64}"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAW_DIR="${REPO_DIR}/wheelhouse/raw"
REPAIRED_DIR="${REPO_DIR}/wheelhouse/repaired"
PACKAGE_DIR="${REPO_DIR}/wheelhouse/package"
CHANGELOG_PATH="${REPO_DIR}/CHANGELOG.md"
VERSION_FILE="${REPO_DIR}/bamboo_ta/__version__.py"
EXPECTED_TYPING_COUNT="$(find "${REPO_DIR}/bamboo_ta" -name '*.pyi' -type f | wc -l | tr -d ' ')"

VERSION="$(sed -nE "s/^__version__\s*=\s*['\"]([^'\"]+)['\"].*/\1/p" "${VERSION_FILE}" | head -n1)"
if [[ -z "${VERSION}" ]]; then
  echo "ERROR: could not read version from ${VERSION_FILE}"
  exit 1
fi

PYTHONS=(
  "/opt/python/cp310-cp310/bin"
  "/opt/python/cp311-cp311/bin"
  "/opt/python/cp312-cp312/bin"
  "/opt/python/cp313-cp313/bin"
  "/opt/python/cp314-cp314/bin"
)

bump_changelog() {
  if [[ ! -f "${CHANGELOG_PATH}" ]]; then
    echo "ERROR: changelog not found at ${CHANGELOG_PATH}"
    exit 1
  fi

  python3 - "${CHANGELOG_PATH}" "${VERSION}" <<'PY'
import datetime
import pathlib
import re
import sys

path = pathlib.Path(sys.argv[1])
version = sys.argv[2]
text = path.read_text(encoding="utf-8")
today = datetime.date.today().isoformat()

pattern = r"^## \[Unreleased\]\s*(.*?)\s*(?=^## \[|\Z)"
match = re.search(pattern, text, flags=re.DOTALL | re.MULTILINE)
if not match:
    raise SystemExit("ERROR: Could not find '## [Unreleased]' section in CHANGELOG.md")

unreleased = match.group(1).strip()
if not unreleased:
    print("Changelog: Unreleased section is empty; skipping bump.")
    raise SystemExit(0)

new_section = f"## [{version}] - {today}\n\n{unreleased}\n\n"
replacement = f"## [Unreleased]\n\n{new_section}"
updated = re.sub(pattern, replacement, text, count=1, flags=re.DOTALL | re.MULTILINE)
path.write_text(updated, encoding="utf-8")
print(f"Changelog updated: [{version}] - {today}")
PY
}

create_readme() {
  local wheel_name="$1"
  local py_tag="$2"
  local platform_tag="$3"
  local readme_path="$4"

  cat >"${readme_path}" <<EOF
Package: bamboo-ta
Version: ${VERSION}
Python: ${py_tag}
Platform: ${platform_tag}

This archive contains:
- ${wheel_name}
- $(basename "${readme_path}")

Install:
  pip install ${wheel_name}

Requirements:
- Python 3.10+
- pip

Quick test:
  python -c "import bamboo_ta; print(bamboo_ta.__version__)"
EOF
}

if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: docker is not installed or not in PATH. Run ./LINUX-INSTALL-BUILD-PREREQUISITES.sh first."
  exit 1
fi
if ! command -v zip >/dev/null 2>&1; then
  echo "ERROR: zip is not installed or not in PATH. Run ./LINUX-INSTALL-BUILD-PREREQUISITES.sh first."
  exit 1
fi

mkdir -p "${RAW_DIR}" "${REPAIRED_DIR}" "${PACKAGE_DIR}"

echo "Bumping CHANGELOG.md for version ${VERSION}"
bump_changelog

echo "Building bamboo-ta wheels in manylinux image: ${IMAGE}"
echo "Repository: ${REPO_DIR}"
echo "Raw output: ${RAW_DIR}"
echo "Repaired output: ${REPAIRED_DIR}"

docker run --rm \
  -v "${REPO_DIR}:/io" \
  "${IMAGE}" \
  /bin/bash -lc "
    set -euo pipefail
    cd /io

    PYTHONS=(${PYTHONS[*]@Q})

    for PYBIN in \"\${PYTHONS[@]}\"; do
      echo \"=== Building with \${PYBIN} ===\"
      # Install only PEP 517/Cython build tooling here. Runtime dependencies are
      # recorded in the wheel metadata and do not provide headers to these
      # extensions. Installing unconstrained runtime packages in manylinux2014
      # can make pip fall back to a source build (for example, a newer NumPy
      # requiring a compiler newer than the portability image provides).
      \"\${PYBIN}/python\" -m pip install --upgrade pip setuptools wheel build Cython
      BAMBOO_TA_BUILD_COMPILED=1 \"\${PYBIN}/python\" -m build --wheel --no-isolation --outdir /io/wheelhouse/raw
    done

    for whl in /io/wheelhouse/raw/*.whl; do
      echo \"=== Repairing \${whl} ===\"
      auditwheel repair \"\${whl}\" -w /io/wheelhouse/repaired
    done

    for PYBIN in \"\${PYTHONS[@]}\"; do
      PYTAG=\"\$(basename \"\$(dirname \"\${PYBIN}\")\")\"
      if [[ \"\${PYTAG}\" == cp314-cp314 ]]; then
        echo \"=== Deferring \${PYTAG} runtime validation to ${CP314_TEST_IMAGE} ===\"
        continue
      fi
      RUNTIME_CONSTRAINTS=/io/ci/constraints-minimum-python310.txt
      WHEEL=\"\$(find /io/wheelhouse/repaired -maxdepth 1 -name \"*\${PYTAG}-manylinux*.whl\" -print -quit)\"
      if [[ -z \"\${WHEEL}\" ]]; then
        echo \"ERROR: repaired wheel not found for \${PYTAG}\" >&2
        exit 1
      fi
      TEST_ROOT=\"/tmp/bamboo-ta-wheel-test-\${PYTAG}\"
      \"\${PYBIN}/python\" -m venv \"\${TEST_ROOT}\"
      # Validate the documented dependency floors using portable binary wheels.
      # An unconstrained install may select a newer dependency source archive
      # that cannot be compiled inside the intentionally minimal manylinux image.
      \"\${TEST_ROOT}/bin/python\" -m pip install --only-binary=:all: --constraint \"\${RUNTIME_CONSTRAINTS}\" \"\${WHEEL}\"
      cd /tmp
      \"\${TEST_ROOT}/bin/python\" -c 'import importlib, bamboo_ta, pandas; module = importlib.import_module(\"bamboo_ta.trend.adaptive_supertrend\"); assert module.__file__.endswith(\".so\"), module.__file__; print(bamboo_ta.__version__, pandas.__version__, module.__file__)'
      \"\${TEST_ROOT}/bin/bta-test-all-indicators\" 1d
      PYTHONWARNINGS=error \"\${TEST_ROOT}/bin/bta-test-all-indicators\" 1d
      cd /io
    done
  "

echo "Validating the CPython 3.14 wheel in runtime image: ${CP314_TEST_IMAGE}"
docker run --rm \
  -v "${REPO_DIR}:/io" \
  "${CP314_TEST_IMAGE}" \
  /bin/bash -lc "
    set -euo pipefail
    PYBIN=/opt/python/cp314-cp314/bin
    PYTAG=cp314-cp314
    RUNTIME_CONSTRAINTS=/io/ci/constraints-minimum-python314.txt
    WHEEL=\"\$(find /io/wheelhouse/repaired -maxdepth 1 -name \"*\${PYTAG}-manylinux*.whl\" -print -quit)\"
    if [[ -z \"\${WHEEL}\" ]]; then
      echo \"ERROR: repaired wheel not found for \${PYTAG}\" >&2
      exit 1
    fi
    TEST_ROOT=\"/tmp/bamboo-ta-wheel-test-\${PYTAG}\"
    \"\${PYBIN}/python\" -m venv \"\${TEST_ROOT}\"
    \"\${TEST_ROOT}/bin/python\" -m pip install --only-binary=:all: --constraint \"\${RUNTIME_CONSTRAINTS}\" \"\${WHEEL}\"
    cd /tmp
    \"\${TEST_ROOT}/bin/python\" -c 'import importlib, bamboo_ta, pandas; module = importlib.import_module(\"bamboo_ta.trend.adaptive_supertrend\"); assert module.__file__.endswith(\".so\"), module.__file__; print(bamboo_ta.__version__, pandas.__version__, module.__file__)'
    \"\${TEST_ROOT}/bin/bta-test-all-indicators\" 1d
    PYTHONWARNINGS=error \"\${TEST_ROOT}/bin/bta-test-all-indicators\" 1d
  "

echo
echo "Creating ZIP deliverables with README wrappers ..."
if [[ ! -d "${REPAIRED_DIR}" ]]; then
  echo "ERROR: repaired wheel directory not found: ${REPAIRED_DIR}"
  exit 1
fi
shopt -s nullglob
for whl in "${REPAIRED_DIR}"/*.whl; do
  wheel_name="$(basename "${whl}")"
  typing_count="$(unzip -Z1 "${whl}" | awk '/^bamboo_ta\/.*\.pyi$/ { count++ } END { print count + 0 }')"
  typed_marker_count="$(unzip -Z1 "${whl}" | awk '$0 == "bamboo_ta/py.typed" { count++ } END { print count + 0 }')"
  if [[ "${typing_count}" -ne "${EXPECTED_TYPING_COUNT}" ]] || [[ "${typed_marker_count}" -ne 1 ]]; then
    echo "ERROR: wheel typing metadata is incomplete: ${wheel_name}"
    exit 1
  fi
  py_tag="$(echo "${wheel_name}" | awk -F- '{print $3}')"
  platform_tag="$(echo "${wheel_name}" | sed -E 's/^[^-]+-[^-]+-[^-]+-[^-]+-//; s/\.whl$//')"
  readme_path="${PACKAGE_DIR}/README_${py_tag}_${platform_tag}.txt"
  zip_name="bamboo_ta_${VERSION}_${py_tag}_${platform_tag}.zip"
  zip_path="${PACKAGE_DIR}/${zip_name}"

  create_readme "${wheel_name}" "${py_tag}" "${platform_tag}" "${readme_path}"
  zip -q -j "${zip_path}" "${whl}" "${readme_path}"
  echo "Verified typing metadata: ${typing_count} stub files and py.typed"
  echo "Created: ${zip_path}"
done
shopt -u nullglob

echo
echo "Done. Repaired wheels:"
ls -lh "${REPAIRED_DIR}"/*.whl
echo
echo "ZIP deliverables:"
ls -lh "${PACKAGE_DIR}"/*.zip
