import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_local_release_script_covers_safety_gates() -> None:
    script_path = ROOT / "release-check.sh"
    script = script_path.read_text(encoding="utf-8")
    assert os.access(script_path, os.X_OK)
    for required in (
        "set -Eeuo pipefail",
        "BAMBOO_TA_PYTHON",
        "python_bin=\"$repository_root/.venv/bin/python\"",
        "mktemp -d /tmp/bamboo-ta-release-check.",
        "trap cleanup EXIT",
        "-m pytest -q",
        "indicator_baselines.py compare",
        "test_all_indicators.py 1d",
        "PYTHONWARNINGS=error",
        "validate_indicator_docstrings.py",
        "validate_indicator_examples.py",
        "export_indicator_values.py",
        "benchmark_indicators.py run",
        "generate_type_stubs.py --check",
        "Wheel typing metadata:",
        "-m twine check",
        "bta-test-all-indicators",
        "git diff --check",
    ):
        assert required in script
    assert "BAMBOO_TA_BUILD_COMPILED" not in script
    assert not (ROOT / ".gitea/workflows/quality.yml").exists()


def test_minimum_constraints_match_runtime_policy_and_docs() -> None:
    runtime = (ROOT / "requirements-runtime.txt").read_text(encoding="utf-8")
    py310 = (ROOT / "ci/constraints-minimum-python310.txt").read_text(encoding="utf-8")
    py314 = (ROOT / "ci/constraints-minimum-python314.txt").read_text(encoding="utf-8")
    release = (ROOT / "RELEASE.md").read_text(encoding="utf-8")
    for package, version in (
        ("numpy", "2.1.0"),
        ("pandas", "2.2.3"),
        ("scipy", "1.14.1"),
    ):
        assert f"{package}>={version}" in runtime
        assert f"{package}=={version}" in py310
        assert version in release
    for package, version in (
        ("numpy", "2.3.3"),
        ("pandas", "2.3.3"),
        ("scipy", "1.16.3"),
    ):
        assert f"{package}>={version}" in runtime
        assert f"{package}=={version}" in py314
        assert version in release


def test_gitea_guide_documents_runner_free_local_verification() -> None:
    guide = (ROOT / "GITEA.md").read_text(encoding="utf-8")
    for required in (
        "does not require Gitea Actions",
        "./release-check.sh",
        "BAMBOO_TA_PYTHON=/path/to/python",
        "does not claim to test all supported",
        "There is intentionally no workflow",
        "no runner registration token to configure",
    ):
        assert required in guide
    assert "Docker socket" not in guide


def test_warning_policy_fails_library_warnings_without_an_allowlist() -> None:
    config = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "error::DeprecationWarning:bamboo_ta.*" in config
    assert "error::FutureWarning:bamboo_ta.*" in config
    assert "pandas.core.internals.blocks" not in config
    assert "ignore::DeprecationWarning" not in config
    assert "ignore::FutureWarning" not in config


def test_macos_compiled_wheels_run_the_complete_warning_gate() -> None:
    script = (ROOT / "MACOS-CREATE-WHEELS.sh").read_text(encoding="utf-8")
    assert "PYTHONWARNINGS=error bta-test-all-indicators 1d" in script
    assert "assert module.__file__.endswith" in script


def test_manylinux_build_environment_excludes_runtime_dependencies() -> None:
    script = (ROOT / "MANYLINUX-CREATE-WHEELS.sh").read_text(encoding="utf-8")
    build_tool_install = (
        '\\"\\${PYBIN}/python\\" -m pip install --upgrade '
        "pip setuptools wheel build Cython"
    )
    assert build_tool_install in script

    install_line = next(
        line for line in script.splitlines() if "-m pip install --upgrade" in line
    )
    for runtime_dependency in ("numpy", "pandas", "scipy"):
        assert runtime_dependency not in install_line.lower()

    assert "PYTHONWARNINGS=error" in script
    assert "bta-test-all-indicators" in script
    assert "module.__file__.endswith" in script
    assert '-name \\"*\\${PYTAG}-manylinux*.whl\\"' in script
    assert "\\${PYTAG}-\\${PYTAG}-manylinux" not in script
    assert 'import_module(\\\"bamboo_ta.trend.adaptive_supertrend\\\")' in script
    assert 'endswith(\\\".so\\\")' in script
    assert "RUNTIME_CONSTRAINTS=/io/ci/constraints-minimum-python310.txt" in script
    assert "RUNTIME_CONSTRAINTS=/io/ci/constraints-minimum-python314.txt" in script
    assert "--only-binary=:all: --constraint" in script
    assert "MANYLINUX_CP314_TEST_IMAGE" in script
    assert "quay.io/pypa/manylinux_2_28_x86_64" in script
    assert "Deferring \\${PYTAG} runtime validation" in script
    assert "\\${CP314_TEST_IMAGE}" not in script
