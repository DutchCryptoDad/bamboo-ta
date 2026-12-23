from __future__ import annotations

import contextlib
import io
import unittest
from unittest.mock import patch

import pandas as pd

import bamboo_ta as bta
from tools import test_indicator as cli


class IndicatorCliTests(unittest.TestCase):
    def test_public_registry_resolves_exported_indicator_only(self) -> None:
        indicators = cli.public_indicators()

        self.assertIs(indicators["relative_strength_index"], bta.relative_strength_index)
        self.assertNotIn("test_indicator", indicators)
        self.assertNotIn("Strategy", indicators)

    def test_success_reports_callable_inputs_type_and_shape(self) -> None:
        stdout = io.StringIO()

        with contextlib.redirect_stdout(stdout):
            exit_code = cli.main(["relative_strength_index", "1d"])

        output = stdout.getvalue()
        self.assertEqual(exit_code, 0)
        self.assertIn("Callable: bamboo_ta.momentum.relative_strength_index", output)
        self.assertIn("Inputs:", output)
        self.assertIn("Result Type: Series", output)
        self.assertIn("Shape:", output)
        self.assertIn("✓ Test passed", output)

    def test_unknown_indicator_exits_nonzero_with_suggestion(self) -> None:
        stderr = io.StringIO()

        with contextlib.redirect_stderr(stderr):
            exit_code = cli.main(["relative_strenght_index", "1d"])

        self.assertEqual(exit_code, 2)
        self.assertIn("Unknown public indicator", stderr.getvalue())
        self.assertIn("relative_strength_index", stderr.getvalue())

    def test_calculation_exception_exits_nonzero_with_cause(self) -> None:
        stdout = io.StringIO()
        stderr = io.StringIO()

        with patch.object(bta, "test_indicator", side_effect=RuntimeError("calculation broke")):
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                exit_code = cli.main(["relative_strength_index", "1d"])

        self.assertEqual(exit_code, 1)
        self.assertIn("RuntimeError: calculation broke", stderr.getvalue())

    def test_invalid_output_is_rejected_by_core_harness(self) -> None:
        def invalid_indicator(close: pd.Series) -> list[float]:
            return close.head(2).tolist()

        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(TypeError, "Unsupported indicator output type"):
                bta.test_indicator(invalid_indicator, "1d")


if __name__ == "__main__":
    unittest.main()
