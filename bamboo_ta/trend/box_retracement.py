"""Closed-bar Box Retracement calculation."""

import pandas as pd
from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def box_retracement(
    close: pd.Series,
    length: int = 60,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Box Retracement."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    # Interpolate the trailing closing range at 50, 78.6, 61.8, 38.2 and 21.4 percent.
    floor_price = lowest(close, length)
    span = highest(close, length) - floor_price
    values = tuple(
        (floor_price + span * fraction for fraction in (0.5, 0.786, 0.618, 0.382, 0.214))
    )
    result = pd.DataFrame(
        dict(
            zip(
                ["box_mid", "box_upper", "box_inner_upper", "box_inner_lower", "box_lower"],
                values,
                strict=True,
            )
        ),
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


box_retracement.__doc__ = """
Name:
    Box Retracement

Description:
    Interpolate the trailing closing range at 50, 78.6, 61.8, 38.2 and 21.4 percent.
    First non-missing values on the default reference path (one-based): box_mid=1, box_upper=1, box_inner_upper=1, box_inner_lower=1, box_lower=1.

Sources:
    chocolatebear, Pine Script v4, archive 5631, revision 5650 (MPL-2.0).
    https://www.tradingview.com/script/ZDpYe95M-Out-Of-The-Box/

Formula:
    Interpolate the trailing closing range at 50, 78.6, 61.8, 38.2 and 21.4 percent.

Availability:
    Leading missing rows on the default reference input: 0
    (box_mid, box_upper, box_inner_upper, box_inner_lower, box_lower). A zero flag can precede
    valid inputs. Evaluate signals on closed candles.

Interpretation:
    Compare close with the midpoint for range position. The inner pair encloses the central
    23.6 percent. All levels coincide on a flat range.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 60.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns box_mid, box_upper, box_inner_upper, box_inner_lower, box_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    box_mid:
        Central reference line for measuring displacement within the channel.
    box_upper:
        Upper boundary. Compare the input with this level to identify excursions above the band.
    box_inner_upper:
        Upper boundary. Compare the input with this level to identify excursions above the band.
    box_inner_lower:
        Lower boundary. Compare the input with this level to identify excursions below the band.
    box_lower:
        Lower boundary. Compare the input with this level to identify excursions below the band.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['box_mid', 'box_upper', 'box_inner_upper', 'box_inner_lower', 'box_lower']] = bta.box_retracement(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.box_retracement(length=62, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.box_retracement(df['close'])
    feature = result['box_mid']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("box_retracement", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(box_retracement)


if __name__ == "__main__":
    test()
