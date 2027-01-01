"""High low poc on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest, mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def high_low_poc(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    smooth: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Return the source midpoint proxy and its simple price reference. The proxy uses high and low only and has no volume weighting."""
    positive(length=length)
    positive(smooth=smooth)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    middle = (highest(high, length) + lowest(low, length)) / 2
    baseline = mean(close, smooth)
    gap = middle - baseline
    table = pd.DataFrame(
        {"high_low_poc_middle": middle, "high_low_poc_baseline": baseline, "high_low_poc_gap": gap},
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


high_low_poc.__doc__ = """
Name:
    High Low Poc

Description:
    Return the source midpoint proxy and its simple price reference. The proxy uses high
    and low only and has no volume weighting.

Sources:
    High Low POC by aksharmty, Pine v4, revision 180268 (MPL-2.0).
    https://www.tradingview.com/script/BA6Plbsi/

Formula:
    middle = (highest(high, length) + lowest(low, length)) / 2
    baseline = mean(close, smooth)
    gap = middle - baseline

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    middle=0, baseline=19, gap=19.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Return the source midpoint proxy and its simple price reference. The proxy uses high
    and low only and has no volume weighting.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 10.
    - smooth (int): Smooth in bars. Positive integer. Default is 20.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns high_low_poc_middle, high_low_poc_baseline, high_low_poc_gap.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    high_low_poc_middle:
        Current value of (highest(high, length) + lowest(low, length)) / 2.
    high_low_poc_baseline:
        Current value of mean(close, smooth).
    high_low_poc_gap:
        Current value of middle - baseline.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['high_low_poc_middle', 'high_low_poc_baseline', 'high_low_poc_gap']] = bta.high_low_poc(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.high_low_poc(length=11, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("high_low_poc", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(high_low_poc)


if __name__ == "__main__":
    test()
