"""Independent calculation for archive study 86020."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def swing_percentile_lines(
    high: pd.Series,
    low: pd.Series,
    strength: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate swing percentile lines at candle close."""
    positive(strength=strength)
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

    # Retain confirmed pivot prices and divide their span into quarters. These are levels within
    # the range, not distribution quantiles.
    h, low_price_value = high.shift(strength), low.shift(strength)
    left_h = h.shift().rolling(strength).max()
    left_l = low_price_value.shift().rolling(strength).min()
    swing_high = h.where((h >= left_h) & (h > high.rolling(strength).max())).ffill()
    swing_low = low_price_value.where(
        (low_price_value <= left_l) & (low_price_value < low.rolling(strength).min())
    ).ffill()
    span = swing_high - swing_low
    swing_25 = swing_low + span * 0.25
    swing_50 = swing_low + span * 0.5
    swing_75 = swing_low + span * 0.75
    result = pd.DataFrame(
        {
            "swing_high": swing_high,
            "swing_low": swing_low,
            "swing_25": swing_25,
            "swing_50": swing_50,
            "swing_75": swing_75,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


swing_percentile_lines.__doc__ = """
Name:
    Swing Percentile Lines [QuantVue]

Description:
    A pivot becomes available strength bars later. The latest equal extreme wins.
    Earliest meaningful default value or event on a dense series: candle 19.

Sources:
    QuantVue, Pine Script v5, archive 86020, revision 175238.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/6jNQp4iO_Swing%20Percentile%20Lines%20%5BQuantVue%5D.pine

Formula:
    Retain confirmed pivot prices and divide their span into quarters. These are
    levels within the range, not distribution quantiles.

Availability:
    Leading missing rows on the default reference input: 18
    (swing_high); 33 (swing_low, swing_25, swing_50, swing_75). A zero flag can precede valid
    inputs. Evaluate signals on closed candles.

Interpretation:
    Read swing_high alongside swing_low on the same row. The individual fields are described
    below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - strength (int): Bars on each side of the pivot. Default is 9.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns swing_high, swing_low, swing_25, swing_50, swing_75.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    swing_high:
        Calculation in local variables: h.where((h >= left_h) & (h >
        high.rolling(strength).max())).ffill()
    swing_low:
        Calculation in local variables: l.where((l <= left_l) & (l <
        low.rolling(strength).min())).ffill()
    swing_25:
        Calculation in local variables: swing_low + span * 0.25
    swing_50:
        Calculation in local variables: swing_low + span * 0.5
    swing_75:
        Calculation in local variables: swing_low + span * 0.75

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['swing_high', 'swing_low', 'swing_25', 'swing_50', 'swing_75']
    df[columns] = bta.swing_percentile_lines(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.swing_percentile_lines(strength=4, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.swing_percentile_lines(df['high'], df['low'])
    feature = result['swing_high']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("swing_percentile_lines", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(swing_percentile_lines)


if __name__ == "__main__":
    test()
