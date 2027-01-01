"""Luminous Mean Reversion Channels for closed candles."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def luminous_mean_reversion_channels(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 200,
    multiplier: float = 6.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Hold channel width between discrete volatility-sized price steps."""
    positive(length=length)
    bounded(multiplier, 0)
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
    # Seed with the first close.
    basis = close.dropna().iloc[0] if close.notna().any() else np.nan
    width = 0.0
    centers = []
    widths = []
    for price, step in zip(close, chart_atr(high, low, close, length).fillna(0) * multiplier):
        if step > 0 and abs(price - basis) > step:
            basis += np.sign(price - basis) * step
            width = step
        centers.append(basis)
        widths.append(width)
    center = pd.Series(centers, index=close.index)
    distance = pd.Series(widths, index=close.index)
    values = (
        center + distance,
        center,
        center - distance,
        cross_up(close - center + distance),
        cross_down(close - center - distance),
    )
    result = pd.DataFrame(
        dict(
            zip(
                ["lmrc_upper", "lmrc_mid", "lmrc_lower", "lmrc_buy", "lmrc_sell"],
                values,
                strict=True,
            )
        ),
        index=high.index,
    )
    for label in ["lmrc_buy", "lmrc_sell"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


luminous_mean_reversion_channels.__doc__ = """
Name:
    Luminous Mean Reversion Channels

Description:
    Hold channel width between discrete volatility-sized price steps.

Sources:
    Luminous Mean Reversion Channels [Pineify] by Pineify, Pine v6, revision 171125 (MPL-2.0).
    https://www.tradingview.com/script/37ufcFK9-Luminous-Mean-Reversion-Channels-Pineify/

Formula:
    Seed with the first close. Move one scaled ATR when price exceeds that distance. Before
    ATR is ready the channel remains at its seed.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Upper step boundary. Read flags on the bar that confirms the condition.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 200.
    - multiplier (float): Width or scale coefficient. Default is 6.0.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns lmrc_upper, lmrc_mid, lmrc_lower, lmrc_buy, lmrc_sell. Empty input
    returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    lmrc_upper:
        Upper step boundary.
    lmrc_mid:
        Stepped reference.
    lmrc_lower:
        Lower step boundary.
    lmrc_buy:
        Recovery above lower level.
    lmrc_sell:
        Fall below upper level.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['lmrc_upper', 'lmrc_mid', 'lmrc_lower', 'lmrc_buy', 'lmrc_sell']] = bta.luminous_mean_reversion_channels(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.luminous_mean_reversion_channels(df['high'], df['low'], df['close'])
    feature = result['lmrc_upper']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.luminous_mean_reversion_channels(length=202, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("luminous_mean_reversion_channels", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['lmrc_sell'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(luminous_mean_reversion_channels)


if __name__ == "__main__":
    test()
