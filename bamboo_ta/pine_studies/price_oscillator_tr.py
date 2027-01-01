"""Price oscillator tr on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import ema, stoch
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def price_oscillator_tr(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 200,
    smooth: int = 200,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Map the rolling price range to minus one hundred through one hundred and compare the close location with its exponential signal."""
    positive(length=length)
    positive(smooth=smooth)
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
    line = 2 * stoch(close, high, low, length) - 100
    signal = ema(line, smooth)
    bull = cross_up(line - signal)
    bear = cross_up(signal - line)
    table = pd.DataFrame(
        {
            "price_oscillator_tr_line": line,
            "price_oscillator_tr_signal": signal,
            "price_oscillator_tr_bull": bull.astype(int),
            "price_oscillator_tr_bear": bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


price_oscillator_tr.__doc__ = """
Name:
    Price Oscillator Tr

Description:
    Map the rolling price range to minus one hundred through one hundred and compare the
    close location with its exponential signal.

Sources:
    Price Oscillator TR by Abdul_Javed, Pine v5, revision 173015 (MPL-2.0).
    https://www.tradingview.com/script/4lWo8l0M/

Formula:
    line = 2 * stoch(close, high, low, length) - 100
    signal = ema(line, smooth)
    bull = cross_up(line - signal)
    bear = cross_up(signal - line)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    line=0, signal=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Map the rolling price range to minus one hundred through one hundred and compare the
    close location with its exponential signal.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 200.
    - smooth (int): Smooth in bars. Positive integer. Default is 200.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns price_oscillator_tr_line, price_oscillator_tr_signal, price_oscillator_tr_bull, price_oscillator_tr_bear.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    price_oscillator_tr_line:
        Current value of 2 * stoch(close, high, low, length) - 100.
    price_oscillator_tr_signal:
        Current value of ema(line, smooth).
    price_oscillator_tr_bull:
        1 when true, otherwise 0. cross_up(line - signal).
    price_oscillator_tr_bear:
        1 when true, otherwise 0. cross_up(signal - line).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['price_oscillator_tr_line', 'price_oscillator_tr_signal', 'price_oscillator_tr_bull', 'price_oscillator_tr_bear']] = bta.price_oscillator_tr(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.price_oscillator_tr(length=201, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_oscillator_tr", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(price_oscillator_tr)


if __name__ == "__main__":
    test()
