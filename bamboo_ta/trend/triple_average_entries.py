"""Closed-bar Triple Average Entries calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean, cross_up, cross_down
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def triple_average_entries(
    close: pd.Series,
    fast: int = 5,
    slow: int = 10,
    filter_length: int = 44,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Triple Average Entries."""
    positive(fast=fast, slow=slow, filter_length=filter_length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    # A slow crossing qualifies directly. A fast crossing requires matching average order. The
    # filter average has separate crossings.
    fast_mean = mean(close, fast)
    slow_mean = mean(close, slow)
    filter_distance = close - mean(close, filter_length)
    values = (
        cross_up(close - slow_mean) | cross_up(close - fast_mean) & (fast_mean >= slow_mean),
        cross_down(close - slow_mean) | cross_down(close - fast_mean) & (fast_mean <= slow_mean),
        cross_up(filter_distance),
        cross_down(filter_distance),
    )
    result = pd.DataFrame(
        dict(zip(["tae_buy", "tae_sell", "tae_up", "tae_down"], values, strict=True)),
        index=close.index,
    )
    for column in ["tae_buy", "tae_sell", "tae_up", "tae_down"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


triple_average_entries.__doc__ = """
Name:
    Triple Average Entries

Description:
    A slow crossing qualifies directly. A fast crossing requires matching average order. The
    filter average has separate crossings.
    First non-missing values on the default reference path (one-based): tae_buy=1, tae_sell=1, tae_up=1, tae_down=1.

Sources:
    guptaanurag549, Pine Script v5, archive 5170, revision 5187 (MPL-2.0).
    https://www.tradingview.com/script/rLc0mf3p-Moving-average-10-5/

Formula:
    A slow crossing qualifies directly. A fast crossing requires matching average order. The filter average has separate crossings.

Availability:
    Leading missing rows on the default reference input: 0
    (tae_buy, tae_sell, tae_up, tae_down). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    Buy and sell combine the fast and slow rules. Up and down track only the filter crossing.
    A positive spread alone does not count as a crossing.

Parameters:
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Default is 5.
    - slow (int): Slow in bars. Default is 10.
    - filter_length (int): Filter length in bars. Default is 44.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns tae_buy, tae_sell, tae_up, tae_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    tae_buy:
        Calculation in local variables: cross_up(close - slow_mean) | cross_up(close - fast_mean)
        & (fast_mean >= slow_mean)
    tae_sell:
        Calculation in local variables: cross_down(close - slow_mean) | cross_down(close -
        fast_mean) & (fast_mean <= slow_mean)
    tae_up:
        Calculation in local variables: cross_up(filter_distance)
    tae_down:
        Calculation in local variables: cross_down(filter_distance)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['tae_buy', 'tae_sell', 'tae_up', 'tae_down']] = bta.triple_average_entries(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.triple_average_entries(fast=7, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.triple_average_entries(df['close'])
    feature = result['tae_buy']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("triple_average_entries", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(triple_average_entries)


if __name__ == "__main__":
    test()
