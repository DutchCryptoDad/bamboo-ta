"""Webby’s RSI for closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def webbys_rsi(
    low: pd.Series,
    close: pd.Series,
    length: int = 21,
    smooth: int = 10,
    exponential: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure the low relative to the closing EMA. This is a pullback distance, not Wilder RSI."""
    positive(length=length, smooth=smooth)
    if not isinstance(exponential, bool):
        raise ValueError("exponential must be a boolean")
    if any(
        verify_series(series, 1) is None
        for series in (
            low,
            close,
        )
    ):
        return None
    low = low.astype(float)
    close = close.astype(float)
    # Divide low minus EMA by close and scale by 100.
    distance = ratio(100 * (low - ema(close, length)), close)
    average = ema(distance, smooth) if exponential else mean(distance, smooth)
    values = distance, distance.where(distance > 0), average.clip(lower=0).fillna(0)
    result = pd.DataFrame(
        dict(zip(["webby_distance", "webby_visible", "webby_average"], values, strict=True)),
        index=low.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


webbys_rsi.__doc__ = """
Name:
    Webby’s RSI

Description:
    Measure the low relative to the closing EMA. This is a pullback distance, not Wilder RSI.

Sources:
    Webby's RSI by LevelUpTools, Pine v5, revision 200679 (MPL-2.0).
    https://www.tradingview.com/script/SkO2zea5/

Formula:
    Divide low minus EMA by close and scale by 100. Average the signed values before clipping.
    SMA requires smooth observations. EMA starts immediately.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    EMAs start at the first valid observation. Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    Signed percentage distance. Compare consecutive valid observations.

Parameters:
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 21.
    - smooth (int): Smoothing period. Default is 10.
    - exponential (bool): Use an EMA instead of SMA for the overlay. Default is False.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns webby_distance, webby_visible, webby_average. Empty input returns
    None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    webby_distance:
        Signed percentage distance.
    webby_visible:
        Positive plot values only.
    webby_average:
        Nonnegative average as displayed by the study.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['webby_distance', 'webby_visible', 'webby_average']] = bta.webbys_rsi(df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.webbys_rsi(df['low'], df['close'])
    feature = result['webby_distance']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.webbys_rsi(exponential=True, smooth=7, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("webbys_rsi", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(webbys_rsi)


if __name__ == "__main__":
    test()
