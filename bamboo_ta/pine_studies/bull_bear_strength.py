"""Bull bear strength on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up, mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def bull_bear_strength(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    bull_length: int = 13,
    bear_length: int = 13,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare displacement from a simple mean with the negative sum of high and low displacements from exponential means."""
    positive(length=length)
    positive(bull_length=bull_length)
    positive(bear_length=bear_length)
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
    up = close - mean(close, length)
    down = ema(close, bull_length) - high + ema(close, bear_length) - low
    buy = cross_up(up - down)
    sell = cross_up(down - up)
    table = pd.DataFrame(
        {
            "bull_bear_strength_up": up,
            "bull_bear_strength_down": down,
            "bull_bear_strength_buy": buy.astype(int),
            "bull_bear_strength_sell": sell.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


bull_bear_strength.__doc__ = """
Name:
    Bull Bear Strength

Description:
    Compare displacement from a simple mean with the negative sum of high and low
    displacements from exponential means.

Sources:
    Bull and Bear Strength by ceyhun, Pine v4, revision 208115 (MPL-2.0).
    https://www.tradingview.com/script/ZFfiy0mr/

Formula:
    up = close - mean(close, length)
    down = ema(close, bull_length) - high + ema(close, bear_length) - low
    buy = cross_up(up - down)
    sell = cross_up(down - up)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    up=19, down=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Compare displacement from a simple mean with the negative sum of high and low
    displacements from exponential means.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 20.
    - bull_length (int): Bull length in bars. Positive integer. Default is 13.
    - bear_length (int): Bear length in bars. Positive integer. Default is 13.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns bull_bear_strength_up, bull_bear_strength_down, bull_bear_strength_buy, bull_bear_strength_sell.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    bull_bear_strength_up:
        Current value of close - mean(close, length).
    bull_bear_strength_down:
        Current value of ema(close, bull_length) - high + ema(close, bear_length) -
        low.
    bull_bear_strength_buy:
        1 when true, otherwise 0. cross_up(up - down).
    bull_bear_strength_sell:
        1 when true, otherwise 0. cross_up(down - up).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['bull_bear_strength_up', 'bull_bear_strength_down', 'bull_bear_strength_buy', 'bull_bear_strength_sell']] = bta.bull_bear_strength(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.bull_bear_strength(length=21, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("bull_bear_strength", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(bull_bear_strength)


if __name__ == "__main__":
    test()
