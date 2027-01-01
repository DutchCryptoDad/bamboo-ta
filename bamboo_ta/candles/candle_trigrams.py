"""Closed-bar Candle Trigrams calculation."""

import pandas as pd
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def candle_trigrams(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    spacing: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Candle Trigrams."""
    positive(spacing=spacing)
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
    # Read three candle directions oldest first. Non-flat dojis count as yin and zero-range
    # dojis match neither direction.
    yang = (close > open_) | (close == open_) & (low > high)
    yin = (close < open_) | (close == open_) & (low < high)
    values = tuple(
        (
            oldest.shift(2 * spacing) & middle.shift(spacing) & newest
            for oldest, middle, newest in (
                (yang, yang, yang),
                (yin, yin, yin),
                (yang, yin, yin),
                (yin, yang, yin),
                (yin, yin, yang),
                (yin, yang, yang),
                (yang, yin, yang),
                (yang, yang, yin),
            )
        )
    )
    result = pd.DataFrame(
        dict(
            zip(
                [
                    "ctg_heaven",
                    "ctg_earth",
                    "ctg_thunder",
                    "ctg_water",
                    "ctg_mountain",
                    "ctg_wind",
                    "ctg_flame",
                    "ctg_lake",
                ],
                values,
                strict=True,
            )
        ),
        index=open_.index,
    )
    for column in [
        "ctg_heaven",
        "ctg_earth",
        "ctg_thunder",
        "ctg_water",
        "ctg_mountain",
        "ctg_wind",
        "ctg_flame",
        "ctg_lake",
    ]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


candle_trigrams.__doc__ = """
Name:
    Candle Trigrams

Description:
    Read three candle directions oldest first. Non-flat dojis count as yin and zero-range
    dojis match neither direction.
    First non-missing values on the default reference path (one-based): ctg_heaven=1, ctg_earth=1, ctg_thunder=1, ctg_water=1, ctg_mountain=1, ctg_wind=1, ctg_flame=1, ctg_lake=1.

Sources:
    ByzantineSC, Pine Script v4, archive 80555, revision 168590 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/0yy6zzaZ_Trigrams.pine

Formula:
    Read three candle directions oldest first. Non-flat dojis count as yin and zero-range dojis match neither direction.

Availability:
    Leading missing rows on the default reference input: 0
    (ctg_heaven, ctg_earth, ctg_thunder, ctg_water, ctg_mountain, ctg_wind, ctg_flame,
    ctg_lake). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Read yang as 1 and yin as 0. Heaven is 111, earth 000, thunder 100, water 010, mountain
    001, wind 011, flame 101 and lake 110. With spacing 1, wait for the third candle.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - spacing (int): Spacing in bars. Default is 1.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ctg_heaven, ctg_earth, ctg_thunder, ctg_water, ctg_mountain, ctg_wind, ctg_flame, ctg_lake.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    ctg_heaven:
        ctg heaven (Candle Trigrams). Access this field with result['ctg_heaven'].
    ctg_earth:
        ctg earth (Candle Trigrams). Access this field with result['ctg_earth'].
    ctg_thunder:
        ctg thunder (Candle Trigrams). Access this field with result['ctg_thunder'].
    ctg_water:
        ctg water (Candle Trigrams). Access this field with result['ctg_water'].
    ctg_mountain:
        ctg mountain (Candle Trigrams). Access this field with result['ctg_mountain'].
    ctg_wind:
        ctg wind (Candle Trigrams). Access this field with result['ctg_wind'].
    ctg_flame:
        ctg flame (Candle Trigrams). Access this field with result['ctg_flame'].
    ctg_lake:
        ctg lake (Candle Trigrams). Access this field with result['ctg_lake'].

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['ctg_heaven', 'ctg_earth', 'ctg_thunder', 'ctg_water', 'ctg_mountain', 'ctg_wind', 'ctg_flame', 'ctg_lake']] = bta.candle_trigrams(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.candle_trigrams(spacing=3, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.candle_trigrams(df['open'], df['high'], df['low'], df['close'])
    feature = result['ctg_heaven']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("candle_trigrams", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(candle_trigrams)


if __name__ == "__main__":
    test()
