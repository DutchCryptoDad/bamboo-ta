"""Power bar ratio on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def power_bar_ratio(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    lag_bars: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Divide absolute close movement by the high-low envelope known at the start of the move."""
    positive(length=length)
    positive(lag_bars=lag_bars)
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
    span = lag(highest(high, length) - lowest(low, length), lag_bars)
    power = ratio(abs(close - lag(close, lag_bars)), span)
    table = pd.DataFrame(
        {"power_bar_ratio_span": span, "power_bar_ratio_power": power}, index=high.index
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


power_bar_ratio.__doc__ = """
Name:
    Power Bar Ratio

Description:
    Divide absolute close movement by the high-low envelope known at the start of the
    move.

Sources:
    PowerBar 💙 by racer8, Pine v4, revision 203981 (MPL-2.0).
    https://www.tradingview.com/script/Vdal9BBx/

Formula:
    span = lag(highest(high, length) - lowest(low, length), lag_bars)
    power = ratio(abs(close - lag(close, lag_bars)), span)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    span=1, power=1.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Divide absolute close movement by the high-low envelope known at the start of the
    move.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 10.
    - lag_bars (int): Lag bars in bars. Positive integer. Default is 1.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns power_bar_ratio_span, power_bar_ratio_power.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    power_bar_ratio_span:
        Current value of lag(highest(high, length) - lowest(low, length), lag_bars).
    power_bar_ratio_power:
        Current value of ratio(abs(close - lag(close, lag_bars)), span).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['power_bar_ratio_span', 'power_bar_ratio_power']] = bta.power_bar_ratio(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.power_bar_ratio(length=11, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("power_bar_ratio", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(power_bar_ratio)


if __name__ == "__main__":
    test()
