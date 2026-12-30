"""Closed-bar calculation for archive study 126191."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def sortino_ratio(
    close: pd.Series,
    length: int = 247,
    risk_free: float = 0.0328,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate sortino ratio."""
    positive(length=length)
    bounded(risk_free, -np.inf)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Mean fractional return less per-bar risk-free rate divided by population deviation of
    # returns capped at zero.
    returns = ratio(close.diff(), close.shift())
    sortino = ratio(mean(returns, length) - risk_free, deviation(returns.clip(upper=0), length))
    result = pd.DataFrame(
        {
            "sortino": sortino,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


sortino_ratio.__doc__ = """
Name:
    Sortino Ratio

Description:
    Closed-bar outputs for Sortino Ratio.
    First finite candle on the reference path (one-based):
    sortino=248.

Sources:
    Ikram96, Pine Script v4, archive 126191, revision 225028.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/nxEXqk8J_Sortino%20Ratio.pine

Formula:
    Mean fractional return less per-bar risk-free rate divided by population deviation of returns capped at zero.

Availability:
    Leading missing rows on the default reference input: 247
    (sortino). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use sortino as the Sortino Ratio output. Compare consecutive valid observations on the
    original candle index.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 247.
    - risk_free (float): Risk-free return per candle. Default is 0.0328.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sortino.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    sortino:
        Calculation in local variables: ratio(mean(returns, length) - risk_free,
        deviation(returns.clip(upper=0), length))

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['sortino']
    df[columns] = bta.sortino_ratio(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.sortino_ratio(length=249, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.sortino_ratio(df['close'])
    feature = result['sortino']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("sortino_ratio", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(sortino_ratio)


if __name__ == "__main__":
    test()
