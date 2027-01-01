"""Closed-bar calculation for archive study 1225."""

import pandas as pd

from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def filtered_momentum(
    close: pd.Series,
    length: int = 14,
    window: int = 20,
    deviations: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate filtered momentum."""
    positive(length=length, window=window)
    bounded(deviations, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Distances of gross percentage momentum from its upper and lower deviation bands.
    momentum = 100 * ratio(close, close.shift(length))
    center = mean(momentum, window)
    width = deviations * deviation(momentum, window)
    fmi_plus = center + width - momentum
    fmi_minus = momentum - center + width
    result = pd.DataFrame(
        {
            "fmi_plus": fmi_plus,
            "fmi_minus": fmi_minus,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


filtered_momentum.__doc__ = """
Name:
    Filtered Momentum

Description:
    Closed-bar outputs for Filtered Momentum Indicator (FMI).
    First finite candle on the reference path (one-based):
    fmi_plus=34, fmi_minus=34.

Sources:
    LeafAlgo, Pine Script v5, archive 1225, revision 1226.
    https://www.tradingview.com/script/0xPEyxeK-Filtered-Momentum-Indicator-FMI/

Formula:
    Distances of gross percentage momentum from its upper and lower deviation bands.

Availability:
    Leading missing rows on the default reference input: 33
    (fmi_plus, fmi_minus). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    Read fmi_plus alongside fmi_minus on the same row. The individual fields are described
    below.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - window (int): Window in bars. Default is 20.
    - deviations (float): Deviations coefficient. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns fmi_plus, fmi_minus.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    fmi_plus:
        Calculation in local variables: center + width - momentum
    fmi_minus:
        Calculation in local variables: momentum - center + width

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['fmi_plus', 'fmi_minus']
    df[columns] = bta.filtered_momentum(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.filtered_momentum(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.filtered_momentum(df['close'])
    feature = result['fmi_plus']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("filtered_momentum", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(filtered_momentum)


if __name__ == "__main__":
    test()
