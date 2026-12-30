"""Last extreme bodies on closed candles."""

import pandas as pd
from numpy import maximum, minimum

from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import full_high, full_low
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def last_extreme_bodies(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 55,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure the rolling full-price envelope separately from the real body envelope."""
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
    peak = full_high(high, length)
    body_high = maximum(full_high(open_, length), full_high(close, length))
    floor = full_low(low, length)
    body_low = minimum(full_low(open_, length), full_low(close, length))
    table = pd.DataFrame(
        {
            "last_extreme_bodies_peak": peak,
            "last_extreme_bodies_body_high": body_high,
            "last_extreme_bodies_floor": floor,
            "last_extreme_bodies_body_low": body_low,
        },
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


last_extreme_bodies.__doc__ = """
Name:
    Last Extreme Bodies

Description:
    Measure the rolling full-price envelope separately from the real body envelope.

Sources:
    Last xHL by emreyavuz84, Pine v6, revision 218733 (MPL-2.0).
    https://www.tradingview.com/script/iZ6CAQzY/

Formula:
    peak = full_high(high, length)
    body_high = maximum(full_high(open_, length), full_high(close, length))
    floor = full_low(low, length)
    body_low = minimum(full_low(open_, length), full_low(close, length))

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    peak=54, body_high=54, floor=54, body_low=54.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Measure the rolling full-price envelope separately from the real body envelope.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 55.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns last_extreme_bodies_peak, last_extreme_bodies_body_high, last_extreme_bodies_floor, last_extreme_bodies_body_low.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    last_extreme_bodies_peak:
        Current value of full_high(high, length).
    last_extreme_bodies_body_high:
        Current value of maximum(full_high(open_, length), full_high(close,
        length)).
    last_extreme_bodies_floor:
        Current value of full_low(low, length).
    last_extreme_bodies_body_low:
        Current value of minimum(full_low(open_, length), full_low(close, length)).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['last_extreme_bodies_peak', 'last_extreme_bodies_body_high', 'last_extreme_bodies_floor', 'last_extreme_bodies_body_low']] = bta.last_extreme_bodies(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.last_extreme_bodies(length=56, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("last_extreme_bodies", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(last_extreme_bodies)


if __name__ == "__main__":
    test()
