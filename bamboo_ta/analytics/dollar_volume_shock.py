"""Closed-bar dollar volume shock."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def dollar_volume_shock(
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Z-score of log traded notional using sample deviation."""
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
    result = core.distance(core.log(close * volume), length)
    offset = get_offset(offset)
    result = core.output(result, close.index, "dollar_volume_shock", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


dollar_volume_shock.__doc__ = """
Name:
    Dollar Volume Shock

Description:
    Z-score of log traded notional using sample deviation.

Sources:
    OHLCV liquidity estimators using bar-level observations.

Formula:
    result = distance(log(close * volume), length)

Availability:
    Requires 20 valid observations by default. Read at the current close. Undefined ratios
    remain missing before optional filling.

Interpretation:
    Positive values identify unusually high trading activity.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - volume (pd.Series): Traded quantity.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: dollar_volume_shock on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    dollar_volume_shock:
        Positive values identify unusually high trading activity.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.dollar_volume_shock(df['close'], df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.dollar_volume_shock(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("dollar_volume_shock", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Prices and reported volumes are proxies for execution conditions.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(dollar_volume_shock)


if __name__ == "__main__":
    test()
