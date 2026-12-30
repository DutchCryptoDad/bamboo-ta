from __future__ import annotations

import contextlib
import io
import types
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

import bamboo_ta as bta
from bamboo_ta import start_here
from bamboo_ta.strategy import public_indicator
from bamboo_ta.test_all_indicators import run_all
from bamboo_ta.testing import public_indicator_registry, validate_indicator_result
from tools.export_indicator_values import execute_method, indicator_signature, result_frames


class TestingToolTests(unittest.TestCase):
    def test_interactive_cli_has_noninteractive_help(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()) as stdout:
            with self.assertRaisesRegex(SystemExit, "0"):
                start_here.main(["--help"])
        self.assertIn("interactive Bamboo-TA indicator browser", stdout.getvalue())

    def test_interactive_cli_auto_discovers_every_public_indicator(self) -> None:
        registry = public_indicator_registry()
        discovered = {
            indicator
            for category in start_here._discover_categories()
            for indicator in start_here._discover_indicators(category)
        }

        self.assertEqual(discovered, set(registry.indicators) | set(bta.research.__all__))
        self.assertIn("hl2", start_here._discover_indicators("candles"))
        self.assertIn("ohlc4", start_here._discover_indicators("candles"))

    def test_interactive_cli_list_reports_complete_catalog(self) -> None:
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            exit_code = start_here.main(["--list"])

        output = stdout.getvalue()
        self.assertEqual(exit_code, 0)
        self.assertIn("relative_strength_index", output)
        self.assertIn("hl2", output)
        self.assertIn("expected_shortfall", output)
        total = len(public_indicator_registry().indicators) + len(bta.research.__all__)
        self.assertIn(f"Total: {total}", output)

    def test_expansion_browser_categories_and_help(self) -> None:
        categories = {
            "volatility": (
                "atr_percentile_rank",
                "chandelier_exit",
                "bollinger_bands_percent_b",
                "schwager_volatility_ratio",
            ),
            "volume": ("cumulative_volume_delta",),
        }
        for category, names in categories.items():
            for name in names:
                with self.subTest(indicator=name):
                    self.assertIn(name, start_here._discover_indicators(category))
                    doc = start_here._load_indicator_doc(category, name)
                    for heading in ("Sources:", "Formula:", "Parameters:", "Returns:", "Examples:"):
                        self.assertIn(heading, doc)
                    self.assertIn(f"bta.{name}(", doc)

    def test_interactive_cli_resolves_docs_and_runs_shared_module_function(self) -> None:
        doc = start_here._load_indicator_doc("candles", "hl2")
        output = start_here._run_indicator_test("candles", "hl2")

        self.assertNotIn("not found", doc)
        self.assertIn("Test passed", output)

    def test_registry_accounts_for_missing_and_non_indicator_exports(self) -> None:
        package = types.SimpleNamespace(__all__=["missing", "value"], value=3)
        registry = public_indicator_registry(package)
        self.assertEqual(
            registry.errors["missing"], "listed in __all__ but missing from the package"
        )
        self.assertIn("non-function export", registry.skipped["value"])

    def test_registry_accepts_function_like_routines(self) -> None:
        class FunctionLikeRoutine:
            __module__ = "bamboo_ta.example_indicator"
            __name__ = "example_indicator"

            def __call__(self) -> pd.Series:
                return pd.Series([1.0])

        routine = FunctionLikeRoutine()
        package = types.SimpleNamespace(__all__=["example_indicator"], example_indicator=routine)
        with patch("bamboo_ta.testing.inspect.isroutine", return_value=True):
            registry = public_indicator_registry(package)

        self.assertIs(registry.indicators["example_indicator"], routine)

    def test_result_contract_accepts_declared_series_array_tuple_and_scalar(self) -> None:
        def series_result() -> pd.Series: ...
        def array_result() -> np.ndarray: ...
        def tuple_result() -> tuple[np.ndarray, np.ndarray]: ...
        def scalar_result() -> float: ...

        series = pd.Series([1.0])
        array = np.array([1.0])
        self.assertIs(validate_indicator_result(series_result, series), series)
        self.assertIs(validate_indicator_result(array_result, array), array)
        self.assertEqual(len(validate_indicator_result(tuple_result, (array, array))), 2)
        self.assertEqual(validate_indicator_result(scalar_result, np.float64(1.0)), 1.0)

    def test_result_contract_rejects_none_and_wrong_type(self) -> None:
        def indicator() -> pd.Series: ...

        with self.assertRaisesRegex(ValueError, "returned None"):
            validate_indicator_result(indicator, None)
        with self.assertRaisesRegex(TypeError, "return contract"):
            validate_indicator_result(indicator, pd.DataFrame())

    def test_aggregate_runner_cannot_swallow_calculation_failure(self) -> None:
        indicators = {"good": object(), "bad": object()}

        def runner(function: object, timeframe: str) -> pd.Series:
            if function is indicators["bad"]:
                raise RuntimeError("deliberate calculation failure")
            return pd.Series([1.0])

        with contextlib.redirect_stdout(io.StringIO()):
            passed, failures = run_all(indicators=indicators, runner=runner)
        self.assertEqual(passed, ["good"])
        self.assertEqual(failures["bad"], "RuntimeError: deliberate calculation failure")

    def test_exporter_normalizes_series_dataframe_array_tuple_and_scalar(self) -> None:
        source = pd.DataFrame(
            {name: [1.0, 2.0] for name in ["open", "high", "low", "close", "volume"]},
            index=pd.date_range("2026-01-01", periods=2, tz="UTC"),
        )
        values = (
            pd.Series([1.0, 2.0], index=source.index, name="series"),
            pd.DataFrame({"frame": [3.0, 4.0]}, index=source.index),
            np.array([5.0, 6.0]),
            7.0,
        )
        frames = result_frames(values, source)
        self.assertEqual(len(frames), 4)
        self.assertTrue(all("date" in frame.columns for _, frame in frames))

    def test_exporter_captures_warmed_accessor_call(self) -> None:
        index = pd.date_range("2026-01-01", periods=30, tz="UTC")
        source = pd.DataFrame(
            {
                "open": np.arange(30, dtype=float) + 99,
                "high": np.arange(30, dtype=float) + 101,
                "low": np.arange(30, dtype=float) + 98,
                "close": np.arange(30, dtype=float) + 100,
                "volume": np.arange(30, dtype=float) + 1000,
            },
            index=index,
        )
        self.assertIs(public_indicator("relative_strength_index"), bta.relative_strength_index)

        results, _ = execute_method(
            bta.relative_strength_index,
            "import bamboo_ta as bta",
            "# Method 4: DataFrame accessor\nresult = df.bta.relative_strength_index(length=14)",
            source,
        )

        self.assertEqual(len(results), 1)
        self.assertIsInstance(results[0], pd.Series)

        candles, _ = execute_method(
            bta.candlestick_patterns, "", "result = df.bta.candlestick_patterns()", source
        )
        self.assertEqual(len(candles), 1)
        self.assertIsInstance(candles[0], pd.DataFrame)

    def test_exporter_normalizes_nested_pandas_annotations(self) -> None:
        def example(series):
            raise NotImplementedError

        example.__annotations__ = {
            "series": "pandas.core.series.Series",
            "return": "tuple[pandas.DataFrame, pandas.core.frame.DataFrame]",
        }
        rendered = indicator_signature(example, "example")
        self.assertIn("pd.Series", rendered)
        self.assertIn("tuple[pd.DataFrame, pd.DataFrame]", rendered)
        self.assertNotIn("pandas.", rendered)

    def test_exporter_renders_declared_indicator_signature(self) -> None:
        rendered = indicator_signature(bta.alligator_bands, "alligator_bands")

        self.assertIn("<h4>Indicator parameters</h4>", rendered)
        self.assertIn("def alligator_bands(", rendered)
        self.assertIn("close: pd.Series,", rendered)
        self.assertIn("jaw_length: int = 13,", rendered)
        self.assertIn("teeth_length: int = 8,", rendered)
        self.assertIn("lips_length: int = 5,", rendered)
        self.assertIn("jaw_shift: int = 8,", rendered)
        self.assertIn("teeth_shift: int = 5,", rendered)
        self.assertIn("lips_shift: int = 3,", rendered)
        self.assertIn("fillna: bool | float | str | None = None,", rendered)
        self.assertIn(") -&gt; pd.DataFrame:", rendered)

    def test_exporter_captures_equivalent_public_alias(self) -> None:
        index = pd.date_range("2026-01-01", periods=30, tz="UTC")
        source = pd.DataFrame(
            {
                "open": np.arange(30, dtype=float) + 99,
                "high": np.arange(30, dtype=float) + 101,
                "low": np.arange(30, dtype=float) + 98,
                "close": np.arange(30, dtype=float) + 100,
                "volume": np.arange(30, dtype=float) + 1000,
            },
            index=index,
        )
        results, _ = execute_method(
            bta.calculate_intraday_momentum_index,
            "import bamboo_ta as bta",
            "# Method 1: Alias\nresult = bta.intraday_momentum_index(df['open'], df['close'])",
            source,
        )

        self.assertEqual(len(results), 1)


if __name__ == "__main__":
    unittest.main()
