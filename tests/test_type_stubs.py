import ast
import subprocess
import sys
from pathlib import Path
from typing import Mapping, Optional, Union

import pandas as pd

from bamboo_ta.testing import public_indicators
from tools.generate_type_stubs import GENERATED_HEADER, _annotation_text, generated_files


ROOT = Path(__file__).resolve().parents[1]


def test_legacy_typing_unions_render_as_pep604_syntax() -> None:
    assert _annotation_text(Optional[pd.DataFrame]) == "pd.DataFrame | None"
    assert _annotation_text(Union[str, list[str]]) == "str | list[str]"
    assert _annotation_text(Optional[Mapping[str, str]]) == "Mapping[str, str] | None"


def test_generated_stubs_are_current_and_python310_compatible() -> None:
    completed = subprocess.run(
        [sys.executable, "tools/generate_type_stubs.py", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr

    expected, indicator_count = generated_files()
    assert indicator_count == len(public_indicators())
    for path, content in expected.items():
        assert path.read_text(encoding="utf-8") == content
        if path.suffix == ".pyi":
            assert content.startswith(GENERATED_HEADER)
            ast.parse(content, filename=str(path), feature_version=(3, 10))


def test_every_public_indicator_is_exported_and_has_module_and_accessor_stubs() -> None:
    indicators = public_indicators()
    package_stub = (ROOT / "bamboo_ta/__init__.pyi").read_text(encoding="utf-8")
    accessor_stub = (ROOT / "bamboo_ta/accessor.pyi").read_text(encoding="utf-8")

    for name, function in indicators.items():
        module_stub = ROOT / Path(*function.__module__.split(".")).with_suffix(".pyi")
        assert module_stub.exists(), name
        assert f"def {name}(" in module_stub.read_text(encoding="utf-8")
        assert f"import {name} as {name}" in package_stub
        assert f"    def {name}(" in accessor_stub


def test_pipeline_and_typing_marker_are_packaged() -> None:
    strategy_stub = (ROOT / "bamboo_ta/strategy.pyi").read_text(encoding="utf-8")
    setup = (ROOT / "setup.py").read_text(encoding="utf-8")
    assert (ROOT / "bamboo_ta/py.typed").exists()
    for member in ("IndicatorConfig", "IndicatorExecutionError", "IndicatorPipeline", "Strategy"):
        assert member in strategy_stub
    for package_entry in ('"py.typed"', '"*.pyi"', '"*/*.pyi"'):
        assert package_entry in setup


def test_mypy_accepts_valid_calls_and_rejects_invalid_keywords() -> None:
    common = [
        sys.executable,
        "-m",
        "mypy",
        "--strict",
        "--no-incremental",
        "--ignore-missing-imports",
    ]
    valid = subprocess.run(
        [*common, "tests/typing/valid_api.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert valid.returncode == 0, valid.stdout + valid.stderr

    invalid = subprocess.run(
        [*common, "tests/typing/invalid_api.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert invalid.returncode == 1, invalid.stdout + invalid.stderr
    assert "Unexpected keyword argument \"length\"" in invalid.stdout
    assert "Unexpected keyword argument \"period\"" in invalid.stdout
