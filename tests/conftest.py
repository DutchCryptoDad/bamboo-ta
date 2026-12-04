"""Shared pytest and Hypothesis configuration."""

from __future__ import annotations

import os

from hypothesis import settings


settings.register_profile(
    "ci",
    max_examples=1,
    deadline=None,
    derandomize=True,
    print_blob=True,
)
settings.register_profile(
    "full",
    max_examples=5,
    deadline=None,
    derandomize=True,
    print_blob=True,
)
settings.load_profile(os.getenv("BAMBOO_TA_HYPOTHESIS_PROFILE", "ci"))
