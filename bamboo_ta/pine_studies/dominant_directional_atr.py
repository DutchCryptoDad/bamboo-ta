"""Dominant directional atr on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import choose, true_span
from bamboo_ta._pine_stats import ema as seeded_ema
from bamboo_ta._pine_windows import positive
from bamboo_ta._wilder import seeded_rma
from bamboo_ta.pine_studies._windows import full_high, full_low, lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def dominant_directional_atr(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    smooth: int = 25,
    window: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Apply Wilder smoothing to true ranges split by close direction, then retain the stronger side with its sign."""
    positive(length=length)
    positive(smooth=smooth)
    positive(window=window)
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
    span = true_span(high, low, close)
    up = seeded_rma(choose(close > lag(close), span, 0), length)
    down = seeded_rma(choose(close < lag(close), span, 0), length)
    dominant = choose(down > up, -down, up)
    signal = seeded_ema(dominant, smooth)
    upper = full_high(signal, window)
    lower = full_low(signal, window)
    table = pd.DataFrame(
        {
            "datr_up": up,
            "datr_down": down,
            "datr_dominant": dominant,
            "datr_signal": signal,
            "datr_upper": upper,
            "datr_lower": lower,
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


dominant_directional_atr.__doc__ = """
Name:
    Dominant Directional Atr

Description:
    Apply Wilder smoothing to true ranges split by close direction, then retain the
    stronger side with its sign.

Sources:
    Dominant DATR [CHE] by chervolino, Pine v6, revision 231295 (MPL-2.0).
    https://www.tradingview.com/script/tRiOSGp9/

Formula:
    span = true_span(high, low, close)
    up = seeded_rma(choose(close > lag(close), span, 0), length)
    down = seeded_rma(choose(close < lag(close), span, 0), length)
    dominant = choose(down > up, -down, up)
    signal = seeded_ema(dominant, smooth)
    upper = full_high(signal, window)
    lower = full_low(signal, window)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    up=13, down=13, dominant=13, signal=37, upper=46, lower=46.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Apply Wilder smoothing to true ranges split by close direction, then retain the
    stronger side with its sign.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 14.
    - smooth (int): Smooth in bars. Positive integer. Default is 25.
    - window (int): Window in bars. Positive integer. Default is 10.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns datr_up, datr_down, datr_dominant, datr_signal, datr_upper, datr_lower.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    datr_up:
        Current value of seeded_rma(choose(close > lag(close), span, 0), length).
    datr_down:
        Current value of seeded_rma(choose(close < lag(close), span, 0), length).
    datr_dominant:
        Current value of choose(down > up, -down, up).
    datr_signal:
        Current value of seeded_ema(dominant, smooth).
    datr_upper:
        Current value of full_high(signal, window).
    datr_lower:
        Current value of full_low(signal, window).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['datr_up', 'datr_down', 'datr_dominant', 'datr_signal', 'datr_upper', 'datr_lower']] = bta.dominant_directional_atr(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.dominant_directional_atr(length=15, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("dominant_directional_atr", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(dominant_directional_atr)


if __name__ == "__main__":
    test()
