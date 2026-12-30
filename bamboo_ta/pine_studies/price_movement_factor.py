"""Price movement factor on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import hull, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import ema, lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def price_movement_factor(
    close: pd.Series,
    lag_bars: int = 1,
    length: int = 100,
    window: int = 100,
    smooth: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Hull-smooth the double EMA of a close ratio and compare it with a lagged simple mean."""
    positive(lag_bars=lag_bars)
    positive(length=length)
    positive(window=window)
    positive(smooth=smooth)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    move = ratio(close, lag(close, lag_bars))
    line = hull(ema(ema(move, length), length), window)
    signal = mean(lag(line), smooth)
    bull = line > signal
    table = pd.DataFrame(
        {
            "price_movement_factor_line": line,
            "price_movement_factor_signal": signal,
            "price_movement_factor_bull": bull.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


price_movement_factor.__doc__ = """
Name:
    Price Movement Factor

Description:
    Hull-smooth the double EMA of a close ratio and compare it with a lagged simple
    mean.

Sources:
    Price movement indicator by Wilson-IV, Pine v4, revision 185503 (MPL-2.0).
    https://www.tradingview.com/script/FkpLCwqy/

Formula:
    move = ratio(close, lag(close, lag_bars))
    line = hull(ema(ema(move, length), length), window)
    signal = mean(lag(line), smooth)
    bull = line > signal

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    line=109, signal=114.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Hull-smooth the double EMA of a close ratio and compare it with a lagged simple
    mean.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - lag_bars (int): Lag bars in bars. Positive integer. Default is 1.
    - length (int): Length in bars. Positive integer. Default is 100.
    - window (int): Window in bars. Positive integer. Default is 100.
    - smooth (int): Smooth in bars. Positive integer. Default is 5.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns price_movement_factor_line, price_movement_factor_signal, price_movement_factor_bull.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    price_movement_factor_line:
        Current value of hull(ema(ema(move, length), length), window).
    price_movement_factor_signal:
        Current value of mean(lag(line), smooth).
    price_movement_factor_bull:
        1 when true, otherwise 0. line > signal.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['price_movement_factor_line', 'price_movement_factor_signal', 'price_movement_factor_bull']] = bta.price_movement_factor(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.price_movement_factor(lag_bars=2, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_movement_factor", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(price_movement_factor)


if __name__ == "__main__":
    test()
