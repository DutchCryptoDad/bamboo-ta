import unittest

import numpy as np
import pandas as pd
from pandas.testing import assert_series_equal

from bamboo_ta import macd_v


class MacdVCalculationTests(unittest.TestCase):
    def test_matches_independent_ema_and_atr_formula(self) -> None:
        close = pd.Series(np.linspace(100.0, 140.0, 80) + np.sin(np.arange(80)))
        high = close + 2.0
        low = close - 1.5
        actual = macd_v(high, low, close)

        fast = close.ewm(span=12, adjust=False).mean()
        slow = close.ewm(span=26, adjust=False).mean()
        true_range = pd.concat(
            [high - low, (high - close.shift()).abs(), (low - close.shift()).abs()],
            axis=1,
        ).max(axis=1)
        atr = true_range.ewm(alpha=1 / 26, adjust=False).mean()
        expected_line = ((fast - slow) / atr.replace(0, np.nan)) * 100
        expected_signal = expected_line.ewm(span=9, adjust=False).mean()

        assert_series_equal(actual["macd_v"], expected_line, check_names=False, atol=1e-9)
        assert_series_equal(actual["macd_v_signal"], expected_signal, check_names=False, atol=1e-9)


if __name__ == "__main__":
    unittest.main()
