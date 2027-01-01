"""Closed-bar Double Roc calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import roc
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def double_roc(
    close: pd.Series,
    inner_length: int = 25,
    outer_length: int = 25,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Double ROC."""
    positive(inner_length=inner_length, outer_length=outer_length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Take a lagged difference of percentage ROC, without dividing by the earlier ROC.
    droc_inner = roc(close, inner_length)
    droc_outer = droc_inner.diff(outer_length)
    result = pd.DataFrame(
        {
            "droc_inner": droc_inner,
            "droc_outer": droc_outer,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


double_roc.__doc__ = """
Name:
    Double ROC

Description:
    Take a lagged difference of percentage ROC, without dividing by the earlier ROC.
    First non-missing values on the default reference path (one-based): droc_inner=26, droc_outer=51.

Sources:
    Ocean_Drive, Pine Script v6, archive 81152, revision 169324 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/1aIO35U8_Double%20ROC%20%28Acceleration%29.pine

Formula:
    Take a lagged difference of percentage ROC, without dividing by the earlier ROC.

Availability:
    Leading missing rows on the default reference input: 25
    (droc_inner); 50 (droc_outer). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Read droc_inner alongside droc_outer on the same row. The individual fields are described
    below.

Parameters:
    - close (pd.Series): Candle close values.
    - inner_length (int): Inner length in bars. Default is 25.
    - outer_length (int): Outer length in bars. Default is 25.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns droc_inner, droc_outer.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    droc_inner:
        Calculation in local variables: roc(close, inner_length)
    droc_outer:
        Calculation in local variables: droc_inner.diff(outer_length)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['droc_inner', 'droc_outer']] = bta.double_roc(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.double_roc(inner_length=28, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.double_roc(df['close'])
    feature = result['droc_inner']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("double_roc", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(double_roc)


if __name__ == "__main__":
    test()
