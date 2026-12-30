"""Independent calculation based on Bollinger Bands Width and Bollinger Bands %B by polarbearking."""

import pandas as pd

from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import calculate_stdev, finalize_dataframe, get_offset, verify_series


def bollinger_bands_percent_b(
    close: pd.Series,
    length: int = 20,
    mult: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure location and width from candle 20 by default."""
    positive(length=length)
    bounded(mult, 0.001, 50)
    # Use the simple mean plus or minus mult population standard deviations. Multiply both the
    # relative position and relative width by ten.
    required = length
    close = verify_series(close, required)
    if close is None:
        return None
    close = close.astype(float)

    basis = close.rolling(length).mean()
    deviation = mult * calculate_stdev(close, length, ddof=0)
    width = 2 * deviation
    result = pd.DataFrame(
        {
            "bb_percent_b": (close - (basis - deviation)) / width.where(width != 0) * 10,
            "bb_width": width / basis.where(basis != 0) * 10,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


bollinger_bands_percent_b.__doc__ = """
Name:
    Bollinger Bands Width and Bollinger Bands %B

Description:
    Measure location and width from candle 20 by default. Missing windows and zero denominators yield NaN for the affected value.

Sources:
    polarbearking, Bollinger Bands Width and Bollinger Bands %B, Pine Script v5, revision 2865.
    https://www.tradingview.com/script/VzwzkmnX-Bollinger-Bands-Width-and-Bollinger-Bands-B/

Formula:
    Use the simple mean plus or minus mult population standard deviations. Multiply both the relative position and relative width by ten.

Availability:
    Leading missing rows on the default reference input: 19
    (bb_percent_b, bb_width). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    Read bb_percent_b alongside bb_width on the same row. The individual fields are described
    below.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Trailing price window. Default is 20.
    - mult (float): Standard deviations from 0.001 through 50. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns bb_percent_b, bb_width.
    Returns None for fewer than length rows.

Column meaning + practical usage:
    bb_percent_b:
        Calculation in local variables: (close - (basis - deviation)) / width.where(width != 0) *
        10
    bb_width:
        Calculation in local variables: width / basis.where(basis != 0) * 10

Examples:
    import bamboo_ta as bta

    # Method 1: Direct multi-column assignment
    columns = ['bb_percent_b', 'bb_width']
    df[columns] = bta.bollinger_bands_percent_b(df['close'])

    # Method 2: Join with distinct labels
    result = bta.bollinger_bands_percent_b(df['close'])
    df = df.join(result.add_prefix("study_"))

    # Method 3: Access the first output with an alternate window
    fast = df.bta.bollinger_bands_percent_b(length=7, prefix='fast', lookahead=False)
    df['fast_value'] = fast['fast_bb_percent_b']

    # Method 4: Select an individual output
    result = bta.bollinger_bands_percent_b(df['close'])
    feature = result['bb_percent_b']

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("bollinger_bands_percent_b", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Each value uses only information available at candle close.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(bollinger_bands_percent_b)


if __name__ == "__main__":
    test()
