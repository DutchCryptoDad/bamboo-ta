"""Closed-bar calculation for archive study 134407."""

import pandas as pd

from bamboo_ta._pine_series import orders
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def higher_order_pivots(
    high: pd.Series,
    low: pd.Series,
    width: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate higher order pivots."""
    positive(width=width)
    if width not in (3, 5):
        raise ValueError("width must be 3 or 5")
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

    # Strict three or five bar turning points promoted through two further orders on
    # confirmation with one extra bar of delay.
    hop_high1, hop_high2, hop_high3 = orders(high, width)
    hop_low1, hop_low2, hop_low3 = orders(-low, width)
    result = pd.DataFrame(
        {
            "hop_high1": hop_high1.astype(int),
            "hop_high2": hop_high2.astype(int),
            "hop_high3": hop_high3.astype(int),
            "hop_low1": hop_low1.astype(int),
            "hop_low2": hop_low2.astype(int),
            "hop_low3": hop_low3.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


higher_order_pivots.__doc__ = """
Name:
    Higher Order Pivots

Description:
    Closed-bar outputs for Higher Order Pivots.
    Event or state columns: hop_high1, hop_high2, hop_high3, hop_low1, hop_low2, hop_low3.

Sources:
    rumpypumpydumpy, Pine Script v4, archive 134407, revision 235341.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/x2LlRvBe_Higher%20Order%20Pivots.pine

Formula:
    Strict three or five bar turning points promoted through two further orders on confirmation with one extra bar of delay.

Availability:
    Leading missing rows on the default reference input: 0
    (hop_high1, hop_high2, hop_high3, hop_low1, hop_low2, hop_low3). A zero flag can precede
    valid inputs. Evaluate signals on closed candles.

Interpretation:
    Read hop_high1 alongside hop_high2 on the same row. The individual fields are described
    below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - width (int): First-order width, 3 or 5. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hop_high1, hop_high2, hop_high3, hop_low1, hop_low2, hop_low3.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    hop_high1:
        Calculation in local variables: hop_high1.astype(int)
    hop_high2:
        Calculation in local variables: hop_high2.astype(int)
    hop_high3:
        Calculation in local variables: hop_high3.astype(int)
    hop_low1:
        Calculation in local variables: hop_low1.astype(int)
    hop_low2:
        Calculation in local variables: hop_low2.astype(int)
    hop_low3:
        Calculation in local variables: hop_low3.astype(int)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['hop_high1', 'hop_high2', 'hop_high3', 'hop_low1', 'hop_low2', 'hop_low3']
    df[columns] = bta.higher_order_pivots(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.higher_order_pivots(width=5, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.higher_order_pivots(df['high'], df['low'])
    feature = result['hop_high1']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("higher_order_pivots", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(higher_order_pivots)


if __name__ == "__main__":
    test()
