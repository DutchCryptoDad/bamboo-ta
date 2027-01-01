"""Closed-bar Support Resistance Crossings calculation."""

import pandas as pd
from bamboo_ta._pine_series import highest, lowest, cross_up, cross_down
from bamboo_ta._pine_windows import positive, bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def support_resistance_crossings(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 60,
    percent: float = 5.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Support Resistance Crossings."""
    positive(length=length)
    bounded(percent, 0)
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
    # Move the trailing high down and the trailing low up by a percentage. Detect close crossing
    # above adjusted support or below adjusted resistance.
    resistance = highest(high, length) * (1 - percent / 100)
    support = lowest(low, length) * (1 + percent / 100)
    values = (resistance, support, cross_up(close - support), cross_down(close - resistance))
    result = pd.DataFrame(
        dict(zip(["src_resistance", "src_support", "src_buy", "src_sell"], values, strict=True)),
        index=high.index,
    )
    for column in ["src_buy", "src_sell"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


support_resistance_crossings.__doc__ = """
Name:
    Support Resistance Crossings

Description:
    Move the trailing high down and the trailing low up by a percentage. Detect close crossing
    above adjusted support or below adjusted resistance.
    First non-missing values on the default reference path (one-based): src_resistance=1, src_support=1, src_buy=1, src_sell=1.

Sources:
    ceyhun, Pine Script v4, archive 96770, revision 188504 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/IHn5eUWR_Support%20Resistance%20Buy%20Sell.pine

Formula:
    Move the trailing high down and the trailing low up by a percentage. Detect close crossing above adjusted support or below adjusted resistance.

Availability:
    Leading missing rows on the default reference input: 0
    (src_resistance, src_support, src_buy, src_sell). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Buy crosses upward through adjusted support. Sell crosses downward through adjusted
    resistance. The percent parameter moves both boundaries inward and can invert a narrow
    channel.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 60.
    - percent (float): Percent. Default is 5.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns src_resistance, src_support, src_buy, src_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    src_resistance:
        Calculation in local variables: highest(high, length) * (1 - percent / 100)
    src_support:
        Calculation in local variables: lowest(low, length) * (1 + percent / 100)
    src_buy:
        Calculation in local variables: cross_up(close - support)
    src_sell:
        Calculation in local variables: cross_down(close - resistance)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['src_resistance', 'src_support', 'src_buy', 'src_sell']] = bta.support_resistance_crossings(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.support_resistance_crossings(length=62, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.support_resistance_crossings(df['high'], df['low'], df['close'])
    feature = result['src_resistance']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("support_resistance_crossings", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(support_resistance_crossings)


if __name__ == "__main__":
    test()
