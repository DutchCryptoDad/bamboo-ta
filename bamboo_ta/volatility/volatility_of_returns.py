"""Closed-bar calculation for archive study 64218."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import deviation, positive_log, ratio
from bamboo_ta._pine_series import average
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volatility_of_returns(
    close: pd.Series,
    length: int = 90,
    annualize: bool = True,
    periods: int = 365,
    mode: str = "ema",
    smoothing: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate volatility of returns."""
    positive(length=length, periods=periods, smoothing=smoothing)
    if not isinstance(annualize, (bool, np.bool_)):
        raise ValueError("annualize must be boolean")
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Percentage log return deviation with optional annualization and smoothing.
    returns = positive_log(ratio(close, close.shift()))
    return_volatility = 100 * deviation(returns, length) * (np.sqrt(periods) if annualize else 1)
    return_volatility_ma = average(return_volatility, smoothing, mode)
    result = pd.DataFrame(
        {
            "return_volatility": return_volatility,
            "return_volatility_ma": return_volatility_ma,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volatility_of_returns.__doc__ = """
Name:
    Volatility Of Returns

Description:
    Closed-bar outputs for Volatility of Returns | NickJoan.
    First finite candle on the reference path (one-based):
    return_volatility=91, return_volatility_ma=120.

Sources:
    Nick_Joan, Pine Script v6, archive 64218, revision 179471.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/AT3imZhm_Volatility%20of%20Returns%20_%20NickJoan.pine

Formula:
    Percentage log return deviation with optional annualization and smoothing.

Availability:
    Leading missing rows on the default reference input: 90
    (return_volatility); 119 (return_volatility_ma). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Read return_volatility alongside return_volatility_ma on the same row. The individual
    fields are described below.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 90.
    - annualize (bool): Apply square-root annualization. Default is True.
    - periods (int): Periods in bars. Default is 365.
    - mode (str): One of ema, sma, wma or rma. Default is 'ema'.
    - smoothing (int): Smoothing in bars. Default is 30.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns return_volatility, return_volatility_ma.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    return_volatility:
        Calculation in local variables: 100 * deviation(returns, length) * (np.sqrt(periods) if
        annualize else 1)
    return_volatility_ma:
        Calculation in local variables: average(return_volatility, smoothing, mode)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['return_volatility', 'return_volatility_ma']
    df[columns] = bta.volatility_of_returns(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volatility_of_returns(length=92, annualize=False, mode='sma', prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.volatility_of_returns(df['close'])
    feature = result['return_volatility']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volatility_of_returns", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volatility_of_returns)


if __name__ == "__main__":
    test()
