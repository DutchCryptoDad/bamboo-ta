"""Closed-bar High Low Cloud calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean, highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def high_low_cloud(
    high: pd.Series,
    low: pd.Series,
    length: int = 24,
    short: int = 5,
    medium: int = 24,
    long: int = 120,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate High Low Cloud."""
    positive(length=length, short=short, medium=medium, long=long)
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
    # Offset the median price mean by each of three trailing high-low ranges.
    basis = mean((high + low) / 2, length)
    spans = [highest(high, window) - lowest(low, window) for window in (short, medium, long)]
    values = (
        (basis,) + tuple((basis + span for span in spans)) + tuple((basis - span for span in spans))
    )
    result = pd.DataFrame(
        dict(
            zip(
                [
                    "hlc_basis",
                    "hlc_upper1",
                    "hlc_upper2",
                    "hlc_upper3",
                    "hlc_lower1",
                    "hlc_lower2",
                    "hlc_lower3",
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


high_low_cloud.__doc__ = """
Name:
    High Low Cloud

Description:
    Offset the median price mean by each of three trailing high-low ranges.
    First non-missing values on the default reference path (one-based): hlc_basis=24, hlc_upper1=24, hlc_upper2=24, hlc_upper3=24, hlc_lower1=24, hlc_lower2=24, hlc_lower3=24.

Sources:
    Jesse.Lau, Pine Script v4, archive 132141, revision 232482 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/uUJoAdrV_High-Low%20Cloud.pine

Formula:
    Offset the median price mean by each of three trailing high-low ranges.

Availability:
    Leading missing rows on the default reference input: 23
    (hlc_basis, hlc_upper1, hlc_upper2, hlc_upper3, hlc_lower1, hlc_lower2, hlc_lower3). A
    zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Pairs 1, 2 and 3 use short, medium and long ranges. Subtract the basis from each upper
    line to recover the corresponding rolling range.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 24.
    - short (int): Short in bars. Default is 5.
    - medium (int): Medium in bars. Default is 24.
    - long (int): Long in bars. Default is 120.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hlc_basis, hlc_upper1, hlc_upper2, hlc_upper3, hlc_lower1, hlc_lower2, hlc_lower3.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    hlc_basis:
        hlc basis (High Low Cloud). Access this field with result['hlc_basis'].
    hlc_upper1:
        hlc upper1 (High Low Cloud). Access this field with result['hlc_upper1'].
    hlc_upper2:
        hlc upper2 (High Low Cloud). Access this field with result['hlc_upper2'].
    hlc_upper3:
        hlc upper3 (High Low Cloud). Access this field with result['hlc_upper3'].
    hlc_lower1:
        hlc lower1 (High Low Cloud). Access this field with result['hlc_lower1'].
    hlc_lower2:
        hlc lower2 (High Low Cloud). Access this field with result['hlc_lower2'].
    hlc_lower3:
        hlc lower3 (High Low Cloud). Access this field with result['hlc_lower3'].

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hlc_basis', 'hlc_upper1', 'hlc_upper2', 'hlc_upper3', 'hlc_lower1', 'hlc_lower2', 'hlc_lower3']] = bta.high_low_cloud(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.high_low_cloud(length=26, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.high_low_cloud(df['high'], df['low'])
    feature = result['hlc_basis']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("high_low_cloud", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(high_low_cloud)


if __name__ == "__main__":
    test()
