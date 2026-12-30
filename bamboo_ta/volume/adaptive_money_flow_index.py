"""Closed-candle Adaptive Money Flow Index calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def adaptive_money_flow_index(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 14,
    span: int = 300,
    iterations: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Locate money flow relative to three clusters fitted on trailing observations."""
    positive(length=length)
    positive(span=span)
    positive(iterations=iterations)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    if iterations > 100:
        raise ValueError("iterations must not exceed 100")
    price = (high + low + close) / 3
    flow = price * volume
    pos = flow.where(price.diff() > 0, 0.0).where(price.diff().notna()).rolling(length).sum()
    neg = flow.where(price.diff() < 0, 0.0).where(price.diff().notna()).rolling(length).sum()
    raw = ratio(pos * 100, pos + neg)
    samples = raw.to_numpy()
    centers = np.full((len(raw), 3), np.nan)
    last = np.array([20.0, 50.0, 80.0])
    for i, x in enumerate(samples):
        if x > 0:
            data = samples[max(0, i - span) : i + 1]
            data = data[np.isfinite(data)]
            last = np.array([20.0, 50.0, 80.0])
            for _ in range(iterations):
                a, b = (last[0] + last[1]) / 2, (last[1] + last[2]) / 2
                groups = (data[data < a], data[(data > a) & (data < b)], data[data > b])
                updated = np.array([g.mean() if len(g) else np.nan for g in groups])
                if np.array_equal(last, updated):
                    break
                last = updated
                if np.isnan(last).any():
                    if _ + 1 < iterations:
                        last[:] = np.nan
                    break
        centers[i] = last
    floor, center, top = [pd.Series(col, index=raw.index) for col in centers.T]
    values = raw, floor, center, top, ratio(100 * (raw - floor), top - floor)
    result = pd.DataFrame(
        dict(
            zip(
                ["amfi_raw", "amfi_low", "amfi_mid", "amfi_high", "amfi_adjusted"],
                values,
                strict=True,
            )
        ),
        index=high.index,
    )
    for label in []:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


adaptive_money_flow_index.__doc__ = """
Name:
    Adaptive Money Flow Index

Description:
    Locate money flow relative to three clusters fitted on trailing observations.

Sources:
    AI Adaptive Money Flow Index (Clustering) [AlgoAlpha] by AlgoAlpha, Pine v5, revision 177375 (MPL-2.0).
    https://www.tradingview.com/script/8c9igEZv-AI-Adaptive-Money-Flow-Index-Clustering-AlgoAlpha/

Formula:
    Calculate typical-price MFI from length flows. Refit from 20, 50 and 80 on each bar using
    the latest span plus one scores. Ignore equal-distance ties. Leave the score undefined
    without directed flow. Keep the prior centers on zero or missing MFI and report undefined
    centers if a cluster empties. Scale by the distance between outer centers.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Money flow index. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - volume (pd.Series): Aligned candle volume values.
    - length (int): Main lookback in bars. Default is 14.
    - span (int): Secondary lookback. Default is 300.
    - iterations (int): Iterations period. Default is 5.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns amfi_raw, amfi_low, amfi_mid, amfi_high, amfi_adjusted. Empty input
    returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    amfi_raw:
        Money flow index.
    amfi_low:
        Low cluster center.
    amfi_mid:
        Middle cluster center.
    amfi_high:
        High cluster center.
    amfi_adjusted:
        Unclipped adjusted score.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['amfi_raw', 'amfi_low', 'amfi_mid', 'amfi_high', 'amfi_adjusted']] = bta.adaptive_money_flow_index(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Inspect one output
    result = bta.adaptive_money_flow_index(df['high'], df['low'], df['close'], df['volume'])
    feature = result['amfi_raw']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.adaptive_money_flow_index(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("adaptive_money_flow_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(adaptive_money_flow_index)


if __name__ == "__main__":
    test()
