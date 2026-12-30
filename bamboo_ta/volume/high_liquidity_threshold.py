"""Closed-bar High Liquidity Threshold calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def high_liquidity_threshold(
    volume: pd.Series,
    length: int = 20,
    threshold: float = 100.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate High Liquidity Threshold."""
    positive(length=length)
    bounded(threshold, 0)
    if any(verify_series(x, 1) is None for x in (volume,)):
        return None
    volume = volume.astype(float)

    # Scale mean volume by the threshold percentage. Compare volume to this level and smooth the
    # level.
    hlt_threshold = mean(volume, length) * (threshold / 100)
    hlt_mean = mean(hlt_threshold, length)
    hlt_high = (volume > hlt_threshold).astype(int)
    result = pd.DataFrame(
        {
            "hlt_threshold": hlt_threshold,
            "hlt_mean": hlt_mean,
            "hlt_high": hlt_high,
        },
        index=volume.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


high_liquidity_threshold.__doc__ = """
Name:
    High Liquidity Threshold

Description:
    Scale mean volume by the threshold percentage. Compare volume to this level and smooth the
    level.
    First non-missing values on the default reference path (one-based): hlt_threshold=20, hlt_mean=39, hlt_high=1.

Sources:
    LeafAlgo, Pine Script v5, archive 1477, revision 1478 (MPL-2.0).
    https://www.tradingview.com/script/slCXI7fU-High-Liquidity-Zones-and-Threshold-Volume/

Formula:
    Scale mean volume by the threshold percentage. Compare volume to this level and smooth the level.

Availability:
    Leading missing rows on the default reference input: 19
    (hlt_threshold); 38 (hlt_mean); 0 (hlt_high). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Read hlt_threshold alongside hlt_mean on the same row. The individual fields are described
    below.

Parameters:
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 20.
    - threshold (float): Comparison level. Default is 100.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hlt_threshold, hlt_mean, hlt_high.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    hlt_threshold:
        Calculation in local variables: mean(volume, length) * (threshold / 100)
    hlt_mean:
        Calculation in local variables: mean(hlt_threshold, length)
    hlt_high:
        Calculation in local variables: (volume > hlt_threshold).astype(int)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hlt_threshold', 'hlt_mean', 'hlt_high']] = bta.high_liquidity_threshold(df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.high_liquidity_threshold(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.high_liquidity_threshold(df['volume'])
    feature = result['hlt_threshold']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("high_liquidity_threshold", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(high_liquidity_threshold)


if __name__ == "__main__":
    test()
