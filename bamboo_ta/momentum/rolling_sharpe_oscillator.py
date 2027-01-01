"""Closed-candle Rolling Sharpe Oscillator calculation."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation, ema, positive_log, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def rolling_sharpe_oscillator(
    close: pd.Series,
    length: int = 365,
    smoothing: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Scale mean log return over population volatility by the square root of 365 and apply EMA smoothing. Assumes zero risk-free rate."""
    positive(length=length, smoothing=smoothing)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    returns = positive_log(ratio(close, close.shift()))
    annualized = ratio(mean(returns, length), deviation(returns, length)) * np.sqrt(365)
    value = ema(annualized, smoothing)
    result = pd.DataFrame({"rso_annualized": annualized, "rso_value": value}, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


rolling_sharpe_oscillator.__doc__ = """
Name:
    Rolling Sharpe Oscillator

Description:
    Scale mean log return over population volatility by the square root of 365 and
    apply EMA smoothing. Assumes zero risk-free rate.

Sources:
    Rolling Sharpe Ratio Oscillator | Astral Vision 🌠💠 by AstralVision, Pine v6, revision 170444 (MPL-2.0).
    https://www.tradingview.com/script/2Xz87uME/

Formula:
    returns = positive_log(ratio(close, close.shift()))
    annualized = ratio(mean(returns, length), deviation(returns, length)) * np.sqrt(365)
    value = ema(annualized, smoothing)

Availability:
    EMA seeds use the first complete window. Closed candles only. Leading missing bars on the deterministic baseline: rso_annualized=365, rso_value=394.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Scale mean log return over population volatility by the square root of 365 and
    apply EMA smoothing. Read the current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 365.
    - smoothing (int): Smoothing in bars. Default is 30.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rso_annualized, rso_value.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    rso_annualized:
        Value of annualized on the current candle.
    rso_value:
        Value of value on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rso_annualized', 'rso_value']] = bta.rolling_sharpe_oscillator(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.rolling_sharpe_oscillator(length=367, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rolling_sharpe_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rolling_sharpe_oscillator)


if __name__ == "__main__":
    test()
