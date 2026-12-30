"""Closed-bar calculation for archive study 4813."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import roc
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def momentum_score(
    close: pd.Series,
    first: int = 1,
    second: int = 3,
    third: int = 6,
    fourth: int = 12,
    w1: float = 12.0,
    w2: float = 4.0,
    w3: float = 2.0,
    w4: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate momentum score."""
    positive(first=first, second=second, third=third, fourth=fourth)
    bounded(w1, -np.inf)
    bounded(w2, -np.inf)
    bounded(w3, -np.inf)
    bounded(w4, -np.inf)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Weighted sum of four percentage rates of change.
    mom_score = (
        w1 * roc(close, first)
        + w2 * roc(close, second)
        + w3 * roc(close, third)
        + w4 * roc(close, fourth)
    )
    result = pd.DataFrame(
        {
            "mom_score": mom_score,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


momentum_score.__doc__ = """
Name:
    Momentum Score

Description:
    Closed-bar outputs for Momentum Score.
    First finite candle on the reference path (one-based):
    mom_score=13.

Sources:
    AlexanderRios, Pine Script v5, archive 4813, revision 4827.
    https://www.tradingview.com/script/ktTB3cp9/

Formula:
    Weighted sum of four percentage rates of change.

Availability:
    Leading missing rows on the default reference input: 12
    (mom_score). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use mom_score as the Momentum Score output. Compare consecutive valid observations on the
    original candle index.

Parameters:
    - close (pd.Series): Candle close values.
    - first (int): First in bars. Default is 1.
    - second (int): Second in bars. Default is 3.
    - third (int): Third in bars. Default is 6.
    - fourth (int): Fourth in bars. Default is 12.
    - w1 (float): W1 coefficient. Default is 12.0.
    - w2 (float): W2 coefficient. Default is 4.0.
    - w3 (float): W3 coefficient. Default is 2.0.
    - w4 (float): W4 coefficient. Default is 1.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mom_score.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    mom_score:
        Calculation in local variables: w1 * roc(close, first) + w2 * roc(close, second) + w3 *
        roc(close, third) + w4 * roc(close, fourth)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['mom_score']
    df[columns] = bta.momentum_score(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.momentum_score(first=3, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.momentum_score(df['close'])
    feature = result['mom_score']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("momentum_score", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(momentum_score)


if __name__ == "__main__":
    test()
