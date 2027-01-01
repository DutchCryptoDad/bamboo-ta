"""Closed-bar Oscillating Snake calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def oscillating_snake(
    high: pd.Series,
    low: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Oscillating Snake."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    # Average positive high changes and negative low changes separately then take their
    # midpoint.
    mean_rise = mean(high.diff().where(high > high.shift(), 0.0), length)
    mean_fall = mean(low.diff().where(low < low.shift(), 0.0), length)
    values = (mean_rise, mean_fall, (mean_rise + mean_fall) / 2)
    result = pd.DataFrame(
        dict(zip(["osnake_rise", "osnake_fall", "osnake_oscillator"], values, strict=True)),
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


oscillating_snake.__doc__ = """
Name:
    Oscillating Snake

Description:
    Average positive high changes and negative low changes separately then take their
    midpoint.
    First non-missing values on the default reference path (one-based): osnake_rise=10, osnake_fall=10, osnake_oscillator=10.

Sources:
    racer8, Pine Script v4, archive 115280, revision 211415 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/c5TKr4LF_Oscillating%20Snake.pine

Formula:
    Average positive high changes and negative low changes separately then take their midpoint.

Availability:
    Leading missing rows on the default reference input: 9
    (osnake_rise, osnake_fall, osnake_oscillator). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Rise is nonnegative and fall is nonpositive. A positive oscillator indicates greater
    average upward extensions. Inside candles contribute zero on both sides.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns osnake_rise, osnake_fall, osnake_oscillator.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    osnake_rise:
        Calculation in local variables: mean(high.diff().where(high > high.shift(), 0.0), length)
    osnake_fall:
        Calculation in local variables: mean(low.diff().where(low < low.shift(), 0.0), length)
    osnake_oscillator:
        Calculation in local variables: (mean_rise + mean_fall) / 2

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['osnake_rise', 'osnake_fall', 'osnake_oscillator']] = bta.oscillating_snake(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.oscillating_snake(length=12, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.oscillating_snake(df['high'], df['low'])
    feature = result['osnake_rise']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("oscillating_snake", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(oscillating_snake)


if __name__ == "__main__":
    test()
