"""Closed-bar Slope Vortex calculation."""

import pandas as pd
from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def slope_vortex(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Slope Vortex."""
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
    # Divide distances from trailing extremes by the window length and average the slopes.
    rise_per_bar = (close - lowest(low, length)) / length
    fall_per_bar = (highest(high, length) - close) / length
    values = (rise_per_bar, fall_per_bar, (rise_per_bar + fall_per_bar) / 2)
    result = pd.DataFrame(
        dict(zip(["sv_rise", "sv_fall", "sv_mid"], values, strict=True)), index=high.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


slope_vortex.__doc__ = """
Name:
    Slope Vortex

Description:
    Divide distances from trailing extremes by the window length and average the slopes.
    First non-missing values on the default reference path (one-based): sv_rise=1, sv_fall=1, sv_mid=1.

Sources:
    chrism665, Pine Script v4, archive 84456, revision 173328 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/52cYRAhD_Slope%20Vortex.pine

Formula:
    Divide distances from trailing extremes by the window length and average the slopes.

Availability:
    Leading missing rows on the default reference input: 0
    (sv_rise, sv_fall, sv_mid). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Rise measures clearance above the low and fall measures distance below the high. Their
    midpoint is half the total range per bar. It has no direction.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sv_rise, sv_fall, sv_mid.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    sv_rise:
        Calculation in local variables: (close - lowest(low, length)) / length
    sv_fall:
        Calculation in local variables: (highest(high, length) - close) / length
    sv_mid:
        Calculation in local variables: (rise_per_bar + fall_per_bar) / 2

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['sv_rise', 'sv_fall', 'sv_mid']] = bta.slope_vortex(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.slope_vortex(length=22, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.slope_vortex(df['high'], df['low'], df['close'])
    feature = result['sv_rise']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("slope_vortex", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(slope_vortex)


if __name__ == "__main__":
    test()
