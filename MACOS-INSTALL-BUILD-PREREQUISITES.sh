#!/usr/bin/env bash
#
# Install the system prerequisites used by MACOS-CREATE-WHEELS.sh.
#
# The official Python.org framework packages are system-wide installations.
# This helper previews all changes and asks before invoking administrator-only
# installers. Use --check or --dry-run for a read-only inspection.

set -euo pipefail

MODE="install"
ASSUME_YES=0
PYTHON_MINORS="${MACOS_PYTHON_VERSIONS:-3.10 3.11 3.12 3.13 3.14}"
MACOS_ARCHS_REQUESTED="${MACOS_ARCHS:-}"

usage() {
  cat <<'EOF'
Usage: ./MACOS-INSTALL-BUILD-PREREQUISITES.sh [--check | --dry-run] [--yes]

Options:
  --check    Report missing prerequisites without changing the Mac.
  --dry-run  Print the installation actions without running them.
  --yes      Confirm the displayed system changes non-interactively.
  -h, --help Show this help.

Environment:
  MACOS_PYTHON_VERSIONS  Space-separated Python minors (default: 3.10-3.14).
  MACOS_ARCHS            Set to "arm64" to avoid requiring Rosetta 2.
EOF
}

fail() {
  echo "ERROR: $*" >&2
  exit 1
}

for arg in "$@"; do
  case "${arg}" in
    --check) MODE="check" ;;
    --dry-run) MODE="dry-run" ;;
    --yes) ASSUME_YES=1 ;;
    -h|--help) usage; exit 0 ;;
    *) fail "unknown argument: ${arg}" ;;
  esac
done

if [[ "${MODE}" != "install" && "${ASSUME_YES}" == "1" ]]; then
  fail "--yes can only be used for an installation."
fi

if [[ "$(uname -s)" != "Darwin" ]]; then
  fail "this helper must run on macOS. Use LINUX-INSTALL-BUILD-PREREQUISITES.sh on Linux."
fi

python_patch_for_minor() {
  case "$1" in
    3.10) echo "3.10.11" ;;
    3.11) echo "3.11.9" ;;
    3.12) echo "3.12.10" ;;
    3.13) echo "3.13.14" ;;
    3.14) echo "3.14.6" ;;
    *) fail "no reviewed Python.org installer is configured for Python $1" ;;
  esac
}

python_package_url() {
  local patch_version="$1"
  echo "https://www.python.org/ftp/python/${patch_version}/python-${patch_version}-macos11.pkg"
}

# Python.org used release manager Ned Deily's Apple Developer ID for older
# macOS packages. Packages released from Python 3.11.4 / 3.12.0b1 onward use
# the Python Software Foundation team. Keep the exact team IDs so a validly
# notarized package from an unrelated Apple developer is still rejected.
python_package_signer() {
  case "$1" in
    3.10.11) echo "Developer ID Installer: Ned Deily (DJ3H93M7VJ)" ;;
    3.11.9|3.12.10|3.13.14|3.14.6)
      echo "Developer ID Installer: Python Software Foundation (BMM5U3QVKW)"
      ;;
    *) fail "no reviewed macOS package signer is configured for Python $1" ;;
  esac
}

verify_python_package_signature() {
  local package_path="$1"
  local patch_version="$2"
  local expected_signer
  local signature_report

  expected_signer="$(python_package_signer "${patch_version}")"
  if ! signature_report="$(pkgutil --check-signature "${package_path}" 2>&1)"; then
    echo "${signature_report}" >&2
    fail "macOS rejected the installer signature on ${package_path}."
  fi

  echo "${signature_report}"
  case "${signature_report}" in
    *"Status: signed by a developer certificate issued by Apple for distribution"*|\
    *"Status: signed by a certificate trusted by Mac OS X"*|\
    *"Status: signed by a certificate trusted by macOS"*) ;;
    *) fail "macOS did not report a trusted Apple installer signature on ${package_path}." ;;
  esac

  grep -Fq "${expected_signer}" <<<"${signature_report}" || \
    fail "${package_path} does not match the reviewed signer '${expected_signer}'."

  if grep -Fq "Notarization:" <<<"${signature_report}"; then
    grep -Fq "Notarization: trusted by the Apple notary service" <<<"${signature_report}" || \
      fail "macOS did not report trusted notarization for ${package_path}."
  fi

  echo "Verified official signer: ${expected_signer}"
}

missing_xcode=0
missing_rosetta=0
missing_pythons=()

if ! command -v xcode-select >/dev/null 2>&1 || ! xcode-select -p >/dev/null 2>&1; then
  missing_xcode=1
fi

host_arch="$(uname -m)"
if [[ -z "${MACOS_ARCHS_REQUESTED}" ]]; then
  if [[ "${host_arch}" == "arm64" ]]; then
    MACOS_ARCHS_REQUESTED="arm64 x86_64"
  else
    MACOS_ARCHS_REQUESTED="x86_64"
  fi
fi

if [[ "${host_arch}" == "arm64" && " ${MACOS_ARCHS_REQUESTED} " == *" x86_64 "* ]]; then
  if ! /usr/bin/arch -x86_64 /usr/bin/true >/dev/null 2>&1; then
    missing_rosetta=1
  fi
fi

for python_minor in ${PYTHON_MINORS}; do
  python_patch_for_minor "${python_minor}" >/dev/null
  framework_python="/Library/Frameworks/Python.framework/Versions/${python_minor}/bin/python${python_minor}"
  if [[ ! -x "${framework_python}" ]]; then
    missing_pythons+=("${python_minor}")
  fi
done

echo "macOS wheel-build prerequisite check"
echo "  Host architecture: ${host_arch}"
echo "  Requested wheel architectures: ${MACOS_ARCHS_REQUESTED}"
if [[ "${missing_xcode}" == "1" ]]; then
  echo "  Xcode Command Line Tools: MISSING"
else
  echo "  Xcode Command Line Tools: ready ($(xcode-select -p))"
fi
if [[ "${host_arch}" == "arm64" && " ${MACOS_ARCHS_REQUESTED} " == *" x86_64 "* ]]; then
  if [[ "${missing_rosetta}" == "1" ]]; then
    echo "  Rosetta 2: MISSING"
  else
    echo "  Rosetta 2: ready"
  fi
else
  echo "  Rosetta 2: not required for the requested architectures"
fi

for python_minor in ${PYTHON_MINORS}; do
  framework_python="/Library/Frameworks/Python.framework/Versions/${python_minor}/bin/python${python_minor}"
  if [[ -x "${framework_python}" ]]; then
    echo "  CPython ${python_minor}: ready ($("${framework_python}" --version 2>&1))"
  else
    patch_version="$(python_patch_for_minor "${python_minor}")"
    echo "  CPython ${python_minor}: MISSING (will install Python ${patch_version})"
  fi
done

if [[ "${missing_xcode}" == "0" && "${missing_rosetta}" == "0" && ${#missing_pythons[@]} -eq 0 ]]; then
  echo "All requested macOS build prerequisites are ready."
  exit 0
fi

if [[ "${MODE}" == "check" ]]; then
  exit 1
fi

echo
echo "Planned system changes:"
if [[ "${missing_xcode}" == "1" ]]; then
  echo "  - Open Apple's Xcode Command Line Tools installer."
fi
if [[ "${missing_rosetta}" == "1" ]]; then
  echo "  - Install Rosetta 2 using Apple's softwareupdate tool."
fi
for python_minor in "${missing_pythons[@]}"; do
  patch_version="$(python_patch_for_minor "${python_minor}")"
  echo "  - Download, verify, and install ${patch_version} from $(python_package_url "${patch_version}")"
done

if [[ "${MODE}" == "dry-run" ]]; then
  echo
  echo "Dry run only; no files were downloaded and no system changes were made."
  exit 0
fi

if [[ "${ASSUME_YES}" != "1" ]]; then
  printf '\nContinue with these administrator-level changes? [y/N] '
  read -r reply
  case "${reply}" in
    y|Y|yes|YES) ;;
    *) echo "Cancelled; no system changes were made."; exit 0 ;;
  esac
fi

if ! command -v sudo >/dev/null 2>&1; then
  fail "sudo is required to install system-wide prerequisites."
fi
sudo -v

if [[ "${missing_xcode}" == "1" ]]; then
  echo "Opening the Xcode Command Line Tools installer ..."
  xcode-select --install || true
  echo "Complete Apple's installer window before building wheels."
fi

if [[ "${missing_rosetta}" == "1" ]]; then
  echo "Installing Rosetta 2 ..."
  sudo /usr/sbin/softwareupdate --install-rosetta --agree-to-license
fi

if [[ ${#missing_pythons[@]} -gt 0 ]]; then
  command -v curl >/dev/null 2>&1 || fail "curl is required to download Python.org installers."
  command -v pkgutil >/dev/null 2>&1 || fail "pkgutil is required to verify installer signatures."
  temp_root="$(mktemp -d "${TMPDIR:-/tmp}/bamboo-ta-macos-prerequisites.XXXXXX")"
  cleanup() {
    case "${temp_root}" in
      "${TMPDIR:-/tmp}"/bamboo-ta-macos-prerequisites.*) rm -rf "${temp_root}" ;;
      *) echo "WARNING: refusing to clean unexpected path: ${temp_root}" >&2 ;;
    esac
  }
  trap cleanup EXIT INT TERM

  for python_minor in "${missing_pythons[@]}"; do
    patch_version="$(python_patch_for_minor "${python_minor}")"
    package_url="$(python_package_url "${patch_version}")"
    package_path="${temp_root}/python-${patch_version}-macos11.pkg"

    echo "Downloading CPython ${patch_version} from python.org ..."
    curl --fail --location --proto '=https' --tlsv1.2 --output "${package_path}" "${package_url}"

    echo "Verifying the Apple installer signature ..."
    verify_python_package_signature "${package_path}" "${patch_version}"

    echo "Installing CPython ${patch_version} ..."
    sudo /usr/sbin/installer -pkg "${package_path}" -target /

    framework_python="/Library/Frameworks/Python.framework/Versions/${python_minor}/bin/python${python_minor}"
    [[ -x "${framework_python}" ]] || fail "CPython ${python_minor} was not found after installation."
    "${framework_python}" --version
  done
fi

if [[ "${missing_xcode}" == "1" ]] && ! xcode-select -p >/dev/null 2>&1; then
  echo
  echo "Python and Rosetta setup completed, but the Xcode Command Line Tools installer is still pending."
  echo "Finish that installer, then rerun this helper with --check."
  exit 1
fi

echo
echo "macOS prerequisites installed. Verify with:"
echo "  ./MACOS-INSTALL-BUILD-PREREQUISITES.sh --check"
echo "Then build with:"
echo "  ./MACOS-CREATE-WHEELS.sh"
