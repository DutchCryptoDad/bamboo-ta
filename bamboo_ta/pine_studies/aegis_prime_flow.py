"""Aegis prime flow on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up, mean
from bamboo_ta._pine_stats import ema as seeded_ema
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def aegis_prime_flow(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    smooth: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Normalize typical price by exponentially smoothed absolute deviations and signal extreme reversals through a four-bar average."""
    positive(length=length)
    positive(smooth=smooth)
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
    price = (high + low + close) / 3
    residual = price - seeded_ema(price, length)
    index = ratio(residual, 0.015 * seeded_ema(abs(residual), length))
    flow = seeded_ema(index, smooth)
    signal = mean(flow, 4)
    money = mean(flow, 10)
    buy = cross_up(flow - signal) & (flow < -50)
    sell = cross_up(signal - flow) & (flow > 50)
    table = pd.DataFrame(
        {
            "aegis_prime_flow_flow": flow,
            "aegis_prime_flow_signal": signal,
            "aegis_prime_flow_money": money,
            "aegis_prime_flow_buy": buy.astype(int),
            "aegis_prime_flow_sell": sell.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


aegis_prime_flow.__doc__ = """
Name:
    Aegis Prime Flow

Description:
    Normalize typical price by exponentially smoothed absolute deviations and signal
    extreme reversals through a four-bar average.

Sources:
    Aegis Prime Flow [wjdtks255] by wjdtks255, Pine v6, revision 221233 (MPL-2.0).
    https://www.tradingview.com/script/kiBLyYBm/

Formula:
    price = (high + low + close) / 3
    residual = price - seeded_ema(price, length)
    index = ratio(residual, 0.015 * seeded_ema(abs(residual), length))
    flow = seeded_ema(index, smooth)
    signal = mean(flow, 4)
    money = mean(flow, 10)
    buy = cross_up(flow - signal) & (flow < -50)
    sell = cross_up(signal - flow) & (flow > 50)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    flow=28, signal=31, money=37.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Normalize typical price by exponentially smoothed absolute deviations and signal
    extreme reversals through a four-bar average.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 14.
    - smooth (int): Smooth in bars. Positive integer. Default is 3.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns aegis_prime_flow_flow, aegis_prime_flow_signal, aegis_prime_flow_money, aegis_prime_flow_buy, aegis_prime_flow_sell.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    aegis_prime_flow_flow:
        Current value of seeded_ema(index, smooth).
    aegis_prime_flow_signal:
        Current value of mean(flow, 4).
    aegis_prime_flow_money:
        Current value of mean(flow, 10).
    aegis_prime_flow_buy:
        1 when true, otherwise 0. cross_up(flow - signal) & (flow < -50).
    aegis_prime_flow_sell:
        1 when true, otherwise 0. cross_up(signal - flow) & (flow > 50).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['aegis_prime_flow_flow', 'aegis_prime_flow_signal', 'aegis_prime_flow_money', 'aegis_prime_flow_buy', 'aegis_prime_flow_sell']] = bta.aegis_prime_flow(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.aegis_prime_flow(length=15, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("aegis_prime_flow", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(aegis_prime_flow)


if __name__ == "__main__":
    test()
