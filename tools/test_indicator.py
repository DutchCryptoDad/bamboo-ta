#!/usr/bin/env python3
"""Checkout compatibility wrapper for :mod:`bamboo_ta.test_indicators`."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if not __package__ and (ROOT / "bamboo_ta").is_dir():
    sys.path.insert(0, str(ROOT))

from bamboo_ta.test_indicators import main  # noqa: E402
from bamboo_ta.testing import public_indicators as public_indicators  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
