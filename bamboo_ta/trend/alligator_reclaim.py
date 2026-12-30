"""Closed-bar Alligator Reclaim calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def alligator_reclaim(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    jaw: int = 13,
    teeth: int = 8,
    lips: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Alligator Reclaim."""
    positive(jaw=jaw, teeth=teeth, lips=lips)
    if any(
        verify_series(series, 1) is None
        for series in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Apply three unshifted simple averages to median price. Require strict reclaim of the teeth
    # against the ordered stack.
    median_price = (high + low) / 2
    jaw_line = mean(median_price, jaw)
    teeth_line = mean(median_price, teeth)
    lips_line = mean(median_price, lips)
    teeth_distance = close - teeth_line
    values = (
        jaw_line,
        teeth_line,
        lips_line,
        (lips_line < teeth_line)
        & (teeth_line < jaw_line)
        & (teeth_distance.shift() < 0)
        & (teeth_distance > 0),
        (lips_line > teeth_line)
        & (teeth_line > jaw_line)
        & (teeth_distance.shift() > 0)
        & (teeth_distance < 0),
    )
    result = pd.DataFrame(
        dict(zip(["agr_jaw", "agr_teeth", "agr_lips", "agr_buy", "agr_sell"], values, strict=True)),
        index=high.index,
    )
    for column in ["agr_buy", "agr_sell"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


alligator_reclaim.__doc__ = """
Name:
    Alligator Reclaim

Description:
    Apply three unshifted simple averages to median price. Require strict reclaim of the teeth
    against the ordered stack.
    First non-missing values on the default reference path (one-based): agr_jaw=13, agr_teeth=8, agr_lips=5, agr_buy=1, agr_sell=1.

Sources:
    Ty_yanse, Pine Script v5, archive 96337, revision 187970 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/HpdNuHzf_ALLIGATOR%20Early%20Reclaim%20Signals.pine

Formula:
    Apply three unshifted simple averages to median price. Require strict reclaim of the teeth against the ordered stack.

Availability:
    Leading missing rows on the default reference input: 12
    (agr_jaw); 7 (agr_teeth); 4 (agr_lips); 0 (agr_buy, agr_sell). A zero flag can precede
    valid inputs. Evaluate signals on closed candles.

Interpretation:
    Buy requires lips below teeth below jaw and a move from strictly below to strictly above
    the teeth. Sell reverses both conditions. All three lines are available from bar 13 with
    defaults.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - jaw (int): Jaw in bars. Default is 13.
    - teeth (int): Teeth in bars. Default is 8.
    - lips (int): Lips in bars. Default is 5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns agr_jaw, agr_teeth, agr_lips, agr_buy, agr_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    agr_jaw:
        Calculation in local variables: mean(median_price, jaw)
    agr_teeth:
        Calculation in local variables: mean(median_price, teeth)
    agr_lips:
        Calculation in local variables: mean(median_price, lips)
    agr_buy:
        Calculation in local variables: (lips_line < teeth_line) & (teeth_line < jaw_line) &
        (teeth_distance.shift() < 0) & (teeth_distance > 0)
    agr_sell:
        Calculation in local variables: (lips_line > teeth_line) & (teeth_line > jaw_line) &
        (teeth_distance.shift() > 0) & (teeth_distance < 0)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['agr_jaw', 'agr_teeth', 'agr_lips', 'agr_buy', 'agr_sell']] = bta.alligator_reclaim(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.alligator_reclaim(jaw=15, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.alligator_reclaim(df['high'], df['low'], df['close'])
    feature = result['agr_jaw']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("alligator_reclaim", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(alligator_reclaim)


if __name__ == "__main__":
    test()
