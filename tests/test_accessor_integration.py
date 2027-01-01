from __future__ import annotations

import inspect
import json
import types
import unittest
from pathlib import Path
from typing import Union, get_args, get_origin, get_type_hints

import numpy as np
import pandas as pd

import bamboo_ta as bta
from bamboo_ta.testing import public_indicators
from tools.indicator_baselines import MANIFEST_PATH


SERIES_COLUMNS = {
    "open_": "open",
    "open_series": "open",
    "high": "high",
    "high_series": "high",
    "low": "low",
    "low_series": "low",
    "close": "close",
    "close_series": "close",
    "price": "close",
    "price_series": "close",
    "source_series": "close",
    "volume": "volume",
    "volume_series": "volume",
}


def is_series_annotation(annotation: object) -> bool:
    if annotation is pd.Series:
        return True
    origin = get_origin(annotation)
    return origin in (types.UnionType, Union) and any(
        is_series_annotation(argument) for argument in get_args(annotation)
    )


def accessor_inputs(
    function: object, frame: pd.DataFrame
) -> dict[str, pd.Series | pd.DataFrame] | None:
    signature = inspect.signature(function)
    try:
        annotations = get_type_hints(function)
    except (NameError, TypeError):
        annotations = {}
    from bamboo_ta.testing import sample_market_inputs

    inputs = sample_market_inputs(function, frame)
    for parameter in signature.parameters.values():
        if parameter.kind in (
            inspect.Parameter.VAR_POSITIONAL,
            inspect.Parameter.VAR_KEYWORD,
        ):
            continue
        if parameter.name in inputs:
            continue
        annotation = annotations.get(parameter.name, parameter.annotation)
        if is_series_annotation(annotation):
            column = SERIES_COLUMNS.get(parameter.name)
            if column is not None:
                inputs[parameter.name] = frame[column].copy()
            elif parameter.default is inspect.Parameter.empty:
                return None
        elif parameter.default is inspect.Parameter.empty:
            return None
    return inputs or None


def assert_result_equal(expected: object, actual: object) -> None:
    if isinstance(expected, pd.Series):
        pd.testing.assert_series_equal(expected, actual, check_exact=True)
    elif isinstance(expected, pd.DataFrame):
        pd.testing.assert_frame_equal(expected, actual, check_exact=True)
    elif isinstance(expected, np.ndarray):
        np.testing.assert_array_equal(expected, actual)
    elif isinstance(expected, tuple):
        if not isinstance(actual, tuple) or len(expected) != len(actual):
            raise AssertionError("tuple output contract differs")
        for expected_item, actual_item in zip(expected, actual):
            assert_result_equal(expected_item, actual_item)
    else:
        if type(expected) is not type(actual) or expected != actual:
            raise AssertionError("output contract differs")


class AccessorIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.frame = pd.read_json(Path("bamboo_ta/data/BTC_USDT-1d.json"))
        cls.frame.columns = ["date", "open", "high", "low", "close", "volume"]
        cls.frame["date"] = pd.to_datetime(cls.frame["date"], unit="ms")
        cls.frame = cls.frame.set_index("date")

    def test_every_ohlcv_bindable_accessor_and_pipeline_match_direct_call_exactly(self) -> None:
        compared = set()
        excluded = {"btc_macro_bull_bear_cycles"}
        for name, function in public_indicators().items():
            inputs = accessor_inputs(function, self.frame)
            if inputs is None or name in excluded:
                continue
            with self.subTest(indicator=name):
                direct = function(**inputs)
                extra = {k: v for k, v in inputs.items() if k not in SERIES_COLUMNS}
                accessor = self.frame.bta._call_indicator(name, **extra)
                assert_result_equal(direct, accessor)
                pipeline = bta.IndicatorPipeline(name).add(name, **extra)
                pipeline.run(self.frame, show_progress=False)
                assert_result_equal(direct, pipeline.get_result(name))
                compared.add(name)
        reviewed = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))["indicators"]
        for route in ("accessor", "pipeline"):
            covered = {
                name
                for name, entry in reviewed.items()
                if entry["interfaces"][route]["status"] == "covered"
            }
            self.assertEqual(compared, covered, route)

    def test_documented_explicit_accessors_execute(self) -> None:
        rsi = self.frame.bta.relative_strength_index(length=14)
        expected_rsi = bta.relative_strength_index(self.frame["close"], period=14)
        pd.testing.assert_series_equal(rsi, expected_rsi, check_exact=True)

        bands = self.frame.bta.bollinger_bands(length=20, std=2.0)
        self.assertIsInstance(bands, pd.DataFrame)
        self.assertTrue(bands.index.equals(self.frame.index))

    def test_missing_required_column_names_indicator_and_column(self) -> None:
        frame = self.frame.drop(columns="volume")
        with self.assertRaisesRegex(
            ValueError,
            "money_flow_index: volume",
        ):
            frame.bta._call_indicator("money_flow_index")

    def test_custom_primary_column_is_used_for_single_series_indicator(self) -> None:
        expected = bta.relative_strength_index(self.frame["open"])
        result = self.frame.bta._call_indicator(
            "relative_strength_index",
            column="open",
        )
        pd.testing.assert_series_equal(expected, result, check_exact=True)


if __name__ == "__main__":
    unittest.main()
