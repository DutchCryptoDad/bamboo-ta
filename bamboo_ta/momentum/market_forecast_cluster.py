"""Closed-candle Market Forecast Cluster calculation."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import highest, location, mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def market_forecast_cluster(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 31,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Combine two smoothed stochastic horizons with a short asymmetric range score and mark clusters."""
    positive(length=length)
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
    intermediate = mean(100 * location(close, high, low, length), 5)
    near = mean(100 * location(close, high, low, 3), 2)
    momentum = 100 * ratio(
        close - np.minimum(low, low.shift()),
        np.maximum(high, highest(high.shift(), 3)) - low.rolling(4).min(),
    )
    bull = (momentum <= 20) & (intermediate <= 20) & (near <= 20)
    bear = (momentum >= 80) & (intermediate >= 80) & (near >= 80)
    result = pd.DataFrame(
        {
            "mfc_intermediate": intermediate,
            "mfc_near": near,
            "mfc_momentum": momentum,
            "mfc_bull": bull.astype(int),
            "mfc_bear": bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


market_forecast_cluster.__doc__ = """
Name:
    Market Forecast Cluster

Description:
    Combine two smoothed stochastic horizons with a short asymmetric range score and mark
    clusters.

Sources:
    Market Forecast w/ Signals [QuantVue] by QuantVue, Pine v5, revision 172802 (MPL-2.0).
    https://www.tradingview.com/script/4aCWjKe6/

Formula:
    intermediate = mean(100 * location(close, high, low, length), 5)
    near = mean(100 * location(close, high, low, 3), 2)
    momentum = 100 * ratio(close - np.minimum(low, low.shift()), np.maximum(high,
    highest(high.shift(), 3)) - low.rolling(4).min())
    bull = (momentum <= 20) & (intermediate <= 20) & (near <= 20)
    bear = (momentum >= 80) & (intermediate >= 80) & (near >= 80)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: mfc_intermediate=4, mfc_near=1, mfc_momentum=3, mfc_bull=0, mfc_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Combine two smoothed stochastic horizons with a short asymmetric range score and mark
    clusters. Read the current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 31.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mfc_intermediate, mfc_near, mfc_momentum, mfc_bull, mfc_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    mfc_intermediate:
        Value of intermediate on the current candle.
    mfc_near:
        Value of near on the current candle.
    mfc_momentum:
        Value of momentum on the current candle.
    mfc_bull:
        Event flag for bull (1 when true, otherwise 0).
    mfc_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['mfc_intermediate', 'mfc_near', 'mfc_momentum', 'mfc_bull', 'mfc_bear']] = bta.market_forecast_cluster(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.market_forecast_cluster(length=33, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("market_forecast_cluster", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(market_forecast_cluster)


if __name__ == "__main__":
    test()
