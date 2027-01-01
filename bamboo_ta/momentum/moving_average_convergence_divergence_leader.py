"""Bamboo TA calculations for moving average convergence divergence leader."""

# -*- coding: utf-8 -*-
# moving_average_convergence_divergence_leader.py
import pandas as pd

from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_ema,
    apply_offset_and_fill,
    resolve_fillna,
)


def macd_leader(
    close: pd.Series,
    fast_length: int = 12,
    slow_length: int = 26,
    signal_length: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """MACD Leader."""
    min_period = max(fast_length, slow_length, signal_length)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    fast_ema = calculate_ema(close, span=fast_length)
    slow_ema = calculate_ema(close, span=slow_length)

    diff_fast = close - fast_ema
    diff_slow = close - slow_ema

    i1 = fast_ema + calculate_ema(diff_fast, span=fast_length)
    i2 = slow_ema + calculate_ema(diff_slow, span=slow_length)

    leader = i1 - i2

    name = "macd_leader"
    if prefix:
        name = f"{prefix}_{name}"
    leader.name = name

    fill_value = resolve_fillna(fillna)
    leader = apply_offset_and_fill(leader, offset=offset, fillna=fill_value)
    return leader


macd_leader.__doc__ = """
Name:
    MACD Leader

Description:
    MACD variant that takes the underlying price minus each EMA, smooths the
        differences, and adds them back to the fast/slow EMAs to create a leading
        differential.

Sources:
    Bamboo TA implementation in
    bamboo_ta.momentum.moving_average_convergence_divergence_leader. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(fast_length, slow_length, signal_length)
    fast_ema = calculate_ema(close, span=fast_length)
    slow_ema = calculate_ema(close, span=slow_length)
    diff_fast = close - fast_ema
    diff_slow = close - slow_ema
    i1 = fast_ema + calculate_ema(diff_fast, span=fast_length)
    i2 = slow_ema + calculate_ema(diff_slow, span=slow_length)
    leader = i1 - i2

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in macd_leader between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - fast_length (int): FAST window in bars. Default is 12.
    - slow_length (int): SLOW window in bars. Default is 26.
    - signal_length (int): SIGNAL window in bars. Default is 9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``macd_leader``.

Column meaning + practical usage:
    macd_leader:
        Track changes in macd_leader between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['macd_leader'] = bta.macd_leader(df['close'])

    # Method 2: Named result and custom column
    result = bta.macd_leader(df['close'])
    df['custom_macd_leader'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.macd_leader(df['close']).rename('macd_leader_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.macd_leader()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'macd_leader']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("macd_leader", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Run the MACD leader indicator through the shared harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["macd_leader"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
