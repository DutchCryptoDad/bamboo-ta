"""Closed-bar Grid Trading Delta calculation for Expansion 004."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def grid_trading_delta(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    taker_fees: float = 0.0665,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Grid Trading Delta."""
    positive(length=length)
    bounded(taker_fees, 0)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    # Multiply prior close by the larger of half mean relative true range and twice the fee
    # rate.
    _prior = close.shift()
    _tr = np.maximum(high, _prior) - np.minimum(low, _prior)
    grid_delta = (
        np.maximum(mean(ratio(_tr * 100, _prior), length) / 2, 2 * taker_fees) * _prior / 100
    )
    result = pd.DataFrame(
        {
            "grid_delta": grid_delta,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


grid_trading_delta.__doc__ = """
Name:
    Grid Trading Delta

Description:
    Multiply prior close by the larger of half mean relative true range and twice the fee
    rate.
    First non-missing values on the default reference path (one-based): grid_delta=11.

Sources:
    bitouns, Pine Script v5, archive 5211, revision 5228 (MPL-2.0).
    https://www.tradingview.com/script/1r1sr8qQ/

Formula:
    Multiply prior close by the larger of half mean relative true range and twice the fee rate.

Availability:
    Leading missing rows on the default reference input: 10
    (grid_delta). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use grid_delta as the Grid Trading Delta output. Compare consecutive valid observations on
    the original candle index.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 10.
    - taker_fees (float): One-way taker fee in percent. Default is 0.0665.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns grid_delta.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    grid_delta:
        Calculation in local variables: np.maximum(mean(ratio(_tr * 100, _prior), length) / 2, 2 *
        taker_fees) * _prior / 100

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['grid_delta']] = bta.grid_trading_delta(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.grid_trading_delta(length=13, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.grid_trading_delta(df['high'], df['low'], df['close'])
    feature = result['grid_delta']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("grid_trading_delta", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(grid_trading_delta)


if __name__ == "__main__":
    test()
