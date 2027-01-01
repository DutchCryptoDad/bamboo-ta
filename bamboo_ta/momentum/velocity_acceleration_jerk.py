"""Closed-candle Velocity Acceleration Jerk calculation."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def velocity_acceleration_jerk(
    close: pd.Series,
    length: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Difference closes three times at the same lag. Units are price changes without time normalization."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    velocity = close - close.shift(length)
    acceleration = velocity - velocity.shift(length)
    jerk = acceleration - acceleration.shift(length)
    result = pd.DataFrame(
        {"vaj_velocity": velocity, "vaj_acceleration": acceleration, "vaj_jerk": jerk},
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


velocity_acceleration_jerk.__doc__ = """
Name:
    Velocity Acceleration Jerk

Description:
    Difference closes three times at the same lag. Units are price changes without time
    normalization.

Sources:
    Velocity, Acceleration, Jerk by dwoodbrey15, Pine v5, revision 4838 (MPL-2.0).
    https://www.tradingview.com/script/cxNsplIM/

Formula:
    velocity = close - close.shift(length)
    acceleration = velocity - velocity.shift(length)
    jerk = acceleration - acceleration.shift(length)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: vaj_velocity=50, vaj_acceleration=100, vaj_jerk=150.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Difference closes three times at the same lag. Read the current row before applying any
    shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vaj_velocity, vaj_acceleration, vaj_jerk.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vaj_velocity:
        Value of velocity on the current candle.
    vaj_acceleration:
        Value of acceleration on the current candle.
    vaj_jerk:
        Value of jerk on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vaj_velocity', 'vaj_acceleration', 'vaj_jerk']] = bta.velocity_acceleration_jerk(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.velocity_acceleration_jerk(length=52, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("velocity_acceleration_jerk", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(velocity_acceleration_jerk)


if __name__ == "__main__":
    test()
