"""Closed-bar Price Delta Signals calculation."""

import pandas as pd
from bamboo_ta._pine_windows import bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def price_delta_signals(
    close: pd.Series,
    positive_delta: float = 20.0,
    negative_delta: float = 20.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Price Delta Signals."""
    bounded(positive_delta, 0)
    bounded(negative_delta, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    # Flag one-bar absolute price changes reaching positive or negative thresholds. Both
    # parameters are magnitudes.
    price_change = close.diff()
    values = (price_change, price_change >= positive_delta, price_change <= -negative_delta)
    result = pd.DataFrame(
        dict(zip(["pds_delta", "pds_up", "pds_down"], values, strict=True)), index=close.index
    )
    for column in ["pds_up", "pds_down"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


price_delta_signals.__doc__ = """
Name:
    Price Delta Signals

Description:
    Flag one-bar absolute price changes reaching positive or negative thresholds. Both
    parameters are magnitudes.
    First non-missing values on the default reference path (one-based): pds_delta=2, pds_up=1, pds_down=1.

Sources:
    LeafAlgo, Pine Script v5, archive 1266, revision 1267 (MPL-2.0).
    https://www.tradingview.com/script/8dRYYSPd-Price-Delta-Heatmap/

Formula:
    Flag one-bar absolute price changes reaching positive or negative thresholds. Both parameters are magnitudes.

Availability:
    Leading missing rows on the default reference input: 1
    (pds_delta); 0 (pds_up, pds_down). A zero flag can precede valid inputs. Evaluate signals
    on closed candles.

Interpretation:
    Delta is expressed in price units, not percent. Up includes positive threshold equality
    and down includes negative threshold equality. Supply both thresholds as magnitudes.

Parameters:
    - close (pd.Series): Candle close values.
    - positive_delta (float): Positive delta. Default is 20.0.
    - negative_delta (float): Negative delta. Default is 20.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pds_delta, pds_up, pds_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    pds_delta:
        Calculation in local variables: close.diff()
    pds_up:
        Calculation in local variables: price_change >= positive_delta
    pds_down:
        Calculation in local variables: price_change <= -negative_delta

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['pds_delta', 'pds_up', 'pds_down']] = bta.price_delta_signals(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.price_delta_signals(positive_delta=1.0, negative_delta=1.0, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.price_delta_signals(df['close'])
    feature = result['pds_delta']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_delta_signals", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(price_delta_signals)


if __name__ == "__main__":
    test()
