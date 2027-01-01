"""Closed-bar Fibonacci Deviation Bands calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import positive, bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def fibonacci_deviation_bands(
    close: pd.Series,
    length: int = 233,
    multiplier: float = 3.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Fibonacci Deviation Bands."""
    positive(length=length)
    bounded(multiplier, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    # Place symmetric bands at 38.2, 61.8 and 100 percent of the scaled population deviation
    # from the mean.
    basis = mean(close, length)
    width = deviation(close, length) * multiplier
    values = (basis,) + tuple(
        (basis + width * fraction for fraction in (0.382, 0.618, 1, -0.382, -0.618, -1))
    )
    result = pd.DataFrame(
        dict(
            zip(
                ["fdb_mid", "fdb_r1", "fdb_r2", "fdb_r3", "fdb_s1", "fdb_s2", "fdb_s3"],
                values,
                strict=True,
            )
        ),
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


fibonacci_deviation_bands.__doc__ = """
Name:
    Fibonacci Deviation Bands

Description:
    Place symmetric bands at 38.2, 61.8 and 100 percent of the scaled population deviation
    from the mean.
    First non-missing values on the default reference path (one-based): fdb_mid=233, fdb_r1=233, fdb_r2=233, fdb_r3=233, fdb_s1=233, fdb_s2=233, fdb_s3=233.

Sources:
    xaurr, Pine Script v4, archive 82765, revision 171266 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/3EuOqFZX_Fibonacci%20Bands%5Bxaurr%5D.pine

Formula:
    Place symmetric bands at 38.2, 61.8 and 100 percent of the scaled population deviation from the mean.

Availability:
    Leading missing rows on the default reference input: 232
    (fdb_mid, fdb_r1, fdb_r2, fdb_r3, fdb_s1, fdb_s2, fdb_s3). A zero flag can precede valid
    inputs. Evaluate signals on closed candles.

Interpretation:
    R1 through R3 run outward above the mean and S1 through S3 below it. The third pair uses
    the entire scaled deviation. A touch alone does not mark a reversal.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 233.
    - multiplier (float): Multiplier. Default is 3.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns fdb_mid, fdb_r1, fdb_r2, fdb_r3, fdb_s1, fdb_s2, fdb_s3.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    fdb_mid:
        Central reference line for measuring displacement within the channel.
    fdb_r1:
        fdb r1 (Fibonacci Deviation Bands). Access this field with result['fdb_r1'].
    fdb_r2:
        fdb r2 (Fibonacci Deviation Bands). Access this field with result['fdb_r2'].
    fdb_r3:
        fdb r3 (Fibonacci Deviation Bands). Access this field with result['fdb_r3'].
    fdb_s1:
        fdb s1 (Fibonacci Deviation Bands). Access this field with result['fdb_s1'].
    fdb_s2:
        fdb s2 (Fibonacci Deviation Bands). Access this field with result['fdb_s2'].
    fdb_s3:
        fdb s3 (Fibonacci Deviation Bands). Access this field with result['fdb_s3'].

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['fdb_mid', 'fdb_r1', 'fdb_r2', 'fdb_r3', 'fdb_s1', 'fdb_s2', 'fdb_s3']] = bta.fibonacci_deviation_bands(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.fibonacci_deviation_bands(length=235, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.fibonacci_deviation_bands(df['close'])
    feature = result['fdb_mid']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("fibonacci_deviation_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(fibonacci_deviation_bands)


if __name__ == "__main__":
    test()
