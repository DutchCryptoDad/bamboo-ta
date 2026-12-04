#!/usr/bin/env python3
"""Checkout compatibility wrapper for :mod:`bamboo_ta.test_indicators`."""

from bamboo_ta.test_indicators import main
from bamboo_ta.testing import public_indicators


if __name__ == "__main__":
    raise SystemExit(main())
