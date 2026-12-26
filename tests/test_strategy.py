from __future__ import annotations

import unittest
from pathlib import Path

import pandas as pd

import bamboo_ta as bta
from bamboo_ta.strategy import IndicatorExecutionError, public_indicator
from bamboo_ta.testing import public_indicator_registry


class IndicatorPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        frame = pd.read_json(Path("bamboo_ta/data/BTC_USDT-1d.json"))
        frame.columns = ["date", "open", "high", "low", "close", "volume"]
        frame["date"] = pd.to_datetime(frame["date"], unit="ms")
        cls.frame = frame.set_index("date")

    def test_strategy_is_backward_compatible_alias(self) -> None:
        self.assertIs(bta.Strategy, bta.IndicatorPipeline)
        pipeline = bta.Strategy(self.frame, name="legacy")
        pipeline.add("simple_moving_average", length=21)
        result = pipeline.run(show_progress=False)

        expected = bta.simple_moving_average(self.frame["close"], length=21)
        pd.testing.assert_series_equal(expected, result["sma"], check_exact=True)

        keyword_pipeline = bta.Strategy(df=self.frame, name="keyword-legacy")
        keyword_pipeline.add("simple_moving_average", length=21)
        keyword_result = keyword_pipeline.run(show_progress=False)
        pd.testing.assert_series_equal(
            expected,
            keyword_result["sma"],
            check_exact=True,
        )

    def test_discovery_resolves_every_current_public_indicator(self) -> None:
        registry = public_indicator_registry()
        self.assertFalse(registry.errors)
        for name, function in registry.indicators.items():
            with self.subTest(indicator=name):
                self.assertIs(public_indicator(name), function)

    def test_named_pipeline_is_reusable_across_dataframes(self) -> None:
        pipeline = bta.IndicatorPipeline("standard-volatility")
        pipeline.add("average_true_range", length=14)
        pipeline.add("bollinger_bands", length=20, std_dev=2)

        first = pipeline.run(self.frame, show_progress=False)
        second_frame = self.frame.copy()
        second_frame["close"] = second_frame["close"] * 1.01
        second = pipeline.run(second_frame, show_progress=False)

        expected_first = bta.average_true_range(
            self.frame["high"], self.frame["low"], self.frame["close"], length=14
        )
        expected_second = bta.average_true_range(
            second_frame["high"],
            second_frame["low"],
            second_frame["close"],
            length=14,
        )
        pd.testing.assert_series_equal(expected_first, first["atr"], check_exact=True)
        pd.testing.assert_series_equal(expected_second, second["atr"], check_exact=True)

    def test_add_rejects_unknown_indicator_and_invalid_parameters_immediately(self) -> None:
        pipeline = bta.IndicatorPipeline("validation")
        with self.assertRaisesRegex(ValueError, "Unknown public indicator"):
            pipeline.add("not_an_indicator")
        pipeline.add("relative_strength_index", length=14)
        self.assertEqual(pipeline.indicators[-1].params, {"period": 14})
        with self.assertRaisesRegex(ValueError, "Invalid parameters"):
            pipeline.add("stochastic_rsi", length=14)
        with self.assertRaisesRegex(ValueError, "use 'std_dev' instead of 'std'"):
            pipeline.add("bollinger_bands", std=2)

    def test_explicit_column_mapping_supports_nonstandard_series_parameters(self) -> None:
        pipeline = bta.IndicatorPipeline("crosses")
        pipeline.add(
            "first_crossed_above_second",
            columns={"series1": "close", "series2": "open"},
        )
        pipeline.run(self.frame, show_progress=False)

        expected = bta.first_crossed_above_second(
            self.frame["close"], self.frame["open"]
        )
        pd.testing.assert_series_equal(
            expected,
            pipeline.get_result("first_crossed_above_second"),
            check_exact=True,
        )

    def test_raise_mode_stops_on_first_error_with_indicator_context(self) -> None:
        pipeline = bta.IndicatorPipeline("strict").add("money_flow_index")
        with self.assertRaisesRegex(IndicatorExecutionError, "money_flow_index failed"):
            pipeline.run(
                self.frame.drop(columns="volume"),
                errors="raise",
                show_progress=False,
            )
        self.assertEqual(pipeline.get_log()[0]["status"], "error")

    def test_collect_mode_returns_successful_results_and_reports_failures(self) -> None:
        pipeline = bta.IndicatorPipeline("collect")
        pipeline.add("relative_strength_index", period=14)
        pipeline.add("money_flow_index")
        result = pipeline.run(
            self.frame.drop(columns="volume"),
            errors="collect",
            show_progress=False,
        )

        self.assertIn("RSI_14", result)
        self.assertEqual(pipeline.summary()["successful"], 1)
        self.assertEqual(pipeline.summary()["failed"], 1)

    def test_sequential_and_multiprocess_results_are_exactly_equal(self) -> None:
        sequential = bta.IndicatorPipeline("sequential")
        parallel = bta.IndicatorPipeline("parallel")
        for pipeline in (sequential, parallel):
            pipeline.add("relative_strength_index", period=14)
            pipeline.add("average_true_range", length=14)
            pipeline.add("bollinger_bands", length=20, std_dev=2)

        sequential_result = sequential.run(self.frame, show_progress=False)
        parallel_result = parallel.run(
            self.frame,
            multiprocess=True,
            num_processes=2,
            show_progress=False,
        )
        pd.testing.assert_frame_equal(
            sequential_result,
            parallel_result,
            check_exact=True,
        )


if __name__ == "__main__":
    unittest.main()
