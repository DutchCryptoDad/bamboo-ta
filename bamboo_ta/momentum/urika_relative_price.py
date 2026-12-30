"""Closed-bar Urika Relative Price calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean, cross_up, cross_down
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def urika_relative_price(
    close: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Urika Relative Price."""
    positive(length=length)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Subtract the trailing mean from close. Track shrinking absolute distance and crossings of
    # zero.
    distance = close - mean(close, length)
    values = (
        distance,
        distance.abs().round(9).diff() < 0,
        cross_up(distance),
        cross_down(distance),
    )
    result = pd.DataFrame(
        dict(zip(["urp_distance", "urp_contracting", "urp_up", "urp_down"], values, strict=True)),
        index=close.index,
    )
    for column in ["urp_contracting", "urp_up", "urp_down"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


urika_relative_price.__doc__ = """
Name:
    Urika Relative Price

Description:
    Subtract the trailing mean from close. Track shrinking absolute distance and crossings of
    zero.
    First non-missing values on the default reference path (one-based): urp_distance=30, urp_contracting=1, urp_up=1, urp_down=1.

Sources:
    ApoZee, Pine Script v5, archive 84298, revision 173140 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/4rYxmQiB_Urika%20Relative%20Price.pine

Formula:
    Subtract the trailing mean from close. Track shrinking absolute distance and crossings of zero.

Availability:
    Leading missing rows on the default reference input: 29
    (urp_distance); 0 (urp_contracting, urp_up, urp_down). A zero flag can precede valid
    inputs. Evaluate signals on closed candles.

Interpretation:
    Positive distance places close above its average. Contracting compares absolute distances
    at nine decimals. Up and down require a change of side.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 30.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns urp_distance, urp_contracting, urp_up, urp_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    urp_distance:
        Calculation in local variables: close - mean(close, length)
    urp_contracting:
        Calculation in local variables: distance.abs().round(9).diff() < 0
    urp_up:
        Calculation in local variables: cross_up(distance)
    urp_down:
        Calculation in local variables: cross_down(distance)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['urp_distance', 'urp_contracting', 'urp_up', 'urp_down']] = bta.urika_relative_price(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.urika_relative_price(length=32, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.urika_relative_price(df['close'])
    feature = result['urp_distance']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("urika_relative_price", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(urika_relative_price)


if __name__ == "__main__":
    test()
