"""Closed-bar Triple Fibonacci Zones calculation."""

import pandas as pd
from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def triple_fibonacci_zones(
    high: pd.Series,
    low: pd.Series,
    short: int = 17,
    medium: int = 72,
    long: int = 305,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Triple Fibonacci Zones."""
    positive(short=short, medium=medium, long=long)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    # Project paired 61.8 and 38.2 percent retracements over three horizons.
    levels = []
    for window in (short, medium, long):
        floor_price = lowest(low, window)
        ceiling = highest(high, window)
        levels.extend(
            (
                floor_price + (ceiling - floor_price) * 0.618,
                floor_price + (ceiling - floor_price) * 0.382,
            )
        )
    values = tuple(levels)
    result = pd.DataFrame(
        dict(
            zip(
                [
                    "tfz_upper1",
                    "tfz_lower1",
                    "tfz_upper2",
                    "tfz_lower2",
                    "tfz_upper3",
                    "tfz_lower3",
                ],
                values,
                strict=True,
            )
        ),
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


triple_fibonacci_zones.__doc__ = """
Name:
    Triple Fibonacci Zones

Description:
    Project paired 61.8 and 38.2 percent retracements over three horizons.
    First non-missing values on the default reference path (one-based): tfz_upper1=1, tfz_lower1=1, tfz_upper2=1, tfz_lower2=1, tfz_upper3=1, tfz_lower3=1.

Sources:
    jacobfabris, Pine Script v5, archive 4583, revision 4597 (MPL-2.0).
    https://www.tradingview.com/script/ijl8p7dV-S-and-R-618-382/

Formula:
    Project paired 61.8 and 38.2 percent retracements over three horizons.

Availability:
    Leading missing rows on the default reference input: 0
    (tfz_upper1, tfz_lower1, tfz_upper2, tfz_lower2, tfz_upper3, tfz_lower3). A zero flag can
    precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Pairs 1, 2 and 3 correspond to short, medium and long windows. Each lower line marks 38.2
    percent of its range and each upper line 61.8 percent.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - short (int): Short in bars. Default is 17.
    - medium (int): Medium in bars. Default is 72.
    - long (int): Long in bars. Default is 305.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns tfz_upper1, tfz_lower1, tfz_upper2, tfz_lower2, tfz_upper3, tfz_lower3.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    tfz_upper1:
        tfz upper1 (Triple Fibonacci Zones). Access this field with result['tfz_upper1'].
    tfz_lower1:
        tfz lower1 (Triple Fibonacci Zones). Access this field with result['tfz_lower1'].
    tfz_upper2:
        tfz upper2 (Triple Fibonacci Zones). Access this field with result['tfz_upper2'].
    tfz_lower2:
        tfz lower2 (Triple Fibonacci Zones). Access this field with result['tfz_lower2'].
    tfz_upper3:
        tfz upper3 (Triple Fibonacci Zones). Access this field with result['tfz_upper3'].
    tfz_lower3:
        tfz lower3 (Triple Fibonacci Zones). Access this field with result['tfz_lower3'].

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['tfz_upper1', 'tfz_lower1', 'tfz_upper2', 'tfz_lower2', 'tfz_upper3', 'tfz_lower3']] = bta.triple_fibonacci_zones(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.triple_fibonacci_zones(short=19, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.triple_fibonacci_zones(df['high'], df['low'])
    feature = result['tfz_upper1']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("triple_fibonacci_zones", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(triple_fibonacci_zones)


if __name__ == "__main__":
    test()
