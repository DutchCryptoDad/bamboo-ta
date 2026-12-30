"""Closed-bar Fibonacci Range Signals calculation."""

import pandas as pd
from bamboo_ta._pine_series import highest, lowest, cross_up, cross_down
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def fibonacci_range_signals(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Fibonacci Range Signals."""
    positive(length=length)
    if any(
        verify_series(series, 1) is None
        for series in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Project 38.2, 50 and 61.8 percent of the trailing range and detect outward close
    # crossings.
    floor_price = lowest(low, length)
    span = highest(high, length) - floor_price
    lower_level = floor_price + 0.382 * span
    upper_level = floor_price + 0.618 * span
    values = (
        lower_level,
        floor_price + 0.5 * span,
        upper_level,
        cross_up(close - upper_level),
        cross_down(close - lower_level),
    )
    result = pd.DataFrame(
        dict(
            zip(["frs_lower", "frs_mid", "frs_upper", "frs_buy", "frs_sell"], values, strict=True)
        ),
        index=high.index,
    )
    for column in ["frs_buy", "frs_sell"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


fibonacci_range_signals.__doc__ = """
Name:
    Fibonacci Range Signals

Description:
    Project 38.2, 50 and 61.8 percent of the trailing range and detect outward close
    crossings.
    First non-missing values on the default reference path (one-based): frs_lower=1, frs_mid=1, frs_upper=1, frs_buy=1, frs_sell=1.

Sources:
    ChandraBose2002, Pine Script v5, archive 107446, revision 201668 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/TaumEiGw_Fibonacci%20Buy%20_Sell%20Signals.pine

Formula:
    Project 38.2, 50 and 61.8 percent of the trailing range and detect outward close crossings.

Availability:
    Leading missing rows on the default reference input: 0
    (frs_lower, frs_mid, frs_upper, frs_buy, frs_sell). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Buy is an upward crossing of the upper retracement. Sell is a downward crossing of the
    lower one. Repeated closes outside the zone do not repeat the same event.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns frs_lower, frs_mid, frs_upper, frs_buy, frs_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    frs_lower:
        Calculation in local variables: floor_price + 0.382 * span
    frs_mid:
        Calculation in local variables: floor_price + 0.5 * span
    frs_upper:
        Calculation in local variables: floor_price + 0.618 * span
    frs_buy:
        Calculation in local variables: cross_up(close - upper_level)
    frs_sell:
        Calculation in local variables: cross_down(close - lower_level)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['frs_lower', 'frs_mid', 'frs_upper', 'frs_buy', 'frs_sell']] = bta.fibonacci_range_signals(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.fibonacci_range_signals(length=52, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.fibonacci_range_signals(df['high'], df['low'], df['close'])
    feature = result['frs_lower']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("fibonacci_range_signals", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(fibonacci_range_signals)


if __name__ == "__main__":
    test()
