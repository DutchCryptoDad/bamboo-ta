"""Closed-bar Hull Spread Oscillator calculation."""

import pandas as pd
from bamboo_ta._pine_stats import hull
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def hull_spread_oscillator(
    high: pd.Series,
    low: pd.Series,
    fast: int = 15,
    slow: int = 40,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Hull Spread Oscillator."""
    positive(fast=fast, slow=slow)
    if any(
        verify_series(series, 1) is None
        for series in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    # Subtract slow from fast Hull averages of median price. Floor both half and square-root
    # windows as in the local archive engine.
    median_price = (high + low) / 2
    values = (hull(median_price, fast) - hull(median_price, slow),)
    result = pd.DataFrame(dict(zip(["hso_oscillator"], values, strict=True)), index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


hull_spread_oscillator.__doc__ = """
Name:
    Hull Spread Oscillator

Description:
    Subtract slow from fast Hull averages of median price. Floor both half and square-root
    windows as in the local archive engine.
    First non-missing values on the default reference path (one-based): hso_oscillator=45.

Sources:
    JMOZ 1337.LTD, Pine Script v4, archive 113675, revision 209398 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/aJVmZmCQ_1337%20Oscillator.pine

Formula:
    Subtract slow from fast Hull averages of median price. Floor both half and square-root windows as in the local archive engine.

Availability:
    Leading missing rows on the default reference input: 44
    (hso_oscillator). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    A positive spread puts the fast Hull line above the slow line. A zero crossing changes
    their order. Both averages use median price.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - fast (int): Fast in bars. Default is 15.
    - slow (int): Slow in bars. Default is 40.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hso_oscillator.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    hso_oscillator:
        Calculation in local variables: hull(median_price, fast) - hull(median_price, slow)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hso_oscillator']] = bta.hull_spread_oscillator(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.hull_spread_oscillator(fast=20, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.hull_spread_oscillator(df['high'], df['low'])
    feature = result['hso_oscillator']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hull_spread_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(hull_spread_oscillator)


if __name__ == "__main__":
    test()
