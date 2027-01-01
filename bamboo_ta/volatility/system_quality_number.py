"""Closed-bar calculation for archive study 113082."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def system_quality_number(
    close: pd.Series,
    length: int = 100,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate system quality number."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Mean fractional bar return times square root of length divided by population deviation.
    returns = ratio(close, close.shift()) - 1
    sqn = ratio(mean(returns, length) * np.sqrt(length), deviation(returns, length))
    result = pd.DataFrame(
        {
            "sqn": sqn,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


system_quality_number.__doc__ = """
Name:
    System Quality Number

Description:
    Closed-bar outputs for SQN-ChrisD-Fallible.
    First finite candle on the reference path (one-based):
    sqn=101.

Sources:
    ChrisD_Macro, Pine Script v4, archive 113082, revision 208663.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/ZhHf4DFD_SQN-ChrisD-Fallible.pine

Formula:
    Mean fractional bar return times square root of length divided by population deviation.

Availability:
    Leading missing rows on the default reference input: 100
    (sqn). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use sqn as the System Quality Number output. Compare consecutive valid observations on the
    original candle index.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 100.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sqn.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    sqn:
        Calculation in local variables: ratio(mean(returns, length) * np.sqrt(length),
        deviation(returns, length))

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['sqn']
    df[columns] = bta.system_quality_number(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.system_quality_number(length=102, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.system_quality_number(df['close'])
    feature = result['sqn']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("system_quality_number", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(system_quality_number)


if __name__ == "__main__":
    test()
