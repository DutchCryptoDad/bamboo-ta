"""Dip buyer levels on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import highest
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def dip_buyer_levels(
    high: pd.Series,
    length: int = 30,
    watch_pct: float = 4.0,
    entry_pct: float = 5.0,
    stop_pct: float = 13.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Project watch, entry and loss thresholds at successive discounts to the trailing high."""
    positive(length=length)
    bounded(watch_pct, 0, 100)
    bounded(entry_pct, 0, 100)
    bounded(stop_pct, 0, 100)
    if not watch_pct <= entry_pct <= stop_pct:
        raise ValueError("Expected watch_pct <= entry_pct <= stop_pct")
    if any(verify_series(s, 1) is None for s in (high,)):
        return None
    high = high.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    peak = highest(high, length)
    watch = peak * (100 - watch_pct) / 100
    buy = peak * (100 - entry_pct) / 100
    stop = peak * (100 - stop_pct) / 100
    table = pd.DataFrame(
        {
            "dip_buyer_levels_peak": peak,
            "dip_buyer_levels_watch": watch,
            "dip_buyer_levels_buy": buy,
            "dip_buyer_levels_stop": stop,
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


dip_buyer_levels.__doc__ = """
Name:
    Dip Buyer Levels

Description:
    Project watch, entry and loss thresholds at successive discounts to the trailing
    high.

Sources:
    Dip Buyer by jumpr, Pine v5, revision 5108 (MPL-2.0).
    https://www.tradingview.com/script/DctiSpr9-Dip-Buyer/

Formula:
    peak = highest(high, length)
    watch = peak * (100 - watch_pct) / 100
    buy = peak * (100 - entry_pct) / 100
    stop = peak * (100 - stop_pct) / 100

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    peak=0, watch=0, buy=0, stop=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Project watch, entry and loss thresholds at successive discounts to the trailing
    high.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - length (int): Length in bars. Positive integer. Default is 30.
    - watch_pct (float): Watch percentage in the interval [0, 100]. Default is 4.0.
    - entry_pct (float): Entry percentage in the interval [0, 100]. Default is 5.0.
    - stop_pct (float): Stop percentage in the interval [0, 100]. Default is 13.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dip_buyer_levels_peak, dip_buyer_levels_watch, dip_buyer_levels_buy, dip_buyer_levels_stop.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    dip_buyer_levels_peak:
        Current value of highest(high, length).
    dip_buyer_levels_watch:
        Current value of peak * (100 - watch_pct) / 100.
    dip_buyer_levels_buy:
        Current value of peak * (100 - entry_pct) / 100.
    dip_buyer_levels_stop:
        Current value of peak * (100 - stop_pct) / 100.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['dip_buyer_levels_peak', 'dip_buyer_levels_watch', 'dip_buyer_levels_buy', 'dip_buyer_levels_stop']] = bta.dip_buyer_levels(df['high'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.dip_buyer_levels(length=31, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("dip_buyer_levels", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(dip_buyer_levels)


if __name__ == "__main__":
    test()
