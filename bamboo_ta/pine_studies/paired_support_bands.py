"""Paired support bands on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def paired_support_bands(
    close: pd.Series,
    fast: int = 8,
    slow: int = 21,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare two EMA and SMA pairs on a short and intermediate horizon. Each pair forms a potential support range."""
    positive(fast=fast)
    positive(slow=slow)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    quick = ema(close, fast)
    quick_mean = mean(close, 10)
    medium = ema(close, slow)
    medium_mean = mean(close, 30)
    table = pd.DataFrame(
        {
            "paired_support_bands_quick": quick,
            "paired_support_bands_quick_mean": quick_mean,
            "paired_support_bands_medium": medium,
            "paired_support_bands_medium_mean": medium_mean,
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


paired_support_bands.__doc__ = """
Name:
    Paired Support Bands

Description:
    Compare two EMA and SMA pairs on a short and intermediate horizon. Each pair forms a
    potential support range.

Sources:
    Support Bands indicator by RCBInvestments, Pine v5, revision 2710 (MPL-2.0).
    https://www.tradingview.com/script/sUnZhmup-Support-Bands-indicator/

Formula:
    quick = ema(close, fast)
    quick_mean = mean(close, 10)
    medium = ema(close, slow)
    medium_mean = mean(close, 30)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    quick=0, quick_mean=9, medium=0, medium_mean=29.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Compare two EMA and SMA pairs on a short and intermediate horizon. Each pair forms a
    potential support range.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Positive integer. Default is 8.
    - slow (int): Slow in bars. Positive integer. Default is 21.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns paired_support_bands_quick, paired_support_bands_quick_mean, paired_support_bands_medium, paired_support_bands_medium_mean.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    paired_support_bands_quick:
        Current value of ema(close, fast).
    paired_support_bands_quick_mean:
        Current value of mean(close, 10).
    paired_support_bands_medium:
        Current value of ema(close, slow).
    paired_support_bands_medium_mean:
        Current value of mean(close, 30).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['paired_support_bands_quick', 'paired_support_bands_quick_mean', 'paired_support_bands_medium', 'paired_support_bands_medium_mean']] = bta.paired_support_bands(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.paired_support_bands(fast=9, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("paired_support_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(paired_support_bands)


if __name__ == "__main__":
    test()
