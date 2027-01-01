"""Return volatility volume on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def return_volatility_volume(
    close: pd.Series,
    volume: pd.Series,
    length: int = 64,
    volume_length: int = 20,
    multiplier: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Combine population deviation of percentage returns with current volume relative to its simple average."""
    positive(length=length)
    positive(volume_length=volume_length)
    bounded(multiplier, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
            close,
            volume,
        )
    ):
        return None
    close = close.astype(float)
    volume = volume.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    change = 100 * (ratio(close, lag(close)) - 1)
    width = multiplier * deviation(change, length)
    relative = ratio(volume, mean(volume, volume_length))
    table = pd.DataFrame(
        {
            "return_volatility_volume_change": change,
            "return_volatility_volume_width": width,
            "return_volatility_volume_relative": relative,
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


return_volatility_volume.__doc__ = """
Name:
    Return Volatility Volume

Description:
    Combine population deviation of percentage returns with current volume relative to
    its simple average.

Sources:
    Volatility in % by zdmre by zdmre, Pine v5, revision 229950 (MPL-2.0).
    https://www.tradingview.com/script/sEqSgwTI/

Formula:
    change = 100 * (ratio(close, lag(close)) - 1)
    width = multiplier * deviation(change, length)
    relative = ratio(volume, mean(volume, volume_length))

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    change=1, width=64, relative=19.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Combine population deviation of percentage returns with current volume relative to
    its simple average.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Positive integer. Default is 64.
    - volume_length (int): Volume length in bars. Positive integer. Default is 20.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 1.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns return_volatility_volume_change, return_volatility_volume_width, return_volatility_volume_relative.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    return_volatility_volume_change:
        Current value of 100 * (ratio(close, lag(close)) - 1).
    return_volatility_volume_width:
        Current value of multiplier * deviation(change, length).
    return_volatility_volume_relative:
        Current value of ratio(volume, mean(volume, volume_length)).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['return_volatility_volume_change', 'return_volatility_volume_width', 'return_volatility_volume_relative']] = bta.return_volatility_volume(df['close'], df['volume'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.return_volatility_volume(length=65, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("return_volatility_volume", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(return_volatility_volume)


if __name__ == "__main__":
    test()
