"""Closed-bar Closing Range calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def closing_range(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 15,
    close_gaps: bool = True,
    apply_volume: bool = True,
    threshold: float = 0.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Closing Range."""
    positive(length=length)
    if not isinstance(close_gaps, bool):
        raise ValueError("close_gaps must be a boolean")
    if not isinstance(apply_volume, bool):
        raise ValueError("apply_volume must be a boolean")
    bounded(threshold, 0)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)

    # Extend a fully gapped bar to the prior range edge when enabled. Center close location and
    # optionally weight by volume.
    _high = high.mask(high < low.shift(), low.shift()) if close_gaps else high
    _low = low.mask(low > high.shift(), high.shift()) if close_gaps else low
    closing_range_value = (ratio(close - _low, _high - _low) - threshold) * (
        volume if apply_volume else 1.0
    )
    closing_range_mean = mean(closing_range_value, length)
    result = pd.DataFrame(
        {
            "closing_range_value": closing_range_value,
            "closing_range_mean": closing_range_mean,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


closing_range.__doc__ = """
Name:
    Closing Range

Description:
    Extend a fully gapped bar to the prior range edge when enabled. Center close location and
    optionally weight by volume.
    First non-missing values on the default reference path (one-based): closing_range_value=1, closing_range_mean=15.

Sources:
    drewby4321, Pine Script v4, archive 82741, revision 171238 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/3DFjWWkF_Closing%20Range.pine

Formula:
    Extend a fully gapped bar to the prior range edge when enabled. Center close location and optionally weight by volume.

Availability:
    Leading missing rows on the default reference input: 0
    (closing_range_value); 14 (closing_range_mean). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Read closing_range_value alongside closing_range_mean on the same row. The individual
    fields are described below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 15.
    - close_gaps (bool): Extend gaps to prior range. Default is True.
    - apply_volume (bool): Weight by volume. Default is True.
    - threshold (float): Comparison level. Default is 0.5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns closing_range_value, closing_range_mean.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    closing_range_value:
        Calculation in local variables: (ratio(close - _low, _high - _low) - threshold) * (volume
        if apply_volume else 1.0)
    closing_range_mean:
        Calculation in local variables: mean(closing_range_value, length)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['closing_range_value', 'closing_range_mean']] = bta.closing_range(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.closing_range(length=9, close_gaps=False, apply_volume=False, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.closing_range(df['high'], df['low'], df['close'], df['volume'])
    feature = result['closing_range_value']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("closing_range", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(closing_range)


if __name__ == "__main__":
    test()
