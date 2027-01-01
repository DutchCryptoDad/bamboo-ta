"""Bamboo TA calculations for relative momentum index."""

# -*- coding: utf-8 -*-
# relative_momentum_index.py
import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def relative_momentum_index(
    close: pd.Series,
    length: int = 20,
    mom: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Relative Momentum Index (RMI)."""
    min_period = max(length, mom)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    momentum = close - close.shift(mom)
    maxup = momentum.clip(lower=0)
    maxdown = (-momentum).clip(lower=0)

    def _ema_like(series: pd.Series, period: int) -> pd.Series:
        base = series.rolling(window=period, min_periods=period).mean()
        multiplier = 2.0 / (period + 1.0)
        ema = base.to_numpy(dtype=float, copy=True)
        values = series.to_numpy(dtype=float)
        for i in range(period, len(values)):
            ema[i] = (values[i] * multiplier) + (ema[i - 1] * (1 - multiplier))
        return pd.Series(ema, index=series.index)

    ema_inc = _ema_like(maxup.fillna(0), length)
    ema_dec = _ema_like(maxdown.fillna(0), length)

    rmi_values = np.where(
        ema_dec == 0,
        100.0,
        100.0 - 100.0 / (1.0 + ema_inc / ema_dec),
    )
    rmi = pd.Series(rmi_values, index=close.index)

    name = f"RMI_{length}_{mom}"
    if prefix:
        name = f"{prefix}_{name}"
    rmi.name = name

    fill_value = resolve_fillna(fillna)
    rmi = apply_offset_and_fill(rmi, offset=offset, fillna=fill_value)
    return rmi


relative_momentum_index.__doc__ = """
Name:
    Relative Momentum Index (RMI)

Description:
    An RSI-style oscillator that applies the RSI formula to momentum
            (close - close[mom]) instead of price changes.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.relative_momentum_index. See Description
    and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(length, mom)
    momentum = close - close.shift(mom)
    maxup = momentum.clip(lower=0)
    maxdown = (-momentum).clip(lower=0)
    base = series.rolling(window=period, min_periods=period).mean()
    multiplier = 2.0 / (period + 1.0)
    ema = base.to_numpy(dtype=float, copy=True)
    ema[i] = values[i] * multiplier + ema[i - 1] * (1 - multiplier)

Availability:
    Default reference input, before filling or shifting: 19 leading missing rows.

Interpretation:
    Track changes in RMI_20_5 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - mom (int): Used in max(length, mom). Default is 5.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``RMI_20_5``.

Column meaning + practical usage:
    RMI_20_5:
        Track changes in RMI_20_5 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['RMI_20_5'] = bta.relative_momentum_index(df['close'])

    # Method 2: Named result and custom column
    result = bta.relative_momentum_index(df['close'])
    df['custom_relative_momentum_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.relative_momentum_index(df['close']).rename('relative_momentum_index_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.relative_momentum_index()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'RMI_20_5']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("relative_momentum_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Run RMI through the shared indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["relative_momentum_index"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
