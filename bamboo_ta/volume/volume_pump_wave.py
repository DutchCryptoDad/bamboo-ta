"""Closed-candle Volume Pump Wave calculation."""

import pandas as pd

from bamboo_ta._pine_series import cross_up
from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_pump_wave(
    open_: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 100,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Divide volume plus dispersion by twice dispersion and detect crossings above three wave deviations."""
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
    spread = deviation(volume, length)
    wave = ratio(volume + spread, 2 * spread)
    limit = 3 * deviation(wave, length)
    burst = cross_up(wave - limit)
    pump = burst & (close > open_)
    dump = burst & (close < open_)
    result = pd.DataFrame(
        {
            "vpw_wave": wave,
            "vpw_limit": limit,
            "vpw_burst": burst.astype(int),
            "vpw_pump": pump.astype(int),
            "vpw_dump": dump.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_pump_wave.__doc__ = """
Name:
    Volume Pump Wave

Description:
    Divide volume plus dispersion by twice dispersion and detect crossings above three wave
    deviations.

Sources:
    Volume Pump Wave by veryfid, Pine v4, revision 189616 (MPL-2.0).
    https://www.tradingview.com/script/JHB7Ua9b/

Formula:
    spread = deviation(volume, length)
    wave = ratio(volume + spread, 2 * spread)
    limit = 3 * deviation(wave, length)
    burst = cross_up(wave - limit)
    pump = burst & (close > open_)
    dump = burst & (close < open_)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: vpw_wave=99, vpw_limit=198, vpw_burst=0, vpw_pump=0, vpw_dump=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Divide volume plus dispersion by twice dispersion and detect crossings above three wave
    deviations. Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 100.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vpw_wave, vpw_limit, vpw_burst, vpw_pump, vpw_dump.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vpw_wave:
        Value of wave on the current candle.
    vpw_limit:
        Value of limit on the current candle.
    vpw_burst:
        Event flag for burst (1 when true, otherwise 0).
    vpw_pump:
        Event flag for pump (1 when true, otherwise 0).
    vpw_dump:
        Event flag for dump (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vpw_wave', 'vpw_limit', 'vpw_burst', 'vpw_pump', 'vpw_dump']] = bta.volume_pump_wave(df['open'], df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.volume_pump_wave(length=102, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_pump_wave", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_pump_wave)


if __name__ == "__main__":
    test()
