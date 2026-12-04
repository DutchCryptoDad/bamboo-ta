# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
from bamboo_ta.utils import get_offset, verify_series, resolve_fillna, apply_offset_and_fill, calculate_ema, calculate_sma

def volume_flow_indicator(
    close: pd.Series,
    volume: pd.Series,
    length: int = 130,
    coef: float = 0.2,
    vcoef: float = 2.5,
    mamode: str = "ema",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = ""
) -> pd.Series:
    """Volume Flow Indicator (VFI)."""
    length = int(length) if length and length > 0 else 130
    close = verify_series(close, length)
    volume = verify_series(volume, length)
    offset = get_offset(offset)
    mamode = mamode.lower() if mamode and isinstance(mamode, str) else "ema"

    if close is None or volume is None:
        return None

    # Typical price is close
    typical = close

    # Volume cutoff
    vave = volume.rolling(length).mean().shift(1)
    vmax = vave * vcoef
    vc = volume.clip(upper=vmax)

    # Calculate MF (Money Flow) with volatility threshold
    inter = typical - typical.shift(1)

    # Apply volatility threshold: coef * close
    cutoff = coef * close

    # Only consider price changes above the threshold
    mf = inter.where(inter.abs() > cutoff, 0)

    # VCP (Volume times Cutoff Price)
    vcp = vc * mf

    # Calculate VFI (protect against division by zero)
    vave_mean = vave.rolling(length).mean()
    vfi = vcp.rolling(length).sum() / vave_mean.replace(0, np.nan)

    # Smooth VFI
    if mamode == "sma":
        vfi = calculate_sma(vfi, window=3)
    elif mamode == "hma":
        try:
            from bamboo_ta.trend.hull_moving_average import hull_moving_average
            vfi = hull_moving_average(vfi, 3)
        except ImportError:
            vfi = calculate_ema(vfi, span=3)
    else:
        vfi = calculate_ema(vfi, span=3)

    vfi.name = f"{prefix}VFI_{length}"

    fill_value = resolve_fillna(fillna)
    return apply_offset_and_fill(vfi, offset=offset, fillna=fill_value)


volume_flow_indicator.__doc__ = """
Name:
    Volume Flow Indicator (VFI)

Description:
    The Volume Flow Indicator (VFI) is a volume-based indicator that helps
        identify the strength of bulls vs bears in the market. It combines price
        movement with volume to show the flow of money into or out of a security,
        effectively acting as a long-term trend indicator based on volume.

        https://www.tradingview.com/script/MhlDpfdS-Volume-Flow-Indicator-LazyBear/
        https://www.investopedia.com/terms/v/volume-analysis.asp

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - length (int): Primary lookback length. Default is 130.
    - coef (float): Controls the coef calculation. Default is 0.2.
    - vcoef (float): Controls the vcoef calculation. Default is 2.5.
    - mamode (str): Controls the mamode calculation. Default is 'ema'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``VFI_130``.

Column meaning + practical usage:
    VFI_130:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['VFI_130'] = bta.volume_flow_indicator(df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.volume_flow_indicator(df['close'], df['volume'])
    df['custom_volume_flow_indicator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.volume_flow_indicator(df['close'], df['volume']).rename('volume_flow_indicator_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'VFI_130']].dropna()

More info:
    https://www.tradingview.com/script/MhlDpfdS-Volume-Flow-Indicator-LazyBear/
    https://www.investopedia.com/terms/v/volume-analysis.asp
"""

def test():
    """
    Test function for the volume_flow_indicator
    """
    from bamboo_ta import test_indicator
    test_indicator(globals()['volume_flow_indicator'])

if __name__ == "__main__":
    test()
