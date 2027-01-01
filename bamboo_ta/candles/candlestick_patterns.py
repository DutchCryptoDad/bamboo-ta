"""Comprehensive candlestick pattern detection (Series-first API)."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def safe_divide(a, b, default=0.0):
    """Safely divide two array-like objects, returning default where b is zero."""
    a_arr = np.asarray(a, dtype=float)
    b_arr = np.asarray(b, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        result = np.true_divide(a_arr, b_arr)
    result = np.where(b_arr == 0, default, result)
    return result


def candlestick_patterns(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series | None = None,
    *,
    include_indicators: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Detect candlestick types and multi-candle patterns."""

    min_length = 6
    open_ = verify_series(open_, min_length)
    high = verify_series(high, min_length)
    low = verify_series(low, min_length)
    close = verify_series(close, min_length)

    if any(series is None for series in (open_, high, low, close)):
        return None

    offset = get_offset(offset)

    frame = pd.DataFrame(
        {
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
        }
    )

    if volume is not None:
        frame.loc[:, "volume"] = verify_series(volume, min_length)
    else:
        frame.loc[:, "volume"] = np.nan

    frame.loc[:, "body_size"] = (frame["close"] - frame["open"]).abs()
    frame.loc[:, "total_range"] = frame["high"] - frame["low"]
    frame.loc[:, "total_range"] = frame["total_range"].replace(0, np.nan)
    frame.loc[:, "lower_shadow"] = frame[["open", "close"]].min(axis=1) - frame["low"]
    frame.loc[:, "upper_shadow"] = frame["high"] - frame[["open", "close"]].max(axis=1)
    frame.loc[:, "body_percent"] = frame["body_size"] / frame["total_range"]
    frame.loc[:, "upper_shadow_percent"] = frame["upper_shadow"] / frame["total_range"]
    frame.loc[:, "lower_shadow_percent"] = frame["lower_shadow"] / frame["total_range"]
    frame.loc[:, "is_bullish"] = frame["close"] > frame["open"]
    frame.loc[:, "is_bearish"] = frame["close"] < frame["open"]

    shifts = {"prev": 1, "prev2": 2, "prev3": 3, "prev4": 4, "prev5": 5}
    for label, periods in shifts.items():
        frame.loc[:, f"{label}_open"] = frame["open"].shift(periods)
        frame.loc[:, f"{label}_high"] = frame["high"].shift(periods)
        frame.loc[:, f"{label}_low"] = frame["low"].shift(periods)
        frame.loc[:, f"{label}_close"] = frame["close"].shift(periods)
        frame.loc[:, f"{label}_is_bullish"] = frame["is_bullish"].shift(periods)
        frame.loc[:, f"{label}_is_bearish"] = frame["is_bearish"].shift(periods)
        frame.loc[:, f"{label}_body_size"] = frame["body_size"].shift(periods)
        frame.loc[:, f"{label}_body_percent"] = frame["body_percent"].shift(periods)
        frame.loc[:, f"{label}_upper_shadow_percent"] = frame["upper_shadow_percent"].shift(periods)
        frame.loc[:, f"{label}_lower_shadow_percent"] = frame["lower_shadow_percent"].shift(periods)

    candle_type = pd.Series("", index=frame.index)
    candle_pattern = pd.Series("", index=frame.index)

    def flag(name: str, series: pd.Series) -> pd.Series:
        frame.loc[:, name] = series.fillna(False)
        return frame[name]

    # Single-candle classifications
    doji = flag("doji_condition", frame["body_percent"] < 0.1)
    long_legged_doji = flag(
        "long_legged_doji_condition",
        doji & (frame["upper_shadow_percent"] > 0.3) & (frame["lower_shadow_percent"] > 0.3),
    )
    dragonfly_doji = flag(
        "dragonfly_doji_condition",
        doji & (frame["lower_shadow_percent"] > 0.6) & (frame["upper_shadow_percent"] < 0.1),
    )
    gravestone_doji = flag(
        "gravestone_doji_condition",
        doji & (frame["upper_shadow_percent"] > 0.6) & (frame["lower_shadow_percent"] < 0.1),
    )
    four_price_doji = flag(
        "four_price_doji_condition",
        (frame["total_range"] / frame["close"] < 0.0005)
        & (frame["body_size"] / frame["close"] < 0.0001),
    )
    bullish_marubozu = flag(
        "bullish_marubozu_condition",
        frame["is_bullish"]
        & (frame["body_percent"] > 0.9)
        & (frame["lower_shadow_percent"] < 0.05)
        & (frame["upper_shadow_percent"] < 0.05),
    )
    bearish_marubozu = flag(
        "bearish_marubozu_condition",
        frame["is_bearish"]
        & (frame["body_percent"] > 0.9)
        & (frame["lower_shadow_percent"] < 0.05)
        & (frame["upper_shadow_percent"] < 0.05),
    )
    spinning_top = flag(
        "spinning_top_condition",
        (frame["body_percent"] < 0.3)
        & (frame["lower_shadow_percent"] > 0.2)
        & (frame["upper_shadow_percent"] > 0.2),
    )
    hammer = flag(
        "hammer_condition",
        frame["is_bullish"]
        & (frame["body_percent"] < 0.3)
        & (frame["lower_shadow_percent"] > 0.6)
        & (frame["upper_shadow_percent"] < 0.1),
    )
    inverted_hammer = flag(
        "inverted_hammer_condition",
        frame["is_bullish"]
        & (frame["body_percent"] < 0.3)
        & (frame["upper_shadow_percent"] > 0.6)
        & (frame["lower_shadow_percent"] < 0.1),
    )
    hanging_man = flag(
        "hanging_man_condition",
        frame["is_bearish"]
        & (frame["body_percent"] < 0.3)
        & (frame["lower_shadow_percent"] > 0.6)
        & (frame["upper_shadow_percent"] < 0.1),
    )
    shooting_star = flag(
        "shooting_star_condition",
        frame["is_bearish"]
        & (frame["body_percent"] < 0.3)
        & (frame["upper_shadow_percent"] > 0.6)
        & (frame["lower_shadow_percent"] < 0.1),
    )
    bullish_belt_hold = flag(
        "bullish_belt_hold_condition",
        frame["is_bullish"]
        & (frame["body_percent"] > 0.7)
        & (frame["lower_shadow_percent"] < 0.05),
    )
    bearish_belt_hold = flag(
        "bearish_belt_hold_condition",
        frame["is_bearish"]
        & (frame["body_percent"] > 0.7)
        & (frame["upper_shadow_percent"] < 0.05),
    )
    high_wave = flag(
        "high_wave_condition",
        (frame["body_percent"] < 0.2)
        & (frame["upper_shadow_percent"] > 0.4)
        & (frame["lower_shadow_percent"] > 0.4),
    )

    # Two-candle patterns
    bullish_engulfing = flag(
        "bullish_engulfing_condition",
        frame["is_bullish"]
        & frame["prev_is_bearish"]
        & (frame["open"] < frame["prev_close"])
        & (frame["close"] > frame["prev_open"]),
    )
    bearish_engulfing = flag(
        "bearish_engulfing_condition",
        frame["is_bearish"]
        & frame["prev_is_bullish"]
        & (frame["open"] > frame["prev_close"])
        & (frame["close"] < frame["prev_open"]),
    )
    piercing_line = flag(
        "piercing_line_condition",
        frame["is_bullish"]
        & frame["prev_is_bearish"]
        & (frame["open"] < frame["prev_low"])
        & (frame["close"] > (frame["prev_open"] + frame["prev_close"]) / 2)
        & (frame["close"] < frame["prev_open"]),
    )
    dark_cloud_cover = flag(
        "dark_cloud_cover_condition",
        frame["is_bearish"]
        & frame["prev_is_bullish"]
        & (frame["open"] > frame["prev_high"])
        & (frame["close"] < (frame["prev_open"] + frame["prev_close"]) / 2)
        & (frame["close"] > frame["prev_open"]),
    )
    bullish_harami = flag(
        "bullish_harami_condition",
        frame["is_bullish"]
        & frame["prev_is_bearish"]
        & (frame["open"] > frame["prev_close"])
        & (frame["close"] < frame["prev_open"])
        & (frame["body_size"] < frame["prev_body_size"] * 0.6),
    )
    bearish_harami = flag(
        "bearish_harami_condition",
        frame["is_bearish"]
        & frame["prev_is_bullish"]
        & (frame["open"] < frame["prev_close"])
        & (frame["close"] > frame["prev_open"])
        & (frame["body_size"] < frame["prev_body_size"] * 0.6),
    )
    bullish_harami_cross = flag("bullish_harami_cross_condition", bullish_harami & doji)
    bearish_harami_cross = flag("bearish_harami_cross_condition", bearish_harami & doji)
    tweezer_tops = flag(
        "tweezer_tops_condition",
        frame["is_bearish"]
        & frame["prev_is_bullish"]
        & (safe_divide((frame["high"] - frame["prev_high"]).abs(), frame["high"]) < 0.001),
    )
    tweezer_bottoms = flag(
        "tweezer_bottoms_condition",
        frame["is_bullish"]
        & frame["prev_is_bearish"]
        & (safe_divide((frame["low"] - frame["prev_low"]).abs(), frame["low"]) < 0.001),
    )
    up_gap_white = flag(
        "up_gap_side_by_side_white_lines_condition",
        frame["is_bullish"]
        & frame["prev_is_bullish"]
        & (frame["low"] > frame["prev_high"])
        & (
            safe_divide((frame["body_size"] - frame["prev_body_size"]).abs(), frame["body_size"])
            < 0.1
        ),
    )
    down_gap_white = flag(
        "down_gap_side_by_side_white_lines_condition",
        frame["is_bearish"]
        & frame["prev_is_bearish"]
        & (frame["high"] < frame["prev_low"])
        & (
            safe_divide((frame["body_size"] - frame["prev_body_size"]).abs(), frame["body_size"])
            < 0.1
        ),
    )

    # Three-candle patterns
    morning_star = flag(
        "morning_star_condition",
        frame["is_bullish"]
        & frame["prev2_is_bearish"]
        & (frame["prev_body_percent"] < 0.3)
        & (frame["prev_high"] < frame["prev2_low"])
        & (frame["close"] > (frame["prev2_open"] + frame["prev2_close"]) / 2),
    )
    evening_star = flag(
        "evening_star_condition",
        frame["is_bearish"]
        & frame["prev2_is_bullish"]
        & (frame["prev_body_percent"] < 0.3)
        & (frame["prev_low"] > frame["prev2_high"])
        & (frame["close"] < (frame["prev2_open"] + frame["prev2_close"]) / 2),
    )
    three_white_soldiers = flag(
        "three_white_soldiers_condition",
        frame["is_bullish"]
        & frame["prev_is_bullish"]
        & frame["prev2_is_bullish"]
        & (frame["open"] > frame["prev_open"])
        & (frame["prev_open"] > frame["prev2_open"])
        & (frame["close"] > frame["prev_close"])
        & (frame["prev_close"] > frame["prev2_close"])
        & (frame["body_percent"] > 0.6)
        & (frame["prev_body_percent"] > 0.6)
        & (frame["prev2_body_percent"] > 0.6),
    )
    three_black_crows = flag(
        "three_black_crows_condition",
        frame["is_bearish"]
        & frame["prev_is_bearish"]
        & frame["prev2_is_bearish"]
        & (frame["open"] < frame["prev_open"])
        & (frame["prev_open"] < frame["prev2_open"])
        & (frame["close"] < frame["prev_close"])
        & (frame["prev_close"] < frame["prev2_close"])
        & (frame["body_percent"] > 0.6)
        & (frame["prev_body_percent"] > 0.6)
        & (frame["prev2_body_percent"] > 0.6),
    )
    rising_three = flag(
        "rising_three_methods_condition",
        frame["is_bullish"]
        & frame["prev4_is_bullish"]
        & frame["prev_is_bearish"]
        & frame["prev2_is_bearish"]
        & frame["prev3_is_bearish"]
        & (frame["prev4_body_size"] > frame["prev3_body_size"])
        & (frame["prev4_body_size"] > frame["prev2_body_size"])
        & (frame["prev4_body_size"] > frame["prev_body_size"])
        & (frame["prev_high"] < frame["prev4_high"])
        & (frame["prev2_high"] < frame["prev4_high"])
        & (frame["prev3_high"] < frame["prev4_high"])
        & (frame["prev_low"] > frame["prev4_low"])
        & (frame["prev2_low"] > frame["prev4_low"])
        & (frame["prev3_low"] > frame["prev4_low"])
        & (frame["close"] > frame["prev4_high"]),
    )
    falling_three = flag(
        "falling_three_methods_condition",
        frame["is_bearish"]
        & frame["prev4_is_bearish"]
        & frame["prev_is_bullish"]
        & frame["prev2_is_bullish"]
        & frame["prev3_is_bullish"]
        & (frame["prev4_body_size"] > frame["prev3_body_size"])
        & (frame["prev4_body_size"] > frame["prev2_body_size"])
        & (frame["prev4_body_size"] > frame["prev_body_size"])
        & (frame["prev_high"] < frame["prev4_high"])
        & (frame["prev2_high"] < frame["prev4_high"])
        & (frame["prev3_high"] < frame["prev4_high"])
        & (frame["prev_low"] > frame["prev4_low"])
        & (frame["prev2_low"] > frame["prev4_low"])
        & (frame["prev3_low"] > frame["prev4_low"])
        & (frame["close"] < frame["prev4_low"]),
    )
    thrusting_pattern = flag(
        "thrusting_pattern_condition",
        frame["is_bullish"]
        & frame["prev_is_bearish"]
        & (frame["close"] > frame["prev_low"])
        & (frame["close"] < (frame["prev_open"] + frame["prev_close"]) / 2)
        & (frame["close"] > ((frame["prev_open"] + frame["prev_close"]) / 2) * 0.9),
    )

    # Apply low-priority labels first so that the original first match wins.
    type_order = [
        ("four_price_doji", four_price_doji),
        ("dragonfly_doji", dragonfly_doji),
        ("gravestone_doji", gravestone_doji),
        ("long_legged_doji", long_legged_doji),
        ("doji", doji),
        ("hammer", hammer),
        ("inverted_hammer", inverted_hammer),
        ("hanging_man", hanging_man),
        ("shooting_star", shooting_star),
        ("bullish_belt_hold", bullish_belt_hold),
        ("bearish_belt_hold", bearish_belt_hold),
        ("bullish_marubozu", bullish_marubozu),
        ("bearish_marubozu", bearish_marubozu),
        ("high_wave", high_wave),
        ("bullish_spinning_top", spinning_top & frame["is_bullish"]),
        ("bearish_spinning_top", spinning_top),
        ("bullish", frame["is_bullish"]),
        ("bearish", frame["is_bearish"]),
    ]
    pattern_order = [
        ("morning_star", morning_star),
        ("evening_star", evening_star),
        ("three_white_soldiers", three_white_soldiers),
        ("three_black_crows", three_black_crows),
        ("rising_three_methods", rising_three),
        ("falling_three_methods", falling_three),
        ("bullish_engulfing", bullish_engulfing),
        ("bearish_engulfing", bearish_engulfing),
        ("bullish_harami_cross", bullish_harami_cross),
        ("bearish_harami_cross", bearish_harami_cross),
        ("bullish_harami", bullish_harami),
        ("bearish_harami", bearish_harami),
        ("piercing_line", piercing_line),
        ("dark_cloud_cover", dark_cloud_cover),
        ("tweezer_tops", tweezer_tops),
        ("tweezer_bottoms", tweezer_bottoms),
        ("up_gap_side_by_side_white_lines", up_gap_white),
        ("down_gap_side_by_side_white_lines", down_gap_white),
        ("thrusting_pattern", thrusting_pattern),
    ]

    for name, condition in reversed(type_order):
        candle_type.loc[condition] = name
    for name, condition in reversed(pattern_order):
        candle_pattern.loc[condition] = name

    result = pd.DataFrame(
        {
            "type": candle_type,
            "pattern": candle_pattern,
        },
        index=frame.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    if include_indicators:
        warnings.warn("include_indicators has no effect in the refactored API.")

    return finalize_dataframe(
        result,
        offset=offset,
        fillna=fillna,
        string_columns=list(result.columns),
    )


candlestick_patterns.__doc__ = """
Name:
    Candlestick Patterns

Description:
    Detects candlestick candle types and multi-candle continuation / reversal
    patterns from raw OHLC data.  Each bar receives:
    - A ``type`` label (e.g. "Bullish Marubozu", "Doji", "Hammer", …)
    - A ``pattern`` label when a multi-bar pattern completes on that bar
      (e.g. "Bullish Engulfing", "Evening Star", …); empty string otherwise.

    Key Features:
    - Single-bar candle classification (type column)
    - Multi-bar pattern detection (pattern column)
    - Optional prefix to namespace column names
    - Optional offset (shifts result forward/backward N periods)

More info:
    https://www.investopedia.com/articles/active-trading/092315/
    5-most-powerful-candlestick-patterns.asp

Sources:
    Bamboo TA implementation in bamboo_ta.candles.candlestick_patterns. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    frame.loc[:, 'body_size'] = (frame['close'] - frame['open']).abs()
    frame.loc[:, 'total_range'] = frame['high'] - frame['low']
    frame.loc[:, 'total_range'] = frame['total_range'].replace(0, np.nan)
    frame.loc[:, 'lower_shadow'] = frame[['open', 'close']].min(axis=1) - frame['low']
    frame.loc[:, 'upper_shadow'] = frame['high'] - frame[['open', 'close']].max(axis=1)
    frame.loc[:, 'body_percent'] = frame['body_size'] / frame['total_range']
    frame.loc[:, 'upper_shadow_percent'] = frame['upper_shadow'] / frame['total_range']
    frame.loc[:, 'lower_shadow_percent'] = frame['lower_shadow'] / frame['total_range']

Availability:
    Leading missing rows on the default reference input: 0
    (type, pattern).

Interpretation:
    Read type alongside pattern on the same row. The individual fields are described below.

Parameters:
    - open_ (pd.Series): Open prices.
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - close (pd.Series): Close prices.
    - volume (pd.Series | None): Volume series (reserved for future use).
      Default is None.
    - include_indicators (bool): Deprecated / no effect. Default is False.
    - offset (int): How many periods to offset the result. Default is 0.
    - fillna (bool | float | str | None): Value to fill NaN. Default is None.
    - prefix (str): String prepended to column names (e.g. "cs" →
      "cs_type", "cs_pattern"). Default is "".

Returns:
    pd.DataFrame with columns:
        - type    : str — single-bar candle type label for every row.
        - pattern : str — multi-bar pattern label where detected, empty
          string elsewhere.
    When prefix is set the columns are named ``{prefix}_type`` and
    ``{prefix}_pattern``.

Column meaning + practical usage:
    type:
        Every bar is labelled with its candle shape.  Common values include
        "Bullish Marubozu", "Bearish Marubozu", "Doji", "Hammer",
        "Shooting Star", "Spinning Top", "Normal Candle", etc.
        Use to filter for high-quality momentum candles (Marubozu) or
        indecision candles (Doji / Spinning Top).
    pattern:
        Only populated when a multi-bar reversal or continuation pattern
        completes.  Common values include "Bullish Engulfing",
        "Bearish Engulfing", "Morning Star", "Evening Star", "Three White
        Soldiers", "Three Black Crows", "Dark Cloud Cover", etc.
        Treat a non-empty pattern string as a signal trigger; filter by
        pattern text to target specific setups.

Examples:
    # -----------------------------------------------------------------------
    # Setup — load OHLCV data
    # -----------------------------------------------------------------------
    import bamboo_ta as bta
    import numpy as np
    import pandas as pd

    # Self-contained sample OHLC data; replace it with your market data.
    index = pd.date_range('2025-01-01', periods=120, freq='D')
    close = pd.Series(100 + np.linspace(0, 12, 120) + np.sin(np.arange(120)), index=index)
    df = pd.DataFrame({
        'open': close.shift(1).fillna(close.iloc[0]),
        'high': close + 1.0,
        'low': close - 1.0,
        'close': close,
        'volume': 1_000.0,
    })

    # -----------------------------------------------------------------------
    # Method 1 — Direct multi-column assignment to df
    # -----------------------------------------------------------------------
    # Call bta.candlestick_patterns() and assign both output columns at once.
    # The function is called with four positional Series arguments.
    df[['type', 'pattern']] = bta.candlestick_patterns(
        df['open'], df['high'], df['low'], df['close']
    )
    # df['type']    — every bar now has a candle-type label (str)
    # df['pattern'] — bars where a multi-bar pattern completes have a name;
    #                 all other bars contain an empty string ""

    # -----------------------------------------------------------------------
    # Method 2 — Capture result in a variable, then inspect and assign
    # -----------------------------------------------------------------------
    # Useful when you want to examine the output before attaching it to df.
    cp = bta.candlestick_patterns(df['open'], df['high'], df['low'], df['close'])

    # cp is a pd.DataFrame — inspect it:
    print(cp.dtypes)          # type: object, pattern: object
    print(cp.tail(5))         # preview the last 5 rows
    print(cp['type'].value_counts().head(10))    # most common candle types
    print(cp['pattern'].value_counts().head(10)) # most frequent patterns

    # Assign individual columns with custom names:
    df['candle_type']    = cp['type']
    df['candle_pattern'] = cp['pattern']

    # -----------------------------------------------------------------------
    # Method 3 — join() appends all output columns to df in one call
    # -----------------------------------------------------------------------
    # pandas join() merges on the index, so no extra Series are needed.
    # Duplicate column names are handled with lsuffix/rsuffix if required.
    df = df.join(
        bta.candlestick_patterns(df['open'], df['high'], df['low'], df['close']),
        rsuffix='_joined',
    )
    # df now has two additional columns: 'type' and 'pattern'

    # -----------------------------------------------------------------------
    # Method 4 — DataFrame accessor (.bta)
    # -----------------------------------------------------------------------
    # The accessor reads 'open', 'high', 'low', 'close' from df automatically.
    # append=True merges the output columns into df in-place.
    # The preceding join already added these outputs. Replace them explicitly.
    df.bta.candlestick_patterns(append=True, overwrite=True)
    # Equivalent to Method 3 — no need to pass Series manually.

    # -----------------------------------------------------------------------
    # Practical usage — filter and act on signals
    # -----------------------------------------------------------------------
    df[['type', 'pattern']] = bta.candlestick_patterns(
        df['open'], df['high'], df['low'], df['close']
    )

    # Filter for bullish reversal patterns:
    bullish_patterns = ['Bullish Engulfing', 'Morning Star', 'Hammer',
                        'Three White Soldiers', 'Piercing Line']
    df['bullish_signal'] = df['pattern'].isin(bullish_patterns)

    # Filter for bearish reversal patterns:
    bearish_patterns = ['Bearish Engulfing', 'Evening Star', 'Shooting Star',
                        'Three Black Crows', 'Dark Cloud Cover']
    df['bearish_signal'] = df['pattern'].isin(bearish_patterns)

    # Inspect the last detected signals:
    print(df[df['bullish_signal']].tail(5)[['open','close','type','pattern']])
    print(df[df['bearish_signal']].tail(5)[['open','close','type','pattern']])

    # Use with prefix to avoid column-name conflicts:
    df = df.join(
        bta.candlestick_patterns(
            df['open'], df['high'], df['low'], df['close'], prefix='cs'
        )
    )
    # Columns are now named 'cs_type' and 'cs_pattern'
    print(df[df['cs_pattern'] != ''][['cs_type', 'cs_pattern']].tail(10))

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("candlestick_patterns", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")
"""


def test():  # pragma: nocover
    """Module smoke test."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["candlestick_patterns"])
    except ImportError:  # pragma: nocover
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:  # pragma: nocover
        print(f"Error during testing: {exc}")


if __name__ == "__main__":  # pragma: nocover
    test()
