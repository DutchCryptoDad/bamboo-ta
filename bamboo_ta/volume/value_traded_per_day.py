"""Closed-bar Value Traded Per Day calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def value_traded_per_day(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Value Traded Per Day."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)

    # Multiply OHLC4 by volume and smooth over bars. Daily turnover requires daily candles.
    vtpd_value = (open_ + high + low + close) / 4 * volume
    vtpd_mean = mean(vtpd_value, length)
    result = pd.DataFrame(
        {
            "vtpd_value": vtpd_value,
            "vtpd_mean": vtpd_mean,
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


value_traded_per_day.__doc__ = """
Name:
    Value Traded Per Day

Description:
    Multiply OHLC4 by volume and smooth over bars. Daily turnover requires daily candles.
    First non-missing values on the default reference path (one-based): vtpd_value=1, vtpd_mean=10.

Sources:
    doppelgunner, Pine Script v5, archive 4838, revision 4852 (MPL-2.0).
    https://www.tradingview.com/script/XEAcNBSS-Value-traded-per-day/

Formula:
    Multiply OHLC4 by volume and smooth over bars. Daily turnover requires daily candles.

Availability:
    Leading missing rows on the default reference input: 0
    (vtpd_value); 9 (vtpd_mean). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Read vtpd_value alongside vtpd_mean on the same row. The individual fields are described
    below.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vtpd_value, vtpd_mean.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vtpd_value:
        Calculation in local variables: (open_ + high + low + close) / 4 * volume
    vtpd_mean:
        Calculation in local variables: mean(vtpd_value, length)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vtpd_value', 'vtpd_mean']] = bta.value_traded_per_day(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.value_traded_per_day(length=13, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.value_traded_per_day(df['open'], df['high'], df['low'], df['close'], df['volume'])
    feature = result['vtpd_value']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("value_traded_per_day", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(value_traded_per_day)


if __name__ == "__main__":
    test()
