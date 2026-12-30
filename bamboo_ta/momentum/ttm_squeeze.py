"""Bamboo TA calculations for ttm squeeze."""

# -*- coding: utf-8 -*-
# ttm_squeeze.py (refactored)

import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def ttm_squeeze(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    bb_length: int = 20,
    bb_std: float = 2.0,
    kc_length: int = 20,
    kc_scalar: float = 1.5,
    mom_length: int = 12,
    mom_smooth: int = 6,
    use_tr: bool = True,
    mamode: str = "sma",
    use_pro: bool = False,
    detailed: bool = False,
    kc_scalar_wide: float = 2.0,
    kc_scalar_narrow: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """TTM Squeeze."""
    min_period = max(bb_length, kc_length, mom_length + mom_smooth) + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    mode = mamode.lower()

    bb_middle = close.rolling(window=bb_length).mean()
    bb_std_dev = close.rolling(window=bb_length).std()
    bb_upper = bb_middle + bb_std * bb_std_dev
    bb_lower = bb_middle - bb_std * bb_std_dev

    if use_tr:
        hl = high - low
        hc = (high - close.shift(1)).abs()
        lc = (low - close.shift(1)).abs()
        true_range = pd.concat([hl, hc, lc], axis=1).max(axis=1)

        if mode == "ema":
            kc_middle = close.ewm(span=kc_length, adjust=False).mean()
            atr = true_range.ewm(span=kc_length, adjust=False).mean()
        else:
            kc_middle = close.rolling(window=kc_length).mean()
            atr = true_range.rolling(window=kc_length).mean()

        kc_upper = kc_middle + kc_scalar * atr
        kc_lower = kc_middle - kc_scalar * atr

        if use_pro:
            kc_upper_wide = kc_middle + kc_scalar_wide * atr
            kc_lower_wide = kc_middle - kc_scalar_wide * atr
            kc_upper_narrow = kc_middle + kc_scalar_narrow * atr
            kc_lower_narrow = kc_middle - kc_scalar_narrow * atr
    else:
        range_ = high - low
        if mode == "ema":
            kc_middle = close.ewm(span=kc_length, adjust=False).mean()
            avg_range = range_.ewm(span=kc_length, adjust=False).mean()
        else:
            kc_middle = close.rolling(window=kc_length).mean()
            avg_range = range_.rolling(window=kc_length).mean()

        kc_upper = kc_middle + kc_scalar * avg_range
        kc_lower = kc_middle - kc_scalar * avg_range

        if use_pro:
            kc_upper_wide = kc_middle + kc_scalar_wide * avg_range
            kc_lower_wide = kc_middle - kc_scalar_wide * avg_range
            kc_upper_narrow = kc_middle + kc_scalar_narrow * avg_range
            kc_lower_narrow = kc_middle - kc_scalar_narrow * avg_range

    momentum = close.diff(mom_length)
    if mode == "ema":
        squeeze = momentum.ewm(span=mom_smooth, adjust=False).mean()
    else:
        squeeze = momentum.rolling(window=mom_smooth).mean()

    columns: dict[str, pd.Series] = {"squeeze": squeeze}

    if use_pro:
        squeeze_on_wide = (bb_lower > kc_lower_wide) & (bb_upper < kc_upper_wide)
        squeeze_on_normal = (bb_lower > kc_lower) & (bb_upper < kc_upper)
        squeeze_on_narrow = (bb_lower > kc_lower_narrow) & (bb_upper < kc_upper_narrow)
        squeeze_off = (bb_lower < kc_lower_wide) & (bb_upper > kc_upper_wide)
        no_squeeze = ~squeeze_on_wide & ~squeeze_off

        columns.update(
            {
                "squeeze_on_wide": squeeze_on_wide.astype(int),
                "squeeze_on_normal": squeeze_on_normal.astype(int),
                "squeeze_on_narrow": squeeze_on_narrow.astype(int),
                "squeeze_off": squeeze_off.astype(int),
                "no_squeeze": no_squeeze.astype(int),
            }
        )
    else:
        squeeze_on = (bb_lower > kc_lower) & (bb_upper < kc_upper)
        squeeze_off = (bb_lower < kc_lower) & (bb_upper > kc_upper)
        no_squeeze = ~squeeze_on & ~squeeze_off

        columns.update(
            {
                "squeeze_on": squeeze_on.astype(int),
                "squeeze_off": squeeze_off.astype(int),
                "no_squeeze": no_squeeze.astype(int),
            }
        )

    if detailed:
        squeeze_inc = squeeze.copy()
        squeeze_dec = squeeze.copy()

        for i in range(1, len(squeeze)):
            if squeeze.iloc[i] > squeeze.iloc[i - 1]:
                squeeze_dec.iloc[i] = np.nan
            elif squeeze.iloc[i] < squeeze.iloc[i - 1]:
                squeeze_inc.iloc[i] = np.nan
            else:
                squeeze_inc.iloc[i] = np.nan
                squeeze_dec.iloc[i] = np.nan

        pos_squeeze = squeeze.where(squeeze >= 0)
        neg_squeeze = squeeze.where(squeeze < 0)

        pos_inc = pos_squeeze.copy()
        pos_dec = pos_squeeze.copy()

        for i in range(1, len(pos_squeeze)):
            prev = pos_squeeze.iloc[i - 1]
            curr = pos_squeeze.iloc[i]
            if pd.notna(curr):
                if pd.isna(prev) or curr > prev:
                    pos_dec.iloc[i] = np.nan
                else:
                    pos_inc.iloc[i] = np.nan

        neg_inc = neg_squeeze.copy()
        neg_dec = neg_squeeze.copy()

        for i in range(1, len(neg_squeeze)):
            prev = neg_squeeze.iloc[i - 1]
            curr = neg_squeeze.iloc[i]
            if pd.notna(curr):
                if pd.isna(prev) or curr < prev:
                    neg_inc.iloc[i] = np.nan
                else:
                    neg_dec.iloc[i] = np.nan

        columns.update(
            {
                "squeeze_inc": squeeze_inc,
                "squeeze_dec": squeeze_dec,
                "pos_inc": pos_inc,
                "pos_dec": pos_dec,
                "neg_inc": neg_inc,
                "neg_dec": neg_dec,
            }
        )

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


ttm_squeeze.__doc__ = """
Name:
    TTM Squeeze

Description:
    Carter's TTM Squeeze compares Bollinger Bands and Keltner Channels to flag
        low-volatility periods and the subsequent expansion, optionally exposing
        Pro-level squeeze tiers plus detailed momentum breakdowns.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.ttm_squeeze. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(bb_length, kc_length, mom_length + mom_smooth) + 1
    mode = mamode.lower()
    bb_middle = close.rolling(window=bb_length).mean()
    bb_std_dev = close.rolling(window=bb_length).std()
    bb_upper = bb_middle + bb_std * bb_std_dev
    bb_lower = bb_middle - bb_std * bb_std_dev
    hl = high - low
    hc = (high - close.shift(1)).abs()

Availability:
    Leading missing rows on the default reference input: 17
    (squeeze); 0 (squeeze_on, squeeze_off, no_squeeze).

Interpretation:
    Read squeeze alongside squeeze_on on the same row. The individual fields are described
    below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - bb_length (int): Bollinger window in bars. Default is 20.
    - bb_std (float): Used in bb_std * bb_std_dev. Default is 2.0.
    - kc_length (int): KC window in bars. Default is 20.
    - kc_scalar (float): Used in kc_scalar * atr. Default is 1.5.
    - mom_length (int): MOM window in bars. Default is 12.
    - mom_smooth (int): Used in mom_length + mom_smooth. Default is 6.
    - use_tr (bool): Enable the use tr option when true. Default is True.
    - mamode (str): Moving average method used for smoothing. Default is 'sma'.
    - use_pro (bool): Enable the use pro option when true. Default is False.
    - detailed (bool): Enable the detailed option when true. Default is False.
    - kc_scalar_wide (float): Used in kc_scalar_wide * atr. Default is 2.0.
    - kc_scalar_narrow (float): Used in kc_scalar_narrow * atr. Default is 1.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``squeeze``, ``squeeze_on``, ``squeeze_off``, ``no_squeeze``.

Column meaning + practical usage:
    squeeze:
        squeeze (TTM Squeeze). Access this field with result['squeeze'].
    squeeze_on:
        One when (bb_lower > kc_lower) & (bb_upper < kc_upper), otherwise zero.
    squeeze_off:
        Calculation in local variables: squeeze_off.astype(int)
    no_squeeze:
        Calculation in local variables: no_squeeze.astype(int)

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['squeeze', 'squeeze_on', 'squeeze_off', 'no_squeeze']
    df[columns] = bta.ttm_squeeze(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.ttm_squeeze(df['high'], df['low'], df['close'])
    df['custom_squeeze'] = result['squeeze']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.ttm_squeeze(df['high'], df['low'], df['close']).add_prefix('ttm_squeeze_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'squeeze']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.ttm_squeeze()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ttm_squeeze", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for ttm_squeeze."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["ttm_squeeze"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
