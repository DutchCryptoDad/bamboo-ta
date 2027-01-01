"""Closed-bar amihud illiquidity."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def amihud_illiquidity(
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Mean absolute simple return per unit of traded notional."""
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
    result = core.ratio(core.ret(close).abs(), close * volume).rolling(length).mean()
    offset = get_offset(offset)
    result = core.output(result, close.index, "amihud_illiquidity", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


amihud_illiquidity.__doc__ = """
Name:
    Amihud Illiquidity

Description:
    Mean absolute simple return per unit of traded notional.

Sources:
    Amihud absolute-return-to-notional illiquidity measure.

Formula:
    result = ratio(ret(close).abs(), close * volume).rolling(length).mean()

Availability:
    Requires 21 valid observations by default. Read at the current close. Undefined ratios
    remain missing before optional filling.

Interpretation:
    Larger values suggest more price movement per currency unit.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - volume (pd.Series): Traded quantity.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: amihud_illiquidity on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    amihud_illiquidity:
        Larger values suggest more price movement per currency unit.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.amihud_illiquidity(df['close'], df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.amihud_illiquidity(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("amihud_illiquidity", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Prices and reported volumes are proxies for execution conditions.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(amihud_illiquidity)


if __name__ == "__main__":
    test()
