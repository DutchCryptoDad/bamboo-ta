"""Closed-bar Gary Oscillator calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def gary_oscillator(
    open_: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Gary Oscillator."""
    positive(length=length)
    if any(
        verify_series(series, 1) is None
        for series in (
            open_,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    # Volume-weight the volume-scaled percentage candle body relative to the sum of open and
    # close.
    scaled_body = ratio(close - open_, close + open_) * volume * 100
    values = (ratio(mean(scaled_body * volume, length), mean(volume, length)),)
    result = pd.DataFrame(dict(zip(["gary_oscillator"], values, strict=True)), index=open_.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


gary_oscillator.__doc__ = """
Name:
    Gary Oscillator

Description:
    Volume-weight the volume-scaled percentage candle body relative to the sum of open and
    close.
    First non-missing values on the default reference path (one-based): gary_oscillator=14.

Sources:
    goodgains, Pine Script v5, archive 22204, revision 39115 (MPL-2.0).
    https://github.com/g-moe/Trading-Indicators/blob/d7c3f5e9060fa7e461f4946713cc7a30f154a1e6/Tradingview/gary-oscillator.pine

Formula:
    Volume-weight the volume-scaled percentage candle body relative to the sum of open and close.

Availability:
    Leading missing rows on the default reference input: 13
    (gary_oscillator). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    The sign reflects volume-weighted candle direction. Volume enters twice in the numerator,
    so a high-volume candle has disproportionate influence.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns gary_oscillator.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    gary_oscillator:
        Calculation in local variables: ratio(mean(scaled_body * volume, length), mean(volume,
        length))

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['gary_oscillator']] = bta.gary_oscillator(df['open'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.gary_oscillator(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.gary_oscillator(df['open'], df['close'], df['volume'])
    feature = result['gary_oscillator']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("gary_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(gary_oscillator)


if __name__ == "__main__":
    test()
