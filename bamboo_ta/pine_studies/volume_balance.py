"""Volume balance on closed candles."""

import pandas as pd
from numpy import maximum

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_balance(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    weight: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Allocate wick volume equally and assign the body contribution to its candle direction. These are estimates of side volume."""
    bounded(weight, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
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
    # Resolve trailing windows before shifting or filling the finished table.
    body = close - open_
    wicks = weight * (high - low - abs(body))
    total = 2 * wicks + abs(body)
    buy = choose(total > 0, volume * ratio(wicks + maximum(body, 0), total), 0)
    sell = choose(total > 0, volume * ratio(wicks + maximum(-body, 0), total), 0)
    delta = buy - sell
    table = pd.DataFrame(
        {"volume_balance_buy": buy, "volume_balance_sell": sell, "volume_balance_delta": delta},
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


volume_balance.__doc__ = """
Name:
    Volume Balance

Description:
    Allocate wick volume equally and assign the body contribution to its candle
    direction. These are estimates of side volume.

Sources:
    Volume Balance by Lenderdoc, Pine v4, revision 205300 (MPL-2.0).
    https://www.tradingview.com/script/WmVfOXVp/

Formula:
    body = close - open_
    wicks = weight * (high - low - abs(body))
    total = 2 * wicks + abs(body)
    buy = choose(total > 0, volume * ratio(wicks + maximum(body, 0), total), 0)
    sell = choose(total > 0, volume * ratio(wicks + maximum(-body, 0), total), 0)
    delta = buy - sell

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    buy=0, sell=0, delta=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Allocate wick volume equally and assign the body contribution to its candle
    direction. These are estimates of side volume.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - weight (float): Nonnegative weight applied to each wick. Default is 1.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns volume_balance_buy, volume_balance_sell, volume_balance_delta.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    volume_balance_buy:
        Current value of choose(total > 0, volume * ratio(wicks + maximum(body, 0),
        total), 0).
    volume_balance_sell:
        Current value of choose(total > 0, volume * ratio(wicks + maximum(-body, 0),
        total), 0).
    volume_balance_delta:
        Current value of buy - sell.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['volume_balance_buy', 'volume_balance_sell', 'volume_balance_delta']] = bta.volume_balance(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.volume_balance(weight=1.1, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_balance", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_balance)


if __name__ == "__main__":
    test()
