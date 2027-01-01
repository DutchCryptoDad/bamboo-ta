"""Volatility guppy on closed candles."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volatility_guppy(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Divide price by the smoothed high-low range and expose the 21, 24 and 200 bar members of the EMA ribbon."""
    positive(length=length)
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
    unit = ratio(close, ema(high - low, length))
    quick = ema(unit, 21)
    slow = ema(unit, 24)
    baseline = ema(unit, 200)
    table = pd.DataFrame(
        {
            "volatility_guppy_unit": unit,
            "volatility_guppy_quick": quick,
            "volatility_guppy_slow": slow,
            "volatility_guppy_baseline": baseline,
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


volatility_guppy.__doc__ = """
Name:
    Volatility Guppy

Description:
    Divide price by the smoothed high-low range and expose the 21, 24 and 200 bar
    members of the EMA ribbon.

Sources:
    Volatility Guppy by MartinShkreIi, Pine v2, revision 217417 (MPL-2.0).
    https://www.tradingview.com/script/hLSGG5XV/

Formula:
    unit = ratio(close, ema(high - low, length))
    quick = ema(unit, 21)
    slow = ema(unit, 24)
    baseline = ema(unit, 200)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    unit=0, quick=0, slow=0, baseline=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Divide price by the smoothed high-low range and expose the 21, 24 and 200 bar
    members of the EMA ribbon.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 20.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns volatility_guppy_unit, volatility_guppy_quick, volatility_guppy_slow, volatility_guppy_baseline.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    volatility_guppy_unit:
        Current value of ratio(close, ema(high - low, length)).
    volatility_guppy_quick:
        Current value of ema(unit, 21).
    volatility_guppy_slow:
        Current value of ema(unit, 24).
    volatility_guppy_baseline:
        Current value of ema(unit, 200).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['volatility_guppy_unit', 'volatility_guppy_quick', 'volatility_guppy_slow', 'volatility_guppy_baseline']] = bta.volatility_guppy(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.volatility_guppy(length=21, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volatility_guppy", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volatility_guppy)


if __name__ == "__main__":
    test()
