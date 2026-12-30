"""Closed-bar volume clock speed."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def volume_clock_speed(
    volume: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Current volume in units of average preceding bar volume."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (volume,)):
        return None
    if not core.validate(volume):
        return None
    volume = core.clean(volume)
    result = core.ratio(volume, volume.shift().rolling(length).mean())
    offset = get_offset(offset)
    result = core.output(result, volume.index, "volume_clock_speed", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


volume_clock_speed.__doc__ = """
Name:
    Volume Clock Speed

Description:
    Current volume in units of average preceding bar volume.

Sources:
    OHLCV liquidity estimators using bar-level observations.

Formula:
    result = ratio(volume, volume.shift().rolling(length).mean())

Availability:
    Requires 21 valid observations by default. Read at the current close. Undefined ratios
    remain missing before optional filling.

Interpretation:
    One denotes a typical bar of activity.

Parameters:
    - volume (pd.Series): Traded quantity.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: volume_clock_speed on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    volume_clock_speed:
        One denotes a typical bar of activity.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.volume_clock_speed(df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.volume_clock_speed(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_clock_speed", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Prices and reported volumes are proxies for execution conditions.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_clock_speed)


if __name__ == "__main__":
    test()
