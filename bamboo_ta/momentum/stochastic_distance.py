"""Closed-bar Stochastic Distance calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean, location
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def stochastic_distance(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Stochastic Distance."""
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
    # Locate the previous close in the current range. Subtract the average of three previous
    # positions.
    previous_position = 100 * location(close.shift(), high, low, length)
    prior_average = mean(previous_position.shift(), 3)
    values = (previous_position, prior_average, previous_position - prior_average)
    result = pd.DataFrame(
        dict(zip(["stdist_k", "stdist_d", "stdist_distance"], values, strict=True)),
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


stochastic_distance.__doc__ = """
Name:
    Stochastic Distance

Description:
    Locate the previous close in the current range. Subtract the average of three previous
    positions.
    First non-missing values on the default reference path (one-based): stdist_k=2, stdist_d=5, stdist_distance=5.

Sources:
    george_ol, Pine Script v4, archive 118917, revision 215989 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/g4EhCDE4_Stochastic%20distance.pine

Formula:
    Locate the previous close in the current range. Subtract the average of three previous positions.

Availability:
    Leading missing rows on the default reference input: 1
    (stdist_k); 4 (stdist_d, stdist_distance). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    K locates the previous close in the current window. D excludes the current K. A positive
    distance means K exceeds the mean of the three preceding positions.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns stdist_k, stdist_d, stdist_distance.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    stdist_k:
        Calculation in local variables: 100 * location(close.shift(), high, low, length)
    stdist_d:
        Calculation in local variables: mean(previous_position.shift(), 3)
    stdist_distance:
        Calculation in local variables: previous_position - prior_average

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['stdist_k', 'stdist_d', 'stdist_distance']] = bta.stochastic_distance(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.stochastic_distance(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.stochastic_distance(df['high'], df['low'], df['close'])
    feature = result['stdist_k']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("stochastic_distance", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(stochastic_distance)


if __name__ == "__main__":
    test()
