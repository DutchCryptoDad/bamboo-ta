"""Bamboo TA calculations for gk trend ribbon spring and prepare hud."""

# -*- coding: utf-8 -*-
# gk_trend_ribbon_spring_and_prepare_hud.py

import math
import numpy as np
import pandas as pd

from bamboo_ta.utils import calculate_rma, finalize_dataframe, get_offset, verify_series


def _fmt(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def gk_trend_ribbon_spring_and_prepare_hud(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 200,
    multiplier: float = 2.0,
    atr_length: int = 21,
    confirm_bars: int = 2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """GK Trend Ribbon SWING + PREPARE HUD."""
    length = max(int(length), 1)
    atr_length = max(int(atr_length), 1)
    confirm_bars = min(max(int(confirm_bars), 1), 3)
    multiplier = float(multiplier)
    offset = get_offset(offset)

    min_period = max(length, atr_length, confirm_bars) + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)

    if high is None or low is None or close is None:
        return None

    lag = max(int(math.floor((length - 1) / 2)), 0)
    zl_input = close if lag == 0 else close + (close - close.shift(lag))
    zl = zl_input.ewm(span=length, adjust=False).mean()

    prev_close = close.shift(1)
    tr = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr = calculate_rma(tr, atr_length)

    up = zl + (atr * multiplier)
    dn = zl - (atr * multiplier)

    conf_shift = confirm_bars - 1
    bull = (
        (close > up)
        & (close.shift(1) > up.shift(1))
        & (close.shift(conf_shift) > up.shift(conf_shift))
        & (zl > zl.shift(1))
    )
    bear = (
        (close < dn)
        & (close.shift(1) < dn.shift(1))
        & (close.shift(conf_shift) < dn.shift(conf_shift))
        & (zl < zl.shift(1))
    )

    trend = np.zeros(len(close), dtype=float)
    cur = 0.0
    for i in range(len(close)):
        if bool(bull.iat[i]):
            cur = 1.0
        elif bool(bear.iat[i]):
            cur = -1.0
        trend[i] = cur
    trend_s = pd.Series(trend, index=close.index, dtype=float)

    flip = (trend_s != trend_s.shift(1)) & (trend_s != 0)

    # Pine PREPARE is realtime-only (!barstate.isconfirmed). In pandas/backtest
    # we expose deterministic equivalents based on current bar conditions.
    prepare_buy = bull & (trend_s.shift(1) != 1)
    prepare_sell = bear & (trend_s.shift(1) != -1)
    # ``fill_value`` preserves the boolean dtype on pandas 2 and 3.  Using
    # ``shift().fillna(False)`` created an object-dtype intermediate on older
    # pandas versions.
    previous_prepare_buy = prepare_buy.shift(1, fill_value=False)
    previous_prepare_sell = prepare_sell.shift(1, fill_value=False)
    warn_buy = prepare_buy & ~previous_prepare_buy
    warn_sell = prepare_sell & ~previous_prepare_sell

    bull_mode = trend_s == 1
    bear_mode = trend_s == -1
    msg = pd.Series(
        np.where(
            warn_buy,
            "PREPARE GK BUY",
            np.where(
                warn_sell,
                "PREPARE GK SELL",
                np.where(
                    bull_mode, "BULLISH MODE", np.where(bear_mode, "BEARISH MODE", "NEUTRAL / WAIT")
                ),
            ),
        ),
        index=close.index,
        dtype=object,
    )

    suffix = f"{length}_{_fmt(multiplier)}_{atr_length}_{confirm_bars}"
    result = pd.DataFrame(
        {
            f"gk_up_{suffix}": up,
            f"gk_dn_{suffix}": dn,
            f"gk_zl_{suffix}": zl,
            f"gk_trend_{suffix}": trend_s,
            f"gk_bull_{suffix}": bull.astype(int),
            f"gk_bear_{suffix}": bear.astype(int),
            f"gk_flip_{suffix}": flip.astype(int),
            f"gk_prepare_buy_{suffix}": prepare_buy.astype(int),
            f"gk_prepare_sell_{suffix}": prepare_sell.astype(int),
            f"gk_warn_buy_{suffix}": warn_buy.astype(int),
            f"gk_warn_sell_{suffix}": warn_sell.astype(int),
            f"gk_hud_msg_{suffix}": msg,
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    string_columns = [
        col for col in result.columns if col.endswith(f"gk_hud_msg_{suffix}") or "hud_msg" in col
    ]
    return finalize_dataframe(result, offset=offset, fillna=fillna, string_columns=string_columns)


gk_trend_ribbon_spring_and_prepare_hud.__doc__ = """
Name:
    GK Trend Ribbon SWING + PREPARE HUD

Description:
    Pine Script conversion of "GK Trend Ribbon SWING + PREPARE HUD".
        The indicator builds a zero-lag EMA ribbon center, ATR envelopes, and a
        confirmed swing trend state, with prepare/warn signals and HUD message state.

        Key Features:
        - Zero-lag EMA center line using lag compensation
        - ATR envelope bands (upper/lower)
        - Confirmed bullish/bearish swing conditions
        - Persistent trend state and flip detection
        - Prepare and warning signals, plus HUD message text

        Based on TradingView script:
        "GK Trend Ribbon SWING + PREPARE HUD"

Sources:
    Bamboo TA implementation in bamboo_ta.trend.gk_trend_ribbon_spring_and_prepare_hud. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    atr_length = max(int(atr_length), 1)
    confirm_bars = min(max(int(confirm_bars), 1), 3)
    multiplier = float(multiplier)
    min_period = max(length, atr_length, confirm_bars) + 1
    lag = max(int(math.floor((length - 1) / 2)), 0)
    zl_input = close if lag == 0 else close + (close - close.shift(lag))
    zl = zl_input.ewm(span=length, adjust=False).mean()
    prev_close = close.shift(1)

Availability:
    Leading missing rows on the default reference input: 99
    (gk_up_200_2_21_2, gk_dn_200_2_21_2, gk_zl_200_2_21_2); 0 (gk_trend_200_2_21_2,
    gk_bull_200_2_21_2, gk_bear_200_2_21_2, gk_flip_200_2_21_2, gk_prepare_buy_200_2_21_2,
    gk_prepare_sell_200_2_21_2, gk_warn_buy_200_2_21_2, gk_warn_sell_200_2_21_2,
    gk_hud_msg_200_2_21_2).

Interpretation:
    Read gk_up_200_2_21_2 alongside gk_dn_200_2_21_2 on the same row. The individual fields
    are described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 200.
    - multiplier (float): Scale factor for the calculated distance. Default is 2.0.
    - atr_length (int): Window for average true range in bars. Default is 21.
    - confirm_bars (int): Used in confirm_bars - 1. Default is 2.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``gk_up_200_2_21_2``, ``gk_dn_200_2_21_2``, ``gk_zl_200_2_21_2``, ``gk_trend_200_2_21_2``, ``gk_bull_200_2_21_2``, ``gk_bear_200_2_21_2``, ``gk_flip_200_2_21_2``, ``gk_prepare_buy_200_2_21_2``, ``gk_prepare_sell_200_2_21_2``, ``gk_warn_buy_200_2_21_2``, ``gk_warn_sell_200_2_21_2``, ``gk_hud_msg_200_2_21_2``.

Column meaning + practical usage:
    gk_up_200_2_21_2:
        gk up (GK Trend Ribbon SWING + PREPARE HUD). Access this field with
        result['gk_up_200_2_21_2'].
    gk_dn_200_2_21_2:
        gk dn (GK Trend Ribbon SWING + PREPARE HUD). Access this field with
        result['gk_dn_200_2_21_2'].
    gk_zl_200_2_21_2:
        gk zl (GK Trend Ribbon SWING + PREPARE HUD). Access this field with
        result['gk_zl_200_2_21_2'].
    gk_trend_200_2_21_2:
        gk trend (GK Trend Ribbon SWING + PREPARE HUD). Access this field with
        result['gk_trend_200_2_21_2'].
    gk_bull_200_2_21_2:
        gk bull (GK Trend Ribbon SWING + PREPARE HUD). Access this field with
        result['gk_bull_200_2_21_2'].
    gk_bear_200_2_21_2:
        gk bear (GK Trend Ribbon SWING + PREPARE HUD). Access this field with
        result['gk_bear_200_2_21_2'].
    gk_flip_200_2_21_2:
        gk flip (GK Trend Ribbon SWING + PREPARE HUD). Access this field with
        result['gk_flip_200_2_21_2'].
    gk_prepare_buy_200_2_21_2:
        gk prepare buy (GK Trend Ribbon SWING + PREPARE HUD). Access this field with
        result['gk_prepare_buy_200_2_21_2'].
    gk_prepare_sell_200_2_21_2:
        gk prepare sell (GK Trend Ribbon SWING + PREPARE HUD). Access this field with
        result['gk_prepare_sell_200_2_21_2'].
    gk_warn_buy_200_2_21_2:
        gk warn buy (GK Trend Ribbon SWING + PREPARE HUD). Access this field with
        result['gk_warn_buy_200_2_21_2'].
    gk_warn_sell_200_2_21_2:
        gk warn sell (GK Trend Ribbon SWING + PREPARE HUD). Access this field with
        result['gk_warn_sell_200_2_21_2'].
    gk_hud_msg_200_2_21_2:
        gk hud msg (GK Trend Ribbon SWING + PREPARE HUD). Access this field with
        result['gk_hud_msg_200_2_21_2'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['gk_up_200_2_21_2', 'gk_dn_200_2_21_2', 'gk_zl_200_2_21_2', 'gk_trend_200_2_21_2', 'gk_bull_200_2_21_2', 'gk_bear_200_2_21_2', 'gk_flip_200_2_21_2', 'gk_prepare_buy_200_2_21_2', 'gk_prepare_sell_200_2_21_2', 'gk_warn_buy_200_2_21_2', 'gk_warn_sell_200_2_21_2', 'gk_hud_msg_200_2_21_2']
    df[columns] = bta.gk_trend_ribbon_spring_and_prepare_hud(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.gk_trend_ribbon_spring_and_prepare_hud(df['high'], df['low'], df['close'])
    df['custom_gk_up_200_2_21_2'] = result['gk_up_200_2_21_2']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.gk_trend_ribbon_spring_and_prepare_hud(df['high'], df['low'], df['close']).add_prefix('gk_trend_ribbon_spring_and_prepare_hud_')
    df = df.join(result)

    # Practical usage: inspect the distribution of gk_hud_msg_200_2_21_2 states
    state_counts = df['gk_hud_msg_200_2_21_2'].value_counts(dropna=False)

    # Method 4: Call through the pandas accessor
    result = df.bta.gk_trend_ribbon_spring_and_prepare_hud()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("gk_trend_ribbon_spring_and_prepare_hud", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["gk_trend_ribbon_spring_and_prepare_hud"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
