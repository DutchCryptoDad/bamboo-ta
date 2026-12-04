#!/usr/bin/env python3
"""
Legacy compatibility wrapper.

This file keeps older commands working:
    python setup_cython.py bdist_wheel

It forwards execution to setup.py in compiled mode.
"""

from __future__ import annotations

import os
import runpy
from pathlib import Path

os.environ.setdefault("BAMBOO_TA_BUILD_COMPILED", "1")
setup_path = Path(__file__).resolve().with_name("setup.py")
runpy.run_path(str(setup_path), run_name="__main__")
