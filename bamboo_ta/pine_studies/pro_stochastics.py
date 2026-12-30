"""Pro stochastics on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import stoch
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def pro_stochastics(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    smooth: int = 6,
    signal: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Identify oversold or overbought stochastic alignment on the supplied timeframe. No resampling is applied."""
    positive(length=length)
    positive(smooth=smooth)
    positive(signal=signal)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    quick = mean(stoch(close, high, low, length), smooth)
    slow = mean(quick, signal)
    bull = (quick > slow) & (quick < 20)
    bear = (quick < slow) & (quick > 80)
    table = pd.DataFrame(
        {
            "pro_stochastics_quick": quick,
            "pro_stochastics_slow": slow,
            "pro_stochastics_bull": bull.astype(int),
            "pro_stochastics_bear": bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


pro_stochastics.__doc__ = """
Name:
    Pro Stochastics

Description:
    Identify oversold or overbought stochastic alignment on the supplied timeframe. No
    resampling is applied.

Sources:
    Pro Stochastics by AzureKn1ght, Pine v4, revision 182997 (MPL-2.0).
    https://www.tradingview.com/script/DY7cxQAp/

Formula:
    quick = mean(stoch(close, high, low, length), smooth)
    slow = mean(quick, signal)
    bull = (quick > slow) & (quick < 20)
    bear = (quick < slow) & (quick > 80)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    quick=5, slow=7.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Identify oversold or overbought stochastic alignment on the supplied timeframe. No
    resampling is applied.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 14.
    - smooth (int): Smooth in bars. Positive integer. Default is 6.
    - signal (int): Signal in bars. Positive integer. Default is 3.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pro_stochastics_quick, pro_stochastics_slow, pro_stochastics_bull, pro_stochastics_bear.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    pro_stochastics_quick:
        Current value of mean(stoch(close, high, low, length), smooth).
    pro_stochastics_slow:
        Current value of mean(quick, signal).
    pro_stochastics_bull:
        1 when true, otherwise 0. (quick > slow) & (quick < 20).
    pro_stochastics_bear:
        1 when true, otherwise 0. (quick < slow) & (quick > 80).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['pro_stochastics_quick', 'pro_stochastics_slow', 'pro_stochastics_bull', 'pro_stochastics_bear']] = bta.pro_stochastics(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.pro_stochastics(length=15, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("pro_stochastics", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(pro_stochastics)


if __name__ == "__main__":
    test()
