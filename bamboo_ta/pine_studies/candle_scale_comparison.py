"""Candle scale comparison on closed candles."""

import pandas as pd
from numpy import maximum

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import rounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def candle_scale_comparison(
    open_: pd.Series,
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare mean positive and negative body sizes over the same fixed window, counting opposite candles as zero."""
    positive(length=length)
    if any(
        verify_series(s, 1) is None
        for s in (
            open_,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    buyers = mean(maximum(close - open_, 0), length)
    sellers = mean(maximum(open_ - close, 0), length)
    bull = rounded(buyers - sellers, 9) > 0
    bear = rounded(buyers - sellers, 9) < 0
    table = pd.DataFrame(
        {
            "candle_scale_comparison_buyers": buyers,
            "candle_scale_comparison_sellers": sellers,
            "candle_scale_comparison_bull": bull.astype(int),
            "candle_scale_comparison_bear": bear.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


candle_scale_comparison.__doc__ = """
Name:
    Candle Scale Comparison

Description:
    Compare mean positive and negative body sizes over the same fixed window, counting
    opposite candles as zero.

Sources:
    Candle Scale Comparison by gajdosmarian13, Pine v6, revision 203005 (MPL-2.0).
    https://www.tradingview.com/script/UmIb52Ym/

Formula:
    buyers = mean(maximum(close - open_, 0), length)
    sellers = mean(maximum(open_ - close, 0), length)
    bull = rounded(buyers - sellers, 9) > 0
    bear = rounded(buyers - sellers, 9) < 0

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    buyers=19, sellers=19.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Compare mean positive and negative body sizes over the same fixed window, counting
    opposite candles as zero.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 20.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns candle_scale_comparison_buyers, candle_scale_comparison_sellers, candle_scale_comparison_bull, candle_scale_comparison_bear.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    candle_scale_comparison_buyers:
        Current value of mean(maximum(close - open_, 0), length).
    candle_scale_comparison_sellers:
        Current value of mean(maximum(open_ - close, 0), length).
    candle_scale_comparison_bull:
        1 when true, otherwise 0. rounded(buyers - sellers, 9) > 0.
    candle_scale_comparison_bear:
        1 when true, otherwise 0. rounded(buyers - sellers, 9) < 0.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['candle_scale_comparison_buyers', 'candle_scale_comparison_sellers', 'candle_scale_comparison_bull', 'candle_scale_comparison_bear']] = bta.candle_scale_comparison(df['open'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.candle_scale_comparison(length=21, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("candle_scale_comparison", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(candle_scale_comparison)


if __name__ == "__main__":
    test()
