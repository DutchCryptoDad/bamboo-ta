"""Lumina trend channel on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up, mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def lumina_trend_channel(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 50,
    atr_length: int = 14,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Add and subtract ATR widths around a volume-weighted mean and detect close breakouts."""
    positive(length=length)
    positive(atr_length=atr_length)
    bounded(multiplier, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    basis = ratio(mean(close * volume, length), mean(volume, length))
    width = multiplier * chart_atr(high, low, close, atr_length)
    upper = basis + width
    lower = basis - width
    bull = cross_up(close - upper)
    bear = cross_up(lower - close)
    table = pd.DataFrame(
        {
            "lumina_trend_channel_basis": basis,
            "lumina_trend_channel_upper": upper,
            "lumina_trend_channel_lower": lower,
            "lumina_trend_channel_bull": bull.astype(int),
            "lumina_trend_channel_bear": bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


lumina_trend_channel.__doc__ = """
Name:
    Lumina Trend Channel

Description:
    Add and subtract ATR widths around a volume-weighted mean and detect close
    breakouts.

Sources:
    Lumina Trend Channels & Bands [Pineify] by Pineify, Pine v6, revision 230709 (MPL-2.0).
    https://www.tradingview.com/script/sw5a20Fo/

Formula:
    basis = ratio(mean(close * volume, length), mean(volume, length))
    width = multiplier * chart_atr(high, low, close, atr_length)
    upper = basis + width
    lower = basis - width
    bull = cross_up(close - upper)
    bear = cross_up(lower - close)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    basis=49, upper=49, lower=49.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Add and subtract ATR widths around a volume-weighted mean and detect close
    breakouts.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Positive integer. Default is 50.
    - atr_length (int): Atr length in bars. Positive integer. Default is 14.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 2.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns lumina_trend_channel_basis, lumina_trend_channel_upper, lumina_trend_channel_lower, lumina_trend_channel_bull, lumina_trend_channel_bear.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    lumina_trend_channel_basis:
        Current value of ratio(mean(close * volume, length), mean(volume, length)).
    lumina_trend_channel_upper:
        Current value of basis + width.
    lumina_trend_channel_lower:
        Current value of basis - width.
    lumina_trend_channel_bull:
        1 when true, otherwise 0. cross_up(close - upper).
    lumina_trend_channel_bear:
        1 when true, otherwise 0. cross_up(lower - close).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['lumina_trend_channel_basis', 'lumina_trend_channel_upper', 'lumina_trend_channel_lower', 'lumina_trend_channel_bull', 'lumina_trend_channel_bear']] = bta.lumina_trend_channel(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.lumina_trend_channel(length=51, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("lumina_trend_channel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(lumina_trend_channel)


if __name__ == "__main__":
    test()
