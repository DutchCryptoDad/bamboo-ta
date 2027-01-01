"""Independent Python calculation of LazyBear's corrected Squeeze Momentum."""

from numbers import Integral, Real

import numpy as np
import pandas as pd

from bamboo_ta._rolling import _rolling_reduce
from bamboo_ta.utils import calculate_stdev, finalize_dataframe, get_offset, verify_series


def _endpoint(values: pd.Series, length: int) -> pd.Series:
    """Evaluate the trailing least-squares line at its newest observation."""
    if length == 1 or length > len(values):
        return values if length == 1 else pd.Series(np.nan, index=values.index)
    center = (length - 1) / 2
    x = np.arange(length, dtype=float) - center
    weights = 1 / length + center * x / (x @ x)
    return _rolling_reduce(values, length, lambda block: block @ weights)


def squeeze_momentum(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    bb_length: int = 20,
    bb_mult: float = 2.0,
    kc_length: int = 20,
    kc_mult: float = 1.5,
    use_true_range: bool = True,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Return regression momentum and three mutually exclusive squeeze states."""
    for name, length in (("bb_length", bb_length), ("kc_length", kc_length)):
        if isinstance(length, bool) or not isinstance(length, Integral) or length < 1:
            raise ValueError(f"{name} must be a positive integer")
    for name, mult in (("bb_mult", bb_mult), ("kc_mult", kc_mult)):
        if (
            isinstance(mult, bool)
            or not isinstance(mult, Real)
            or not np.isfinite(mult)
            or mult < 0
        ):
            raise ValueError(f"{name} must be finite and non-negative")
    if not isinstance(use_true_range, (bool, np.bool_)):
        raise ValueError("use_true_range must be boolean")

    # BB = SMA(close) +/- bb_mult * population standard deviation. KC = SMA(close) +/- kc_mult *
    # SMA(range). Fit a trailing straight line to close minus the average of the high-low
    # channel midpoint and the KC mean. Evaluate it at the last observation. For a one-
    # observation fit use the observation itself.
    required = min(bb_length, kc_length)
    high = verify_series(high, required)
    low = verify_series(low, required)
    close = verify_series(close, required)
    if high is None or low is None or close is None:
        return None

    bb_mean = close.rolling(bb_length).mean()
    deviation = bb_mult * calculate_stdev(close, bb_length, ddof=0)
    kc_mean = close.rolling(kc_length).mean()
    if use_true_range:
        # Pine ta.tr requires a previous close, including on the first row.
        previous = close.shift()
        spread = np.maximum(high, previous) - np.minimum(low, previous)
    else:
        spread = high - low
    width = kc_mult * spread.rolling(kc_length).mean()
    above = bb_mean + deviation
    below = bb_mean - deviation
    inside = (below > kc_mean - width) & (above < kc_mean + width)
    outside = (below < kc_mean - width) & (above > kc_mean + width)

    midpoint = (high.rolling(kc_length).max() + low.rolling(kc_length).min()) / 2
    momentum = _endpoint(close - (midpoint + kc_mean) / 2, kc_length)
    result = pd.DataFrame(
        {
            "sqzmom": momentum,
            "squeeze_on": inside.astype(int),
            "squeeze_off": outside.astype(int),
            "squeeze_neutral": (~(inside | outside)).astype(int),
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


squeeze_momentum.__doc__ = """
Name:
    Squeeze Momentum (LazyBear)

Description:
    Compares Bollinger Bands with Keltner Channels and estimates momentum
    at the current close. The histogram first appears on candle 2 * kc_length
    minus 1 (39 by default). A missing input invalidates affected windows.
    The channel needs kc_length ranges and the first true range is missing.
    Until both bands are ready the state is neutral, as in the v6 reference.

Sources:
    LazyBear, Squeeze Momentum Indicator, corrected September 29, 2014.
    https://www.tradingview.com/script/nqQ1DT5a-Squeeze-Momentum-Indicator-LazyBear/

Formula:
    BB = SMA(close) +/- bb_mult * population standard deviation.
    KC = SMA(close) +/- kc_mult * SMA(range).
    Fit a trailing straight line to close minus the average of the high-low
    channel midpoint and the KC mean. Evaluate it at the last observation.
    For a one-observation fit use the observation itself.

Availability:
    Leading missing rows on the default reference input: 38
    (sqzmom); 0 (squeeze_on, squeeze_off, squeeze_neutral). A zero flag can precede valid
    inputs. Evaluate signals on closed candles.

Interpretation:
    Read sqzmom alongside squeeze_on on the same row. The individual fields are described
    below.

Parameters:
    - high (pd.Series): Candle highs.
    - low (pd.Series): Candle lows.
    - close (pd.Series): Closing prices.
    - bb_length (int): Positive Bollinger window. Default is 20.
    - bb_mult (float): Non-negative Bollinger multiplier. Default is 2.0.
    - kc_length (int): Positive channel and regression window. Default is 20.
    - kc_mult (float): Non-negative Keltner multiplier. Default is 1.5.
    - use_true_range (bool): Include the previous close in the range. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns sqzmom, squeeze_on, squeeze_off and squeeze_neutral.
    Returns None when fewer rows than the shorter window are supplied.

Column meaning + practical usage:
    sqzmom:
        Calculation in local variables: _endpoint(close - (midpoint + kc_mean) / 2, kc_length)
    squeeze_on:
        One when (below > kc_mean - width) & (above < kc_mean + width), otherwise zero.
    squeeze_off:
        One when (below < kc_mean - width) & (above > kc_mean + width), otherwise zero.
    squeeze_neutral:
        Calculation in local variables: (~(inside | outside)).astype(int)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct multi-column assignment
    columns = ['sqzmom', 'squeeze_on', 'squeeze_off', 'squeeze_neutral']
    df[columns] = bta.squeeze_momentum(df['high'], df['low'], df['close'])

    # Method 2: Join the four output columns with distinct labels
    result = bta.squeeze_momentum(df['high'], df['low'], df['close'])
    df = df.join(result.add_prefix("lb_"))

    # Method 3: Use a shorter channel with prefixed outputs
    fast = df.bta.squeeze_momentum(kc_length=12, prefix='fast', lookahead=False)
    df['fast_momentum'] = fast['fast_sqzmom']

    # Method 4: Select an individual output
    result = bta.squeeze_momentum(df['high'], df['low'], df['close'])
    feature = result['sqzmom']

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("squeeze_momentum", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The independent BB multiplier distinguishes the corrected revision.
    For the older shared multiplier set bb_mult equal to kc_mult.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(squeeze_momentum)


if __name__ == "__main__":
    test()
