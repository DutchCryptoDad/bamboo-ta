# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
from bamboo_ta.utils import get_offset, verify_series, finalize_dataframe, calculate_ema, calculate_sma
from bamboo_ta.momentum.momentum import momentum
from bamboo_ta.volatility.bollinger_bands import bollinger_bands
from bamboo_ta.volatility.keltner_channel import keltner_channel

def ttm_squeeze_pro(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    bb_length: int = 20,
    bb_std: float = 2.0,
    kc_length: int = 20,
    kc_scalar_wide: float = 2.0,
    kc_scalar_normal: float = 1.5,
    kc_scalar_narrow: float = 1.0,
    mom_length: int = 12,
    mom_smooth: int = 6,
    mamode: str = "sma",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = ""
) -> pd.DataFrame:
    """Squeeze Momentum PRO (SQZPRO)."""
    _length = max(bb_length, kc_length, mom_length, mom_smooth)
    high = verify_series(high, _length)
    low = verify_series(low, _length)
    close = verify_series(close, _length)
    offset = get_offset(offset)

    valid_kc_scaler = (kc_scalar_wide > kc_scalar_normal and kc_scalar_normal > kc_scalar_narrow)
    if not valid_kc_scaler:
        return None
    if high is None or low is None or close is None:
        return None

    # Calculate Bollinger Bands
    bbd = bollinger_bands(close, length=bb_length, std_dev=bb_std)
    if bbd is None:
        return None

    # We expect columns like BBL_20_2.0, BBM_20_2.0, BBU_20_2.0
    bb_cols = list(bbd.columns)
    bbd_l = bbd[bb_cols[0]]
    bbd_m = bbd[bb_cols[1]]
    bbd_u = bbd[bb_cols[2]]

    kch_wide = keltner_channel(
        high, low, close, ema_length=kc_length, atr_length=kc_length, atr_mult=kc_scalar_wide
    )
    kch_normal = keltner_channel(
        high, low, close, ema_length=kc_length, atr_length=kc_length, atr_mult=kc_scalar_normal
    )
    kch_narrow = keltner_channel(
        high, low, close, ema_length=kc_length, atr_length=kc_length, atr_mult=kc_scalar_narrow
    )

    if kch_wide is None or kch_normal is None or kch_narrow is None:
        return None

    def get_l_u(df):
        cols = list(df.columns)
        return df[cols[0]], df[cols[2]]

    kcsw_l, kcsw_u = get_l_u(kch_wide)
    kcsn_l, kcsn_u = get_l_u(kch_normal)
    kcsnar_l, kcsnar_u = get_l_u(kch_narrow)

    momo = momentum(close, length=mom_length)
    if mamode.lower() == "ema":
        squeeze = calculate_ema(momo, span=mom_smooth)
    else:  # "sma"
        squeeze = calculate_sma(momo, window=mom_smooth)

    squeeze_on_wide = (bbd_l > kcsw_l) & (bbd_u < kcsw_u)
    squeeze_on_normal = (bbd_l > kcsn_l) & (bbd_u < kcsn_u)
    squeeze_on_narrow = (bbd_l > kcsnar_l) & (bbd_u < kcsnar_u)
    squeeze_off_wide = (bbd_l < kcsw_l) & (bbd_u > kcsw_u)
    no_squeeze = ~squeeze_on_wide & ~squeeze_off_wide

    _props = f"_{bb_length}_{bb_std}_{kc_length}_{kc_scalar_wide}_{kc_scalar_normal}_{kc_scalar_narrow}"
    squeeze.name = f"{prefix}SQZPRO{_props}"

    data = {
        squeeze.name: squeeze,
        f"{prefix}SQZPRO_ON_WIDE": squeeze_on_wide.astype(int),
        f"{prefix}SQZPRO_ON_NORMAL": squeeze_on_normal.astype(int),
        f"{prefix}SQZPRO_ON_NARROW": squeeze_on_narrow.astype(int),
        f"{prefix}SQZPRO_OFF": squeeze_off_wide.astype(int),
        f"{prefix}SQZPRO_NO": no_squeeze.astype(int),
    }
    df = pd.DataFrame(data)

    return finalize_dataframe(df, offset=offset, fillna=fillna)


ttm_squeeze_pro.__doc__ = """
Name:
    Squeeze Momentum PRO (SQZPRO)

Description:
    This indicator is an extended version of "TTM Squeeze" from John Carter.
            It attempts to capture the relationship between two studies:
            Bollinger Bands and Keltner's Channels.
            It finds sections of the Bollinger Bands study which fall inside
            the Keltner's Channels.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - bb_length (int): Controls the bb length calculation. Default is 20.
    - bb_std (float): Controls the bb std calculation. Default is 2.0.
    - kc_length (int): Controls the kc length calculation. Default is 20.
    - kc_scalar_wide (float): Controls the kc scalar wide calculation. Default is 2.0.
    - kc_scalar_normal (float): Controls the kc scalar normal calculation. Default is 1.5.
    - kc_scalar_narrow (float): Controls the kc scalar narrow calculation. Default is 1.0.
    - mom_length (int): Controls the mom length calculation. Default is 12.
    - mom_smooth (int): Controls the mom smooth calculation. Default is 6.
    - mamode (str): Controls the mamode calculation. Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``SQZPRO_20_2.0_20_2.0_1.5_1.0``, ``SQZPRO_ON_WIDE``, ``SQZPRO_ON_NORMAL``, ``SQZPRO_ON_NARROW``, ``SQZPRO_OFF``, ``SQZPRO_NO``.

Column meaning + practical usage:
    SQZPRO_20_2.0_20_2.0_1.5_1.0:
        Output component; interpret its level or state using the Description and Formula above.
    SQZPRO_ON_WIDE:
        Output component; interpret its level or state using the Description and Formula above.
    SQZPRO_ON_NORMAL:
        Output component; interpret its level or state using the Description and Formula above.
    SQZPRO_ON_NARROW:
        Output component; interpret its level or state using the Description and Formula above.
    SQZPRO_OFF:
        Output component; interpret its level or state using the Description and Formula above.
    SQZPRO_NO:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['SQZPRO_20_2.0_20_2.0_1.5_1.0', 'SQZPRO_ON_WIDE', 'SQZPRO_ON_NORMAL', 'SQZPRO_ON_NARROW', 'SQZPRO_OFF', 'SQZPRO_NO']
    df[columns] = bta.ttm_squeeze_pro(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.ttm_squeeze_pro(df['high'], df['low'], df['close'])
    df['custom_SQZPRO_20_2.0_20_2.0_1.5_1.0'] = result['SQZPRO_20_2.0_20_2.0_1.5_1.0']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.ttm_squeeze_pro(df['high'], df['low'], df['close']).add_prefix('ttm_squeeze_pro_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'SQZPRO_20_2.0_20_2.0_1.5_1.0']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """
    Test function for the ttm_squeeze_pro indicator.
    """
    from bamboo_ta import test_indicator
    test_indicator(globals()['ttm_squeeze_pro'])

if __name__ == "__main__":
    test()
