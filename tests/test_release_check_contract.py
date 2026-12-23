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
        "tools/indicator_baselines.py compare",
        "tools/test_indicator.py relative_strength_index 1d",
        "tools/test_all_indicators.py 1d",
        "PYTHONWARNINGS=error",
        "tools/validate_indicator_docstrings.py",
        "tools/validate_indicator_examples.py",
        "tools/export_indicator_values.py",
        "tools/benchmark_indicators.py run",
        "tools/generate_type_stubs.py --check",
        "Wheel typing metadata:",
        "-m twine check",
        "bta-test-all-indicators",
        "git diff --check",
    ):
        assert required in script
        if required.startswith("tools/"):
            assert (ROOT / required.split()[0]).is_file()
    assert "-m build --wheel" in script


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


def test_release_guide_documents_local_verification() -> None:
    guide = (ROOT / "RELEASE.md").read_text(encoding="utf-8")
    assert "./release-check.sh" in guide
    assert "BAMBOO_TA_PYTHON=/path/to/python" in guide


def test_warning_policy_fails_library_warnings_without_an_allowlist() -> None:
    config = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "error::DeprecationWarning:bamboo_ta.*" in config
    assert "error::FutureWarning:bamboo_ta.*" in config
    assert "pandas.core.internals.blocks" not in config
    assert "ignore::DeprecationWarning" not in config
    assert "ignore::FutureWarning" not in config
