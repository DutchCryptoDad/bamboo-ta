"""Closed-bar Roc Alert calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import roc, cross_up, cross_down
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def roc_alert(
    close: pd.Series,
    length: int = 4,
    threshold: float = 1.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate ROC Alert."""
    positive(length=length)
    bounded(threshold, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Detect ROC crossing above the positive threshold or below its negative counterpart.
    roca_value = roc(close, length)
    roca_up = cross_up(roca_value - threshold).astype(int)
    roca_down = cross_down(roca_value + threshold).astype(int)
    roca_any = roca_up | roca_down
    result = pd.DataFrame(
        {
            "roca_value": roca_value,
            "roca_up": roca_up,
            "roca_down": roca_down,
            "roca_any": roca_any,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


roc_alert.__doc__ = """
Name:
    ROC Alert

Description:
    Detect ROC crossing above the positive threshold or below its negative counterpart.
    First non-missing values on the default reference path (one-based): roca_value=5, roca_up=1, roca_down=1, roca_any=1.

Sources:
    gu5tavo71, Pine Script v4, archive 99178, revision 191472 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/KvX3zVVE_ROC%20Alert%20%5BGu5%5D.pine

Formula:
    Detect ROC crossing above the positive threshold or below its negative counterpart.

Availability:
    Leading missing rows on the default reference input: 4
    (roca_value); 0 (roca_up, roca_down, roca_any). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Read roca_value alongside roca_up on the same row. The individual fields are described
    below.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 4.
    - threshold (float): Comparison level. Default is 1.5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns roca_value, roca_up, roca_down, roca_any.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    roca_value:
        Calculation in local variables: roc(close, length)
    roca_up:
        Calculation in local variables: cross_up(roca_value - threshold).astype(int)
    roca_down:
        Calculation in local variables: cross_down(roca_value + threshold).astype(int)
    roca_any:
        Calculation in local variables: roca_up | roca_down

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['roca_value', 'roca_up', 'roca_down', 'roca_any']] = bta.roc_alert(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.roc_alert(length=7, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.roc_alert(df['close'])
    feature = result['roca_value']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("roc_alert", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(roc_alert)


if __name__ == "__main__":
    test()
