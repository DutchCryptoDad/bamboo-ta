"""Closed-bar vwap drift."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def vwap_drift(
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """One-bar fractional change of rolling VWAP."""
    length = core.count(length, 2)
    if any(
        verify_series(value, 1) is None
        for value in (
            close,
            volume,
        )
    ):
        return None
    if not core.validate(close, volume):
        return None
    close = core.clean(close)
    volume = core.clean(volume)
    result = core.ret(core.weighted(close, volume, length))
    offset = get_offset(offset)
    result = core.output(result, close.index, "vwap_drift", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


vwap_drift.__doc__ = """
Name:
    VWAP Drift

Description:
    One-bar fractional change of rolling VWAP.

Sources:
    Empirical volume-weighted price distribution using close as the bar price.

Formula:
    result = ret(weighted(close, volume, length))

Availability:
    Requires 21 complete rows by default. Read at the current close. Undefined ratios remain
    missing before optional filling.

Interpretation:
    Positive when the volume-weighted center moves up.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - volume (pd.Series): Traded quantity.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: vwap_drift on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    vwap_drift:
        Positive when the volume-weighted center moves up.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.vwap_drift(df['close'], df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.vwap_drift(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("vwap_drift", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Closing-price allocation approximates trade-level volume profiles.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(vwap_drift)


if __name__ == "__main__":
    test()
