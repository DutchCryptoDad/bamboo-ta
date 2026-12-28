from __future__ import annotations

import importlib
import unittest

import pandas as pd

import bamboo_ta as bta
from bamboo_ta.testing import (
    SeriesAlignmentError,
    has_multiple_series_parameters,
    public_indicators,
)


def multiseries_indicators() -> dict[str, object]:
    """Return public indicators that declare multiple Series inputs."""
    return {
        name: function
        for name, function in public_indicators().items()
        if has_multiple_series_parameters(function)
    }


class MultiSeriesAlignmentPilotTests(unittest.TestCase):
    def setUp(self) -> None:
        index = pd.Index([10, 20, 30, 40])
        self.high = pd.Series([2.0, 3.0, 4.0, 5.0], index=index)
        self.low = pd.Series([1.0, 2.0, 3.0, 4.0], index=index)

    def test_matched_indexes_are_accepted_without_reindexing(self) -> None:
        result = bta.hl2(self.high, self.low)
        self.assertTrue(result.index.equals(self.high.index))

    def test_equal_length_different_index_is_rejected(self) -> None:
        shifted = self.low.copy()
        shifted.index = pd.Index([11, 21, 31, 41])
        with self.assertRaisesRegex(SeriesAlignmentError, "identical indexes"):
            bta.hl2(self.high, shifted)

    def test_reordered_index_is_rejected(self) -> None:
        reordered = self.low.iloc[::-1]
        with self.assertRaisesRegex(SeriesAlignmentError, "identical indexes"):
            bta.hl2(self.high, reordered)

    def test_length_mismatch_is_rejected(self) -> None:
        with self.assertRaisesRegex(SeriesAlignmentError, "has length 3"):
            bta.hl2(self.high, self.low.iloc[:-1])

    def test_duplicate_label_mismatch_is_rejected(self) -> None:
        first = self.high.copy()
        second = self.low.copy()
        first.index = pd.Index([10, 10, 20, 30])
        second.index = pd.Index([10, 20, 20, 30])
        with self.assertRaisesRegex(SeriesAlignmentError, "identical indexes"):
            bta.hl2(first, second)

    def test_every_inventoried_public_function_has_the_guard(self) -> None:
        indicators = multiseries_indicators()
        self.assertEqual(len(indicators), 158)
        self.assertIn("squeeze_momentum", indicators)
        missing = [
            name
            for name, function in indicators.items()
            if not getattr(function, "__bta_series_alignment__", False)
        ]
        self.assertEqual(missing, [])
        category_missing = []
        for name, function in indicators.items():
            category_name = function.__module__.rsplit(".", 1)[0]
            category_function = getattr(importlib.import_module(category_name), name)
            if not getattr(category_function, "__bta_series_alignment__", False):
                category_missing.append(name)
        self.assertEqual(category_missing, [])

    def test_accessor_and_direct_valid_calls_remain_identical(self) -> None:
        frame = pd.DataFrame({"high": self.high, "low": self.low})
        direct = bta.hl2(frame["high"], frame["low"])
        accessor = frame.bta._call_indicator("hl2")
        pd.testing.assert_series_equal(direct, accessor, check_exact=True)


if __name__ == "__main__":
    unittest.main()
