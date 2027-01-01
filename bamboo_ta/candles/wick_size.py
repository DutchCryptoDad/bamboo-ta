"""Closed-bar Wick Size calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def wick_size(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 100,
    multiplier: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Wick Size."""
    positive(length=length)
    bounded(multiplier, 0)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    # Subtract absolute body size from candle range. Scale its simple moving average.
    wick_size_total = (high - low) - (close - open_).abs()
    wick_size_mean = mean(wick_size_total, length) * multiplier
    result = pd.DataFrame(
        {
            "wick_size_total": wick_size_total,
            "wick_size_mean": wick_size_mean,
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


wick_size.__doc__ = """
Name:
    Wick Size

Description:
    Subtract absolute body size from candle range. Scale its simple moving average.
    First non-missing values on the default reference path (one-based): wick_size_total=1, wick_size_mean=100.

Sources:
    glenrutherford4, Pine Script v5, archive 58899, revision 124731 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/github/glenr4/TradingScripts/Pine%20scripts/Wick%20Size.pine

Formula:
    Subtract absolute body size from candle range. Scale its simple moving average.

Availability:
    Leading missing rows on the default reference input: 0
    (wick_size_total); 99 (wick_size_mean). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    Read wick_size_total alongside wick_size_mean on the same row. The individual fields are
    described below.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 100.
    - multiplier (float): Scale factor. Default is 1.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns wick_size_total, wick_size_mean.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    wick_size_total:
        Calculation in local variables: high - low - (close - open_).abs()
    wick_size_mean:
        Calculation in local variables: mean(wick_size_total, length) * multiplier

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['wick_size_total', 'wick_size_mean']] = bta.wick_size(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.wick_size(length=103, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.wick_size(df['open'], df['high'], df['low'], df['close'])
    feature = result['wick_size_total']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("wick_size", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(wick_size)


if __name__ == "__main__":
    test()
