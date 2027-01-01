"""RSI Normalized Fisher for closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up, highest, lowest, mean
from bamboo_ta._pine_stats import ratio, rsi
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def rsi_normalized_fisher(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    smooth: int = 9,
    fisher_length: int = 10,
    oversold: float = 30.0,
    overbought: float = 70.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Classify RSI crossings using a smoothed range position on a 0 to 100 scale."""
    positive(length=length, smooth=smooth, fisher_length=fisher_length)
    bounded(oversold, 0)
    bounded(overbought, 0)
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
    # Use Wilder RSI against its SMA.
    bounded(oversold, 0, 50)
    bounded(overbought, 50, 100)
    strength = rsi(close, length)
    average = mean(strength, smooth)
    floor = lowest(low, fisher_length)
    position = ratio(high + low - 2 * floor, highest(high, fisher_length) - floor) - 1
    history = []
    previous = 0.0
    for point in position:
        previous = 0.33 * point + 0.67 * (0 if pd.isna(previous) else previous)
        history.append(previous)
    score = (pd.Series(history, index=close.index) + 1) * 50
    buy = cross_up(strength - average) & (score < oversold)
    sell = cross_down(strength - average) & (score > overbought)
    values = (
        strength,
        average,
        score,
        buy & (strength < oversold) & (average < oversold),
        buy & (strength > oversold) & (strength < 50),
        sell & (strength > overbought) & (average > overbought),
        sell & (strength < overbought) & (strength > 50),
    )
    result = pd.DataFrame(
        dict(
            zip(
                [
                    "rnf_rsi",
                    "rnf_average",
                    "rnf_fisher",
                    "rnf_strong_buy",
                    "rnf_weak_buy",
                    "rnf_strong_sell",
                    "rnf_weak_sell",
                ],
                values,
                strict=True,
            )
        ),
        index=high.index,
    )
    for label in ["rnf_strong_buy", "rnf_weak_buy", "rnf_strong_sell", "rnf_weak_sell"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


rsi_normalized_fisher.__doc__ = """
Name:
    RSI Normalized Fisher

Description:
    Classify RSI crossings using a smoothed range position on a 0 to 100 scale.

Sources:
    RSI + Normalized Fisher Transform with Signals by LeafAlgo, Pine v6, revision 179791 (MPL-2.0).
    https://www.tradingview.com/script/AkqrrAJG-RSI-Normalized-Fisher-Transform-with-Signals/

Formula:
    Use Wilder RSI against its SMA. Smooth the centered HL2 range position with weights 0.33
    and 0.67 starting at zero. The source does not apply a logarithm. A crossing needs
    consecutive valid averages.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Wilder RSI. Read flags on the bar that confirms the condition.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 14.
    - smooth (int): Smoothing period. Default is 9.
    - fisher_length (int): Extrema period. Default is 10.
    - oversold (float): Lower score threshold. Default is 30.0.
    - overbought (float): Upper score threshold. Default is 70.0.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rnf_rsi, rnf_average, rnf_fisher, rnf_strong_buy, rnf_weak_buy,
    rnf_strong_sell, rnf_weak_sell. Empty input returns None. A prefix adds prefix_ before
    each column.

Column meaning + practical usage:
    rnf_rsi:
        Wilder RSI.
    rnf_average:
        Signal average.
    rnf_fisher:
        Smoothed range score.
    rnf_strong_buy:
        Both lines below the lower limit on upward cross with low score.
    rnf_weak_buy:
        Upward cross below 50 with low score.
    rnf_strong_sell:
        Both lines above upper limit on downward cross with high score.
    rnf_weak_sell:
        Downward cross above 50 with high score.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rnf_rsi', 'rnf_average', 'rnf_fisher', 'rnf_strong_buy', 'rnf_weak_buy', 'rnf_strong_sell', 'rnf_weak_sell']] = bta.rsi_normalized_fisher(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.rsi_normalized_fisher(df['high'], df['low'], df['close'])
    feature = result['rnf_rsi']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.rsi_normalized_fisher(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rsi_normalized_fisher", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['rnf_weak_sell'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rsi_normalized_fisher)


if __name__ == "__main__":
    test()
