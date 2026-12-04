#!/usr/bin/env bash
#
# Install host prerequisites used by MANYLINUX-CREATE-WHEELS.sh.
#
# The CPython build matrix and compilation tools are supplied by the manylinux
# container. The Linux host only needs Git, ZIP tools, and a working Docker
# Engine. Use --check or --dry-run for a read-only inspection.

set -euo pipefail

MODE="install"
ASSUME_YES=0

usage() {
  cat <<'EOF'
Usage: ./LINUX-INSTALL-BUILD-PREREQUISITES.sh [--check | --dry-run] [--yes]

Options:
  --check    Report missing prerequisites without changing the host.
  --dry-run  Print the installation actions without running them.
  --yes      Confirm the displayed system changes non-interactively.
  -h, --help Show this help.

Supported package managers: apt-get, dnf, yum, pacman, and zypper.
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

if [[ "$(uname -s)" != "Linux" ]]; then
  fail "this helper must run on Linux. Use MACOS-INSTALL-BUILD-PREREQUISITES.sh on macOS."
fi

missing_commands=()
for required_command in git zip unzip curl docker; do
  if ! command -v "${required_command}" >/dev/null 2>&1; then
    missing_commands+=("${required_command}")
  fi
done

docker_access=0
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  docker_access=1
fi

echo "Linux manylinux-build prerequisite check"
for required_command in git zip unzip curl docker; do
  if command -v "${required_command}" >/dev/null 2>&1; then
    echo "  ${required_command}: ready"
  else
    echo "  ${required_command}: MISSING"
  fi
done
if [[ "${docker_access}" == "1" ]]; then
  echo "  Docker Engine access: ready"
elif command -v docker >/dev/null 2>&1; then
  echo "  Docker Engine access: NOT READY (daemon stopped or current user lacks permission)"
else
  echo "  Docker Engine access: NOT READY (Docker is not installed)"
fi

if [[ ${#missing_commands[@]} -eq 0 && "${docker_access}" == "1" ]]; then
  echo "All Linux build prerequisites are ready."
  exit 0
fi

if command -v apt-get >/dev/null 2>&1; then
  package_manager="apt-get"
  docker_package="docker.io"
elif command -v dnf >/dev/null 2>&1; then
  package_manager="dnf"
  docker_package="moby-engine"
elif command -v yum >/dev/null 2>&1; then
  package_manager="yum"
  docker_package="docker"
elif command -v pacman >/dev/null 2>&1; then
  package_manager="pacman"
  docker_package="docker"
elif command -v zypper >/dev/null 2>&1; then
  package_manager="zypper"
  docker_package="docker"
else
  fail "no supported package manager was found. Install Git, ZIP, unzip, curl, and Docker Engine using your distribution's documentation."
fi

packages=()
for missing_command in "${missing_commands[@]}"; do
  case "${missing_command}" in
    git|zip|unzip) packages+=("${missing_command}") ;;
    curl) packages+=("curl" "ca-certificates") ;;
    docker) packages+=("${docker_package}") ;;
  esac
done

if [[ ${#packages[@]} -gt 0 ]]; then
  install_description="${package_manager}: ${packages[*]}"
else
  install_description="none; required commands are already installed"
fi

setup_user="${SUDO_USER:-$(id -un)}"
if [[ "${setup_user}" == "root" ]]; then
  add_group_description="none (run Docker as root or configure a non-root release user separately)"
else
  add_group_description="add ${setup_user} to the docker group (Docker group membership grants root-equivalent host access)"
fi

echo
echo "Planned system changes:"
echo "  - Install/verify packages using: ${install_description}"
echo "  - Enable and start the Docker service when systemd is available."
echo "  - Docker group setup: ${add_group_description}"
echo "  - No host CPython versions will be installed; they are inside the manylinux image."

if [[ "${MODE}" == "check" ]]; then
  exit 1
fi
if [[ "${MODE}" == "dry-run" ]]; then
  echo
  echo "Dry run only; no packages were installed and no system settings were changed."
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

if [[ "${EUID}" -eq 0 ]]; then
  privilege=()
else
  command -v sudo >/dev/null 2>&1 || fail "sudo is required to install system packages."
  sudo -v
  privilege=(sudo)
fi

case "${package_manager}" in
  apt-get)
    if [[ ${#packages[@]} -gt 0 ]]; then
      "${privilege[@]}" apt-get update
      "${privilege[@]}" apt-get install -y "${packages[@]}"
    fi
    ;;
  dnf)
    [[ ${#packages[@]} -eq 0 ]] || "${privilege[@]}" dnf install -y "${packages[@]}"
    ;;
  yum)
    [[ ${#packages[@]} -eq 0 ]] || "${privilege[@]}" yum install -y "${packages[@]}"
    ;;
  pacman)
    [[ ${#packages[@]} -eq 0 ]] || "${privilege[@]}" pacman -Sy --needed --noconfirm "${packages[@]}"
    ;;
  zypper)
    [[ ${#packages[@]} -eq 0 ]] || "${privilege[@]}" zypper --non-interactive install "${packages[@]}"
    ;;
esac

if command -v systemctl >/dev/null 2>&1; then
  "${privilege[@]}" systemctl enable --now docker
else
  echo "WARNING: systemctl is unavailable; start the Docker daemon using this host's service manager." >&2
fi

if [[ "${setup_user}" != "root" ]] && getent group docker >/dev/null 2>&1; then
  if ! id -nG "${setup_user}" | tr ' ' '\n' | grep -qx docker; then
    "${privilege[@]}" usermod -aG docker "${setup_user}"
    echo "Added ${setup_user} to the docker group. Log out and back in before building wheels."
  fi
fi

echo
echo "Linux prerequisites installed. After any required logout/login, verify with:"
echo "  ./LINUX-INSTALL-BUILD-PREREQUISITES.sh --check"
echo "Then build with:"
echo "  bash MANYLINUX-CREATE-WHEELS.sh"
