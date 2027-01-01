"""Closed-candle Momentum Burst calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean, roc
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def momentum_burst(
    close: pd.Series,
    volume: pd.Series,
    length: int = 65,
    threshold: int = 4,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Combine daily-style percentage bursts on growing volume with a seven-bar average outside a five percent slow band."""
    positive(length=length, threshold=threshold)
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
    change = roc(close, 1)
    bull = (change >= threshold) & (volume > volume.shift())
    bear = (change <= -threshold) & (volume > volume.shift())
    quick = mean(close, 7)
    slow = mean(close, length)
    positive_trend = quick > 1.05 * slow
    negative_trend = quick < 0.95 * slow
    result = pd.DataFrame(
        {
            "mburst_bull": bull.astype(int),
            "mburst_bear": bear.astype(int),
            "mburst_positive_trend": positive_trend.astype(int),
            "mburst_negative_trend": negative_trend.astype(int),
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


momentum_burst.__doc__ = """
Name:
    Momentum Burst

Description:
    Combine daily-style percentage bursts on growing volume with a seven-bar average outside a
    five percent slow band.

Sources:
    Momentum Burst + Absolute Momentum(TI65) + EP9M) by trade2swing, Pine v6, revision 174170 (MPL-2.0).
    https://www.tradingview.com/script/5oAFP2HH/

Formula:
    change = roc(close, 1)
    bull = (change >= threshold) & (volume > volume.shift())
    bear = (change <= -threshold) & (volume > volume.shift())
    quick = mean(close, 7)
    slow = mean(close, length)
    positive_trend = quick > 1.05 * slow
    negative_trend = quick < 0.95 * slow

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: mburst_bull=0, mburst_bear=0, mburst_positive_trend=0, mburst_negative_trend=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Combine daily-style percentage bursts on growing volume with a seven-bar average outside a
    five percent slow band. Read the current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 65.
    - threshold (int): Percentage threshold. Default is 4.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mburst_bull, mburst_bear, mburst_positive_trend, mburst_negative_trend.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    mburst_bull:
        Event flag for bull (1 when true, otherwise 0).
    mburst_bear:
        Event flag for bear (1 when true, otherwise 0).
    mburst_positive_trend:
        Event flag for positive trend (1 when true, otherwise 0).
    mburst_negative_trend:
        Event flag for negative trend (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['mburst_bull', 'mburst_bear', 'mburst_positive_trend', 'mburst_negative_trend']] = bta.momentum_burst(df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.momentum_burst(length=67, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("momentum_burst", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(momentum_burst)


if __name__ == "__main__":
    test()
