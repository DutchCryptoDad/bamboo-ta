"""Closed-bar Moving Average Divergence calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def moving_average_divergence(
    close: pd.Series,
    short: int = 20,
    medium: int = 60,
    long: int = 120,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Moving Average Divergence."""
    positive(short=short, medium=medium, long=long)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    # Calculate price minus short average, medium minus short and long minus medium.
    short_mean = mean(close, short)
    medium_mean = mean(close, medium)
    values = (close - short_mean, medium_mean - short_mean, mean(close, long) - medium_mean)
    result = pd.DataFrame(
        dict(zip(["madv_price", "madv_medium", "madv_long"], values, strict=True)),
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


moving_average_divergence.__doc__ = """
Name:
    Moving Average Divergence

Description:
    Calculate price minus short average, medium minus short and long minus medium.
    First non-missing values on the default reference path (one-based): madv_price=20, madv_medium=60, madv_long=120.

Sources:
    lirex14, Pine Script v4, archive 87985, revision 177676 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/8sZnhAKg_Divergence%20from%20Moving%20Average.pine

Formula:
    Calculate price minus short average, medium minus short and long minus medium.

Availability:
    Leading missing rows on the default reference input: 19
    (madv_price); 59 (madv_medium); 119 (madv_long). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Positive price means close exceeds the short mean. Positive medium means the medium mean
    exceeds the short one. Long compares the long mean with the medium one.

Parameters:
    - close (pd.Series): Candle close values.
    - short (int): Short in bars. Default is 20.
    - medium (int): Medium in bars. Default is 60.
    - long (int): Long in bars. Default is 120.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns madv_price, madv_medium, madv_long.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    madv_price:
        Calculation in local variables: close - short_mean
    madv_medium:
        Calculation in local variables: medium_mean - short_mean
    madv_long:
        Calculation in local variables: mean(close, long) - medium_mean

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['madv_price', 'madv_medium', 'madv_long']] = bta.moving_average_divergence(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.moving_average_divergence(short=22, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.moving_average_divergence(df['close'])
    feature = result['madv_price']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("moving_average_divergence", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(moving_average_divergence)


if __name__ == "__main__":
    test()
