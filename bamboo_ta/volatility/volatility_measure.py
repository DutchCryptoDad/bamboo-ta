"""Closed-bar Volatility Measure calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volatility_measure(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 100,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Volatility Measure."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    # Express bar range as a percentage of close and smooth with a simple average.
    vm_range = ratio(high - low, close) * 100
    vm_mean = mean(vm_range, length)
    result = pd.DataFrame(
        {
            "vm_range": vm_range,
            "vm_mean": vm_mean,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volatility_measure.__doc__ = """
Name:
    Volatility Measure

Description:
    Express bar range as a percentage of close and smooth with a simple average.
    First non-missing values on the default reference path (one-based): vm_range=1, vm_mean=100.

Sources:
    Pholesolus, Pine Script v4, archive 135798, revision 237102 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/yZpxCmK8_Volatility%20Measure.pine

Formula:
    Express bar range as a percentage of close and smooth with a simple average.

Availability:
    Leading missing rows on the default reference input: 0
    (vm_range); 99 (vm_mean). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    Read vm_range alongside vm_mean on the same row. The individual fields are described
    below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 100.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vm_range, vm_mean.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vm_range:
        Calculation in local variables: ratio(high - low, close) * 100
    vm_mean:
        Calculation in local variables: mean(vm_range, length)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vm_range', 'vm_mean']] = bta.volatility_measure(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volatility_measure(length=103, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.volatility_measure(df['high'], df['low'], df['close'])
    feature = result['vm_range']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volatility_measure", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volatility_measure)


if __name__ == "__main__":
    test()
