"""Uhl MA Crossover for closed candles."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up, mean
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def uhl_ma_crossover(
    close: pd.Series,
    length: int = 100,
    multiplier: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Separate persistent price movement from changes within a variance allowance."""
    positive(length=length)
    bounded(multiplier, 0)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Compare squared target error to scaled rolling population variance.
    variance = deviation(close, length) ** 2 * multiplier

    def correct(target: pd.Series) -> pd.Series:
        history = []
        previous = np.nan
        for price, goal, noise in zip(close, target, variance):
            error = (goal - previous) ** 2
            gain = 1 - noise / error if noise < error else 0
            previous = gain * goal + (1 - gain) * (price if pd.isna(previous) else previous)
            history.append(previous)
        return pd.Series(history, index=close.index)

    average = correct(mean(close, length))
    tracker = correct(close)
    values = average, tracker, cross_up(tracker - average), cross_down(tracker - average)
    result = pd.DataFrame(
        dict(zip(["uhl_average", "uhl_stop", "uhl_bull", "uhl_bear"], values, strict=True)),
        index=close.index,
    )
    for label in ["uhl_bull", "uhl_bear"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


uhl_ma_crossover.__doc__ = """
Name:
    Uhl MA Crossover

Description:
    Separate persistent price movement from changes within a variance allowance.

Sources:
    Uhl MA Crossover System by alexgrover, Pine v4, revision 187883 (MPL-2.0).
    https://www.tradingview.com/script/Hl1Sw0I4-Uhl-MA-Crossover-System/

Formula:
    Compare squared target error to scaled rolling population variance. Move by the excess
    fraction only, targeting the SMA and close separately. The stop holds the first close
    while the average starts at the first full window.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Corrected moving average. Read flags on the bar that confirms the condition.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 100.
    - multiplier (float): Width or scale coefficient. Default is 1.0.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns uhl_average, uhl_stop, uhl_bull, uhl_bear. Empty input returns None.
    A prefix adds prefix_ before each column.

Column meaning + practical usage:
    uhl_average:
        Corrected moving average.
    uhl_stop:
        Corrected price tracker.
    uhl_bull:
        Tracker crosses above average.
    uhl_bear:
        Tracker crosses below average.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['uhl_average', 'uhl_stop', 'uhl_bull', 'uhl_bear']] = bta.uhl_ma_crossover(df['close'])

    # Method 2: Inspect one output
    result = bta.uhl_ma_crossover(df['close'])
    feature = result['uhl_average']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.uhl_ma_crossover(length=102, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("uhl_ma_crossover", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['uhl_bear'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(uhl_ma_crossover)


if __name__ == "__main__":
    test()
