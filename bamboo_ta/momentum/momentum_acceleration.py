"""Closed-bar calculation for archive study 5388."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import select_source
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def momentum_acceleration(
    close: pd.Series,
    volume: pd.Series,
    length: int = 10,
    mode: str = "price",
    scale: bool = True,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate momentum acceleration."""
    positive(length=length)
    if not isinstance(scale, (bool, np.bool_)):
        raise ValueError("scale must be boolean")
    if any(
        verify_series(x, 1) is None
        for x in (
            close,
            volume,
        )
    ):
        return None
    close = close.astype(float)
    volume = volume.astype(float)

    # First and second lagged differences of price, volume or their product divided by the time
    # step.
    source = select_source(close, volume, mode)
    step = length if scale else 1
    ma_velocity = source.diff(length) / step
    ma_acceleration = ma_velocity.diff(length) / step
    result = pd.DataFrame(
        {
            "ma_velocity": ma_velocity,
            "ma_acceleration": ma_acceleration,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


momentum_acceleration.__doc__ = """
Name:
    Momentum Acceleration

Description:
    Closed-bar outputs for Momentum and Acceleration.
    First finite candle on the reference path (one-based):
    ma_velocity=11, ma_acceleration=21.

Sources:
    animecummer, Pine Script v5, archive 5388, revision 5407.
    https://www.tradingview.com/script/kGuSqfpe-Momentum-and-Acceleration/

Formula:
    First and second lagged differences of price, volume or their product divided by the time step.

Availability:
    Leading missing rows on the default reference input: 10
    (ma_velocity); 20 (ma_acceleration). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    Read ma_velocity alongside ma_acceleration on the same row. The individual fields are
    described below.

Parameters:
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 10.
    - mode (str): One of price, volume or product. Default is 'price'.
    - scale (bool): Divide each difference by length. Default is True.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ma_velocity, ma_acceleration.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    ma_velocity:
        Calculation in local variables: source.diff(length) / step
    ma_acceleration:
        Calculation in local variables: ma_velocity.diff(length) / step

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['ma_velocity', 'ma_acceleration']
    df[columns] = bta.momentum_acceleration(df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.momentum_acceleration(length=12, mode='product', scale=False, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.momentum_acceleration(df['close'], df['volume'])
    feature = result['ma_velocity']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("momentum_acceleration", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(momentum_acceleration)


if __name__ == "__main__":
    test()
