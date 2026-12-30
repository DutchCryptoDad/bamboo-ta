"""Historical volatility stochastic on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import ema, stoch, valid
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def historical_volatility_stochastic(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    fast: int = 3,
    slow: int = 5,
    window: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare two stochastic averages with a normalized EMA of population deviation of price levels. A missing volatility range maps to zero."""
    positive(length=length)
    positive(fast=fast)
    positive(slow=slow)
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
    location = stoch(close, high, low, length)
    quick = mean(location, fast)
    signal = mean(location, slow)
    width = 100 * ema(deviation(close, window), window)
    score = stoch(width, width, width, window)
    volatility = choose(valid(score), score, 0)
    table = pd.DataFrame(
        {
            "historical_volatility_stochastic_quick": quick,
            "historical_volatility_stochastic_signal": signal,
            "historical_volatility_stochastic_volatility": volatility,
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


historical_volatility_stochastic.__doc__ = """
Name:
    Historical Volatility Stochastic

Description:
    Compare two stochastic averages with a normalized EMA of population deviation of
    price levels. A missing volatility range maps to zero.

Sources:
    Combined Historical Volatility and Stochastic with Fast/Slow by rauser, Pine v5, revision 204113 (MPL-2.0).
    https://www.tradingview.com/script/VlkRwx07/

Formula:
    location = stoch(close, high, low, length)
    quick = mean(location, fast)
    signal = mean(location, slow)
    width = 100 * ema(deviation(close, window), window)
    score = stoch(width, width, width, window)
    volatility = choose(valid(score), score, 0)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    quick=2, signal=4, volatility=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Compare two stochastic averages with a normalized EMA of population deviation of
    price levels. A missing volatility range maps to zero.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 14.
    - fast (int): Fast in bars. Positive integer. Default is 3.
    - slow (int): Slow in bars. Positive integer. Default is 5.
    - window (int): Window in bars. Positive integer. Default is 20.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns historical_volatility_stochastic_quick, historical_volatility_stochastic_signal, historical_volatility_stochastic_volatility.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    historical_volatility_stochastic_quick:
        Current value of mean(location, fast).
    historical_volatility_stochastic_signal:
        Current value of mean(location, slow).
    historical_volatility_stochastic_volatility:
        Current value of choose(valid(score), score, 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['historical_volatility_stochastic_quick', 'historical_volatility_stochastic_signal', 'historical_volatility_stochastic_volatility']] = bta.historical_volatility_stochastic(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.historical_volatility_stochastic(length=15, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("historical_volatility_stochastic", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(historical_volatility_stochastic)


if __name__ == "__main__":
    test()
