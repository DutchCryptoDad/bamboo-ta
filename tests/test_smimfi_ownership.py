from __future__ import annotations

import unittest
from pathlib import Path

import pandas as pd

import bamboo_ta as bta
from bamboo_ta.momentum import stochastic_momentum_index_mfi


class StochasticMomentumIndexMfiOwnershipTests(unittest.TestCase):
    def test_only_canonical_public_implementation_remains(self) -> None:
        package_root = Path(bta.__file__).resolve().parent

        self.assertFalse(
            (package_root / "momentum" / "stochastic_momentum_index_mfi_backup.py").exists()
        )
        self.assertFalse(hasattr(bta, "stochastic_momentum_index_mfi_backup"))
        self.assertIs(bta.stochastic_momentum_index_mfi, stochastic_momentum_index_mfi)

    def test_canonical_output_contract(self) -> None:
        index = pd.date_range("2026-01-01", periods=60, freq="D")
        close = pd.Series(range(100, 160), index=index, dtype=float)
        high = close + 2.0
        low = close - 2.0
        volume = pd.Series(
            [1000 + ((position % 7) - 3) * 50 for position in range(60)],
            index=index,
            dtype=float,
        )

        result = stochastic_momentum_index_mfi(high, low, close, volume)

        self.assertEqual(result.index.tolist(), index.tolist())
        self.assertEqual(len(result.columns), 8)
        self.assertEqual(result.columns[0], "SMIMFI_13_13_5_5")


if __name__ == "__main__":
    unittest.main()
