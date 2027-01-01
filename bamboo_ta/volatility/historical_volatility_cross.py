"""Closed-bar Historical Volatility Cross calculation."""

import pandas as pd
import numpy as np
from bamboo_ta._pine_series import cross_up, cross_down
from bamboo_ta._pine_stats import ratio, deviation
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def historical_volatility_cross(
    close: pd.Series,
    fast: int = 20,
    slow: int = 60,
    annualization: int = 252,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Historical Volatility Cross."""
    positive(fast=fast, slow=slow, annualization=annualization)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Annualize population deviations of log returns as percentages and detect crossings.
    log_return = np.log(ratio(close.where(close > 0), close.shift().where(close.shift() > 0)))
    annual_scale = 100 * np.sqrt(annualization)
    fast_volatility = deviation(log_return, fast) * annual_scale
    slow_volatility = deviation(log_return, slow) * annual_scale
    values = (
        fast_volatility,
        slow_volatility,
        cross_up(fast_volatility - slow_volatility),
        cross_down(fast_volatility - slow_volatility),
    )
    result = pd.DataFrame(
        dict(zip(["hvc_fast", "hvc_slow", "hvc_up", "hvc_down"], values, strict=True)),
        index=close.index,
    )
    for column in ["hvc_up", "hvc_down"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


historical_volatility_cross.__doc__ = """
Name:
    Historical Volatility Cross

Description:
    Annualize population deviations of log returns as percentages and detect crossings.
    First non-missing values on the default reference path (one-based): hvc_fast=21, hvc_slow=61, hvc_up=1, hvc_down=1.

Sources:
    ceyhun, Pine Script v4, archive 127051, revision 226131 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/osmmCMxm_Volatility%20Monthly.pine

Formula:
    Annualize population deviations of log returns as percentages and detect crossings.

Availability:
    Leading missing rows on the default reference input: 20
    (hvc_fast); 60 (hvc_slow); 0 (hvc_up, hvc_down). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Up marks fast volatility overtaking slow volatility, down the opposite. Annualization is
    the assumed number of bars in a year. A positive price is required for log returns.

Parameters:
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Default is 20.
    - slow (int): Slow in bars. Default is 60.
    - annualization (int): Annualization. Default is 252.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hvc_fast, hvc_slow, hvc_up, hvc_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    hvc_fast:
        Calculation in local variables: deviation(log_return, fast) * annual_scale
    hvc_slow:
        Calculation in local variables: deviation(log_return, slow) * annual_scale
    hvc_up:
        Calculation in local variables: cross_up(fast_volatility - slow_volatility)
    hvc_down:
        Calculation in local variables: cross_down(fast_volatility - slow_volatility)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hvc_fast', 'hvc_slow', 'hvc_up', 'hvc_down']] = bta.historical_volatility_cross(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.historical_volatility_cross(fast=22, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.historical_volatility_cross(df['close'])
    feature = result['hvc_fast']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("historical_volatility_cross", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(historical_volatility_cross)


if __name__ == "__main__":
    test()
