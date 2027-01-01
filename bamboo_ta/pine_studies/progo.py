"""Progo on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def progo(
    open_: pd.Series,
    close: pd.Series,
    length: int = 21,
    smooth: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Separate mean intrabar net price change from the opening price divided by the prior close. The two series use different units."""
    positive(length=length)
    positive(smooth=smooth)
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
    intrabar = mean(close - open_, smooth)
    gap = mean(ratio(open_, lag(close)), length)
    table = pd.DataFrame({"progo_intrabar": intrabar, "progo_gap": gap}, index=open_.index)
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


progo.__doc__ = """
Name:
    Progo

Description:
    Separate mean intrabar net price change from the opening price divided by the prior
    close. The two series use different units.

Sources:
    CMT's ProGo indicator by ChronicMasturTrader, Pine v4, revision 169274 (MPL-2.0).
    https://www.tradingview.com/script/1XOv0DZg/

Formula:
    intrabar = mean(close - open_, smooth)
    gap = mean(ratio(open_, lag(close)), length)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    intrabar=0, gap=21.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Separate mean intrabar net price change from the opening price divided by the prior
    close. The two series use different units.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 21.
    - smooth (int): Smooth in bars. Positive integer. Default is 1.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns progo_intrabar, progo_gap.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    progo_intrabar:
        Current value of mean(close - open_, smooth).
    progo_gap:
        Current value of mean(ratio(open_, lag(close)), length).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['progo_intrabar', 'progo_gap']] = bta.progo(df['open'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.progo(length=22, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("progo", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(progo)


if __name__ == "__main__":
    test()
