"""Closed-candle Volume Pressure Analysis calculations."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_pressure_analysis(
    open_: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare relative candle-body movement with relative volume."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    body = (close - open_).abs()
    x = ratio(body, mean(body.shift(), length))
    y = ratio(volume, mean(volume.shift(), length))
    values = x, y, x - y
    result = pd.DataFrame(
        dict(zip(["vpa_body", "vpa_volume", "vpa_difference"], values, strict=True)),
        index=open_.index,
    )
    for label in []:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_pressure_analysis.__doc__ = """
Name:
    Volume Pressure Analysis

Description:
    Compare relative candle-body movement with relative volume.

Sources:
    Volume Pressure Analysis by veryfid, Pine v4, revision 5613 (MPL-2.0).
    https://www.tradingview.com/script/K4zDWmnT-Volume-Pressure-Analysis/

Formula:
    Divide each absolute body and its volume by their respective averages over the preceding
    length candles. Exclude the current bar from both denominators. Return the source
    relative-volume difference when both are defined.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Body size relative to preceding bodies. Compare consecutive valid observations.

Parameters:
    - open_ (pd.Series): Aligned candle open values.
    - close (pd.Series): Aligned candle close values.
    - volume (pd.Series): Aligned candle volume values.
    - length (int): Main lookback in bars. Default is 30.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vpa_body, vpa_volume, vpa_difference. Empty input returns None. A
    prefix adds prefix_ before each column.

Column meaning + practical usage:
    vpa_body:
        Body size relative to preceding bodies.
    vpa_volume:
        Volume relative to preceding volumes.
    vpa_difference:
        Relative movement minus relative volume.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vpa_body', 'vpa_volume', 'vpa_difference']] = bta.volume_pressure_analysis(df['open'], df['close'], df['volume'])

    # Method 2: Inspect one output
    result = bta.volume_pressure_analysis(df['open'], df['close'], df['volume'])
    feature = result['vpa_body']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.volume_pressure_analysis(length=32, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_pressure_analysis", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_pressure_analysis)


if __name__ == "__main__":
    test()
