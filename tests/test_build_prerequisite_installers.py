from __future__ import annotations

import os
from pathlib import Path
import platform
import subprocess


ROOT = Path(__file__).resolve().parents[1]
MACOS_HELPER = ROOT / "MACOS-INSTALL-BUILD-PREREQUISITES.sh"
LINUX_HELPER = ROOT / "LINUX-INSTALL-BUILD-PREREQUISITES.sh"


def run_helper(path: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(path), *arguments],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_helpers_are_executable_and_have_help() -> None:
    for helper in (MACOS_HELPER, LINUX_HELPER):
        assert helper.is_file()
        assert os.access(helper, os.X_OK)
        result = run_helper(helper, "--help")
        assert result.returncode == 0, result.stderr
        assert "--check" in result.stdout
        assert "--dry-run" in result.stdout
        assert "--yes" in result.stdout


def test_host_helper_dry_run_never_installs() -> None:
    helper = MACOS_HELPER if platform.system() == "Darwin" else LINUX_HELPER
    result = run_helper(helper, "--dry-run")
    assert result.returncode == 0, result.stderr
    output = result.stdout + result.stderr
    assert "Planned system changes:" in output or "prerequisites are ready" in output
    if "Planned system changes:" in output:
        assert "no system changes were made" in output


def test_wrong_platform_helper_fails_safely() -> None:
    helper = LINUX_HELPER if platform.system() == "Darwin" else MACOS_HELPER
    result = run_helper(helper, "--dry-run")
    assert result.returncode != 0
    assert "must run on" in result.stderr


def test_installers_retain_safety_contracts() -> None:
    macos_text = MACOS_HELPER.read_text(encoding="utf-8")
    linux_text = LINUX_HELPER.read_text(encoding="utf-8")

    assert "pkgutil --check-signature" in macos_text
    assert "Developer ID Installer: Ned Deily (DJ3H93M7VJ)" in macos_text
    assert "Developer ID Installer: Python Software Foundation (BMM5U3QVKW)" in macos_text
    assert "Notarization: trusted by the Apple notary service" in macos_text
    assert "does not match the reviewed signer" in macos_text
    assert "curl --fail --location" in macos_text
    assert "curl |" not in macos_text
    assert "root-equivalent host access" in linux_text
    assert "get.docker.com" not in linux_text
    assert "docker info" in linux_text
