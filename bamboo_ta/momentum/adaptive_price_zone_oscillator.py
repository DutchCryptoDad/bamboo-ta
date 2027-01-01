"""Adaptive Price Zone Oscillator for closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta._trailing import ema, hold
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def adaptive_price_zone_oscillator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 21,
    smooth: int = 5,
    threshold: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Follow a breakout state across adaptive typical-price boundaries."""
    positive(length=length, smooth=smooth)
    bounded(threshold, 0)
    if any(
        verify_series(series, 1) is None
        for series in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Compare HLC3 to the previous EMA plus or minus threshold times the EMA of absolute HLC3 changes.
    typical = (high + low + close) / 3
    width = threshold * ema(typical.diff().abs(), length)
    center = ema(typical, smooth)
    direction = hold(typical > (center + width).shift(), typical < (center - width).shift())
    values = direction, cross_up(direction), cross_down(direction)
    result = pd.DataFrame(
        dict(zip(["apzo_trend", "apzo_up", "apzo_down"], values, strict=True)), index=high.index
    )
    for label in ["apzo_trend", "apzo_up", "apzo_down"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


adaptive_price_zone_oscillator.__doc__ = """
Name:
    Adaptive Price Zone Oscillator

Description:
    Follow a breakout state across adaptive typical-price boundaries.

Sources:
    Adaptive Price Zone Oscillator [QuantAlgo] by QuantAlgo, Pine v6, revision 171548 (MPL-2.0).
    https://www.tradingview.com/script/3VKZ57Sl-Adaptive-Price-Zone-Oscillator-QuantAlgo/

Formula:
    Compare HLC3 to the previous EMA plus or minus threshold times the EMA of absolute HLC3
    changes. Carry direction inside the zone. First possible direction is on bar three.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    EMAs start at the first valid observation. Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Direction from -1 to 1, initially zero. Read flags on the bar that confirms the condition.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 21.
    - smooth (int): Smoothing period. Default is 5.
    - threshold (float): Boundary multiplier or proximity limit. Default is 2.0.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns apzo_trend, apzo_up, apzo_down. Empty input returns None. A prefix
    adds prefix_ before each column.

Column meaning + practical usage:
    apzo_trend:
        Direction from -1 to 1, initially zero.
    apzo_up:
        Transition into positive state.
    apzo_down:
        Transition into negative state.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['apzo_trend', 'apzo_up', 'apzo_down']] = bta.adaptive_price_zone_oscillator(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.adaptive_price_zone_oscillator(df['high'], df['low'], df['close'])
    feature = result['apzo_trend']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.adaptive_price_zone_oscillator(length=23, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("adaptive_price_zone_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['apzo_down'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(adaptive_price_zone_oscillator)


if __name__ == "__main__":
    test()
