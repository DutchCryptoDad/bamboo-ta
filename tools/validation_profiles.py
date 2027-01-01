"""Fixed comparison budgets for offline indicator validation."""

from types import MappingProxyType
from typing import NamedTuple


class Tolerance(NamedTuple):
    atol: float
    rtol: float


PROFILES = MappingProxyType(
    {
        "regression": Tolerance(1e-9, 0.0),
        "mathematical": Tolerance(1e-9, 0.0),
        "external": Tolerance(1e-8, 1e-10),
    }
)


def tolerance(profile: str, *, exact: bool = False) -> Tolerance:
    if not isinstance(profile, str) or profile not in PROFILES:
        raise ValueError(f"Unknown validation profile {profile!r}")
    return Tolerance(0.0, 0.0) if exact else PROFILES[profile]


def same_four_decimals(left: float, right: float) -> bool:
    """Compare finite values by decimal prefix, without binary rounding artifacts."""
    from decimal import Decimal

    a, b = Decimal(str(left)), Decimal(str(right))
    if not a.is_finite() or not b.is_finite():
        return False
    return int(a.scaleb(4)) == int(b.scaleb(4))
