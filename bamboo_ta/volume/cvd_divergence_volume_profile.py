"""CVD Divergence Volume Profile for closed candles."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import highest, lowest, mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def cvd_divergence_volume_profile(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    profile: int = 50,
    divergence: int = 10,
    threshold: float = 0.002,
    trend_filter: bool = True,
    trend_length: int = 200,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Find price extremes unconfirmed by cumulative candle-body volume near reference levels."""
    positive(profile=profile, divergence=divergence, trend_length=trend_length)
    bounded(threshold, 0)
    if not isinstance(trend_filter, bool):
        raise ValueError("trend_filter must be a boolean")
    if any(
        verify_series(series, 1) is None
        for series in (
            open_,
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    # Accumulate volume times close minus open.
    delta = (volume * (close - open_)).fillna(0).cumsum()
    upper = highest(high, profile)
    lower = lowest(low, profile)
    point = close.where(volume == highest(volume, profile)).ffill()
    near = (
        (ratio((close - upper).abs(), close) < threshold)
        | (ratio((close - lower).abs(), close) < threshold)
        | (ratio((close - point).abs(), close) < threshold)
    )
    bear = (high > highest(high, divergence).shift().fillna(0)) & (
        delta < highest(delta, divergence).shift().fillna(0)
    )
    bull = (low < lowest(low, divergence).shift().fillna(0)) & (
        delta > lowest(delta, divergence).shift().fillna(0)
    )
    basis = mean(close, trend_length)
    values = (
        delta,
        upper,
        lower,
        point,
        basis if trend_filter else basis * np.nan,
        near & bull & ((close > basis) if trend_filter else True),
        near & bear & ((close < basis) if trend_filter else True),
    )
    result = pd.DataFrame(
        dict(
            zip(
                [
                    "cvdp_delta",
                    "cvdp_high",
                    "cvdp_low",
                    "cvdp_poc",
                    "cvdp_sma",
                    "cvdp_long",
                    "cvdp_short",
                ],
                values,
                strict=True,
            )
        ),
        index=open_.index,
    )
    for label in ["cvdp_long", "cvdp_short"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


cvd_divergence_volume_profile.__doc__ = """
Name:
    CVD Divergence Volume Profile

Description:
    Find price extremes unconfirmed by cumulative candle-body volume near reference levels.

Sources:
    CVD Divergence & Volume Profile by Makadave, Pine v5, revision 193963 (MPL-2.0).
    https://www.tradingview.com/script/Mz2yrgYE/

Formula:
    Accumulate volume times close minus open. Compare with previous rolling extremes. Use
    available history for extrema. The point of control is the last close setting a window
    volume high, not a histogram maximum. The optional trend gate needs a complete SMA.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Cumulative signed proxy. Read flags on the bar that confirms the condition.

Parameters:
    - open_ (pd.Series): Aligned candle open values.
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - volume (pd.Series): Aligned candle volume values.
    - profile (int): Volume record and price range window. Default is 50.
    - divergence (int): Window for prior divergence extrema. Default is 10.
    - threshold (float): Boundary multiplier or proximity limit. Default is 0.002.
    - trend_filter (bool): Require agreement with the trend SMA. Default is True.
    - trend_length (int): Trend SMA window. Default is 200.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns cvdp_delta, cvdp_high, cvdp_low, cvdp_poc, cvdp_sma, cvdp_long,
    cvdp_short. Empty input returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    cvdp_delta:
        Cumulative signed proxy.
    cvdp_high:
        Highest price in profile.
    cvdp_low:
        Lowest price in profile.
    cvdp_poc:
        Last volume-record close.
    cvdp_sma:
        Trend average.
    cvdp_long:
        Lower low with stronger delta near a level.
    cvdp_short:
        Higher high with weaker delta near a level.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['cvdp_delta', 'cvdp_high', 'cvdp_low', 'cvdp_poc', 'cvdp_sma', 'cvdp_long', 'cvdp_short']] = bta.cvd_divergence_volume_profile(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Inspect one output
    result = bta.cvd_divergence_volume_profile(df['open'], df['high'], df['low'], df['close'], df['volume'])
    feature = result['cvdp_delta']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.cvd_divergence_volume_profile(threshold=0.02, trend_length=30, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("cvd_divergence_volume_profile", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['cvdp_short'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(cvd_divergence_volume_profile)


if __name__ == "__main__":
    test()
