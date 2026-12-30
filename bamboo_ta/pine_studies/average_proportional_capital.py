"""Average proportional capital on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import highest, mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def average_proportional_capital(
    close: pd.Series,
    volume: pd.Series,
    length: int = 52,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Normalize traded value to a rolling maximum on an eighty-point scale and subtract its exponential baseline."""
    positive(length=length)
    if any(
        verify_series(s, 1) is None
        for s in (
            close,
            volume,
        )
    ):
        return None
    close = close.astype(float)
    volume = volume.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    value = close * volume
    level = 80 * ratio(value, highest(value, length))
    flow = level - ema(level, length)
    quick = mean(flow, 5)
    slow = mean(flow, 20)
    table = pd.DataFrame(
        {
            "average_proportional_capital_level": level,
            "average_proportional_capital_flow": flow,
            "average_proportional_capital_quick": quick,
            "average_proportional_capital_slow": slow,
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


average_proportional_capital.__doc__ = """
Name:
    Average Proportional Capital

Description:
    Normalize traded value to a rolling maximum on an eighty-point scale and subtract
    its exponential baseline.

Sources:
    Average Proportional Capital by AlexanderRios, Pine v5, revision 5371 (MPL-2.0).
    https://www.tradingview.com/script/QU7xKsvt/

Formula:
    value = close * volume
    level = 80 * ratio(value, highest(value, length))
    flow = level - ema(level, length)
    quick = mean(flow, 5)
    slow = mean(flow, 20)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    level=0, flow=0, quick=4, slow=19.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Normalize traded value to a rolling maximum on an eighty-point scale and subtract
    its exponential baseline.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Positive integer. Default is 52.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns average_proportional_capital_level, average_proportional_capital_flow, average_proportional_capital_quick, average_proportional_capital_slow.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    average_proportional_capital_level:
        Current value of 80 * ratio(value, highest(value, length)).
    average_proportional_capital_flow:
        Current value of level - ema(level, length).
    average_proportional_capital_quick:
        Current value of mean(flow, 5).
    average_proportional_capital_slow:
        Current value of mean(flow, 20).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['average_proportional_capital_level', 'average_proportional_capital_flow', 'average_proportional_capital_quick', 'average_proportional_capital_slow']] = bta.average_proportional_capital(df['close'], df['volume'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.average_proportional_capital(length=53, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("average_proportional_capital", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(average_proportional_capital)


if __name__ == "__main__":
    test()
