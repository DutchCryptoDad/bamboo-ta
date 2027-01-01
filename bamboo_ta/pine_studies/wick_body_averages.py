"""Wick body averages on closed candles."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def wick_body_averages(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 12,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure the exponential mean real body and combined wick length separately in price units."""
    positive(length=length)
    if any(
        verify_series(s, 1) is None
        for s in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    body = abs(open_ - close)
    wick = abs(high - low - body)
    body_mean = ema(body, length)
    wick_mean = ema(wick, length)
    table = pd.DataFrame(
        {"wick_body_averages_body_mean": body_mean, "wick_body_averages_wick_mean": wick_mean},
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


wick_body_averages.__doc__ = """
Name:
    Wick Body Averages

Description:
    Measure the exponential mean real body and combined wick length separately in price
    units.

Sources:
    Wick v Body by pauls0101, Pine v4, revision 200529 (MPL-2.0).
    https://www.tradingview.com/script/SbbcBaRA/

Formula:
    body = abs(open_ - close)
    wick = abs(high - low - body)
    body_mean = ema(body, length)
    wick_mean = ema(wick, length)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    body_mean=0, wick_mean=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Measure the exponential mean real body and combined wick length separately in price
    units.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 12.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns wick_body_averages_body_mean, wick_body_averages_wick_mean.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    wick_body_averages_body_mean:
        Current value of ema(body, length).
    wick_body_averages_wick_mean:
        Current value of ema(wick, length).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['wick_body_averages_body_mean', 'wick_body_averages_wick_mean']] = bta.wick_body_averages(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.wick_body_averages(length=13, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("wick_body_averages", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(wick_body_averages)


if __name__ == "__main__":
    test()
