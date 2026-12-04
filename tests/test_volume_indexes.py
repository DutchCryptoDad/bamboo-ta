from __future__ import annotations

import unittest

import pandas as pd
from pandas.testing import assert_frame_equal, assert_index_equal, assert_series_equal

import bamboo_ta as bta


class VolumeIndexTests(unittest.TestCase):
    @staticmethod
    def fixture(index: pd.Index) -> tuple[pd.Series, pd.Series]:
        close = pd.Series(
            [100.0, 110.0, 99.0, 108.9, 119.79, 107.811],
            index=index,
            name="close",
        )
        volume = pd.Series(
            [100.0, 110.0, 100.0, 90.0, 120.0, 120.0],
            index=index,
            name="volume",
        )
        return close, volume

    def test_hand_calculated_recursive_values(self) -> None:
        index = pd.RangeIndex(6)
        close, volume = self.fixture(index)

        pvi = bta.positive_volume_index(close, volume, signal_length=2)
        nvi = bta.negative_volume_index(close, volume, signal_length=2)

        assert_series_equal(
            pvi["pvi"],
            pd.Series([1000.0, 1100.0, 1100.0, 1100.0, 1210.0, 1210.0], name="pvi"),
            atol=1e-9,
            rtol=0,
        )
        assert_series_equal(
            nvi["nvi"],
            pd.Series([1000.0, 1000.0, 900.0, 990.0, 990.0, 990.0], name="nvi"),
            atol=1e-9,
            rtol=0,
        )

    def test_preserves_supported_caller_indexes(self) -> None:
        indexes = [
            pd.RangeIndex(6),
            pd.date_range("2026-01-01", periods=6, freq="D"),
            pd.Index([10, 30, 31, 90, 125, 900], name="custom"),
        ]

        for index in indexes:
            with self.subTest(index_type=type(index).__name__):
                close, volume = self.fixture(index)
                assert_index_equal(
                    bta.positive_volume_index(close, volume, signal_length=2).index,
                    index,
                )
                assert_index_equal(
                    bta.negative_volume_index(close, volume, signal_length=2).index,
                    index,
                )

    def test_direct_accessor_and_append_results_agree(self) -> None:
        index = pd.date_range("2026-01-01", periods=6, freq="D")
        close, volume = self.fixture(index)
        frame = pd.DataFrame({"close": close, "volume": volume})

        direct_pvi = bta.positive_volume_index(close, volume, signal_length=2)
        direct_nvi = bta.negative_volume_index(close, volume, signal_length=2)
        assert_frame_equal(
            frame.bta.positive_volume_index(signal_length=2),
            direct_pvi,
        )
        assert_frame_equal(
            frame.bta.negative_volume_index(signal_length=2),
            direct_nvi,
        )

        appended = frame.copy()
        appended.bta.positive_volume_index(signal_length=2, append=True)
        appended.bta.negative_volume_index(signal_length=2, append=True)
        assert_series_equal(appended["pvi"], direct_pvi["pvi"])
        assert_series_equal(appended["nvi"], direct_nvi["nvi"])
        assert_index_equal(appended.index, index)

    def test_offset_fill_prefix_and_input_validation(self) -> None:
        index = pd.RangeIndex(6)
        close, volume = self.fixture(index)

        result = bta.positive_volume_index(
            close,
            volume,
            signal_length=2,
            offset=1,
            fillna=-1,
            prefix="custom",
        )
        self.assertEqual(list(result.columns), ["custom_pvi", "custom_pvi_signal"])
        self.assertEqual(result.iloc[0].tolist(), [-1.0, -1.0])

        mismatched = volume.copy()
        mismatched.index = pd.RangeIndex(1, 7)
        with self.assertRaisesRegex(ValueError, "identical indexes"):
            bta.positive_volume_index(close, mismatched, signal_length=2)
        with self.assertRaisesRegex(ValueError, "identical indexes"):
            bta.negative_volume_index(close, mismatched, signal_length=2)


if __name__ == "__main__":
    unittest.main()
