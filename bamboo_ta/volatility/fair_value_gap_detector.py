"""Closed-candle Fair Value Gap Detector calculations."""

import pandas as pd

from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def fair_value_gap_detector(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 55,
    width: float = 1.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Identify defensive three-candle imbalances and monitor the most recent gap per side."""
    positive(length=length)
    bounded(width, 0)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    body = close - open_
    span = (high - low).shift()
    large = span >= width * chart_atr(high, low, close, length)
    strong = body.shift().abs() > 0.7 * span
    buy = (
        (low > high.shift(2))
        & (high > high.shift())
        & large
        & (strong | ((body.shift() > 0) & (body.shift(2) > 0)))
    )
    sell = (
        (high < low.shift(2))
        & (low < low.shift())
        & large
        & (strong | ((body.shift() < 0) & (body.shift(2) < 0)))
    )

    def edge(event, price):
        level = price.where(event).ffill()
        hit = (price <= level) & ~event
        return level, hit & (hit.groupby(event.cumsum()).cumsum() == 1)

    a, u = edge(buy, low)
    b, d = edge(sell, -high)
    values = buy, sell, a, -b, u, d
    result = pd.DataFrame(
        dict(
            zip(
                [
                    "fvg_bull",
                    "fvg_bear",
                    "fvg_demand",
                    "fvg_supply",
                    "fvg_demand_touch",
                    "fvg_supply_touch",
                ],
                values,
                strict=True,
            )
        ),
        index=open_.index,
    )
    for label in ["fvg_bull", "fvg_bear", "fvg_demand_touch", "fvg_supply_touch"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


fair_value_gap_detector.__doc__ = """
Name:
    Fair Value Gap Detector

Description:
    Identify defensive three-candle imbalances and monitor the most recent gap per side.

Sources:
    FVG Detector [TradingFinder] Fair Value Gap-Imbalance-Mitigated by TradingFinder, Pine v5, revision 176044 (MPL-2.0).
    https://www.tradingview.com/script/7RyvovXb-FVG-Detector-TradingFinder-Fair-Value-Gap-Imbalance-Mitigated/

Formula:
    Require a gap across two bars, an extending extreme and a middle range at least width
    times Wilder ATR. Accept two aligned preceding bodies or a middle body over seventy
    percent. Track first proximal touches after formation. ATR requires length observations.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Demand imbalance. Compare consecutive valid observations.

Parameters:
    - open_ (pd.Series): Aligned candle open values.
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 55.
    - width (float): Non-negative distance multiplier. Default is 1.5.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns fvg_bull, fvg_bear, fvg_demand, fvg_supply, fvg_demand_touch,
    fvg_supply_touch. Empty input returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    fvg_bull:
        Demand imbalance.
    fvg_bear:
        Supply imbalance.
    fvg_demand:
        Latest demand proximal edge.
    fvg_supply:
        Latest supply proximal edge.
    fvg_demand_touch:
        First demand touch.
    fvg_supply_touch:
        First supply touch.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['fvg_bull', 'fvg_bear', 'fvg_demand', 'fvg_supply', 'fvg_demand_touch', 'fvg_supply_touch']] = bta.fair_value_gap_detector(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.fair_value_gap_detector(df['open'], df['high'], df['low'], df['close'])
    feature = result['fvg_bull']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.fair_value_gap_detector(length=57, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("fair_value_gap_detector", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(fair_value_gap_detector)


if __name__ == "__main__":
    test()
