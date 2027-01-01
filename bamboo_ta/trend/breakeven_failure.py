"""Closed-bar Breakeven Failure calculation."""

import pandas as pd
from bamboo_ta._pine_windows import positive, bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def breakeven_failure(
    close: pd.Series,
    length: int = 1,
    percent: float = 0.3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Breakeven Failure."""
    positive(length=length)
    bounded(percent, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    # Discount current and lagged close by a percentage and flag closes below the prior level.
    discounted_close = close * (1 - percent / 100)
    previous_level = discounted_close.shift(length)
    values = (discounted_close, previous_level, previous_level > close)
    result = pd.DataFrame(
        dict(zip(["bef_current", "bef_prior", "bef_failed"], values, strict=True)),
        index=close.index,
    )
    for column in ["bef_failed"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


breakeven_failure.__doc__ = """
Name:
    Breakeven Failure

Description:
    Discount current and lagged close by a percentage and flag closes below the prior level.
    First non-missing values on the default reference path (one-based): bef_current=1, bef_prior=2, bef_failed=1.

Sources:
    khai, Pine Script v5, archive 62141, revision 135269 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/github/khairultruestory/Pinescript-Options-Trade-Indicator/PercentOfClosePrice.pine

Formula:
    Discount current and lagged close by a percentage and flag closes below the prior level.

Availability:
    Leading missing rows on the default reference input: 0
    (bef_current, bef_failed); 1 (bef_prior). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    Failed is one when the current close falls below the prior discounted price. It can stay
    active for consecutive bars. Percent is in percentage points.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 1.
    - percent (float): Percent. Default is 0.3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns bef_current, bef_prior, bef_failed.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    bef_current:
        Calculation in local variables: close * (1 - percent / 100)
    bef_prior:
        Calculation in local variables: discounted_close.shift(length)
    bef_failed:
        Calculation in local variables: previous_level > close

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['bef_current', 'bef_prior', 'bef_failed']] = bta.breakeven_failure(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.breakeven_failure(length=3, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.breakeven_failure(df['close'])
    feature = result['bef_current']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("breakeven_failure", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(breakeven_failure)


if __name__ == "__main__":
    test()
