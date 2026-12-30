"""Closed-bar volume return lead lag."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def volume_return_lead_lag(
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Correlation of previous volume with absolute current simple returns."""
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
    result = core.windows(volume.shift(), length, core.corr, core.ret(close).abs())
    offset = get_offset(offset)
    result = core.output(result, close.index, "volume_return_lead_lag", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


volume_return_lead_lag.__doc__ = """
Name:
    Volume Return Lead Lag

Description:
    Correlation of previous volume with absolute current simple returns.

Sources:
    OHLCV liquidity estimators using bar-level observations.

Formula:
    result = windows(volume.shift(), length, corr, ret(close).abs())

Availability:
    Requires 21 valid observations by default. Read at the current close. Undefined ratios
    remain missing before optional filling.

Interpretation:
    Positive values indicate large moves often follow higher volume.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - volume (pd.Series): Traded quantity.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: volume_return_lead_lag on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    volume_return_lead_lag:
        Positive values indicate large moves often follow higher volume.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.volume_return_lead_lag(df['close'], df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.volume_return_lead_lag(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_return_lead_lag", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Prices and reported volumes are proxies for execution conditions.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_return_lead_lag)


if __name__ == "__main__":
    test()
