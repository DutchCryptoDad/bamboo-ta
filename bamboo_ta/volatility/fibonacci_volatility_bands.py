"""Closed-bar Fibonacci Volatility Bands calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def fibonacci_volatility_bands(
    high: pd.Series,
    low: pd.Series,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Fibonacci Volatility Bands."""
    bounded(multiplier, 0)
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
    # Average high-based upper and low-based lower deviation bands for Fibonacci windows 5
    # through 144.
    periods = (5, 8, 13, 21, 34, 55, 89, 144)
    values = tuple(
        (
            sum(
                (
                    mean(prices, window) + sign * multiplier * deviation(prices, window)
                    for window in periods
                )
            )
            / 8
            for prices, sign in ((high, 1), (low, -1))
        )
    )
    result = pd.DataFrame(
        dict(zip(["fvb_upper", "fvb_lower"], values, strict=True)), index=high.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


fibonacci_volatility_bands.__doc__ = """
Name:
    Fibonacci Volatility Bands

Description:
    Average high-based upper and low-based lower deviation bands for Fibonacci windows 5
    through 144.
    First non-missing values on the default reference path (one-based): fvb_upper=144, fvb_lower=144.

Sources:
    Sofien-Kaabar, Pine Script v5, archive 2026, revision 2027 (MPL-2.0).
    https://www.tradingview.com/script/V7mbn1g3-Fibonacci-Volatility-Bands/

Formula:
    Average high-based upper and low-based lower deviation bands for Fibonacci windows 5 through 144.

Availability:
    Leading missing rows on the default reference input: 143
    (fvb_upper, fvb_lower). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    Upper combines high-based envelopes and lower combines low-based envelopes. Both need 144
    bars. Compare their separation to track range expansion.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - multiplier (float): Multiplier. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns fvb_upper, fvb_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    fvb_upper:
        Upper boundary. Compare the input with this level to identify excursions above the band.
    fvb_lower:
        Lower boundary. Compare the input with this level to identify excursions below the band.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['fvb_upper', 'fvb_lower']] = bta.fibonacci_volatility_bands(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.fibonacci_volatility_bands(multiplier=1.5, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.fibonacci_volatility_bands(df['high'], df['low'])
    feature = result['fvb_upper']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("fibonacci_volatility_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(fibonacci_volatility_bands)


if __name__ == "__main__":
    test()
