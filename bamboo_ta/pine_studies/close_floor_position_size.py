"""Close floor position size on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import lowest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.pine_studies._windows import rounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def close_floor_position_size(
    close: pd.Series,
    length: int = 12,
    capital: float = 10000.0,
    risk_pct: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Divide percentage capital at risk by distance to the trailing lowest close. A zero distance has no size."""
    positive(length=length)
    bounded(capital, 0)
    bounded(risk_pct, 0, 100)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    floor = lowest(close, length)
    units = rounded(ratio(capital * risk_pct / 100, close - floor), 5)
    table = pd.DataFrame(
        {"close_floor_position_size_floor": floor, "close_floor_position_size_units": units},
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


close_floor_position_size.__doc__ = """
Name:
    Close Floor Position Size

Description:
    Divide percentage capital at risk by distance to the trailing lowest close. A zero
    distance has no size.

Sources:
    Position Sizing Calculator by Settaphat_Assarakulsith, Pine v4, revision 5088 (MPL-2.0).
    https://www.tradingview.com/script/eMTM3noE-Position-Sizing-Calculator/

Formula:
    floor = lowest(close, length)
    units = rounded(ratio(capital * risk_pct / 100, close - floor), 5)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    floor=0, units=1.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Divide percentage capital at risk by distance to the trailing lowest close. A zero
    distance has no size.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 12.
    - capital (float): Nonnegative currency budget. Default is 10000.0.
    - risk_pct (float): Risk percentage in the interval [0, 100]. Default is 2.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns close_floor_position_size_floor, close_floor_position_size_units.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    close_floor_position_size_floor:
        Current value of lowest(close, length).
    close_floor_position_size_units:
        Current value of rounded(ratio(capital * risk_pct / 100, close - floor), 5).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['close_floor_position_size_floor', 'close_floor_position_size_units']] = bta.close_floor_position_size(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.close_floor_position_size(length=13, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("close_floor_position_size", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(close_floor_position_size)


if __name__ == "__main__":
    test()
