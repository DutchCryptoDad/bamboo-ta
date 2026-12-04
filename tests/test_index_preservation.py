from __future__ import annotations

import inspect
import unittest
from pathlib import Path

import pandas as pd

import bamboo_ta as bta


INDEXED_INDICATORS = (
    "accumulation_distribution_index",
    "accumulation_distribution_oscillator",
    "accumulation_on_balance_volume",
    "chaikin_money_flow",
    "ease_of_movement",
    "force_index",
    "hurst_winter_channel",
    "klinger_volume_oscillator",
    "money_flow_index",
    "on_balance_volume",
    "on_balance_volume_oscillator",
    "price_volume",
    "price_volume_rank",
    "price_volume_stochastic_divergence",
    "price_volume_trend",
    "relative_volume",
    "time_relative_volume_oscillator",
    "volume_weighted_average_price",
    "volume_weighted_average_price_bands",
    "vwap_divergence",
)


def load_ohlcv() -> pd.DataFrame:
    frame = pd.read_json(Path("bamboo_ta/data/BTC_USDT-1d.json"))
    frame.columns = ["date", "open", "high", "low", "close", "volume"]
    return frame


def call_indicator(name: str, frame: pd.DataFrame) -> pd.Series | pd.DataFrame:
    function = getattr(bta, name)
    aliases = {
        "open_": "open",
        "high": "high",
        "low": "low",
        "close": "close",
        "volume": "volume",
    }
    kwargs = {
        parameter: frame[column].copy()
        for parameter, column in aliases.items()
        if parameter in inspect.signature(function).parameters
    }
    return function(**kwargs)


class IndexPreservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.range_frame = load_ohlcv()

    def test_time_series_outputs_preserve_supported_indexes_and_values(self) -> None:
        index_variants = (
            pd.RangeIndex(len(self.range_frame)),
            pd.date_range("2024-01-01", periods=len(self.range_frame), freq="h"),
            pd.Index(range(1000, 1000 + len(self.range_frame) * 3, 3)),
        )
        for name in INDEXED_INDICATORS:
            expected = call_indicator(name, self.range_frame).reset_index(drop=True)
            for index in index_variants:
                with self.subTest(indicator=name, index_type=type(index).__name__):
                    indexed_frame = self.range_frame.copy()
                    indexed_frame.index = index
                    result = call_indicator(name, indexed_frame)
                    self.assertTrue(result.index.equals(index))
                    if isinstance(result, pd.Series):
                        pd.testing.assert_series_equal(
                            expected,
                            result.reset_index(drop=True),
                            check_exact=True,
                        )
                    else:
                        pd.testing.assert_frame_equal(
                            expected,
                            result.reset_index(drop=True),
                            check_exact=True,
                        )

    def test_accessor_append_preserves_frame_index_and_populates_values(self) -> None:
        for name in ("money_flow_index", "positive_volume_index", "vwap_divergence"):
            with self.subTest(indicator=name):
                frame = self.range_frame.copy()
                frame.index = pd.date_range("2024-01-01", periods=len(frame), freq="h")
                original_index = frame.index.copy()
                original_columns = set(frame.columns)
                result = frame.bta._call_indicator(name, append=True)
                self.assertTrue(frame.index.equals(original_index))
                appended = [column for column in frame.columns if column not in original_columns]
                self.assertTrue(appended)
                for column in appended:
                    pd.testing.assert_series_equal(
                        frame[column],
                        result[column] if isinstance(result, pd.DataFrame) else result,
                        check_names=False,
                        check_exact=True,
                    )


if __name__ == "__main__":
    unittest.main()
