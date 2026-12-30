# Bamboo TA Indicators Documentation

# Candles

## Bar Overlap
Name:
    Bar Overlap

Description:
    Closed-bar outputs for Bar Overlap - Sort of inside bars.
    First finite candle on the reference path (one-based):
    overlap_fraction=2, overlap_average=11.

Sources:
    callmejaytrader, Pine Script v5, archive 4377, revision 4391.
    https://www.tradingview.com/script/hqs9zZE3-Bar-Overlap-Sort-of-inside-bars/

Formula:
    Intersection with previous range divided by current span and its mean.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns overlap_fraction, overlap_average.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['overlap_fraction', 'overlap_average']
    df[columns] = bta.bar_overlap(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.bar_overlap(length=12, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Candlestick Patterns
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

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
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

## Doji Pattern
Name:
    Candle Type: Doji

Description:
    A Doji candle occurs when the opening and closing prices are nearly equal,
        producing a very small candle body.  The body is considered Doji when it is
        shorter than a specified percentage (default 10 %) of the average high-low
        range over the preceding N bars.  Doji candles signal indecision in the
        market and are often interpreted as potential reversal signals, especially
        when they appear after a trend.

        Key Features:
        - Identifies indecision candles where open ≈ close
        - Body threshold is relative to a rolling average range (adaptive)
        - Returns a scaled integer (0 / scalar) or boolean signal
        - Optional naive pre-fill for the initial warm-up period

Formula:
    avg_range = SMA(high - low, length)
        body      = abs(close - open)
        is_doji   = body < (factor / 100) * avg_range

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - factor (float): Controls the factor calculation. Default is 10.0.
    - scalar (float): Controls the scalar calculation. Default is 100.0.
    - asint (bool): Controls the asint calculation. Default is True.
    - naive (bool): Controls the naive calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``CDL_DOJI_10_0.1``.

Column meaning + practical usage:
    CDL_DOJI_10_0.1:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['CDL_DOJI_10_0.1'] = bta.doji_pattern(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.doji_pattern(df['open'], df['high'], df['low'], df['close'])
    df['custom_doji_pattern'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.doji_pattern(df['open'], df['high'], df['low'], df['close']).rename('doji_pattern_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.doji_pattern()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'CDL_DOJI_10_0.1']].dropna()

More info:
    https://www.investopedia.com/terms/d/doji.asp

## Dynamic Exhaustion Bars
Name:
    Dynamic Leledc Exhaustion Bars

Description:
    An adaptive version of the Leledc Exhaustion Bars indicator that adjusts
        its thresholds dynamically based on the recent statistical distribution of
        price changes.  Instead of fixed thresholds it computes Z-scores of
        percentage price changes over a rolling window and uses the 90th / 10th
        percentile of those Z-scores to define major and minor exhaustion levels.
        This makes the indicator self-calibrating across different market regimes
        and volatility environments.

        Key Features:
        - Dynamically computed exhaustion thresholds (no fixed parameter tuning)
        - Uses Z-score of percentage change to normalise across assets/timeframes
        - Identifies both major (strong) and minor (weaker) exhaustion signals
        - Positive values = upward exhaustion (potential bearish reversal)
        - Negative values = downward exhaustion (potential bullish reversal)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for window. None is ignored. Both names must agree if set.
    - close (pandas.Series): Closing prices.
    - window (int): Controls the window calculation. Default is 500.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``leledc_major``, ``leledc_minor``.

Column meaning + practical usage:
    leledc_major:
        Output component; interpret its level or state using the Description and Formula above.
    leledc_minor:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['leledc_major', 'leledc_minor']
    df[columns] = bta.dynamic_exhaustion_bars(df['close'])

    # Method 2: Named result and individual column access
    result = bta.dynamic_exhaustion_bars(df['close'])
    df['custom_leledc_major'] = result['leledc_major']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.dynamic_exhaustion_bars(df['close']).add_prefix('dynamic_exhaustion_bars_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.dynamic_exhaustion_bars()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'leledc_major']].dropna()

More info:
    Dynamic exhaustion analysis based on Leledc methodology

## Exhaustion Bars
Name:
    Leledc Exhaustion Bars

Description:
    The Leledc Exhaustion Bars indicator identifies potential trend reversals
        by detecting price bars that show extreme momentum with increasing volume
        but are likely near exhaustion.  A multi-bar lookback scores the quality
        of the current bar's movement and compares it against major and minor
        thresholds.

        Key Features:
        - Scores each bar for directional quality over a configurable lookback
        - Separate major (strong) and minor (weaker) exhaustion detection
        - Positive value = upward exhaustion (bearish reversal candidate)
        - Negative value = downward exhaustion (bullish reversal candidate)
        - Fixed-period algorithm suitable for all timeframes

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - maj_qual (int): Controls the maj qual calculation. Default is 6.
    - maj_len (int): Controls the maj len calculation. Default is 30.
    - min_qual (int): Controls the min qual calculation. Default is 5.
    - min_len (int): Controls the min len calculation. Default is 5.
    - core_length (int): Controls the core length calculation. Default is 4.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``leledc_major``, ``leledc_minor``.

Column meaning + practical usage:
    leledc_major:
        Output component; interpret its level or state using the Description and Formula above.
    leledc_minor:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['leledc_major', 'leledc_minor']
    df[columns] = bta.exhaustion_bars(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.exhaustion_bars(df['open'], df['high'], df['low'], df['close'])
    df['custom_leledc_major'] = result['leledc_major']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.exhaustion_bars(df['open'], df['high'], df['low'], df['close']).add_prefix('exhaustion_bars_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.exhaustion_bars()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'leledc_major']].dropna()

More info:
    https://www.abundancetradinggroup.com/leledc-exhaustion-bar-mt4-indicator/

## Hansen Heiken Ashi
Name:
    Hansen Heiken Ashi

Description:
    A modified Heiken Ashi variant that applies SMA smoothing to the candle
        components for noise reduction.  The open is calculated with a two-bar
        shift (using the prior bar's open/close average), then each component
        (open, high, low, close) is smoothed with a simple moving average of
        the specified period.  This produces calmer, trend-following candles
        compared to standard Heiken Ashi.

        Key Features:
        - Open uses a 2-bar shifted midpoint for smoother continuity
        - SMA smoothing applied to all four OHLC components
        - Less reactive than standard HA; suited for trend-following strategies
        - Warm-up period = max(2, period) bars

Formula:
    hha_close = (open + high + low + close) / 4
        hha_open  = (open[t-2] + close[t-2]) / 2
        hha_high  = max(open, close, high)
        hha_low   = min(open, close, low)
        Each component → SMA(component, period)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for period. None is ignored. Both names must agree if set.
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 6.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``hha_open``, ``hha_high``, ``hha_low``, ``hha_close``.

Column meaning + practical usage:
    hha_open:
        Output component; interpret its level or state using the Description and Formula above.
    hha_high:
        Output component; interpret its level or state using the Description and Formula above.
    hha_low:
        Output component; interpret its level or state using the Description and Formula above.
    hha_close:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['hha_open', 'hha_high', 'hha_low', 'hha_close']
    df[columns] = bta.hansen_heiken_ashi(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.hansen_heiken_ashi(df['open'], df['high'], df['low'], df['close'])
    df['custom_hha_open'] = result['hha_open']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.hansen_heiken_ashi(df['open'], df['high'], df['low'], df['close']).add_prefix('hansen_heiken_ashi_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.hansen_heiken_ashi()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'hha_open']].dropna()

More info:
    https://www.investopedia.com/terms/h/heikenashi.asp

## Heiken Ashi
Name:
    Heiken Ashi

Description:
    Heiken Ashi (Japanese: "average bar") transforms standard OHLC data into
        smoothed candles that emphasise trend direction and filter out minor noise.
        This implementation adds optional EMA pre-smoothing (applied to raw OHLC
        before HA calculation) and/or EMA post-smoothing (applied to the HA
        output), enabling a range from standard HA candles to heavily smoothed
        trend-following candles.

        Key Features:
        - Standard Heiken Ashi calculation
        - Optional EMA pre-smoothing of raw OHLC before HA calculation
        - Optional EMA post-smoothing of HA output values
        - Both smoothing parameters None = standard Heiken Ashi behaviour

Formula:
    HA Close = (open + high + low + close) / 4
        HA Open  = (HA_open[t-1] + HA_close[t-1]) / 2  (cumulative average)
        HA High  = max(high, HA_open, HA_close)
        HA Low   = min(low,  HA_open, HA_close)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - pre_smoothing_period (int | None): Controls the pre smoothing period calculation. Default is None.
    - post_smoothing_period (int | None): Controls the post smoothing period calculation. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ha_open``, ``ha_high``, ``ha_low``, ``ha_close``.

Column meaning + practical usage:
    ha_open:
        Output component; interpret its level or state using the Description and Formula above.
    ha_high:
        Output component; interpret its level or state using the Description and Formula above.
    ha_low:
        Output component; interpret its level or state using the Description and Formula above.
    ha_close:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ha_open', 'ha_high', 'ha_low', 'ha_close']
    df[columns] = bta.heiken_ashi(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.heiken_ashi(df['open'], df['high'], df['low'], df['close'])
    df['custom_ha_open'] = result['ha_open']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.heiken_ashi(df['open'], df['high'], df['low'], df['close']).add_prefix('heiken_ashi_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.heiken_ashi()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'ha_open']].dropna()

More info:
    https://www.investopedia.com/terms/h/heikenashi.asp

## Impulse Base
Name:
    Impulse Base

Description:
    Closed-bar outputs for Impulse/Base Identifier.
    First finite candle on the reference path (one-based):
    body_fraction=1.
    Event or state columns: is_base, is_impulse.

Sources:
    jv1239, Pine Script v6, archive 130014, revision 229800.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/s6dgiDjt_Impulse_Base%20Identifier.pine

Formula:
    Body fraction above or below the threshold with neutral equality and zero range classified as base.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - threshold (float): Trigger level. Default is 0.5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns body_fraction, is_base, is_impulse.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['body_fraction', 'is_base', 'is_impulse']
    df[columns] = bta.impulse_base(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.impulse_base(threshold=0.6, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Inside Bar Pattern
Name:
    Candle Type: Inside Bar

Description:
    An Inside Bar is a price bar whose entire range (high to low) is
    contained within the high-low range of the immediately preceding bar.
    The current bar's high ≤ previous bar's high, and its low ≥ previous
    bar's low.  Inside bars represent market consolidation or indecision
    and often precede significant directional moves as price compresses.

More info:
    https://www.tradingview.com/script/IyIGN1WO-Inside-Bar/

Formula:
    is_inside_bar = (high <= high[t-1]) AND (low >= low[t-1])

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Open prices.
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - close (pd.Series): Close prices.
    - asbool (bool): When True, returns True/False.  When False, returns
      scalar (default 100) or 0. Default is False.
    - scalar (float): Multiplier for integer output. Default is 100.
    - offset (int): How many periods to offset the result. Default is 0.
    - fillna (bool | float | str | None): Value to fill NaN. Default is None.
    - prefix (str): Prefix for column names. Default is "".

Returns:
    pd.Series: Series named ``CDL_INSIDE_BAR``.
        - asbool=False: 100 (or scalar) for inside bars, 0 otherwise.
        - asbool=True:  True for inside bars, False otherwise.

Column meaning + practical usage:
    CDL_INSIDE_BAR:
        Marks bars where price consolidated within the prior bar's range.
        Trade the breakout in the direction of the prior trend when an
        inside bar appears after a strong directional move.
        Avoid trading inside bars in ranging / choppy markets.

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
    })

    # -----------------------------------------------------------------------
    # Method 1 — Integer output (default), direct assignment
    # -----------------------------------------------------------------------
    # Returns 100 on inside-bar rows, 0 on all other rows.
    df['inside_bar'] = bta.inside_bar_pattern(
        df['open'], df['high'], df['low'], df['close']
    )
    # df['inside_bar'] → 100 where inside bar detected, 0 elsewhere

    # -----------------------------------------------------------------------
    # Method 2 — Boolean output: easier for masking / filtering
    # -----------------------------------------------------------------------
    ib = bta.inside_bar_pattern(
        df['open'], df['high'], df['low'], df['close'],
        asbool=True            # True / False instead of 100 / 0
    )
    print(ib.name)             # 'CDL_INSIDE_BAR_bool' (or similar)
    print(ib.sum())            # total number of inside bars in the dataset
    print(ib[ib].index)        # index labels where inside bars were found

    df['is_inside_bar'] = ib

    # -----------------------------------------------------------------------
    # Method 3 — join() for a clean, index-aligned merge
    # -----------------------------------------------------------------------
    df = df.join(
        bta.inside_bar_pattern(
            df['open'], df['high'], df['low'], df['close']
        ).rename('inside_bar_joined')
    )

    # -----------------------------------------------------------------------
    # Method 4 — DataFrame accessor (.bta)
    # -----------------------------------------------------------------------
    accessor_result = df.bta.inside_bar_pattern(asbool=False)
    # Reads OHLC from df automatically; adds CDL_INSIDE_BAR to df in-place.

    # -----------------------------------------------------------------------
    # Practical usage — inside bar breakout setup
    # -----------------------------------------------------------------------
    df['inside_bar'] = bta.inside_bar_pattern(
        df['open'], df['high'], df['low'], df['close'], asbool=True
    )

    # The bar AFTER an inside bar is a potential breakout bar.
    # Tag the bar following an inside bar as a watch bar:
    df['post_inside'] = df['inside_bar'].shift(1).fillna(False)

    # Simple breakout: close of watch bar > high of the inside bar:
    df['ib_prev_high'] = df['high'].shift(1)
    df['ib_breakout_bull'] = (
        df['post_inside'] & (df['close'] > df['ib_prev_high'])
    )
    print(df[df['ib_breakout_bull']][['open', 'high', 'low', 'close']].tail(5))

## Linear Regression Candles
Name:
    Linear Regression Candles

Description:
    Linear Regression Candles replace standard OHLC bars with values
        computed from a linear regression fit over a rolling lookback window.
        Each candle component (open, high, low, close) is smoothed by fitting
        a straight line to the raw prices and reading off the regression value
        at the current bar.  An optional signal line (SMA or EMA of lrc_close)
        provides crossover trigger signals.

        Key Features:
        - Reduces noise by fitting a regression line through each OHLC component
        - Smoothed candles make trend direction more visually clear
        - Signal line provides crossover entry/exit triggers
        - Warm-up period = regression `length` parameter

Formula:
    For each bar at position t, fit a linear regression over [t-length+1, t]
        for each price series and take the endpoint value as the LRC value.
        lrc_signal = SMA(lrc_close, signal_length) [or EMA if signal_type='ema']

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 11.
    - signal_length (int): Controls the signal length calculation. Default is 11.
    - signal_type (str): Controls the signal type calculation. Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``lrc_open``, ``lrc_high``, ``lrc_low``, ``lrc_close``, ``lrc_signal``.

Column meaning + practical usage:
    lrc_open:
        Output component; interpret its level or state using the Description and Formula above.
    lrc_high:
        Output component; interpret its level or state using the Description and Formula above.
    lrc_low:
        Output component; interpret its level or state using the Description and Formula above.
    lrc_close:
        Output component; interpret its level or state using the Description and Formula above.
    lrc_signal:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['lrc_open', 'lrc_high', 'lrc_low', 'lrc_close', 'lrc_signal']
    df[columns] = bta.linear_regression_candles(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.linear_regression_candles(df['open'], df['high'], df['low'], df['close'])
    df['custom_lrc_open'] = result['lrc_open']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.linear_regression_candles(df['open'], df['high'], df['low'], df['close']).add_prefix('linear_regression_candles_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.linear_regression_candles()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'lrc_open']].dropna()

More info:
    https://www.investopedia.com/terms/l/linearregression.asp

## Price Transforms
Apply offset shifting and NaN filling to indicator results.

Standard post-processing applied to all indicator results.

Args:
    series (pd.Series): Indicator result Series
    offset (int): Number of periods to shift (default: 0)
    fillna (float | str | None): NaN fill method:
        - None: Keep NaN (default)
        - float: Fill with specific value
        - 'ffill': Forward fill
        - 'bfill': Backward fill

Returns:
    pd.Series: Processed Series with offset and fills applied

Examples:
    result = calculate_rsi(close, length=14)
    result = apply_offset_and_fill(result, offset=1, fillna=None)

## Smoothed Heiken Ashi
Name:
    Smoothed Heiken Ashi Candles

Description:
    Smoothed Heiken Ashi applies two levels of EMA smoothing to produce
        highly filtered trend candles.  First, EMA smoothing is applied to the
        raw OHLC prices before the Heiken Ashi calculation.  Then a second EMA
        pass is applied to the resulting Heiken Ashi values.  A colour column
        (red/green) is also computed from the final open vs close comparison.

        Key Features:
        - Double EMA smoothing for maximum noise reduction
        - First EMA (len_) applied to raw OHLC before HA computation
        - Second EMA (len2) applied to the HA output
        - sha_color column for direct colour-coding in chart visualizations
        - Best suited for trend identification on higher timeframes

Formula:
    Stage 1: EMA(each OHLC component, len_) → smoothed raw OHLC
        Stage 2: Compute Heiken Ashi from smoothed OHLC
        Stage 3: EMA(each HA component, len2) → final sha values
        sha_color = "red" if sha_open > sha_close else "green"

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - len_ (int): Controls the len  calculation. Default is 10.
    - len2 (int): Controls the len2 calculation. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``sha_open``, ``sha_high``, ``sha_low``, ``sha_close``, ``sha_color``.

Column meaning + practical usage:
    sha_open:
        Output component; interpret its level or state using the Description and Formula above.
    sha_high:
        Output component; interpret its level or state using the Description and Formula above.
    sha_low:
        Output component; interpret its level or state using the Description and Formula above.
    sha_close:
        Output component; interpret its level or state using the Description and Formula above.
    sha_color:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['sha_open', 'sha_high', 'sha_low', 'sha_close', 'sha_color']
    df[columns] = bta.smoothed_heiken_ashi(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.smoothed_heiken_ashi(df['open'], df['high'], df['low'], df['close'])
    df['custom_sha_open'] = result['sha_open']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.smoothed_heiken_ashi(df['open'], df['high'], df['low'], df['close']).add_prefix('smoothed_heiken_ashi_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.smoothed_heiken_ashi()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the distribution of sha_color states
    state_counts = df['sha_color'].value_counts(dropna=False)

More info:
    https://www.investopedia.com/terms/h/heikenashi.asp

## Third Day Breakout
Name:
    Third Day Breakout

Description:
    Closed-bar outputs for 3rd day breakout.
    Event or state columns: td_inside, td_bull, td_bear.

Sources:
    aforanand22, Pine Script v4, archive 4534, revision 4548.
    https://www.tradingview.com/script/b8GdweuL-3rd-day-breakout/

Formula:
    Inside candle followed by a close at or beyond the mother range.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns td_inside, td_bull, td_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['td_inside', 'td_bull', 'td_bear']
    df[columns] = bta.third_day_breakout(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.third_day_breakout(prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Trending Highs Lows
Name:
    Trending Highs Lows

Description:
    Closed-bar outputs for Trending Highs and Lows.
    Event or state columns: thl_bull, thl_bear, thl_reverse_up, thl_reverse_down.

Sources:
    glenrutherford4, Pine Script v5, archive 58886, revision 124718.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/github/glenr4/TradingScripts/Pine%20scripts/Trending%20highs%20and%20lows.pine

Formula:
    Separate joint high and low advances or declines from opposing close reversals.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns thl_bull, thl_bear, thl_reverse_up, thl_reverse_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['thl_bull', 'thl_bear', 'thl_reverse_up', 'thl_reverse_down']
    df[columns] = bta.trending_highs_lows(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.trending_highs_lows(prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Wick Size
Name:
    Wick Size

Description:
    Closed-bar calculations for Wick Size.
    First finite candle on the reference path (one-based): wick_size_total=1, wick_size_mean=100.

Sources:
    glenrutherford4, Pine Script v5, archive 58899, revision 124731 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/github/glenr4/TradingScripts/Pine%20scripts/Wick%20Size.pine

Formula:
    Subtract absolute body size from candle range. Scale its simple moving average.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 100.
    - multiplier (float): Scale factor. Default is 1.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns wick_size_total, wick_size_mean.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['wick_size_total', 'wick_size_mean']] = bta.wick_size(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.wick_size(length=103, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Zscore Candles
Name:
    Candle Type: Z-Score Candles

Description:
    Normalises each OHLC price series independently using a rolling Z-Score,
        expressing each price in terms of standard deviations from its rolling
        mean.  The result is a set of statistically normalised candles that
        remove absolute price scale, making it easy to compare relative candle
        structure across different assets or timeframes and to identify
        statistically extreme price levels.

Formula:
    Z = (price - SMA(price, length)) / STDEV(price, length, ddof=ddof)
        Applied independently to open, high, low, and close.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - ddof (int): Controls the ddof calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``open_Z_30_1``, ``high_Z_30_1``, ``low_Z_30_1``, ``close_Z_30_1``.

Column meaning + practical usage:
    open_Z_30_1:
        Output component; interpret its level or state using the Description and Formula above.
    high_Z_30_1:
        Output component; interpret its level or state using the Description and Formula above.
    low_Z_30_1:
        Output component; interpret its level or state using the Description and Formula above.
    close_Z_30_1:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['open_Z_30_1', 'high_Z_30_1', 'low_Z_30_1', 'close_Z_30_1']
    df[columns] = bta.zscore_candles(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.zscore_candles(df['open'], df['high'], df['low'], df['close'])
    df['custom_open_Z_30_1'] = result['open_Z_30_1']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.zscore_candles(df['open'], df['high'], df['low'], df['close']).add_prefix('zscore_candles_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.zscore_candles()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'open_Z_30_1']].dropna()

More info:
    Source: Kevin Johnson

# Cycles

## Detrended Synthetic Price
Name:
    Detrended Synthetic Price (DSP)

Description:
    Detrended Synthetic Price subtracts an EMA of the closing price from the
    close itself, effectively removing the dominant trend component and
    isolating the shorter-term cyclical oscillation. The result oscillates
    around zero, making it easy to identify periodic, repeating patterns in
    price movement without the distortion of a rising or falling trend.

    Key Features:
    - Strips trend by subtracting EMA, exposing the cycle beneath price
    - Output oscillates around zero; positive = price above trend, negative = below
    - Simple, low-lag construction suitable for short-cycle detection
    - Works best when combined with a cycle-period estimator to tune `length`

More info:
    Cycle Analytics for Traders by John F. Ehlers
    https://www.mesasoftware.com/papers/TheInverseFisherTransform.pdf

Formula:
    EMA = Exponential Moving Average(close, length)
    DSP = close - EMA

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Close prices.
    - length (int): EMA lookback period. Default is 14.
    - offset (int): How many periods to offset the result. Default is 0.
    - fillna (bool | float | str | None): Value to fill NaN. Default is None.
    - prefix (str): Prefix for column names. Default is "".

Returns:
    pd.Series: Series named ``DSP_{length}`` (for example ``DSP_14``), or
    ``{prefix}_DSP_{length}`` when a prefix is supplied.

Column meaning + practical usage:
    DSP_{length}:
        The detrended value of close relative to its EMA trend.
        - Values above 0 indicate price is trading above its EMA (upward
          deviation within the cycle).
        - Values below 0 indicate price is trading below its EMA (downward
          deviation within the cycle).
        - Zero crossings act as cycle midpoint signals.
        - Peaks and troughs in DSP identify potential cycle turning points.
        - Combine with Even Better SineWave (EBSW) to confirm cycle phase.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['DSP_14'] = bta.detrended_synthetic_price(df['close'], length=14)

    # Method 2: Named variable, then assign
    dsp = bta.detrended_synthetic_price(df['close'], length=14)
    df['dsp'] = dsp

    # Method 3: Custom prefix
    dsp = bta.detrended_synthetic_price(df['close'], length=14, prefix='my')
    df['my_dsp'] = dsp  # column name will be my_DSP_14

    # Method 4: Accessor
    df['DSP_14'] = df.bta.detrended_synthetic_price(length=14)

## Even Better Sinewave
Name:
    Even Better SineWave (EBSW)

Description:
    The Even Better SineWave (EBSW) indicator, developed by John F. Ehlers,
        measures market cycles using a two-stage filtering approach: a high-pass
        filter removes trend and slow-moving components, and a Super Smoother
        filter reduces high-frequency noise. The filtered signal is then
        normalized by the square root of its own power, producing a bounded
        output between -1 and 1 that behaves like a smoothed sine wave aligned
        with the dominant market cycle.

        Key Features:
        - High-pass filter removes trend components with periods longer than `length`
        - Super Smoother filter removes noise shorter than `bars` period
        - Output is power-normalized, bounded between -1 and 1
        - Identifies cycle peaks (+1) and troughs (-1) cleanly
        - Minimum viable `length` is 39 due to filter stability requirements

Formula:
    alpha1 = (1 - sin(360/length * pi/180)) / cos(360/length * pi/180)
        HP[i]   = 0.5 * (1 + alpha1) * (close[i] - close[i-1]) + alpha1 * HP[i-1]
        Filt[i] = c1 * (HP[i] + HP[i-1]) / 2 + c2 * Filt[i-1] + c3 * Filt[i-2]
        Wave    = (Filt[i] + Filt[i-1] + Filt[i-2]) / 3
        Power   = (Filt[i]^2 + Filt[i-1]^2 + Filt[i-2]^2) / 3
        EBSW    = Wave / sqrt(Power)

        Super Smoother coefficients (bars period):
        a1 = exp(-sqrt(2) * pi / bars)
        b1 = 2 * a1 * cos(sqrt(2) * 180/bars * pi/180)
        c2 = b1,  c3 = -a1^2,  c1 = 1 - c2 - c3

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 40.
    - bars (int): Controls the bars calculation. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``EBSW_40_10``.

Column meaning + practical usage:
    EBSW_40_10:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['EBSW_40_10'] = bta.even_better_sinewave(df['close'])

    # Method 2: Named result and custom column
    result = bta.even_better_sinewave(df['close'])
    df['custom_even_better_sinewave'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.even_better_sinewave(df['close']).rename('even_better_sinewave_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.even_better_sinewave()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'EBSW_40_10']].dropna()

More info:
    https://www.prorealcode.com/prorealtime-indicators/even-better-sinewave/
        J.F.Ehlers 'Cycle Analytics for Traders', 2014

## High Low Cycles
Name:
    High Low Cycles

Description:
    Closed-bar outputs for Cycles.
    First finite candle on the reference path (one-based):
    hl_cycles=40.

Sources:
    csmottola71, Pine Script v4, archive 5700, revision 5720.
    https://www.tradingview.com/script/9P8HFYc3-Cycles/

Formula:
    Bars since the rolling low fell minus bars since the rolling high rose.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 55.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hl_cycles.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['hl_cycles']
    df[columns] = bta.high_low_cycles(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.high_low_cycles(length=57, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

# Momentum

## Absolute Price Oscillator
Name:
    Absolute Price Oscillator (APO)

Description:
    The Absolute Price Oscillator (APO) is a momentum indicator that measures
            the difference between two moving averages. It's similar to the MACD
            (Moving Average Convergence Divergence) but displays the difference in
            absolute terms rather than percentage terms.

Formula:
    APO = Fast MA - Slow MA
            The APO helps identify:
            - Trend direction: Positive values indicate uptrend, negative indicate downtrend
            - Momentum strength: Larger absolute values indicate stronger momentum
            - Potential reversals: Crosses above/below zero signal trend changes
            Supports both SMA and EMA modes for moving average calculation.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - fast (int): Controls the fast calculation. Default is 12.
    - slow (int): Controls the slow calculation. Default is 26.
    - mamode (str): Controls the mamode calculation. Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``APO_12_26_SMA``.

Column meaning + practical usage:
    APO_12_26_SMA:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['APO_12_26_SMA'] = bta.absolute_price_oscillator(df['close'])

    # Method 2: Named result and custom column
    result = bta.absolute_price_oscillator(df['close'])
    df['custom_absolute_price_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.absolute_price_oscillator(df['close']).rename('absolute_price_oscillator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.absolute_price_oscillator()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'APO_12_26_SMA']].dropna()

More info:
    https://www.tradingtechnologies.com/xtrader-help/x-study/technical-indicator-definitions/absolute-price-oscillator-apo/

## Average Sentiment Oscillator
Name:
    Average Sentiment Oscillator

Description:
    Mode 0 blends the two measures, 1 uses the candle and 2 uses the group. A zero
    span uses one.
    Earliest meaningful default value or event on a dense series: candle 19.

Sources:
    KivancOzbilgic, Pine Script v4, archive 50596, revision 92545.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/gists/akando42/d2eeb8cc2974cd06a051cd12421b113e.pine

Formula:
    Average bullish and bearish pressure from the current range and the trailing
    range using the current open for both.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 10.
    - mode (int): Pressure mode (0, 1 or 2). Default is 0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns aso_bulls, aso_bears.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['aso_bulls', 'aso_bears']
    df[columns] = bta.average_sentiment_oscillator(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.average_sentiment_oscillator(length=6, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Awesome Oscillator
Name:
    Awesome Oscillator (AO)

Description:
    The Awesome Oscillator is a momentum indicator developed by Bill Williams that
            measures market momentum. It is calculated by subtracting a 34-period simple
            moving average (SMA) of the median price from a 5-period SMA of the median price.
            The median price is the average of the high and low prices: (High + Low) / 2

Formula:
    AO = SMA(Median Price, 5) - SMA(Median Price, 34)
            Interpretation:
            - Positive values: Short-term momentum is higher than long-term (bullish)
            - Negative values: Short-term momentum is lower than long-term (bearish)
            - Crossovers: Zero line crosses signal momentum shifts
            - Twin peaks: Divergence patterns for trend reversals

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - fast (int): Controls the fast calculation. Default is 5.
    - slow (int): Controls the slow calculation. Default is 34.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``AO_5_34``.

Column meaning + practical usage:
    AO_5_34:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['AO_5_34'] = bta.awesome_oscillator(df['high'], df['low'])

    # Method 2: Named result and custom column
    result = bta.awesome_oscillator(df['high'], df['low'])
    df['custom_awesome_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.awesome_oscillator(df['high'], df['low']).rename('awesome_oscillator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.awesome_oscillator()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'AO_5_34']].dropna()

More info:
    https://www.investopedia.com/terms/a/awesomeoscillator.asp

## Balance Of Power
Name:
    Balance of Power (BOP)

Description:
    The Balance of Power (BOP) indicator measures the strength of buyers vs sellers
        by assessing the ability of each to push price to an extreme level. It is calculated
        by comparing the close and open prices relative to the high and low prices.

Formula:
    BOP = scalar * (Close - Open) / (High - Low)
        Interpretation:
        - Positive values: Buying pressure dominates (close > open)
        - Negative values: Selling pressure dominates (close < open)
        - Values near +1: Strong buying (close near high)
        - Values near -1: Strong selling (close near low)
        - Zero line crossings: Shift in market control
        The indicator shows the relative strength of buyers and sellers during each period.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - scalar (float): Controls the scalar calculation. Default is 1.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``BOP``.

Column meaning + practical usage:
    BOP:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['BOP'] = bta.balance_of_power(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.balance_of_power(df['open'], df['high'], df['low'], df['close'])
    df['custom_balance_of_power'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.balance_of_power(df['open'], df['high'], df['low'], df['close']).rename('balance_of_power_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.balance_of_power()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'BOP']].dropna()

More info:
    http://www.worden.com/TeleChartHelp/Content/Indicators/Balance_of_Power.htm

## Bias
Name:
    Bias

Description:
    The Bias indicator measures the percentage deviation of the current price from a
        moving average. It helps identify potential overbought or oversold conditions when
        the price deviates significantly from the moving average.

Formula:
    This indicator is popular among Asian traders and is sometimes used to identify
        market extremes. Positive values indicate price is above the MA, negative values
        indicate price is below the MA.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 26.
    - mamode (str): Controls the mamode calculation. Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``BIAS_26_SMA``.

Column meaning + practical usage:
    BIAS_26_SMA:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['BIAS_26_SMA'] = bta.bias(df['close'])

    # Method 2: Named result and custom column
    result = bta.bias(df['close'])
    df['custom_bias'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.bias(df['close']).rename('bias_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.bias()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'BIAS_26_SMA']].dropna()

More info:
    Popular indicator used in Asian markets for trend deviation analysis

## Bias Ratio Arbiter Ratio
Name:
    BR and AR Indicator

Description:
    Measures buying and selling pressure with two rolling ratios. AR compares
        high-to-open pressure with open-to-low pressure. BR compares positive
        high-to-prior-close pressure with positive prior-close-to-low pressure.
        A value near ``scalar`` means numerator and denominator pressure are similar.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 26.
    - scalar (float): Controls the scalar calculation. Default is 100.
    - drift (int): Controls the drift calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``AR_26``, ``BR_26``.

Column meaning + practical usage:
    AR_26:
        Output component; interpret its level or state using the Description and Formula above.
    BR_26:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['AR_26', 'BR_26']
    df[columns] = bta.bias_ratio_arbiter_ratio(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.bias_ratio_arbiter_ratio(df['open'], df['high'], df['low'], df['close'])
    df['custom_AR_26'] = result['AR_26']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.bias_ratio_arbiter_ratio(df['open'], df['high'], df['low'], df['close']).add_prefix('bias_ratio_arbiter_ratio_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.bias_ratio_arbiter_ratio()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'AR_26']].dropna()

More info:
    BR/AR is commonly used in Asian technical analysis; formulas are documented in this module.

## Bounded Slope
Name:
    Bounded Slope

Description:
    Closed-bar outputs for The Bounded Slope Indicator.
    First finite candle on the reference path (one-based):
    slope_rsi=29.

Sources:
    Sofien-Kaabar, Pine Script v5, archive 4590, revision 4604.
    https://www.tradingview.com/script/gTYXu41z-The-Bounded-Slope-Indicator/

Formula:
    RSI of the average price change per bar over the lookback.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - lookback (int): Lookback in bars. Default is 14.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns slope_rsi.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['slope_rsi']
    df[columns] = bta.bounded_slope(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.bounded_slope(lookback=16, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Center Of Gravity
Name:
    Center of Gravity (CG) Oscillator

Description:
    The Center of Gravity (CG) oscillator was developed by John Ehlers to identify
        turning points in price with minimal lag. It uses a weighted calculation where
        recent prices receive higher weights, creating an oscillator that leads price
        action and can help identify potential reversals.
        Formula (Ehlers' original):
        Numerator = Sum(i * close[length-i+1], i=1 to length)
        Denominator = Sum(close, length)
        CG = -Numerator / Denominator
        The negative sign causes the oscillator to lead price changes. The value
        oscillates around zero, with crossovers indicating potential turning points.
        Interpretation:
        - Positive values: Price momentum shifting upward
        - Negative values: Price momentum shifting downward
        - Zero line crossovers: Potential trend changes
        - Can be used with its own signal line (previous bar value)
        The oscillator tends to lead price by a few bars, making it useful for
        anticipating reversals rather than confirming them.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``CG_10``.

Column meaning + practical usage:
    CG_10:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['CG_10'] = bta.center_of_gravity(df['close'])

    # Method 2: Named result and custom column
    result = bta.center_of_gravity(df['close'])
    df['custom_center_of_gravity'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.center_of_gravity(df['close']).rename('center_of_gravity_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.center_of_gravity()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'CG_10']].dropna()

More info:
    http://www.mesasoftware.com/papers/TheCGOscillator.pdf
        https://www.tradingview.com/script/yhhunbyq/

## Chande Forecast Oscillator
Name:
    Chande Forecast Oscillator (CFO)

Description:
    The Chande Forecast Oscillator (CFO) calculates the percentage difference between
        the actual price and the Time Series Forecast (TSF), which is the endpoint of a
        linear regression line. It helps identify potential price reversals when the
        price deviates significantly from its forecasted value.

Formula:
    1. TSF = Linear regression line endpoint for each window
        2. CFO = scalar * (close - TSF) / close
        Interpretation:
        - Positive values: Current price above forecasted value (potential overbought)
        - Negative values: Current price below forecasted value (potential oversold)
        - Larger absolute values: Greater deviation from forecast

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 9.
    - scalar (float): Controls the scalar calculation. Default is 100.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``CFO_9``.

Column meaning + practical usage:
    CFO_9:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['CFO_9'] = bta.chande_forecast_oscillator(df['close'])

    # Method 2: Named result and custom column
    result = bta.chande_forecast_oscillator(df['close'])
    df['custom_chande_forecast_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.chande_forecast_oscillator(df['close']).rename('chande_forecast_oscillator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.chande_forecast_oscillator()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'CFO_9']].dropna()

More info:
    https://www.fmlabs.com/reference/default.htm?url=ForecastOscillator.htm

## Chande Momentum Oscillator
Name:
    Chande Momentum Oscillator

Description:
    The Chande Momentum Oscillator (CMO) is a technical momentum indicator developed
        by Tushar Chande. It measures the amount that an asset's price has changed over
        a specified period of time.

Formula:
    The CMO oscillates between +100 and -100. Readings above +50 indicate overbought
        conditions, while readings below -50 indicate oversold conditions. It can be used
        to identify potential trend reversals and momentum shifts.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``CMO_14``.

Column meaning + practical usage:
    CMO_14:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['CMO_14'] = bta.chande_momentum_oscillator(df['close'])

    # Method 2: Named result and custom column
    result = bta.chande_momentum_oscillator(df['close'])
    df['custom_chande_momentum_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.chande_momentum_oscillator(df['close']).rename('chande_momentum_oscillator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.chande_momentum_oscillator()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'CMO_14']].dropna()

More info:
    https://www.investopedia.com/terms/c/chandemomentumoscillator.asp

## Chaos Weighted Rsi
Name:
    Chaos Weighted RSI

Description:
    Pine Script conversion of LuxAlgo's "Chaos Weighted RSI" concept.
        The indicator builds a Sevcik-style Fractal Dimension-based chaos score,
        uses that score to modulate RSI smoothing alpha, and then computes an
        adaptive RSI line. It also detects regular bullish and bearish divergences
        from confirmed WRSI pivots.

        Key Features:
        - Fractal-dimension disorder (chaos) estimator normalized to [0, 1]
        - Adaptive EMA smoothing of gains/losses using chaos-modulated alpha
        - Weighted RSI oscillator in [0, 100]
        - Confirmed-pivot divergence flags (regular bull/bear)

        Based on LuxAlgo TradingView script:
        "Chaos Weighted RSI [LuxAlgo]"

Formula:
    1. Compute chaos from normalized fractal path length over `disorder_length`.
        2. `adjusted_alpha = (1 / rsi_length) * (1 - chaos) ** sensitivity`, clamped to [0.001, 1.0].
        3. Smooth gain/loss with adaptive EMA recurrence.
        4. `wrsi = 100 - 100 / (1 + avg_gain / avg_loss)` with Pine-compatible zero-loss handling.
        5. Detect regular divergence on confirmed pivot highs/lows of WRSI.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - rsi_length (int): Controls the rsi length calculation. Default is 14.
    - disorder_length (int): Controls the disorder length calculation. Default is 20.
    - sensitivity (float): Controls the sensitivity calculation. Default is 1.0.
    - divergence_strength (int): Controls the divergence strength calculation. Default is 20.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``CWRSI_14_20_1_20``, ``CWRSI_CHAOS_14_20_1_20``, ``CWRSI_ALPHA_14_20_1_20``, ``CWRSI_BULL_DIV_14_20_1_20``, ``CWRSI_BEAR_DIV_14_20_1_20``.

Column meaning + practical usage:
    CWRSI_14_20_1_20:
        Output component; interpret its level or state using the Description and Formula above.
    CWRSI_CHAOS_14_20_1_20:
        Output component; interpret its level or state using the Description and Formula above.
    CWRSI_ALPHA_14_20_1_20:
        Output component; interpret its level or state using the Description and Formula above.
    CWRSI_BULL_DIV_14_20_1_20:
        Output component; interpret its level or state using the Description and Formula above.
    CWRSI_BEAR_DIV_14_20_1_20:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['CWRSI_14_20_1_20', 'CWRSI_CHAOS_14_20_1_20', 'CWRSI_ALPHA_14_20_1_20', 'CWRSI_BULL_DIV_14_20_1_20', 'CWRSI_BEAR_DIV_14_20_1_20']
    df[columns] = bta.chaos_weighted_rsi(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.chaos_weighted_rsi(df['high'], df['low'], df['close'])
    df['custom_CWRSI_14_20_1_20'] = result['CWRSI_14_20_1_20']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.chaos_weighted_rsi(df['high'], df['low'], df['close']).add_prefix('chaos_weighted_rsi_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'CWRSI_14_20_1_20']].dropna()

More info:
    https://www.tradingview.com/pine-script-reference/v6/

## Commodity Channel Index
Name:
    Commodity Channel Index (CCI)

Description:
    The Commodity Channel Index (CCI) is a momentum-based oscillator used to help
        determine when an investment vehicle is reaching a condition of being overbought
        or oversold. It is also used to assess price trend direction and strength.
        CCI measures the current price level relative to an average price level over a
        given period of time. The indicator fluctuates above or below zero, moving
        between overbought and oversold conditions.

Formula:
    Typical Price (TP) = (High + Low + Close) / 3
        SMA_TP = SMA(TP, length)
        MAD = Mean Absolute Deviation from SMA_TP
        CCI = (TP - SMA_TP) / (constant * MAD)
        Interpretation:
        - Values > +100: Overbought conditions (strong upward movement)
        - Values < -100: Oversold conditions (strong downward movement)
        - Values between -100 and +100: Normal trading range
        - Crossovers of ±100 levels: Potential trend changes
        - The constant 0.015 ensures ~70-80% of values fall between ±100

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - constant (float): Controls the constant calculation. Default is 0.015.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``CCI_14``.

Column meaning + practical usage:
    CCI_14:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['CCI_14'] = bta.commodity_channel_index(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.commodity_channel_index(df['high'], df['low'], df['close'])
    df['custom_commodity_channel_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.commodity_channel_index(df['high'], df['low'], df['close']).rename('commodity_channel_index_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'CCI_14']].dropna()

More info:
    https://www.investopedia.com/terms/c/commoditychannelindex.asp

## Composite Index
Name:
    Composite Index [Auto Signals]

Description:
    The source fixes the two signal windows at 13 and 33. Crossings need a prior
    pair.
    Earliest meaningful default value or event on a dense series: candle 24.

Sources:
    liaor, Pine Script v6, archive 35057, revision 66006.
    https://github.com/regalouisei/collect-tradingview/blob/246585fa868efd79b3c8b8d56a9b7b5e19851742/pinescript/oscillators/composite-index-auto-signals.pine

Formula:
    Add the lagged change in Wilder RSI to its simple average. Cross the resulting
    index against its slow average.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - rsi_length (int): Wilder RSI period. Default is 14.
    - momentum_length (int): RSI difference lag. Default is 9.
    - smooth (int): Smoothing window. Default is 3.
    - fast (int): Short window. Default is 13.
    - slow (int): Long window. Default is 33.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns composite, composite_fast, composite_slow, composite_up, composite_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['composite', 'composite_fast', 'composite_slow', 'composite_up', 'composite_down']
    df[columns] = bta.composite_index(df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.composite_index(rsi_length=8, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Coppock Curve
Name:
    Coppock Curve

Description:
    The Coppock Curve is a long-term price momentum indicator developed by Edwin
            Sedgwick Coppock. It was originally designed for monthly analysis of equity
            indices, intended to identify major bottoms in the stock market. The indicator
            uses rate of change and a weighted moving average to identify long-term trend changes.

Formula:
    Fast_ROC = (Close / Close[fast] - 1) * 100
            Slow_ROC = (Close / Close[slow] - 1) * 100
            Coppock = WMA(Fast_ROC + Slow_ROC, length)
            Where WMA is a weighted moving average with linearly increasing weights
            (1, 2, 3, ..., length) giving more weight to recent values.
            Interpretation:
            - Positive values: Bullish momentum
            - Negative values: Bearish momentum
            - Crossing above zero: Buy signal (especially from deeply negative values)
            - Crossing below zero: Sell signal (less commonly used)
            - The indicator is particularly effective at identifying major market bottoms
            Originally designed for monthly data but can be applied to any timeframe.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - fast (int): Controls the fast calculation. Default is 11.
    - slow (int): Controls the slow calculation. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``COPPOCK_10_11_14``.

Column meaning + practical usage:
    COPPOCK_10_11_14:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['COPPOCK_10_11_14'] = bta.coppock_curve(df['close'])

    # Method 2: Named result and custom column
    result = bta.coppock_curve(df['close'])
    df['custom_coppock_curve'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.coppock_curve(df['close']).rename('coppock_curve_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.coppock_curve()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'COPPOCK_10_11_14']].dropna()

More info:
    https://en.wikipedia.org/wiki/Coppock_curve
            https://www.investopedia.com/terms/c/coppockcurve.asp

## Correlation Trend Indicator
Name:
    Correlation Trend Indicator

Description:
    The Correlation Trend Indicator (CTI) is an oscillator created by John Ehler.
        It measures how closely prices follow a straight line over a given period.
        The indicator calculates the correlation coefficient between price and time,
        resulting in values that range from -1 to 1.
        Interpretation:
        - Values near +1: Strong uptrend (prices following positively-sloping line)
        - Values near -1: Strong downtrend (prices following negatively-sloping line)
        - Values near 0: No clear trend or sideways movement (choppy/ranging market)
        The CTI can be used to identify trend strength and potential reversals when
        values reach extreme levels or change direction.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 12.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``CTI_12``.

Column meaning + practical usage:
    CTI_12:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['CTI_12'] = bta.correlation_trend_indicator(df['close'])

    # Method 2: Named result and custom column
    result = bta.correlation_trend_indicator(df['close'])
    df['custom_correlation_trend_indicator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.correlation_trend_indicator(df['close']).rename('correlation_trend_indicator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.correlation_trend_indicator()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'CTI_12']].dropna()

More info:
    https://www.mesasoftware.com/papers/TrendCorrelationIndicator.pdf

## Dahl Oscillator
Name:
    Dahl Oscillator

Description:
    A flat denominator produces no EMA update. The original lag and smoothing are 15
    and 14.
    Earliest meaningful default value or event on a dense series: candle 84.

Sources:
    ceyhun, Pine Script v4, archive 104792, revision 198414.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/Qna3gMqE_Dahl%20Oscillator.pine

Formula:
    Normalize a lagged SMA change within its rolling range and smooth the percentage
    with an EMA seeded by the first smooth valid percentages. Missing inputs
    produce a missing output and leave the running state unchanged.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 55.
    - lag (int): Difference lag. Default is 15.
    - smooth (int): Smoothing window. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dahl.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['dahl']
    df[columns] = bta.dahl_oscillator(df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.dahl_oscillator(length=24, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Demarker
Name:
    Demarker

Description:
    Closed-bar outputs for DeM Indicator.
    First finite candle on the reference path (one-based):
    dem=14.

Sources:
    vsov, Pine Script v5, archive 104450, revision 197990.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/QSxjfO53_DeM%20Indicator.pine

Formula:
    Fraction of upward high extensions in total directional extensions.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dem.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['dem']
    df[columns] = bta.demarker(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.demarker(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Denoised Momentum
Name:
    Denoised Momentum

Description:
    Closed-bar outputs for DeNoised Momentum [OmegaTools].
    First finite candle on the reference path (one-based):
    dn_momentum=26, dn_return=6, dn_average=21, dn_filtered=25, dn_source=5.

Sources:
    OmegaTools, Pine Script v5, archive 99769, revision 192216.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/LYADcBo8_DeNoised%20Momentum%20%5BOmegaTools%5D.pine

Formula:
    Log changes and moving averages of a blend of EMA typical price, midpoint and two closes.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 21.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dn_momentum, dn_return, dn_average, dn_filtered, dn_source.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['dn_momentum', 'dn_return', 'dn_average', 'dn_filtered', 'dn_source']
    df[columns] = bta.denoised_momentum(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.denoised_momentum(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Directional Movement
Name:
    Directional Movement (DM)

Description:
    The Directional Movement (DM) indicator was developed by J. Welles Wilder to
        determine which direction the price of an asset is moving. It compares prior
        highs and lows to yield two series: +DM (positive directional movement) and
        -DM (negative directional movement).

Formula:
    Up_Move = High - High[drift]
        Down_Move = Low[drift] - Low
        +DM = Up_Move if (Up_Move > Down_Move AND Up_Move > 0) else 0
        -DM = Down_Move if (Down_Move > Up_Move AND Down_Move > 0) else 0
        Then apply smoothing (RMA, SMA, or EMA) to both +DM and -DM series.
        Interpretation:
        - +DM (DMP): Measures upward price momentum
        - -DM (DMN): Measures downward price momentum
        - Higher +DM relative to -DM: Strong upward trend
        - Higher -DM relative to +DM: Strong downward trend
        - These values are components for DMI and ADX calculations
        The default RMA (Wilder's smoothing) method provides the most stable signals.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - length (int): Primary lookback length. Default is 14.
    - mamode (str): Controls the mamode calculation. Default is 'rma'.
    - drift (int): Controls the drift calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``DMP_14``, ``DMN_14``.

Column meaning + practical usage:
    DMP_14:
        Output component; interpret its level or state using the Description and Formula above.
    DMN_14:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['DMP_14', 'DMN_14']
    df[columns] = bta.directional_movement(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.directional_movement(df['high'], df['low'])
    df['custom_DMP_14'] = result['DMP_14']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.directional_movement(df['high'], df['low']).add_prefix('directional_movement_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.directional_movement()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'DMP_14']].dropna()

More info:
    https://www.investopedia.com/terms/d/directionalmovement.asp

## Double Macd X
Name:
    Double MACD X

Description:
    A comprehensive trading indicator that combines two MACD indicators with different
        settings (12,26 and 5,15) along with Atlas zone detection, Choppiness index,
        divergence detection, and trading signals. The indicator provides trend and
        counter-trend entry signals based on the interaction between the two MACDs,
        while also identifying market conditions through Atlas and Choppiness zones.
        The indicator includes:
        - MACD 1: Traditional MACD with 12,26 periods
        - MACD 2: Fast MACD with 5,15 periods
        - Atlas Mini: Volatility-based market condition indicator
        - Choppiness Index: Market directionality indicator
        - Divergence Detection: Regular and hidden divergences on MACD 2
        - Trading Signals: Trend and counter-trend entry points

        https://www.tradingview.com/script/utTRFpv7-DOBLE-MACD-X/

    A strict fractal and its divergence appear on the confirmation bar,
    fractal_bars // 2 bars after the extremum. Buy and sell flags depend on
    MACD crossings, independently of the divergence flags. show_div_labels,
    show_atlas_zone and show_chop_zone are display options only and leave the
    numerical columns intact.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high ('pd.Series'): High prices.
    - low ('pd.Series'): Low prices.
    - close ('pd.Series'): Closing prices.
    - macd1_fast ('int'): Controls the macd1 fast calculation. Default is 12.
    - macd1_slow ('int'): Controls the macd1 slow calculation. Default is 26.
    - macd2_fast ('int'): Controls the macd2 fast calculation. Default is 5.
    - macd2_slow ('int'): Controls the macd2 slow calculation. Default is 15.
    - atlas_length ('int'): Controls the atlas length calculation. Default is 20.
    - atlas_mult ('float'): Controls the atlas mult calculation. Default is 2.0.
    - atlas_ema_period ('int'): Controls the atlas ema period calculation. Default is 120.
    - chop_length ('int'): Controls the chop length calculation. Default is 14.
    - chop_level ('float'): Controls the chop level calculation. Default is 50.0.
    - div_lookback ('int'): Controls the div lookback calculation. Default is 100.
    - fractal_bars ('int'): Odd window width of at least three bars. Default is 5.
    - show_trend_entry ('bool'): Controls the show trend entry calculation. Default is True.
    - show_counter_trend ('bool'): Controls the show counter trend calculation. Default is False.
    - show_atlas_zone ('bool'): Controls the show atlas zone calculation. Default is True.
    - show_chop_zone ('bool'): Controls the show chop zone calculation. Default is True.
    - show_regular_bullish_div ('bool'): Controls the show regular bullish div calculation. Default is True.
    - show_regular_bearish_div ('bool'): Controls the show regular bearish div calculation. Default is True.
    - show_hidden_bullish_div ('bool'): Controls the show hidden bullish div calculation. Default is False.
    - show_hidden_bearish_div ('bool'): Controls the show hidden bearish div calculation. Default is False.
    - show_div_labels ('bool'): Controls the show div labels calculation. Default is True.
    - offset ('int'): Number of rows to shift the result. Default is 0.
    - fillna ('bool | float | str | None'): Optional missing-value fill directive. Default is None.
    - prefix ('str'): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``macd_1``, ``macd_2``, ``atlas_zone``, ``chop``, ``chop_zone``, ``fractal_top``, ``fractal_bot``, ``regular_bearish_div``, ``hidden_bearish_div``, ``regular_bullish_div``, ``hidden_bullish_div``, ``long_trend_signal``, ``long_counter_signal``, ``short_trend_signal``, ``short_counter_signal``, ``buy_signal``, ``sell_signal``, ``ploff``.

Column meaning + practical usage:
    macd_1:
        Output component; interpret its level or state using the Description and Formula above.
    macd_2:
        Output component; interpret its level or state using the Description and Formula above.
    atlas_zone:
        Output component; interpret its level or state using the Description and Formula above.
    chop:
        Output component; interpret its level or state using the Description and Formula above.
    chop_zone:
        Output component; interpret its level or state using the Description and Formula above.
    fractal_top:
        Output component; interpret its level or state using the Description and Formula above.
    fractal_bot:
        Output component; interpret its level or state using the Description and Formula above.
    regular_bearish_div:
        Output component; interpret its level or state using the Description and Formula above.
    hidden_bearish_div:
        Output component; interpret its level or state using the Description and Formula above.
    regular_bullish_div:
        Output component; interpret its level or state using the Description and Formula above.
    hidden_bullish_div:
        Output component; interpret its level or state using the Description and Formula above.
    long_trend_signal:
        Output component; interpret its level or state using the Description and Formula above.
    long_counter_signal:
        Output component; interpret its level or state using the Description and Formula above.
    short_trend_signal:
        Output component; interpret its level or state using the Description and Formula above.
    short_counter_signal:
        Output component; interpret its level or state using the Description and Formula above.
    buy_signal:
        Output component; interpret its level or state using the Description and Formula above.
    sell_signal:
        Output component; interpret its level or state using the Description and Formula above.
    ploff:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['macd_1', 'macd_2', 'atlas_zone', 'chop', 'chop_zone', 'fractal_top', 'fractal_bot', 'regular_bearish_div', 'hidden_bearish_div', 'regular_bullish_div', 'hidden_bullish_div', 'long_trend_signal', 'long_counter_signal', 'short_trend_signal', 'short_counter_signal', 'buy_signal', 'sell_signal', 'ploff']
    df[columns] = bta.double_macd_x(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.double_macd_x(df['high'], df['low'], df['close'])
    df['custom_macd_1'] = result['macd_1']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.double_macd_x(df['high'], df['low'], df['close']).add_prefix('double_macd_x_')
    df = df.join(result)

    # Practical usage: select rows where regular_bearish_div is active
    signals = df.loc[df['regular_bearish_div'].fillna(False)]

More info:
    https://www.tradingview.com/script/utTRFpv7-DOBLE-MACD-X/

## Double Roc
Name:
    Double Roc

Description:
    Closed-bar calculations for Double ROC (Acceleration).
    First finite candle on the reference path (one-based): droc_inner=26, droc_outer=51.

Sources:
    Ocean_Drive, Pine Script v6, archive 81152, revision 169324 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/1aIO35U8_Double%20ROC%20%28Acceleration%29.pine

Formula:
    Take a lagged difference of percentage ROC, without dividing by the earlier ROC.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - inner_length (int): Inner length in bars. Default is 25.
    - outer_length (int): Outer length in bars. Default is 25.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns droc_inner, droc_outer.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['droc_inner', 'droc_outer']] = bta.double_roc(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.double_roc(inner_length=28, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Efficiency Ratio
Name:
    Efficiency Ratio

Description:
    The Efficiency Ratio (ER) was developed by Perry J. Kaufman to measure market noise
        or volatility. It quantifies the efficiency of price movement by comparing the net
        directional movement to the total volatility over a specified period.

Formula:
    The indicator ranges from 0 to 1, where values close to 1 indicate a strong trend
        with minimal noise (efficient directional movement), and values close to 0 indicate
        a choppy market with high noise (inefficient random movement).
        It's often used to adjust the responsiveness of other indicators (like Kaufman's
        Adaptive Moving Average) based on market conditions.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - drift (int): Controls the drift calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``ER_10_1``.

Column meaning + practical usage:
    ER_10_1:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['ER_10_1'] = bta.efficiency_ratio(df['close'])

    # Method 2: Named result and custom column
    result = bta.efficiency_ratio(df['close'])
    df['custom_efficiency_ratio'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.efficiency_ratio(df['close']).rename('efficiency_ratio_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.efficiency_ratio()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'ER_10_1']].dropna()

More info:
    https://www.investopedia.com/terms/k/kaufman-efficiency-ratio.asp

## Ehlers Fisher Stochastic Center Of Gravity
Name:
    Ehlers Fisher Stochastic Center of Gravity

Description:
    The Fisher Stochastic Center of Gravity indicator, developed by John Ehlers,
        is used to identify potential turning points in the market by calculating
        the center of gravity of price movements. It combines center of gravity
        oscillator with stochastic normalization and Fisher Transform to create
        a sensitive momentum indicator.
        The indicator calculates:
        1. Center of Gravity (CG) of price over the period
        2. Stochastic normalization of CG values
        3. Fisher Transform applied to the stochastic values
        Interpretation:
        - CG line crossing trigger line: Potential reversals
        - Extreme values: Overbought/oversold conditions
        - Best used with trend confirmation
        - Works well for identifying early turning points

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - length (int): Primary lookback length. Default is 8.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``CG_8``, ``TRIGGER_8``.

Column meaning + practical usage:
    CG_8:
        Output component; interpret its level or state using the Description and Formula above.
    TRIGGER_8:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['CG_8', 'TRIGGER_8']
    df[columns] = bta.ehlers_fisher_stochastic_center_of_gravity(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.ehlers_fisher_stochastic_center_of_gravity(df['high'], df['low'])
    df['custom_CG_8'] = result['CG_8']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.ehlers_fisher_stochastic_center_of_gravity(df['high'], df['low']).add_prefix('ehlers_fisher_stochastic_center_of_gravity_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.ehlers_fisher_stochastic_center_of_gravity()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'CG_8']].dropna()

More info:
    https://ninjatraderecosystem.com/user-app-share-download/john-ehlers-the-fisher-stochastic-center-of-gravity/
        https://www.tradingview.com/script/TLjl71aL-Ehlers-Fisher-Stochastic-Center-Of-Gravity-CC/

## Ehlers Ray Index
Name:
    Ehlers Ray Index (Elder Ray Index)

Description:
    The Ehlers Ray Index, also known as Elder Ray Index, was developed by Dr. Alexander
        Elder. It consists of two separate indicators: Bull Power and Bear Power, which
        are designed to measure the strength of buyers and sellers in the market.

Formula:
    EMA = EMA(Close, length)
        Bull Power = High - EMA
        Bear Power = Low - EMA
        Interpretation:
        - Bull Power > 0: Buyers pushing price above the consensus (bullish)
        - Bull Power < 0: Buyers unable to push price above consensus (weak)
        - Bear Power < 0: Sellers pushing price below the consensus (bearish)
        - Bear Power > 0: Sellers unable to push price below consensus (weak)
        Best used with trend analysis:
        - In uptrend: Look for Bear Power negative but rising (buying opportunity)
        - In downtrend: Look for Bull Power positive but falling (selling opportunity)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 13.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``BULL_POWER_13``, ``BEAR_POWER_13``.

Column meaning + practical usage:
    BULL_POWER_13:
        Output component; interpret its level or state using the Description and Formula above.
    BEAR_POWER_13:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['BULL_POWER_13', 'BEAR_POWER_13']
    df[columns] = bta.ehlers_ray_index(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.ehlers_ray_index(df['high'], df['low'], df['close'])
    df['custom_BULL_POWER_13'] = result['BULL_POWER_13']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.ehlers_ray_index(df['high'], df['low'], df['close']).add_prefix('ehlers_ray_index_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'BULL_POWER_13']].dropna()

More info:
    https://www.investopedia.com/terms/e/elderray.asp

## Elemental Force
Name:
    Elemental Force

Description:
    Closed-bar outputs for Elemental Force Oscillator.
    First finite candle on the reference path (one-based):
    elemental_force_value=11.

Sources:
    racer8, Pine Script v4, archive 112784, revision 208296.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/ZOnecTPc_Elemental%20Force%20Oscillator.pine

Formula:
    Mean absolute close and midpoint movement times centered two-bar close location.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns elemental_force_value.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['elemental_force_value']
    df[columns] = bta.elemental_force(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.elemental_force(length=12, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Elliott Wave Oscillator
Name:
    Elliott Wave Oscillator

Description:
    The Elliott Wave Oscillator (EWO) is a tool to help identify the trend and
        overall market pattern, assisting in finding future trading opportunities.
        It is derived by calculating the difference between a short and long period
        simple moving average, then normalizing the result with the close price.

Formula:
    The EWO helps identify Elliott Wave patterns by showing momentum changes
        between short and long term trends. Positive values indicate upward momentum,
        negative values indicate downward momentum.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - sma1_period (int): Controls the sma1 period calculation. Default is 5.
    - sma2_period (int): Controls the sma2 period calculation. Default is 35.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``EWO_5_35``.

Column meaning + practical usage:
    EWO_5_35:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['EWO_5_35'] = bta.elliott_wave_oscillator(df['close'])

    # Method 2: Named result and custom column
    result = bta.elliott_wave_oscillator(df['close'])
    df['custom_elliott_wave_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.elliott_wave_oscillator(df['close']).rename('elliott_wave_oscillator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.elliott_wave_oscillator()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'EWO_5_35']].dropna()

More info:
    https://www.investopedia.com/terms/e/elliottwavetheory.asp

## Extreme Duration
Name:
    K`s Extreme Duration

Description:
    The current low must fall below the prior open for a buy. The current high must
    exceed it for a sell.
    Earliest meaningful default value or event on a dense series: candle 15.

Sources:
    Sofien-Kaabar, Pine Script v5, archive 5844, revision 5864.
    https://www.tradingview.com/script/LXYSLGAn-K-s-Extreme-Duration/

Formula:
    Require consecutive extreme RSI readings, then a return between the threshold
    and 50 and a test of the previous open.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 8.
    - upper (float): Upper RSI threshold. Default is 65.0.
    - lower (float): Lower RSI threshold. Default is 35.0.
    - duration (int): Required extreme bars. Default is 5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns duration_buy, duration_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['duration_buy', 'duration_sell']
    df[columns] = bta.extreme_duration(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.extreme_duration(length=5, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Filtered Momentum
Name:
    Filtered Momentum

Description:
    Closed-bar outputs for Filtered Momentum Indicator (FMI).
    First finite candle on the reference path (one-based):
    fmi_plus=34, fmi_minus=34.

Sources:
    LeafAlgo, Pine Script v5, archive 1225, revision 1226.
    https://www.tradingview.com/script/0xPEyxeK-Filtered-Momentum-Indicator-FMI/

Formula:
    Distances of gross percentage momentum from its upper and lower deviation bands.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - window (int): Window in bars. Default is 20.
    - deviations (float): Deviations coefficient. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns fmi_plus, fmi_minus.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['fmi_plus', 'fmi_minus']
    df[columns] = bta.filtered_momentum(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.filtered_momentum(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Fisher Transform
Name:
    Fisher Transform

Description:
    The Fisher Transform is a technical indicator created by John F. Ehlers that
            converts prices into a Gaussian normal distribution. The indicator aims to
            identify significant price reversals by normalizing prices over a specified
            period and applying a mathematical formula to amplify and clarify price turning points.

Formula:
    HL2 = (High + Low) / 2
            Position = (HL2 - Lowest(HL2, length)) / (Highest(HL2, length) - Lowest(HL2, length)) - 0.5
            Value[i] = 0.66 * Position[i] + 0.67 * Value[i-1]
            Value = Constrained between -0.999 and +0.999
            Fisher[i] = 0.5 * ln((1 + Value) / (1 - Value)) + 0.5 * Fisher[i-1]
            The indicator consists of two lines: the Fisher Transform line and its signal line.
            A reversal signal is suggested when these two lines cross.
            Interpretation:
            - Positive values: Price is in upper half of range
            - Negative values: Price is in lower half of range
            - Crossovers: Fisher line crossing signal line indicates potential reversals
            - Extreme values (±3): Overbought/oversold conditions
            - Best used with trend confirmation

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - length (int): Primary lookback length. Default is 9.
    - signal (int): Controls the signal calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``FISHER_9``, ``FISHER_SIGNAL_9``.

Column meaning + practical usage:
    FISHER_9:
        Output component; interpret its level or state using the Description and Formula above.
    FISHER_SIGNAL_9:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['FISHER_9', 'FISHER_SIGNAL_9']
    df[columns] = bta.fisher_transform(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.fisher_transform(df['high'], df['low'])
    df['custom_FISHER_9'] = result['FISHER_9']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.fisher_transform(df['high'], df['low']).add_prefix('fisher_transform_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.fisher_transform()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'FISHER_9']].dropna()

More info:
    https://www.investopedia.com/terms/f/fisher-transform.asp

## Godmode
Name:
    Godmode 3.1 (GODMODE)

Description:
    Pine Script conversion of the "Godmode3.1" oscillator by LazyBear/xSilas/Ni6HTH4wK/SNOW_CITY.
        The indicator combines four normalized components into a composite oscillator:
        TCI, CSI, money-flow pressure, and a Williams-style range component.
        In non-multi mode (default), it follows the script's `tradition(src0)` path:
        average(TCI, MF, RSI) computed on `hlc3`.
        In multi mode, it follows `wt1 = avg(godmode(src0), godmode(src1..src4))` and requires
        four externally supplied exchange source series equivalent to Pine `security()` outputs.

        https://www.tradingview.com/
        Original script title: Godmode3.1

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - channel_length (int): Controls the channel length calculation. Default is 17.
    - average_length (int): Controls the average length calculation. Default is 6.
    - short_length (int): Controls the short length calculation. Default is 4.
    - signal_length (int): Controls the signal length calculation. Default is 6.
    - multi_exchange (bool): Controls the multi exchange calculation. Default is False.
    - bitfinex_source (pandas.Series | None): Controls the bitfinex source calculation. Default is None.
    - bitstamp_source (pandas.Series | None): Controls the bitstamp source calculation. Default is None.
    - binance_source (pandas.Series | None): Controls the binance source calculation. Default is None.
    - coinbase_source (pandas.Series | None): Controls the coinbase source calculation. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``GODMODE_17_6_4_6_TR``, ``GODMODEs_17_6_4_6_TR``, ``GODMODEh_17_6_4_6_TR``, ``GODMODE_CAUTION_17_6_4_6_TR``.

Column meaning + practical usage:
    GODMODE_17_6_4_6_TR:
        Output component; interpret its level or state using the Description and Formula above.
    GODMODEs_17_6_4_6_TR:
        Output component; interpret its level or state using the Description and Formula above.
    GODMODEh_17_6_4_6_TR:
        Output component; interpret its level or state using the Description and Formula above.
    GODMODE_CAUTION_17_6_4_6_TR:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['GODMODE_17_6_4_6_TR', 'GODMODEs_17_6_4_6_TR', 'GODMODEh_17_6_4_6_TR', 'GODMODE_CAUTION_17_6_4_6_TR']
    df[columns] = bta.godmode(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.godmode(df['high'], df['low'], df['close'], df['volume'])
    df['custom_GODMODE_17_6_4_6_TR'] = result['GODMODE_17_6_4_6_TR']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.godmode(df['high'], df['low'], df['close'], df['volume']).add_prefix('godmode_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.godmode()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'GODMODE_17_6_4_6_TR']].dropna()

More info:
    https://www.tradingview.com/

## Heartbeat Momentum
Name:
    Heartbeat Momentum

Description:
    Closed-bar calculations for Heartbeat Momentum - Beta.
    First finite candle on the reference path (one-based): hb_short=5, hb_long=20, hb_spread=20, hb_buy=1, hb_sell=1.

Sources:
    Phi11yT, Pine Script v5, archive 124740, revision 223236 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/mQrHXeIv_Heartbeat%20Momentum%20-%20Beta.pine

Formula:
    Compare the moving average spread to symmetric multiples of its own population deviation.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - short_window (int): Short window in bars. Default is 5.
    - long_window (int): Long window in bars. Default is 20.
    - threshold (float): Comparison level. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hb_short, hb_long, hb_spread, hb_buy, hb_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hb_short', 'hb_long', 'hb_spread', 'hb_buy', 'hb_sell']] = bta.heartbeat_momentum(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.heartbeat_momentum(short_window=7, threshold=1.2, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Inertia
Name:
    Inertia

Description:
    Inertia was developed by Donald Dorsey and was introduced in his article in
        September 1995. It combines the Relative Vigor Index (RVI) with a Least Squares
        Moving Average (LSQRMA) to create a momentum oscillator that attempts to identify
        the "inertia" of price movement.

Formula:
    1. Calculate RVI:
        - Close-Open range smoothed with SWMA
        - High-Low range smoothed with SWMA
        - RVI = Sum(SWMA(Close-Open), rvi_length) / Sum(SWMA(High-Low), rvi_length)
        2. Apply Linear Regression to RVI over 'length' periods
        The indicator is essentially the RVI smoothed by the Least Squares Moving Average.
        Interpretation:
        - Values > 50: Positive inertia (bullish momentum)
        - Values < 50: Negative inertia (bearish momentum)
        - Crossovers of 50 line: Trend changes
        - Best used with trend confirmation

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - rvi_length (int): Controls the rvi length calculation. Default is 14.
    - swma_length (int): Controls the swma length calculation. Default is 4.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``INERTIA_20_14``.

Column meaning + practical usage:
    INERTIA_20_14:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['INERTIA_20_14'] = bta.inertia(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.inertia(df['open'], df['high'], df['low'], df['close'])
    df['custom_inertia'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.inertia(df['open'], df['high'], df['low'], df['close']).rename('inertia_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.inertia()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'INERTIA_20_14']].dropna()

More info:
    https://www.investopedia.com/terms/r/relative_vigor_index.asp

## Intraday Momentum Index
Name:
    Intraday Momentum Index (IMI)

Description:
    The Intraday Momentum Index combines candlestick analysis with relative strength
        index (RSI) principles to measure intraday momentum based on the relationship
        between the open and close prices.

Formula:
    Gain = max(0, Close - Open)  when Close > Open
        Loss = max(0, Open - Close)  when Close < Open
        IMI = 100 * Sum(Gain, length) / (Sum(Gain, length) + Sum(Loss, length))
        Interpretation:
        - Values range from 0 to 100 (similar to RSI)
        - Values > 70: Overbought conditions (strong intraday buying)
        - Values < 30: Oversold conditions (strong intraday selling)
        - Values near 50: Balanced intraday momentum
        - Crossovers of 50 line: Momentum shifts
        Unlike RSI which uses close-to-close changes, IMI uses open-to-close changes,
        making it more sensitive to intraday price action and gap behavior.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pandas.Series): Opening prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``IMI_14``.

Column meaning + practical usage:
    IMI_14:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['IMI_14'] = bta.intraday_momentum_index(df['open'], df['close'])

    # Method 2: Named result and custom column
    result = bta.intraday_momentum_index(df['open'], df['close'])
    df['custom_intraday_momentum_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.intraday_momentum_index(df['open'], df['close']).rename('intraday_momentum_index_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.intraday_momentum_index()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'IMI_14']].dropna()

More info:
    https://www.investopedia.com/terms/i/intraday-momentum-index.asp

## Kaufmans Adaptive Moving Average
Name:
    Kaufman's Adaptive Moving Average (KAMA)

Description:
    Moving average designed to account for market noise or volatility. KAMA
        will closely follow prices when the price swings are relatively small and
        the noise is low. KAMA will adjust when the price swings widen and follow
        prices from a greater distance.

Formula:
    Efficiency Ratio (ER) = abs(Close - Close[window]) / Sum(abs(Close - Close[1]), window)
        Fastest SC = 2 / (pow1 + 1)
        Slowest SC = 2 / (pow2 + 1)
        Smoothing Constant (SC) = [ER * (Fastest SC - Slowest SC) + Slowest SC]²
        KAMA[i] = KAMA[i-1] + SC * (Close[i] - KAMA[i-1])
        This trend-following indicator can be used to identify the overall trend,
        time turning points, and filter price movements.
        Interpretation:
        - KAMA adapts to market volatility automatically
        - In trending markets: KAMA follows price closely
        - In choppy markets: KAMA smooths out noise
        - Price crossing KAMA: Potential trend changes
        - Slope of KAMA: Trend strength

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for window. None is ignored. Both names must agree if set.
    - close (pandas.Series): Closing prices.
    - window (int): Controls the window calculation. Default is 14.
    - pow1 (int): Controls the pow1 calculation. Default is 2.
    - pow2 (int): Controls the pow2 calculation. Default is 30.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``KAMA_14_2_30``.

Column meaning + practical usage:
    KAMA_14_2_30:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['KAMA_14_2_30'] = bta.kaufmans_adaptive_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.kaufmans_adaptive_moving_average(df['close'])
    df['custom_kaufmans_adaptive_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.kaufmans_adaptive_moving_average(df['close']).rename('kaufmans_adaptive_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.kaufmans_adaptive_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'KAMA_14_2_30']].dropna()

More info:
    https://www.investopedia.com/terms/k/kama.asp

## Kdj
Name:
    KDJ Indicator

Description:
    The KDJ indicator, also known as the Random Index, is a technical indicator used
            to analyze market momentum and trend reversals. It is a modification of the
            Stochastic Oscillator with an additional J line that represents the divergence
            of the D value from the K.

Formula:
    Fast K = 100 * (Close - Lowest(Low, length)) / (Highest(High, length) - Lowest(Low, length))
            K = RMA(Fast K, signal)  [Wilder's smoothing]
            D = RMA(K, signal)
            J = 3 * K - 2 * D
            The indicator consists of three lines:
            - K line: Smoothed stochastic value (similar to %K)
            - D line: Smoothed K line (similar to %D)
            - J line: Divergence indicator (3K - 2D) - can exceed 0-100 range
            Interpretation:
            - K > D: Bullish momentum
            - K < D: Bearish momentum
            - J > 100: Extreme overbought
            - J < 0: Extreme oversold
            - J line crossovers provide early signals
            - Popular in Asian markets

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 9.
    - signal (int): Controls the signal calculation. Default is 3.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``K_9_3``, ``D_9_3``, ``J_9_3``.

Column meaning + practical usage:
    K_9_3:
        Output component; interpret its level or state using the Description and Formula above.
    D_9_3:
        Output component; interpret its level or state using the Description and Formula above.
    J_9_3:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['K_9_3', 'D_9_3', 'J_9_3']
    df[columns] = bta.kdj(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.kdj(df['high'], df['low'], df['close'])
    df['custom_K_9_3'] = result['K_9_3']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.kdj(df['high'], df['low'], df['close']).add_prefix('kdj_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'K_9_3']].dropna()

More info:
    https://www.investopedia.com/terms/s/stochasticoscillator.asp

## Know Sure Thing
Name:
    Know Sure Thing (KST)

Description:
    The Know Sure Thing (KST) is a momentum oscillator developed by Martin Pring.
            It is based on the Rate of Change (ROC) of different time periods, which are
            then smoothed and weighted to create a composite momentum indicator.

Formula:
    ROC(n) = 100 * (Close / Close[n] - 1)
            ROCMA1 = SMA(ROC(roc1), sma1)
            ROCMA2 = SMA(ROC(roc2), sma2)
            ROCMA3 = SMA(ROC(roc3), sma3)
            ROCMA4 = SMA(ROC(roc4), sma4)
            KST = 100 * (ROCMA1 + 2*ROCMA2 + 3*ROCMA3 + 4*ROCMA4)
            Signal = SMA(KST, signal)
            The KST uses four different ROC periods, each smoothed with SMA and weighted
            (1x, 2x, 3x, 4x). These weighted values are summed to create the KST line.
            Interpretation:
            - KST > 0: Bullish momentum
            - KST < 0: Bearish momentum
            - KST crossing above Signal: Buy signal
            - KST crossing below Signal: Sell signal
            - Divergences with price: Potential reversals

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - roc1 (int): Controls the roc1 calculation. Default is 10.
    - roc2 (int): Controls the roc2 calculation. Default is 15.
    - roc3 (int): Controls the roc3 calculation. Default is 20.
    - roc4 (int): Controls the roc4 calculation. Default is 30.
    - sma1 (int): Controls the sma1 calculation. Default is 10.
    - sma2 (int): Controls the sma2 calculation. Default is 10.
    - sma3 (int): Controls the sma3 calculation. Default is 10.
    - sma4 (int): Controls the sma4 calculation. Default is 15.
    - signal (int): Controls the signal calculation. Default is 9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``KST``, ``KST_SIGNAL``.

Column meaning + practical usage:
    KST:
        Output component; interpret its level or state using the Description and Formula above.
    KST_SIGNAL:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['KST', 'KST_SIGNAL']
    df[columns] = bta.know_sure_thing(df['close'])

    # Method 2: Named result and individual column access
    result = bta.know_sure_thing(df['close'])
    df['custom_KST'] = result['KST']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.know_sure_thing(df['close']).add_prefix('know_sure_thing_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.know_sure_thing()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'KST']].dropna()

More info:
    https://www.investopedia.com/terms/k/know-sure-thing-kst.asp

## Laguerre Rsi
Name:
    Laguerre RSI (LRSI)

Description:
    The Laguerre RSI is a modified RSI indicator that uses Laguerre
        polynomials to reduce lag and provide earlier signals. It adapts
        to price changes more quickly than the standard RSI while
        maintaining smooth oscillations.

        https://www.tradingview.com/script/3p0QrN5C-Laguerre-RSI/
        https://www.mesasoftware.com/papers/LaguerreFilters.pdf

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - gamma (float): Controls the gamma calculation. Default is 0.5.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``LRSI_14``.

Column meaning + practical usage:
    LRSI_14:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['LRSI_14'] = bta.laguerre_rsi(df['close'])

    # Method 2: Named result and custom column
    result = bta.laguerre_rsi(df['close'])
    df['custom_laguerre_rsi'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.laguerre_rsi(df['close']).rename('laguerre_rsi_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.laguerre_rsi()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'LRSI_14']].dropna()

More info:
    https://www.tradingview.com/script/3p0QrN5C-Laguerre-RSI/
    https://www.mesasoftware.com/papers/LaguerreFilters.pdf

## Larry Williams Proxy Index
Name:
    [Adapted] Larry Williams Proxy Index (LWPI) [Loxx]

Description:
    Values above 50 indicate downward body pressure. Values are not clipped.
    Earliest meaningful default value or event on a dense series: candle 8.

Sources:
    loxx, Pine Script v5, archive 18598, revision 32632.
    https://github.com/renessancek/tradingview_indicators/blob/05fc1f4897bf6ff939e88f493f677d7a3809afa4/indicators/larry_williams_proxy_index_%28lwpi%29_%5Bloxx%5D_adapted.pine

Formula:
    Seed the EMA with the mean of the first length open-minus-close values.
    Divide by Wilder ATR, scale by 50 and add 50.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 8.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns lwpi.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['lwpi']
    df[columns] = bta.larry_williams_proxy_index(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.larry_williams_proxy_index(length=5, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Lbr Three Ten
Name:
    Lbr Three Ten

Description:
    Closed-bar outputs for ka66: LBR-3-10.
    First finite candle on the reference path (one-based):
    lbr_spread=10, lbr_trend=25.

Sources:
    ka66, Pine Script v4, archive 135141, revision 236273.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/xql9c4F7_ka66_%20LBR-3-10.pine

Formula:
    Three minus ten bar simple average with a trailing signal average.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 16.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns lbr_spread, lbr_trend.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['lbr_spread', 'lbr_trend']
    df[columns] = bta.lbr_three_ten(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.lbr_three_ten(length=18, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Logistic Equation
Name:
    Logistic Equation

Description:
    Closed-bar calculations for Function - Logistic Equation.
    First finite candle on the reference path (one-based): logistic_positive=15, logistic_negative=15, logistic_upper=1, logistic_lower=1.

Sources:
    RicardoSantos, Pine Script v4, archive 95954, revision 187521 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/HSpQnBax_Function%20-%20Logistic%20Equation.pine

Formula:
    Apply the logistic transform in both directions to lagged price change using trailing range as capacity.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns logistic_positive, logistic_negative, logistic_upper, logistic_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['logistic_positive', 'logistic_negative', 'logistic_upper', 'logistic_lower']] = bta.logistic_equation(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.logistic_equation(length=17, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Ma Streak
Name:
    MA Streak Indicator

Description:
    Counts consecutive bars that a chosen moving average has risen or fallen,
        returning positive values for up-streaks and negative values for down-streaks.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - matype (int): Controls the matype calculation. Default is 1.
    - volume (pandas.Series | None): Traded volume. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``MA_STREAK_10_1``.

Column meaning + practical usage:
    MA_STREAK_10_1:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['MA_STREAK_10_1'] = bta.ma_streak(df['close'])

    # Method 2: Named result and custom column
    result = bta.ma_streak(df['close'])
    df['custom_ma_streak'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.ma_streak(df['close']).rename('ma_streak_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.ma_streak()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'MA_STREAK_10_1']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Momentum
Name:
    Momentum

Description:
    The Momentum indicator measures the amount that a security's price has changed over
        a given time period. It simply shows the difference between the current price and
        the price "n" periods ago.
        It is one of the simplest momentum indicators to use and understand. The momentum
        indicator can be used as a trend-following oscillator similar to the Moving Average
        Convergence Divergence (MACD). When used this way, buy signals are generated when
        the indicator crosses above zero, and sell signals when it crosses below zero.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``MOM_10``.

Column meaning + practical usage:
    MOM_10:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['MOM_10'] = bta.momentum(df['close'])

    # Method 2: Named result and custom column
    result = bta.momentum(df['close'])
    df['custom_momentum'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.momentum(df['close']).rename('momentum_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.momentum()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'MOM_10']].dropna()

More info:
    https://www.investopedia.com/terms/m/momentum.asp

## Momentum Acceleration
Name:
    Momentum Acceleration

Description:
    Closed-bar outputs for Momentum and Acceleration.
    First finite candle on the reference path (one-based):
    ma_velocity=11, ma_acceleration=21.

Sources:
    animecummer, Pine Script v5, archive 5388, revision 5407.
    https://www.tradingview.com/script/kGuSqfpe-Momentum-and-Acceleration/

Formula:
    First and second lagged differences of price, volume or their product divided by the time step.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 10.
    - mode (str): One of price, volume or product. Default is 'price'.
    - scale (bool): Divide each difference by length. Default is True.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ma_velocity, ma_acceleration.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['ma_velocity', 'ma_acceleration']
    df[columns] = bta.momentum_acceleration(df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.momentum_acceleration(length=12, mode='product', scale=False, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Momentum Divergence
Name:
    Momentum Divergence

Description:
    Calculates close-based momentum, overlays Bollinger Bands to highlight
        overbought/oversold momentum extremes, and flags potential divergence
        signals when price makes new highs/lows.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - mom_length (int): Controls the mom length calculation. Default is 10.
    - bb_length (int): Controls the bb length calculation. Default is 20.
    - bb_dev (float): Controls the bb dev calculation. Default is 2.0.
    - lookback (int): Controls the lookback calculation. Default is 30.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``momentum_divergence_mom``, ``momentum_divergence_upperb``, ``momentum_divergence_lowerb``, ``momentum_divergence_buy``, ``momentum_divergence_sell``, ``momentum_divergence_coh``, ``momentum_divergence_col``.

Column meaning + practical usage:
    momentum_divergence_mom:
        Output component; interpret its level or state using the Description and Formula above.
    momentum_divergence_upperb:
        Output component; interpret its level or state using the Description and Formula above.
    momentum_divergence_lowerb:
        Output component; interpret its level or state using the Description and Formula above.
    momentum_divergence_buy:
        Output component; interpret its level or state using the Description and Formula above.
    momentum_divergence_sell:
        Output component; interpret its level or state using the Description and Formula above.
    momentum_divergence_coh:
        Output component; interpret its level or state using the Description and Formula above.
    momentum_divergence_col:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['momentum_divergence_mom', 'momentum_divergence_upperb', 'momentum_divergence_lowerb', 'momentum_divergence_buy', 'momentum_divergence_sell', 'momentum_divergence_coh', 'momentum_divergence_col']
    df[columns] = bta.momentum_divergence(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.momentum_divergence(df['high'], df['low'], df['close'])
    df['custom_momentum_divergence_mom'] = result['momentum_divergence_mom']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.momentum_divergence(df['high'], df['low'], df['close']).add_prefix('momentum_divergence_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'momentum_divergence_upperb', 'momentum_divergence_lowerb']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Momentum Pinball
Name:
    Momentum Pinball

Description:
    Closed-bar outputs for Momentum Pinball.
    First finite candle on the reference path (one-based):
    pinball=5.
    Event or state columns: pinball_buy, pinball_sell.

Sources:
    STOPLOZS, Pine Script v4, archive 110721, revision 205730.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/X9zMa5Fn_Momentum%20Pinball.pine

Formula:
    RSI of percentage momentum with 30 and 70 setup levels.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - roc_length (int): Roc length in bars. Default is 1.
    - length (int): Length in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pinball, pinball_buy, pinball_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['pinball', 'pinball_buy', 'pinball_sell']
    df[columns] = bta.momentum_pinball(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.momentum_pinball(roc_length=3, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Momentum Score
Name:
    Momentum Score

Description:
    Closed-bar outputs for Momentum Score.
    First finite candle on the reference path (one-based):
    mom_score=13.

Sources:
    AlexanderRios, Pine Script v5, archive 4813, revision 4827.
    https://www.tradingview.com/script/ktTB3cp9/

Formula:
    Weighted sum of four percentage rates of change.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - first (int): First in bars. Default is 1.
    - second (int): Second in bars. Default is 3.
    - third (int): Third in bars. Default is 6.
    - fourth (int): Fourth in bars. Default is 12.
    - w1 (float): W1 coefficient. Default is 12.0.
    - w2 (float): W2 coefficient. Default is 4.0.
    - w3 (float): W3 coefficient. Default is 2.0.
    - w4 (float): W4 coefficient. Default is 1.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mom_score.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['mom_score']
    df[columns] = bta.momentum_score(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.momentum_score(first=3, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Moving Average Contrarian Indicator
Name:
    Moving Average Contrarian Indicator

Description:
    Closed-bar calculations for Moving Average Contrarian Indicator.
    First finite candle on the reference path (one-based): maci=41, maci_mean=80.

Sources:
    LeafAlgo, Pine Script v5, archive 1420, revision 1421 (MPL-2.0).
    https://www.tradingview.com/script/T9QXtBlL-Moving-Average-Contrarian-Indicator/

Formula:
    Rescale close minus its moving average to 0–100 over the trailing distance range, then average.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 40.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns maci, maci_mean.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['maci', 'maci_mean']] = bta.moving_average_contrarian_indicator(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.moving_average_contrarian_indicator(length=43, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Moving Average Convergence Divergence
Name:
    Moving Average Convergence Divergence (MACD)

Description:
    MACD is a trend-following momentum indicator that shows the relationship
            between two moving averages of a security's price. The MACD is calculated
            by subtracting the long-term EMA from the short-term EMA. A signal line
            (EMA of MACD) is then plotted on top of the MACD line, which can act as
            a trigger for buy and sell signals.
            Components:
            - MACD Line: Difference between fast EMA and slow EMA
            - Signal Line: EMA of MACD line
            - Histogram: MACD line - Signal line
            Trading signals:
            - Bullish: MACD crosses above signal line
            - Bearish: MACD crosses below signal line
            - Divergence: Price makes new highs/lows but MACD doesn't

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - fast (int): Controls the fast calculation. Default is 12.
    - slow (int): Controls the slow calculation. Default is 26.
    - signal (int): Controls the signal calculation. Default is 9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``MACD_12_26_9``, ``MACDs_12_26_9``, ``MACDh_12_26_9``.

Column meaning + practical usage:
    MACD_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.
    MACDs_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.
    MACDh_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['MACD_12_26_9', 'MACDs_12_26_9', 'MACDh_12_26_9']
    df[columns] = bta.moving_average_convergence_divergence(df['close'])

    # Method 2: Named result and individual column access
    result = bta.moving_average_convergence_divergence(df['close'])
    df['custom_MACD_12_26_9'] = result['MACD_12_26_9']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.moving_average_convergence_divergence(df['close']).add_prefix('moving_average_convergence_divergence_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.moving_average_convergence_divergence()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'MACD_12_26_9']].dropna()

More info:
    https://www.investopedia.com/terms/m/macd.asp

## Moving Average Convergence Divergence Leader
Apply offset shifting and NaN filling to indicator results.

Standard post-processing applied to all indicator results.

Args:
    series (pd.Series): Indicator result Series
    offset (int): Number of periods to shift (default: 0)
    fillna (float | str | None): NaN fill method:
        - None: Keep NaN (default)
        - float: Fill with specific value
        - 'ffill': Forward fill
        - 'bfill': Backward fill

Returns:
    pd.Series: Processed Series with offset and fills applied

Examples:
    result = calculate_rsi(close, length=14)
    result = apply_offset_and_fill(result, offset=1, fillna=None)

## Moving Average Convergence Divergence V
Calculate Exponential Moving Average (EMA).

Uses the standard pandas ewm() function with adjust=False,
which matches traditional EMA behavior.

Args:
    series (pd.Series): Input price series
    span (int): EMA span/period (related to alpha = 2/(span+1))

Returns:
    pd.Series: EMA values

Examples:
    close = pd.Series([100, 102, 101, 105, 108])
    ema_12 = calculate_ema(close, span=12)

## Percentage Price Oscillator
Name:
    Percentage Price Oscillator (PPO)

Description:
    The Percentage Price Oscillator (PPO) is a momentum oscillator that measures
            the difference between two EMAs as a percentage of the slow EMA. It's similar
            to MACD but expressed in percentage terms, making it easier to compare across
            different securities or time periods.

Formula:
    PPO = ((Fast EMA - Slow EMA) / Slow EMA) * 100
            Signal = EMA(PPO, signal_period)
            Histogram = PPO - Signal
            The PPO helps identify:
            - Trend direction: Positive values indicate uptrend, negative indicate downtrend
            - Momentum strength: Larger absolute percentages indicate stronger momentum
            - Signal crossovers: PPO crossing above/below signal line generates trading signals

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - fast (int): Controls the fast calculation. Default is 12.
    - slow (int): Controls the slow calculation. Default is 26.
    - signal (int): Controls the signal calculation. Default is 9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``PPO_12_26_9``, ``PPOs_12_26_9``, ``PPOh_12_26_9``.

Column meaning + practical usage:
    PPO_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.
    PPOs_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.
    PPOh_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['PPO_12_26_9', 'PPOs_12_26_9', 'PPOh_12_26_9']
    df[columns] = bta.percentage_price_oscillator(df['close'])

    # Method 2: Named result and individual column access
    result = bta.percentage_price_oscillator(df['close'])
    df['custom_PPO_12_26_9'] = result['PPO_12_26_9']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.percentage_price_oscillator(df['close']).add_prefix('percentage_price_oscillator_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.percentage_price_oscillator()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'PPO_12_26_9']].dropna()

More info:
    https://www.investopedia.com/terms/p/ppo.asp

## Percentage Volume Oscillator
Name:
    Percentage Volume Oscillator (PVO)

Description:
    The Percentage Volume Oscillator (PVO) is a momentum oscillator for volume that
            measures the difference between two EMAs of volume as a percentage of the slow EMA.
            It's the volume equivalent of the PPO (Percentage Price Oscillator).

Formula:
    PVO = ((Fast EMA Volume - Slow EMA Volume) / Slow EMA Volume) * 100
            Signal = EMA(PVO, signal_period)
            Histogram = PVO - Signal
            The PVO helps identify:
            - Volume trends: Positive values indicate increasing volume, negative indicate decreasing
            - Volume momentum: Larger absolute values indicate stronger volume changes
            - Potential price moves: Volume often precedes price movements

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - volume (pandas.Series): Traded volume.
    - fast (int): Controls the fast calculation. Default is 12.
    - slow (int): Controls the slow calculation. Default is 26.
    - signal (int): Controls the signal calculation. Default is 9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``PVO_12_26_9``, ``PVOs_12_26_9``, ``PVOh_12_26_9``.

Column meaning + practical usage:
    PVO_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.
    PVOs_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.
    PVOh_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['PVO_12_26_9', 'PVOs_12_26_9', 'PVOh_12_26_9']
    df[columns] = bta.percentage_volume_oscillator(df['volume'])

    # Method 2: Named result and individual column access
    result = bta.percentage_volume_oscillator(df['volume'])
    df['custom_PVO_12_26_9'] = result['PVO_12_26_9']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.percentage_volume_oscillator(df['volume']).add_prefix('percentage_volume_oscillator_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'PVO_12_26_9']].dropna()

More info:
    https://www.investopedia.com/terms/p/pvo.asp
            https://www.tradingview.com/script/DdT7MmPa/

## Percentile Mean Reversion
Name:
    Percentile Mean Reversion Oscillator

Description:
    An adaptive oscillator that identifies mean reversion opportunities using
        percentile normalization. The indicator measures how far price has deviated
        from a reference level (typically close price or a moving average) and
        normalizes this deviation by the 99th percentile of historical deviations.
        This creates a scale-independent oscillator that adapts to market conditions
        and volatility. It naturally oscillates around zero, making it ideal for
        mean reversion strategies.

        Key Features:
        - Percentile-normalized for scale independence
        - Adapts automatically to volatility
        - Oscillates around zero (mean-reverting)
        - Multiple smoothing options (EMA, SMA, Hull MA)
        - Clear overbought/oversold levels
        - Works on any timeframe and asset class
        Interpretation:
        - oscillator: Deviation from reference (-1 to 1 typical range)
        - signal_buy: Crossover below -threshold (oversold condition)
        - signal_sell: Crossover above +threshold (overbought condition)
        - extreme_oversold: Below -1.0 (strong mean reversion signal)
        - extreme_overbought: Above +1.0 (strong mean reversion signal)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - reference (pandas.Series | None): Controls the reference calculation. Default is None.
    - percentile_window (int): Controls the percentile window calculation. Default is 1000.
    - percentile_level (int): Controls the percentile level calculation. Default is 99.
    - momentum_lookback (int): Controls the momentum lookback calculation. Default is 15.
    - smoothing_type (str): Controls the smoothing type calculation. Default is 'ema'.
    - smoothing_period (int): Controls the smoothing period calculation. Default is 10.
    - threshold (float): Controls the threshold calculation. Default is 0.5.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``oscillator``, ``signal_buy``, ``signal_sell``, ``extreme_oversold``, ``extreme_overbought``.

Column meaning + practical usage:
    oscillator:
        Output component; interpret its level or state using the Description and Formula above.
    signal_buy:
        Output component; interpret its level or state using the Description and Formula above.
    signal_sell:
        Output component; interpret its level or state using the Description and Formula above.
    extreme_oversold:
        Output component; interpret its level or state using the Description and Formula above.
    extreme_overbought:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['oscillator', 'signal_buy', 'signal_sell', 'extreme_oversold', 'extreme_overbought']
    df[columns] = bta.percentile_mean_reversion(df['close'])

    # Method 2: Named result and individual column access
    result = bta.percentile_mean_reversion(df['close'])
    df['custom_oscillator'] = result['oscillator']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.percentile_mean_reversion(df['close']).add_prefix('percentile_mean_reversion_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.percentile_mean_reversion()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: select rows where signal_buy is active
    signals = df.loc[df['signal_buy'].fillna(False)]

More info:
    - Percentile-based normalization: Statistical signal processing
        - Mean reversion theory: Financial mathematics
        - Hull Moving Average: https://en.wikipedia.org/wiki/Hull_moving_average

## Polychromatic Momentum
Name:
    Polychromatic Momentum

Description:
    Closed-bar outputs for Basic Polychromatic Momentum Indicator.
    First finite candle on the reference path (one-based):
    pmi=30.

Sources:
    sentello88, Pine Script v4, archive 1664, revision 1665.
    https://www.tradingview.com/script/otxlcLj0-Basic-Polychromatic-Momentum-Indicator/

Formula:
    Average momentum adjusted by its change over the same lag.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - smoothing (int): Smoothing in bars. Default is 2.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pmi.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['pmi']
    df[columns] = bta.polychromatic_momentum(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.polychromatic_momentum(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Pretty Good Oscillator
Name:
    Pretty Good Oscillator (PGO)

Description:
    Measures how far the close is from its SMA in ATR units, highlighting
        potential breakout conditions.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``pgo``.

Column meaning + practical usage:
    pgo:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['pgo'] = bta.pretty_good_oscillator(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.pretty_good_oscillator(df['high'], df['low'], df['close'])
    df['custom_pretty_good_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.pretty_good_oscillator(df['high'], df['low'], df['close']).rename('pretty_good_oscillator_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'pgo']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Price Acceleration Momentum
Name:
    Price Acceleration Momentum

Description:
    Closed-bar outputs for Price Acceleration Momentum [PAM].
    First finite candle on the reference path (one-based):
    pam=51.

Sources:
    dardygook, Pine Script v4, archive 83526, revision 172216.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/44yUlsUB_Price%20Acceleration%20Momentum%20%5BPAM%5D.pine

Formula:
    Smoothed triple RSI centered at 50.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - smoothing (int): Smoothing in bars. Default is 9.
    - mode (str): One of ema, sma, wma or rma. Default is 'rma'.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pam.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['pam']
    df[columns] = bta.price_acceleration_momentum(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.price_acceleration_momentum(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Price Change Sentiment Index
Name:
    Price Change Sentiment Index [tradeviZion]

Description:
    A gap can saturate the score. Zero ranges invalidate the affected windows.
    Earliest meaningful default value or event on a dense series: candle 4.

Sources:
    TradeVizion, Pine Script v6, archive 111615, revision 206836.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/Y7fvCql7_Price%20Change%20Sentiment%20Index%20%5BtradeviZion%5D.pine

Formula:
    Scale the close change by the current candle range, map it around 50, clip to 0
    through 100 and average.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - smooth (int): Smoothing window. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns price_sentiment.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['price_sentiment']
    df[columns] = bta.price_change_sentiment_index(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.price_change_sentiment_index(smooth=7, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Projection Oscillator
Name:
    Projection Oscillator (PO)

Description:
    The Projection Oscillator measures the percentage deviation of price
            from its linear regression trend line. It helps identify overbought
            and oversold conditions relative to the trend.

            Technical Analysis of Stock Trends by Edwards & Magee

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``PO_14``.

Column meaning + practical usage:
    PO_14:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['PO_14'] = bta.projection_oscillator(df['close'])

    # Method 2: Named result and custom column
    result = bta.projection_oscillator(df['close'])
    df['custom_projection_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.projection_oscillator(df['close']).rename('projection_oscillator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.projection_oscillator()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'PO_14']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Psychological Line
Name:
    Psychological Line (PSL)

Description:
    Measures the percentage of bullish bars in a rolling window. By default, a
    bar is bullish when close rises versus ``drift`` bars earlier. When ``open_``
    is supplied, a bar is bullish when close is above that bar's open. Values
    range from 0 to ``scalar``; higher values indicate more frequent advances.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Closing prices.
    - length (int): Rolling observation window. Default is 12.
    - scalar (float): Output scale. Default is 100.0.
    - drift (int): Close-to-close comparison lag when ``open_`` is omitted. Default is 1.
    - open_ (pd.Series | None): Optional opening prices used for intrabar comparisons.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive.
    - prefix (str): Optional prefix for the output name.

Returns:
    pd.Series: Psychological Line values named ``psl`` (or ``{prefix}_psl``).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df['psl'] = bta.psychological_line(df['close'], length=12)

    # Method 2: Named result and custom column
    result = bta.psychological_line(df['close'], length=12)
    df['custom_psychological_line'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.psychological_line(df['close'], length=12).rename('psychological_line_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'psl']].dropna()

More info:
    Common Psychological Line definition: percentage of advancing periods in a lookback window.

## Qualitative Quantitative Estimation
Apply offset/fill handling across all columns of a DataFrame result.

Args:
    frame (pd.DataFrame): Result DataFrame to normalize.
    offset (int): Period shift applied to every column.
    fillna (bool | float | str | None): Fill directive shared across columns.
    string_columns (Iterable[str] | None): Columns that should use string defaults
        when fillna is True. When None, object dtype columns are treated as strings.

Returns:
    pd.DataFrame: Processed DataFrame.

## Rate Of Change
Name:
    Rate of Change (ROC)

Description:
    The Rate of Change (ROC) is a momentum oscillator that measures the percentage
            change in price between the current price and the price n periods ago.

Formula:
    ROC is used to identify the speed at which prices are changing. Positive values
            indicate upward momentum, while negative values indicate downward momentum.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for period. None is ignored. Both names must agree if set.
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 21.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``ROC_21``.

Column meaning + practical usage:
    ROC_21:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['ROC_21'] = bta.rate_of_change(df['close'])

    # Method 2: Named result and custom column
    result = bta.rate_of_change(df['close'])
    df['custom_rate_of_change'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.rate_of_change(df['close']).rename('rate_of_change_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.rate_of_change()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'ROC_21']].dropna()

More info:
    https://www.investopedia.com/terms/r/rateofchange.asp

## Ravi Fx Fisher
Name:
    Ravi Fx Fisher

Description:
    Closed-bar outputs for RAVI FX Fisher [Loxx].
    First finite candle on the reference path (one-based):
    ravi_fisher=49.

Sources:
    loxx, Pine Script v5, archive 3909, revision 3922.
    https://www.tradingview.com/script/jV9rqvC9-RAVI-FX-Fisher-Loxx/

Formula:
    Hyperbolic tangent of percentage WMA spread scaled by fast to slow ATR.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Default is 4.
    - slow (int): Slow in bars. Default is 49.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ravi_fisher.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['ravi_fisher']
    df[columns] = bta.ravi_fx_fisher(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.ravi_fx_fisher(fast=6, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Regression Slope Oscillator
Name:
    Regression Slope Oscillator [BigBeluga]

Description:
    Pine Script conversion of "Regression Slope Oscillator [BigBeluga]".
        The indicator computes multiple log-regression slopes across a configurable
        length range, averages them into a single oscillator, and applies a signal-line
        moving average for reversal detection.

        Key Features:
        - Multi-length log-regression slope sampling
        - Averaged oscillator across range [min_range .. max_range] with step spacing
        - Signal line smoothing for crossover-based reversals
        - Up/Down reversal flags with polarity filter around zero

        Based on TradingView script:
        "Regression Slope Oscillator [BigBeluga]"

Formula:
    - For each length in [min_range, max_range] by `step`:
        compute slope of linear regression on log(close), then multiply by -1
        - oscillator = average of all per-length slopes
        - signal = SMA(oscillator, signal_line)
        - reversal_down when oscillator crosses under signal and oscillator > 0
        - reversal_up when oscillator crosses over signal and oscillator < 0

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - max_range (int): Controls the max range calculation. Default is 100.
    - min_range (int): Controls the min range calculation. Default is 10.
    - step (int): Controls the step calculation. Default is 5.
    - signal_line (int): Controls the signal line calculation. Default is 7.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``rso_oscillator_10_100_5_7``, ``rso_signal_10_100_5_7``, ``rso_reversal_up_10_100_5_7``, ``rso_reversal_down_10_100_5_7``.

Column meaning + practical usage:
    rso_oscillator_10_100_5_7:
        Output component; interpret its level or state using the Description and Formula above.
    rso_signal_10_100_5_7:
        Output component; interpret its level or state using the Description and Formula above.
    rso_reversal_up_10_100_5_7:
        Output component; interpret its level or state using the Description and Formula above.
    rso_reversal_down_10_100_5_7:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['rso_oscillator_10_100_5_7', 'rso_signal_10_100_5_7', 'rso_reversal_up_10_100_5_7', 'rso_reversal_down_10_100_5_7']
    df[columns] = bta.regression_slope_oscillator(df['close'])

    # Method 2: Named result and individual column access
    result = bta.regression_slope_oscillator(df['close'])
    df['custom_rso_oscillator_10_100_5_7'] = result['rso_oscillator_10_100_5_7']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.regression_slope_oscillator(df['close']).add_prefix('regression_slope_oscillator_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.regression_slope_oscillator()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'rso_oscillator_10_100_5_7']].dropna()

More info:
    - Pine logic from: interesting_pinescripts/regression_slope_oscillator.pine
        Remark:
        This script does not depend on external Pine libraries for its core math,
        so value parity is primarily driven by source data/timeframe alignment.

## Relative Momentum Index
Name:
    Relative Momentum Index (RMI)

Description:
    An RSI-style oscillator that applies the RSI formula to momentum
            (close - close[mom]) instead of price changes.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - mom (int): Controls the mom calculation. Default is 5.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``RMI_20_5``.

Column meaning + practical usage:
    RMI_20_5:
        Output component; interpret its level or state using the Description and Formula above.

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

More info:
    Repository-specific implementation; see this module for calculation details.

## Relative Strength Index
Name:
    Relative Strength Index (RSI)

Description:
    RSI measures the magnitude of recent price changes to evaluate overbought or oversold
            conditions in the price of a stock or other asset. This implementation follows
            the pandas-ta library approach, which uses EWM (Exponential Weighted Moving Average)
            with alpha=1/period and adjusted weights.
            The RSI oscillates between 0 and 100. Traditionally, readings above 70 indicate
            overbought conditions, while readings below 30 indicate oversold conditions.

Formula:
    1. Calculate price changes: delta = close - close[t - drift]
            2. Separate gains (positive deltas) and losses (negative deltas)
            3. Average gains and losses using adjusted EWM(alpha=1/period)
            4. RSI = 100 * avg_gain / (avg_gain + avg_loss)

    By default, uses adjusted exponential weights, with no future observations. This
    differs from the simple-average seed and recursive update of classic
    Wilder RSI. A gap also invalidates the difference drift bars later.
    Missing differences do not count toward the minimum period. After
    warm-up they retain the previous estimate while weights age.
    With the default scalar, gains only give 100, losses only give 0,
    and a completely flat series stays undefined unless filled.

Parameters:
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for period. None is ignored. Both names must agree if set.
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 14.
    - scalar (float): Controls the scalar calculation. Default is 100.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (float): Optional missing-value fill directive. Default is None.
    - tradingview (bool): Seed gains and losses with their first period valid differences, then use Wilder smoothing without aging gaps. Default is False.
    - drift (int): Positive bar distance between closes. Default is 1.

Returns:
    pd.Series: Values named ``RSI_14`` by default, or e.g. ``RSI_14_D5`` for drift 5.

Column meaning + practical usage:
    RSI_14:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['RSI_14'] = bta.relative_strength_index(df['close'])

    # Method 2: Named result and custom column
    result = bta.relative_strength_index(df['close'])
    df['custom_relative_strength_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.relative_strength_index(df['close']).rename('relative_strength_index_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'RSI_14']].dropna()

More info:
    https://www.investopedia.com/terms/r/rsi.asp
            https://github.com/twopirllc/pandas-ta/blob/main/pandas_ta/momentum/rsi.py

## Relative Strength Index Exponential
Name:
    Relative Strength Index Exponential (RSX)

Description:
    Jurik-style smoothed RSI implementation (aka RSX) that reduces noise
        while preserving responsiveness.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``rsx``.

Column meaning + practical usage:
    rsx:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['rsx'] = bta.relative_strength_index_exponential(df['close'])

    # Method 2: Named result and custom column
    result = bta.relative_strength_index_exponential(df['close'])
    df['custom_relative_strength_index_exponential'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.relative_strength_index_exponential(df['close']).rename('relative_strength_index_exponential_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.relative_strength_index_exponential()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'rsx']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Relative Vigor Index
Name:
    Relative Vigor Index (RVI)

Description:
    The Relative Vigor Index (RVI) measures the tendency of prices to close higher
        than they open in uptrends and to close lower in downtrends. It applies a
        Symmetrically Weighted Moving Average (SWMA) to both the close-open range and
        the high-low range, then computes their rolling sums to produce the oscillator.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - swma_length (int): Controls the swma length calculation. Default is 4.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``RVI_14_4``, ``RVISIGNAL_14_4``.

Column meaning + practical usage:
    RVI_14_4:
        Output component; interpret its level or state using the Description and Formula above.
    RVISIGNAL_14_4:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['RVI_14_4', 'RVISIGNAL_14_4']
    df[columns] = bta.relative_vigor_index(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.relative_vigor_index(df['open'], df['high'], df['low'], df['close'])
    df['custom_RVI_14_4'] = result['RVI_14_4']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.relative_vigor_index(df['open'], df['high'], df['low'], df['close']).add_prefix('relative_vigor_index_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.relative_vigor_index()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'RVI_14_4']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Roc Alert
Name:
    Roc Alert

Description:
    Closed-bar calculations for ROC Alert [Gu5].
    First finite candle on the reference path (one-based): roca_value=5, roca_up=1, roca_down=1, roca_any=1.

Sources:
    gu5tavo71, Pine Script v4, archive 99178, revision 191472 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/KvX3zVVE_ROC%20Alert%20%5BGu5%5D.pine

Formula:
    Detect ROC crossing above the positive threshold or below its negative counterpart.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 4.
    - threshold (float): Comparison level. Default is 1.5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns roca_value, roca_up, roca_down, roca_any.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['roca_value', 'roca_up', 'roca_down', 'roca_any']] = bta.roc_alert(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.roc_alert(length=7, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Roc Screener
Name:
    Roc Screener

Description:
    Closed-bar calculations for Custom ROC Screener.
    First finite candle on the reference path (one-based): rocs_value=196, rocs_signal=1.

Sources:
    Tensera, Pine Script v6, archive 92308, revision 182976 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/DX4g0ylv_Custom%20ROC%20Screener.pine

Formula:
    Test whether percentage ROC reaches the sum of the two thresholds.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 195.
    - threshold (float): Comparison level. Default is 1.0.
    - extra_points (float): Additional percentage points. Default is 5.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rocs_value, rocs_signal.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rocs_value', 'rocs_signal']] = bta.roc_screener(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.roc_screener(length=198, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Root Derivation Loop
Name:
    Root Deviation Loop | Lyro RS

Description:
    Pine Script conversion of "Root Deviation Loop | Lyro RS".
        The indicator combines an RMSD-Bollinger regime, an RMSD For-Loop regime,
        and a Combined Signal mode to produce persistent long/short trend states.

        Key Features:
        - RMSD envelope around selectable moving-average benchmark
        - For-Loop trend pressure score from RMSD-weighted source
        - Three signal modes: Bollinger Bands, For Loop, Combined Signal
        - Persistent state scoring with crossover-triggered long/short flips

        Based on TradingView script:
        "Root Deviation Loop | Lyro RS"

Formula:
    - avg_bb = MA(source, rmsd_length_bb), rmsd_value = RMSD(source, avg_bb, rmsd_length_bb)
        - bb_upper/lower = avg_bb +/- rmsd_value * multipliers
        - rmsd_w_src = MA(source * rmsd2, rmsd_length_fl) / MA(rmsd2, rmsd_length_fl)
        where rmsd2 = RMSD(source, avg_fl, rmsd_length_fl)
        - rmsd_fl = sum_{i=loop_from..loop_to}(+1 if rmsd_w_src > rmsd_w_src[i] else -1)
        - bb_score / fl_score / combined_signal update on crossover events
        - score follows selected signal mode and persists between events

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - signal_mode (str): Controls the signal mode calculation. Default is 'Bollinger Bands'.
    - ma_benchmark_type_bb (str): Controls the ma benchmark type bb calculation. Default is 'EMA'.
    - rmsd_length_bb (int): Controls the rmsd length bb calculation. Default is 20.
    - rmsd_multp (float): Controls the rmsd multp calculation. Default is 1.4.
    - rmsd_multn (float): Controls the rmsd multn calculation. Default is 1.0.
    - ma_benchmark_type_fl (str): Controls the ma benchmark type fl calculation. Default is 'ALMA'.
    - rmsd_length_fl (int): Controls the rmsd length fl calculation. Default is 10.
    - loop_from (int): Controls the loop from calculation. Default is 10.
    - loop_to (int): Controls the loop to calculation. Default is 60.
    - threshold_long_fl (float): Controls the threshold long fl calculation. Default is 23.0.
    - threshold_short_fl (float): Controls the threshold short fl calculation. Default is 3.0.
    - threshold_long_combined (float): Controls the threshold long combined calculation. Default is 0.0.
    - threshold_short_combined (float): Controls the threshold short combined calculation. Default is 0.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``rdl_score_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_bb_score_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_fl_score_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_combined_signal_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_c_signal_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_bb_upper_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_bb_basis_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_bb_lower_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_fl_value_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_fl_threshold_long_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_fl_threshold_short_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_long_signal_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_short_signal_bollinger_bands_20_1.4_1_10_10_60``.

Column meaning + practical usage:
    rdl_score_bollinger_bands_20_1.4_1_10_10_60:
        Output component; interpret its level or state using the Description and Formula above.
    rdl_bb_score_bollinger_bands_20_1.4_1_10_10_60:
        Output component; interpret its level or state using the Description and Formula above.
    rdl_fl_score_bollinger_bands_20_1.4_1_10_10_60:
        Output component; interpret its level or state using the Description and Formula above.
    rdl_combined_signal_bollinger_bands_20_1.4_1_10_10_60:
        Output component; interpret its level or state using the Description and Formula above.
    rdl_c_signal_bollinger_bands_20_1.4_1_10_10_60:
        Output component; interpret its level or state using the Description and Formula above.
    rdl_bb_upper_bollinger_bands_20_1.4_1_10_10_60:
        Output component; interpret its level or state using the Description and Formula above.
    rdl_bb_basis_bollinger_bands_20_1.4_1_10_10_60:
        Output component; interpret its level or state using the Description and Formula above.
    rdl_bb_lower_bollinger_bands_20_1.4_1_10_10_60:
        Output component; interpret its level or state using the Description and Formula above.
    rdl_fl_value_bollinger_bands_20_1.4_1_10_10_60:
        Output component; interpret its level or state using the Description and Formula above.
    rdl_fl_threshold_long_bollinger_bands_20_1.4_1_10_10_60:
        Output component; interpret its level or state using the Description and Formula above.
    rdl_fl_threshold_short_bollinger_bands_20_1.4_1_10_10_60:
        Output component; interpret its level or state using the Description and Formula above.
    rdl_long_signal_bollinger_bands_20_1.4_1_10_10_60:
        Output component; interpret its level or state using the Description and Formula above.
    rdl_short_signal_bollinger_bands_20_1.4_1_10_10_60:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['rdl_score_bollinger_bands_20_1.4_1_10_10_60', 'rdl_bb_score_bollinger_bands_20_1.4_1_10_10_60', 'rdl_fl_score_bollinger_bands_20_1.4_1_10_10_60', 'rdl_combined_signal_bollinger_bands_20_1.4_1_10_10_60', 'rdl_c_signal_bollinger_bands_20_1.4_1_10_10_60', 'rdl_bb_upper_bollinger_bands_20_1.4_1_10_10_60', 'rdl_bb_basis_bollinger_bands_20_1.4_1_10_10_60', 'rdl_bb_lower_bollinger_bands_20_1.4_1_10_10_60', 'rdl_fl_value_bollinger_bands_20_1.4_1_10_10_60', 'rdl_fl_threshold_long_bollinger_bands_20_1.4_1_10_10_60', 'rdl_fl_threshold_short_bollinger_bands_20_1.4_1_10_10_60', 'rdl_long_signal_bollinger_bands_20_1.4_1_10_10_60', 'rdl_short_signal_bollinger_bands_20_1.4_1_10_10_60']
    df[columns] = bta.root_derivation_loop(df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.root_derivation_loop(df['close'], df['volume'])
    df['custom_rdl_score_bollinger_bands_20_1.4_1_10_10_60'] = result['rdl_score_bollinger_bands_20_1.4_1_10_10_60']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.root_derivation_loop(df['close'], df['volume']).add_prefix('root_derivation_loop_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'rdl_bb_upper_bollinger_bands_20_1.4_1_10_10_60', 'rdl_bb_lower_bollinger_bands_20_1.4_1_10_10_60']].dropna()

More info:
    - Pine logic from: interesting_pinescripts/root_derivation_loop.pine
        Remark:
        The original Pine script imports `LyroRS/LMAs/1` for moving-average calculations.
        This Python port reproduces the logic with local approximations of those MA variants.
        Small numeric differences can occur (notably in `rdl_fl_value`) when the imported
        TradingView library's internals differ from the local implementation.

## Schaff Trend Cycle
Name:
    Schaff Trend Cycle (STC)

Description:
    The Schaff Trend Cycle applies two cascaded stochastic calculations to the MACD
            line to create a faster, cycle-aware oscillator. The result blends trend-following
            (MACD) and timing (stochastic) concepts to reduce lag while preserving early signals.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - tc_length (int): Controls the tc length calculation. Default is 10.
    - fast (int): Controls the fast calculation. Default is 12.
    - slow (int): Controls the slow calculation. Default is 26.
    - factor (float): Controls the factor calculation. Default is 0.5.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``STC_12_26_10``, ``STC_MACD_12_26_10``, ``STC_STOCH_12_26_10``.

Column meaning + practical usage:
    STC_12_26_10:
        Output component; interpret its level or state using the Description and Formula above.
    STC_MACD_12_26_10:
        Output component; interpret its level or state using the Description and Formula above.
    STC_STOCH_12_26_10:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['STC_12_26_10', 'STC_MACD_12_26_10', 'STC_STOCH_12_26_10']
    df[columns] = bta.schaff_trend_cycle(df['close'])

    # Method 2: Named result and individual column access
    result = bta.schaff_trend_cycle(df['close'])
    df['custom_STC_12_26_10'] = result['STC_12_26_10']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.schaff_trend_cycle(df['close']).add_prefix('schaff_trend_cycle_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.schaff_trend_cycle()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'STC_12_26_10']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Smi Ergodic Indicator
Name:
    Smi Ergodic Indicator

Description:
    SMI Ergodic Indicator

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - fast (int): Controls the fast calculation. Default is 5.
    - slow (int): Controls the slow calculation. Default is 20.
    - signal (int): Controls the signal calculation. Default is 5.
    - scalar (float): Controls the scalar calculation. Default is 1.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``SMI_5_20_5``, ``SMI_SIGNAL_5_20_5``, ``SMI_HIST_5_20_5``.

Column meaning + practical usage:
    SMI_5_20_5:
        Output component; interpret its level or state using the Description and Formula above.
    SMI_SIGNAL_5_20_5:
        Output component; interpret its level or state using the Description and Formula above.
    SMI_HIST_5_20_5:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['SMI_5_20_5', 'SMI_SIGNAL_5_20_5', 'SMI_HIST_5_20_5']
    df[columns] = bta.smi_ergodic_indicator(df['close'])

    # Method 2: Named result and individual column access
    result = bta.smi_ergodic_indicator(df['close'])
    df['custom_SMI_5_20_5'] = result['SMI_5_20_5']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.smi_ergodic_indicator(df['close']).add_prefix('smi_ergodic_indicator_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.smi_ergodic_indicator()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'SMI_5_20_5']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Smoothed Rate Of Change
Name:
    Smoothed Rate of Change (SROC)

Description:
    The Smoothed Rate of Change (SROC) is a momentum oscillator that applies
        an exponential moving average (EMA) to price data first, then calculates
        the rate of change on the smoothed values. This reduces noise and provides
        a clearer view of momentum trends.

Formula:
    1. EMA = EMA(close, emalen)
        2. SROC = ((EMA - EMA[smooth]) / EMA[smooth]) * 100
        The indicator helps identify momentum shifts while filtering out short-term
        price fluctuations that can create false signals.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - roclen (int): Controls the roclen calculation. Default is 21.
    - emalen (int): Controls the emalen calculation. Default is 13.
    - smooth (int): Controls the smooth calculation. Default is 21.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``SROC_21_13_21``.

Column meaning + practical usage:
    SROC_21_13_21:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['SROC_21_13_21'] = bta.smoothed_rate_of_change(df['close'])

    # Method 2: Named result and custom column
    result = bta.smoothed_rate_of_change(df['close'])
    df['custom_smoothed_rate_of_change'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.smoothed_rate_of_change(df['close']).rename('smoothed_rate_of_change_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.smoothed_rate_of_change()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'SROC_21_13_21']].dropna()

More info:
    https://www.tradingview.com/script/jFQn4jYZ-WaveTrend-with-Crosses-LazyBear/

## Squeeze Momentum
Name:
    Squeeze Momentum (LazyBear)

Description:
    Compares Bollinger Bands with Keltner Channels and estimates momentum
    at the current close. The histogram first appears on candle 2 * kc_length
    minus 1 (39 by default). A missing input invalidates affected windows.
    The channel needs kc_length ranges and the first true range is missing.
    Until both bands are ready the state is neutral, as in the v6 reference.

Sources:
    LazyBear, Squeeze Momentum Indicator, corrected September 29, 2014.
    https://www.tradingview.com/script/nqQ1DT5a-Squeeze-Momentum-Indicator-LazyBear/

Formula:
    BB = SMA(close) +/- bb_mult * population standard deviation.
    KC = SMA(close) +/- kc_mult * SMA(range).
    Fit a trailing straight line to close minus the average of the high-low
    channel midpoint and the KC mean. Evaluate it at the last observation.
    For a one-observation fit use the observation itself.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle highs.
    - low (pd.Series): Candle lows.
    - close (pd.Series): Closing prices.
    - bb_length (int): Positive Bollinger window. Default is 20.
    - bb_mult (float): Non-negative Bollinger multiplier. Default is 2.0.
    - kc_length (int): Positive channel and regression window. Default is 20.
    - kc_mult (float): Non-negative Keltner multiplier. Default is 1.5.
    - use_true_range (bool): Include the previous close in the range. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns sqzmom, squeeze_on, squeeze_off and squeeze_neutral.
    Returns None when fewer rows than the shorter window are supplied.

Column meaning + practical usage:
    sqzmom:
        Signed regression endpoint. Compare consecutive values for histogram direction.
    squeeze_on:
        One when both Bollinger bands are strictly inside the channel.
    squeeze_off:
        One when both bands extend beyond the channel. This is a state, not an edge.
    squeeze_neutral:
        One for a tie, partial overlap or unavailable bands.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct multi-column assignment
    columns = ['sqzmom', 'squeeze_on', 'squeeze_off', 'squeeze_neutral']
    df[columns] = bta.squeeze_momentum(df['high'], df['low'], df['close'])

    # Method 2: Join the four output columns with distinct labels
    result = bta.squeeze_momentum(df['high'], df['low'], df['close'])
    df = df.join(result.add_prefix("lb_"))

    # Method 3: Use a shorter channel with prefixed outputs
    fast = df.bta.squeeze_momentum(kc_length=12, prefix='fast', lookahead=False)
    df['fast_momentum'] = fast['fast_sqzmom']

More info:
    The independent BB multiplier distinguishes the corrected revision.
    For the older shared multiplier set bb_mult equal to kc_mult.

## Standardized Ma Difference
Name:
    Standardized Ma Difference

Description:
    Closed-bar outputs for Standardized MA Difference.
    First finite candle on the reference path (one-based):
    sma_difference=55, sma_rank=55, sma_rank_ema=74.

Sources:
    Zettt, Pine Script v5, archive 19565, revision 35379.
    https://github.com/Zettt/pinescripts/blob/f9d809012cdd12cde50c788a79f49cba76bbf533/Standardized%20MA%20Difference.pine

Formula:
    Price-relative EMA spread, historical percent rank and EMA of rank.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Default is 21.
    - slow (int): Slow in bars. Default is 55.
    - lookback (int): Lookback in bars. Default is 50.
    - smoothing (int): Smoothing in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sma_difference, sma_rank, sma_rank_ema.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['sma_difference', 'sma_rank', 'sma_rank_ema']
    df[columns] = bta.standardized_ma_difference(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.standardized_ma_difference(fast=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Stochastic Momentum Index
Name:
    Stochastic Momentum Index (SMI)

Description:
    The Stochastic Momentum Index refines the classic stochastic oscillator by
        measuring the distance of the close relative to the midpoint of the recent
        high-low range, then double-smoothing both numerator and denominator to
        reduce noise. Values oscillate between -100 and +100.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - k_length (int): Controls the k length calculation. Default is 9.
    - d_length (int): Controls the d length calculation. Default is 3.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``SMI_9_3``.

Column meaning + practical usage:
    SMI_9_3:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['SMI_9_3']
    df[columns] = bta.stochastic_momentum_index(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.stochastic_momentum_index(df['high'], df['low'], df['close'])
    df['custom_SMI_9_3'] = result['SMI_9_3']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.stochastic_momentum_index(df['high'], df['low'], df['close']).add_prefix('stochastic_momentum_index_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'SMI_9_3']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Stochastic Momentum Index Mfi
Name:
    Stochastic Momentum Index of Money Flow Index (SMI MFI)

Description:
    Combines Money Flow Index dynamics with a smoothed stochastic momentum
    calculation and dynamic zones. This Series-first function is the canonical
    public implementation owned and exported by ``bamboo_ta.momentum``. It
    returns the oscillator, signal, histogram, dynamic-zone bounds, and static
    thresholds.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - variant (str): Default 'legacy' preserves HLC3, rounding and interpolated ranks.
      'pine' follows DCD v6 with one smoothed 100 * distance / range (zero
      for unavailable or flat ranges) and +/-40 lines. 'double' uses 200 times
      the ratio of separately twice-smoothed distance and range after full
      MFI and stochastic windows. Zero denominators are undefined. Both use
      nearest ranks after a complete zone window and smooth the signal once.
    - mfi_source (str): close, high, low or hlc3 outside legacy mode. Default is 'close'.
    - mfi_length (int): Controls the mfi length calculation. Default is 13.
    - smi_k_length (int): Controls the smi k length calculation. Default is 13.
    - smi_d_length (int): Controls the smi d length calculation. Default is 5.
    - signal_length (int): Controls the signal length calculation. Default is 5.
    - ma_type_smi (int): Controls the ma type smi calculation. Default is 18.
    - ma_type_signal (int): Controls the ma type signal calculation. Default is 18.
    - dynamic_zone_sample_length (int): Controls the dynamic zone sample length calculation. Default is 50.
    - dynamic_zone_percentile_above (float): Controls the dynamic zone percentile above calculation. Default is 90.0.
    - dynamic_zone_percentile_below (float): Controls the dynamic zone percentile below calculation. Default is 90.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``SMIMFI_13_13_5_5``, ``SMIMFI_13_13_5_5_SIGNAL``, ``SMIMFI_13_13_5_5_HIST``, ``SMIMFI_13_13_5_5_DZ_ABOVE_50``, ``SMIMFI_13_13_5_5_DZ_BELOW_50``, ``SMIMFI_13_13_5_5_DZ_CENTER_50``, ``SMIMFI_13_13_5_5_OVERBOUGHT``, ``SMIMFI_13_13_5_5_OVERSOLD``.

Column meaning + practical usage:
    SMIMFI_13_13_5_5:
        Output component; interpret its level or state using the Description and Formula above.
    SMIMFI_13_13_5_5_SIGNAL:
        Output component; interpret its level or state using the Description and Formula above.
    SMIMFI_13_13_5_5_HIST:
        Output component; interpret its level or state using the Description and Formula above.
    SMIMFI_13_13_5_5_DZ_ABOVE_50:
        Output component; interpret its level or state using the Description and Formula above.
    SMIMFI_13_13_5_5_DZ_BELOW_50:
        Output component; interpret its level or state using the Description and Formula above.
    SMIMFI_13_13_5_5_DZ_CENTER_50:
        Output component; interpret its level or state using the Description and Formula above.
    SMIMFI_13_13_5_5_OVERBOUGHT:
        Output component; interpret its level or state using the Description and Formula above.
    SMIMFI_13_13_5_5_OVERSOLD:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['SMIMFI_13_13_5_5', 'SMIMFI_13_13_5_5_SIGNAL', 'SMIMFI_13_13_5_5_HIST', 'SMIMFI_13_13_5_5_DZ_ABOVE_50', 'SMIMFI_13_13_5_5_DZ_BELOW_50', 'SMIMFI_13_13_5_5_DZ_CENTER_50', 'SMIMFI_13_13_5_5_OVERBOUGHT', 'SMIMFI_13_13_5_5_OVERSOLD']
    df[columns] = bta.stochastic_momentum_index_mfi(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.stochastic_momentum_index_mfi(df['high'], df['low'], df['close'], df['volume'])
    df['custom_SMIMFI_13_13_5_5'] = result['SMIMFI_13_13_5_5']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.stochastic_momentum_index_mfi(df['high'], df['low'], df['close'], df['volume']).add_prefix('stochastic_momentum_index_mfi_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'SMIMFI_13_13_5_5']].dropna()

More info:
    Repository-specific canonical implementation; see this module for calculation details.

## Stochastic Rsi
Name:
    Stochastic Rsi

Description:
    Stochastic RSI

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length_rsi (int): Controls the length rsi calculation. Default is 14.
    - length_stoch (int): Controls the length stoch calculation. Default is 14.
    - smooth_k (int): Controls the smooth k calculation. Default is 3.
    - smooth_d (int): Controls the smooth d calculation. Default is 3.
    - mamode (str): Controls the mamode calculation. Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``STOCHRSI_K_14_14_3``, ``STOCHRSI_D_14_14_3``.

Column meaning + practical usage:
    STOCHRSI_K_14_14_3:
        Output component; interpret its level or state using the Description and Formula above.
    STOCHRSI_D_14_14_3:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['STOCHRSI_K_14_14_3', 'STOCHRSI_D_14_14_3']
    df[columns] = bta.stochastic_rsi(df['close'])

    # Method 2: Named result and individual column access
    result = bta.stochastic_rsi(df['close'])
    df['custom_STOCHRSI_K_14_14_3'] = result['STOCHRSI_K_14_14_3']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.stochastic_rsi(df['close']).add_prefix('stochastic_rsi_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.stochastic_rsi()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'STOCHRSI_K_14_14_3']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Stochastic Trading Signals
Name:
    Stochastic Trading Signals

Description:
    Closed-bar calculations for STOCHASTIC TRADING INDICATOR WITH ALERTS.
    First finite candle on the reference path (one-based): sts_k=3, sts_d=5, sts_buy=1, sts_short=1.

Sources:
    Dynamictradingstrategies, Pine Script v5, archive 31958, revision 59162 (MPL-2.0).
    https://github.com/anilkagita-code/fin_aiml/blob/c3fc34f4955875e55fa942aac8389cd3cf47af54/301_backtesting_strategies/pinescripts/02_Ex_I_STOCHASTIC%2BTRADING%2BSIGNALS%2BWITH%2BALERTS.pine

Formula:
    Cross smoothed stochastic K and D with both strictly below 20 or above 80.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - period_k (int): Period k in bars. Default is 14.
    - smooth_k (int): Smooth k in bars. Default is 3.
    - smooth_d (int): Smooth d in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sts_k, sts_d, sts_buy, sts_short.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['sts_k', 'sts_d', 'sts_buy', 'sts_short']] = bta.stochastic_trading_signals(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.stochastic_trading_signals(period_k=17, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Stochastics Oscillator
Name:
    Stochastic Oscillator

Description:
    The Stochastic Oscillator is a momentum indicator comparing a particular
        closing price of a security to a range of its prices over a certain period.
        It consists of two lines:
        - %K line: The main stochastic line showing current price relative to range
        - %D line: The signal line (SMA of %K)

Formula:
    %K = 100 * (Close - Lowest Low) / (Highest High - Lowest Low)
        %D = SMA(%K, smooth_window)
        The oscillator ranges from 0 to 100:
        - Above 80: Overbought conditions
        - Below 20: Oversold conditions
        - Crossovers between %K and %D generate trading signals

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for window. None is ignored. Both names must agree if set.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - window (int): Controls the window calculation. Default is 14.
    - smooth_window (int): Controls the smooth window calculation. Default is 3.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``STOCH_K_14_3``, ``STOCH_D_14_3``, ``STOCH_H_14_3``.

Column meaning + practical usage:
    STOCH_K_14_3:
        Output component; interpret its level or state using the Description and Formula above.
    STOCH_D_14_3:
        Output component; interpret its level or state using the Description and Formula above.
    STOCH_H_14_3:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['STOCH_K_14_3', 'STOCH_D_14_3', 'STOCH_H_14_3']
    df[columns] = bta.stochastics_oscillator(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.stochastics_oscillator(df['high'], df['low'], df['close'])
    df['custom_STOCH_K_14_3'] = result['STOCH_K_14_3']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.stochastics_oscillator(df['high'], df['low'], df['close']).add_prefix('stochastics_oscillator_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'STOCH_K_14_3']].dropna()

More info:
    https://www.investopedia.com/terms/s/stochasticoscillator.asp

## Td Sequential
Name:
    Td Sequential

Description:
    TD Sequential Indicator

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - asint (bool): Controls the asint calculation. Default is False.
    - show_all (bool): Controls the show all calculation. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``TD_UP``, ``TD_DOWN``.

Column meaning + practical usage:
    TD_UP:
        Output component; interpret its level or state using the Description and Formula above.
    TD_DOWN:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['TD_UP', 'TD_DOWN']
    df[columns] = bta.td_sequential(df['close'])

    # Method 2: Named result and individual column access
    result = bta.td_sequential(df['close'])
    df['custom_TD_UP'] = result['TD_UP']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.td_sequential(df['close']).add_prefix('td_sequential_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.td_sequential()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'TD_UP']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Triple Exponential Average
Name:
    Triple Exponential Average

Description:
    Triple Exponential Average (TRIX) Indicator

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - signal (int): Controls the signal calculation. Default is 9.
    - scalar (float): Controls the scalar calculation. Default is 100.
    - drift (int): Controls the drift calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``TRIX_30_9_1``, ``TRIX_SIGNAL_30_9_1``.

Column meaning + practical usage:
    TRIX_30_9_1:
        Output component; interpret its level or state using the Description and Formula above.
    TRIX_SIGNAL_30_9_1:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['TRIX_30_9_1', 'TRIX_SIGNAL_30_9_1']
    df[columns] = bta.triple_exponential_average(df['close'])

    # Method 2: Named result and individual column access
    result = bta.triple_exponential_average(df['close'])
    df['custom_TRIX_30_9_1'] = result['TRIX_30_9_1']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.triple_exponential_average(df['close']).add_prefix('triple_exponential_average_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.triple_exponential_average()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'TRIX_30_9_1']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Trix Histogram
Name:
    TRIX Histogram (TRIXH)

Description:
    TRIX Histogram extends the TRIX indicator by adding a signal line and
            histogram. The histogram represents the difference between TRIX and
            its signal line, similar to MACD histogram, helping identify momentum
            changes and divergences.

            https://www.investopedia.com/terms/t/trix.asp

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 18.
    - signal (int): Controls the signal calculation. Default is 9.
    - scalar (float): Controls the scalar calculation. Default is 100.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``TRIX_18_9``, ``TRIX_Signal_18_9``, ``TRIX_Histogram_18_9``.

Column meaning + practical usage:
    TRIX_18_9:
        Output component; interpret its level or state using the Description and Formula above.
    TRIX_Signal_18_9:
        Output component; interpret its level or state using the Description and Formula above.
    TRIX_Histogram_18_9:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['TRIX_18_9', 'TRIX_Signal_18_9', 'TRIX_Histogram_18_9']
    df[columns] = bta.trix_histogram(df['close'])

    # Method 2: Named result and individual column access
    result = bta.trix_histogram(df['close'])
    df['custom_TRIX_18_9'] = result['TRIX_18_9']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.trix_histogram(df['close']).add_prefix('trix_histogram_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.trix_histogram()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'TRIX_18_9']].dropna()

More info:
    https://www.investopedia.com/terms/t/trix.asp

## True Strength Index
Name:
    True Strength Index (TSI)

Description:
    Double-smoothed momentum oscillator developed by William Blau. Highlights both
        trend direction and exhaustion extremes.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - window_slow (int): Controls the window slow calculation. Default is 25.
    - window_fast (int): Controls the window fast calculation. Default is 13.
    - scalar (float): Controls the scalar calculation. Default is 100.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``TSI_25_13``.

Column meaning + practical usage:
    TSI_25_13:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['TSI_25_13'] = bta.true_strength_index(df['close'])

    # Method 2: Named result and custom column
    result = bta.true_strength_index(df['close'])
    df['custom_true_strength_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.true_strength_index(df['close']).rename('true_strength_index_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.true_strength_index()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'TSI_25_13']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Ttm Squeeze
Name:
    TTM Squeeze

Description:
    Carter's TTM Squeeze compares Bollinger Bands and Keltner Channels to flag
        low-volatility periods and the subsequent expansion, optionally exposing
        Pro-level squeeze tiers plus detailed momentum breakdowns.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - bb_length (int): Controls the bb length calculation. Default is 20.
    - bb_std (float): Controls the bb std calculation. Default is 2.0.
    - kc_length (int): Controls the kc length calculation. Default is 20.
    - kc_scalar (float): Controls the kc scalar calculation. Default is 1.5.
    - mom_length (int): Controls the mom length calculation. Default is 12.
    - mom_smooth (int): Controls the mom smooth calculation. Default is 6.
    - use_tr (bool): Controls the use tr calculation. Default is True.
    - mamode (str): Controls the mamode calculation. Default is 'sma'.
    - use_pro (bool): Controls the use pro calculation. Default is False.
    - detailed (bool): Controls the detailed calculation. Default is False.
    - kc_scalar_wide (float): Controls the kc scalar wide calculation. Default is 2.0.
    - kc_scalar_narrow (float): Controls the kc scalar narrow calculation. Default is 1.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``squeeze``, ``squeeze_on``, ``squeeze_off``, ``no_squeeze``.

Column meaning + practical usage:
    squeeze:
        Output component; interpret its level or state using the Description and Formula above.
    squeeze_on:
        Output component; interpret its level or state using the Description and Formula above.
    squeeze_off:
        Output component; interpret its level or state using the Description and Formula above.
    no_squeeze:
        Output component; interpret its level or state using the Description and Formula above.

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

More info:
    Repository-specific implementation; see this module for calculation details.

## Ttm Squeeze Pro
Name:
    Squeeze Momentum PRO (SQZPRO)

Description:
    This indicator is an extended version of "TTM Squeeze" from John Carter.
            It attempts to capture the relationship between two studies:
            Bollinger Bands and Keltner's Channels.
            It finds sections of the Bollinger Bands study which fall inside
            the Keltner's Channels.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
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

## Two Pole Oscillator
Name:
    Two Pole Oscillator

Description:
    Two-Pole Oscillator

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - filter_length (int): Controls the filter length calculation. Default is 20.
    - sma_length (int): Controls the sma length calculation. Default is 25.
    - area_length (int): Controls the area length calculation. Default is 100.
    - lag_periods (int): Controls the lag periods calculation. Default is 4.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``two_pole``, ``two_pole_lagged``, ``buy_signal``, ``sell_signal``, ``area``.

Column meaning + practical usage:
    two_pole:
        Output component; interpret its level or state using the Description and Formula above.
    two_pole_lagged:
        Output component; interpret its level or state using the Description and Formula above.
    buy_signal:
        Output component; interpret its level or state using the Description and Formula above.
    sell_signal:
        Output component; interpret its level or state using the Description and Formula above.
    area:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['two_pole', 'two_pole_lagged', 'buy_signal', 'sell_signal', 'area']
    df[columns] = bta.two_pole_oscillator(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.two_pole_oscillator(df['high'], df['low'], df['close'])
    df['custom_two_pole'] = result['two_pole']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.two_pole_oscillator(df['high'], df['low'], df['close']).add_prefix('two_pole_oscillator_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'two_pole']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Two Pole Oscillator Fixed
Name:
    Two Pole Oscillator Fixed

Description:
    Two-Pole Oscillator (fixed precision)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - filter_length (int): Controls the filter length calculation. Default is 20.
    - sma_length (int): Controls the sma length calculation. Default is 25.
    - area_length (int): Controls the area length calculation. Default is 100.
    - lag_periods (int): Controls the lag periods calculation. Default is 4.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``two_pole``, ``two_pole_lagged``, ``buy_signal``, ``sell_signal``, ``area``.

Column meaning + practical usage:
    two_pole:
        Output component; interpret its level or state using the Description and Formula above.
    two_pole_lagged:
        Output component; interpret its level or state using the Description and Formula above.
    buy_signal:
        Output component; interpret its level or state using the Description and Formula above.
    sell_signal:
        Output component; interpret its level or state using the Description and Formula above.
    area:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['two_pole', 'two_pole_lagged', 'buy_signal', 'sell_signal', 'area']
    df[columns] = bta.two_pole_oscillator_fixed(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.two_pole_oscillator_fixed(df['high'], df['low'], df['close'])
    df['custom_two_pole'] = result['two_pole']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.two_pole_oscillator_fixed(df['high'], df['low'], df['close']).add_prefix('two_pole_oscillator_fixed_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'two_pole']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Ultimate Oscillator
Name:
    Ultimate Oscillator

Description:
    Ultimate Oscillator

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - window1 (int): Controls the window1 calculation. Default is 7.
    - window2 (int): Controls the window2 calculation. Default is 14.
    - window3 (int): Controls the window3 calculation. Default is 28.
    - weight1 (float): Controls the weight1 calculation. Default is 4.0.
    - weight2 (float): Controls the weight2 calculation. Default is 2.0.
    - weight3 (float): Controls the weight3 calculation. Default is 1.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is False.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``UO_7_14_28``.

Column meaning + practical usage:
    UO_7_14_28:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['UO_7_14_28'] = bta.ultimate_oscillator(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.ultimate_oscillator(df['high'], df['low'], df['close'])
    df['custom_ultimate_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.ultimate_oscillator(df['high'], df['low'], df['close']).rename('ultimate_oscillator_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'UO_7_14_28']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Varadi Oscillator
Name:
    Varadi Oscillator

Description:
    Count ties. Unseeded prior averages count only in the denominator.
    Earliest meaningful default value or event on a dense series: candle 15.

Sources:
    alexgrover, Pine Script v4, archive 124433, revision 222866.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/m5lVzOkh_Varadi%20Oscillator.pine

Formula:
    Average close divided by the high-low midpoint, then rank the average against
    preceding observations.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - rank_length (int): Prior observations for ranking. Default is 14.
    - length (int): Calculation window. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dvo.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['dvo']
    df[columns] = bta.varadi_oscillator(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.varadi_oscillator(rank_length=10, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Volume Weighted Macd
Name:
    Volume Weighted MACD (VWMACD)

Description:
    Volume Weighted MACD is a variation of the traditional MACD that
            incorporates volume into the calculation. It uses Volume Weighted Moving
            Averages (VWMA) instead of EMAs to give more weight to periods with
            higher volume.

            https://www.tradingview.com/script/NUs1Y5V7-Volume-Weighted-MACD/

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - fast (int): Controls the fast calculation. Default is 12.
    - slow (int): Controls the slow calculation. Default is 26.
    - signal (int): Controls the signal calculation. Default is 9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``VWMACD_12_26_9``, ``VWMACDs_12_26_9``, ``VWMACDh_12_26_9``.

Column meaning + practical usage:
    VWMACD_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.
    VWMACDs_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.
    VWMACDh_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['VWMACD_12_26_9', 'VWMACDs_12_26_9', 'VWMACDh_12_26_9']
    df[columns] = bta.volume_weighted_macd(df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.volume_weighted_macd(df['close'], df['volume'])
    df['custom_VWMACD_12_26_9'] = result['VWMACD_12_26_9']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.volume_weighted_macd(df['close'], df['volume']).add_prefix('volume_weighted_macd_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'VWMACD_12_26_9']].dropna()

More info:
    https://www.tradingview.com/script/NUs1Y5V7-Volume-Weighted-MACD/

## Waddah Attar Explosion
Name:
    Waddah Attar Explosion

Description:
    Waddah Attar Explosion

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - sensitivity (int): Controls the sensitivity calculation. Default is 150.
    - fast_length (int): Controls the fast length calculation. Default is 20.
    - slow_length (int): Controls the slow length calculation. Default is 40.
    - channel_length (int): Controls the channel length calculation. Default is 20.
    - dead_zone (int): Controls the dead zone calculation. Default is 20.
    - mult (float): Controls the mult calculation. Default is 2.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``trend_up``, ``trend_down``, ``explosion_line``, ``dead_zone_line``.

Column meaning + practical usage:
    trend_up:
        Output component; interpret its level or state using the Description and Formula above.
    trend_down:
        Output component; interpret its level or state using the Description and Formula above.
    explosion_line:
        Output component; interpret its level or state using the Description and Formula above.
    dead_zone_line:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['trend_up', 'trend_down', 'explosion_line', 'dead_zone_line']
    df[columns] = bta.waddah_attar_explosion(df['close'])

    # Method 2: Named result and individual column access
    result = bta.waddah_attar_explosion(df['close'])
    df['custom_trend_up'] = result['trend_up']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.waddah_attar_explosion(df['close']).add_prefix('waddah_attar_explosion_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.waddah_attar_explosion()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'trend_up']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Waddah Attar Explosion Atr
Name:
    Waddah Attar Explosion Atr

Description:
    Waddah Attar Explosion ATR

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - sensitivity (int): Controls the sensitivity calculation. Default is 150.
    - fast_length (int): Controls the fast length calculation. Default is 20.
    - slow_length (int): Controls the slow length calculation. Default is 40.
    - channel_length (int): Controls the channel length calculation. Default is 20.
    - mult (float): Controls the mult calculation. Default is 2.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``trend_up``, ``trend_down``, ``explosion_line``, ``dead_zone_line``.

Column meaning + practical usage:
    trend_up:
        Output component; interpret its level or state using the Description and Formula above.
    trend_down:
        Output component; interpret its level or state using the Description and Formula above.
    explosion_line:
        Output component; interpret its level or state using the Description and Formula above.
    dead_zone_line:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['trend_up', 'trend_down', 'explosion_line', 'dead_zone_line']
    df[columns] = bta.waddah_attar_explosion_atr(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.waddah_attar_explosion_atr(df['high'], df['low'], df['close'])
    df['custom_trend_up'] = result['trend_up']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.waddah_attar_explosion_atr(df['high'], df['low'], df['close']).add_prefix('waddah_attar_explosion_atr_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'trend_up']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Wave Trend
Name:
    Wave Trend

Description:
    WaveTrend

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - chlen (int): Controls the chlen calculation. Default is 10.
    - avg (int): Controls the avg calculation. Default is 21.
    - smalen (int): Controls the smalen calculation. Default is 4.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``wt1``, ``wt2``.

Column meaning + practical usage:
    wt1:
        Output component; interpret its level or state using the Description and Formula above.
    wt2:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['wt1', 'wt2']
    df[columns] = bta.wave_trend(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.wave_trend(df['high'], df['low'], df['close'])
    df['custom_wt1'] = result['wt1']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.wave_trend(df['high'], df['low'], df['close']).add_prefix('wave_trend_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'wt1']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Wave Trend Oscillator
Name:
    Wave Trend Oscillator

Description:
    WaveTrend Oscillator

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - n1 (int): Controls the n1 calculation. Default is 8.
    - n2 (int): Controls the n2 calculation. Default is 12.
    - smooth (int): Controls the smooth calculation. Default is 4.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``WTO_8_12_4``.

Column meaning + practical usage:
    WTO_8_12_4:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['WTO_8_12_4'] = bta.wave_trend_oscillator(df['close'])

    # Method 2: Named result and custom column
    result = bta.wave_trend_oscillator(df['close'])
    df['custom_wave_trend_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.wave_trend_oscillator(df['close']).rename('wave_trend_oscillator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.wave_trend_oscillator()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'WTO_8_12_4']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Wick Pressure Score
Name:
    Wick Pressure/Close point inside the bar

Description:
    The second window defaults to 50. Use integer half and square-root windows.
    Earliest meaningful default value or event on a dense series: candle 24.
    The default signal starts on candle 79 when the score has no gaps.

Sources:
    venkatadora, Pine Script v5, archive 3981, revision 3995.
    https://www.tradingview.com/script/thwHBTry-Wick-Pressure-Close-point-inside-the-bar/

Formula:
    Divide the Hull average of squared close over high times low by its population
    deviation, then apply a second Hull average.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - period (int): Trailing period. Default is 21.
    - smooth (int): Smoothing window. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns wick_score, wick_signal.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['wick_score', 'wick_signal']
    df[columns] = bta.wick_pressure_score(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.wick_pressure_score(period=16, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Williams R
Name:
    Williams %R

Description:
    Williams %R is a momentum indicator that measures overbought and oversold levels.
        It is essentially the inverse of the Stochastic Oscillator, ranging from -100 to 0
        instead of 0 to 100.

Formula:
    %R = -100 * (Highest High - Close) / (Highest High - Lowest Low)
        Interpretation:
        - Values from -20 to 0: Overbought (potential sell signal)
        - Values from -100 to -80: Oversold (potential buy signal)
        - Values from -50 to -20: Neutral uptrend
        - Values from -80 to -50: Neutral downtrend
        The indicator helps identify potential reversal points and trend strength.

Parameters:
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (float): Optional missing-value fill directive. Default is None.

Returns:
    pd.Series: Values named ``WILLR_14``.

Column meaning + practical usage:
    WILLR_14:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['WILLR_14'] = bta.williams_r(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.williams_r(df['high'], df['low'], df['close'])
    df['custom_williams_r'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.williams_r(df['high'], df['low'], df['close']).rename('williams_r_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'WILLR_14']].dropna()

More info:
    https://www.investopedia.com/terms/w/williamsr.asp
        https://www.tradingview.com/support/solutions/43000501985/

# Trend

## Adaptive Harmonic Forecast
Name:
    Adaptive Harmonic Forecast

Description:
    Converts LuxAlgo's Adaptive Harmonic Forecast Pine script into a Bamboo-TA
        DataFrame indicator. The model detects dominant cycle periods from detrended
        closing prices, fits a composite harmonic regression (sin/cos waves + linear trend),
        and outputs both in-sample fit and forward forecast states.

        Key Features:
        - Automatic dominant cycle detection using periodogram-like power peaks
        - Composite harmonic regression with configurable number of sinusoid terms
        - In-sample fitted line and linear trend component over the fit window
        - Forward forecast values, direction states, and projected reversal markers
        - Last-bar outputs for detected cycle periods (table-equivalent data)

        Based on LuxAlgo's TradingView script:
        "Adaptive Harmonic Forecast [LuxAlgo]"

Formula:
    1. Detrend the last `fit_lookback` closes using linear regression.
        2. Compute periodogram power for periods in [`min_period`, `fit_lookback`].
        3. Keep local maxima and select strongest `num_sines` periods.
        4. Solve OLS with basis [sin(wt), cos(wt)] for selected periods + [t, 1].
        5. Produce in-sample fit, trend line, and `extrapolation_bars` forward values.

    FIT and TREND reconstruct the last fit window using all its observations.
    SLOPE, PERIOD, FWD, FWD_DIR and REV describe the final bar's model only.
    For a historical decision, refit on the prefix ending at that bar and
    read its last row without filling. The separate forecast frame contains
    model projections beyond that cutoff, including predicted reversals.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - fit_lookback (int): Controls the fit lookback calculation. Default is 100.
    - extrapolation_bars (int): Controls the extrapolation bars calculation. Default is 50.
    - num_sines (int): Controls the num sines calculation. Default is 5.
    - min_period (int): Controls the min period calculation. Default is 10.
    - return_forecast (bool): Controls the return forecast calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``AHF_FIT_100_50_5_10``, ``AHF_TREND_100_50_5_10``, ``AHF_SLOPE_100_50_5_10``, ``AHF_FWD_1_100_50_5_10``, ``AHF_FWD_2_100_50_5_10``, ``AHF_FWD_3_100_50_5_10``, ``AHF_FWD_4_100_50_5_10``, ``AHF_FWD_5_100_50_5_10``, ``AHF_FWD_6_100_50_5_10``, ``AHF_FWD_7_100_50_5_10``, ``AHF_FWD_8_100_50_5_10``, ``AHF_FWD_9_100_50_5_10``, ``AHF_FWD_10_100_50_5_10``, ``AHF_FWD_11_100_50_5_10``, ``AHF_FWD_12_100_50_5_10``, ``AHF_FWD_13_100_50_5_10``, ``AHF_FWD_14_100_50_5_10``, ``AHF_FWD_15_100_50_5_10``, ``AHF_FWD_16_100_50_5_10``, ``AHF_FWD_17_100_50_5_10``, ``AHF_FWD_18_100_50_5_10``, ``AHF_FWD_19_100_50_5_10``, ``AHF_FWD_20_100_50_5_10``, ``AHF_FWD_21_100_50_5_10``, ``AHF_FWD_22_100_50_5_10``, ``AHF_FWD_23_100_50_5_10``, ``AHF_FWD_24_100_50_5_10``, ``AHF_FWD_25_100_50_5_10``, ``AHF_FWD_26_100_50_5_10``, ``AHF_FWD_27_100_50_5_10``, ``AHF_FWD_28_100_50_5_10``, ``AHF_FWD_29_100_50_5_10``, ``AHF_FWD_30_100_50_5_10``, ``AHF_FWD_31_100_50_5_10``, ``AHF_FWD_32_100_50_5_10``, ``AHF_FWD_33_100_50_5_10``, ``AHF_FWD_34_100_50_5_10``, ``AHF_FWD_35_100_50_5_10``, ``AHF_FWD_36_100_50_5_10``, ``AHF_FWD_37_100_50_5_10``, ``AHF_FWD_38_100_50_5_10``, ``AHF_FWD_39_100_50_5_10``, ``AHF_FWD_40_100_50_5_10``, ``AHF_FWD_41_100_50_5_10``, ``AHF_FWD_42_100_50_5_10``, ``AHF_FWD_43_100_50_5_10``, ``AHF_FWD_44_100_50_5_10``, ``AHF_FWD_45_100_50_5_10``, ``AHF_FWD_46_100_50_5_10``, ``AHF_FWD_47_100_50_5_10``, ``AHF_FWD_48_100_50_5_10``, ``AHF_FWD_49_100_50_5_10``, ``AHF_FWD_50_100_50_5_10``, ``AHF_FWD_DIR_1_100_50_5_10``, ``AHF_FWD_DIR_2_100_50_5_10``, ``AHF_FWD_DIR_3_100_50_5_10``, ``AHF_FWD_DIR_4_100_50_5_10``, ``AHF_FWD_DIR_5_100_50_5_10``, ``AHF_FWD_DIR_6_100_50_5_10``, ``AHF_FWD_DIR_7_100_50_5_10``, ``AHF_FWD_DIR_8_100_50_5_10``, ``AHF_FWD_DIR_9_100_50_5_10``, ``AHF_FWD_DIR_10_100_50_5_10``, ``AHF_FWD_DIR_11_100_50_5_10``, ``AHF_FWD_DIR_12_100_50_5_10``, ``AHF_FWD_DIR_13_100_50_5_10``, ``AHF_FWD_DIR_14_100_50_5_10``, ``AHF_FWD_DIR_15_100_50_5_10``, ``AHF_FWD_DIR_16_100_50_5_10``, ``AHF_FWD_DIR_17_100_50_5_10``, ``AHF_FWD_DIR_18_100_50_5_10``, ``AHF_FWD_DIR_19_100_50_5_10``, ``AHF_FWD_DIR_20_100_50_5_10``, ``AHF_FWD_DIR_21_100_50_5_10``, ``AHF_FWD_DIR_22_100_50_5_10``, ``AHF_FWD_DIR_23_100_50_5_10``, ``AHF_FWD_DIR_24_100_50_5_10``, ``AHF_FWD_DIR_25_100_50_5_10``, ``AHF_FWD_DIR_26_100_50_5_10``, ``AHF_FWD_DIR_27_100_50_5_10``, ``AHF_FWD_DIR_28_100_50_5_10``, ``AHF_FWD_DIR_29_100_50_5_10``, ``AHF_FWD_DIR_30_100_50_5_10``, ``AHF_FWD_DIR_31_100_50_5_10``, ``AHF_FWD_DIR_32_100_50_5_10``, ``AHF_FWD_DIR_33_100_50_5_10``, ``AHF_FWD_DIR_34_100_50_5_10``, ``AHF_FWD_DIR_35_100_50_5_10``, ``AHF_FWD_DIR_36_100_50_5_10``, ``AHF_FWD_DIR_37_100_50_5_10``, ``AHF_FWD_DIR_38_100_50_5_10``, ``AHF_FWD_DIR_39_100_50_5_10``, ``AHF_FWD_DIR_40_100_50_5_10``, ``AHF_FWD_DIR_41_100_50_5_10``, ``AHF_FWD_DIR_42_100_50_5_10``, ``AHF_FWD_DIR_43_100_50_5_10``, ``AHF_FWD_DIR_44_100_50_5_10``, ``AHF_FWD_DIR_45_100_50_5_10``, ``AHF_FWD_DIR_46_100_50_5_10``, ``AHF_FWD_DIR_47_100_50_5_10``, ``AHF_FWD_DIR_48_100_50_5_10``, ``AHF_FWD_DIR_49_100_50_5_10``, ``AHF_FWD_DIR_50_100_50_5_10``, ``AHF_REV_1_100_50_5_10``, ``AHF_REV_2_100_50_5_10``, ``AHF_REV_3_100_50_5_10``, ``AHF_REV_4_100_50_5_10``, ``AHF_REV_5_100_50_5_10``, ``AHF_REV_6_100_50_5_10``, ``AHF_REV_7_100_50_5_10``, ``AHF_REV_8_100_50_5_10``, ``AHF_REV_9_100_50_5_10``, ``AHF_REV_10_100_50_5_10``, ``AHF_REV_11_100_50_5_10``, ``AHF_REV_12_100_50_5_10``, ``AHF_REV_13_100_50_5_10``, ``AHF_REV_14_100_50_5_10``, ``AHF_REV_15_100_50_5_10``, ``AHF_REV_16_100_50_5_10``, ``AHF_REV_17_100_50_5_10``, ``AHF_REV_18_100_50_5_10``, ``AHF_REV_19_100_50_5_10``, ``AHF_REV_20_100_50_5_10``, ``AHF_REV_21_100_50_5_10``, ``AHF_REV_22_100_50_5_10``, ``AHF_REV_23_100_50_5_10``, ``AHF_REV_24_100_50_5_10``, ``AHF_REV_25_100_50_5_10``, ``AHF_REV_26_100_50_5_10``, ``AHF_REV_27_100_50_5_10``, ``AHF_REV_28_100_50_5_10``, ``AHF_REV_29_100_50_5_10``, ``AHF_REV_30_100_50_5_10``, ``AHF_REV_31_100_50_5_10``, ``AHF_REV_32_100_50_5_10``, ``AHF_REV_33_100_50_5_10``, ``AHF_REV_34_100_50_5_10``, ``AHF_REV_35_100_50_5_10``, ``AHF_REV_36_100_50_5_10``, ``AHF_REV_37_100_50_5_10``, ``AHF_REV_38_100_50_5_10``, ``AHF_REV_39_100_50_5_10``, ``AHF_REV_40_100_50_5_10``, ``AHF_REV_41_100_50_5_10``, ``AHF_REV_42_100_50_5_10``, ``AHF_REV_43_100_50_5_10``, ``AHF_REV_44_100_50_5_10``, ``AHF_REV_45_100_50_5_10``, ``AHF_REV_46_100_50_5_10``, ``AHF_REV_47_100_50_5_10``, ``AHF_REV_48_100_50_5_10``, ``AHF_REV_49_100_50_5_10``, ``AHF_REV_50_100_50_5_10``, ``AHF_PERIOD_1_100_50_5_10``, ``AHF_PERIOD_2_100_50_5_10``, ``AHF_PERIOD_3_100_50_5_10``, ``AHF_PERIOD_4_100_50_5_10``, ``AHF_PERIOD_5_100_50_5_10``.

Column meaning + practical usage:
    AHF_FIT_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_TREND_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_SLOPE_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_1_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_2_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_3_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_4_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_5_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_6_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_7_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_8_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_9_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_10_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_11_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_12_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_13_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_14_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_15_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_16_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_17_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_18_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_19_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_20_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_21_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_22_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_23_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_24_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_25_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_26_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_27_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_28_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_29_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_30_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_31_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_32_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_33_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_34_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_35_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_36_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_37_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_38_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_39_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_40_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_41_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_42_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_43_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_44_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_45_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_46_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_47_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_48_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_49_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_50_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_1_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_2_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_3_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_4_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_5_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_6_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_7_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_8_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_9_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_10_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_11_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_12_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_13_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_14_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_15_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_16_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_17_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_18_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_19_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_20_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_21_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_22_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_23_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_24_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_25_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_26_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_27_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_28_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_29_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_30_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_31_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_32_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_33_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_34_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_35_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_36_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_37_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_38_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_39_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_40_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_41_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_42_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_43_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_44_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_45_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_46_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_47_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_48_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_49_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_50_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_1_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_2_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_3_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_4_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_5_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_6_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_7_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_8_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_9_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_10_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_11_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_12_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_13_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_14_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_15_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_16_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_17_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_18_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_19_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_20_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_21_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_22_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_23_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_24_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_25_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_26_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_27_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_28_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_29_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_30_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_31_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_32_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_33_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_34_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_35_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_36_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_37_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_38_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_39_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_40_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_41_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_42_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_43_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_44_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_45_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_46_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_47_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_48_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_49_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_50_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_PERIOD_1_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_PERIOD_2_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_PERIOD_3_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_PERIOD_4_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_PERIOD_5_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['AHF_FIT_100_50_5_10', 'AHF_TREND_100_50_5_10', 'AHF_SLOPE_100_50_5_10', 'AHF_FWD_1_100_50_5_10', 'AHF_FWD_2_100_50_5_10', 'AHF_FWD_3_100_50_5_10', 'AHF_FWD_4_100_50_5_10', 'AHF_FWD_5_100_50_5_10', 'AHF_FWD_6_100_50_5_10', 'AHF_FWD_7_100_50_5_10', 'AHF_FWD_8_100_50_5_10', 'AHF_FWD_9_100_50_5_10', 'AHF_FWD_10_100_50_5_10', 'AHF_FWD_11_100_50_5_10', 'AHF_FWD_12_100_50_5_10', 'AHF_FWD_13_100_50_5_10', 'AHF_FWD_14_100_50_5_10', 'AHF_FWD_15_100_50_5_10', 'AHF_FWD_16_100_50_5_10', 'AHF_FWD_17_100_50_5_10', 'AHF_FWD_18_100_50_5_10', 'AHF_FWD_19_100_50_5_10', 'AHF_FWD_20_100_50_5_10', 'AHF_FWD_21_100_50_5_10', 'AHF_FWD_22_100_50_5_10', 'AHF_FWD_23_100_50_5_10', 'AHF_FWD_24_100_50_5_10', 'AHF_FWD_25_100_50_5_10', 'AHF_FWD_26_100_50_5_10', 'AHF_FWD_27_100_50_5_10', 'AHF_FWD_28_100_50_5_10', 'AHF_FWD_29_100_50_5_10', 'AHF_FWD_30_100_50_5_10', 'AHF_FWD_31_100_50_5_10', 'AHF_FWD_32_100_50_5_10', 'AHF_FWD_33_100_50_5_10', 'AHF_FWD_34_100_50_5_10', 'AHF_FWD_35_100_50_5_10', 'AHF_FWD_36_100_50_5_10', 'AHF_FWD_37_100_50_5_10', 'AHF_FWD_38_100_50_5_10', 'AHF_FWD_39_100_50_5_10', 'AHF_FWD_40_100_50_5_10', 'AHF_FWD_41_100_50_5_10', 'AHF_FWD_42_100_50_5_10', 'AHF_FWD_43_100_50_5_10', 'AHF_FWD_44_100_50_5_10', 'AHF_FWD_45_100_50_5_10', 'AHF_FWD_46_100_50_5_10', 'AHF_FWD_47_100_50_5_10', 'AHF_FWD_48_100_50_5_10', 'AHF_FWD_49_100_50_5_10', 'AHF_FWD_50_100_50_5_10', 'AHF_FWD_DIR_1_100_50_5_10', 'AHF_FWD_DIR_2_100_50_5_10', 'AHF_FWD_DIR_3_100_50_5_10', 'AHF_FWD_DIR_4_100_50_5_10', 'AHF_FWD_DIR_5_100_50_5_10', 'AHF_FWD_DIR_6_100_50_5_10', 'AHF_FWD_DIR_7_100_50_5_10', 'AHF_FWD_DIR_8_100_50_5_10', 'AHF_FWD_DIR_9_100_50_5_10', 'AHF_FWD_DIR_10_100_50_5_10', 'AHF_FWD_DIR_11_100_50_5_10', 'AHF_FWD_DIR_12_100_50_5_10', 'AHF_FWD_DIR_13_100_50_5_10', 'AHF_FWD_DIR_14_100_50_5_10', 'AHF_FWD_DIR_15_100_50_5_10', 'AHF_FWD_DIR_16_100_50_5_10', 'AHF_FWD_DIR_17_100_50_5_10', 'AHF_FWD_DIR_18_100_50_5_10', 'AHF_FWD_DIR_19_100_50_5_10', 'AHF_FWD_DIR_20_100_50_5_10', 'AHF_FWD_DIR_21_100_50_5_10', 'AHF_FWD_DIR_22_100_50_5_10', 'AHF_FWD_DIR_23_100_50_5_10', 'AHF_FWD_DIR_24_100_50_5_10', 'AHF_FWD_DIR_25_100_50_5_10', 'AHF_FWD_DIR_26_100_50_5_10', 'AHF_FWD_DIR_27_100_50_5_10', 'AHF_FWD_DIR_28_100_50_5_10', 'AHF_FWD_DIR_29_100_50_5_10', 'AHF_FWD_DIR_30_100_50_5_10', 'AHF_FWD_DIR_31_100_50_5_10', 'AHF_FWD_DIR_32_100_50_5_10', 'AHF_FWD_DIR_33_100_50_5_10', 'AHF_FWD_DIR_34_100_50_5_10', 'AHF_FWD_DIR_35_100_50_5_10', 'AHF_FWD_DIR_36_100_50_5_10', 'AHF_FWD_DIR_37_100_50_5_10', 'AHF_FWD_DIR_38_100_50_5_10', 'AHF_FWD_DIR_39_100_50_5_10', 'AHF_FWD_DIR_40_100_50_5_10', 'AHF_FWD_DIR_41_100_50_5_10', 'AHF_FWD_DIR_42_100_50_5_10', 'AHF_FWD_DIR_43_100_50_5_10', 'AHF_FWD_DIR_44_100_50_5_10', 'AHF_FWD_DIR_45_100_50_5_10', 'AHF_FWD_DIR_46_100_50_5_10', 'AHF_FWD_DIR_47_100_50_5_10', 'AHF_FWD_DIR_48_100_50_5_10', 'AHF_FWD_DIR_49_100_50_5_10', 'AHF_FWD_DIR_50_100_50_5_10', 'AHF_REV_1_100_50_5_10', 'AHF_REV_2_100_50_5_10', 'AHF_REV_3_100_50_5_10', 'AHF_REV_4_100_50_5_10', 'AHF_REV_5_100_50_5_10', 'AHF_REV_6_100_50_5_10', 'AHF_REV_7_100_50_5_10', 'AHF_REV_8_100_50_5_10', 'AHF_REV_9_100_50_5_10', 'AHF_REV_10_100_50_5_10', 'AHF_REV_11_100_50_5_10', 'AHF_REV_12_100_50_5_10', 'AHF_REV_13_100_50_5_10', 'AHF_REV_14_100_50_5_10', 'AHF_REV_15_100_50_5_10', 'AHF_REV_16_100_50_5_10', 'AHF_REV_17_100_50_5_10', 'AHF_REV_18_100_50_5_10', 'AHF_REV_19_100_50_5_10', 'AHF_REV_20_100_50_5_10', 'AHF_REV_21_100_50_5_10', 'AHF_REV_22_100_50_5_10', 'AHF_REV_23_100_50_5_10', 'AHF_REV_24_100_50_5_10', 'AHF_REV_25_100_50_5_10', 'AHF_REV_26_100_50_5_10', 'AHF_REV_27_100_50_5_10', 'AHF_REV_28_100_50_5_10', 'AHF_REV_29_100_50_5_10', 'AHF_REV_30_100_50_5_10', 'AHF_REV_31_100_50_5_10', 'AHF_REV_32_100_50_5_10', 'AHF_REV_33_100_50_5_10', 'AHF_REV_34_100_50_5_10', 'AHF_REV_35_100_50_5_10', 'AHF_REV_36_100_50_5_10', 'AHF_REV_37_100_50_5_10', 'AHF_REV_38_100_50_5_10', 'AHF_REV_39_100_50_5_10', 'AHF_REV_40_100_50_5_10', 'AHF_REV_41_100_50_5_10', 'AHF_REV_42_100_50_5_10', 'AHF_REV_43_100_50_5_10', 'AHF_REV_44_100_50_5_10', 'AHF_REV_45_100_50_5_10', 'AHF_REV_46_100_50_5_10', 'AHF_REV_47_100_50_5_10', 'AHF_REV_48_100_50_5_10', 'AHF_REV_49_100_50_5_10', 'AHF_REV_50_100_50_5_10', 'AHF_PERIOD_1_100_50_5_10', 'AHF_PERIOD_2_100_50_5_10', 'AHF_PERIOD_3_100_50_5_10', 'AHF_PERIOD_4_100_50_5_10', 'AHF_PERIOD_5_100_50_5_10']
    df[columns] = bta.adaptive_harmonic_forecast(df['close'])

    # Method 2: Named result and individual column access
    result = bta.adaptive_harmonic_forecast(df['close'])
    df['custom_AHF_FIT_100_50_5_10'] = result['AHF_FIT_100_50_5_10']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.adaptive_harmonic_forecast(df['close']).add_prefix('adaptive_harmonic_forecast_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.adaptive_harmonic_forecast()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'AHF_FIT_100_50_5_10']].dropna()

More info:
    https://www.tradingview.com/pine-script-reference/v6/

## Adaptive Supertrend
Name:
    Adaptive SuperTrend

Description:
    The Adaptive SuperTrend combines a standard ATR-based SuperTrend line with three
        independent confirmation filters — RSI momentum, ADX trend strength, and a
        Bollinger-Band / Keltner-Channel squeeze detector — to produce high-quality
        directional signals that are suppressed during ranging, low-momentum markets.

        Key Features:
        - SuperTrend line and direction computed with Wilder-style (RMA) ATR, matching
        Pine Script's ta.supertrend() semantics exactly.
        - RSI (Wilder/RMA) crossover through the 50 level used as secondary confirmation:
        an RSI-50 cross in the current trend direction generates an additional signal even
        when no SuperTrend flip has occurred.
        - ADX / DMI computed with Wilder smoothing (matching Pine ta.dmi) provides a
        quantitative trend-strength gate: signals are allowed through only when the market
        is trending (not consolidating) or when ADX exceeds the configured threshold.
        - Squeeze filter identifies consolidation by comparing Bollinger Bands to Keltner
        Channels: when BB is contained within KC, the market is in a squeeze/ranging phase
        and signals are gated out unless ADX confirms otherwise.
        - All outputs are independent Series — no strategy state (TP/SL/position tracking)
        is included, keeping the module pure and composable.
        How to read outputs:
        - ast_market_state      : "TRENDING" or "RANGING" — direct label for the current market regime
        - ast_squeeze == 1      : Same as RANGING (numeric flag for arithmetic/filtering use)
        - ast_adx           : Raw ADX float 0-100 (trend strength; >25 = trending, >50 = strong trend)
        - ast_trend_strength    : ADX rounded to integer — matches the Pine dashboard "Trend Strength" cell exactly
        - ast_long_signal == 1  : Bullish entry signal (SuperTrend flipped up or RSI crossed 50 upwards while bullish)
        - ast_short_signal == 1 : Bearish entry signal (SuperTrend flipped down or RSI crossed 50 downwards while bearish)
        - ast_direction > 0     : Bullish SuperTrend regime
        - ast_direction < 0     : Bearish SuperTrend regime

        Original Pine Script: "Adaptive AI SuperTrend [AlgoPoint]" by Harmony Algo & AlgoPoint.
        https://www.tradingview.com/
        The squeeze detection logic is inspired by John Carter's TTM Squeeze, using the
        relationship between Bollinger Bands and Keltner Channels as a proxy for
        compression before an expansion move.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - atr_length (int): Controls the atr length calculation. Default is 14.
    - multiplier (float): Controls the multiplier calculation. Default is 2.8.
    - rsi_length (int): Controls the rsi length calculation. Default is 14.
    - adx_length (int): Controls the adx length calculation. Default is 14.
    - bb_length (int): Controls the bb length calculation. Default is 20.
    - bb_mult (float): Controls the bb mult calculation. Default is 2.0.
    - kc_mult (float): Controls the kc mult calculation. Default is 1.5.
    - adx_threshold (float): Controls the adx threshold calculation. Default is 25.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ast_trend_14_2.8``, ``ast_direction_14_2.8``, ``ast_upper_band_14_2.8``, ``ast_lower_band_14_2.8``, ``ast_rsi_14_2.8``, ``ast_adx_14_2.8``, ``ast_plus_di_14_2.8``, ``ast_minus_di_14_2.8``, ``ast_squeeze_14_2.8``, ``ast_market_state_14_2.8``, ``ast_trend_strength_14_2.8``, ``ast_long_signal_14_2.8``, ``ast_short_signal_14_2.8``.

Column meaning + practical usage:
    ast_trend_14_2.8:
        Output component; interpret its level or state using the Description and Formula above.
    ast_direction_14_2.8:
        Output component; interpret its level or state using the Description and Formula above.
    ast_upper_band_14_2.8:
        Output component; interpret its level or state using the Description and Formula above.
    ast_lower_band_14_2.8:
        Output component; interpret its level or state using the Description and Formula above.
    ast_rsi_14_2.8:
        Output component; interpret its level or state using the Description and Formula above.
    ast_adx_14_2.8:
        Output component; interpret its level or state using the Description and Formula above.
    ast_plus_di_14_2.8:
        Output component; interpret its level or state using the Description and Formula above.
    ast_minus_di_14_2.8:
        Output component; interpret its level or state using the Description and Formula above.
    ast_squeeze_14_2.8:
        Output component; interpret its level or state using the Description and Formula above.
    ast_market_state_14_2.8:
        Output component; interpret its level or state using the Description and Formula above.
    ast_trend_strength_14_2.8:
        Output component; interpret its level or state using the Description and Formula above.
    ast_long_signal_14_2.8:
        Output component; interpret its level or state using the Description and Formula above.
    ast_short_signal_14_2.8:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ast_trend_14_2.8', 'ast_direction_14_2.8', 'ast_upper_band_14_2.8', 'ast_lower_band_14_2.8', 'ast_rsi_14_2.8', 'ast_adx_14_2.8', 'ast_plus_di_14_2.8', 'ast_minus_di_14_2.8', 'ast_squeeze_14_2.8', 'ast_market_state_14_2.8', 'ast_trend_strength_14_2.8', 'ast_long_signal_14_2.8', 'ast_short_signal_14_2.8']
    df[columns] = bta.adaptive_supertrend(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.adaptive_supertrend(df['high'], df['low'], df['close'])
    df['custom_ast_trend_14_2.8'] = result['ast_trend_14_2.8']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.adaptive_supertrend(df['high'], df['low'], df['close']).add_prefix('adaptive_supertrend_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'ast_upper_band_14_2.8', 'ast_lower_band_14_2.8']].dropna()

More info:
    https://www.tradingview.com/

## Alligator Bands
Name:
    Alligator Bands

Description:
    Alligator indicator bands (jaw/teeth/lips).

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - jaw_length (int): Controls the jaw length calculation. Default is 13.
    - teeth_length (int): Controls the teeth length calculation. Default is 8.
    - lips_length (int): Controls the lips length calculation. Default is 5.
    - jaw_shift (int): Controls the jaw shift calculation. Default is 8.
    - teeth_shift (int): Controls the teeth shift calculation. Default is 5.
    - lips_shift (int): Controls the lips shift calculation. Default is 3.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``jaw``, ``teeth``, ``lips``.

Column meaning + practical usage:
    jaw:
        Output component; interpret its level or state using the Description and Formula above.
    teeth:
        Output component; interpret its level or state using the Description and Formula above.
    lips:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['jaw', 'teeth', 'lips']
    df[columns] = bta.alligator_bands(df['close'])

    # Method 2: Named result and individual column access
    result = bta.alligator_bands(df['close'])
    df['custom_jaw'] = result['jaw']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.alligator_bands(df['close']).add_prefix('alligator_bands_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.alligator_bands()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'jaw']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Alpha Sutte
Name:
    Alpha-Sutte Model

Description:
    The estimate starts on candle five using only earlier closes. The bands and
    combination use current data.
    Earliest meaningful default value or event on a dense series: candle 2.

Sources:
    SegaRKO, Pine Script v4, archive 15440, revision 22650.
    https://github.com/webclinic017/Financial-Models-PineScript-/blob/34d7182795819c1efc7b034af4c3af9ab19b1376/%CE%B1-Sutte%20Model

Formula:
    Weight three consecutive price changes by half the more recent close divided by
    the sum of each pair. Add their mean to the previous close.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 1.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sutte_estimate, sutte_low, sutte_high, sutte_combo.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['sutte_estimate', 'sutte_low', 'sutte_high', 'sutte_combo']
    df[columns] = bta.alpha_sutte(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.alpha_sutte(length=5, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Archer Moving Averages Trends
Name:
    Archer Moving Averages Trends

Description:
    Archer Moving Averages Trends (AMAT).

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - fast_length (int): Controls the fast length calculation. Default is 8.
    - slow_length (int): Controls the slow length calculation. Default is 21.
    - lookback (int): Controls the lookback calculation. Default is 2.
    - ma_type (str): Controls the ma type calculation. Default is 'EMA'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``amat_long``, ``amat_short``.

Column meaning + practical usage:
    amat_long:
        Output component; interpret its level or state using the Description and Formula above.
    amat_short:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['amat_long', 'amat_short']
    df[columns] = bta.archer_moving_averages_trends(df['close'])

    # Method 2: Named result and individual column access
    result = bta.archer_moving_averages_trends(df['close'])
    df['custom_amat_long'] = result['amat_long']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.archer_moving_averages_trends(df['close']).add_prefix('archer_moving_averages_trends_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.archer_moving_averages_trends()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'amat_long']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Arnaud Legoux Moving Average
Name:
    Arnaud Legoux Moving Average

Description:
    Arnaud Legoux Moving Average (ALMA).

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - sigma (float): Controls the sigma calculation. Default is 6.0.
    - distribution_offset (float): Controls the distribution offset calculation. Default is 0.85.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``alma``.

Column meaning + practical usage:
    alma:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['alma'] = bta.arnaud_legoux_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.arnaud_legoux_moving_average(df['close'])
    df['custom_arnaud_legoux_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.arnaud_legoux_moving_average(df['close']).rename('arnaud_legoux_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.arnaud_legoux_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'alma']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Aroon
Name:
    Aroon

Description:
    Aroon & Aroon Oscillator (AROON).

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - length (int): Primary lookback length. Default is 14.
    - scalar (float): Controls the scalar calculation. Default is 100.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``aroon_up``, ``aroon_down``, ``aroon_osc``.

Column meaning + practical usage:
    aroon_up:
        Output component; interpret its level or state using the Description and Formula above.
    aroon_down:
        Output component; interpret its level or state using the Description and Formula above.
    aroon_osc:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['aroon_up', 'aroon_down', 'aroon_osc']
    df[columns] = bta.aroon(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.aroon(df['high'], df['low'])
    df['custom_aroon_up'] = result['aroon_up']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.aroon(df['high'], df['low']).add_prefix('aroon_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.aroon()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'aroon_up']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Average Directional Index
Name:
    Average Directional Index

Description:
    Average Directional Movement (ADX).

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - signal_length (int | None): Controls the signal length calculation. Default is None.
    - scalar (float): Controls the scalar calculation. Default is 100.
    - drift (int): Controls the drift calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``adx``, ``dmp``, ``dmn``.

Column meaning + practical usage:
    adx:
        Output component; interpret its level or state using the Description and Formula above.
    dmp:
        Output component; interpret its level or state using the Description and Formula above.
    dmn:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['adx', 'dmp', 'dmn']
    df[columns] = bta.average_directional_index(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.average_directional_index(df['high'], df['low'], df['close'])
    df['custom_adx'] = result['adx']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.average_directional_index(df['high'], df['low'], df['close']).add_prefix('average_directional_index_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'adx']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Averager
Name:
    Averager

Description:
    Closed-bar calculations for Averager.
    First finite candle on the reference path (one-based): avg_low=1, avg_high=1, avg_level1=1, avg_level2=1, avg_level3=1, avg_level4=1, avg_level5=1, avg_up=1, avg_down=1.

Sources:
    gnutovv, Pine Script v5, archive 3470, revision 3482 (MPL-2.0).
    https://www.tradingview.com/script/pdUGLvq0-averager/

Formula:
    Divide the trailing high-low span into six intervals. Fast and slow averages determine direction.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - period (int): Period in bars. Default is 45.
    - fast (int): Fast in bars. Default is 3.
    - slow (int): Slow in bars. Default is 8.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns avg_low, avg_high, avg_level1, avg_level2, avg_level3, avg_level4, avg_level5, avg_up, avg_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['avg_low', 'avg_high', 'avg_level1', 'avg_level2', 'avg_level3', 'avg_level4', 'avg_level5', 'avg_up', 'avg_down']] = bta.averager(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.averager(period=48, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Bollinger Trend
Name:
    Bollinger Trend Indicator

Description:
    The Bollinger Trend Indicator calculates the trend based on the difference
        between short and long Bollinger Bands.

        https://www.tradingview.com/script/UtMK7hNw-Bollinger-Trend/

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - short_length (int): Controls the short length calculation. Default is 20.
    - long_length (int): Controls the long length calculation. Default is 50.
    - std_dev (float): Controls the std dev calculation. Default is 2.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``bbtrend``.

Column meaning + practical usage:
    bbtrend:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['bbtrend'] = bta.bollinger_trend(df['close'])

    # Method 2: Named result and custom column
    result = bta.bollinger_trend(df['close'])
    df['custom_bollinger_trend'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.bollinger_trend(df['close']).rename('bollinger_trend_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.bollinger_trend()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'bbtrend']].dropna()

More info:
    https://www.tradingview.com/script/UtMK7hNw-Bollinger-Trend/

## Bollinger Trend Fast With Ma
Name:
    Bollinger Trend Indicator with Selectable Moving Average

Description:
    This function calculates a more responsive Bollinger Trend (BBTrend) and applies a
        selected moving average to the BBTrend.

        https://www.tradingview.com/script/UtMK7hNw-Bollinger-Trend/

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - short_length (int): Controls the short length calculation. Default is 10.
    - long_length (int): Controls the long length calculation. Default is 50.
    - short_stddev (float): Controls the short stddev calculation. Default is 1.0.
    - long_stddev (float): Controls the long stddev calculation. Default is 2.0.
    - ma_type (str): Controls the ma type calculation. Default is 'SMA'.
    - ma_length (int): Controls the ma length calculation. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``bbtrend``, ``bbtrend_ma``.

Column meaning + practical usage:
    bbtrend:
        Output component; interpret its level or state using the Description and Formula above.
    bbtrend_ma:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['bbtrend', 'bbtrend_ma']
    df[columns] = bta.bollinger_trend_fast_with_ma(df['close'])

    # Method 2: Named result and individual column access
    result = bta.bollinger_trend_fast_with_ma(df['close'])
    df['custom_bbtrend'] = result['bbtrend']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.bollinger_trend_fast_with_ma(df['close']).add_prefix('bollinger_trend_fast_with_ma_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.bollinger_trend_fast_with_ma()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'bbtrend']].dropna()

More info:
    https://www.tradingview.com/script/UtMK7hNw-Bollinger-Trend/

## Breakout Follow Through
Name:
    Breakout Follow Through

Description:
    Closed-bar outputs for Breakout Map - Follow-Through Stats.
    Event or state columns: bft_direction, bft_success, bft_failure, bft_expired, bft_up, bft_down, bft_up_ok, bft_down_ok.

Sources:
    TradeVectorLabs, Pine Script v6, archive 133415, revision 234085.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/vtS5DJoD_Breakout%20Map%20-%20Follow-Through%20Stats.pine

Formula:
    Track one buffered breakout at a time with fixed entry ATR, resolving failure before target and timeout.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - atr_length (int): Atr length in bars. Default is 14.
    - buffer (float): Buffer coefficient. Default is 0.1.
    - target (float): Target coefficient. Default is 1.5.
    - failure (float): Failure coefficient. Default is 1.0.
    - max_bars (int): Max bars in bars. Default is 30.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns bft_direction, bft_success, bft_failure, bft_expired, bft_up, bft_down, bft_up_ok, bft_down_ok.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['bft_direction', 'bft_success', 'bft_failure', 'bft_expired', 'bft_up', 'bft_down', 'bft_up_ok', 'bft_down_ok']
    df[columns] = bta.breakout_follow_through(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.breakout_follow_through(length=22, max_bars=5, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Breakouts
Name:
    S/R Breakouts and Retests

Description:
    Makes it easy to work with Support and Resistance.
        Find Retests, Breakouts, and the next levels.

        https://www.tradingview.com/script/iHKi8BGJ-S-R-Breakouts-and-Retests/

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``support_level``, ``resistance_level``, ``support_breakout``, ``resistance_breakout``, ``support_retest``, ``potential_support_retest``, ``resistance_retest``, ``potential_resistance_retest``.

Column meaning + practical usage:
    support_level:
        Output component; interpret its level or state using the Description and Formula above.
    resistance_level:
        Output component; interpret its level or state using the Description and Formula above.
    support_breakout:
        Output component; interpret its level or state using the Description and Formula above.
    resistance_breakout:
        Output component; interpret its level or state using the Description and Formula above.
    support_retest:
        Output component; interpret its level or state using the Description and Formula above.
    potential_support_retest:
        Output component; interpret its level or state using the Description and Formula above.
    resistance_retest:
        Output component; interpret its level or state using the Description and Formula above.
    potential_resistance_retest:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['support_level', 'resistance_level', 'support_breakout', 'resistance_breakout', 'support_retest', 'potential_support_retest', 'resistance_retest', 'potential_resistance_retest']
    df[columns] = bta.breakouts(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.breakouts(df['high'], df['low'], df['close'])
    df['custom_support_level'] = result['support_level']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.breakouts(df['high'], df['low'], df['close']).add_prefix('breakouts_')
    df = df.join(result)

    # Practical usage: select rows where support_breakout is active
    signals = df.loc[df['support_breakout'].fillna(False)]

More info:
    https://www.tradingview.com/script/iHKi8BGJ-S-R-Breakouts-and-Retests/

## Btc Macro Bull Bear Cycles
Name:
    BTC Macro Bull & Bear Cycles

Description:
    Pine Script conversion of the BTC Macro Bull/Bear cycle regime model.
        The indicator classifies each bar into macro bull or bear phases using
        fixed transition dates, then tracks cycle metrics from each regime start.

        Key Features:
        - Date-based macro regime state (`1` bull, `-1` bear)
        - Transition marker on each bull/bear switch
        - Cycle anchor price (previous cycle extremum, or open on first cycle)
        - Running cycle extremum (high in bull, low in bear)
        - Running cycle percentage change and elapsed days

        Based on Pine script:
        "BTC Macro Bull & Bear Cycles"

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - time (pandas.Series | None): Controls the time calculation. Default is None.
    - start_date (str): Controls the start date calculation. Default is '2017-10-01'.
    - peak1_date (str): Controls the peak1 date calculation. Default is '2017-12-11'.
    - bottom1_date (str): Controls the bottom1 date calculation. Default is '2018-12-10'.
    - peak2_date (str): Controls the peak2 date calculation. Default is '2021-11-08'.
    - bottom2_date (str): Controls the bottom2 date calculation. Default is '2022-11-21'.
    - peak3_date (str): Controls the peak3 date calculation. Default is '2025-10-06'.
    - projected_bear_days (int): Controls the projected bear days calculation. Default is 357.
    - detailed_names (bool): Controls the detailed names calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``btc_cycle_state``, ``btc_cycle_is_new``, ``btc_cycle_start``, ``btc_cycle_extremum``, ``btc_cycle_pct``, ``btc_cycle_days``.

Column meaning + practical usage:
    btc_cycle_state:
        Output component; interpret its level or state using the Description and Formula above.
    btc_cycle_is_new:
        Output component; interpret its level or state using the Description and Formula above.
    btc_cycle_start:
        Output component; interpret its level or state using the Description and Formula above.
    btc_cycle_extremum:
        Output component; interpret its level or state using the Description and Formula above.
    btc_cycle_pct:
        Output component; interpret its level or state using the Description and Formula above.
    btc_cycle_days:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd
    timestamps = pd.Series(df.index, index=df.index)
    columns = [
        'btc_cycle_state', 'btc_cycle_is_new', 'btc_cycle_start',
        'btc_cycle_extremum', 'btc_cycle_pct', 'btc_cycle_days',
    ]

    # Method 1: Direct multi-column assignment
    columns = ['btc_cycle_state', 'btc_cycle_is_new', 'btc_cycle_start', 'btc_cycle_extremum', 'btc_cycle_pct', 'btc_cycle_days']
    df[columns] = bta.btc_macro_bull_bear_cycles(
        df['open'], df['high'], df['low'], df['close'], time=timestamps
    )

    # Method 2: Named result and individual column access
    result = bta.btc_macro_bull_bear_cycles(
        df['open'], df['high'], df['low'], df['close'], time=timestamps
    )
    df['custom_btc_cycle_state'] = result['btc_cycle_state']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.btc_macro_bull_bear_cycles(
        df['open'], df['high'], df['low'], df['close'], time=timestamps
    ).add_prefix('btc_macro_bull_bear_cycles_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'btc_cycle_state']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Chande Kroll Stop
Name:
    Chande Kroll Stop

Description:
    Chande Kroll Stop (CKSP).

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - atr_length (int): Controls the atr length calculation. Default is 10.
    - atr_scalar (float): Controls the atr scalar calculation. Default is 1.0.
    - stop_length (int): Controls the stop length calculation. Default is 9.
    - trading_view_mode (bool): Controls the trading view mode calculation. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``long_stop``, ``short_stop``.

Column meaning + practical usage:
    long_stop:
        Output component; interpret its level or state using the Description and Formula above.
    short_stop:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['long_stop', 'short_stop']
    df[columns] = bta.chande_kroll_stop(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.chande_kroll_stop(df['high'], df['low'], df['close'])
    df['custom_long_stop'] = result['long_stop']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.chande_kroll_stop(df['high'], df['low'], df['close']).add_prefix('chande_kroll_stop_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'long_stop']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Choppiness Index
Name:
    Choppiness Index

Description:
    Choppiness Index (CHOP).

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - atr_length (int): Controls the atr length calculation. Default is 1.
    - use_natural_log (bool): Controls the use natural log calculation. Default is False.
    - scalar (float): Controls the scalar calculation. Default is 100.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``chop``.

Column meaning + practical usage:
    chop:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['chop'] = bta.choppiness_index(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.choppiness_index(df['high'], df['low'], df['close'])
    df['custom_choppiness_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.choppiness_index(df['high'], df['low'], df['close']).rename('choppiness_index_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'chop']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Consolidation Breakout
Name:
    Consolidation Breakout

Description:
    Closed-bar outputs for Consolidation zones + Breakout.
    First finite candle on the reference path (one-based):
    cons_high=1, cons_low=1.
    Event or state columns: consolidating, cons_long, cons_short.

Sources:
    Apicode, Pine Script v6, archive 22718, revision 190518.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/K50esXWb_Consolidation%20zones%20%2B%20Breakout.pine

Formula:
    Sustained narrow range relative to ATR followed by a close outside the prior zone.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 10.
    - min_bars (int): Min bars in bars. Default is 8.
    - atr_length (int): Atr length in bars. Default is 14.
    - multiplier (float): Multiplier coefficient. Default is 2.7.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns cons_high, cons_low, consolidating, cons_long, cons_short.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['cons_high', 'cons_low', 'consolidating', 'cons_long', 'cons_short']
    df[columns] = bta.consolidation_breakout(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.consolidation_breakout(length=12, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Cross Signals
Name:
    Cross Signals

Description:
    Cross Signals Indicator.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - signal (pandas.Series): Controls the signal calculation.
    - level_a (float): Controls the level a calculation. Default is 30.0.
    - level_b (float): Controls the level b calculation. Default is 70.0.
    - above (bool): Controls the above calculation. Default is True.
    - long (bool): Controls the long calculation. Default is True.
    - as_bool (bool): Controls the as bool calculation. Default is False.
    - trade_offset (int): Controls the trade offset calculation. Default is 0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``cross_trend``, ``cross_trades``, ``cross_entries``, ``cross_exits``, ``cross_long``, ``cross_short``.

Column meaning + practical usage:
    cross_trend:
        Output component; interpret its level or state using the Description and Formula above.
    cross_trades:
        Output component; interpret its level or state using the Description and Formula above.
    cross_entries:
        Output component; interpret its level or state using the Description and Formula above.
    cross_exits:
        Output component; interpret its level or state using the Description and Formula above.
    cross_long:
        Output component; interpret its level or state using the Description and Formula above.
    cross_short:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['cross_trend', 'cross_trades', 'cross_entries', 'cross_exits', 'cross_long', 'cross_short']
    df[columns] = bta.cross_signals(df['close'].rolling(9).mean())

    # Method 2: Named result and individual column access
    result = bta.cross_signals(df['close'].rolling(9).mean())
    df['custom_cross_trend'] = result['cross_trend']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.cross_signals(df['close'].rolling(9).mean()).add_prefix('cross_signals_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'cross_trend']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Decay
Name:
    Decay

Description:
    Decay Indicator.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 5.
    - mode (str): Controls the mode calculation. Default is 'linear'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``decay_lin``.

Column meaning + practical usage:
    decay_lin:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['decay_lin'] = bta.decay(df['close'])

    # Method 2: Named result and custom column
    result = bta.decay(df['close'])
    df['custom_decay'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.decay(df['close']).rename('decay_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.decay()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'decay_lin']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Decreasing
Name:
    Decreasing

Description:
    Decreasing Indicator.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 1.
    - strict (bool): Controls the strict calculation. Default is False.
    - as_int (bool): Controls the as int calculation. Default is True.
    - percent (float | None): Controls the percent calculation. Default is None.
    - drift (int): Controls the drift calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``decreasing``.

Column meaning + practical usage:
    decreasing:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['decreasing'] = bta.decreasing(df['close'])

    # Method 2: Named result and custom column
    result = bta.decreasing(df['close'])
    df['custom_decreasing'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.decreasing(df['close']).rename('decreasing_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.decreasing()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'decreasing']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Detrended Price Oscillator
Name:
    Detrended Price Oscillator

Description:
    Detrended Price Oscillator (DPO).

    Centered values are chart coordinates. At row t they subtract the moving
    average ending floor(length / 2) + 1 bars later (11 for length 20).
    For signals use centered=False, which subtracts a past average, or delay
    the centered output by that many bars to preserve its formula. Avoid
    negative offsets and backward filling when simulating live decisions.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - centered (bool): Controls the centered calculation. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``dpo``.

Column meaning + practical usage:
    dpo:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['dpo'] = bta.detrended_price_oscillator(df['close'], centered=False)

    # Method 2: Named result and custom column
    result = bta.detrended_price_oscillator(df['close'], centered=False)
    df['custom_detrended_price_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.detrended_price_oscillator(df['close'], centered=False).rename('detrended_price_oscillator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.detrended_price_oscillator(centered=False)
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'dpo']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Double Exponential Moving Average
Name:
    Double Exponential Moving Average

Description:
    Double Exponential Moving Average (DEMA)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``dema``.

Column meaning + practical usage:
    dema:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['dema'] = bta.double_exponential_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.double_exponential_moving_average(df['close'])
    df['custom_double_exponential_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.double_exponential_moving_average(df['close']).rename('double_exponential_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.double_exponential_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'dema']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Dynamic Extreme Channels Reversals
Name:
    Dynamic Extreme Channels & Reversals

Description:
    Pine Script conversion of LuxAlgo's Dynamic Extreme Channels & Reversals.
        The indicator tracks adaptive upper/lower extremes using stateful counters,
        resets levels after a configurable lookback timeout, and emits reversal
        signals when fresh extremes reject through the channel midline.

        Key Features:
        - Stateful extreme tracking (no rolling max/min)
        - Timed reset interpolation via `reset_alpha`
        - Midline and trend regime detection
        - Reversal signals (bullish/bearish)
        - Optional trailing-stop mode output
        - Channel width and price position dashboard metrics

        Based on LuxAlgo TradingView script:
        "Dynamic Extreme Channels & Reversals [LuxAlgo]"

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - lookback (int): Controls the lookback calculation. Default is 20.
    - reset_alpha (float): Controls the reset alpha calculation. Default is 50.0.
    - trailing_mode (bool): Controls the trailing mode calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``decr_upper_20_50``, ``decr_mid_20_50``, ``decr_lower_20_50``, ``decr_trend_20_50``, ``decr_trailing_stop_20_50``, ``decr_bullish_signal_20_50``, ``decr_bearish_signal_20_50``, ``decr_channel_width_pct_20_50``, ``decr_price_position_pct_20_50``, ``decr_upper_counter_20_50``, ``decr_lower_counter_20_50``, ``decr_trend_text_20_50``, ``decr_trailing_mode_20_50``.

Column meaning + practical usage:
    decr_upper_20_50:
        Output component; interpret its level or state using the Description and Formula above.
    decr_mid_20_50:
        Output component; interpret its level or state using the Description and Formula above.
    decr_lower_20_50:
        Output component; interpret its level or state using the Description and Formula above.
    decr_trend_20_50:
        Output component; interpret its level or state using the Description and Formula above.
    decr_trailing_stop_20_50:
        Output component; interpret its level or state using the Description and Formula above.
    decr_bullish_signal_20_50:
        Output component; interpret its level or state using the Description and Formula above.
    decr_bearish_signal_20_50:
        Output component; interpret its level or state using the Description and Formula above.
    decr_channel_width_pct_20_50:
        Output component; interpret its level or state using the Description and Formula above.
    decr_price_position_pct_20_50:
        Output component; interpret its level or state using the Description and Formula above.
    decr_upper_counter_20_50:
        Output component; interpret its level or state using the Description and Formula above.
    decr_lower_counter_20_50:
        Output component; interpret its level or state using the Description and Formula above.
    decr_trend_text_20_50:
        Output component; interpret its level or state using the Description and Formula above.
    decr_trailing_mode_20_50:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['decr_upper_20_50', 'decr_mid_20_50', 'decr_lower_20_50', 'decr_trend_20_50', 'decr_trailing_stop_20_50', 'decr_bullish_signal_20_50', 'decr_bearish_signal_20_50', 'decr_channel_width_pct_20_50', 'decr_price_position_pct_20_50', 'decr_upper_counter_20_50', 'decr_lower_counter_20_50', 'decr_trend_text_20_50', 'decr_trailing_mode_20_50']
    df[columns] = bta.dynamic_extreme_channels_reversals(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.dynamic_extreme_channels_reversals(df['high'], df['low'], df['close'])
    df['custom_decr_upper_20_50'] = result['decr_upper_20_50']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.dynamic_extreme_channels_reversals(df['high'], df['low'], df['close']).add_prefix('dynamic_extreme_channels_reversals_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'decr_upper_20_50', 'decr_lower_20_50']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Evasive Supertrend
Name:
    Evasive SuperTrend

Description:
    Pine Script conversion of LuxAlgo's "Evasive SuperTrend".
        It extends classic SuperTrend with a noise-avoidance rule: when price gets
        too close to the active band (within `noise_threshold * ATR`), the band is
        pushed away by `expansion_alpha * ATR` to reduce whipsaws.

        Key Features:
        - ATR-based dynamic base bands from HL2
        - Adaptive noisy-zone expansion logic
        - Trend state (+1 bull / -1 bear) and flip detection
        - Bull/Bear switch signals

        Based on LuxAlgo TradingView script:
        "Evasive SuperTrend [LuxAlgo]"

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - multiplier (float): Controls the multiplier calculation. Default is 3.0.
    - noise_threshold (float): Controls the noise threshold calculation. Default is 1.0.
    - expansion_alpha (float): Controls the expansion alpha calculation. Default is 0.5.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``evst_band_10_3_1_0.5``, ``evst_trend_10_3_1_0.5``, ``evst_is_noisy_10_3_1_0.5``, ``evst_trend_changed_10_3_1_0.5``, ``evst_bull_signal_10_3_1_0.5``, ``evst_bear_signal_10_3_1_0.5``, ``evst_src_10_3_1_0.5``, ``evst_atr_10_3_1_0.5``, ``evst_upper_base_10_3_1_0.5``, ``evst_lower_base_10_3_1_0.5``.

Column meaning + practical usage:
    evst_band_10_3_1_0.5:
        Output component; interpret its level or state using the Description and Formula above.
    evst_trend_10_3_1_0.5:
        Output component; interpret its level or state using the Description and Formula above.
    evst_is_noisy_10_3_1_0.5:
        Output component; interpret its level or state using the Description and Formula above.
    evst_trend_changed_10_3_1_0.5:
        Output component; interpret its level or state using the Description and Formula above.
    evst_bull_signal_10_3_1_0.5:
        Output component; interpret its level or state using the Description and Formula above.
    evst_bear_signal_10_3_1_0.5:
        Output component; interpret its level or state using the Description and Formula above.
    evst_src_10_3_1_0.5:
        Output component; interpret its level or state using the Description and Formula above.
    evst_atr_10_3_1_0.5:
        Output component; interpret its level or state using the Description and Formula above.
    evst_upper_base_10_3_1_0.5:
        Output component; interpret its level or state using the Description and Formula above.
    evst_lower_base_10_3_1_0.5:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['evst_band_10_3_1_0.5', 'evst_trend_10_3_1_0.5', 'evst_is_noisy_10_3_1_0.5', 'evst_trend_changed_10_3_1_0.5', 'evst_bull_signal_10_3_1_0.5', 'evst_bear_signal_10_3_1_0.5', 'evst_src_10_3_1_0.5', 'evst_atr_10_3_1_0.5', 'evst_upper_base_10_3_1_0.5', 'evst_lower_base_10_3_1_0.5']
    df[columns] = bta.evasive_supertrend(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.evasive_supertrend(df['high'], df['low'], df['close'])
    df['custom_evst_band_10_3_1_0.5'] = result['evst_band_10_3_1_0.5']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.evasive_supertrend(df['high'], df['low'], df['close']).add_prefix('evasive_supertrend_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'evst_upper_base_10_3_1_0.5', 'evst_lower_base_10_3_1_0.5']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Expanded Cloud
Name:
    Expanded Cloud

Description:
    The Expanded Cloud indicator creates dynamic support and resistance bands that expand
        based on price volatility and trend changes. It calculates rolling highs and lows over
        a specified period, then applies an expansion algorithm that adjusts these bands based
        on price movements and a reactivity parameter. The indicator identifies trend changes
        when the expanded bands interact with the rolling bands in specific ways.
        The tool is super easy to use. Traders can identify bigger or smaller trends just by adjusting the length from the settings panel.
        Trend identification is based on Donchian Channels. An uptrend is indicated when the cloud is located below the price, while a downtrend is indicated when the cloud is above it.
        The expansion percentage allows traders to control the sensitivity of the bands to price changes, making it a versatile tool for various trading strategies.
        This is a Python implementation of the LuxAlgo Expanded Cloud indicator from TradingView.

        https://www.tradingview.com/script/7FJ0Xvpe-Expanded-Cloud-LuxAlgo/

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - expansion_pct (float): Controls the expansion pct calculation. Default is 50.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ec_upper``, ``ec_lower``, ``ec_upper_expansion``, ``ec_lower_expansion``, ``ec_expansion_source``, ``ec_trend``, ``ec_signal``.

Column meaning + practical usage:
    ec_upper:
        Output component; interpret its level or state using the Description and Formula above.
    ec_lower:
        Output component; interpret its level or state using the Description and Formula above.
    ec_upper_expansion:
        Output component; interpret its level or state using the Description and Formula above.
    ec_lower_expansion:
        Output component; interpret its level or state using the Description and Formula above.
    ec_expansion_source:
        Output component; interpret its level or state using the Description and Formula above.
    ec_trend:
        Output component; interpret its level or state using the Description and Formula above.
    ec_signal:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ec_upper', 'ec_lower', 'ec_upper_expansion', 'ec_lower_expansion', 'ec_expansion_source', 'ec_trend', 'ec_signal']
    df[columns] = bta.expanded_cloud(df['close'])

    # Method 2: Named result and individual column access
    result = bta.expanded_cloud(df['close'])
    df['custom_ec_upper'] = result['ec_upper']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.expanded_cloud(df['close']).add_prefix('expanded_cloud_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.expanded_cloud()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'ec_upper', 'ec_lower']].dropna()

More info:
    https://www.tradingview.com/script/7FJ0Xvpe-Expanded-Cloud-LuxAlgo/

## Exponential Moving Average
Name:
    Exponential Moving Average (EMA)

Description:
    The Exponential Moving Average is a type of weighted moving average that gives
        more weight to recent prices, making it more responsive to new information
        compared to the Simple Moving Average (SMA). The weighting decreases exponentially
        for older data points.

Formula:
    EMA(t) = Price(t) × α + EMA(t-1) × (1 - α)
        where α = 2 / (length + 1)
        Interpretation:
        - Trend Identification: Price above EMA suggests uptrend, below suggests downtrend
        - Support/Resistance: EMA acts as dynamic support in uptrends, resistance in downtrends
        - Crossovers: Price crossing above EMA can signal bullish momentum, crossing below bearish
        - Multiple EMAs: Shorter EMA crossing above longer EMA (golden cross) is bullish signal
        - Responsiveness: EMA reacts faster to price changes than SMA due to exponential weighting
        The EMA is widely used in trading systems, trend following strategies, and as a
        component in more complex indicators like MACD and PPO.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 21.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``ema``.

Column meaning + practical usage:
    ema:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['ema'] = bta.exponential_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.exponential_moving_average(df['close'])
    df['custom_exponential_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.exponential_moving_average(df['close']).rename('exponential_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.exponential_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'ema']].dropna()

More info:
    Standard technical analysis indicator
        Widely documented in technical analysis literature

## Extreme Hma Atr Bands
Name:
    Extreme HMA ATR Bands

Description:
    Pine Script conversion of "Extreme HMA ATR Bands" by MisinkoMaster.
        The indicator builds adaptive channel bands from a transformed source series
        and ATR width, then tracks a persistent trend state based on source breakouts
        above/below the channel.

        Key Features:
        - Ema-based source smoothing with nested highest/lowest envelope transforms
        - ATR (Wilder RMA) channel expansion around midline
        - Persistent trend state (1 bullish, -1 bearish, 0 neutral warm-up)
        - Breakout conditions and trend-change markers

        Based on TradingView script:
        "Extreme HMA ATR Bands"

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - source_series (pandas.Series | None): Controls the source series calculation. Default is None.
    - length (int): Primary lookback length. Default is 33.
    - atr_length (int): Controls the atr length calculation. Default is 30.
    - atr_multiplier (float): Controls the atr multiplier calculation. Default is 0.7.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ehab_upper_33_30_0.7``, ``ehab_mid_33_30_0.7``, ``ehab_lower_33_30_0.7``, ``ehab_trend_33_30_0.7``, ``ehab_long_33_30_0.7``, ``ehab_short_33_30_0.7``, ``ehab_trend_changed_33_30_0.7``, ``ehab_atr_33_30_0.7``, ``ehab_hhh_33_30_0.7``, ``ehab_lll_33_30_0.7``.

Column meaning + practical usage:
    ehab_upper_33_30_0.7:
        Output component; interpret its level or state using the Description and Formula above.
    ehab_mid_33_30_0.7:
        Output component; interpret its level or state using the Description and Formula above.
    ehab_lower_33_30_0.7:
        Output component; interpret its level or state using the Description and Formula above.
    ehab_trend_33_30_0.7:
        Output component; interpret its level or state using the Description and Formula above.
    ehab_long_33_30_0.7:
        Output component; interpret its level or state using the Description and Formula above.
    ehab_short_33_30_0.7:
        Output component; interpret its level or state using the Description and Formula above.
    ehab_trend_changed_33_30_0.7:
        Output component; interpret its level or state using the Description and Formula above.
    ehab_atr_33_30_0.7:
        Output component; interpret its level or state using the Description and Formula above.
    ehab_hhh_33_30_0.7:
        Output component; interpret its level or state using the Description and Formula above.
    ehab_lll_33_30_0.7:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ehab_upper_33_30_0.7', 'ehab_mid_33_30_0.7', 'ehab_lower_33_30_0.7', 'ehab_trend_33_30_0.7', 'ehab_long_33_30_0.7', 'ehab_short_33_30_0.7', 'ehab_trend_changed_33_30_0.7', 'ehab_atr_33_30_0.7', 'ehab_hhh_33_30_0.7', 'ehab_lll_33_30_0.7']
    df[columns] = bta.extreme_hma_atr_bands(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.extreme_hma_atr_bands(df['high'], df['low'], df['close'])
    df['custom_ehab_upper_33_30_0.7'] = result['ehab_upper_33_30_0.7']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.extreme_hma_atr_bands(df['high'], df['low'], df['close']).add_prefix('extreme_hma_atr_bands_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'ehab_upper_33_30_0.7', 'ehab_lower_33_30_0.7']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Filtered False Breakout
Name:
    Filtered False Breakout Detector

Description:
    When enabled the breakout volume must exceed the volume on the level bar.
    Earliest meaningful default value or event on a dense series: candle 8.

Sources:
    vikprimus, Pine Script v6, archive 123878, revision 222161.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/lV3NL7jO_Filtered%20False%20Breakout%20Detector.pine

Formula:
    Test a local extreme two bars ago, a break on the previous bar and a return
    across that level at this close.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - lookback (int): Reference window. Default is 5.
    - volume_filter (bool): Require higher breakout volume. Default is True.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns fbo_bull, fbo_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['fbo_bull', 'fbo_bear']
    df[columns] = bta.filtered_false_breakout(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.filtered_false_breakout(lookback=8, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Fractal Weighted Moving Average
Name:
    Fractal Weighted Moving Average

Description:
    Fractal Weighted Moving Average (FWMA).

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``fwma``.

Column meaning + practical usage:
    fwma:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['fwma'] = bta.fractal_weighted_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.fractal_weighted_moving_average(df['close'])
    df['custom_fractal_weighted_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.fractal_weighted_moving_average(df['close']).rename('fractal_weighted_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.fractal_weighted_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'fwma']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Frama Channel
Name:
    FRAMA Channel

Description:
    The FRAMA Channel is a trend-following indicator that utilizes the Fractal Adaptive
        Moving Average (FRAMA) to create a dynamic channel around the price. The indicator
        helps identify uptrends, downtrends, and ranging markets by examining the relationship
        between the price and the channel's boundaries.

        Key Features:
        - Dynamic FRAMA Channel with adaptive sensitivity based on market fractal dimension
        - Trend change signals with arrows showing price or average volume
        - Ranging market detection when price stays within channel bounds
        - Color-coded candles and channel bands for visual trend identification
        - Customizable display of price or average volume at trend change points
        The indicator adapts to market conditions:
        - In trending markets: Less sensitive to reduce noise
        - In ranging markets: More sensitive to capture price movements
        - Neutral detection: When price crosses the FRAMA line without band breakout

        Based on BigBeluga's FRAMA Channel indicator for TradingView
        https://www.tradingview.com/script/frama-channel-bigbeluga/
        The core idea uses the fractal nature of markets to adapt to different conditions.
        When price crosses upper/lower bands, it signals trend shifts. If price remains
        within the channel, the market is likely in a ranging phase with low momentum.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 26.
    - distance (float): Controls the distance calculation. Default is 1.5.
    - volatility_period (int): Controls the volatility period calculation. Default is 200.
    - smoothing (int): Controls the smoothing calculation. Default is 5.
    - color_candles (bool): Controls the color candles calculation. Default is True.
    - signals_data (str): Controls the signals data calculation. Default is 'Price'.
    - volume (pandas.Series | None): Traded volume. Default is None.
    - debug (bool): Controls the debug calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``frama``, ``frama_upper``, ``frama_lower``, ``frama_volatility``, ``frama_breakout_up``, ``frama_breakout_down``, ``frama_signal_up``, ``frama_signal_down``, ``frama_signal_up_value``, ``frama_signal_down_value``, ``frama_color``, ``frama_raw``, ``frama_pre_smooth``, ``hlc3``, ``close_cross_frama``, ``candle_color``.

Column meaning + practical usage:
    frama:
        Output component; interpret its level or state using the Description and Formula above.
    frama_upper:
        Output component; interpret its level or state using the Description and Formula above.
    frama_lower:
        Output component; interpret its level or state using the Description and Formula above.
    frama_volatility:
        Output component; interpret its level or state using the Description and Formula above.
    frama_breakout_up:
        Output component; interpret its level or state using the Description and Formula above.
    frama_breakout_down:
        Output component; interpret its level or state using the Description and Formula above.
    frama_signal_up:
        Output component; interpret its level or state using the Description and Formula above.
    frama_signal_down:
        Output component; interpret its level or state using the Description and Formula above.
    frama_signal_up_value:
        Output component; interpret its level or state using the Description and Formula above.
    frama_signal_down_value:
        Output component; interpret its level or state using the Description and Formula above.
    frama_color:
        Output component; interpret its level or state using the Description and Formula above.
    frama_raw:
        Output component; interpret its level or state using the Description and Formula above.
    frama_pre_smooth:
        Output component; interpret its level or state using the Description and Formula above.
    hlc3:
        Output component; interpret its level or state using the Description and Formula above.
    close_cross_frama:
        Output component; interpret its level or state using the Description and Formula above.
    candle_color:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['frama', 'frama_upper', 'frama_lower', 'frama_volatility', 'frama_breakout_up', 'frama_breakout_down', 'frama_signal_up', 'frama_signal_down', 'frama_signal_up_value', 'frama_signal_down_value', 'frama_color', 'frama_raw', 'frama_pre_smooth', 'hlc3', 'close_cross_frama', 'candle_color']
    df[columns] = bta.frama_channel(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.frama_channel(df['high'], df['low'], df['close'])
    df['custom_frama'] = result['frama']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.frama_channel(df['high'], df['low'], df['close']).add_prefix('frama_channel_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'frama_upper', 'frama_lower']].dropna()

More info:
    https://www.tradingview.com/script/frama-channel-bigbeluga/

## Gann Hilo Activator
Name:
    Gann HiLo Activator (HILO)

Description:
    The Gann High Low Activator Indicator was created by Robert Krausz.
        It is a moving average based trend indicator consisting of two different
        moving averages (tracked for highs and lows).
        The indicator tracks both curves. The close of the bar defines which
        of the two gets plotted. Increasing the lengths is better for longer
        trend trades, and decreasing is better for short-term trades.

        https://www.tradingview.com/script/XNQSLIYb-Gann-High-Low/

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - high_length (int): Controls the high length calculation. Default is 13.
    - low_length (int): Controls the low length calculation. Default is 21.
    - mamode (str): Controls the mamode calculation. Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``HILO_13_21``, ``HILOl_13_21``, ``HILOs_13_21``.

Column meaning + practical usage:
    HILO_13_21:
        Output component; interpret its level or state using the Description and Formula above.
    HILOl_13_21:
        Output component; interpret its level or state using the Description and Formula above.
    HILOs_13_21:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['HILO_13_21', 'HILOl_13_21', 'HILOs_13_21']
    df[columns] = bta.gann_hilo_activator(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.gann_hilo_activator(df['high'], df['low'], df['close'])
    df['custom_HILO_13_21'] = result['HILO_13_21']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.gann_hilo_activator(df['high'], df['low'], df['close']).add_prefix('gann_hilo_activator_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'HILO_13_21']].dropna()

More info:
    https://www.tradingview.com/script/XNQSLIYb-Gann-High-Low/

## Gaussian Channel
Name:
    Gaussian Channel

Description:
    The Gaussian Channel is an experimental indicator utilizing the Ehlers Gaussian Filter
        technique combined with lag reduction techniques and true range to analyze trend activity.
        Gaussian filters are exponential moving averages applied multiple times.
        The indicator calculates beta and alpha based on the sampling period and number of poles
        specified. The data can be given a truncation option for reduced lag. Then the alpha
        and source values are used to calculate the filter and filtered true range of the dataset.
        Filtered true range with a specified multiplier is then added to and subtracted from the
        filter, generating a channel.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for period. None is ignored. Both names must agree if set.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - open_series (pandas.Series | None): Controls the open series calculation. Default is None.
    - source (str): Input source or source selector. Default is 'hlc3'.
    - poles (int): Controls the poles calculation. Default is 4.
    - period (int): Primary lookback period. Default is 144.
    - multiplier (float): Controls the multiplier calculation. Default is 1.414.
    - reduced_lag (bool): Controls the reduced lag calculation. Default is False.
    - fast_response (bool): Controls the fast response calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``gc_middle``, ``gc_upper``, ``gc_lower``, ``gc_direction``, ``gc_bar_signal``.

Column meaning + practical usage:
    gc_middle:
        Output component; interpret its level or state using the Description and Formula above.
    gc_upper:
        Output component; interpret its level or state using the Description and Formula above.
    gc_lower:
        Output component; interpret its level or state using the Description and Formula above.
    gc_direction:
        Output component; interpret its level or state using the Description and Formula above.
    gc_bar_signal:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['gc_middle', 'gc_upper', 'gc_lower', 'gc_direction', 'gc_bar_signal']
    df[columns] = bta.gaussian_channel(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.gaussian_channel(df['high'], df['low'], df['close'])
    df['custom_gc_middle'] = result['gc_middle']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.gaussian_channel(df['high'], df['low'], df['close']).add_prefix('gaussian_channel_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'gc_upper', 'gc_lower']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Gk Trend Ribbon Spring And Prepare Hud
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

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 200.
    - multiplier (float): Controls the multiplier calculation. Default is 2.0.
    - atr_length (int): Controls the atr length calculation. Default is 21.
    - confirm_bars (int): Controls the confirm bars calculation. Default is 2.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``gk_up_200_2_21_2``, ``gk_dn_200_2_21_2``, ``gk_zl_200_2_21_2``, ``gk_trend_200_2_21_2``, ``gk_bull_200_2_21_2``, ``gk_bear_200_2_21_2``, ``gk_flip_200_2_21_2``, ``gk_prepare_buy_200_2_21_2``, ``gk_prepare_sell_200_2_21_2``, ``gk_warn_buy_200_2_21_2``, ``gk_warn_sell_200_2_21_2``, ``gk_hud_msg_200_2_21_2``.

Column meaning + practical usage:
    gk_up_200_2_21_2:
        Output component; interpret its level or state using the Description and Formula above.
    gk_dn_200_2_21_2:
        Output component; interpret its level or state using the Description and Formula above.
    gk_zl_200_2_21_2:
        Output component; interpret its level or state using the Description and Formula above.
    gk_trend_200_2_21_2:
        Output component; interpret its level or state using the Description and Formula above.
    gk_bull_200_2_21_2:
        Output component; interpret its level or state using the Description and Formula above.
    gk_bear_200_2_21_2:
        Output component; interpret its level or state using the Description and Formula above.
    gk_flip_200_2_21_2:
        Output component; interpret its level or state using the Description and Formula above.
    gk_prepare_buy_200_2_21_2:
        Output component; interpret its level or state using the Description and Formula above.
    gk_prepare_sell_200_2_21_2:
        Output component; interpret its level or state using the Description and Formula above.
    gk_warn_buy_200_2_21_2:
        Output component; interpret its level or state using the Description and Formula above.
    gk_warn_sell_200_2_21_2:
        Output component; interpret its level or state using the Description and Formula above.
    gk_hud_msg_200_2_21_2:
        Output component; interpret its level or state using the Description and Formula above.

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

More info:
    Repository-specific implementation; see this module for calculation details.

## Halftrend
Name:
    HalfTrend

Description:
    HalfTrend is a trend-following channel indicator that tracks directional bias using
        local high/low structure and an ATR-based envelope. It outputs a main trend line,
        upper/lower ATR channel levels, and optional buy/sell transition markers.
        This implementation is a Python port of the TradingView HalfTrend concept and follows
        Bamboo-TA's Series-first API.

        Based on the popular HalfTrend indicator used in TradingView scripts.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high ('pd.Series'): High prices.
    - low ('pd.Series'): Low prices.
    - close ('pd.Series'): Closing prices.
    - amplitude ('int'): Controls the amplitude calculation. Default is 2.
    - channel_deviation ('int'): Controls the channel deviation calculation. Default is 2.
    - atr_length ('int'): Controls the atr length calculation. Default is 100.
    - offset ('int'): Number of rows to shift the result. Default is 0.
    - fillna ('bool | float | str | None'): Optional missing-value fill directive. Default is None.
    - prefix ('str'): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``HALFTREND_2_2``, ``HALFTREND_2_2_ATR_HIGH``, ``HALFTREND_2_2_ATR_LOW``, ``HALFTREND_2_2_ARROW_UP``, ``HALFTREND_2_2_ARROW_DOWN``, ``HALFTREND_2_2_BUY``, ``HALFTREND_2_2_SELL``.

Column meaning + practical usage:
    HALFTREND_2_2:
        Output component; interpret its level or state using the Description and Formula above.
    HALFTREND_2_2_ATR_HIGH:
        Output component; interpret its level or state using the Description and Formula above.
    HALFTREND_2_2_ATR_LOW:
        Output component; interpret its level or state using the Description and Formula above.
    HALFTREND_2_2_ARROW_UP:
        Output component; interpret its level or state using the Description and Formula above.
    HALFTREND_2_2_ARROW_DOWN:
        Output component; interpret its level or state using the Description and Formula above.
    HALFTREND_2_2_BUY:
        Output component; interpret its level or state using the Description and Formula above.
    HALFTREND_2_2_SELL:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['HALFTREND_2_2', 'HALFTREND_2_2_ATR_HIGH', 'HALFTREND_2_2_ATR_LOW', 'HALFTREND_2_2_ARROW_UP', 'HALFTREND_2_2_ARROW_DOWN', 'HALFTREND_2_2_BUY', 'HALFTREND_2_2_SELL']
    df[columns] = bta.halftrend(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.halftrend(df['high'], df['low'], df['close'])
    df['custom_HALFTREND_2_2'] = result['HALFTREND_2_2']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.halftrend(df['high'], df['low'], df['close']).add_prefix('halftrend_')
    df = df.join(result)

    # Practical usage: select rows where HALFTREND_2_2_BUY is active
    signals = df.loc[df['HALFTREND_2_2_BUY'].fillna(False)]

More info:
    Repository-specific implementation; see this module for calculation details.

## High Low Difference
Name:
    High Low Difference

Description:
    Closed-bar outputs for Highs/Lows difference [OrganicPunch].
    First finite candle on the reference path (one-based):
    hld_high=2, hld_low=2, hld_difference=2, hld_ema=8.

Sources:
    OrganicPunch, Pine Script v5, archive 4202, revision 4216.
    https://www.tradingview.com/script/1ItghQo8-Highs-Lows-difference-OrganicPunch/

Formula:
    Difference between absolute changes in highs and lows and its EMA.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 7.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hld_high, hld_low, hld_difference, hld_ema.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['hld_high', 'hld_low', 'hld_difference', 'hld_ema']
    df[columns] = bta.high_low_difference(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.high_low_difference(length=9, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Higher Order Pivots
Name:
    Higher Order Pivots

Description:
    Closed-bar outputs for Higher Order Pivots.
    Event or state columns: hop_high1, hop_high2, hop_high3, hop_low1, hop_low2, hop_low3.

Sources:
    rumpypumpydumpy, Pine Script v4, archive 134407, revision 235341.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/x2LlRvBe_Higher%20Order%20Pivots.pine

Formula:
    Strict three or five bar turning points promoted through two further orders on confirmation with one extra bar of delay.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - width (int): First-order width, 3 or 5. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hop_high1, hop_high2, hop_high3, hop_low1, hop_low2, hop_low3.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['hop_high1', 'hop_high2', 'hop_high3', 'hop_low1', 'hop_low2', 'hop_low3']
    df[columns] = bta.higher_order_pivots(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.higher_order_pivots(width=5, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Holt Winters Moving Average
Name:
    Holt-Winters Moving Average (HWMA)

Description:
    A triple exponential smoothing moving average that accounts for level, trend, and
        seasonality components using three smoothing factors (alpha, beta, gamma).

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - alpha (float): Controls the alpha calculation. Default is 0.2.
    - beta (float): Controls the beta calculation. Default is 0.1.
    - gamma (float): Controls the gamma calculation. Default is 0.1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``hwma``.

Column meaning + practical usage:
    hwma:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['hwma'] = bta.holt_winters_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.holt_winters_moving_average(df['close'])
    df['custom_holt_winters_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.holt_winters_moving_average(df['close']).rename('holt_winters_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.holt_winters_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'hwma']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Hull Moving Average
Name:
    Hull Moving Average (HMA)

Description:
    David Hull's moving average reduces lag while maintaining smoothness by combining
        weighted moving averages of different lengths (period/2, period) and then smoothing
        the result with a weighted MA of sqrt(period).

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for period. None is ignored. Both names must agree if set.
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``hma``.

Column meaning + practical usage:
    hma:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['hma'] = bta.hull_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.hull_moving_average(df['close'])
    df['custom_hull_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.hull_moving_average(df['close']).rename('hull_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.hull_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'hma']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Icc Market Structure
Name:
    Icc Market Structure

Description:
    Closed-bar outputs for ICC + Fractals + OB + FVG (Smart Money Lite).
    Event or state columns: icc_bos_up, icc_bos_down, icc_sweep_high, icc_sweep_low, icc_gap_up, icc_gap_down, icc_block_up, icc_block_down.

Sources:
    eman4ever53, Pine Script v6, archive 116388, revision 212799.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/dInRUlNN_ICC%20%2B%20Fractals%20%2B%20OB%20%2B%20FVG%20%28Smart%20Money%20Lite%29.pine

Formula:
    Confirmed swing breaks, failed sweeps, three-bar gaps and opposing prior candles at breaks.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - left (int): Left in bars. Default is 2.
    - right (int): Right in bars. Default is 2.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns icc_bos_up, icc_bos_down, icc_sweep_high, icc_sweep_low, icc_gap_up, icc_gap_down, icc_block_up, icc_block_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['icc_bos_up', 'icc_bos_down', 'icc_sweep_high', 'icc_sweep_low', 'icc_gap_up', 'icc_gap_down', 'icc_block_up', 'icc_block_down']
    df[columns] = bta.icc_market_structure(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.icc_market_structure(left=4, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Ichimoku Cloud
Name:
    Ichimoku Kinkō Hyō (Ichimoku Cloud)

Description:
    Developed Pre WWII as a forecasting model for financial markets.
        It provides a complete picture of support and resistance, target
        buy and sell configurations, and trend directions.
        Displacement is kijun - 1 bars. Chikou at t uses the closing price
        at t + kijun - 1 (25 bars later by default). For historical signals
        use include_chikou=False, offset=0 and no backward fill. The separate
        projection contains kijun - 1 timestamped rows of already known spans.
        Returns TWO DataFrames as a tuple:
        1. Historical DataFrame: Current indicator values aligned with input data
        2. Forward-Looking DataFrame: Future cloud spans with extended index

        Key Features:
        - Tenkan-sen (ITS): Short-term trend (Conversion Line)
        - Kijun-sen (IKS): Medium-term trend (Base Line)
        - Senkou Span A (ISA) & Span B (ISB): The Cloud (shifted forward by kijun-1)
        - Chikou Span (ICS): Lagging projection (shifted backward by kijun-1)

        https://www.tradingtechnologies.com/help/x-study/technical-indicator-definitions/ichimoku-ich/

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - tenkan (int): Controls the tenkan calculation. Default is 9.
    - kijun (int): Controls the kijun calculation. Default is 26.
    - senkou (int): Controls the senkou calculation. Default is 52.
    - include_chikou (bool): Controls the include chikou calculation. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - freq (str | None): Optional projection frequency for timestamps, e.g. 5min. Required if spacing cannot be inferred.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    tuple: Columns ``result_1: ISA_9, ISB_26, ITS_9, IKS_26, ICS_26``, ``result_2: ISA_9, ISB_26``.

Column meaning + practical usage:
    result_1: ISA_9, ISB_26, ITS_9, IKS_26, ICS_26:
        Output component; interpret its level or state using the Description and Formula above.
    result_2: ISA_9, ISB_26:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct call and tuple unpacking
    ichimoku_df, span_df = bta.ichimoku_cloud(
        df['high'], df['low'], df['close'], include_chikou=False
    )
    df[ichimoku_df.columns] = ichimoku_df

    # Method 2: Access individual historical and future components
    ichimoku_df, span_df = bta.ichimoku_cloud(
        df['high'], df['low'], df['close'], include_chikou=False
    )
    df['tenkan'] = ichimoku_df['ITS_9']
    df['kijun'] = ichimoku_df['IKS_26']
    future_span_a = span_df['ISA_9']
    future_span_b = span_df['ISB_26']

    # Method 3: Join only the index-aligned historical values
    ichimoku_df, span_df = bta.ichimoku_cloud(
        df['high'], df['low'], df['close'], include_chikou=False
    )
    df = df.join(ichimoku_df.add_prefix('ichimoku_'))

    # Method 4: Combine historical and future spans for continuous plotting
    ichimoku_df, span_df = bta.ichimoku_cloud(
        df['high'], df['low'], df['close'], include_chikou=False
    )
    combined_span_a = pd.concat([ichimoku_df['ISA_9'], span_df['ISA_9']])
    combined_span_b = pd.concat([ichimoku_df['ISB_26'], span_df['ISB_26']])

More info:
    https://www.tradingtechnologies.com/help/x-study/technical-indicator-definitions/ichimoku-ich/

## Impulse Trend Levels
Name:
    Impulse Trend Levels [BOSWaves]

Description:
    Pine Script conversion of "Impulse Trend Levels [BOSWaves]".
        The indicator combines EMA trend basis with a decay-based impulse freshness
        engine and MAD-adaptive bands, then tracks trend switches and delayed retest
        events used by the original script's signal markers.

        Key Features:
        - EMA trend basis from close
        - MAD-based adaptive upper/lower levels with impulse freshness scaling
        - Persistent trend signal state (long/short regime)
        - Trend switch flags (up/down)
        - Retest flags with post-signal buffer and cooldown filtering

        Based on TradingView script:
        "Impulse Trend Levels [BOSWaves]"

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - trend_length (int): Controls the trend length calculation. Default is 19.
    - impulse_lookback (int): Controls the impulse lookback calculation. Default is 5.
    - decay_rate (float): Controls the decay rate calculation. Default is 0.99.
    - mad_length (int): Controls the mad length calculation. Default is 20.
    - band_min (float): Controls the band min calculation. Default is 1.5.
    - band_max (float): Controls the band max calculation. Default is 1.9.
    - signal_buffer (int): Controls the signal buffer calculation. Default is 10.
    - retest_cooldown (int): Controls the retest cooldown calculation. Default is 55.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``itl_cloud_outer_19_5_0.99_20_1.5_1.9_10_55``, ``itl_cloud_inner_19_5_0.99_20_1.5_1.9_10_55``, ``itl_signal_state_19_5_0.99_20_1.5_1.9_10_55``, ``itl_switch_up_19_5_0.99_20_1.5_1.9_10_55``, ``itl_switch_down_19_5_0.99_20_1.5_1.9_10_55``, ``itl_bull_retest_19_5_0.99_20_1.5_1.9_10_55``, ``itl_bear_retest_19_5_0.99_20_1.5_1.9_10_55``, ``itl_bull_level_19_5_0.99_20_1.5_1.9_10_55``, ``itl_bear_level_19_5_0.99_20_1.5_1.9_10_55``.

Column meaning + practical usage:
    itl_cloud_outer_19_5_0.99_20_1.5_1.9_10_55:
        Output component; interpret its level or state using the Description and Formula above.
    itl_cloud_inner_19_5_0.99_20_1.5_1.9_10_55:
        Output component; interpret its level or state using the Description and Formula above.
    itl_signal_state_19_5_0.99_20_1.5_1.9_10_55:
        Output component; interpret its level or state using the Description and Formula above.
    itl_switch_up_19_5_0.99_20_1.5_1.9_10_55:
        Output component; interpret its level or state using the Description and Formula above.
    itl_switch_down_19_5_0.99_20_1.5_1.9_10_55:
        Output component; interpret its level or state using the Description and Formula above.
    itl_bull_retest_19_5_0.99_20_1.5_1.9_10_55:
        Output component; interpret its level or state using the Description and Formula above.
    itl_bear_retest_19_5_0.99_20_1.5_1.9_10_55:
        Output component; interpret its level or state using the Description and Formula above.
    itl_bull_level_19_5_0.99_20_1.5_1.9_10_55:
        Output component; interpret its level or state using the Description and Formula above.
    itl_bear_level_19_5_0.99_20_1.5_1.9_10_55:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['itl_cloud_outer_19_5_0.99_20_1.5_1.9_10_55', 'itl_cloud_inner_19_5_0.99_20_1.5_1.9_10_55', 'itl_signal_state_19_5_0.99_20_1.5_1.9_10_55', 'itl_switch_up_19_5_0.99_20_1.5_1.9_10_55', 'itl_switch_down_19_5_0.99_20_1.5_1.9_10_55', 'itl_bull_retest_19_5_0.99_20_1.5_1.9_10_55', 'itl_bear_retest_19_5_0.99_20_1.5_1.9_10_55', 'itl_bull_level_19_5_0.99_20_1.5_1.9_10_55', 'itl_bear_level_19_5_0.99_20_1.5_1.9_10_55']
    df[columns] = bta.impulse_trend_levels(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.impulse_trend_levels(df['open'], df['high'], df['low'], df['close'])
    df['custom_itl_cloud_outer_19_5_0.99_20_1.5_1.9_10_55'] = result['itl_cloud_outer_19_5_0.99_20_1.5_1.9_10_55']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.impulse_trend_levels(df['open'], df['high'], df['low'], df['close']).add_prefix('impulse_trend_levels_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.impulse_trend_levels()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'itl_cloud_outer_19_5_0.99_20_1.5_1.9_10_55']].dropna()

More info:
    - Pine logic from: interesting_pinescripts/impulse_trend_levels.pine

## Increasing
Name:
    Increasing Indicator

Description:
    Flags when a Series has increased over a specified lookback. Supports a strict mode that
        requires every step to increase and an optional percentage tolerance.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 1.
    - strict (bool): Controls the strict calculation. Default is False.
    - as_int (bool): Controls the as int calculation. Default is True.
    - percent (float | None): Controls the percent calculation. Default is None.
    - drift (int): Controls the drift calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``increasing``.

Column meaning + practical usage:
    increasing:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['increasing'] = bta.increasing(df['close'])

    # Method 2: Named result and custom column
    result = bta.increasing(df['close'])
    df['custom_increasing'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.increasing(df['close']).rename('increasing_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.increasing()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'increasing']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Jurik Ma Trend Breakouts
Name:
    Jurik MA Trend Breakouts [BigBeluga]

Description:
    Pine Script conversion of "Jurik MA Trend Breakouts [BigBeluga]".
        It computes a Jurik-style recursive moving average, derives trend state from
        the JMA slope over 3 bars, detects paired pivots under ATR proximity, tracks
        active breakout levels, and emits breakout signals when price breaches them.

        Key Features:
        - Jurik-style MA baseline used by the original script (`JurikMA` function)
        - Trend regime from `jma >= jma[3]`
        - Pivot-high/pivot-low pairing with ATR(200) distance filter
        - Active upper/lower breakout levels and one-shot break signals

        Based on TradingView script:
        "Jurik MA Trend Breakouts [BigBeluga]"

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - ma_length (int): Controls the ma length calculation. Default is 9.
    - ma_phase (float): Controls the ma phase calculation. Default is 0.15.
    - pivot_length (int): Controls the pivot length calculation. Default is 4.
    - atr_length (int): Controls the atr length calculation. Default is 200.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``jmtb_jma_9_0.15_4_200``, ``jmtb_trend_9_0.15_4_200``, ``jmtb_upper_breakout_level_9_0.15_4_200``, ``jmtb_lower_breakout_level_9_0.15_4_200``, ``jmtb_breakout_up_9_0.15_4_200``, ``jmtb_breakout_down_9_0.15_4_200``.

Column meaning + practical usage:
    jmtb_jma_9_0.15_4_200:
        Output component; interpret its level or state using the Description and Formula above.
    jmtb_trend_9_0.15_4_200:
        Output component; interpret its level or state using the Description and Formula above.
    jmtb_upper_breakout_level_9_0.15_4_200:
        Output component; interpret its level or state using the Description and Formula above.
    jmtb_lower_breakout_level_9_0.15_4_200:
        Output component; interpret its level or state using the Description and Formula above.
    jmtb_breakout_up_9_0.15_4_200:
        Output component; interpret its level or state using the Description and Formula above.
    jmtb_breakout_down_9_0.15_4_200:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['jmtb_jma_9_0.15_4_200', 'jmtb_trend_9_0.15_4_200', 'jmtb_upper_breakout_level_9_0.15_4_200', 'jmtb_lower_breakout_level_9_0.15_4_200', 'jmtb_breakout_up_9_0.15_4_200', 'jmtb_breakout_down_9_0.15_4_200']
    df[columns] = bta.jurik_ma_trend_breakouts(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.jurik_ma_trend_breakouts(df['high'], df['low'], df['close'])
    df['custom_jmtb_jma_9_0.15_4_200'] = result['jmtb_jma_9_0.15_4_200']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.jurik_ma_trend_breakouts(df['high'], df['low'], df['close']).add_prefix('jurik_ma_trend_breakouts_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'jmtb_upper_breakout_level_9_0.15_4_200', 'jmtb_lower_breakout_level_9_0.15_4_200']].dropna()

More info:
    - Pine logic from: interesting_pinescripts/jurik_ma_trend_breakouts.pine

## Jurik Moving Average
Name:
    Jurik Moving Average (JMA)

Description:
    Mark Jurik's Moving Average (JMA) is an adaptive moving average that combines volatility
        bands, adaptive EMA smoothing, and a Kalman filter stage to produce a smooth yet responsive line.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 7.
    - phase (float): Controls the phase calculation. Default is 0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``jma``.

Column meaning + practical usage:
    jma:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['jma'] = bta.jurik_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.jurik_moving_average(df['close'])
    df['custom_jurik_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.jurik_moving_average(df['close']).rename('jurik_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.jurik_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'jma']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Katsanos Congestion Index
Name:
    Congestion Index by Katsanos

Description:
    Preserve the source offsets of 0.01 in the price scale and 0.000001 in the
    relative range.
    Earliest meaningful default value or event on a dense series: candle 17.

Sources:
    ceyhun, Pine Script v4, archive 108852, revision 203409.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/V7e88j8Y_Congestion%20Index%20by%20Katsanos.pine

Formula:
    Divide percentage change over length minus one intervals by the relative channel
    span. Seed the EMA with the mean of the first smooth observed ratios.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 15.
    - smooth (int): Smoothing window. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns congestion.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['congestion']
    df[columns] = bta.katsanos_congestion_index(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.katsanos_congestion_index(length=10, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Least Squares Moving Average
Name:
    Least Squares Moving Average (LSMA)

Description:
    Fits a line to the most recent `period` bars using least squares regression and
        evaluates that line at the latest point, producing a smooth yet responsive moving
        average.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for period. None is ignored. Both names must agree if set.
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 21.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``lsma``.

Column meaning + practical usage:
    lsma:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['lsma'] = bta.least_squares_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.least_squares_moving_average(df['close'])
    df['custom_least_squares_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.least_squares_moving_average(df['close']).rename('least_squares_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.least_squares_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'lsma']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Long Run
Name:
    Long Run Indicator

Description:
    Flags potential bullish conditions when a fast Series is rising while a slow Series is
        falling (potential bottom) or both are rising simultaneously (ongoing uptrend).

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - fast (pandas.Series): Controls the fast calculation.
    - slow (pandas.Series): Controls the slow calculation.
    - length (int): Primary lookback length. Default is 2.
    - as_int (bool): Controls the as int calculation. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``long_run``.

Column meaning + practical usage:
    long_run:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['long_run'] = bta.long_run(df['close'].rolling(5).mean(), df['close'].rolling(20).mean())

    # Method 2: Named result and custom column
    result = bta.long_run(df['close'].rolling(5).mean(), df['close'].rolling(20).mean())
    df['custom_long_run'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.long_run(df['close'].rolling(5).mean(), df['close'].rolling(20).mean()).rename('long_run_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'long_run']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Madrid Ribbon
Name:
    Madrid Moving Average Ribbon (Madrid Ribbon)

Description:
    The Madrid Moving Average Ribbon is a trend-following indicator that plots
        a series of 18 moving averages with periods ranging from 5 to 100. The ribbon
        of MAs provides a visual representation of trend direction, strength, and
        potential reversals.

Formula:
    For each period P in [5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 100]:
        If exponential=True:
        MA(P) = EMA(close, P)
        Else:
        MA(P) = SMA(close, P)
        Interpretation:
        - Trend Direction: When shorter MAs (5-45) are above longer MAs (50-100), the trend is bullish
        - Trend Strength: Wide ribbon spacing indicates strong trending, narrow spacing indicates consolidation
        - Potential Reversals: When shorter MAs cross below longer MAs (bearish) or above (bullish)
        - Support/Resistance: The ribbon acts as dynamic support in uptrends and resistance in downtrends
        - Entry/Exit Signals: Price crossing the ribbon can signal trend changes
        The indicator is best viewed with a dark background and provides an easy
        and fast way to determine trend direction and possible reversals.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - exponential (bool): Controls the exponential calculation. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``MADRID_5``, ``MADRID_10``, ``MADRID_15``, ``MADRID_20``, ``MADRID_25``, ``MADRID_30``, ``MADRID_35``, ``MADRID_40``, ``MADRID_45``, ``MADRID_50``, ``MADRID_55``, ``MADRID_60``, ``MADRID_65``, ``MADRID_70``, ``MADRID_75``, ``MADRID_80``, ``MADRID_85``, ``MADRID_90``, ``MADRID_100``.

Column meaning + practical usage:
    MADRID_5:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_10:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_15:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_20:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_25:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_30:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_35:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_40:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_45:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_50:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_55:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_60:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_65:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_70:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_75:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_80:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_85:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_90:
        Output component; interpret its level or state using the Description and Formula above.
    MADRID_100:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['MADRID_5', 'MADRID_10', 'MADRID_15', 'MADRID_20', 'MADRID_25', 'MADRID_30', 'MADRID_35', 'MADRID_40', 'MADRID_45', 'MADRID_50', 'MADRID_55', 'MADRID_60', 'MADRID_65', 'MADRID_70', 'MADRID_75', 'MADRID_80', 'MADRID_85', 'MADRID_90', 'MADRID_100']
    df[columns] = bta.madrid_ribbon(df['close'])

    # Method 2: Named result and individual column access
    result = bta.madrid_ribbon(df['close'])
    df['custom_MADRID_5'] = result['MADRID_5']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.madrid_ribbon(df['close']).add_prefix('madrid_ribbon_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.madrid_ribbon()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'MADRID_5']].dropna()

More info:
    © Madrid : 141017TH2251
        Madrid Moving Average Ribbon indicator from TradingView
        Original Pine Script implementation (Rev. 210306SA1836)

## Mcginley Dynamic
Name:
    McGinley Dynamic Indicator

Description:
    Adaptive moving average that contracts/expands based on the ratio of price to the
        prior McGinley value, reducing lag and hugging price more closely than traditional
        moving averages.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - constant (float): Controls the constant calculation. Default is 1.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``mcgd``.

Column meaning + practical usage:
    mcgd:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['mcgd'] = bta.mcginley_dynamic(df['close'])

    # Method 2: Named result and custom column
    result = bta.mcginley_dynamic(df['close'])
    df['custom_mcginley_dynamic'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.mcginley_dynamic(df['close']).rename('mcginley_dynamic_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.mcginley_dynamic()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'mcgd']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Mobo Bands
Name:
    Mobo Bands

Description:
    Closed-bar outputs for MoBo Bands - Momentum Breakout Indicator.
    First finite candle on the reference path (one-based):
    mobo_mid=10, mobo_upper=10, mobo_lower=10.
    Event or state columns: mobo_state, mobo_up, mobo_down.

Sources:
    NPR21, Pine Script v5, archive 125959, revision 224752.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/ni2O7qLU_MoBo%20Bands%20-%20Momentum%20Breakout%20Indicator.pine

Formula:
    Lagged deviation bands retaining the most recent breakout direction inside the channel.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 10.
    - displace (int): Nonnegative band delay. Default is 0.
    - lower (float): Lower coefficient. Default is -0.8.
    - upper (float): Upper coefficient. Default is 0.8.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mobo_mid, mobo_upper, mobo_lower, mobo_state, mobo_up, mobo_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['mobo_mid', 'mobo_upper', 'mobo_lower', 'mobo_state', 'mobo_up', 'mobo_down']
    df[columns] = bta.mobo_bands(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.mobo_bands(length=12, displace=1, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Monster Breakout Index
Name:
    Monster Breakout Index

Description:
    Return +1 above the channel, -1 below it and zero inside or at equality.
    Earliest meaningful default value or event on a dense series: candle 13.

Sources:
    racer8, Pine Script v4, archive 125519, revision 224214.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/nFnRGiCl_Monster%20Breakout%20Index.pine

Formula:
    Compare the close with the previous rolling extremes of candle midpoints.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - period (int): Trailing period. Default is 12.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns monster_direction.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['monster_direction']
    df[columns] = bta.monster_breakout_index(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.monster_breakout_index(period=6, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Moving Average Ratio Extremes
Name:
    Moving Average Ratio Extremes

Description:
    Closed-bar calculations for Top - Bottom Using MA.
    First finite candle on the reference path (one-based): mare_ratio=50, mare_high=50, mare_low=50, mare_mid=50, mare_fit=99.

Sources:
    jadeja_rajdeep, Pine Script v5, archive 1145, revision 1146 (MPL-2.0).
    https://www.tradingview.com/script/KOM8PdVK-Top-Bottom-Using-MA/

Formula:
    Divide close by the OHLC4 mean. Track range, midpoint and fitted regression endpoint.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 50.
    - lookback (int): Lookback in bars. Default is 63.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mare_ratio, mare_high, mare_low, mare_mid, mare_fit.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['mare_ratio', 'mare_high', 'mare_low', 'mare_mid', 'mare_fit']] = bta.moving_average_ratio_extremes(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.moving_average_ratio_extremes(length=53, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Moving Average Shift
Name:
    Moving Average Shift [ChartPrime]

Description:
    A trend-following indicator that combines a customizable moving average with a
        percentile-normalized oscillator to identify trend shifts and trading opportunities.
        The indicator calculates a moving average on a custom price source (default: HL2 = (High + Low) / 2)
        and generates an oscillator by normalizing the difference between source and MA by the 99th percentile,
        then applying Hull Moving Average smoothing. The oscillator provides additional signals for entries
        and exits based on threshold crossovers and trend flips.

        Key Features:
        - Multiple MA types: SMA, EMA, SMMA (RMA), WMA, and VWMA
        - Flexible offset modes: Percent-based or ATR-based dynamic bands
        - Percentile-normalized oscillator for consistent signal generation across different assets
        - Trend detection: Identifies when price is above or below the moving average
        - Trend flip signals: Detects bullish and bearish transitions
        - Oscillator signals: Crossover/crossunder signals based on threshold comparisons
        Interpretation:
        - ma_histogram: The calculated moving average (overlay on price chart)
        - ma_offset: Dynamic offset band for breakout identification
        - trend_up: Boolean indicating if price is above MA (True = uptrend, False = downtrend)
        - oscillator: Normalized momentum oscillator (-100 to 100 range approximately)
        - signal_up: Bullish signal when oscillator crosses above oscillator[2] while below -threshold - The Diamond on the TV chart below the candles.
        - signal_down: Bearish signal when oscillator crosses below oscillator[2] while above threshold - The Diamond on the TV chart above the candles.
        - trend_flip_up: Trend transition from down to up - relates to trend_up changing from False to True
        - trend_flip_down: Trend transition from up to down - relates to trend_up changing from True to False

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - source (pandas.Series | None): Input source or source selector. Default is None.
    - volume (pandas.Series | None): Traded volume. Default is None.
    - ma_type (str): Controls the ma type calculation. Default is 'SMA'.
    - length (int): Primary lookback length. Default is 40.
    - offset_mode (str): Controls the offset mode calculation. Default is 'Percent'.
    - offset_percent (float): Controls the offset percent calculation. Default is 10.0.
    - offset_direction (str): Controls the offset direction calculation. Default is 'Down'.
    - atr_length (int): Controls the atr length calculation. Default is 14.
    - atr_multiplier (float): Controls the atr multiplier calculation. Default is 1.0.
    - oscillator_length (int): Controls the oscillator length calculation. Default is 15.
    - oscillator_threshold (float): Controls the oscillator threshold calculation. Default is 0.5.
    - enable_oscillator (bool): Controls the enable oscillator calculation. Default is True.
    - enable_offset (bool): Controls the enable offset calculation. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ma_histogram``, ``ma_offset``, ``trend_up``, ``oscillator``, ``signal_up``, ``signal_down``, ``trend_flip_up``, ``trend_flip_down``.

Column meaning + practical usage:
    ma_histogram:
        Output component; interpret its level or state using the Description and Formula above.
    ma_offset:
        Output component; interpret its level or state using the Description and Formula above.
    trend_up:
        Output component; interpret its level or state using the Description and Formula above.
    oscillator:
        Output component; interpret its level or state using the Description and Formula above.
    signal_up:
        Output component; interpret its level or state using the Description and Formula above.
    signal_down:
        Output component; interpret its level or state using the Description and Formula above.
    trend_flip_up:
        Output component; interpret its level or state using the Description and Formula above.
    trend_flip_down:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ma_histogram', 'ma_offset', 'trend_up', 'oscillator', 'signal_up', 'signal_down', 'trend_flip_up', 'trend_flip_down']
    df[columns] = bta.moving_average_shift(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.moving_average_shift(df['high'], df['low'], df['close'])
    df['custom_ma_histogram'] = result['ma_histogram']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.moving_average_shift(df['high'], df['low'], df['close']).add_prefix('moving_average_shift_')
    df = df.join(result)

    # Practical usage: select rows where trend_up is active
    signals = df.loc[df['trend_up'].fillna(False)]

More info:
    - ChartPrime Moving Average Shift indicator
        - Hull Moving Average: https://en.wikipedia.org/wiki/Hull_moving_average
        - Percentile-based normalization: Common in statistical signal processing

## Nadaraya Watson Smoothers
Name:
    Nadaraya-Watson Smoothers

Description:
    Trailing Gaussian kernel regression with two warm-up modes, plus trend
        direction and reversal detection.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - high (pandas.Series | None): High prices. Default is None.
    - low (pandas.Series | None): Low prices. Default is None.
    - bandwidth (float): Controls the bandwidth calculation. Default is 8.0.
    - repaint (bool): True normalizes available weights. False uses the full denominator from the start and delays trend signals until two full windows exist. Both modes use only current and past samples. Default is True.
    - lookback (int): Controls the lookback calculation. Default is 500.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``nwe``, ``nwe_trend``, ``nwe_reversal``, ``nwe_bullish``, ``nwe_bearish``.

Column meaning + practical usage:
    nwe:
        Output component; interpret its level or state using the Description and Formula above.
    nwe_trend:
        Output component; interpret its level or state using the Description and Formula above.
    nwe_reversal:
        Output component; interpret its level or state using the Description and Formula above.
    nwe_bullish:
        Output component; interpret its level or state using the Description and Formula above.
    nwe_bearish:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['nwe', 'nwe_trend', 'nwe_reversal', 'nwe_bullish', 'nwe_bearish']
    df[columns] = bta.nadaraya_watson_smoothers(df['close'])

    # Method 2: Named result and individual column access
    result = bta.nadaraya_watson_smoothers(df['close'])
    df['custom_nwe'] = result['nwe']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.nadaraya_watson_smoothers(df['close']).add_prefix('nadaraya_watson_smoothers_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.nadaraya_watson_smoothers()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'nwe']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Neural Probability Channel
Name:
    Neural Probability Channel [AlgoPoint]

Description:
    Pine Script conversion of "Neural Probability Channel [AlgoPoint]".
        It computes a Rational Quadratic kernel-regression baseline on `hlc3`,
        blends mean deviation with ATR-style volatility, and builds inner/outer
        channel bands for reversion and trend-cross signals.

        Key Features:
        - Rational Quadratic kernel baseline (`y_hat`)
        - Hybrid volatility: average of mean deviation and ATR-like volatility
        - Inner and outer channel envelopes
        - Mean-reversion and baseline trend-cross signal flags

        Based on TradingView script:
        "Neural Probability Channel [AlgoPoint]"

Formula:
    - `src = hlc3`
        - `y_hat = sum(src[i] * w(i)) / sum(w(i)), i=0..length-1`
        where `w(i) = (1 + i^2 / (2*r*h^2))^(-r)`
        - `mean_deviation = avg(abs(src[i] - y_hat), i=0..length-1)`
        - `volatility = (mean_deviation + ATR(length)) / 2`
        - `upper/lower inner = y_hat +/- volatility * mult_inner`
        - `upper/lower outer = y_hat +/- volatility * mult_outer`
        - `long_signal = crossover(close, lower_outer)`
        - `short_signal = crossunder(close, upper_outer)`
        - `trend_bull = crossover(close, y_hat)`
        - `trend_bear = crossunder(close, y_hat)`

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 24.
    - smoothness (float): Controls the smoothness calculation. Default is 8.0.
    - regression_alpha (float): Controls the regression alpha calculation. Default is 2.0.
    - mult_inner (float): Controls the mult inner calculation. Default is 1.5.
    - mult_outer (float): Controls the mult outer calculation. Default is 2.5.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``npc_baseline_24_8_2_1.5_2.5``, ``npc_upper_inner_24_8_2_1.5_2.5``, ``npc_lower_inner_24_8_2_1.5_2.5``, ``npc_upper_outer_24_8_2_1.5_2.5``, ``npc_lower_outer_24_8_2_1.5_2.5``, ``npc_is_uptrend_24_8_2_1.5_2.5``, ``npc_long_signal_24_8_2_1.5_2.5``, ``npc_short_signal_24_8_2_1.5_2.5``, ``npc_trend_bull_24_8_2_1.5_2.5``, ``npc_trend_bear_24_8_2_1.5_2.5``.

Column meaning + practical usage:
    npc_baseline_24_8_2_1.5_2.5:
        Output component; interpret its level or state using the Description and Formula above.
    npc_upper_inner_24_8_2_1.5_2.5:
        Output component; interpret its level or state using the Description and Formula above.
    npc_lower_inner_24_8_2_1.5_2.5:
        Output component; interpret its level or state using the Description and Formula above.
    npc_upper_outer_24_8_2_1.5_2.5:
        Output component; interpret its level or state using the Description and Formula above.
    npc_lower_outer_24_8_2_1.5_2.5:
        Output component; interpret its level or state using the Description and Formula above.
    npc_is_uptrend_24_8_2_1.5_2.5:
        Output component; interpret its level or state using the Description and Formula above.
    npc_long_signal_24_8_2_1.5_2.5:
        Output component; interpret its level or state using the Description and Formula above.
    npc_short_signal_24_8_2_1.5_2.5:
        Output component; interpret its level or state using the Description and Formula above.
    npc_trend_bull_24_8_2_1.5_2.5:
        Output component; interpret its level or state using the Description and Formula above.
    npc_trend_bear_24_8_2_1.5_2.5:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['npc_baseline_24_8_2_1.5_2.5', 'npc_upper_inner_24_8_2_1.5_2.5', 'npc_lower_inner_24_8_2_1.5_2.5', 'npc_upper_outer_24_8_2_1.5_2.5', 'npc_lower_outer_24_8_2_1.5_2.5', 'npc_is_uptrend_24_8_2_1.5_2.5', 'npc_long_signal_24_8_2_1.5_2.5', 'npc_short_signal_24_8_2_1.5_2.5', 'npc_trend_bull_24_8_2_1.5_2.5', 'npc_trend_bear_24_8_2_1.5_2.5']
    df[columns] = bta.neural_probability_channel(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.neural_probability_channel(df['high'], df['low'], df['close'])
    df['custom_npc_baseline_24_8_2_1.5_2.5'] = result['npc_baseline_24_8_2_1.5_2.5']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.neural_probability_channel(df['high'], df['low'], df['close']).add_prefix('neural_probability_channel_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'npc_upper_inner_24_8_2_1.5_2.5', 'npc_lower_inner_24_8_2_1.5_2.5']].dropna()

More info:
    - Pine logic from: interesting_pinescripts/neural_probability_channel.pine

## Parabolic Sar
Name:
    Parabolic Stop and Reverse (PSAR)

Description:
    Wilder's PSAR implementation producing long/short SAR values, current acceleration factor,
        and a binary reversal flag.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series | None): Closing prices. Default is None.
    - initial_af (float): Controls the initial af calculation. Default is 0.02.
    - af_step (float): Controls the af step calculation. Default is 0.02.
    - max_af (float): Controls the max af calculation. Default is 0.2.
    - use_close (bool): Controls the use close calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``psar_long``, ``psar_short``, ``psar_af``, ``psar_reversal``.

Column meaning + practical usage:
    psar_long:
        Output component; interpret its level or state using the Description and Formula above.
    psar_short:
        Output component; interpret its level or state using the Description and Formula above.
    psar_af:
        Output component; interpret its level or state using the Description and Formula above.
    psar_reversal:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['psar_long', 'psar_short', 'psar_af', 'psar_reversal']
    df[columns] = bta.parabolic_sar(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.parabolic_sar(df['high'], df['low'])
    df['custom_psar_long'] = result['psar_long']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.parabolic_sar(df['high'], df['low']).add_prefix('parabolic_sar_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'psar_long']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Pascals Weighted Moving Average
Name:
    Pascal's Weighted Moving Average (PWMA)

Description:
    Weighted moving average using the normalized coefficients from Pascal's Triangle.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``pwma``.

Column meaning + practical usage:
    pwma:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['pwma'] = bta.pascals_weighted_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.pascals_weighted_moving_average(df['close'])
    df['custom_pascals_weighted_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.pascals_weighted_moving_average(df['close']).rename('pascals_weighted_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.pascals_weighted_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'pwma']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Percent Price Channel
Name:
    Percent Change Channel (PCC)

Description:
    Percent-based Keltner-like channel built from zero-lag EMAs of percent changes.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for period. None is ignored. Both names must agree if set.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 20.
    - mult (float): Controls the mult calculation. Default is 2.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``pcc_upper``, ``pcc_rangema``, ``pcc_lower``.

Column meaning + practical usage:
    pcc_upper:
        Output component; interpret its level or state using the Description and Formula above.
    pcc_rangema:
        Output component; interpret its level or state using the Description and Formula above.
    pcc_lower:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['pcc_upper', 'pcc_rangema', 'pcc_lower']
    df[columns] = bta.percent_price_channel(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.percent_price_channel(df['high'], df['low'], df['close'])
    df['custom_pcc_upper'] = result['pcc_upper']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.percent_price_channel(df['high'], df['low'], df['close']).add_prefix('percent_price_channel_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'pcc_upper', 'pcc_lower']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Pivot Comparison
Name:
    Pivot Comparison

Description:
    Closed-bar outputs for Pivot High/Low Comparison.
    First finite candle on the reference path (one-based):
    pc_high=13, pc_low=9.
    Event or state columns: pc_high_direction, pc_low_direction.

Sources:
    rmunoz, Pine Script v5, archive 2289, revision 2291.
    https://www.tradingview.com/script/oQr3PVh2-Pivot-High-Low-Comparison/

Formula:
    Latest positive confirmed high and low and direction versus the preceding pivot.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - left (int): Left in bars. Default is 3.
    - right (int): Right in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pc_high, pc_low, pc_high_direction, pc_low_direction.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['pc_high', 'pc_low', 'pc_high_direction', 'pc_low_direction']
    df[columns] = bta.pivot_comparison(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.pivot_comparison(left=5, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Pivot Point Supertrend
Name:
    Pivot Point SuperTrend

Description:
    Combines pivot-point derived levels with an ATR-based supertrend implementation.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - prd (int): Controls the prd calculation. Default is 2.
    - factor (float): Controls the factor calculation. Default is 3.0.
    - atr_period (int): Controls the atr period calculation. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``supertrend``, ``trend``, ``buy_signal``, ``sell_signal``, ``center``, ``support``, ``resistance``.

Column meaning + practical usage:
    supertrend:
        Output component; interpret its level or state using the Description and Formula above.
    trend:
        Output component; interpret its level or state using the Description and Formula above.
    buy_signal:
        Output component; interpret its level or state using the Description and Formula above.
    sell_signal:
        Output component; interpret its level or state using the Description and Formula above.
    center:
        Output component; interpret its level or state using the Description and Formula above.
    support:
        Output component; interpret its level or state using the Description and Formula above.
    resistance:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['supertrend', 'trend', 'buy_signal', 'sell_signal', 'center', 'support', 'resistance']
    df[columns] = bta.pivot_point_supertrend(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.pivot_point_supertrend(df['high'], df['low'], df['close'])
    df['custom_supertrend'] = result['supertrend']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.pivot_point_supertrend(df['high'], df['low'], df['close']).add_prefix('pivot_point_supertrend_')
    df = df.join(result)

    # Practical usage: select rows where buy_signal is active
    signals = df.loc[df['buy_signal'].fillna(False)]

More info:
    Repository-specific implementation; see this module for calculation details.

## Pmax
Name:
    Pmax Indicator

Description:
    ATR-band moving average filter producing a directional line and trend labels.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - open_series (pandas.Series | None): Controls the open series calculation. Default is None.
    - period (int): Primary lookback period. Default is 10.
    - multiplier (float): Controls the multiplier calculation. Default is 1.5.
    - length (int): Primary lookback length. Default is 20.
    - ma_type (str): Controls the ma type calculation. Default is 'EMA'.
    - src (str): Controls the src calculation. Default is 'close'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``pmax``, ``pmax_trend``.

Column meaning + practical usage:
    pmax:
        Output component; interpret its level or state using the Description and Formula above.
    pmax_trend:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['pmax', 'pmax_trend']
    df[columns] = bta.pmax(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.pmax(df['high'], df['low'], df['close'])
    df['custom_pmax'] = result['pmax']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.pmax(df['high'], df['low'], df['close']).add_prefix('pmax_')
    df = df.join(result)

    # Practical usage: inspect the distribution of pmax_trend states
    state_counts = df['pmax_trend'].value_counts(dropna=False)

More info:
    Repository-specific implementation; see this module for calculation details.

## Polynomial Regression Clustering
Name:
    Polynomial Regression Clustering [LuxAlgo]

Description:
    Pine Script conversion of "Polynomial Regression Clustering [LuxAlgo]".
        The indicator applies 1D K-means clustering to `hl2` over a rolling lookback
        window, then fits a polynomial regression to each cluster and reports the
        cluster levels and current fitted values.

        Key Features:
        - K-means clustering of recent `hl2` values
        - Sorted cluster centroids (lowest to highest)
        - Per-cluster polynomial fit values at the current bar
        - Current-cluster rank, centroid, and optional projection value

        Based on TradingView script:
        "Polynomial Regression Clustering [LuxAlgo]"

Formula:
    1. Build rolling `price_data = hl2[0..lookback-1]` in Pine order (current to oldest).
        2. Run K-means with evenly spaced centroid initialization across data range.
        3. For each cluster, fit polynomial coefficients:
        Solve the least-squares problem X beta ≈ Y directly with normalized x in [0, 1].
        4. Evaluate fitted value at current x = lookback - 1.
        5. For current cluster, also evaluate projected value at:
        max(extrapolated_end, lookback - 1 + project_future).

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - k_clusters (int): Controls the k clusters calculation. Default is 4.
    - lookback (int): Controls the lookback calculation. Default is 250.
    - max_iterations (int): Controls the max iterations calculation. Default is 50.
    - polynomial_degree (int): Controls the polynomial degree calculation. Default is 2.
    - extend_to_current (bool): Controls the extend to current calculation. Default is True.
    - project_future (int): Controls the project future calculation. Default is 0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``prc_current_cluster_rank_4_250_50_2_1_0``, ``prc_current_cluster_centroid_4_250_50_2_1_0``, ``prc_current_cluster_fit_4_250_50_2_1_0``, ``prc_current_cluster_projection_4_250_50_2_1_0``, ``prc_centroid_1_4_250_50_2_1_0``, ``prc_fit_1_4_250_50_2_1_0``, ``prc_centroid_2_4_250_50_2_1_0``, ``prc_fit_2_4_250_50_2_1_0``, ``prc_centroid_3_4_250_50_2_1_0``, ``prc_fit_3_4_250_50_2_1_0``, ``prc_centroid_4_4_250_50_2_1_0``, ``prc_fit_4_4_250_50_2_1_0``.

Column meaning + practical usage:
    prc_current_cluster_rank_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_current_cluster_centroid_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_current_cluster_fit_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_current_cluster_projection_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_centroid_1_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_fit_1_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_centroid_2_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_fit_2_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_centroid_3_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_fit_3_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_centroid_4_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_fit_4_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['prc_current_cluster_rank_4_250_50_2_1_0', 'prc_current_cluster_centroid_4_250_50_2_1_0', 'prc_current_cluster_fit_4_250_50_2_1_0', 'prc_current_cluster_projection_4_250_50_2_1_0', 'prc_centroid_1_4_250_50_2_1_0', 'prc_fit_1_4_250_50_2_1_0', 'prc_centroid_2_4_250_50_2_1_0', 'prc_fit_2_4_250_50_2_1_0', 'prc_centroid_3_4_250_50_2_1_0', 'prc_fit_3_4_250_50_2_1_0', 'prc_centroid_4_4_250_50_2_1_0', 'prc_fit_4_4_250_50_2_1_0']
    df[columns] = bta.polynomial_regression_clustering(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.polynomial_regression_clustering(df['high'], df['low'])
    df['custom_prc_current_cluster_rank_4_250_50_2_1_0'] = result['prc_current_cluster_rank_4_250_50_2_1_0']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.polynomial_regression_clustering(df['high'], df['low']).add_prefix('polynomial_regression_clustering_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.polynomial_regression_clustering()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'prc_current_cluster_rank_4_250_50_2_1_0']].dropna()

More info:
    - Pine logic from: interesting_pinescripts/polinomial_regression_clustering.pine

## Price Channel
Name:
    Price Channel (PPC)

Description:
    Highest-high / lowest-low channel with midpoint and percent position.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for period. None is ignored. Both names must agree if set.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 20.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ppc_upper``, ``ppc_mid``, ``ppc_lower``, ``percent_p``.

Column meaning + practical usage:
    ppc_upper:
        Output component; interpret its level or state using the Description and Formula above.
    ppc_mid:
        Output component; interpret its level or state using the Description and Formula above.
    ppc_lower:
        Output component; interpret its level or state using the Description and Formula above.
    percent_p:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ppc_upper', 'ppc_mid', 'ppc_lower', 'percent_p']
    df[columns] = bta.price_channel(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.price_channel(df['high'], df['low'], df['close'])
    df['custom_ppc_upper'] = result['ppc_upper']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.price_channel(df['high'], df['low'], df['close']).add_prefix('price_channel_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'ppc_upper', 'ppc_lower']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Q Stick
Name:
    Q Stick Indicator

Description:
    Measures buying vs selling pressure by averaging the difference between close and open
        over a lookback using various moving-average options.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pandas.Series): Opening prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - ma_type (str): Controls the ma type calculation. Default is 'SMA'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``q_stick``.

Column meaning + practical usage:
    q_stick:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['q_stick'] = bta.q_stick(df['open'], df['close'])

    # Method 2: Named result and custom column
    result = bta.q_stick(df['open'], df['close'])
    df['custom_q_stick'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.q_stick(df['open'], df['close']).rename('q_stick_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.q_stick()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'q_stick']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Rainbow Moving Average
Name:
    Rainbow Moving Average

Description:
    Rainbow Charts use multiple moving averages calculated sequentially,
        where each MA is calculated on the previous MA rather than the price.
        This creates a "rainbow" effect that helps visualize trend strength
        and potential reversals.

        https://www.investopedia.com/articles/trading/06/rainbow.asp
        https://www.prorealcode.com/prorealtime-indicators/rainbow-oscillator/

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 2.
    - num_ribbons (int): Controls the num ribbons calculation. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``RAINBOW_1``, ``RAINBOW_2``, ``RAINBOW_3``, ``RAINBOW_4``, ``RAINBOW_5``, ``RAINBOW_6``, ``RAINBOW_7``, ``RAINBOW_8``, ``RAINBOW_9``, ``RAINBOW_10``.

Column meaning + practical usage:
    RAINBOW_1:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_2:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_3:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_4:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_5:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_6:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_7:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_8:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_9:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_10:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['RAINBOW_1', 'RAINBOW_2', 'RAINBOW_3', 'RAINBOW_4', 'RAINBOW_5', 'RAINBOW_6', 'RAINBOW_7', 'RAINBOW_8', 'RAINBOW_9', 'RAINBOW_10']
    df[columns] = bta.rainbow_moving_average(df['close'])

    # Method 2: Named result and individual column access
    result = bta.rainbow_moving_average(df['close'])
    df['custom_RAINBOW_1'] = result['RAINBOW_1']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.rainbow_moving_average(df['close']).add_prefix('rainbow_moving_average_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.rainbow_moving_average()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'RAINBOW_1']].dropna()

More info:
    https://www.investopedia.com/articles/trading/06/rainbow.asp
    https://www.prorealcode.com/prorealtime-indicators/rainbow-oscillator/

## Range Filter
Name:
    Range Filter Buy and Sell Indicator

Description:
    Volatility-adjusted filter with bands and breakout signals. Supports optional backfill
        of the band/filter series plus standard offset/fill behavior.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for period. None is ignored. Both names must agree if set.
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 100.
    - multiplier (float): Controls the multiplier calculation. Default is 3.0.
    - backfill (bool): Controls the backfill calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``range_filter``, ``high_band``, ``low_band``, ``long_signal``, ``short_signal``.

Column meaning + practical usage:
    range_filter:
        Output component; interpret its level or state using the Description and Formula above.
    high_band:
        Output component; interpret its level or state using the Description and Formula above.
    low_band:
        Output component; interpret its level or state using the Description and Formula above.
    long_signal:
        Output component; interpret its level or state using the Description and Formula above.
    short_signal:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['range_filter', 'high_band', 'low_band', 'long_signal', 'short_signal']
    df[columns] = bta.range_filter(df['close'])

    # Method 2: Named result and individual column access
    result = bta.range_filter(df['close'])
    df['custom_range_filter'] = result['range_filter']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.range_filter(df['close']).add_prefix('range_filter_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.range_filter()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'range_filter']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Rolling Moving Average
Name:
    Rolling Moving Average (RMA)

Description:
    EMA-style moving average using alpha=1/period (a.k.a. Wilder's smoothing).

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for period. None is ignored. Both names must agree if set.
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``rma``.

Column meaning + practical usage:
    rma:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['rma'] = bta.rolling_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.rolling_moving_average(df['close'])
    df['custom_rolling_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.rolling_moving_average(df['close']).rename('rolling_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.rolling_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'rma']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Rolling Pivot Support Resistance
Name:
    K's Pivot Points

Description:
    Crosses require strict inequalities on both closes. The source envelope is 12.
    Earliest meaningful default value or event on a dense series: candle 24.

Sources:
    Sofien-Kaabar, Pine Script v5, archive 1254, revision 1255.
    https://www.tradingview.com/script/d9w7Cwct-K-s-Pivot-Points/

Formula:
    Average trailing high, low and mean close. Double the pivot extremes over the
    envelope and subtract the opposite price extreme.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - lookback (int): Reference window. Default is 24.
    - envelope (int): Pivot envelope window. Default is 12.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pivot_support, pivot_resistance, support_cross, resistance_cross.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['pivot_support', 'pivot_resistance', 'support_cross', 'resistance_cross']
    df[columns] = bta.rolling_pivot_support_resistance(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.rolling_pivot_support_resistance(lookback=12, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Rolling Range Midpoint
Name:
    Rolling Range Midpoint

Description:
    Closed-bar calculations for Rolling Local Min/Max w/ 50%.
    First finite candle on the reference path (one-based): rrm_high=1, rrm_low=1, rrm_mid=1.

Sources:
    king_mob, Pine Script v4, archive 121536, revision 219258 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/j15si9wz_Rolling%20Local%20Min_Max%20w_%2050%25.pine

Formula:
    Track partial-window extremes and their halfway price from the first candle.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 24.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rrm_high, rrm_low, rrm_mid.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rrm_high', 'rrm_low', 'rrm_mid']] = bta.rolling_range_midpoint(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.rolling_range_midpoint(length=27, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Rollover Lte
Name:
    Rollover Lte

Description:
    Closed-bar calculations for Rollover LTE.
    First finite candle on the reference path (one-based): roll_price1=21, roll_price2=51, roll_ma1=20, roll_ma2=50, roll_strength=51, roll_upper=51, roll_lower=51.

Sources:
    Skipper86, Pine Script v5, archive 3377, revision 3386 (MPL-2.0).
    https://www.tradingview.com/script/7DU3M38z-Rollover-LTE/

Formula:
    Compare current price with two past prices. Bound the lagged prices and their two moving averages.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length1 (int): Length1 in bars. Default is 20.
    - length2 (int): Length2 in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns roll_price1, roll_price2, roll_ma1, roll_ma2, roll_strength, roll_upper, roll_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['roll_price1', 'roll_price2', 'roll_ma1', 'roll_ma2', 'roll_strength', 'roll_upper', 'roll_lower']] = bta.rollover_lte(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.rollover_lte(length1=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Sequential Weighted Moving Average
Name:
    Sequential Weighted Moving Average (SWMA)

Description:
    Weighted moving average based on a symmetric triangle distribution. Optionally flips the
        weights for ascending/descending emphasis.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - asc (bool): Controls the asc calculation. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``swma``.

Column meaning + practical usage:
    swma:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['swma'] = bta.sequential_weighted_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.sequential_weighted_moving_average(df['close'])
    df['custom_sequential_weighted_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.sequential_weighted_moving_average(df['close']).rename('sequential_weighted_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.sequential_weighted_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'swma']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Short Run
Name:
    Short Run Indicator

Description:
    Flags potential bearish conditions when a fast Series decreases while the slow Series
        rises (potential top) or both are falling.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - fast (pandas.Series): Controls the fast calculation.
    - slow (pandas.Series): Controls the slow calculation.
    - length (int): Primary lookback length. Default is 2.
    - as_int (bool): Controls the as int calculation. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``short_run``.

Column meaning + practical usage:
    short_run:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['short_run'] = bta.short_run(df['close'].rolling(5).mean(), df['close'].rolling(20).mean())

    # Method 2: Named result and custom column
    result = bta.short_run(df['close'].rolling(5).mean(), df['close'].rolling(20).mean())
    df['custom_short_run'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.short_run(df['close'].rolling(5).mean(), df['close'].rolling(20).mean()).rename('short_run_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'short_run']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Simple Moving Average
Name:
    Simple Moving Average (SMA)

Description:
    The Simple Moving Average is the arithmetic mean of the last N closing prices.
        It gives equal weight to all prices in the period, making it smoother but less
        responsive to recent price changes compared to the Exponential Moving Average (EMA).

Formula:
    SMA = (P1 + P2 + P3 + ... + Pn) / n
        where P = price, n = length
        Interpretation:
        - Trend Identification: Price above SMA suggests uptrend, below suggests downtrend
        - Support/Resistance: SMA acts as dynamic support in uptrends, resistance in downtrends
        - Crossovers: Price crossing above SMA can signal bullish momentum, crossing below bearish
        - Multiple SMAs: Shorter SMA crossing above longer SMA is a bullish signal (golden cross)
        - Smoothness: SMA is smoother than EMA but slower to respond to price changes
        Common periods: 20 (monthly), 50 (quarterly), 200 (yearly) on daily charts.
        The SMA is one of the most widely used technical indicators for trend analysis.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 21.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``sma``.

Column meaning + practical usage:
    sma:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['sma'] = bta.simple_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.simple_moving_average(df['close'])
    df['custom_simple_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.simple_moving_average(df['close']).rename('simple_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.simple_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'sma']].dropna()

More info:
    Standard technical analysis indicator
        Classic tool in technical analysis literature

## Sine Weighted Moving Average
Name:
    Sine Weighted Moving Average (SINWMA)

Description:
    The Sine Weighted Moving Average applies weights based on a sine wave pattern,
        giving smooth, progressive emphasis to the middle of the lookback period while
        reducing influence of the oldest and newest values. This creates a unique
        weighting distribution that can help identify trends with reduced noise.

Formula:
    For each position i in the lookback window (0 to length-1):
        weight(i) = sin((i + 1) × π / (length + 1))
        Normalized weights sum to 1.0
        SINWMA = Σ(price(i) × weight(i))
        Interpretation:
        - Trend Smoothing: SINWMA provides smoother trend lines than SMA due to sine weighting
        - Middle Emphasis: Values in the middle of the period receive highest weight
        - Noise Reduction: Sine weighting reduces impact of outliers at period extremes
        - Trend Following: Use crossovers with price or other MAs for trend signals
        - Unique Response: Different weight distribution than linear or exponential MAs
        The sine weighting creates a bell-curve-like distribution of importance across
        the lookback period, offering a balanced alternative to other weighted averages.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``sinwma``.

Column meaning + practical usage:
    sinwma:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['sinwma'] = bta.sine_weighted_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.sine_weighted_moving_average(df['close'])
    df['custom_sine_weighted_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.sine_weighted_moving_average(df['close']).rename('sine_weighted_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.sine_weighted_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'sinwma']].dropna()

More info:
    Advanced moving average technique
        Mathematical variation of weighted moving averages

## Smart Pivot Trend
Name:
    Smart Pivot Trend

Description:
    Pine Script conversion of "Smart Pivot Trend".
        It combines pivot-based range levels with ATR-guided adaptive pivot chasing to
        determine trend flips and break signals around historical support/resistance levels.

        Key Features:
        - Pivot-high/low anchors with configurable swing length
        - ATR-guided chasing adjustment for stale pivots
        - Dynamic range crossover trend engine (up/down)
        - Historical level break signals (bullish/bearish breaks)
        - Active trend line output for strategy filters

        Based on TradingView script:
        "Smart Pivot Trend"

Formula:
    - Detect confirmed pivots using left/right = swing_length
        - Update `lastPH` / `lastPL` from pivots
        - Apply ATR chasing when distance to pivot exceeds atr_multiplier * ATR:
        pivot += (close - pivot) * smooth_factor with side-aware clamping
        - Build range levels:
        range_low = lastPL + (lastPH-lastPL)*lower_level
        range_high = lastPL + (lastPH-lastPL)*upper_level
        - Trend flips:
        crossover(close, range_high) -> bullish
        crossunder(close, range_low) -> bearish
        - Track historical levels from flip points and emit break signals when crossed

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - swing_length (int): Controls the swing length calculation. Default is 9.
    - lower_level (float): Controls the lower level calculation. Default is 0.15.
    - upper_level (float): Controls the upper level calculation. Default is 0.85.
    - atr_length (int): Controls the atr length calculation. Default is 14.
    - atr_multiplier (float): Controls the atr multiplier calculation. Default is 4.0.
    - smooth_factor (float): Controls the smooth factor calculation. Default is 0.3.
    - delete_broken (bool): Controls the delete broken calculation. Default is True.
    - max_active_levels (int): Controls the max active levels calculation. Default is 500.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``spt_active_level_9_0.15_0.85_14_4_0.3``, ``spt_range_low_9_0.15_0.85_14_4_0.3``, ``spt_range_high_9_0.15_0.85_14_4_0.3``, ``spt_trend_9_0.15_0.85_14_4_0.3``, ``spt_buy_signal_9_0.15_0.85_14_4_0.3``, ``spt_sell_signal_9_0.15_0.85_14_4_0.3``, ``spt_bull_break_signal_9_0.15_0.85_14_4_0.3``, ``spt_bear_break_signal_9_0.15_0.85_14_4_0.3``.

Column meaning + practical usage:
    spt_active_level_9_0.15_0.85_14_4_0.3:
        Output component; interpret its level or state using the Description and Formula above.
    spt_range_low_9_0.15_0.85_14_4_0.3:
        Output component; interpret its level or state using the Description and Formula above.
    spt_range_high_9_0.15_0.85_14_4_0.3:
        Output component; interpret its level or state using the Description and Formula above.
    spt_trend_9_0.15_0.85_14_4_0.3:
        Output component; interpret its level or state using the Description and Formula above.
    spt_buy_signal_9_0.15_0.85_14_4_0.3:
        Output component; interpret its level or state using the Description and Formula above.
    spt_sell_signal_9_0.15_0.85_14_4_0.3:
        Output component; interpret its level or state using the Description and Formula above.
    spt_bull_break_signal_9_0.15_0.85_14_4_0.3:
        Output component; interpret its level or state using the Description and Formula above.
    spt_bear_break_signal_9_0.15_0.85_14_4_0.3:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['spt_active_level_9_0.15_0.85_14_4_0.3', 'spt_range_low_9_0.15_0.85_14_4_0.3', 'spt_range_high_9_0.15_0.85_14_4_0.3', 'spt_trend_9_0.15_0.85_14_4_0.3', 'spt_buy_signal_9_0.15_0.85_14_4_0.3', 'spt_sell_signal_9_0.15_0.85_14_4_0.3', 'spt_bull_break_signal_9_0.15_0.85_14_4_0.3', 'spt_bear_break_signal_9_0.15_0.85_14_4_0.3']
    df[columns] = bta.smart_pivot_trend(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.smart_pivot_trend(df['open'], df['high'], df['low'], df['close'])
    df['custom_spt_active_level_9_0.15_0.85_14_4_0.3'] = result['spt_active_level_9_0.15_0.85_14_4_0.3']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.smart_pivot_trend(df['open'], df['high'], df['low'], df['close']).add_prefix('smart_pivot_trend_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.smart_pivot_trend()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'spt_active_level_9_0.15_0.85_14_4_0.3']].dropna()

More info:
    - Pine logic from: interesting_pinescripts/smart_pivot_trend.pine

## Ssl Channels
Name:
    SSL Channels

Description:
    Basic SSL channel built from high/low SMAs. Price crossing above/below the
        envelopes flips the channel direction to highlight trend shifts.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - source (pandas.Series | None): Input source or source selector. Default is None.
    - length (int): Primary lookback length. Default is 10.
    - mamode (str): Controls the mamode calculation. Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ssl_down``, ``ssl_up``.

Column meaning + practical usage:
    ssl_down:
        Output component; interpret its level or state using the Description and Formula above.
    ssl_up:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ssl_down', 'ssl_up']
    df[columns] = bta.ssl_channels(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.ssl_channels(df['high'], df['low'], df['close'])
    df['custom_ssl_down'] = result['ssl_down']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.ssl_channels(df['high'], df['low'], df['close']).add_prefix('ssl_channels_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'ssl_down']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Ssl Channels Atr
Name:
    SSL Channels ATR

Description:
    SSL channels with ATR padding around the moving-average envelopes. The ATR expands
        the high/low SMAs so that the channel adapts to current volatility while retaining
        the original SSL switching rules.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - source (pandas.Series | None): Input source or source selector. Default is None.
    - length (int): Primary lookback length. Default is 21.
    - atr_length (int): Controls the atr length calculation. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ssl_atr_down``, ``ssl_atr_up``.

Column meaning + practical usage:
    ssl_atr_down:
        Output component; interpret its level or state using the Description and Formula above.
    ssl_atr_up:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ssl_atr_down', 'ssl_atr_up']
    df[columns] = bta.ssl_channels_atr(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.ssl_channels_atr(df['high'], df['low'], df['close'])
    df['custom_ssl_atr_down'] = result['ssl_atr_down']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.ssl_channels_atr(df['high'], df['low'], df['close']).add_prefix('ssl_channels_atr_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'ssl_atr_down']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Super Smoother Filter
Name:
    Ehler's Super Smoother Filter (SSF)

Description:
    John F. Ehlers's solution to reduce lag and remove aliasing noise
        with his research in aerospace analog filter design. This indicator
        comes with two versions determined by the keyword poles (2 or 3).
        Since SSF is a Recursive Digital Filter, the number of poles
        determines how many prior recursive SSF bars to include in the design.

        http://www.stockspotter.com/files/PredictiveIndicators.pdf
        http://traders.com/documentation/feedbk_docs/2014/01/traderstips.html

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - poles (int): Controls the poles calculation. Default is 2.
    - everget (bool): Controls the everget calculation. Default is False.
    - pi (float): Controls the pi calculation. Default is 3.14159.
    - sqrt2 (float): Controls the sqrt2 calculation. Default is 1.414.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``SSF_20``.

Column meaning + practical usage:
    SSF_20:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['SSF_20'] = bta.super_smoother_filter(df['close'])

    # Method 2: Named result and custom column
    result = bta.super_smoother_filter(df['close'])
    df['custom_super_smoother_filter'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.super_smoother_filter(df['close']).rename('super_smoother_filter_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.super_smoother_filter()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'SSF_20']].dropna()

More info:
    http://www.stockspotter.com/files/PredictiveIndicators.pdf
    http://traders.com/documentation/feedbk_docs/2014/01/traderstips.html

## Supertrend
Name:
    Supertrend

Description:
    The Supertrend indicator is a trend-following indicator that uses the Average True Range (ATR)
        to calculate dynamic support and resistance levels. It provides clear buy and sell signals
        by flipping between bullish and bearish states when price breaks through the indicator bands.

Formula:
    1. HL2 = (High + Low) / 2
        2. ATR = Average True Range over atr_length periods
        3. Upper Band = HL2 + (multiplier × ATR)
        4. Lower Band = HL2 - (multiplier × ATR)
        5. Direction Logic:
        - Bullish (1): When close > previous upper band
        - Bearish (-1): When close < previous lower band
        - Otherwise: maintain previous direction
        6. Trend Line:
        - In bullish state: follows lower band
        - In bearish state: follows upper band
        Interpretation:
        - Trend Direction: Direction value indicates bullish (1) or bearish (-1) regime
        - Entry Signals: Direction flip from -1 to 1 suggests buy, 1 to -1 suggests sell
        - Stop Loss: Use the trend line as trailing stop loss level
        - Support/Resistance: Trend line acts as dynamic support in uptrends, resistance in downtrends
        - Volatility Adaptive: ATR-based bands automatically adjust to market volatility
        - Multiplier Sensitivity: Higher multiplier = wider bands = fewer signals but stronger trend confirmation
        The Supertrend is particularly effective in trending markets and can be used alone
        or combined with other indicators for confirmation.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - tradingview (bool): Use SMA-seeded Wilder range and both trailing bands, starting down on the first full ATR. Positive direction means up. Default is False.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 7.
    - atr_length (int | None): Controls the atr length calculation. Default is None.
    - multiplier (float): Controls the multiplier calculation. Default is 3.0.
    - atr_mamode (str): Controls the atr mamode calculation. Default is 'rma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``supertrend_7_3.0``, ``supertrend_direction_7_3.0``, ``supertrend_long_7_3.0``, ``supertrend_short_7_3.0``, ``supertrend_upper_band_7_3.0``, ``supertrend_lower_band_7_3.0``.

Column meaning + practical usage:
    supertrend_7_3.0:
        Output component; interpret its level or state using the Description and Formula above.
    supertrend_direction_7_3.0:
        Output component; interpret its level or state using the Description and Formula above.
    supertrend_long_7_3.0:
        Output component; interpret its level or state using the Description and Formula above.
    supertrend_short_7_3.0:
        Output component; interpret its level or state using the Description and Formula above.
    supertrend_upper_band_7_3.0:
        Output component; interpret its level or state using the Description and Formula above.
    supertrend_lower_band_7_3.0:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['supertrend_7_3.0', 'supertrend_direction_7_3.0', 'supertrend_long_7_3.0', 'supertrend_short_7_3.0', 'supertrend_upper_band_7_3.0', 'supertrend_lower_band_7_3.0']
    df[columns] = bta.supertrend(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.supertrend(df['high'], df['low'], df['close'])
    df['custom_supertrend_7_3.0'] = result['supertrend_7_3.0']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.supertrend(df['high'], df['low'], df['close']).add_prefix('supertrend_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'supertrend_upper_band_7_3.0', 'supertrend_lower_band_7_3.0']].dropna()

More info:
    Developed by Olivier Seban
        Popular trend-following indicator in trading systems

## Supertrend Recovery
Name:
    SuperTrend Recovery [LuxAlgo]

Description:
    Pine Script conversion of "SuperTrend Recovery [LuxAlgo]".
        This indicator extends a SuperTrend-style band with a recovery mechanism that
        adapts the active band toward price when a position is at a defined ATR-based loss.

        Key Features:
        - ATR-based base bands on HL2 source
        - Stateful trend regime (+1 bullish, -1 bearish)
        - Recovery logic activated by loss threshold from switch price
        - Trend-switch detection with directional bull/bear signals

        Based on TradingView script:
        "SuperTrend Recovery [LuxAlgo]"

Formula:
    - atr = ATR(length)
        - upper_base = hl2 + multiplier * atr
        - lower_base = hl2 - multiplier * atr
        - When in bull trend:
        band = max(recovery_target_or_lower_base, prev_band)
        flip to bear when close < band
        - When in bear trend:
        band = min(recovery_target_or_upper_base, prev_band)
        flip to bull when close > band
        - Recovery target is active only when loss from switch price exceeds:
        recovery_threshold * atr

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - multiplier (float): Controls the multiplier calculation. Default is 3.0.
    - recovery_alpha (float): Controls the recovery alpha calculation. Default is 5.0.
    - recovery_threshold (float): Controls the recovery threshold calculation. Default is 1.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``str_band_10_3_5_1``, ``str_trend_10_3_5_1``, ``str_trend_changed_10_3_5_1``, ``str_bull_signal_10_3_5_1``, ``str_bear_signal_10_3_5_1``.

Column meaning + practical usage:
    str_band_10_3_5_1:
        Output component; interpret its level or state using the Description and Formula above.
    str_trend_10_3_5_1:
        Output component; interpret its level or state using the Description and Formula above.
    str_trend_changed_10_3_5_1:
        Output component; interpret its level or state using the Description and Formula above.
    str_bull_signal_10_3_5_1:
        Output component; interpret its level or state using the Description and Formula above.
    str_bear_signal_10_3_5_1:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['str_band_10_3_5_1', 'str_trend_10_3_5_1', 'str_trend_changed_10_3_5_1', 'str_bull_signal_10_3_5_1', 'str_bear_signal_10_3_5_1']
    df[columns] = bta.supertrend_recovery(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.supertrend_recovery(df['high'], df['low'], df['close'])
    df['custom_str_band_10_3_5_1'] = result['str_band_10_3_5_1']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.supertrend_recovery(df['high'], df['low'], df['close']).add_prefix('supertrend_recovery_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'str_band_10_3_5_1']].dropna()

More info:
    - Pine logic from: interesting_pinescripts/supertrend_recovery.pine

## Support And Resistance Zones
Name:
    Support & Resistance Zones Strength Classifier [LuxAlgo]

Description:
    Pine Script conversion of LuxAlgo's support/resistance zone engine.
        It detects pivot highs/lows, builds dynamic-width zones, merges overlapping zones,
        removes broken zones, and tracks test-strength for active support/resistance areas.

        Key Features:
        - Pivot-based support and resistance zone creation
        - Dynamic zone width from cumulative average bar range
        - Overlap merge logic with max-height guard
        - Broken-zone invalidation using close-based break rules
        - Zone strength classification via test counts and minimum-tests threshold

        Based on TradingView script:
        "Support & Resistance Zones Strength Classifier [LuxAlgo]"

Formula:
    - dist = cumulative mean of abs(high - low)
        - zone_width = dist * zone_width_mult
        - resistance zone from pivot high: [ph - width/2, ph + width]
        - support zone from pivot low: [pl - width, pl + width/2]
        - Merge overlapping zones and sum test counts
        - Remove zone if close breaks support bottom or resistance top
        - Qualified zones satisfy test_count >= min_tests

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - pivot_lookback (int): Controls the pivot lookback calculation. Default is 10.
    - zone_width_mult (float): Controls the zone width mult calculation. Default is 2.0.
    - min_tests (int): Controls the min tests calculation. Default is 2.
    - max_active_zones (int): Controls the max active zones calculation. Default is 10.
    - max_zone_height_mult (float): Controls the max zone height mult calculation. Default is 10.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``srz_support_top_10_2_2_10_10``, ``srz_support_bottom_10_2_2_10_10``, ``srz_resistance_top_10_2_2_10_10``, ``srz_resistance_bottom_10_2_2_10_10``, ``srz_support_tests_10_2_2_10_10``, ``srz_resistance_tests_10_2_2_10_10``, ``srz_support_qualified_10_2_2_10_10``, ``srz_resistance_qualified_10_2_2_10_10``, ``srz_support_zone_count_10_2_2_10_10``, ``srz_resistance_zone_count_10_2_2_10_10``, ``srz_new_support_zone_10_2_2_10_10``, ``srz_new_resistance_zone_10_2_2_10_10``, ``srz_support_break_10_2_2_10_10``, ``srz_resistance_break_10_2_2_10_10``.

Column meaning + practical usage:
    srz_support_top_10_2_2_10_10:
        Output component; interpret its level or state using the Description and Formula above.
    srz_support_bottom_10_2_2_10_10:
        Output component; interpret its level or state using the Description and Formula above.
    srz_resistance_top_10_2_2_10_10:
        Output component; interpret its level or state using the Description and Formula above.
    srz_resistance_bottom_10_2_2_10_10:
        Output component; interpret its level or state using the Description and Formula above.
    srz_support_tests_10_2_2_10_10:
        Output component; interpret its level or state using the Description and Formula above.
    srz_resistance_tests_10_2_2_10_10:
        Output component; interpret its level or state using the Description and Formula above.
    srz_support_qualified_10_2_2_10_10:
        Output component; interpret its level or state using the Description and Formula above.
    srz_resistance_qualified_10_2_2_10_10:
        Output component; interpret its level or state using the Description and Formula above.
    srz_support_zone_count_10_2_2_10_10:
        Output component; interpret its level or state using the Description and Formula above.
    srz_resistance_zone_count_10_2_2_10_10:
        Output component; interpret its level or state using the Description and Formula above.
    srz_new_support_zone_10_2_2_10_10:
        Output component; interpret its level or state using the Description and Formula above.
    srz_new_resistance_zone_10_2_2_10_10:
        Output component; interpret its level or state using the Description and Formula above.
    srz_support_break_10_2_2_10_10:
        Output component; interpret its level or state using the Description and Formula above.
    srz_resistance_break_10_2_2_10_10:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['srz_support_top_10_2_2_10_10', 'srz_support_bottom_10_2_2_10_10', 'srz_resistance_top_10_2_2_10_10', 'srz_resistance_bottom_10_2_2_10_10', 'srz_support_tests_10_2_2_10_10', 'srz_resistance_tests_10_2_2_10_10', 'srz_support_qualified_10_2_2_10_10', 'srz_resistance_qualified_10_2_2_10_10', 'srz_support_zone_count_10_2_2_10_10', 'srz_resistance_zone_count_10_2_2_10_10', 'srz_new_support_zone_10_2_2_10_10', 'srz_new_resistance_zone_10_2_2_10_10', 'srz_support_break_10_2_2_10_10', 'srz_resistance_break_10_2_2_10_10']
    df[columns] = bta.support_and_resistance_zones(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.support_and_resistance_zones(df['high'], df['low'], df['close'])
    df['custom_srz_support_top_10_2_2_10_10'] = result['srz_support_top_10_2_2_10_10']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.support_and_resistance_zones(df['high'], df['low'], df['close']).add_prefix('support_and_resistance_zones_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'srz_support_top_10_2_2_10_10']].dropna()

More info:
    - Pine logic from: interesting_pinescripts/support_and_resistance_zones.pine

## Swing Failure Pattern
Name:
    Swing Failure Pattern

Description:
    Require ignore below lookback. The reference level must predate the ignored
    bars.
    Earliest meaningful default value or event on a dense series: candle 101.

Sources:
    Greg_007, Pine Script v5, archive 2764, revision 2767.
    https://www.tradingview.com/script/oY9eHyso-Swing-Failure-Pattern/

Formula:
    A sweep below a prior low closes back above it, or a sweep above a prior high
    closes below it. Exclude levels reached within the recent window.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - lookback (int): Reference window. Default is 100.
    - ignore (int): Recent bars excluded. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sfp_bull, sfp_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['sfp_bull', 'sfp_bear']
    df[columns] = bta.swing_failure_pattern(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.swing_failure_pattern(lookback=25, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Swing Flow Indicator
Name:
    Swing Flow Indicator [ChartPrime]

Description:
    Pine Script conversion of "Swing Flow Indicator [ChartPrime]".
        The indicator builds a pivot-informed central flow line, wraps it with
        ATR-based bands, and flips trend state on band cross events.

        Key Features:
        - Confirmed pivot-high/pivot-low structure input (left=right=length)
        - Smoothed midline from persistent pivot anchors
        - ATR(200)-based envelope scaled by `bands`
        - Stateful trend regime switching on upper/lower band cross events
        - Up/down swing-flip signal flags

        Based on TradingView script:
        "Swing Flow Indicator [ChartPrime]"

Formula:
    - ph = pivot high confirmation with left/right = length
        - pl = pivot low confirmation with left/right = length
        - On pivot confirmations, persist:
        h1 := high (current bar), l1 := low (current bar)
        - mid = SMA(avg(h1, l1), length)
        - atr = ATR(200) * bands
        - upper = SMA(mid + atr, length * 2)
        - lower = SMA(mid - atr, length * 2)
        - trend:
        crossover(high, upper) -> 1 (bullish)
        crossunder(low, lower) -> 0 (bearish)
        else keep previous trend
        - sig_up/sig_dn fire on trend flips with their respective cross conditions

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - bands (float): Controls the bands calculation. Default is 2.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``sfi_upper_10_2``, ``sfi_mid_10_2``, ``sfi_lower_10_2``, ``sfi_trend_10_2``, ``sfi_sig_up_10_2``, ``sfi_sig_dn_10_2``.

Column meaning + practical usage:
    sfi_upper_10_2:
        Output component; interpret its level or state using the Description and Formula above.
    sfi_mid_10_2:
        Output component; interpret its level or state using the Description and Formula above.
    sfi_lower_10_2:
        Output component; interpret its level or state using the Description and Formula above.
    sfi_trend_10_2:
        Output component; interpret its level or state using the Description and Formula above.
    sfi_sig_up_10_2:
        Output component; interpret its level or state using the Description and Formula above.
    sfi_sig_dn_10_2:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['sfi_upper_10_2', 'sfi_mid_10_2', 'sfi_lower_10_2', 'sfi_trend_10_2', 'sfi_sig_up_10_2', 'sfi_sig_dn_10_2']
    df[columns] = bta.swing_flow_indicator(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.swing_flow_indicator(df['high'], df['low'], df['close'])
    df['custom_sfi_upper_10_2'] = result['sfi_upper_10_2']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.swing_flow_indicator(df['high'], df['low'], df['close']).add_prefix('swing_flow_indicator_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'sfi_upper_10_2', 'sfi_lower_10_2']].dropna()

More info:
    - Pine logic from: interesting_pinescripts/swing_flow_indicator.pine
        - Pine behavior references consulted through Context7 (TradingView Pine Script docs).

## Swing Percentile Lines
Name:
    Swing Percentile Lines [QuantVue]

Description:
    A pivot becomes available strength bars later. The latest equal extreme wins.
    Earliest meaningful default value or event on a dense series: candle 19.

Sources:
    QuantVue, Pine Script v5, archive 86020, revision 175238.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/6jNQp4iO_Swing%20Percentile%20Lines%20%5BQuantVue%5D.pine

Formula:
    Retain confirmed pivot prices and divide their span into quarters. These are
    levels within the range, not distribution quantiles.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - strength (int): Bars on each side of the pivot. Default is 9.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns swing_high, swing_low, swing_25, swing_50, swing_75.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['swing_high', 'swing_low', 'swing_25', 'swing_50', 'swing_75']
    df[columns] = bta.swing_percentile_lines(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.swing_percentile_lines(strength=4, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Symmetric Weighted Moving Average
Name:
    Symmetric Weighted Moving Average (SWMA)

Description:
    Symmetric Weighted Moving Average where weights are based on a
        symmetric triangle.
        For example: n=3 -> [1, 2, 1], n=4 -> [1, 2, 2, 1], etc.
        This moving average has a variable length in contrast to TradingView's
        fixed length of 4.

        https://www.tradingview.com/study-script-reference/#fun_swma

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - asc (bool): Controls the asc calculation. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``SWMA_10``.

Column meaning + practical usage:
    SWMA_10:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['SWMA_10'] = bta.symmetric_weighted_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.symmetric_weighted_moving_average(df['close'])
    df['custom_symmetric_weighted_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.symmetric_weighted_moving_average(df['close']).rename('symmetric_weighted_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.symmetric_weighted_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'SWMA_10']].dropna()

More info:
    https://www.tradingview.com/study-script-reference/#fun_swma

## T3 Average
Name:
    T3 Average

Description:
    T3 Average (Tillson)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 5.
    - b (float): Controls the b calculation. Default is 0.7.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``t3_average``.

Column meaning + practical usage:
    t3_average:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['t3_average'] = bta.t3_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.t3_average(df['close'])
    df['custom_t3_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.t3_average(df['close']).rename('t3_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.t3_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 't3_average']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Time Series Lag Reduction Filter
Name:
    Time Series Lag Reduction Filter by Cryptorhythms

Description:
    The filtered value starts one bar after the EMA (default candle 101). Invalid
    growth factors yield NaN.
    Earliest meaningful default value or event on a dense series: candle 100.

Sources:
    theheirophant, Pine Script v4, archive 122352, revision 220277.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/juMBqtQk_Time%20Series%20Lag%20Reduction%20Filter%20by%20Cryptorhythms.pine

Formula:
    Seed the EMA with the first length observed closes. Multiply it by its
    latest growth factor raised to the reduction power. Extrapolation can overshoot.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 100.
    - reduction (float): Extrapolation exponent. Default is 20.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns lag_filtered, lag_ema.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['lag_filtered', 'lag_ema']
    df[columns] = bta.time_series_lag_reduction_filter(df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.time_series_lag_reduction_filter(length=35, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Trend Signals
Name:
    Trend Signals

Description:
    Converts a binary trend series (0/1 or False/True) into trades, entries, and exits
        suitable for backtests. The primary API accepts a Series; DataFrame + column is
        supported solely for backward compatibility.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - trend (pandas.Series | pandas.DataFrame): Controls the trend calculation.
    - trend_column (str | None): Controls the trend column calculation. Default is None.
    - as_bool (bool): Controls the as bool calculation. Default is False.
    - trade_offset (int): Controls the trade offset calculation. Default is 0.
    - drift (int): Controls the drift calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``trend``, ``trades``, ``entries``, ``exits``.

Column meaning + practical usage:
    trend:
        Output component; interpret its level or state using the Description and Formula above.
    trades:
        Output component; interpret its level or state using the Description and Formula above.
    entries:
        Output component; interpret its level or state using the Description and Formula above.
    exits:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['trend', 'trades', 'entries', 'exits']
    df[columns] = bta.trend_signals((df['close'] > df['close'].shift()).astype(int))

    # Method 2: Named result and individual column access
    result = bta.trend_signals((df['close'] > df['close'].shift()).astype(int))
    df['custom_trend'] = result['trend']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.trend_signals((df['close'] > df['close'].shift()).astype(int)).add_prefix('trend_signals_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'trend']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Triangular Moving Average
Name:
    Triangular Moving Average

Description:
    Triangular Moving Average (TRIMA)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``trima``.

Column meaning + practical usage:
    trima:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['trima'] = bta.triangular_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.triangular_moving_average(df['close'])
    df['custom_triangular_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.triangular_moving_average(df['close']).rename('triangular_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.triangular_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'trima']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Triple Exponential Moving Average
Name:
    Triple Exponential Moving Average

Description:
    Triple Exponential Moving Average (TEMA)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``tema``.

Column meaning + practical usage:
    tema:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['tema'] = bta.triple_exponential_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.triple_exponential_moving_average(df['close'])
    df['custom_triple_exponential_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.triple_exponential_moving_average(df['close']).rename('triple_exponential_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.triple_exponential_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'tema']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Ttm Trend
Name:
    TTM Trend

Description:
    Compares the closing price to the average HL2 of the previous `length` bars and
        outputs +1/-1 trend states.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 6.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ttm_trend``.

Column meaning + practical usage:
    ttm_trend:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ttm_trend']
    df[columns] = bta.ttm_trend(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.ttm_trend(df['high'], df['low'], df['close'])
    df['custom_ttm_trend'] = result['ttm_trend']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.ttm_trend(df['high'], df['low'], df['close']).add_prefix('ttm_trend_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'ttm_trend']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Turtle Soup Extremes
Name:
    Turtle Soup Indicator

Description:
    The original uses 20 bars and four quiet candles. No close rejection is
    required.
    Earliest meaningful default value or event on a dense series: candle 20.

Sources:
    kulturdesken, Pine Script v5, archive 1379, revision 1380.
    https://www.tradingview.com/script/28gN99Tw-Turtle-Soup-Indicator/

Formula:
    Mark a rolling high or low only after consecutive bars without either extreme.
    Ties count as touches.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - period (int): Trailing period. Default is 20.
    - quiet (int): Required quiet candles. Default is 4.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns turtle_high, turtle_low.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['turtle_high', 'turtle_low']
    df[columns] = bta.turtle_soup_extremes(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.turtle_soup_extremes(period=12, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Urika Trend Strength
Name:
    Urika Trend Strength

Description:
    Closed-bar calculations for Urika Trend Strength.
    First finite candle on the reference path (one-based): uts_strength=20, uts_short=20, uts_long=20, uts_buy=1, uts_sell=1.

Sources:
    DrZY, Pine Script v5, archive 129482, revision 229138 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/rXz8C3C5_Urika%20Trend%20Strength.pine

Formula:
    Measure absolute distance to the mean and both rails in units of scaled population deviation. Detect distance crossings.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - multiplier (float): Scale factor. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns uts_strength, uts_short, uts_long, uts_buy, uts_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['uts_strength', 'uts_short', 'uts_long', 'uts_buy', 'uts_sell']] = bta.urika_trend_strength(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.urika_trend_strength(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Ut Bot
Name:
    UT Bot Indicator

Description:
    ATR-based trailing stop system popularized by HPotter. Emits the stop line, running
        position (+1 / -1), and buy/sell signal booleans.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - source (pandas.Series | None): Input source or source selector. Default is None.
    - key_value (float): Controls the key value calculation. Default is 3.0.
    - atr_length (int): Controls the atr length calculation. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ut_bot_stop``, ``ut_bot_position``, ``ut_bot_buy``, ``ut_bot_sell``.

Column meaning + practical usage:
    ut_bot_stop:
        Output component; interpret its level or state using the Description and Formula above.
    ut_bot_position:
        Output component; interpret its level or state using the Description and Formula above.
    ut_bot_buy:
        Output component; interpret its level or state using the Description and Formula above.
    ut_bot_sell:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ut_bot_stop', 'ut_bot_position', 'ut_bot_buy', 'ut_bot_sell']
    df[columns] = bta.ut_bot(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.ut_bot(df['high'], df['low'], df['close'])
    df['custom_ut_bot_stop'] = result['ut_bot_stop']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.ut_bot(df['high'], df['low'], df['close']).add_prefix('ut_bot_')
    df = df.join(result)

    # Practical usage: select rows where ut_bot_buy is active
    signals = df.loc[df['ut_bot_buy'].fillna(False)]

More info:
    Repository-specific implementation; see this module for calculation details.

## Variable Index Dynamic Average
Name:
    Variable Index Dynamic Average (VIDYA)

Description:
    Adaptive EMA that scales its smoothing constant by the absolute Chande Momentum
        Oscillator (CMO). High volatility boosts responsiveness; low volatility damps changes.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - drift (int): Controls the drift calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``vidya``.

Column meaning + practical usage:
    vidya:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['vidya']
    df[columns] = bta.variable_index_dynamic_average(df['close'])

    # Method 2: Named result and individual column access
    result = bta.variable_index_dynamic_average(df['close'])
    df['custom_vidya'] = result['vidya']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.variable_index_dynamic_average(df['close']).add_prefix('variable_index_dynamic_average_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.variable_index_dynamic_average()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'vidya']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Vertical Horizontal Filter
Name:
    Vertical Horizontal Filter (VHF)

Description:
    Measures the ratio between directional movement (highest-lowest range) and the sum
        of absolute price changes to classify trending vs. ranging regimes.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 28.
    - drift (int): Controls the drift calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``vhf``.

Column meaning + practical usage:
    vhf:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['vhf']
    df[columns] = bta.vertical_horizontal_filter(df['close'])

    # Method 2: Named result and individual column access
    result = bta.vertical_horizontal_filter(df['close'])
    df['custom_vhf'] = result['vhf']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.vertical_horizontal_filter(df['close']).add_prefix('vertical_horizontal_filter_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.vertical_horizontal_filter()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'vhf']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Volatility Contraction Breakout
Name:
    Volatility Contraction Breakout

Description:
    Closed-bar outputs for Volatility Contraction.
    First finite candle on the reference path (one-based):
    body_range_pct=1.
    Event or state columns: body_breakout.

Sources:
    NDO-42, Pine Script v5, archive 22723, revision 174141.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/5luiAIZm_Volatility%20Contraction.pine

Formula:
    Body-only width percent crossing the threshold with above-average volume.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 5.
    - volume_length (int): Volume length in bars. Default is 5.
    - threshold (float): Trigger level. Default is 10.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns body_range_pct, body_breakout.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['body_range_pct', 'body_breakout']
    df[columns] = bta.volatility_contraction_breakout(df['open'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volatility_contraction_breakout(length=7, threshold=3, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Volumatic Variable Index Dynamic Average
Name:
    Volumatic Variable Index Dynamic Average

Description:
    Adaptive VIDYA with ATR bands, pivot detection, and cumulative volume diagnostics.
    pivot_high uses highs and pivot_low uses closing prices. Ties select
    the last extreme in the window. Both markers are plotted on the pivot
    bar. For signals shift only those two columns forward by pivot_right_bars
    with fill_value=0. Other outputs do not depend on these markers.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - vidya_length (int): Controls the vidya length calculation. Default is 10.
    - vidya_momentum (int): Controls the vidya momentum calculation. Default is 20.
    - band_distance (float): Controls the band distance calculation. Default is 2.0.
    - atr_length (int): Controls the atr length calculation. Default is 200.
    - pivot_left_bars (int): Controls the pivot left bars calculation. Default is 3.
    - pivot_right_bars (int): Controls the pivot right bars calculation. Default is 3.
    - smooth_length (int): Controls the smooth length calculation. Default is 15.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``vidya``, ``vidya_smoothed``, ``upper_band``, ``lower_band``, ``smoothed_value``, ``trend_up``, ``trend_change_up``, ``trend_change_down``, ``pivot_high``, ``pivot_low``, ``up_volume``, ``down_volume``, ``volume_delta_pct``, ``atr``.

Column meaning + practical usage:
    vidya:
        Output component; interpret its level or state using the Description and Formula above.
    vidya_smoothed:
        Output component; interpret its level or state using the Description and Formula above.
    upper_band:
        Output component; interpret its level or state using the Description and Formula above.
    lower_band:
        Output component; interpret its level or state using the Description and Formula above.
    smoothed_value:
        Output component; interpret its level or state using the Description and Formula above.
    trend_up:
        Output component; interpret its level or state using the Description and Formula above.
    trend_change_up:
        Output component; interpret its level or state using the Description and Formula above.
    trend_change_down:
        Output component; interpret its level or state using the Description and Formula above.
    pivot_high:
        Output component; interpret its level or state using the Description and Formula above.
    pivot_low:
        Output component; interpret its level or state using the Description and Formula above.
    up_volume:
        Output component; interpret its level or state using the Description and Formula above.
    down_volume:
        Output component; interpret its level or state using the Description and Formula above.
    volume_delta_pct:
        Output component; interpret its level or state using the Description and Formula above.
    atr:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['vidya', 'vidya_smoothed', 'upper_band', 'lower_band', 'smoothed_value', 'trend_up', 'trend_change_up', 'trend_change_down', 'pivot_high', 'pivot_low', 'up_volume', 'down_volume', 'volume_delta_pct', 'atr']
    df[columns] = bta.volumatic_variable_index_dynamic_average(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.volumatic_variable_index_dynamic_average(df['open'], df['high'], df['low'], df['close'], df['volume'])
    df['custom_vidya'] = result['vidya']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.volumatic_variable_index_dynamic_average(df['open'], df['high'], df['low'], df['close'], df['volume']).add_prefix('volumatic_variable_index_dynamic_average_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.volumatic_variable_index_dynamic_average()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'upper_band', 'lower_band']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Volume Weighted Moving Average
Name:
    Volume Weighted Moving Average

Description:
    Volume Weighted Moving Average (VWMA)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``vwma``.

Column meaning + practical usage:
    vwma:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['vwma'] = bta.volume_weighted_moving_average(df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.volume_weighted_moving_average(df['close'], df['volume'])
    df['custom_volume_weighted_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.volume_weighted_moving_average(df['close'], df['volume']).rename('volume_weighted_moving_average_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'vwma']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Volume Weighted Trend
Name:
    Volume Weighted Trend [QuantAlgo]

Description:
    Pine Script conversion of "Volume Weighted Trend [QuantAlgo]".
        This indicator builds a VWMA baseline and ATR volatility envelope, then tracks
        a persistent trend regime that flips bullish when close breaks above the upper
        band and bearish when close breaks below the lower band.

        Key Features:
        - VWMA basis with volume-aware smoothing
        - ATR (Wilder/RMA) volatility bands
        - Persistent trend state (+1 bull, -1 bear, 0 neutral warm-up)
        - Trend-turn signals and trend-changed flag
        - Preset config support (Default / Fast Response / Smooth Trend)

        Based on TradingView script:
        "Volume Weighted Trend [QuantAlgo]"

Formula:
    - vwma_basis = VWMA(close, vwma_length)
        - atr_value = ATR(vwma_length) using Wilder/RMA smoothing
        - upper_band = vwma_basis + atr_multiplier * atr_value
        - lower_band = vwma_basis - atr_multiplier * atr_value
        - trend_direction is persistent:
        if close > upper_band => 1
        else if close < lower_band => -1
        else keep prior value
        - bullish turn: trend_direction == 1 and trend_direction[1] != 1
        - bearish turn: trend_direction == -1 and trend_direction[1] != -1

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - vwma_length (int): Controls the vwma length calculation. Default is 34.
    - atr_multiplier (float): Controls the atr multiplier calculation. Default is 1.5.
    - preset_config (str): Controls the preset config calculation. Default is 'Default'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``vwt_vwma_34_1.5``, ``vwt_atr_34_1.5``, ``vwt_upper_band_34_1.5``, ``vwt_lower_band_34_1.5``, ``vwt_upper_mid_34_1.5``, ``vwt_lower_mid_34_1.5``, ``vwt_trend_direction_34_1.5``, ``vwt_trend_state_34_1.5``, ``vwt_trend_changed_34_1.5``, ``vwt_trend_turned_bullish_34_1.5``, ``vwt_trend_turned_bearish_34_1.5``.

Column meaning + practical usage:
    vwt_vwma_34_1.5:
        Output component; interpret its level or state using the Description and Formula above.
    vwt_atr_34_1.5:
        Output component; interpret its level or state using the Description and Formula above.
    vwt_upper_band_34_1.5:
        Output component; interpret its level or state using the Description and Formula above.
    vwt_lower_band_34_1.5:
        Output component; interpret its level or state using the Description and Formula above.
    vwt_upper_mid_34_1.5:
        Output component; interpret its level or state using the Description and Formula above.
    vwt_lower_mid_34_1.5:
        Output component; interpret its level or state using the Description and Formula above.
    vwt_trend_direction_34_1.5:
        Output component; interpret its level or state using the Description and Formula above.
    vwt_trend_state_34_1.5:
        Output component; interpret its level or state using the Description and Formula above.
    vwt_trend_changed_34_1.5:
        Output component; interpret its level or state using the Description and Formula above.
    vwt_trend_turned_bullish_34_1.5:
        Output component; interpret its level or state using the Description and Formula above.
    vwt_trend_turned_bearish_34_1.5:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['vwt_vwma_34_1.5', 'vwt_atr_34_1.5', 'vwt_upper_band_34_1.5', 'vwt_lower_band_34_1.5', 'vwt_upper_mid_34_1.5', 'vwt_lower_mid_34_1.5', 'vwt_trend_direction_34_1.5', 'vwt_trend_state_34_1.5', 'vwt_trend_changed_34_1.5', 'vwt_trend_turned_bullish_34_1.5', 'vwt_trend_turned_bearish_34_1.5']
    df[columns] = bta.volume_weighted_trend(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.volume_weighted_trend(df['high'], df['low'], df['close'], df['volume'])
    df['custom_vwt_vwma_34_1.5'] = result['vwt_vwma_34_1.5']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.volume_weighted_trend(df['high'], df['low'], df['close'], df['volume']).add_prefix('volume_weighted_trend_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'vwt_upper_band_34_1.5', 'vwt_lower_band_34_1.5']].dropna()

More info:
    - Pine logic from: interesting_pinescripts/volume_weighted_trend.pine
        - Pine behavior references consulted through Context7 (TradingView Pine Script docs).

## Vortex Indicator
Name:
    Vortex Indicator

Description:
    Vortex Indicator.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - drift (int): Controls the drift calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``vi_plus``, ``vi_minus``.

Column meaning + practical usage:
    vi_plus:
        Output component; interpret its level or state using the Description and Formula above.
    vi_minus:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['vi_plus', 'vi_minus']
    df[columns] = bta.vortex_indicator(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.vortex_indicator(df['high'], df['low'], df['close'])
    df['custom_vi_plus'] = result['vi_plus']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.vortex_indicator(df['high'], df['low'], df['close']).add_prefix('vortex_indicator_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'vi_plus']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Weighted Moving Average
Name:
    Weighted Moving Average

Description:
    Weighted Moving Average (WMA)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``wma``.

Column meaning + practical usage:
    wma:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['wma'] = bta.weighted_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.weighted_moving_average(df['close'])
    df['custom_weighted_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.weighted_moving_average(df['close']).rename('weighted_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.weighted_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'wma']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Wilders Moving Average
Name:
    Wilder's Moving Average (RMA)

Description:
    Wilder's Moving Average (RMA), also known as Smoothed Moving Average (SMMA)
        or Wilder's Smoothing, is a type of exponential moving average developed by
        J. Welles Wilder Jr. for use in his technical indicators (RSI, ATR, ADX).
        The RMA applies less weight to recent prices compared to standard EMA, resulting
        in a smoother line that is less responsive to short-term price fluctuations.

Formula:
    alpha = 1 / length
        RMA[0] = first observed value
        RMA[t] = alpha × Price[t] + (1 - alpha) × RMA[t-1]
        This is equivalent to an EMA with alpha = 1/length, or span = 2×length - 1.
        The recursive calculation starts at the first observation. Outputs
        are hidden until length valid observations exist. This differs from
        initializing with a simple average. Both adjusted and recursive
        exponential weighting use only current and past observations.
        Interpretation:
        - Trend Identification: Price above RMA suggests uptrend, below suggests downtrend
        - Smoothness: RMA is smoother than EMA with same period, slower to respond
        - Support/Resistance: Acts as dynamic support/resistance like other moving averages
        - Component Indicator: Foundation for RSI, ATR, ADX calculations

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``RMA_10``.

Column meaning + practical usage:
    RMA_10:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['RMA_10'] = bta.wilders_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.wilders_moving_average(df['close'])
    df['custom_wilders_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.wilders_moving_average(df['close']).rename('wilders_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.wilders_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'RMA_10']].dropna()

More info:
    J. Welles Wilder Jr., "New Concepts in Technical Trading Systems" (1978)

## Z Score Predictive Zones
Name:
    Z-Score Predictive Zones [AlgoPoint]

Description:
    Pine Script conversion of "Z-Score Predictive Zones [AlgoPoint]".
        The indicator builds a smoothed Z-Score oscillator and tracks qualified
        pivot reversals above/below configurable thresholds. It then averages recent
        reversal levels to create adaptive support/resistance zones in oscillator-space
        and reverse-engineered price-space bands for chart overlays.

        Key Features:
        - Smoothed Z-score oscillator via VWMA
        - Threshold-filtered pivot highs/lows (1-left, 1-right pivot logic)
        - Dynamic average reversal levels with bounded history depth
        - Reverse-engineered price bands from mean/stdev and zone levels
        - Long/short zone-entry signals and optional label Y-coordinates

        Based on TradingView script:
        "Z-Score Predictive Zones [AlgoPoint]"

Formula:
    - mean = SMA(close, length)
        - std_dev = STDEV(close, length, ddof=0)
        - raw_z = (close - mean) / std_dev
        - z_score = VWMA(raw_z, smooth)
        - Detect pivots with 1-left / 1-right logic, then keep threshold-qualified values:
        ph > +z_threshold, pl < -z_threshold
        - Maintain rolling reversal queues (size=history_depth) and use queue averages:
        avg_top_level, avg_bot_level
        - Convert zone levels to price space:
        mean + (zone_level * std_dev), with +/- zone_width extension
        - Signals:
        short when high crosses above resistance-low band,
        long when low crosses below support-high band.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - length (int): Primary lookback length. Default is 50.
    - smooth (int): Controls the smooth calculation. Default is 10.
    - history_depth (int): Controls the history depth calculation. Default is 25.
    - z_threshold (float): Controls the z threshold calculation. Default is 1.5.
    - zone_width (float): Controls the zone width calculation. Default is 0.5.
    - signal_atr_length (int): Controls the signal atr length calculation. Default is 30.
    - signal_atr_multiplier (float): Controls the signal atr multiplier calculation. Default is 0.8.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``zspz_z_score_50_10_25_1.5_0.5_30_0.8``, ``zspz_avg_top_level_50_10_25_1.5_0.5_30_0.8``, ``zspz_avg_bot_level_50_10_25_1.5_0.5_30_0.8``, ``zspz_top_zone_upper_50_10_25_1.5_0.5_30_0.8``, ``zspz_bot_zone_lower_50_10_25_1.5_0.5_30_0.8``, ``zspz_res_band_low_50_10_25_1.5_0.5_30_0.8``, ``zspz_res_band_high_50_10_25_1.5_0.5_30_0.8``, ``zspz_sup_band_high_50_10_25_1.5_0.5_30_0.8``, ``zspz_sup_band_low_50_10_25_1.5_0.5_30_0.8``, ``zspz_long_signal_50_10_25_1.5_0.5_30_0.8``, ``zspz_short_signal_50_10_25_1.5_0.5_30_0.8``, ``zspz_long_signal_y_50_10_25_1.5_0.5_30_0.8``, ``zspz_short_signal_y_50_10_25_1.5_0.5_30_0.8``.

Column meaning + practical usage:
    zspz_z_score_50_10_25_1.5_0.5_30_0.8:
        Output component; interpret its level or state using the Description and Formula above.
    zspz_avg_top_level_50_10_25_1.5_0.5_30_0.8:
        Output component; interpret its level or state using the Description and Formula above.
    zspz_avg_bot_level_50_10_25_1.5_0.5_30_0.8:
        Output component; interpret its level or state using the Description and Formula above.
    zspz_top_zone_upper_50_10_25_1.5_0.5_30_0.8:
        Output component; interpret its level or state using the Description and Formula above.
    zspz_bot_zone_lower_50_10_25_1.5_0.5_30_0.8:
        Output component; interpret its level or state using the Description and Formula above.
    zspz_res_band_low_50_10_25_1.5_0.5_30_0.8:
        Output component; interpret its level or state using the Description and Formula above.
    zspz_res_band_high_50_10_25_1.5_0.5_30_0.8:
        Output component; interpret its level or state using the Description and Formula above.
    zspz_sup_band_high_50_10_25_1.5_0.5_30_0.8:
        Output component; interpret its level or state using the Description and Formula above.
    zspz_sup_band_low_50_10_25_1.5_0.5_30_0.8:
        Output component; interpret its level or state using the Description and Formula above.
    zspz_long_signal_50_10_25_1.5_0.5_30_0.8:
        Output component; interpret its level or state using the Description and Formula above.
    zspz_short_signal_50_10_25_1.5_0.5_30_0.8:
        Output component; interpret its level or state using the Description and Formula above.
    zspz_long_signal_y_50_10_25_1.5_0.5_30_0.8:
        Output component; interpret its level or state using the Description and Formula above.
    zspz_short_signal_y_50_10_25_1.5_0.5_30_0.8:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['zspz_z_score_50_10_25_1.5_0.5_30_0.8', 'zspz_avg_top_level_50_10_25_1.5_0.5_30_0.8', 'zspz_avg_bot_level_50_10_25_1.5_0.5_30_0.8', 'zspz_top_zone_upper_50_10_25_1.5_0.5_30_0.8', 'zspz_bot_zone_lower_50_10_25_1.5_0.5_30_0.8', 'zspz_res_band_low_50_10_25_1.5_0.5_30_0.8', 'zspz_res_band_high_50_10_25_1.5_0.5_30_0.8', 'zspz_sup_band_high_50_10_25_1.5_0.5_30_0.8', 'zspz_sup_band_low_50_10_25_1.5_0.5_30_0.8', 'zspz_long_signal_50_10_25_1.5_0.5_30_0.8', 'zspz_short_signal_50_10_25_1.5_0.5_30_0.8', 'zspz_long_signal_y_50_10_25_1.5_0.5_30_0.8', 'zspz_short_signal_y_50_10_25_1.5_0.5_30_0.8']
    df[columns] = bta.z_score_predictive_zones(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.z_score_predictive_zones(df['high'], df['low'], df['close'], df['volume'])
    df['custom_zspz_z_score_50_10_25_1.5_0.5_30_0.8'] = result['zspz_z_score_50_10_25_1.5_0.5_30_0.8']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.z_score_predictive_zones(df['high'], df['low'], df['close'], df['volume']).add_prefix('z_score_predictive_zones_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'zspz_top_zone_upper_50_10_25_1.5_0.5_30_0.8', 'zspz_bot_zone_lower_50_10_25_1.5_0.5_30_0.8']].dropna()

More info:
    - Pine logic from: interesting_pinescripts/z-score_predictive_zones.pine
        - Pine behavior references consulted through Context7 (TradingView Pine Script v5 docs).

## Zero Exponential Moving Average
Name:
    Zero Exponential Moving Average (ZEMA)

Description:
    Applies the classic zero-lag EMA formula (2*EMA - EMA of EMA) to reduce lag relative
        to a standard exponential moving average.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for period. None is ignored. Both names must agree if set.
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 21.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``zema``.

Column meaning + practical usage:
    zema:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['zema'] = bta.zero_exponential_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.zero_exponential_moving_average(df['close'])
    df['custom_zero_exponential_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.zero_exponential_moving_average(df['close']).rename('zero_exponential_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.zero_exponential_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'zema']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Zero Lag Exponential Moving Average
Name:
    Zero Lag Exponential Moving Average (ZLEMA)

Description:
    EMA of a zero-lag adjusted price series `close + (close - close.shift(lag))`, where
        lag = (period - 1) / 2, yielding a more responsive moving average.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for period. None is ignored. Both names must agree if set.
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 21.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``zlema``.

Column meaning + practical usage:
    zlema:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['zlema'] = bta.zero_lag_exponential_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.zero_lag_exponential_moving_average(df['close'])
    df['custom_zero_lag_exponential_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.zero_lag_exponential_moving_average(df['close']).rename('zero_lag_exponential_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.zero_lag_exponential_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'zlema']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

# Utility

## Calculate Atr Stop Loss Take Profit
Name:
    Calculate ATR Stop-Loss and Take-Profit

Description:
    This function calculates take-profit, stop-loss, and entry price levels based on the
        Average True Range (ATR) indicator and trading signals. The ATR is a volatility indicator
        that measures market volatility by decomposing the entire range of an asset price for
        a specific period.
        The function identifies when a trade signal changes (e.g., from neutral to buy) and
        calculates appropriate risk management levels based on the current ATR value. It uses
        configurable multipliers to determine the distance from entry for stop-loss and take-profit.

        Using ATR for stop-loss and take-profit placement is a common volatility-based risk
        management technique. The ATR helps adapt these levels to current market conditions:
        - In volatile markets, the ATR increases, resulting in wider stops to avoid premature exits
        - In calm markets, the ATR decreases, allowing for tighter stops to lock in profits

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - signal_column (str): Controls the signal column calculation. Default is 'signal'.
    - atr_column (str): Controls the atr column calculation. Default is 'atr'.
    - atr_sl_mult (float): Controls the atr sl mult calculation. Default is 1.
    - atr_tp_mult (float): Controls the atr tp mult calculation. Default is 2.

Returns:
    pandas.DataFrame: Columns ``takeprofit``, ``stoploss``, and ``buyprice``.

Column meaning + practical usage:
    takeprofit:
        ATR-adjusted profit target set when a new buy signal appears.
    stoploss:
        ATR-adjusted protective stop set when a new buy signal appears.
    buyprice:
        Closing price recorded when a new buy signal appears.

Examples:
    import bamboo_ta as bta
    import numpy as np
    import pandas as pd
    working = df.copy()
    working['atr'] = (working['high'] - working['low']).rolling(14).mean()
    working['signal'] = np.where(working['close'].diff() >= 0, 'buy', 'sell')

    # Method 1: Direct multi-column assignment
    columns = ['takeprofit', 'stoploss', 'buyprice']
    df[columns] = bta.calculate_atr_stop_loss_take_profit(working)

    # Method 2: Named result and individual column access
    result = bta.calculate_atr_stop_loss_take_profit(working)
    df['custom_takeprofit'] = result['takeprofit']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.calculate_atr_stop_loss_take_profit(working).add_prefix('calculate_atr_stop_loss_take_profit_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'takeprofit']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Calculate Stop Loss Take Profit
Name:
    Calculate Stop-Loss and Take-Profit

Description:
    This function calculates dynamic stop-loss and take-profit levels based on recent price action
        and customizable trade signals. It implements a swing-based risk management approach that
        uses the lowest low (for long trades) or highest high (for short trades) within a lookback
        period to establish stop-loss levels. Take-profit levels are then calculated based on
        configurable reward-to-risk ratios.
        The function also tracks the status of trades, identifying when stop-loss or take-profit
        levels have been hit, and provides exit reason information.

        This implementation follows a common risk management practice in trading:
        - For long trades: Stop-loss is placed below a recent swing low
        - For short trades: Stop-loss is placed above a recent swing high
        - Take-profit is calculated as a multiple of the risk (the distance to stop-loss)
        This approach adapts to market conditions by using actual price swings rather than
        fixed percentages or arbitrary levels.

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - signal_column (str): Controls the signal column calculation. Default is 'trade_signal'.
    - long_trade_signal (str): Controls the long trade signal calculation. Default is 'long_trade'.
    - short_trade_signal (str): Controls the short trade signal calculation. Default is 'short_trade'.
    - no_trade_signal (str): Controls the no trade signal calculation. Default is 'no_trade'.
    - lookback_period (int): Controls the lookback period calculation. Default is 5.
    - long_reward_ratio (float): Controls the long reward ratio calculation. Default is 2.
    - short_reward_ratio (float): Controls the short reward ratio calculation. Default is 2.
    - buffer (float): Controls the buffer calculation. Default is 0.0.

Returns:
    pd.DataFrame: Columns ``stop_loss``, ``take_profit``, ``entry_price``, ``exit_reason``.

Column meaning + practical usage:
    stop_loss:
        Output component; interpret its level or state using the Description and Formula above.
    take_profit:
        Output component; interpret its level or state using the Description and Formula above.
    entry_price:
        Output component; interpret its level or state using the Description and Formula above.
    exit_reason:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd
    working_df = df.reset_index(drop=True)
    working_df['trade_signal'] = 'no_trade'
    working_df.loc[10, 'trade_signal'] = 'long_trade'
    columns = ['stop_loss', 'take_profit', 'entry_price', 'exit_reason']

    # Method 1: Return the standalone analysis table
    result = bta.calculate_stop_loss_take_profit(working_df)

    # Method 2: Access an individual output
    result = bta.calculate_stop_loss_take_profit(working_df)
    primary = result['stop_loss']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.

## Compounded Annual Growth Rate
Name:
    Compounded Annual Growth Rate (CAGR)

Description:
    Calculates the Compounded Annual Growth Rate (CAGR) which represents
        the mean annual growth rate of an investment over a specified time period
        longer than one year. It measures the smoothed rate of return as if the
        investment had grown at a steady rate annually.

        CAGR is a widely used metric to evaluate the performance of investments
        over time. It's particularly useful when comparing investments with
        different time horizons as it standardizes returns to an annual basis.
        The formula is:
        CAGR = (Ending Value / Beginning Value)^(1 / Years) - 1

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - column (str): Controls the column calculation. Default is 'close'.

Returns:
    pd.DataFrame: Columns ``cagr``.

Column meaning + practical usage:
    cagr:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.compounded_annual_growth_rate(df)

    # Method 2: Access an individual output
    result = bta.compounded_annual_growth_rate(df)
    primary = result['cagr']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.

## Consecutive Count
Name:
    Consecutive Count

Description:
    Calculates the average distance between non-zero elements in an array. Useful for
        measuring the cadence of trading signals, breakout events, or any binary series.

Parameters:
    - consecutive_diff (numpy.ndarray): Controls the consecutive diff calculation.

Returns:
    float: Calculated result described above.

Column meaning + practical usage:
    result:
        Calculated output described above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct call
    result = bta.consecutive_count(df['close'].to_numpy())

    # Method 2: Inspect or reuse the returned value
    result = bta.consecutive_count(df['close'].to_numpy())
    print(result)

More info:
    Repository-specific implementation; see this module for calculation details.

## Consecutive Higher Highs
Name:
    Consecutive Higher Highs

Description:
    Flags when a series prints consecutive higher highs. When ``as_count=True`` the
        indicator returns the running count of higher highs. Otherwise it emits 1 once
        `length` consecutive higher highs are observed.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - length (int): Primary lookback length. Default is 2.
    - as_count (bool): Controls the as count calculation. Default is False.
    - column_name (str): Controls the column name calculation. Default is 'high'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``consec_higher_high_2``.

Column meaning + practical usage:
    consec_higher_high_2:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['consec_higher_high_2'] = bta.consecutive_higher_highs(df['high'])

    # Method 2: Named result and custom column
    result = bta.consecutive_higher_highs(df['high'])
    df['custom_consecutive_higher_highs'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.consecutive_higher_highs(df['high']).rename('consecutive_higher_highs_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'consec_higher_high_2']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Consecutive Lower Lows
Name:
    Consecutive Lower Lows

Description:
    Flags periods where a series prints consecutive lower lows. When `as_count=True`
        the function returns the current streak length, otherwise it emits a 1 when
        the streak reaches `length`.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - low (pandas.Series): Low prices.
    - length (int): Primary lookback length. Default is 2.
    - as_count (bool): Controls the as count calculation. Default is False.
    - column_name (str): Controls the column name calculation. Default is 'low'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``consec_lower_low_2``.

Column meaning + practical usage:
    consec_lower_low_2:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['consec_lower_low_2'] = bta.consecutive_lower_lows(df['low'])

    # Method 2: Named result and custom column
    result = bta.consecutive_lower_lows(df['low'])
    df['custom_consecutive_lower_lows'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.consecutive_lower_lows(df['low']).rename('consecutive_lower_lows_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'consec_lower_low_2']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Cross
Name:
    Cross Indicator

Description:
    Determines when one series crosses above or below another series.
        This creates a binary indicator (or boolean) that can be used for
        generating signals or conditions in trading strategies.

        Crossovers are one of the most fundamental signals in technical analysis.
        They occur when one series (like a faster moving average) crosses either above or below
        another series (like a slower moving average). Crossing above is typically
        considered a bullish signal, while crossing below is typically a bearish signal.
        This function detects the exact point of crossing, which marks a change in direction
        or momentum. It returns 1 (or True) only at the candle where the crossing occurs.

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - column_a (str): Controls the column a calculation.
    - column_b (str): Controls the column b calculation.
    - direction (str): Controls the direction calculation. Default is 'above'.
    - as_int (bool): Controls the as int calculation. Default is True.

Returns:
    pd.DataFrame: Columns ``close_xa_close``.

Column meaning + practical usage:
    close_xa_close:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['close_xa_close']
    df[columns] = bta.cross(df, 'close', 'close')

    # Method 2: Named result and individual column access
    result = bta.cross(df, 'close', 'close')
    df['custom_close_xa_close'] = result['close_xa_close']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.cross(df, 'close', 'close').add_prefix('cross_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'close_xa_close']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Cross Value
Name:
    Cross Value Indicator

Description:
    Determines when a series crosses above or below a specified constant value.
        This creates a binary indicator (or boolean) that can be used for
        generating signals or conditions in trading strategies.

        Value crossovers are fundamental signals in technical analysis.
        They occur when a series (like price or an oscillator) crosses either above or below
        a specific threshold or level. For example, RSI crossing above 70 or below 30,
        or price crossing above/below a key price level.
        This function detects the exact point of crossing, which marks a change in direction
        or momentum relative to the specified value. It returns 1 (or True) only at the
        candle where the crossing occurs.

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - column (str): Controls the column calculation.
    - value (float): Controls the value calculation.
    - direction (str): Controls the direction calculation. Default is 'above'.
    - as_int (bool): Controls the as int calculation. Default is True.

Returns:
    pd.DataFrame: Columns ``close_xav_4285.08``.

Column meaning + practical usage:
    close_xav_4285.08:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['close_xav_4285.08']
    df[columns] = bta.cross_value(df, 'close', 4285.08)

    # Method 2: Named result and individual column access
    result = bta.cross_value(df, 'close', 4285.08)
    df['custom_close_xav_4285.08'] = result['close_xav_4285.08']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.cross_value(df, 'close', 4285.08).add_prefix('cross_value_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'close_xav_4285.08']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Cumulative Return
Name:
    Cumulative Return

Description:
    Measures total return relative to the first observation. Expressed as
        ``(close / close_0 - 1) * scalar`` so the result reflects percentage gain
        when scalar=100.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - scalar (float): Controls the scalar calculation. Default is 100.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``cumulative_return``.

Column meaning + practical usage:
    cumulative_return:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['cumulative_return'] = bta.cumulative_return(df['close'])

    # Method 2: Named result and custom column
    result = bta.cumulative_return(df['close'])
    df['custom_cumulative_return'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.cumulative_return(df['close']).rename('cumulative_return_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.cumulative_return()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'cumulative_return']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Daily Log Return
Name:
    Daily Log Return

Description:
    Daily Log Return calculates the continuously compounded return between consecutive
        observations, i.e., ln(Pt / Pt-1). This representation is additive across time,
        making it convenient for statistical analysis, and is typically scaled by 100 to
        express the change as a percentage.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - percent (bool): Controls the percent calculation. Default is True.
    - scalar (float): Controls the scalar calculation. Default is 100.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``daily_log_return``.

Column meaning + practical usage:
    daily_log_return:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['daily_log_return'] = bta.daily_log_return(df['close'])

    # Method 2: Named result and custom column
    result = bta.daily_log_return(df['close'])
    df['custom_daily_log_return'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.daily_log_return(df['close']).rename('daily_log_return_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.daily_log_return()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'daily_log_return']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Daily Return
Name:
    Daily Return

Description:
    Daily Return (also known as simple return) calculates the percentage change in price
        between consecutive periods. It's a fundamental measure that shows how much an
        instrument has gained or lost over a single period, expressed relative to the
        previous price.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - percent (bool): Controls the percent calculation. Default is True.
    - scalar (float): Controls the scalar calculation. Default is 100.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``daily_return``.

Column meaning + practical usage:
    daily_return:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['daily_return'] = bta.daily_return(df['close'])

    # Method 2: Named result and custom column
    result = bta.daily_return(df['close'])
    df['custom_daily_return'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.daily_return(df['close']).rename('daily_return_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.daily_return()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'daily_return']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Drawdown
Name:
    Drawdown

Description:
    Calculates peak-to-trough drawdowns in absolute, percentage, and log space. The
        running maximum is used as the reference for each period.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``drawdown``, ``drawdown_pct``, ``drawdown_log``.

Column meaning + practical usage:
    drawdown:
        Output component; interpret its level or state using the Description and Formula above.
    drawdown_pct:
        Output component; interpret its level or state using the Description and Formula above.
    drawdown_log:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['drawdown', 'drawdown_pct', 'drawdown_log']
    df[columns] = bta.drawdown(df['close'])

    # Method 2: Named result and individual column access
    result = bta.drawdown(df['close'])
    df['custom_drawdown'] = result['drawdown']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.drawdown(df['close']).add_prefix('drawdown_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.drawdown()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'drawdown']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Drop Na
Name:
    Drop NA

Description:
    This utility function cleans a DataFrame by removing rows with NaN values and
        handling problematic values in numeric columns. It addresses three common issues
        in financial data:
        1. NaN (Not a Number) values which can cause calculation errors
        2. Extremely large values that might cause overflow issues in calculations
        3. Zero values which can cause division by zero errors in certain calculations
        The function is particularly useful as a pre-processing step before applying
        technical indicators or conducting analysis.

        Data cleaning is a critical step in any data analysis workflow. In financial
        time series data, missing values, zeros, and extremely large values can lead
        to errors or misleading results in technical indicators.
        This function uses a threshold of e^709 (approximately 8.22e+307) to identify
        extremely large values, which is close to the largest finite floating-point
        number in Python.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.

Returns:
    pd.DataFrame: A filtered copy with the same columns as the input and rows
    containing missing or infinite numeric values removed.

Column meaning + practical usage:
    date:
        Output component; interpret its level or state using the Description and Formula above.
    open:
        Output component; interpret its level or state using the Description and Formula above.
    high:
        Output component; interpret its level or state using the Description and Formula above.
    low:
        Output component; interpret its level or state using the Description and Formula above.
    close:
        Output component; interpret its level or state using the Description and Formula above.
    volume:
        Output component; interpret its level or state using the Description and Formula above.
    signal:
        Output component; interpret its level or state using the Description and Formula above.
    trade_signal:
        Output component; interpret its level or state using the Description and Formula above.
    indicator_col:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return a transformed or filtered DataFrame
    result = bta.drop_na(df)

    # Method 2: Inspect preserved columns and rows
    result = bta.drop_na(df)
    print(result.columns.tolist())
    print(result.tail())

    # Practical usage: continue with the returned table
    working_df = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.

## Entropy
Name:
    Entropy

Description:
    Entropy Indicator

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - length (int): Primary lookback length. Default is 10.
    - base (float): Controls the base calculation. Default is 2.0.
    - column (str): Controls the column calculation. Default is 'close'.

Returns:
    pd.DataFrame: Columns ``entropy``.

Column meaning + practical usage:
    entropy:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['entropy']
    df[columns] = bta.entropy(df)

    # Method 2: Named result and individual column access
    result = bta.entropy(df)
    df['custom_entropy'] = result['entropy']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.entropy(df).add_prefix('entropy_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'entropy']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Error Function
Name:
    Error Function (erf)

Description:
    Applies the error function (erf) to rolling standardized values of a price series.
        The error function, also called the Gauss error function, is a special function
        of sigmoid shape that occurs in probability, statistics, and partial differential
        equations. It is defined as:
        erf(x) = (2/√π) ∫(0 to x) e^(-t²) dt
        In this implementation, we:
        1. Take a rolling window of the specified length
        2. Standardize the latest value in the window
        3. Apply the error function to this standardized value
        This provides a measure of how many standard deviations the current price
        is from the mean, transformed through the erf function to range between -1 and 1.

        https://en.wikipedia.org/wiki/Error_function

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - length (int): Primary lookback length. Default is 30.
    - min_periods (int): Controls the min periods calculation. Default is None.
    - column (str): Controls the column calculation. Default is 'close'.

Returns:
    pd.DataFrame: Columns ``erf_30``.

Column meaning + practical usage:
    erf_30:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['erf_30']
    df[columns] = bta.error_function(df)

    # Method 2: Named result and individual column access
    result = bta.error_function(df)
    df['custom_erf_30'] = result['erf_30']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.error_function(df).add_prefix('error_function_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'erf_30']].dropna()

More info:
    https://en.wikipedia.org/wiki/Error_function

## Exhaustion Candles
Name:
    Exhaustion Candles

Description:
    This function calculates values for dynamically adjusting exhaustion bands based on
        the average consecutive length of price movements in the same direction. It helps
        identify potential price exhaustion points where trends might reverse.
        The function analyzes the pattern of consecutive up and down price movements within
        a specified window and calculates quality values that can be used to set dynamic
        band widths for detecting exhaustion points.

        Exhaustion is a market condition where a trend has extended for so long that it
        becomes unsustainable and is likely to reverse. This function helps identify
        such points by calculating values based on the consistency and length of price
        movements in a particular direction.

Parameters:
    - length (optional): Alias for window. None is ignored. Both names must agree if set.
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - window (int): Controls the window calculation. Default is 1.
    - multiplier (int): Controls the multiplier calculation. Default is 1.

Returns:
    tuple: Columns ``result_1``, ``result_2``.

Column meaning + practical usage:
    result_1:
        Output component; interpret its level or state using the Description and Formula above.
    result_2:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Unpack the returned components
    result_1, result_2 = bta.exhaustion_candles(df)

    # Method 2: Inspect each component independently
    result_1, result_2 = bta.exhaustion_candles(df)
    print(result_1[-5:])
    print(result_2[-5:])

More info:
    Repository-specific implementation; see this module for calculation details.

## Exhaustion Lengths
Name:
    Exhaustion Lengths

Description:
    This function calculates the average distances between price peaks and valleys
        to help determine appropriate lengths for exhaustion bands. It identifies relative
        maxima in the 'high' prices and relative minima in the 'low' prices, then calculates
        the average distance between consecutive peaks and valleys, plus their standard
        deviations.
        These values can be used to dynamically adjust exhaustion bands based on the
        natural cycles present in the price data.

        Price action often follows cyclical patterns where peaks and troughs occur at
        somewhat regular intervals. By measuring the average distance between these
        extremes, traders can better calibrate indicators to match the natural rhythm
        of the market being analyzed.
        The function uses scipy's argrelextrema to find local maxima and minima in the
        price series, then calculates statistics about their spacing.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.

Returns:
    tuple: Columns ``result_1``, ``result_2``.

Column meaning + practical usage:
    result_1:
        Output component; interpret its level or state using the Description and Formula above.
    result_2:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Unpack the returned components
    result_1, result_2 = bta.exhaustion_lengths(df)

    # Method 2: Inspect each component independently
    result_1, result_2 = bta.exhaustion_lengths(df)
    print(result_1)
    print(result_2)

More info:
    Repository-specific implementation; see this module for calculation details.

## Filter By Dates
Name:
    Filter DataFrame by Specific Dates

Description:
    Filters a DataFrame to include only data from specific dates provided in a list.
        This is useful for extracting data points from particular days of interest,
        such as earnings announcement days, economic event days, or specific trading days.

        This function allows selective extraction of data points when you're interested
        in analyzing specific events or dates rather than continuous periods. The function
        accepts either a single date string or a list of date strings.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - dates (str | List[str]): Controls the dates calculation.

Returns:
    pd.DataFrame: A filtered copy with the same columns as the input. If none
    of the requested dates exist, the original rows are returned.

Column meaning + practical usage:
    date:
        Output component; interpret its level or state using the Description and Formula above.
    open:
        Output component; interpret its level or state using the Description and Formula above.
    high:
        Output component; interpret its level or state using the Description and Formula above.
    low:
        Output component; interpret its level or state using the Description and Formula above.
    close:
        Output component; interpret its level or state using the Description and Formula above.
    volume:
        Output component; interpret its level or state using the Description and Formula above.
    signal:
        Output component; interpret its level or state using the Description and Formula above.
    trade_signal:
        Output component; interpret its level or state using the Description and Formula above.
    indicator_col:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd
    selected_dates = [df.index[0], df.index[-1]]

    # Method 1: Return a transformed or filtered DataFrame
    result = bta.filter_by_dates(df, selected_dates)

    # Method 2: Inspect preserved columns and rows
    result = bta.filter_by_dates(df, selected_dates)
    print(result.columns.tolist())
    print(result.tail())

    # Practical usage: continue with the returned table
    working_df = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.

## First Crossed Above Second
Name:
    First Crossed Above Second

Description:
    This function checks if the first series crosses above the second series.
        It returns a boolean series where True indicates the exact candle where
        the crossover occurred. This is useful for generating trading signals
        based on indicator crossovers.
        The function performs a vectorized comparison, making it efficient for
        large datasets.

        In technical analysis, crossovers often indicate potential trading signals.
        For example, when a faster moving average crosses above a slower moving average,
        it may indicate a bullish signal.

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - series1 (pandas.Series): Controls the series1 calculation.
    - series2 (pandas.Series): Controls the series2 calculation.

Returns:
    pd.Series: Values named ``first_crossed_above_second``.

Column meaning + practical usage:
    first_crossed_above_second:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['first_crossed_above_second'] = bta.first_crossed_above_second(df['close'], df['open'])

    # Method 2: Named result and custom column
    result = bta.first_crossed_above_second(df['close'], df['open'])
    df['custom_first_crossed_above_second'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.first_crossed_above_second(df['close'], df['open']).rename('first_crossed_above_second_joined')
    df = df.join(joined)

    # Practical usage: select rows where the bullish crossover occurs
    bullish_crosses = df.loc[df['first_crossed_above_second']]

More info:
    Repository-specific implementation; see this module for calculation details.

## First Crossed Below Second
Name:
    First Crossed Below Second

Description:
    This function checks if the first series crosses below the second series.
        It returns a boolean series where True indicates the exact candle where
        the crossover occurred. This is useful for generating trading signals
        based on indicator crossovers.
        The function performs a vectorized comparison, making it efficient for
        large datasets.

        In technical analysis, crossovers often indicate potential trading signals.
        For example, when a faster moving average crosses below a slower moving average,
        it may indicate a bearish signal.

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - series1 (pandas.Series): Controls the series1 calculation.
    - series2 (pandas.Series): Controls the series2 calculation.

Returns:
    pd.Series: Values named ``first_crossed_below_second``.

Column meaning + practical usage:
    first_crossed_below_second:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['first_crossed_below_second'] = bta.first_crossed_below_second(df['close'], df['open'])

    # Method 2: Named result and custom column
    result = bta.first_crossed_below_second(df['close'], df['open'])
    df['custom_first_crossed_below_second'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.first_crossed_below_second(df['close'], df['open']).rename('first_crossed_below_second_joined')
    df = df.join(joined)

    # Practical usage: select rows where the bearish crossover occurs
    bearish_crosses = df.loc[df['first_crossed_below_second']]

More info:
    Repository-specific implementation; see this module for calculation details.

## Geometric Mean
Name:
    Geometric Mean

Description:
    Rolling geometric mean with compatibility for zero values (adds +1 when zeros
        occur in the window, mirroring the legacy implementation).

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - min_periods (int | None): Controls the min periods calculation. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``gmean_30``.

Column meaning + practical usage:
    gmean_30:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['gmean_30'] = bta.geometric_mean(df['close'])

    # Method 2: Named result and custom column
    result = bta.geometric_mean(df['close'])
    df['custom_geometric_mean'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.geometric_mean(df['close']).rename('geometric_mean_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.geometric_mean()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'gmean_30']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Get Min Max
Name:
    Get Min Max

Description:
    This utility function compares two data series element by element and returns
        either the minimum or maximum value at each position, depending on the specified
        function parameter.
        It's particularly useful when you need to create support/resistance lines,
        determine price extremes, or compare different indicators.

        This function uses NumPy's efficient array operations to quickly process
        large datasets without loops.

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - series1 (pandas.Series): Controls the series1 calculation.
    - series2 (pandas.Series): Controls the series2 calculation.
    - function (str): Controls the function calculation. Default is 'min'.

Returns:
    pd.Series: Values named ``get_min_max``.

Column meaning + practical usage:
    get_min_max:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['get_min_max'] = bta.get_min_max(df['close'], df['open'])

    # Method 2: Named result and custom column
    result = bta.get_min_max(df['close'], df['open'])
    df['custom_get_min_max'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.get_min_max(df['close'], df['open']).rename('get_min_max_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'get_min_max']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Indicator Mixin
Utility mixin class for indicator calculations.

## Is Above
Name:
    Is Above Indicator

Description:
    Determines whether values in one series are greater than or equal to
        values in another series. This creates a binary indicator (or boolean) that
        can be used for generating signals or conditions in trading strategies.

        This indicator is useful for identifying when one indicator or price series
        crosses above another, which is often used as a bullish signal in technical analysis.
        Common applications include when a fast moving average crosses above a slow moving
        average, or when price crosses above a key indicator level.

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - column_a (str): Controls the column a calculation.
    - column_b (str): Controls the column b calculation.
    - as_int (bool): Controls the as int calculation. Default is True.

Returns:
    pd.DataFrame: Columns ``close_above_close``.

Column meaning + practical usage:
    close_above_close:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['close_above_close']
    df[columns] = bta.is_above(df, 'close', 'close')

    # Method 2: Named result and individual column access
    result = bta.is_above(df, 'close', 'close')
    df['custom_close_above_close'] = result['close_above_close']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.is_above(df, 'close', 'close').add_prefix('is_above_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'close_above_close']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Is Above Value
Name:
    Is Above Value Indicator

Description:
    Determines whether values in a series are greater than or equal to
        a specified constant value. This creates a binary indicator (or boolean) that
        can be used for generating signals or conditions in trading strategies.

        This indicator is useful for identifying when a price or indicator exceeds a certain
        threshold or level, which can be used for breakout detection, overbought/oversold
        conditions, or other trading signals. It's simpler than comparing two series when
        one of the values is constant.

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - column (str): Controls the column calculation.
    - value (float): Controls the value calculation.
    - as_int (bool): Controls the as int calculation. Default is True.

Returns:
    pd.DataFrame: Columns ``close_above_4285_08``.

Column meaning + practical usage:
    close_above_4285_08:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['close_above_4285_08']
    df[columns] = bta.is_above_value(df, 'close', 4285.08)

    # Method 2: Named result and individual column access
    result = bta.is_above_value(df, 'close', 4285.08)
    df['custom_close_above_4285_08'] = result['close_above_4285_08']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.is_above_value(df, 'close', 4285.08).add_prefix('is_above_value_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'close_above_4285_08']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Is Below
Name:
    Is Below Indicator

Description:
    Determines whether values in one series are less than or equal to
        values in another series. This creates a binary indicator (or boolean) that
        can be used for generating signals or conditions in trading strategies.

        This indicator is useful for identifying when one indicator or price series
        falls below another, which is often used as a bearish signal in technical analysis.
        Common applications include when a fast moving average crosses below a slow moving
        average, or when price falls below a key support level or indicator.

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - column_a (str): Controls the column a calculation.
    - column_b (str): Controls the column b calculation.
    - as_int (bool): Controls the as int calculation. Default is True.

Returns:
    pd.DataFrame: Columns ``close_below_close``.

Column meaning + practical usage:
    close_below_close:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['close_below_close']
    df[columns] = bta.is_below(df, 'close', 'close')

    # Method 2: Named result and individual column access
    result = bta.is_below(df, 'close', 'close')
    df['custom_close_below_close'] = result['close_below_close']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.is_below(df, 'close', 'close').add_prefix('is_below_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'close_below_close']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Is Below Value
Name:
    Is Below Value Indicator

Description:
    Determines whether values in a series are less than or equal to
        a specified constant value. This creates a binary indicator (or boolean) that
        can be used for generating signals or conditions in trading strategies.

        This indicator is useful for identifying when a price or indicator falls below a certain
        threshold or level, which can be used for breakdown detection, overbought/oversold
        conditions, or other trading signals. It's simpler than comparing two series when
        one of the values is constant.

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - column (str): Controls the column calculation.
    - value (float): Controls the value calculation.
    - as_int (bool): Controls the as int calculation. Default is True.

Returns:
    pd.DataFrame: Columns ``close_below_4285_08``.

Column meaning + practical usage:
    close_below_4285_08:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['close_below_4285_08']
    df[columns] = bta.is_below_value(df, 'close', 4285.08)

    # Method 2: Named result and individual column access
    result = bta.is_below_value(df, 'close', 4285.08)
    df['custom_close_below_4285_08'] = result['close_below_4285_08']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.is_below_value(df, 'close', 4285.08).add_prefix('is_below_value_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'close_below_4285_08']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Kurtosis
Name:
    Kurtosis

Description:
    Rolling kurtosis (tail heaviness) computed over a sliding window.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - min_periods (int | None): Controls the min periods calculation. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``kurtosis``.

Column meaning + practical usage:
    kurtosis:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['kurtosis'] = bta.kurtosis(df['close'])

    # Method 2: Named result and custom column
    result = bta.kurtosis(df['close'])
    df['custom_kurtosis'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.kurtosis(df['close']).rename('kurtosis_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.kurtosis()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'kurtosis']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Linear Decay
Name:
    Linear Decay

Description:
    A utility function that calculates a linear decay from a starting value to an ending value
        over a specified time period. The decay begins after the start_time and reaches the end value
        at end_time. This is particularly useful for time-based parameter adjustments in trading
        strategies, such as gradually reducing position sizes, dynamically adjusting stop-loss levels,
        or implementing time-based risk management.

        Linear decay follows the equation:
        value = start - (start-end)/(end_time-start_time) * (current_time-start_time)
        The function ensures that:
        1. Decay starts only after start_time (returns start value before that)
        2. Value never goes below the end value

Parameters:
    - start (float): Controls the start calculation.
    - end (float): Controls the end calculation.
    - start_time (int): Controls the start time calculation.
    - end_time (int): Controls the end time calculation.
    - trade_time (int): Controls the trade time calculation.

Returns:
    float: Calculated result described above.

Column meaning + practical usage:
    result:
        Calculated output described above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct call
    result = bta.linear_decay(100.0, 0.0, 0, 10, 5)

    # Method 2: Inspect or reuse the returned value
    result = bta.linear_decay(100.0, 0.0, 0, 10, 5)
    print(result)

More info:
    Repository-specific implementation; see this module for calculation details.

## Linear Growth
Name:
    Linear Growth

Description:
    A utility function that calculates a linear growth from a starting value to an ending value
        over a specified time period. The growth begins after the start_time and reaches the end value
        at end_time. This is particularly useful for time-based parameter adjustments in trading
        strategies, such as gradually increasing position sizes, dynamically adjusting take-profit levels,
        or implementing time-based risk management.

        Linear growth follows the equation:
        value = start + (end-start)/(end_time-start_time) * (current_time-start_time)
        The function ensures that:
        1. Growth starts only after start_time (returns start value before that)
        2. Value never exceeds the end value

Parameters:
    - start (float): Controls the start calculation.
    - end (float): Controls the end calculation.
    - start_time (int): Controls the start time calculation.
    - end_time (int): Controls the end time calculation.
    - trade_time (int): Controls the trade time calculation.

Returns:
    float: Calculated result described above.

Column meaning + practical usage:
    result:
        Calculated output described above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct call
    result = bta.linear_growth(0.0, 100.0, 0, 10, 5)

    # Method 2: Inspect or reuse the returned value
    result = bta.linear_growth(0.0, 100.0, 0, 10, 5)
    print(result)

More info:
    Repository-specific implementation; see this module for calculation details.

## Linear Regression Slope
Name:
    Linear Regression Slope

Description:
    Implements the UCSgears Linear Regression Slope indicator (TradingView) with a
        regression curve, slope, EMA smoothing, signal SMA, and trend states.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - curve_length (int): Controls the curve length calculation. Default is 50.
    - slope_length (int): Controls the slope length calculation. Default is 5.
    - signal_length (int): Controls the signal length calculation. Default is 13.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``lrs``, ``slrs``, ``alrs``, ``trend``.

Column meaning + practical usage:
    lrs:
        Output component; interpret its level or state using the Description and Formula above.
    slrs:
        Output component; interpret its level or state using the Description and Formula above.
    alrs:
        Output component; interpret its level or state using the Description and Formula above.
    trend:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['lrs', 'slrs', 'alrs', 'trend']
    df[columns] = bta.linear_regression_slope(df['close'])

    # Method 2: Named result and individual column access
    result = bta.linear_regression_slope(df['close'])
    df['custom_lrs'] = result['lrs']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.linear_regression_slope(df['close']).add_prefix('linear_regression_slope_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.linear_regression_slope()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'lrs']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Log Geometric Mean
Name:
    Logarithmic Geometric Mean

Description:
    Computes ``exp(mean(log(x))) - 1`` over a rolling window. Matches the legacy
        zero-adjusted behavior by adding 1 when zeros are present.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - min_periods (int | None): Controls the min periods calculation. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``log_gmean_30``.

Column meaning + practical usage:
    log_gmean_30:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['log_gmean_30'] = bta.log_geometric_mean(df['close'])

    # Method 2: Named result and custom column
    result = bta.log_geometric_mean(df['close'])
    df['custom_log_geometric_mean'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.log_geometric_mean(df['close']).rename('log_geometric_mean_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.log_geometric_mean()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'log_gmean_30']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Log Return
Name:
    Log Return

Description:
    Computes logarithmic returns for a price series. With ``cumulative=False`` the
        function calculates period-over-period returns: ln(Pt / Pt-length). With
        ``cumulative=True`` it measures the compounded return versus the first observation.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 1.
    - cumulative (bool): Controls the cumulative calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``log_return``.

Column meaning + practical usage:
    log_return:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['log_return'] = bta.log_return(df['close'])

    # Method 2: Named result and custom column
    result = bta.log_return(df['close'])
    df['custom_log_return'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.log_return(df['close']).rename('log_return_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.log_return()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'log_return']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Mean Absolute Deviation
Name:
    Mean Absolute Deviation

Description:
    Computes the rolling mean absolute deviation, a robust measure of dispersion.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - min_periods (int | None): Controls the min periods calculation. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``mad``.

Column meaning + practical usage:
    mad:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['mad'] = bta.mean_absolute_deviation(df['close'])

    # Method 2: Named result and custom column
    result = bta.mean_absolute_deviation(df['close'])
    df['custom_mean_absolute_deviation'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.mean_absolute_deviation(df['close']).rename('mean_absolute_deviation_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.mean_absolute_deviation()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'mad']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Median
Name:
    Rolling Median

Description:
    Calculates the rolling median, which is less sensitive to outliers than the mean.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - min_periods (int | None): Controls the min periods calculation. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``median``.

Column meaning + practical usage:
    median:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['median'] = bta.median(df['close'])

    # Method 2: Named result and custom column
    result = bta.median(df['close'])
    df['custom_median'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.median(df['close']).rename('median_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.median()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'median']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Month To Date
Name:
    Month-to-Date Filter

Description:
    Filters a DataFrame to include only data from the beginning of the current month
        to the present. This is useful for analyzing performance or trends within the
        current month.

        Month-to-date (MTD) is a period starting from the beginning of the current calendar
        month and continuing up to the present day. MTD information is useful for analyzing
        short-term business trends or comparing performance to previous months.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.

Returns:
    pandas.DataFrame: A filtered copy with the same columns as the input and
    rows from the current calendar month. If no rows match, all rows are returned.

Column meaning + practical usage:
    result:
        Calculated output described above.

Examples:
    import bamboo_ta as bta
    import pandas as pd
    dated_df = df.copy()
    dated_df.index = pd.to_datetime(dated_df.index)

    # Method 1: Return a transformed or filtered DataFrame
    result = bta.month_to_date(dated_df)

    # Method 2: Inspect preserved columns and rows
    result = bta.month_to_date(dated_df)
    print(result.columns.tolist())
    print(result.tail())

    # Practical usage: continue with the returned table
    working_df = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.

## Overbought Oversold
Name:
    Overbought/Oversold (OBOS) Indicator

Description:
    This function analyzes an oscillator-type indicator (like RSI, Stochastic, etc.)
        and categorizes market conditions as overbought, oversold, or in trigger states.
        It not only identifies when the indicator is currently in extreme territory but
        also detects when the indicator has recently been in extreme territory but has
        now returned to neutral levels - these are the "trigger" conditions that often
        represent good entry points.

        Oscillator indicators typically fluctuate between fixed boundaries (often 0-100)
        and help identify market extremes. Values above a certain threshold (e.g., 70-80)
        suggest overbought conditions, while values below another threshold (e.g., 20-30)
        suggest oversold conditions.
        The "trigger" conditions identified by this function are particularly valuable
        as they often represent potential reversal points with better risk/reward ratios
        than entering during extreme readings.

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - indicator_col (str): Controls the indicator col calculation.
    - overbought_value (float): Controls the overbought value calculation. Default is 75.
    - oversold_value (float): Controls the oversold value calculation. Default is 30.
    - previous_rows (int): Controls the previous rows calculation. Default is 5.

Returns:
    pd.Series: Values named ``obos_condition``.

Column meaning + practical usage:
    obos_condition:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['obos_condition'] = bta.overbought_oversold(df, 'close')

    # Method 2: Named result and custom column
    result = bta.overbought_oversold(df, 'close')
    df['custom_overbought_oversold'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.overbought_oversold(df, 'close').rename('overbought_oversold_joined')
    df = df.join(joined)

    # Practical usage: inspect the distribution of overbought/oversold states
    state_counts = df['obos_condition'].value_counts(dropna=False)

More info:
    Repository-specific implementation; see this module for calculation details.

## Pascals Triangle
Name:
    Pascal's Triangle

Description:
    Generates a row of Pascal's Triangle, optionally weighted or inverse weighted.
        Pascal's Triangle is a triangular array of binomial coefficients, where each number
        is the sum of the two numbers directly above it. It has numerous applications in
        mathematics, particularly in combinatorics, probability, and algebra.
        This implementation can generate:
        1. The raw values of a specific row of Pascal's Triangle
        2. A weighted version where each value is divided by the sum of all values in the row
        3. An inverse weighted version (1 - weighted value)

        https://en.wikipedia.org/wiki/Pascal%27s_triangle

Parameters:
    - n (int): Controls the n calculation. Default is 4.
    - weighted (bool): Controls the weighted calculation. Default is False.
    - inverse (bool): Controls the inverse calculation. Default is False.

Returns:
    pd.DataFrame: Columns ``pascal``.

Column meaning + practical usage:
    pascal:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.pascals_triangle()

    # Method 2: Access an individual output
    result = bta.pascals_triangle()
    primary = result['pascal']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    https://en.wikipedia.org/wiki/Pascal%27s_triangle

## Percent Return
Name:
    Percent Return

Description:
    Calculates either period-over-period percentage returns or cumulative returns
        relative to the first observation.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 1.
    - cumulative (bool): Controls the cumulative calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``percent_return``.

Column meaning + practical usage:
    percent_return:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['percent_return'] = bta.percent_return(df['close'])

    # Method 2: Named result and custom column
    result = bta.percent_return(df['close'])
    df['custom_percent_return'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.percent_return(df['close']).rename('percent_return_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.percent_return()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'percent_return']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Populate Leledc Major Minor
Name:
    Populate LELEDC Major and Minor

Description:
    LELEDC (Length and Extreme for Low Exhaustion and Determining Cycle) is an
        indicator system that identifies potential exhaustion points in price action.
        This function calculates both major and minor cycle signals based on quality
        parameters and specific price patterns.
        The major cycle identifies significant trend changes while the minor cycle
        identifies smaller retracements and continuations within the larger trend.
        LELEDC is particularly useful for identifying potential reversal points and
        for determining market cycles.

        The algorithm tracks consecutive movements in a specific direction and generates
        signals when price makes an extreme move (new high/low) after a sufficient number
        of consecutive moves in one direction, combined with a reversal candle pattern.
        Major signals (1/-1) indicate potential significant trend changes.
        Minor signals (1/-1) indicate smaller retracements or continuation patterns.
        Rows and quality arrays are read in positional order. Each extreme requires
        a full window of prior bars, excluding the current bar. The result preserves
        the original index, including repeated labels.

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - maj_qual (numpy.ndarray): Controls the maj qual calculation.
    - min_qual (numpy.ndarray): Controls the min qual calculation.
    - maj_len (int): Controls the maj len calculation.
    - min_len (int): Controls the min len calculation.

Returns:
    pandas.DataFrame: Columns ``leledc_major`` and ``leledc_minor``.

Column meaning + practical usage:
    leledc_major:
        Persistent major-cycle direction, where 1 is bullish and -1 is bearish.
    leledc_minor:
        One-bar minor exhaustion signal, where 1 is bullish and -1 is bearish.

Examples:
    import bamboo_ta as bta
    import numpy as np
    import pandas as pd
    major_quality = np.full(len(df), 6, dtype=int)
    minor_quality = np.full(len(df), 5, dtype=int)

    # Method 1: Return the standalone analysis table
    result = bta.populate_leledc_major_minor(
        df, major_quality, minor_quality, maj_len=20, min_len=10
    )

    # Method 2: Access an individual output
    result = bta.populate_leledc_major_minor(
        df, major_quality, minor_quality, maj_len=20, min_len=10
    )
    primary = result['leledc_major']
    print(primary.tail())

    # Practical usage: keep the indexed signals separate from the input candles
    analysis_table = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.

## Pump Dump Protection
Name:
    Pump and Dump Protection

Description:
    Calculates rolling volume means and a separate RSI for each input row.
        The warning depends only on the short-to-long volume ratio. The RSI
        uses simple rolling means of gains and losses, counting the first
        change as zero. It does not participate in the warning condition.
        The input index and row order are preserved, including repeated labels.

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - rsi_period (int): Controls the rsi period calculation. Default is 14.
    - short_volume_window (int): Controls the short volume window calculation. Default is 4.
    - long_volume_window (int): Controls the long volume window calculation. Default is 48.
    - volume_warn_threshold (float): Controls the volume warn threshold calculation. Default is 5.0.

Returns:
    pd.DataFrame: Columns ``volume_mean_short``, ``volume_mean_long``, ``volume_change_percentage``, ``rsi``, ``pnd_volume_warn``.

Column meaning + practical usage:
    volume_mean_short:
        Mean volume over the short window.
    volume_mean_long:
        Mean volume over the long window.
    volume_change_percentage:
        Short mean divided by long mean. A value of 2 means twice the long mean.
    rsi:
        Simple rolling RSI. A window with no gains or losses yields NaN.
    pnd_volume_warn:
        Returns -1 when the ratio exceeds volume_warn_threshold, otherwise 0.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['volume_mean_short', 'volume_mean_long', 'volume_change_percentage', 'rsi', 'pnd_volume_warn']
    df[columns] = bta.pump_dump_protection(df)

    # Method 2: Named result and individual column access
    result = bta.pump_dump_protection(df)
    df['custom_volume_mean_short'] = result['volume_mean_short']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.pump_dump_protection(df).add_prefix('pump_dump_protection_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'volume_mean_short']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Quantile
Name:
    Quantile

Description:
    Calculates the rolling q-th quantile of a series (e.g., 0.5 for median).

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - q (float): Controls the q calculation. Default is 0.5.
    - min_periods (int | None): Controls the min periods calculation. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``quantile_0_5``.

Column meaning + practical usage:
    quantile_0_5:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['quantile_0_5'] = bta.quantile(df['close'])

    # Method 2: Named result and custom column
    result = bta.quantile(df['close'])
    df['custom_quantile'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.quantile(df['close']).rename('quantile_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.quantile()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'quantile_0_5']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Quarter To Date
Name:
    Quarter-to-Date Filter

Description:
    Filters a DataFrame to include only data from the beginning of the current quarter
        to the present. This is useful for analyzing quarterly performance or trends.
        Quarters are defined as:
        - Q1: January, February, March
        - Q2: April, May, June
        - Q3: July, August, September
        - Q4: October, November, December

        Quarter-to-date (QTD) is a period starting from the beginning of the current fiscal
        quarter and continuing up to the present day. QTD information is useful for analyzing
        medium-term business trends or comparing performance to previous quarters.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.

Returns:
    pandas.DataFrame: A filtered copy with the same columns as the input and
    rows from the current calendar quarter. If no rows match, all rows are returned.

Column meaning + practical usage:
    result:
        Calculated output described above.

Examples:
    import bamboo_ta as bta
    import pandas as pd
    dated_df = df.copy()
    dated_df.index = pd.to_datetime(dated_df.index)

    # Method 1: Return a transformed or filtered DataFrame
    result = bta.quarter_to_date(dated_df)

    # Method 2: Inspect preserved columns and rows
    result = bta.quarter_to_date(dated_df)
    print(result.columns.tolist())
    print(result.tail())

    # Practical usage: continue with the returned table
    working_df = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.

## Regression Slope
Name:
    Regression Slope

Description:
    Computes the slope of the least-squares regression line fitted to the last
        `lookback_period` observations.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - lookback_period (int): Controls the lookback period calculation. Default is 20.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``slope``.

Column meaning + practical usage:
    slope:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['slope'] = bta.regression_slope(df['close'])

    # Method 2: Named result and custom column
    result = bta.regression_slope(df['close'])
    df['custom_regression_slope'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.regression_slope(df['close']).rename('regression_slope_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.regression_slope()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'slope']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Same Length
Name:
    Same Length

Description:
    This utility function ensures that two arrays have the same length by padding
        the shorter array with NaN values at the beginning. This is particularly useful
        when working with technical indicators that have different lookback periods,
        resulting in arrays of different lengths that need to be aligned for calculations
        or visualization.

        When calculating technical indicators, the initial periods often result in NaN values
        due to insufficient data for the calculation. Different indicators may have different
        lookback periods, resulting in varying numbers of initial NaN values. This function
        helps align these indicators by padding the shorter array appropriately.

Parameters:
    - bigger (numpy.ndarray): Controls the bigger calculation.
    - shorter (numpy.ndarray): Controls the shorter calculation.

Returns:
    numpy.ndarray: Calculated result described above.

Column meaning + practical usage:
    result:
        Calculated output described above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct call
    result = bta.same_length(df['close'].to_numpy(), df['close'].to_numpy())

    # Method 2: Inspect or reuse the returned value
    result = bta.same_length(df['close'].to_numpy(), df['close'].to_numpy())
    print(result)

More info:
    Repository-specific implementation; see this module for calculation details.

## Sharpe Ratio
Name:
    Sharpe Ratio

Description:
    Calculates the Sharpe ratio, which measures the performance of an investment
        compared to a risk-free asset, after adjusting for its risk. It's defined as
        the excess return per unit of deviation (typically standard deviation) of an
        investment asset or portfolio.

        The Sharpe ratio was developed by Nobel laureate William F. Sharpe and is used
        to help investors understand the return of an investment compared to its risk.
        The ratio is the average return earned in excess of the risk-free rate per unit
        of volatility or total risk.
        A higher Sharpe ratio indicates a better risk-adjusted performance.
        Generally, a Sharpe ratio greater than 1.0 is considered acceptable.
        A ratio higher than 2.0 is considered very good.
        A ratio of 3.0 or higher is considered excellent.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - benchmark_rate (float): Controls the benchmark rate calculation. Default is 0.0.
    - use_log_returns (bool): Controls the use log returns calculation. Default is False.
    - use_cagr (bool): Controls the use cagr calculation. Default is False.
    - trading_days_per_year (int): Controls the trading days per year calculation. Default is 252.
    - column (str): Controls the column calculation. Default is 'close'.

Returns:
    pd.DataFrame: Columns ``sharpe_ratio``.

Column meaning + practical usage:
    sharpe_ratio:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.sharpe_ratio(df)

    # Method 2: Access an individual output
    result = bta.sharpe_ratio(df)
    primary = result['sharpe_ratio']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.

## Skew
Name:
    Rolling Skewness

Description:
    Measures asymmetry of returns using a rolling skew computation.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - min_periods (int | None): Controls the min periods calculation. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``skew_30``.

Column meaning + practical usage:
    skew_30:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['skew_30'] = bta.skew(df['close'])

    # Method 2: Named result and custom column
    result = bta.skew(df['close'])
    df['custom_skew'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.skew(df['close']).rename('skew_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.skew()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'skew_30']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## St Dev
Name:
    Standard Deviation

Description:
    Computes the rolling standard deviation, a measure of dispersion/volatility.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for period. None is ignored. Both names must agree if set.
    - series (pandas.Series): Input values.
    - period (int): Primary lookback period.
    - ddof (int): Controls the ddof calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``close``.

Column meaning + practical usage:
    close:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['close'] = bta.st_dev(df['close'], 5)

    # Method 2: Named result and custom column
    result = bta.st_dev(df['close'], 5)
    df['custom_st_dev'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.st_dev(df['close'], 5).rename('st_dev_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'close']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Symmetric Triangle
Name:
    Symmetric Triangle

Description:
    Generates a symmetric triangular array of values, optionally weighted.
        The Symmetric Triangle is an array where values increase from both ends towards
        the middle. For even values of n, the middle two values are equal. For odd values
        of n, there is a single peak in the middle.

Parameters:
    - n (int): Controls the n calculation. Default is 4.
    - weighted (bool): Controls the weighted calculation. Default is False.

Returns:
    pd.DataFrame: Columns ``symtri``.

Column meaning + practical usage:
    symtri:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.symmetric_triangle()

    # Method 2: Access an individual output
    result = bta.symmetric_triangle()
    primary = result['symtri']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.

## Top Percent Change
Name:
    Top Percent Change

Description:
    This indicator calculates the percentage change between a price and a reference price.
        When length=0, it measures the percent difference between the open and close of the current bar.
        When length>0, it measures the percent difference between the maximum open price over the
        lookback period and the current close price.
        The indicator is useful for identifying potential reversal points after significant price movements
        and can be used in momentum and mean-reversion strategies.

        https://www.investopedia.com/terms/p/percentage-change.asp

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - length (int): Primary lookback length. Default is 0.

Returns:
    pd.Series: Values named ``top_percent_change``.

Column meaning + practical usage:
    top_percent_change:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['top_percent_change'] = bta.top_percent_change(df)

    # Method 2: Named result and custom column
    result = bta.top_percent_change(df)
    df['custom_top_percent_change'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.top_percent_change(df).rename('top_percent_change_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'top_percent_change']].dropna()

More info:
    https://www.investopedia.com/terms/p/percentage-change.asp

## Tos Standard Deviation All
Name:
    TD Ameritrade's Think or Swim Standard Deviation All

Description:
    A port of TD Ameritrade's Think or Swim Standard Deviation All indicator which
        returns the standard deviation of data for the entire plot or for the interval
        of the last bars defined by the length parameter.
        This indicator creates a linear regression line along with upper and lower bands
        at specified standard deviation levels. It can be used to identify potential
        price targets and areas of support and resistance.

        https://tlc.thinkorswim.com/center/reference/thinkScript/Functions/Statistical/StDevAll

    One fit and one price standard deviation describe the selected sample.
    Earlier points can change as new bars arrive. For a decision at bar t,
    pass only rows through t and read the last row. Repeat at each cutoff.
    A fixed length selects the trailing sample, not a series of rolling fits.

Parameters:
    - offset (optional): Rows to shift after calculation.
    - fillna (optional): Optional fill value or forward/backward fill method.
    - prefix (optional): Prefix for calculated output names.
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - length (int): Primary lookback length. Default is None.
    - stds (list): Controls the stds calculation. Default is None.
    - ddof (int): Controls the ddof calculation. Default is 1.
    - column (str): Controls the column calculation. Default is 'close'.

Returns:
    pd.DataFrame: Columns ``TOS_STDEVALL_LR``, ``TOS_STDEVALL_L_1``, ``TOS_STDEVALL_U_1``, ``TOS_STDEVALL_L_2``, ``TOS_STDEVALL_U_2``, ``TOS_STDEVALL_L_3``, ``TOS_STDEVALL_U_3``.

Column meaning + practical usage:
    TOS_STDEVALL_LR:
        Output component; interpret its level or state using the Description and Formula above.
    TOS_STDEVALL_L_1:
        Output component; interpret its level or state using the Description and Formula above.
    TOS_STDEVALL_U_1:
        Output component; interpret its level or state using the Description and Formula above.
    TOS_STDEVALL_L_2:
        Output component; interpret its level or state using the Description and Formula above.
    TOS_STDEVALL_U_2:
        Output component; interpret its level or state using the Description and Formula above.
    TOS_STDEVALL_L_3:
        Output component; interpret its level or state using the Description and Formula above.
    TOS_STDEVALL_U_3:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['TOS_STDEVALL_LR', 'TOS_STDEVALL_L_1', 'TOS_STDEVALL_U_1', 'TOS_STDEVALL_L_2', 'TOS_STDEVALL_U_2', 'TOS_STDEVALL_L_3', 'TOS_STDEVALL_U_3']
    df[columns] = bta.tos_standard_deviation_all(df)

    # Method 2: Named result and individual column access
    result = bta.tos_standard_deviation_all(df)
    df['custom_TOS_STDEVALL_LR'] = result['TOS_STDEVALL_LR']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.tos_standard_deviation_all(df).add_prefix('tos_standard_deviation_all_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'TOS_STDEVALL_LR']].dropna()

More info:
    https://tlc.thinkorswim.com/center/reference/thinkScript/Functions/Statistical/StDevAll

## Variance
Name:
    Rolling Variance

Description:
    Calculates the rolling variance over a specified window. Variance measures how far
        values deviate from their mean and is the square of standard deviation.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - ddof (int): Controls the ddof calculation. Default is 1.
    - min_periods (int | None): Controls the min periods calculation. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``var_30``.

Column meaning + practical usage:
    var_30:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['var_30'] = bta.variance(df['close'])

    # Method 2: Named result and custom column
    result = bta.variance(df['close'])
    df['custom_variance'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.variance(df['close']).rename('variance_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.variance()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'var_30']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Year To Date
Name:
    Year-to-Date Filter

Description:
    Filters a DataFrame to include only data from the beginning of the current year
        to the present. This is useful for analyzing performance or trends within the
        current calendar year.

        Year-to-date (YTD) is a period starting from the beginning of the current calendar
        year and continuing up to the present day. YTD information is useful for analyzing
        business trends over time or comparing performance to previous years.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.

Returns:
    pandas.DataFrame: A filtered copy with the same columns as the input and
    rows from the current calendar year. If no rows match, all rows are returned.

Column meaning + practical usage:
    result:
        Calculated output described above.

Examples:
    import bamboo_ta as bta
    import pandas as pd
    dated_df = df.copy()
    dated_df.index = pd.to_datetime(dated_df.index)

    # Method 1: Return a transformed or filtered DataFrame
    result = bta.year_to_date(dated_df)

    # Method 2: Inspect preserved columns and rows
    result = bta.year_to_date(dated_df)
    print(result.columns.tolist())
    print(result.tail())

    # Practical usage: continue with the returned table
    working_df = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.

## Z Score
Name:
    Z-Score

Description:
    Measures how many standard deviations a value is from the rolling mean.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for window. None is ignored. Both names must agree if set.
    - series (pandas.Series): Input values.
    - window (int): Controls the window calculation. Default is 500.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``close``.

Column meaning + practical usage:
    close:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['close'] = bta.z_score(df['close'])

    # Method 2: Named result and custom column
    result = bta.z_score(df['close'])
    df['custom_z_score'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.z_score(df['close']).rename('z_score_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'close']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

# Volatility

## Aberration Bands
Name:
    Aberration Bands

Description:
    Aberration Bands (ABER)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 5.
    - atr_length (int): Controls the atr length calculation. Default is 15.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``aber_middle``, ``aber_upper``, ``aber_lower``, ``aber_atr``.

Column meaning + practical usage:
    aber_middle:
        Output component; interpret its level or state using the Description and Formula above.
    aber_upper:
        Output component; interpret its level or state using the Description and Formula above.
    aber_lower:
        Output component; interpret its level or state using the Description and Formula above.
    aber_atr:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['aber_middle', 'aber_upper', 'aber_lower', 'aber_atr']
    df[columns] = bta.aberration_bands(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.aberration_bands(df['high'], df['low'], df['close'])
    df['custom_aber_middle'] = result['aber_middle']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.aberration_bands(df['high'], df['low'], df['close']).add_prefix('aberration_bands_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'aber_upper', 'aber_lower']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Acceleration Bands
Name:
    Acceleration Bands

Description:
    Acceleration Bands (ACCBANDS)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - c (float): Controls the c calculation. Default is 4.0.
    - mamode (str): Controls the mamode calculation. Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``accbands_lower``, ``accbands_middle``, ``accbands_upper``.

Column meaning + practical usage:
    accbands_lower:
        Output component; interpret its level or state using the Description and Formula above.
    accbands_middle:
        Output component; interpret its level or state using the Description and Formula above.
    accbands_upper:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['accbands_lower', 'accbands_middle', 'accbands_upper']
    df[columns] = bta.acceleration_bands(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.acceleration_bands(df['high'], df['low'], df['close'])
    df['custom_accbands_lower'] = result['accbands_lower']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.acceleration_bands(df['high'], df['low'], df['close']).add_prefix('acceleration_bands_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'accbands_upper', 'accbands_lower']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Aegis Quantum Volatility Band
Name:
    Aegis Quantum Volatility Band

Description:
    Closed-bar calculations for Aegis Quantum Volatility Band [wjdtks255].
    First finite candle on the reference path (one-based): aq_basis=20, aq_upper1=20, aq_lower1=20, aq_upper2=20, aq_lower2=20, aq_squeeze=1, aq_long=1, aq_short=1.

Sources:
    wjdtks255, Pine Script v6, archive 131327, revision 231460 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/taQw02pe_Aegis%20Quantum%20Volatility%20Band%20%5Bwjdtks255%5D.pine

Formula:
    Build two pairs of deviation rails. Compare relative inner width to its scaled average. Breakout events do not require a squeeze.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - inner (float): Inner width factor. Default is 2.0.
    - outer (float): Outer width factor. Default is 3.0.
    - squeeze_length (int): Squeeze length in bars. Default is 100.
    - squeeze_ratio (float): Compression factor. Default is 0.8.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns aq_basis, aq_upper1, aq_lower1, aq_upper2, aq_lower2, aq_squeeze, aq_long, aq_short.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['aq_basis', 'aq_upper1', 'aq_lower1', 'aq_upper2', 'aq_lower2', 'aq_squeeze', 'aq_long', 'aq_short']] = bta.aegis_quantum_volatility_band(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.aegis_quantum_volatility_band(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Atr Percentile Rank
Name:
    ATR Percentile Rank

Description:
    Rank SMA-seeded Wilder ATR against previous observations. First rank on candle 51 by default. Missing prior ATRs count in the denominator only.

Sources:
    Zettt, ATR Percentile Rank, Pine Script v5, revision 35369.
    https://github.com/Zettt/pinescripts/blob/f9d809012cdd12cde50c788a79f49cba76bbf533/ATR%20Percentile.pine

Formula:
    Count previous ATRs at or below current ATR, multiply by 100 / lookback and seed the EMA with the first rank.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - atr_length (int): Wilder ATR period. Default is 10.
    - lookback (int): Previous candles in the rank denominator. Default is 50.
    - ema_length (int): Rank smoothing period. Default is 20.
    - extreme (int): Positive distance from each extreme. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns atr_rank, atr_rank_ema, atr_rank_low, atr_rank_high.
    Returns None for fewer than max(atr_length, lookback + 1) rows.

Column meaning + practical usage:
    atr_rank:
        ATR percentile including ties.
    atr_rank_ema:
        Smoothed percentile.
    atr_rank_low:
        Rank strictly below extreme, otherwise NaN.
    atr_rank_high:
        Rank strictly above 100 minus extreme, otherwise NaN.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct multi-column assignment
    columns = ['atr_rank', 'atr_rank_ema', 'atr_rank_low', 'atr_rank_high']
    df[columns] = bta.atr_percentile_rank(df['high'], df['low'], df['close'])

    # Method 2: Join with distinct labels
    result = bta.atr_percentile_rank(df['high'], df['low'], df['close'])
    df = df.join(result.add_prefix("study_"))

    # Method 3: Access the first output with an alternate window
    fast = df.bta.atr_percentile_rank(atr_length=7, prefix='fast', lookahead=False)
    df['fast_value'] = fast['fast_atr_rank']

More info:
    Each value uses only information available at candle close.

## Average True Range
Name:
    Average True Range (ATR)

Description:
    The Average True Range (ATR), smoothed by the Moving Average, is a measure of volatility.
        It was introduced by Welles Wilder in his book 'New Concepts in Technical Trading Systems'.
        ATR is a volatility indicator that measures market volatility by decomposing the entire
        range of an asset price for a specific period.

        https://www.investopedia.com/terms/a/atr.asp

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - tradingview (bool): Use Wilder smoothing seeded by the first full mean of true range. Default is False (partial rolling mean).
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``atr``.

Column meaning + practical usage:
    atr:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['atr'] = bta.average_true_range(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.average_true_range(df['high'], df['low'], df['close'])
    df['custom_average_true_range'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.average_true_range(df['high'], df['low'], df['close']).rename('average_true_range_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'atr']].dropna()

More info:
    https://www.investopedia.com/terms/a/atr.asp

## Bbw Expansion
Name:
    Bollinger Band Width (BBW) Expansion Detector

Description:
    Detects if the Bollinger Band Width (BBW) of the last observation exceeds a
        rolling maximum by a specified multiplier. This can signal a potential increase
        in market volatility. The Bollinger Band Width is calculated as
        (Upper Band - Lower Band) / Middle Band, and is a measure of volatility.
        This indicator requires the bta.bollinger_bands function to be used in the dataframe too.

        https://tradingview.com/support/solutions/43000501971-bollinger-bands-width/

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - std_dev (float): Controls the std dev calculation. Default is 2.0.
    - ddof (int): Controls the ddof calculation. Default is 0.
    - mult (float): Controls the mult calculation. Default is 1.05.
    - rolling_window (int): Controls the rolling window calculation. Default is 20.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``bb_width``, ``bbw_expansion``.

Column meaning + practical usage:
    bb_width:
        Output component; interpret its level or state using the Description and Formula above.
    bbw_expansion:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['bb_width', 'bbw_expansion']
    df[columns] = bta.bbw_expansion(df['close'])

    # Method 2: Named result and individual column access
    result = bta.bbw_expansion(df['close'])
    df['custom_bb_width'] = result['bb_width']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.bbw_expansion(df['close']).add_prefix('bbw_expansion_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.bbw_expansion()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'bb_width']].dropna()

More info:
    https://tradingview.com/support/solutions/43000501971-bollinger-bands-width/

## Bollinger Band Crossings
Name:
    Bollinger Band Crossings

Description:
    Closed-bar calculations for BB_BB + Alerts.
    First finite candle on the reference path (one-based): bbc_basis=20, bbc_upper=20, bbc_lower=20, bbc_buy=1, bbc_sell=1.

Sources:
    lilothebest, Pine Script v3, archive 96783, revision 188522 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/IIstozU1_BB_BB%20%2B%20Alerts.pine

Formula:
    Signal crossings of either population deviation band in the same direction.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - multiplier (float): Scale factor. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns bbc_basis, bbc_upper, bbc_lower, bbc_buy, bbc_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['bbc_basis', 'bbc_upper', 'bbc_lower', 'bbc_buy', 'bbc_sell']] = bta.bollinger_band_crossings(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.bollinger_band_crossings(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Bollinger Bands
Name:
    Bollinger Bands (BBANDS)

Description:
    Bollinger Bands consist of a moving average (middle band) plus an upper and lower
        band offset by a multiple of the rolling standard deviation. They highlight
        volatility expansion/contraction and potential overbought/oversold extremes.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - std_dev (float): Controls the std dev calculation. Default is 2.0.
    - stable (bool): Recompute deviation from each complete finite window to avoid accumulated variance error. Default is False.
    - ddof (int): Controls the ddof calculation. Default is 0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``bb_upper``, ``bb_middle``, ``bb_lower``.

Column meaning + practical usage:
    bb_upper:
        Output component; interpret its level or state using the Description and Formula above.
    bb_middle:
        Output component; interpret its level or state using the Description and Formula above.
    bb_lower:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['bb_upper', 'bb_middle', 'bb_lower']
    df[columns] = bta.bollinger_bands(df['close'])

    # Method 2: Named result and individual column access
    result = bta.bollinger_bands(df['close'])
    df['custom_bb_upper'] = result['bb_upper']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.bollinger_bands(df['close']).add_prefix('bollinger_bands_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.bollinger_bands()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'bb_upper', 'bb_lower']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Bollinger Bands Nadaraya Smoothed
Name:
    Bollinger Bands (Nadaraya Smoothed)

Description:
    This indicator implements Bollinger Bands with Nadaraya-Watson kernel smoothing.
        It creates multiple levels of Bollinger Bands using different periods and standard
        deviation multipliers, then applies Gaussian kernel smoothing to create smoother,
        less noisy band lines.
        The Nadaraya-Watson estimator is a non-parametric regression technique that uses
        a Gaussian kernel to weight nearby observations. This creates smoother bands that
        are less prone to whipsaws while maintaining responsiveness to price changes.
        The indicator provides four levels of bands:
        - Level 1: Short-term bands (default: 20 period, 3 std dev)
        - Level 2: Medium-term bands (default: 75 period, 3 std dev)
        - Level 3: Long-term bands (default: 100 period, 4 std dev)
        - Level 4: Extended bands (default: 100 period, 4.25 std dev)
        **Note on TradingView Differences:**
        The calculations in this Python implementation may produce slightly different
        values compared to the original TradingView Pine Script version due to differences
        in floating-point precision, rounding methods, and internal mathematical libraries
        between Python (NumPy/Pandas) and Pine Script. Additionally, the default lookback
        period has been reduced from 499 to 100 bars for improved performance, which may
        result in less smoothing compared to the TradingView version. For exact TradingView
        matching, use n=499, though this will significantly increase computation time.

        Based on Flux Charts' TradingView indicator
        https://www.tradingview.com/script/v/bollinger-bands-nadaraya-smoothed/
        Nadaraya-Watson Estimator:
        https://en.wikipedia.org/wiki/Kernel_regression

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - h (float): Controls the h calculation. Default is 6.0.
    - short_period (int): Controls the short period calculation. Default is 20.
    - short_stdev (float): Controls the short stdev calculation. Default is 3.0.
    - med_period (int): Controls the med period calculation. Default is 75.
    - med_stdev (float): Controls the med stdev calculation. Default is 4.0.
    - long_period (int): Controls the long period calculation. Default is 100.
    - long_stdev (float): Controls the long stdev calculation. Default is 4.25.
    - n (int): Controls the n calculation. Default is 100.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``bb_upper_1``, ``bb_lower_1``, ``bb_upper_2``, ``bb_lower_2``, ``bb_upper_3``, ``bb_lower_3``, ``bb_upper_4``, ``bb_lower_4``, ``upper_band_break``, ``lower_band_break``, ``typical_price``.

Column meaning + practical usage:
    bb_upper_1:
        Output component; interpret its level or state using the Description and Formula above.
    bb_lower_1:
        Output component; interpret its level or state using the Description and Formula above.
    bb_upper_2:
        Output component; interpret its level or state using the Description and Formula above.
    bb_lower_2:
        Output component; interpret its level or state using the Description and Formula above.
    bb_upper_3:
        Output component; interpret its level or state using the Description and Formula above.
    bb_lower_3:
        Output component; interpret its level or state using the Description and Formula above.
    bb_upper_4:
        Output component; interpret its level or state using the Description and Formula above.
    bb_lower_4:
        Output component; interpret its level or state using the Description and Formula above.
    upper_band_break:
        Output component; interpret its level or state using the Description and Formula above.
    lower_band_break:
        Output component; interpret its level or state using the Description and Formula above.
    typical_price:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['bb_upper_1', 'bb_lower_1', 'bb_upper_2', 'bb_lower_2', 'bb_upper_3', 'bb_lower_3', 'bb_upper_4', 'bb_lower_4', 'upper_band_break', 'lower_band_break', 'typical_price']
    df[columns] = bta.bollinger_bands_nadaraya_smoothed(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.bollinger_bands_nadaraya_smoothed(df['high'], df['low'], df['close'])
    df['custom_bb_upper_1'] = result['bb_upper_1']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.bollinger_bands_nadaraya_smoothed(df['high'], df['low'], df['close']).add_prefix('bollinger_bands_nadaraya_smoothed_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'bb_upper_1', 'bb_lower_1']].dropna()

More info:
    https://www.tradingview.com/script/v/bollinger-bands-nadaraya-smoothed/
    https://en.wikipedia.org/wiki/Kernel_regression

## Bollinger Bands Percent B
Name:
    Bollinger Bands Width and Bollinger Bands %B

Description:
    Measure location and width from candle 20 by default. Missing windows and zero denominators yield NaN for the affected value.

Sources:
    polarbearking, Bollinger Bands Width and Bollinger Bands %B, Pine Script v5, revision 2865.
    https://www.tradingview.com/script/VzwzkmnX-Bollinger-Bands-Width-and-Bollinger-Bands-B/

Formula:
    Use the simple mean plus or minus mult population standard deviations. Multiply both the relative position and relative width by ten.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Trailing price window. Default is 20.
    - mult (float): Standard deviations from 0.001 through 50. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns bb_percent_b, bb_width.
    Returns None for fewer than length rows.

Column meaning + practical usage:
    bb_percent_b:
        Lower, middle and upper bands correspond to 0, 5 and 10.
    bb_width:
        Ten times the band span divided by the mean.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct multi-column assignment
    columns = ['bb_percent_b', 'bb_width']
    df[columns] = bta.bollinger_bands_percent_b(df['close'])

    # Method 2: Join with distinct labels
    result = bta.bollinger_bands_percent_b(df['close'])
    df = df.join(result.add_prefix("study_"))

    # Method 3: Access the first output with an alternate window
    fast = df.bta.bollinger_bands_percent_b(length=7, prefix='fast', lookahead=False)
    df['fast_value'] = fast['fast_bb_percent_b']

More info:
    Each value uses only information available at candle close.

## Chandelier Exit
Name:
    Chandelier Exit

Description:
    Two independent exit levels from candle 22 by default. Levels can move in either direction. Missing extrema invalidate the window.

Sources:
    Rohit_Garg, Chandelier Exit, Pine Script v4, revision 203424.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/V8QhYACz_Chandelier%20Exit.pine

Formula:
    Subtract mult times SMA-seeded Wilder ATR from the trailing high and add the same distance to the trailing low.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - period (int): High, low and Wilder ATR window. Default is 22.
    - mult (float): ATR distance multiplier, at least one. Default is 3.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ce_long, ce_short.
    Returns None for fewer than period rows.

Column meaning + practical usage:
    ce_long:
        Long exit level.
    ce_short:
        Short exit level.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct multi-column assignment
    columns = ['ce_long', 'ce_short']
    df[columns] = bta.chandelier_exit(df['high'], df['low'], df['close'])

    # Method 2: Join with distinct labels
    result = bta.chandelier_exit(df['high'], df['low'], df['close'])
    df = df.join(result.add_prefix("study_"))

    # Method 3: Access the first output with an alternate window
    fast = df.bta.chandelier_exit(period=7, prefix='fast', lookahead=False)
    df['fast_value'] = fast['fast_ce_long']

More info:
    Each value uses only information available at candle close.

## Dirty Market Index
Name:
    Dirty Market Index

Description:
    A large fraction indicates small bodies relative to the range. Flat candles are
    undefined.
    Earliest meaningful default value or event on a dense series: candle 100.

Sources:
    Mahdi_Fatemi1998, Pine Script v6, archive 127716, revision 226914.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/pas3Wenv_Dirty%20Market%20Index.pine

Formula:
    Average the fraction of total candle range occupied by both shadows.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 100.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dirty_index.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['dirty_index']
    df[columns] = bta.dirty_market_index(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.dirty_market_index(length=25, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Distance Bands Oscillator
Name:
    Distance Bands Oscillator

Description:
    Closed-bar calculations for Distance Bands Oscillator_KT.
    First finite candle on the reference path (one-based): dbo_high=21, dbo_low=21, dbo_basis=20.

Sources:
    kingthies, Pine Script v5, archive 82335, revision 170743 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/2nagARgZ_Distance%20Bands%20Oscillator_KT.pine

Formula:
    Subtract Bollinger rails from Keltner rails and divide by close. EMAs start with full means of price and strict true range.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - band_length (int): Band length in bars. Default is 20.
    - band_deviation (float): Population deviation factor. Default is 2.0.
    - keltner_length (int): Keltner length in bars. Default is 20.
    - keltner_multiplier (float): True range factor. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dbo_high, dbo_low, dbo_basis.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['dbo_high', 'dbo_low', 'dbo_basis']] = bta.distance_bands_oscillator(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.distance_bands_oscillator(band_length=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Donchian Channel
Name:
    Donchian Channel

Description:
    The Donchian Channel is a volatility indicator composed of three lines:
        an upper band, a middle band, and a lower band. The upper band represents
        the highest price of a security over a specified period, while the lower band
        represents the lowest price. The middle band is simply the average of the
        upper and lower bands.
        Donchian Channels are used to identify potential breakouts, determine market
        volatility, and identify trend strength. They are particularly popular in trend-following
        systems like the Turtle Trading system.

        https://www.investopedia.com/terms/d/donchianchannels.asp

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series | None): Closing prices. Default is None.
    - length (int): Primary lookback length. Default is 20.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``dc_upper``, ``dc_middle``, ``dc_lower``, ``dc_width``.

Column meaning + practical usage:
    dc_upper:
        Output component; interpret its level or state using the Description and Formula above.
    dc_middle:
        Output component; interpret its level or state using the Description and Formula above.
    dc_lower:
        Output component; interpret its level or state using the Description and Formula above.
    dc_width:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['dc_upper', 'dc_middle', 'dc_lower', 'dc_width']
    df[columns] = bta.donchian_channel(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.donchian_channel(df['high'], df['low'])
    df['custom_dc_upper'] = result['dc_upper']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.donchian_channel(df['high'], df['low']).add_prefix('donchian_channel_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'dc_upper', 'dc_lower']].dropna()

More info:
    https://www.investopedia.com/terms/d/donchianchannels.asp

## Donchian Squeeze
Name:
    Donchian Squeeze

Description:
    Closed-bar outputs for Donchian Squeeze Oscillator.
    First finite candle on the reference path (one-based):
    dc_squeeze=1.
    Event or state columns: dc_compress, dc_expand.

Sources:
    cgrmetin, Pine Script v6, archive 133104, revision 233679.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/vXyERoAG_Donchian%20Squeeze%20Oscillator.pine

Formula:
    Inverted range position of smoothed percentage Donchian width with neutral fallback.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 20.
    - smoothing (int): Smoothing in bars. Default is 5.
    - lookback (int): Lookback in bars. Default is 200.
    - upper (float): Upper coefficient. Default is 80.0.
    - lower (float): Lower coefficient. Default is 20.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dc_squeeze, dc_compress, dc_expand.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['dc_squeeze', 'dc_compress', 'dc_expand']
    df[columns] = bta.donchian_squeeze(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.donchian_squeeze(length=22, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Exertion Meter
Name:
    Exertion Meter

Description:
    Closed-bar outputs for Exertion Meter.
    First finite candle on the reference path (one-based):
    exertion=8, exertion_limit=14.

Sources:
    racer8, Pine Script v4, archive 114768, revision 210777.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/bX9aAXjt_Exertion%20Meter.pine

Formula:
    Sum of outward high and low extensions as percent of previous ATR with a deviation limit.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 7.
    - window (int): Window in bars. Default is 7.
    - multiplier (float): Multiplier coefficient. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns exertion, exertion_limit.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['exertion', 'exertion_limit']
    df[columns] = bta.exertion_meter(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.exertion_meter(length=9, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Gap Size
Name:
    GSI (Gap Size Indicator)

Description:
    The absolute gap triggers at or above the threshold. Compare the signed value
    for direction. Only the comparison rounds both operands to nine decimals.
    Earliest meaningful default value or event on a dense series: candle 2.

Sources:
    noop-noop, Pine Script v5, archive 5335, revision 5353.
    https://www.tradingview.com/script/dtSdvM0J-GSI-Gap-Size-Indicator/

Formula:
    Measure the opening gap against the previous close in price units or as a
    percentage of the current open.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - percent (bool): Use percentage units. Default is True.
    - threshold (float): Absolute trigger in selected units. Default is 1.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns gap_value, gap_trigger, gap_up, gap_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['gap_value', 'gap_trigger', 'gap_up', 'gap_down']
    df[columns] = bta.gap_size(df['open'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.gap_size(percent=False, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Geometric Brownian Bands
Name:
    Geometric Brownian Bands

Description:
    Closed-bar outputs for Geometric Brownian Motion Band.
    First finite candle on the reference path (one-based):
    gbm_mid=20, gbm_upper=20, gbm_lower=20.

Sources:
    earnSmartAlgorithm, Pine Script v4, archive 116489, revision 212919.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/dPUa0oqf_Geometric%20Brownian%20Motion%20Band.pine

Formula:
    Exponential envelopes around mean price using scaled log return deviation.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - multiplier (float): Multiplier coefficient. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns gbm_mid, gbm_upper, gbm_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['gbm_mid', 'gbm_upper', 'gbm_lower']
    df[columns] = bta.geometric_brownian_bands(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.geometric_brownian_bands(length=22, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Grid Trading Delta
Name:
    Grid Trading Delta

Description:
    Closed-bar calculations for Best delta gridTrading.
    First finite candle on the reference path (one-based): grid_delta=11.

Sources:
    bitouns, Pine Script v5, archive 5211, revision 5228 (MPL-2.0).
    https://www.tradingview.com/script/1r1sr8qQ/

Formula:
    Multiply prior close by the larger of half mean relative true range and twice the fee rate.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 10.
    - taker_fees (float): One-way taker fee in percent. Default is 0.0665.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns grid_delta.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['grid_delta']] = bta.grid_trading_delta(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.grid_trading_delta(length=13, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Hg Standard Deviation
Name:
    Hg Standard Deviation

Description:
    Closed-bar calculations for HG StdDev.
    First finite candle on the reference path (one-based): hg_deviation=20, hg_threshold=20.

Sources:
    hgorkem, Pine Script v6, archive 110599, revision 205568 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/X16Y8BN2_HG%20StdDev.pine

Formula:
    Track population deviation and its recent maximum.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - lookback (int): Lookback in bars. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hg_deviation, hg_threshold.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hg_deviation', 'hg_threshold']] = bta.hg_standard_deviation(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.hg_standard_deviation(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Historical Volatility Differential
Name:
    Historical Volatility

Description:
    The common annualization cancels. Zero long deviation is undefined.
    Earliest meaningful default value or event on a dense series: candle 140.

Sources:
    warrior504th, Pine Script v4, archive 105311, revision 199054.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/RKlYbqyO_Historical%20Volatility.pine

Formula:
    Compare short and long population deviations of log returns as a percentage of
    the long deviation and smooth with linear weights.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - fast (int): Short window. Default is 26.
    - slow (int): Long window. Default is 130.
    - smooth (int): Smoothing window. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hv_differential.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['hv_differential']
    df[columns] = bta.historical_volatility_differential(df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.historical_volatility_differential(fast=12, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Hurst Winter Channel
Name:
    Hurst Winter Channel

Description:
    Hurst-Winter Channel (HWC)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - na (float): Controls the na calculation. Default is 0.2.
    - nb (float): Controls the nb calculation. Default is 0.1.
    - nc (float): Controls the nc calculation. Default is 0.1.
    - nd (float): Controls the nd calculation. Default is 0.1.
    - scalar (float): Controls the scalar calculation. Default is 1.0.
    - channel_eval (bool): Controls the channel eval calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``hwc_middle``, ``hwc_upper``, ``hwc_lower``.

Column meaning + practical usage:
    hwc_middle:
        Output component; interpret its level or state using the Description and Formula above.
    hwc_upper:
        Output component; interpret its level or state using the Description and Formula above.
    hwc_lower:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['hwc_middle', 'hwc_upper', 'hwc_lower']
    df[columns] = bta.hurst_winter_channel(df['close'])

    # Method 2: Named result and individual column access
    result = bta.hurst_winter_channel(df['close'])
    df['custom_hwc_middle'] = result['hwc_middle']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.hurst_winter_channel(df['close']).add_prefix('hurst_winter_channel_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.hurst_winter_channel()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'hwc_upper', 'hwc_lower']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## K Volatility Bands
Name:
    K Volatility Bands

Description:
    Closed-bar calculations for K's Volatility Bands.
    First finite candle on the reference path (one-based): kvb_mid=1, kvb_upper=13, kvb_lower=13.

Sources:
    Sofien-Kaabar, Pine Script v5, archive 5123, revision 5139 (MPL-2.0).
    https://www.tradingview.com/script/Pb3QDV5G-K-s-Volatility-Bands/

Formula:
    Center on the trailing range midpoint. Width uses the peak rolling population deviation.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 13.
    - multiplier (float): Scale factor. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns kvb_mid, kvb_upper, kvb_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['kvb_mid', 'kvb_upper', 'kvb_lower']] = bta.k_volatility_bands(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.k_volatility_bands(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Keltner Channel
Name:
    Keltner Channel

Description:
    The Keltner Channel is a volatility-based indicator that consists of three lines:
        a middle line (typically an EMA), an upper band, and a lower band. The upper and
        lower bands are calculated by adding and subtracting a multiple of the Average
        True Range (ATR) from the middle line.
        Unlike Bollinger Bands which use standard deviation, Keltner Channels use ATR,
        making them more responsive to volatility changes based on trading ranges
        rather than closing prices.

        https://www.investopedia.com/terms/k/keltnerchannel.asp

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - ema_length (int): Controls the ema length calculation. Default is 20.
    - atr_length (int): Controls the atr length calculation. Default is 10.
    - atr_mult (float): Controls the atr mult calculation. Default is 2.0.
    - source (pandas.Series | None): Input source or source selector. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``kc_middle``, ``kc_upper``, ``kc_lower``, ``kc_width``.

Column meaning + practical usage:
    kc_middle:
        Output component; interpret its level or state using the Description and Formula above.
    kc_upper:
        Output component; interpret its level or state using the Description and Formula above.
    kc_lower:
        Output component; interpret its level or state using the Description and Formula above.
    kc_width:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['kc_middle', 'kc_upper', 'kc_lower', 'kc_width']
    df[columns] = bta.keltner_channel(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.keltner_channel(df['high'], df['low'], df['close'])
    df['custom_kc_middle'] = result['kc_middle']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.keltner_channel(df['high'], df['low'], df['close']).add_prefix('keltner_channel_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'kc_upper', 'kc_lower']].dropna()

More info:
    https://www.investopedia.com/terms/k/keltnerchannel.asp

## Mass Index
Name:
    Mass Index

Description:
    Mass Index (MASSI)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - fast_length (int): Controls the fast length calculation. Default is 9.
    - slow_length (int): Controls the slow length calculation. Default is 25.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``mass_index``.

Column meaning + practical usage:
    mass_index:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['mass_index'] = bta.mass_index(df['high'], df['low'])

    # Method 2: Named result and custom column
    result = bta.mass_index(df['high'], df['low'])
    df['custom_mass_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.mass_index(df['high'], df['low']).rename('mass_index_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.mass_index()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'mass_index']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Mean Open Close Percentage
Name:
    Mean Open Close Percentage

Description:
    Closed-bar outputs for mOCP - volatility metric.
    First finite candle on the reference path (one-based):
    oc_percent=1, oc_upper=96, oc_lower=96.

Sources:
    cryptonrek, Pine Script v4, archive 123210, revision 221350.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/kogqP5J1_mOCP%20-%20volatility%20metric.pine

Formula:
    Signed body percent of close and mean absolute body percent of midpoint.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 96.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns oc_percent, oc_upper, oc_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['oc_percent', 'oc_upper', 'oc_lower']
    df[columns] = bta.mean_open_close_percentage(df['open'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.mean_open_close_percentage(length=98, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Normalized Average True Range
Name:
    Normalized Average True Range

Description:
    Normalized Average True Range (NATR)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - scalar (float): Controls the scalar calculation. Default is 100.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``natr``.

Column meaning + practical usage:
    natr:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['natr'] = bta.normalized_average_true_range(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.normalized_average_true_range(df['high'], df['low'], df['close'])
    df['custom_normalized_average_true_range'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.normalized_average_true_range(df['high'], df['low'], df['close']).rename('normalized_average_true_range_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'natr']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Percentage Distance
Name:
    Percentage Distance

Description:
    Computes a price-distance measure from twice the high-low range, the
    distance between the current open and a lagged close, and the current
    open-close body. Despite the historical name, the result is expressed in
    price units rather than as a percentage.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Opening prices.
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - close (pd.Series): Closing prices.
    - drift (int): Lag used for the prior close. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive.
    - prefix (str): Optional prefix for the output name.

Returns:
    pd.Series: Distance values named ``pdist`` (or ``{prefix}_pdist``).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df['pdist'] = bta.percentage_distance(
        df['open'], df['high'], df['low'], df['close'], drift=1
    )

    # Method 2: Named result and custom column
    result = bta.percentage_distance(
        df['open'], df['high'], df['low'], df['close'], drift=1
    )
    df['custom_percentage_distance'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.percentage_distance(
        df['open'], df['high'], df['low'], df['close'], drift=1
    ).rename('percentage_distance_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.percentage_distance()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'pdist']].dropna()

More info:
    https://www.prorealcode.com/prorealtime-indicators/pricedistance/

## Radiant Mean Reversion
Name:
    Radiant Mean Reversion

Description:
    Closed-bar outputs for Radiant Mean Reversion Channels [Pineify].
    First finite candle on the reference path (one-based):
    radiant=26.
    Event or state columns: radiant_buy, radiant_sell.

Sources:
    Pineify, Pine Script v6, archive 29129, revision 54491.
    https://github.com/eddiebelaval/openclaw-tradingview/blob/22db21575d57acd50c5faebc9e949d9767527928/pinescript/momentum/radiant-mean-reversion-channels-pineify.pine

Formula:
    Weighted mean of price position within Hull and ATR bands with crossings at 20 and 80.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 21.
    - multiplier (float): Multiplier coefficient. Default is 2.0.
    - smoothing (int): Smoothing in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns radiant, radiant_buy, radiant_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['radiant', 'radiant_buy', 'radiant_sell']
    df[columns] = bta.radiant_mean_reversion(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.radiant_mean_reversion(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Relative Volatility Index
Name:
    Relative Volatility Index

Description:
    Relative Volatility Index (RVI)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - high (pandas.Series | None): High prices. Default is None.
    - low (pandas.Series | None): Low prices. Default is None.
    - length (int): Primary lookback length. Default is 14.
    - scalar (float): Controls the scalar calculation. Default is 100.0.
    - refined (bool): Controls the refined calculation. Default is False.
    - thirds (bool): Controls the thirds calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``rvi``.

Column meaning + practical usage:
    rvi:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['rvi'] = bta.relative_volatility_index(df['close'])

    # Method 2: Named result and custom column
    result = bta.relative_volatility_index(df['close'])
    df['custom_relative_volatility_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.relative_volatility_index(df['close']).rename('relative_volatility_index_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.relative_volatility_index()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'rvi']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Relative Volatility Measure
Name:
    Relative Volatility Measure

Description:
    Closed-bar outputs for Relative Volatility Measure (RVM).
    First finite candle on the reference path (one-based):
    rvm=144.

Sources:
    AIFinPlot, Pine Script v5, archive 5810, revision 5830.
    https://www.tradingview.com/script/Ae9cNmI4-Relative-Volatility-Measure-RVM/

Formula:
    Range position of mean Wilder ATR across 3, 5, 8, 55, 89 and 144 bars.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 15.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rvm.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['rvm']
    df[columns] = bta.relative_volatility_measure(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.relative_volatility_measure(length=17, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Schwager Volatility Ratio
Name:
    Volatility Ratio Jack D. Schwager

Description:
    Compare true range with the multi-candle range from candle 14 by default. Missing ranges and zero denominators suppress crossings.

Sources:
    ceyhun, Volatility Ratio Jack D. Schwager, Pine Script v4, revision 214012.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/eNn7Gh2i_Volatility%20Ratio%20Jack%20D.%20Schwager.pine

Formula:
    Include the close period bars ago in the trailing extremes. Divide current true range by their difference. Filter crossings using five closes.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - period (int): Trailing range period. Default is 13.
    - threshold (float): Non-negative crossing level. Default is 0.6.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns schwager_ratio, buy_signal, sell_signal.
    Returns None for fewer than period + 1 rows.

Column meaning + practical usage:
    schwager_ratio:
        Current range relative to the historical range.
    buy_signal:
        Upward cross above the five-close low.
    sell_signal:
        Downward cross below the five-close high.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct multi-column assignment
    columns = ['schwager_ratio', 'buy_signal', 'sell_signal']
    df[columns] = bta.schwager_volatility_ratio(df['high'], df['low'], df['close'])

    # Method 2: Join with distinct labels
    result = bta.schwager_volatility_ratio(df['high'], df['low'], df['close'])
    df = df.join(result.add_prefix("study_"))

    # Method 3: Access the first output with an alternate window
    fast = df.bta.schwager_volatility_ratio(period=7, prefix='fast', lookahead=False)
    df['fast_value'] = fast['fast_schwager_ratio']

More info:
    Each value uses only information available at candle close.

## Short Long Volatility
Name:
    Short Long Volatility

Description:
    Closed-bar outputs for [RS]Short vs. Long Volatility.
    First finite candle on the reference path (one-based):
    slv_long=2, slv_short=2, slv_derivative=2.

Sources:
    RicardoSantos, Pine Script v4, archive 125902, revision 224686.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/nehXKkca_%5BRS%5DShort%20vs.%20Long%20Volatility.pine

Formula:
    EMA of absolute changes normalized by running and 100-bar peaks with inverted short plot and reciprocal spread.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - smoothing (int): Smoothing in bars. Default is 1.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns slv_long, slv_short, slv_derivative.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['slv_long', 'slv_short', 'slv_derivative']
    df[columns] = bta.short_long_volatility(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.short_long_volatility(smoothing=3, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Sortino Ratio
Name:
    Sortino Ratio

Description:
    Closed-bar outputs for Sortino Ratio.
    First finite candle on the reference path (one-based):
    sortino=248.

Sources:
    Ikram96, Pine Script v4, archive 126191, revision 225028.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/nxEXqk8J_Sortino%20Ratio.pine

Formula:
    Mean fractional return less per-bar risk-free rate divided by population deviation of returns capped at zero.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 247.
    - risk_free (float): Risk-free return per candle. Default is 0.0328.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sortino.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['sortino']
    df[columns] = bta.sortino_ratio(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.sortino_ratio(length=249, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Statistical Reliability Index
Name:
    Statistical Reliability Index

Description:
    Closed-bar calculations for Statistical Reliability Index (SRI).
    First finite candle on the reference path (one-based): sri=51, sri_volatility=64, sri_chop=1.

Sources:
    RWCS_LTD, Pine Script v6, archive 123345, revision 221518 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/ky2npxwn_Statistical%20Reliability%20Index%20%28SRI%29.pine

Formula:
    Negate the weighted return percentile, normalized price bias and inverted relative deviation. Interpolate between sample midpoints on a 0–100 scale and clamp at both ends. At length 50 the default 0.95 selects the minimum.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 50.
    - return_weight (float): Return weight. Default is 0.4.
    - bias_weight (float): Bias weight. Default is 0.3.
    - variation_weight (float): Variation weight. Default is 0.3.
    - percentile (float): Return percentile from 0 to 100. Default is 0.95.
    - bias_scale (float): Bias scale. Default is 1.5.
    - variation_scale (float): Variation scale. Default is 0.5.
    - stability_length (int): Stability length in bars. Default is 14.
    - chop_threshold (float): Dispersion threshold. Default is 500.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sri, sri_volatility, sri_chop.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['sri', 'sri_volatility', 'sri_chop']] = bta.statistical_reliability_index(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.statistical_reliability_index(length=31, percentile=75.0, chop_threshold=3.0, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## System Quality Number
Name:
    System Quality Number

Description:
    Closed-bar outputs for SQN-ChrisD-Fallible.
    First finite candle on the reference path (one-based):
    sqn=101.

Sources:
    ChrisD_Macro, Pine Script v4, archive 113082, revision 208663.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/ZhHf4DFD_SQN-ChrisD-Fallible.pine

Formula:
    Mean fractional bar return times square root of length divided by population deviation.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 100.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sqn.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['sqn']
    df[columns] = bta.system_quality_number(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.system_quality_number(length=102, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Thermometer
Name:
    Thermometer

Description:
    Elders Thermometer (THERMO)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - length (int): Primary lookback length. Default is 20.
    - long_factor (float): Controls the long factor calculation. Default is 2.0.
    - short_factor (float): Controls the short factor calculation. Default is 0.5.
    - drift (int): Controls the drift calculation. Default is 1.
    - as_int (bool): Controls the as int calculation. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``thermo``, ``thermo_ma``, ``thermo_long``, ``thermo_short``.

Column meaning + practical usage:
    thermo:
        Output component; interpret its level or state using the Description and Formula above.
    thermo_ma:
        Output component; interpret its level or state using the Description and Formula above.
    thermo_long:
        Output component; interpret its level or state using the Description and Formula above.
    thermo_short:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['thermo', 'thermo_ma', 'thermo_long', 'thermo_short']
    df[columns] = bta.thermometer(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.thermometer(df['high'], df['low'])
    df['custom_thermo'] = result['thermo']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.thermometer(df['high'], df['low']).add_prefix('thermometer_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.thermometer()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'thermo']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## True Range
Name:
    True Range (TR)

Description:
    The True Range indicator measures market volatility. True Range is defined as the greatest of the following:
        - The current high minus the current low
        - The absolute value of the current high minus the previous close
        - The absolute value of the current low minus the previous close
        This measure accounts for gaps in price movement and provides a more comprehensive
        measure of price volatility than simply looking at the high-low range.

        https://www.investopedia.com/terms/a/atr.asp
        df['low'],
        df['close'],

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``true_range``.

Column meaning + practical usage:
    true_range:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['true_range'] = bta.true_range(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.true_range(df['high'], df['low'], df['close'])
    df['custom_true_range'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.true_range(df['high'], df['low'], df['close']).rename('true_range_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'true_range']].dropna()

More info:
    https://www.investopedia.com/terms/a/atr.asp

## Ulcer Index
Name:
    Ulcer Index

Description:
    The Ulcer Index is a volatility indicator that measures downside risk. Unlike
        standard deviation, which measures all volatility (both up and down), the
        Ulcer Index only considers drawdowns from recent highs. This makes it a
        better measure of investor pain because it focuses on losses.
        The indicator was created by Peter Martin and Byron McCann in 1987 and named
        for the stomach ulcers that investors might get from worrying about downside
        volatility in their investments.

        https://stockcharts.com/school/doku.php?id=chart_school:technical_indicators:ulcer_index

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``ulcer_index``.

Column meaning + practical usage:
    ulcer_index:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['ulcer_index'] = bta.ulcer_index(df['close'])

    # Method 2: Named result and custom column
    result = bta.ulcer_index(df['close'])
    df['custom_ulcer_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.ulcer_index(df['close']).rename('ulcer_index_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.ulcer_index()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'ulcer_index']].dropna()

More info:
    https://stockcharts.com/school/doku.php?id=chart_school:technical_indicators:ulcer_index

## Value Chart
Name:
    Value Chart

Description:
    Closed-bar outputs for Value chart.
    First finite candle on the reference path (one-based):
    value_open=5, value_high=5, value_low=5, value_close=5.

Sources:
    Neimad-openware, Pine Script v5, archive 4815, revision 4829.
    https://www.tradingview.com/script/sbOEojcE-Value-chart/

Formula:
    Center each price on mean midpoint and divide by one fifth of average range.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns value_open, value_high, value_low, value_close.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['value_open', 'value_high', 'value_low', 'value_close']
    df[columns] = bta.value_chart(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.value_chart(length=7, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Variation Oscillator
Name:
    Variation Oscillator

Description:
    Closed-bar calculations for Variation Oscillator.
    First finite candle on the reference path (one-based): vo_coefficient=10, vo_change=59.

Sources:
    racer8, Pine Script v4, archive 86713, revision 176117 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/7W9wsPkG_Variation%20Oscillator.pine

Formula:
    Subtract a rolling mean from the coefficient of variation expressed in percent.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 10.
    - basis_length (int): Basis length in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vo_coefficient, vo_change.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vo_coefficient', 'vo_change']] = bta.variation_oscillator(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.variation_oscillator(length=13, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Volatility Arbitrage
Name:
    Volatility Arbitrage

Description:
    Closed-bar outputs for Volatility Arbitrage.
    First finite candle on the reference path (one-based):
    va_roc=6, va_upper=25, va_lower=25.

Sources:
    capissimo, Pine Script v4, archive 14237, revision 16555.
    https://github.com/capissimo/Pinescript-Laboratory/blob/3130853661f4a06b329937bbd6d777e2f30643e3/scripts/107-Volatility-Arbitrage.pine

Formula:
    Percentage momentum compared with symmetric population deviation limits.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - lag (int): Lag in bars. Default is 5.
    - length (int): Length in bars. Default is 20.
    - multiplier (float): Multiplier coefficient. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns va_roc, va_upper, va_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['va_roc', 'va_upper', 'va_lower']
    df[columns] = bta.volatility_arbitrage(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volatility_arbitrage(lag=7, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Volatility Contraction Score
Name:
    Volatility Contraction Score

Description:
    Pine Script conversion of "Volatility Contraction Score (VCS)".
        The indicator scores contraction quality by combining price compression,
        volatility stability, and volume contraction, then applies efficiency and
        structure-based penalties/bonuses to produce a 0-100 style contraction score.

        Key Features:
        - Core contraction score from ATR ratio, stdev ratio, and volume ratio
        - Efficiency-based trend penalty to reduce scores in directional expansion phases
        - Higher-low structure gate with configurable downside penalty
        - Consistency bonus from consecutive tight-score bars
        - Optional screener-style analytics (avg volume, ADR, RS rank, market cap proxy)

        Based on TradingView script:
        "Volatility Contraction Score"

Formula:
    - ratio_atr = SMA(TR, len_short) / SMA(TR, len_long)
        - ratio_std = STDEV(close, len_short) / STDEV(close, len_long)
        - ratio_vol = SMA(volume, 5) / SMA(volume, len_vol)
        - raw_score = 0.4 * s_atr + 0.4 * s_std + 0.2 * s_vol
        where s_x = max(0, 1 - ratio_x) (ATR and stdev scaled by sensitivity)
        - filtered_score = raw_score * trend_factor
        trend_factor = max(0, 1 - efficiency * trend_penalty_weight)
        - physics_score = min(100, filtered_score * 100), smooth with EMA(3)
        - final_score adds consistency bonus and applies structure penalty when no higher-low

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - len_short (int): Controls the len short calculation. Default is 13.
    - len_long (int): Controls the len long calculation. Default is 63.
    - len_vol (int): Controls the len vol calculation. Default is 50.
    - sensitivity (float): Controls the sensitivity calculation. Default is 2.0.
    - trend_penalty_weight (float): Controls the trend penalty weight calculation. Default is 1.0.
    - hl_lookback (int): Controls the hl lookback calculation. Default is 63.
    - penalty_factor (float): Controls the penalty factor calculation. Default is 0.75.
    - bonus_max (int): Controls the bonus max calculation. Default is 15.
    - scr_vol_len (int): Controls the scr vol len calculation. Default is 50.
    - rs_len (int): Controls the rs len calculation. Default is 21.
    - adr_len (int): Controls the adr len calculation. Default is 20.
    - benchmark_close (pandas.Series | None): Controls the benchmark close calculation. Default is None.
    - market_cap_basic (pandas.Series | None): Controls the market cap basic calculation. Default is None.
    - shares_outstanding (pandas.Series | float | None): Controls the shares outstanding calculation. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``vcs_score_13_63_50_2_1_63_0.75_15``, ``vcs_avg_volume_13_63_50_2_1_63_0.75_15``, ``vcs_market_cap_13_63_50_2_1_63_0.75_15``, ``vcs_adr_pct_13_63_50_2_1_63_0.75_15``, ``vcs_rs_rank_13_63_50_2_1_63_0.75_15``.

Column meaning + practical usage:
    vcs_score_13_63_50_2_1_63_0.75_15:
        Output component; interpret its level or state using the Description and Formula above.
    vcs_avg_volume_13_63_50_2_1_63_0.75_15:
        Output component; interpret its level or state using the Description and Formula above.
    vcs_market_cap_13_63_50_2_1_63_0.75_15:
        Output component; interpret its level or state using the Description and Formula above.
    vcs_adr_pct_13_63_50_2_1_63_0.75_15:
        Output component; interpret its level or state using the Description and Formula above.
    vcs_rs_rank_13_63_50_2_1_63_0.75_15:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['vcs_score_13_63_50_2_1_63_0.75_15', 'vcs_avg_volume_13_63_50_2_1_63_0.75_15', 'vcs_market_cap_13_63_50_2_1_63_0.75_15', 'vcs_adr_pct_13_63_50_2_1_63_0.75_15', 'vcs_rs_rank_13_63_50_2_1_63_0.75_15']
    df[columns] = bta.volatility_contraction_score(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.volatility_contraction_score(df['high'], df['low'], df['close'], df['volume'])
    df['custom_vcs_score_13_63_50_2_1_63_0.75_15'] = result['vcs_score_13_63_50_2_1_63_0.75_15']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.volatility_contraction_score(df['high'], df['low'], df['close'], df['volume']).add_prefix('volatility_contraction_score_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'vcs_score_13_63_50_2_1_63_0.75_15']].dropna()

More info:
    - Pine logic from: interesting_pinescripts/volatility_contraction_score.pine
        - Pine behavior references consulted through Context7 (TradingView Pine Script docs).

## Volatility Measure
Name:
    Volatility Measure

Description:
    Closed-bar calculations for Volatility Measure.
    First finite candle on the reference path (one-based): vm_range=1, vm_mean=100.

Sources:
    Pholesolus, Pine Script v4, archive 135798, revision 237102 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/yZpxCmK8_Volatility%20Measure.pine

Formula:
    Express bar range as a percentage of close and smooth with a simple average.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 100.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vm_range, vm_mean.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vm_range', 'vm_mean']] = bta.volatility_measure(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volatility_measure(length=103, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Volatility Of Returns
Name:
    Volatility Of Returns

Description:
    Closed-bar outputs for Volatility of Returns | NickJoan.
    First finite candle on the reference path (one-based):
    return_volatility=91, return_volatility_ma=120.

Sources:
    Nick_Joan, Pine Script v6, archive 64218, revision 179471.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/AT3imZhm_Volatility%20of%20Returns%20_%20NickJoan.pine

Formula:
    Percentage log return deviation with optional annualization and smoothing.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 90.
    - annualize (bool): Apply square-root annualization. Default is True.
    - periods (int): Periods in bars. Default is 365.
    - mode (str): One of ema, sma, wma or rma. Default is 'ema'.
    - smoothing (int): Smoothing in bars. Default is 30.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns return_volatility, return_volatility_ma.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['return_volatility', 'return_volatility_ma']
    df[columns] = bta.volatility_of_returns(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volatility_of_returns(length=92, annualize=False, mode='sma', prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Volatility Speedometer
Name:
    Volatility Speedometer

Description:
    Closed-bar outputs for Volatility Speedometer.
    First finite candle on the reference path (one-based):
    vol_speed=28, vol_speed_mean=41.

Sources:
    LeafAlgo, Pine Script v5, archive 1468, revision 1469.
    https://www.tradingview.com/script/WIM5KvCp-Volatility-Speedometer/

Formula:
    Percentage rate of change of ATR 14 and its trailing average.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vol_speed, vol_speed_mean.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['vol_speed', 'vol_speed_mean']
    df[columns] = bta.volatility_speedometer(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volatility_speedometer(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Volatility Trigger Index
Name:
    Volatility Trigger Index

Description:
    The original threshold colors are presentation settings. The output is in
    percentage points.
    Earliest meaningful default value or event on a dense series: candle 40.

Sources:
    ExpensiveJok, Pine Script v5, archive 4045, revision 4059.
    https://www.tradingview.com/script/YLeS9WVf/

Formula:
    Take the population deviation of percentage price changes measured over the same
    window.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns volatility_trigger.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['volatility_trigger']
    df[columns] = bta.volatility_trigger_index(df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.volatility_trigger_index(length=10, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Williams Vix Fix
Name:
    Williams VIX Fix

Description:
    The Williams VIX Fix indicator, developed by Larry Williams, measures market volatility
        and identifies potential market bottoms when volatility spikes indicate oversold conditions.
        The indicator calculates the percentage difference between the highest high over a
        specified period and the current low, relative to the highest high. This creates
        a volatility measure that spikes during market stress and can signal potential
        reversal points.
        The indicator includes:
        - Williams VIX Fix: The main volatility measure
        - Midline: Upper band (mean + standard deviation)
        - Lower Band: Lower band (mean - standard deviation)
        - Signal: Binary signal when VIX exceeds thresholds
        - Green Flash: Signal for potential market bottoms

        https://www.tradingview.com/script/xqJvYkWE-Williams-VIX-Fix-Finds-Market-Bottoms/
        https://www.stockcharts.com/school/doku.php?id=chart_school:technical_indicators:williams_vix_fix_fix

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - vix_length (int): Controls the vix length calculation. Default is 22.
    - mult (float): Controls the mult calculation. Default is 2.0.
    - bbl (int): Controls the bbl calculation. Default is 20.
    - ph (float): Controls the ph calculation. Default is 0.85.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``williams_vix_fix``, ``williams_vix_fix_upper_band``, ``williams_vix_fix_lower_band``, ``williams_vix_fix_mid_line``, ``williams_vix_fix_range_high``, ``williams_vix_fix_signal``, ``williams_vix_fix_green_flash``.

Column meaning + practical usage:
    williams_vix_fix:
        Output component; interpret its level or state using the Description and Formula above.
    williams_vix_fix_upper_band:
        Output component; interpret its level or state using the Description and Formula above.
    williams_vix_fix_lower_band:
        Output component; interpret its level or state using the Description and Formula above.
    williams_vix_fix_mid_line:
        Output component; interpret its level or state using the Description and Formula above.
    williams_vix_fix_range_high:
        Output component; interpret its level or state using the Description and Formula above.
    williams_vix_fix_signal:
        Output component; interpret its level or state using the Description and Formula above.
    williams_vix_fix_green_flash:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['williams_vix_fix', 'williams_vix_fix_upper_band', 'williams_vix_fix_lower_band', 'williams_vix_fix_mid_line', 'williams_vix_fix_range_high', 'williams_vix_fix_signal', 'williams_vix_fix_green_flash']
    df[columns] = bta.williams_vix_fix(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.williams_vix_fix(df['high'], df['low'])
    df['custom_williams_vix_fix'] = result['williams_vix_fix']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.williams_vix_fix(df['high'], df['low']).add_prefix('williams_vix_fix_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.williams_vix_fix()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'williams_vix_fix_upper_band', 'williams_vix_fix_lower_band']].dropna()

More info:
    https://www.tradingview.com/script/xqJvYkWE-Williams-VIX-Fix-Finds-Market-Bottoms/
    https://www.stockcharts.com/school/doku.php?id=chart_school:technical_indicators:williams_vix_fix_fix

# Volume

## Accumulation Distribution Index
Name:
    Accumulation/Distribution Index (ADI)

Description:
    The ADI acts as a leading indicator of price movements. It is calculated using the
        high, low, close, and volume data. The indicator evaluates the relationship between
        price and volume, aiming to identify divergences that may precede price movements.

        https://www.investopedia.com/terms/a/accumulationdistribution.asp

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``adi``.

Column meaning + practical usage:
    adi:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['adi'] = bta.accumulation_distribution_index(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.accumulation_distribution_index(df['high'], df['low'], df['close'], df['volume'])
    df['custom_accumulation_distribution_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.accumulation_distribution_index(df['high'], df['low'], df['close'], df['volume']).rename('accumulation_distribution_index_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'adi']].dropna()

More info:
    https://www.investopedia.com/terms/a/accumulationdistribution.asp

## Accumulation Distribution Oscillator
Name:
    Accumulation Distribution Oscillator

Description:
    Accumulation/Distribution Oscillator (ADOSC)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - fast_length (int): Controls the fast length calculation. Default is 3.
    - slow_length (int): Controls the slow length calculation. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``adosc``.

Column meaning + practical usage:
    adosc:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['adosc'] = bta.accumulation_distribution_oscillator(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.accumulation_distribution_oscillator(df['high'], df['low'], df['close'], df['volume'])
    df['custom_accumulation_distribution_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.accumulation_distribution_oscillator(df['high'], df['low'], df['close'], df['volume']).rename('accumulation_distribution_oscillator_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'adosc']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Accumulation On Balance Volume
Name:
    Accumulation On Balance Volume (AOBV)

Description:
    The Accumulation On Balance Volume (AOBV) is an enhanced version of the classic
        On Balance Volume (OBV) indicator. It uses multiple moving averages of the OBV
        to generate trading signals based on the relationship between these averages.
        This indicator also incorporates min/max values over specified lookback periods,
        as well as 'run' signals that indicate when the fast MA has been consistently above
        (long run) or below (short run) the slow MA for a specified number of periods.

        https://www.investopedia.com/terms/o/onbalancevolume.asp
        https://school.stockcharts.com/doku.php?id=technical_indicators:on_balance_volume_obv

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - fast_length (int): Controls the fast length calculation. Default is 4.
    - slow_length (int): Controls the slow length calculation. Default is 12.
    - max_lookback (int): Controls the max lookback calculation. Default is 2.
    - min_lookback (int): Controls the min lookback calculation. Default is 2.
    - ma_type (str): Controls the ma type calculation. Default is 'EMA'.
    - run_length (int): Controls the run length calculation. Default is 2.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``obv``, ``obv_min``, ``obv_max``, ``obv_fast``, ``obv_slow``, ``obv_long_run``, ``obv_short_run``.

Column meaning + practical usage:
    obv:
        Output component; interpret its level or state using the Description and Formula above.
    obv_min:
        Output component; interpret its level or state using the Description and Formula above.
    obv_max:
        Output component; interpret its level or state using the Description and Formula above.
    obv_fast:
        Output component; interpret its level or state using the Description and Formula above.
    obv_slow:
        Output component; interpret its level or state using the Description and Formula above.
    obv_long_run:
        Output component; interpret its level or state using the Description and Formula above.
    obv_short_run:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.accumulation_on_balance_volume(df['close'], df['volume'])

    # Method 2: Access an individual output
    result = bta.accumulation_on_balance_volume(df['close'], df['volume'])
    primary = result['obv']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    https://www.investopedia.com/terms/o/onbalancevolume.asp
    https://school.stockcharts.com/doku.php?id=technical_indicators:on_balance_volume_obv

## Breakout Volume
Name:
    Breakout Volume

Description:
    Closed-bar outputs for Breakout Volume.
    First finite candle on the reference path (one-based):
    prior_volume_peak=2.
    Event or state columns: volume_breakout.

Sources:
    racer8, Pine Script v4, archive 109436, revision 204123.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/VmfHaNHX_Breakout%20Volume.pine

Formula:
    Compare volume to the prior rolling maximum.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns prior_volume_peak, volume_breakout.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['prior_volume_peak', 'volume_breakout']
    df[columns] = bta.breakout_volume(df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.breakout_volume(length=52, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Buy Sell Volume Period
Name:
    Buy Sell Volume Period

Description:
    Closed-bar calculations for BS with Period.
    First finite candle on the reference path (one-based): bsvp_buy=1, bsvp_sell=1, bsvp_sum_buy=14, bsvp_sum_sell=14.

Sources:
    AVKcrypto, Pine Script v6, archive 121287, revision 218947 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/ikakGo8Y_BS%20with%20Period.pine

Formula:
    Split volume by close location. Flat candles contribute zero on each side. Sum the trailing allocations.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns bsvp_buy, bsvp_sell, bsvp_sum_buy, bsvp_sum_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['bsvp_buy', 'bsvp_sell', 'bsvp_sum_buy', 'bsvp_sum_sell']] = bta.buy_sell_volume_period(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.buy_sell_volume_period(length=17, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Chaikin Money Flow
Name:
    Chaikin Money Flow (CMF)

Description:
    The Chaikin Money Flow measures the amount of Money Flow Volume over a specific period.
        It combines price and volume to form an indicator used to measure buying and selling
        pressure. A positive value indicates buying pressure, while a negative value suggests
        selling pressure.

        https://www.investopedia.com/terms/c/chaikinmoneyflow.asp

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for window. None is ignored. Both names must agree if set.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - window (int): Controls the window calculation. Default is 20.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``cmf``.

Column meaning + practical usage:
    cmf:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['cmf'] = bta.chaikin_money_flow(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.chaikin_money_flow(df['high'], df['low'], df['close'], df['volume'])
    df['custom_chaikin_money_flow'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.chaikin_money_flow(df['high'], df['low'], df['close'], df['volume']).rename('chaikin_money_flow_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'cmf']].dropna()

More info:
    https://www.investopedia.com/terms/c/chaikinmoneyflow.asp

## Closing Range
Name:
    Closing Range

Description:
    Closed-bar calculations for Closing Range.
    First finite candle on the reference path (one-based): closing_range_value=1, closing_range_mean=15.

Sources:
    drewby4321, Pine Script v4, archive 82741, revision 171238 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/3DFjWWkF_Closing%20Range.pine

Formula:
    Extend a fully gapped bar to the prior range edge when enabled. Center close location and optionally weight by volume.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 15.
    - close_gaps (bool): Extend gaps to prior range. Default is True.
    - apply_volume (bool): Weight by volume. Default is True.
    - threshold (float): Comparison level. Default is 0.5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns closing_range_value, closing_range_mean.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['closing_range_value', 'closing_range_mean']] = bta.closing_range(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.closing_range(length=9, close_gaps=False, apply_volume=False, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Cumulative Volume Delta
Name:
    Cumulative Volume Delta

Description:
    Estimate directional volume from candle geometry. The first nonzero range seeds both EMAs. Missing or zero ranges skip the volume update.

Sources:
    Ankit_1618, Cumulative Volume Delta, Pine Script v4, revision 222606.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/lsDHdn0H_Cumulative%20Volume%20Delta.pine

Formula:
    Split wick volume equally and assign body volume by direction. Smooth each side, subtract sells from buys and smooth the stronger side again.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): EMA period for both stages. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns cvd_buy, cvd_sell, cvd_strength, cvd.
    Returns None for fewer than 1 rows.

Column meaning + practical usage:
    cvd_buy:
        Estimated buying volume EMA.
    cvd_sell:
        Estimated selling volume EMA.
    cvd_strength:
        EMA of the larger side.
    cvd:
        Smoothed delta. This is neither tick order flow nor a running sum.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct multi-column assignment
    columns = ['cvd_buy', 'cvd_sell', 'cvd_strength', 'cvd']
    df[columns] = bta.cumulative_volume_delta(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join with distinct labels
    result = bta.cumulative_volume_delta(df['open'], df['high'], df['low'], df['close'], df['volume'])
    df = df.join(result.add_prefix("study_"))

    # Method 3: Access the first output with an alternate window
    fast = df.bta.cumulative_volume_delta(length=7, prefix='fast', lookahead=False)
    df['fast_value'] = fast['fast_cvd_buy']

More info:
    Each value uses only information available at candle close.

## Directional Volume Average
Name:
    Directional Volume Average

Description:
    Closed-bar calculations for Moving Average of Volume for Up and Down Closes.
    First finite candle on the reference path (one-based): dva_up=7, dva_down=7.

Sources:
    mfgfund, Pine Script v5, archive 251, revision 251 (MPL-2.0).
    https://www.tradingview.com/script/vbCQ6dwt-Moving-Average-of-Volume-for-Up-and-Down-Closes/

Formula:
    Average volume separately for bullish and bearish candles. Dojis contribute zero to both.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 7.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dva_up, dva_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['dva_up', 'dva_down']] = bta.directional_volume_average(df['open'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.directional_volume_average(length=10, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Double Volume Oscillator
Name:
    Double Volume Oscillator

Description:
    Closed-bar outputs for Double Volume Oscillator.
    First finite candle on the reference path (one-based):
    dvo_first=200, dvo_second=100.

Sources:
    Naji_EL_HAJJ_HASSAN, Pine Script v5, archive 91981, revision 182572.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/DBm9wVBj_Double%20Volume%20Oscillator.pine

Formula:
    Two independent absolute EMA spreads of volume.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - volume (pd.Series): Candle volume values.
    - fast (int): Fast in bars. Default is 50.
    - slow (int): Slow in bars. Default is 200.
    - fast2 (int): Fast2 in bars. Default is 20.
    - slow2 (int): Slow2 in bars. Default is 100.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dvo_first, dvo_second.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['dvo_first', 'dvo_second']
    df[columns] = bta.double_volume_oscillator(df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.double_volume_oscillator(fast=52, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Dynamic Money Flow
Name:
    Dynamic Money Flow

Description:
    Closed-bar outputs for Dynamic Money Flow with color switch  [aamonkey].
    First finite candle on the reference path (one-based):
    dmf=21.

Sources:
    aamonkey, Pine Script v4, archive 121471, revision 219181.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/iwpsd6lr_Dynamic%20Money%20Flow%20with%20color%20switch%20%20%5Baamonkey%5D.pine

Formula:
    Volume-normalized Wilder average of close change and residual true range pressure.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dmf.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['dmf']
    df[columns] = bta.dynamic_money_flow(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.dynamic_money_flow(length=22, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Ease Of Movement
Name:
    Ease of Movement (EoM, EMV)

Description:
    Ease of Movement (EoM, EMV) and Signal Ease of Movement (SMA of EoM)
        Relates an asset's price change to its volume and is useful for assessing trend strength.
        The SMA of the EoM serves as a signal line for the indicator. Positive values indicate
        the price is increasing with relative ease, while negative values suggest price is
        decreasing with relative ease.

        https://www.investopedia.com/terms/e/easeofmovement.asp

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - volume (pandas.Series): Traded volume.
    - eom_length (int): Controls the eom length calculation. Default is 14.
    - seom_length (int): Controls the seom length calculation. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``eom``, ``seom``.

Column meaning + practical usage:
    eom:
        Output component; interpret its level or state using the Description and Formula above.
    seom:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.ease_of_movement(df['high'], df['low'], df['volume'])

    # Method 2: Access an individual output
    result = bta.ease_of_movement(df['high'], df['low'], df['volume'])
    primary = result['eom']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    https://www.investopedia.com/terms/e/easeofmovement.asp

## Exceptional Volume Spike
Name:
    Exceptional Volume Spike

Description:
    Closed-bar outputs for Exceptional Volume Spike - Potential Trend Reversal Indicator.
    First finite candle on the reference path (one-based):
    evs_high=1, evs_low=1, evs_ema=20.
    Event or state columns: evs_spike, evs_up, evs_down.

Sources:
    Tradager, Pine Script v5, archive 990, revision 991.
    https://www.tradingview.com/script/pT083ycf-Exceptional-Volume-Spike-Potential-Trend-Reversal-Indicator/

Formula:
    Compare EMAs of extraordinary and ordinary volume with rolling extremes and a price EMA.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - lookback (int): Lookback in bars. Default is 200.
    - length (int): Length in bars. Default is 20.
    - threshold (float): Trigger level. Default is 4.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns evs_high, evs_low, evs_ema, evs_spike, evs_up, evs_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['evs_high', 'evs_low', 'evs_ema', 'evs_spike', 'evs_up', 'evs_down']
    df[columns] = bta.exceptional_volume_spike(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.exceptional_volume_spike(lookback=202, threshold=2.0, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Extreme Volumes
Name:
    Extreme Volumes

Description:
    Closed-bar outputs for Extreme Volumes.
    First finite candle on the reference path (one-based):
    extreme_ratio=200.
    Event or state columns: extreme_event, extreme_count.

Sources:
    LucasVivien, Pine Script v4, archive 4599, revision 4613.
    https://www.tradingview.com/script/QfvTPagG-Extreme-Volumes/

Formula:
    Count bars whose volume multiple reaches the threshold.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 200.
    - threshold (float): Trigger level. Default is 5.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns extreme_ratio, extreme_event, extreme_count.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['extreme_ratio', 'extreme_event', 'extreme_count']
    df[columns] = bta.extreme_volumes(df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.extreme_volumes(length=202, threshold=2.0, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Fear Greed Oscillator
Name:
    Fear Greed Oscillator

Description:
    Closed-bar outputs for Fear and Greed Oscillator.
    First finite candle on the reference path (one-based):
    fear_greed=47.

Sources:
    MADALGO, Pine Script v5, archive 123326, revision 221493.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/kwCBE3Ql_Fear%20and%20Greed%20Oscillator.pine

Formula:
    Weighted mean of standardized ATR, MACD histogram, RSI and volume.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 14.
    - fast (int): Fast in bars. Default is 12.
    - slow (int): Slow in bars. Default is 26.
    - signal (int): Signal in bars. Default is 9.
    - volume_length (int): Volume length in bars. Default is 14.
    - w_atr (float): W atr coefficient. Default is 1.0.
    - w_macd (float): W macd coefficient. Default is 1.0.
    - w_rsi (float): W rsi coefficient. Default is 1.0.
    - w_volume (float): W volume coefficient. Default is 1.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns fear_greed.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['fear_greed']
    df[columns] = bta.fear_greed_oscillator(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.fear_greed_oscillator(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Force Index
Name:
    Force Index (FI)

Description:
    The Force Index (FI) illustrates how strong the actual buying or selling pressure is.
        It combines price movement and volume to quantify the force behind a price move.
        A rising FI indicates increasing buying pressure, while a falling FI suggests
        increasing selling pressure.

        https://www.investopedia.com/terms/f/force-index.asp

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for window. None is ignored. Both names must agree if set.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - window (int): Controls the window calculation. Default is 13.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``fi``.

Column meaning + practical usage:
    fi:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['fi'] = bta.force_index(df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.force_index(df['close'], df['volume'])
    df['custom_force_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.force_index(df['close'], df['volume']).rename('force_index_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'fi']].dropna()

More info:
    https://www.investopedia.com/terms/f/force-index.asp

## High Liquidity Threshold
Name:
    High Liquidity Threshold

Description:
    Closed-bar calculations for High Liquidity Zones and Threshold Volume.
    First finite candle on the reference path (one-based): hlt_threshold=20, hlt_mean=39, hlt_high=1.

Sources:
    LeafAlgo, Pine Script v5, archive 1477, revision 1478 (MPL-2.0).
    https://www.tradingview.com/script/slCXI7fU-High-Liquidity-Zones-and-Threshold-Volume/

Formula:
    Scale mean volume by the threshold percentage. Compare volume to this level and smooth the level.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 20.
    - threshold (float): Comparison level. Default is 100.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hlt_threshold, hlt_mean, hlt_high.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hlt_threshold', 'hlt_mean', 'hlt_high']] = bta.high_liquidity_threshold(df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.high_liquidity_threshold(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Hybrid Volume Spread
Name:
    Hybrid Volume Spread

Description:
    Closed-bar outputs for Hybrid Volume Spread Analysis.
    First finite candle on the reference path (one-based):
    hvs=10, hvs_signal=29.
    Event or state columns: hvs_up, hvs_down, hvs_trend_up, hvs_trend_down.

Sources:
    traderharikrishna, Pine Script v6, archive 29170, revision 54534.
    https://github.com/eddiebelaval/openclaw-tradingview/blob/22db21575d57acd50c5faebc9e949d9767527928/pinescript/oscillators/hybrid-volume-spread-analysis.pine

Formula:
    EMA body multiplied by the volume ratio, its EMA and zero crossings.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 10.
    - smoothing (int): Smoothing in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hvs, hvs_signal, hvs_up, hvs_down, hvs_trend_up, hvs_trend_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['hvs', 'hvs_signal', 'hvs_up', 'hvs_down', 'hvs_trend_up', 'hvs_trend_down']
    df[columns] = bta.hybrid_volume_spread(df['open'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.hybrid_volume_spread(length=12, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Klinger Volume Oscillator
Name:
    Klinger Volume Oscillator

Description:
    Klinger Volume Oscillator (KVO)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - fast_length (int): Controls the fast length calculation. Default is 34.
    - slow_length (int): Controls the slow length calculation. Default is 55.
    - signal_length (int): Controls the signal length calculation. Default is 13.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``kvo``, ``kvo_signal``, ``kvo_hist``.

Column meaning + practical usage:
    kvo:
        Output component; interpret its level or state using the Description and Formula above.
    kvo_signal:
        Output component; interpret its level or state using the Description and Formula above.
    kvo_hist:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.klinger_volume_oscillator(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Access an individual output
    result = bta.klinger_volume_oscillator(df['high'], df['low'], df['close'], df['volume'])
    primary = result['kvo']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.

## Linearity Finder
Name:
    Linearity Finder

Description:
    Closed-bar outputs for LinearityFinder.
    First finite candle on the reference path (one-based):
    lf_volume=25, lf_deviation=25.

Sources:
    AlexD169, Pine Script v5, archive 4597, revision 4611.
    https://www.tradingview.com/script/F7I6y83D-linearityfinder/

Formula:
    Stochastic location of mean volume and closing price deviation.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 24.
    - mixing (int): Mixing in bars. Default is 1000.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns lf_volume, lf_deviation.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['lf_volume', 'lf_deviation']
    df[columns] = bta.linearity_finder(df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.linearity_finder(length=26, mixing=40, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Market Pressure Differential
Name:
    Market Pressure Differential

Description:
    Closed-bar outputs for Market Pressure Differential (MPD) [SharpStrat].
    First finite candle on the reference path (one-based):
    mpd=299, mpd_upper=299, mpd_lower=299.

Sources:
    SharpStrat, Pine Script v6, archive 109112, revision 203736.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/VPQKjQGh_Market%20Pressure%20Differential%20%28MPD%29%20%5BSharpStrat%5D.pine

Formula:
    EMA of weighted body and wick imbalance scaled by deviation and projected in ATR units.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 100.
    - atr_length (int): Atr length in bars. Default is 21.
    - scale (float): ATR multiplier. Default is 1.0.
    - window (int): Window in bars. Default is 200.
    - body_weight (float): Body weight coefficient. Default is 0.5.
    - wick_weight (float): Wick weight coefficient. Default is 0.5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mpd, mpd_upper, mpd_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['mpd', 'mpd_upper', 'mpd_lower']
    df[columns] = bta.market_pressure_differential(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.market_pressure_differential(length=102, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Money Flow Index
Name:
    Money Flow Index (MFI)

Description:
    The Money Flow Index (MFI) uses both price and volume to measure buying and selling pressure.
        It is often referred to as volume-weighted RSI. MFI is a momentum indicator that analyzes
        the flow of money into and out of an asset. Values above 80 are considered overbought,
        while values below 20 are considered oversold.

        https://www.investopedia.com/terms/m/mfi.asp

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for window. None is ignored. Both names must agree if set.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - window (int): Controls the window calculation. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``mfi``.

Column meaning + practical usage:
    mfi:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['mfi'] = bta.money_flow_index(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.money_flow_index(df['high'], df['low'], df['close'], df['volume'])
    df['custom_money_flow_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.money_flow_index(df['high'], df['low'], df['close'], df['volume']).rename('money_flow_index_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'mfi']].dropna()

More info:
    https://www.investopedia.com/terms/m/mfi.asp

## Negative Volume Index
Name:
    Negative Volume Index (NVI)

Description:
    A cumulative, 1000-based index that changes only when volume is lower than
    on the previous bar. On a qualifying bar, the previous NVI is multiplied by
    ``1 + close.pct_change()``; otherwise it is carried forward unchanged. An
    EMA or SMA signal provides a smoothed comparison baseline.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Closing prices.
    - volume (pd.Series): Traded volume.
    - signal_type (str): ``EMA`` or ``SMA``. Default is ``EMA``.
    - signal_length (int): Signal smoothing length. Default is 255.
    - offset (int): Number of rows to shift all outputs. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive.
    - prefix (str): Optional prefix applied to every output column.

Returns:
    pd.DataFrame: Index-aligned columns ``nvi`` and ``nvi_signal`` (prefixed
    when requested).

Examples:
    import bamboo_ta as bta

    # Method 1: Add both index-aligned outputs
    df[['nvi', 'nvi_signal']] = bta.negative_volume_index(
        df['close'], df['volume']
    )

    # Method 2: Access an individual output
    result = bta.negative_volume_index(
        df['close'], df['volume']
    )
    primary = result['nvi']
    print(primary.tail())

    # Method 3: Use the DataFrame accessor
    result = df.bta.negative_volume_index(signal_length=255)

    # Practical usage: compare the cumulative index with its signal
    bullish_volume_regime = result['nvi'] > result['nvi_signal']

More info:
    Norman Fosback's conventional recursive, 1000-based Negative Volume Index.

## On Balance Volume
Name:
    On Balance Volume (OBV)

Description:
    The On Balance Volume (OBV) indicator measures buying and selling pressure by accumulating
        volume based on price movements. When the close price is higher than the previous close,
        the volume is added to the OBV; when lower, it's subtracted. Rising OBV indicates buying
        pressure, and falling OBV suggests selling pressure. This implementation includes an
        optional signal line for additional trend confirmation.

        https://www.investopedia.com/terms/o/onbalancevolume.asp

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - signal_type (str): Controls the signal type calculation. Default is 'SMA'.
    - signal_length (int): Controls the signal length calculation. Default is 21.
    - show_signal (bool): Controls the show signal calculation. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``obv``, ``signal``.

Column meaning + practical usage:
    obv:
        Output component; interpret its level or state using the Description and Formula above.
    signal:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.on_balance_volume(df['close'], df['volume'])

    # Method 2: Access an individual output
    result = bta.on_balance_volume(df['close'], df['volume'])
    primary = result['obv']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    https://www.investopedia.com/terms/o/onbalancevolume.asp

## On Balance Volume Oscillator
Name:
    On Balance Volume (OBV) Oscillator

Description:
    The On Balance Volume (OBV) Oscillator measures the difference between the OBV and its
        Exponential Moving Average (EMA). It helps in identifying trends and confirming price
        movements. An increasing OBV oscillator indicates buying pressure, while a decreasing
        one indicates selling pressure. Crossovers of the zero line can be used as potential
        trading signals.

        https://www.investopedia.com/terms/o/onbalancevolume.asp

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - length (int): Primary lookback length. Default is 20.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``obv_oscillator``.

Column meaning + practical usage:
    obv_oscillator:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['obv_oscillator'] = bta.on_balance_volume_oscillator(df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.on_balance_volume_oscillator(df['close'], df['volume'])
    df['custom_on_balance_volume_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.on_balance_volume_oscillator(df['close'], df['volume']).rename('on_balance_volume_oscillator_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'obv_oscillator']].dropna()

More info:
    https://www.investopedia.com/terms/o/onbalancevolume.asp

## Per Volume Price Impact
Name:
    Per Volume Price Impact

Description:
    Zero volume is undefined. A flat range is zero only in raw mode. This is a
    candle proxy.
    Earliest meaningful default value or event on a dense series: candle 1.

Sources:
    Yuhui_w, Pine Script v5, archive 4873, revision 4887.
    https://www.tradingview.com/script/5V9MbCEG-Per-Volume-Price-Impact/

Formula:
    Measure high minus low per unit of volume, optionally using the natural
    logarithm.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - volume (pd.Series): Candle volume values.
    - logarithmic (bool): Apply the natural logarithm. Default is True.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns price_impact.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['price_impact']
    df[columns] = bta.per_volume_price_impact(df['high'], df['low'], df['volume'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.per_volume_price_impact(logarithmic=False, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Positive Volume Index
Name:
    Positive Volume Index (PVI)

Description:
    A cumulative, 1000-based index that changes only when volume is higher than
    on the previous bar. On a qualifying bar, the previous PVI is multiplied by
    ``1 + close.pct_change()``; otherwise it is carried forward unchanged. An
    EMA or SMA signal provides a smoothed comparison baseline.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Closing prices.
    - volume (pd.Series): Traded volume.
    - signal_type (str): ``EMA`` or ``SMA``. Default is ``EMA``.
    - signal_length (int): Signal smoothing length. Default is 255.
    - offset (int): Number of rows to shift all outputs. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive.
    - prefix (str): Optional prefix applied to every output column.

Returns:
    pd.DataFrame: Index-aligned columns ``pvi`` and ``pvi_signal`` (prefixed
    when requested).

Examples:
    import bamboo_ta as bta

    # Method 1: Add both index-aligned outputs
    df[['pvi', 'pvi_signal']] = bta.positive_volume_index(
        df['close'], df['volume']
    )

    # Method 2: Access an individual output
    result = bta.positive_volume_index(
        df['close'], df['volume']
    )
    primary = result['pvi']
    print(primary.tail())

    # Method 3: Use the DataFrame accessor
    result = df.bta.positive_volume_index(signal_length=255)

    # Practical usage: compare the cumulative index with its signal
    bullish_volume_regime = result['pvi'] > result['pvi_signal']

More info:
    Norman Fosback's conventional recursive, 1000-based Positive Volume Index.

## Price Volume
Name:
    Price Volume

Description:
    Price-Volume (PVOL)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - signed (bool): Controls the signed calculation. Default is False.
    - column (str): Controls the column calculation. Default is 'close'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``pvol``.

Column meaning + practical usage:
    pvol:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.price_volume(df['close'], df['volume'])

    # Method 2: Access an individual output
    result = bta.price_volume(df['close'], df['volume'])
    primary = result['pvol']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.

## Price Volume Coherence
Name:
    Price Volume Coherence

Description:
    Closed-bar outputs for Price Action & Volume Coherence Analyzer.
    First finite candle on the reference path (one-based):
    pv_coherence=1.
    Event or state columns: coherent_high, coherent_low.

Sources:
    alegorico, Pine Script v5, archive 92967, revision 183779.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/EFr5NavL_Price%20Action%20%26%20Volume%20Coherence%20Analyzer.pine

Formula:
    Centered ratio of relative range to relative volume.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 20.
    - equilibrium (float): Equilibrium coefficient. Default is 1.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pv_coherence, coherent_high, coherent_low.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['pv_coherence', 'coherent_high', 'coherent_low']
    df[columns] = bta.price_volume_coherence(df['high'], df['low'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.price_volume_coherence(length=22, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Price Volume Rank
Name:
    Price Volume Rank

Description:
    Price Volume Rank (PVR)

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``pvr``.

Column meaning + practical usage:
    pvr:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['pvr'] = bta.price_volume_rank(df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.price_volume_rank(df['close'], df['volume'])
    df['custom_price_volume_rank'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.price_volume_rank(df['close'], df['volume']).rename('price_volume_rank_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'pvr']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Price Volume Stochastic Divergence
Name:
    Price and Volume Stochastic Divergence [MW]

Description:
    Compares percent-ranked stochastic transforms of an EMA delta, a price EMA,
    and estimated cumulative volume delta. Boolean columns identify new and
    resuming bullish or bearish divergence conditions. Oscillator columns range
    from 0 to 100 after sufficient warm-up data.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Opening prices.
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - close (pd.Series): Closing prices.
    - volume (pd.Series): Traded volume.
    - cvd_period (int): EMA length for estimated volume delta. Default is 14.
    - ema1 (int): Fast price EMA length. Default is 27.
    - ema2 (int): Slow price EMA length. Default is 108.
    - smooth_k (int): Percent-rank smoothing length. Default is 3.
    - stoch_len (int): Percent-rank lookback. Default is 14.
    - offset (int): Number of rows to shift all outputs. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive.
    - prefix (str): Optional prefix applied to every output column.

Returns:
    pd.DataFrame: Columns ``pvsd_ema_delta_k``, ``pvsd_ema_k``,
    ``pvsd_cvd_k``, ``pvsd_bullish_signal``, ``pvsd_bearish_signal``,
    ``pvsd_bullish_resuming``, and ``pvsd_bearish_resuming``. A supplied
    prefix is prepended to each name.

Examples:
    import bamboo_ta as bta
    columns = [
        'pvsd_ema_delta_k', 'pvsd_ema_k', 'pvsd_cvd_k',
        'pvsd_bullish_signal', 'pvsd_bearish_signal',
        'pvsd_bullish_resuming', 'pvsd_bearish_resuming',
    ]

    # Method 1: Direct multi-column assignment
    columns = ['pvsd_ema_delta_k', 'pvsd_ema_k', 'pvsd_cvd_k', 'pvsd_bullish_signal', 'pvsd_bearish_signal', 'pvsd_bullish_resuming', 'pvsd_bearish_resuming']
    df[columns] = bta.price_volume_stochastic_divergence(
        df['open'], df['high'], df['low'], df['close'], df['volume']
    )

    # Method 2: Named result and individual column access
    result = bta.price_volume_stochastic_divergence(
        df['open'], df['high'], df['low'], df['close'], df['volume']
    )
    df['custom_pvsd_ema_delta_k'] = result['pvsd_ema_delta_k']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.price_volume_stochastic_divergence(
        df['open'], df['high'], df['low'], df['close'], df['volume']
    ).add_prefix('price_volume_stochastic_divergence_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.price_volume_stochastic_divergence()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: select rows where pvsd_bullish_signal is active
    signals = df.loc[df['pvsd_bullish_signal'].fillna(False)]

More info:
    Repository-specific Pine Script port; see ``_percentrank`` and signal formulas in this module.

## Price Volume Trend
Name:
    Price Volume Trend

Description:
    Price Volume Trend

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - fillna (bool): Optional missing-value fill directive. Default is False.
    - smoothing_factor (int | None): Controls the smoothing factor calculation. Default is None.
    - signal_type (str): Controls the signal type calculation. Default is 'SMA'.
    - signal_length (int): Controls the signal length calculation. Default is 21.
    - dropnans (bool): Controls the dropnans calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``price_volume_trend``, ``signal``.

Column meaning + practical usage:
    price_volume_trend:
        Output component; interpret its level or state using the Description and Formula above.
    signal:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.price_volume_trend(df['close'], df['volume'])

    # Method 2: Access an individual output
    result = bta.price_volume_trend(df['close'], df['volume'])
    primary = result['price_volume_trend']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.

## Relative Volume
Name:
    Relative Volume

Description:
    Relative Volume

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for window. None is ignored. Both names must agree if set.
    - volume (pandas.Series): Traded volume.
    - window (int): Controls the window calculation. Default is 24.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``rvol``.

Column meaning + practical usage:
    rvol:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['rvol'] = bta.relative_volume(df['volume'])

    # Method 2: Named result and custom column
    result = bta.relative_volume(df['volume'])
    df['custom_relative_volume'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.relative_volume(df['volume']).rename('relative_volume_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'rvol']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Smart Money Volume Index
Name:
    Smart Money Volume Index [AlgoAlpha]

Description:
    Pine Script conversion of "Smart Money Volume Index [AlgoAlpha]".
        It compares normalized smart-vs-dumb money pressure using NVI/PVI-derived RSI flows,
        then builds buy/sell interest indices and a net interest oscillator.

        Key Features:
        - NVI and PVI baseline separation with EMA(255)
        - RSI-based flow ratios for buy/sell pressure
        - Rolling summation and peak normalization
        - Compare mode (separate buy/sell) and Net mode (single net oscillator)
        - High-interest threshold states and cross signals

        Based on TradingView script:
        "Smart Money Volume Index [AlgoAlpha]"

Formula:
    - dumb = PVI - EMA(PVI, 255)
        - smart = NVI - EMA(NVI, 255)
        - drsi = RSI(dumb, flow_period), srsi = RSI(smart, flow_period)
        - r_buy = srsi / drsi
        - r_sell = (100 - srsi) / (100 - drsi)
        - sums_buy = SUM(r_buy, index_period), sums_sell = SUM(r_sell, index_period)
        - peak = HIGHEST(max(sums_buy, sums_sell), normalization_period)
        - index_buy = sums_buy / peak, index_sell = sums_sell / peak
        - net_index = index_buy - index_sell

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - mode (str): Controls the mode calculation. Default is 'Net'.
    - index_period (int): Controls the index period calculation. Default is 25.
    - flow_period (int): Controls the flow period calculation. Default is 14.
    - normalization_period (int): Controls the normalization period calculation. Default is 500.
    - high_interest_threshold (float): Controls the high interest threshold calculation. Default is 0.9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``smvi_buy_index_net_25_14_500_0.9``, ``smvi_sell_index_net_25_14_500_0.9``, ``smvi_net_index_net_25_14_500_0.9``, ``smvi_signal_buy_net_25_14_500_0.9``, ``smvi_signal_sell_net_25_14_500_0.9``, ``smvi_high_buy_net_25_14_500_0.9``, ``smvi_high_sell_net_25_14_500_0.9``, ``smvi_high_buy_cross_up_net_25_14_500_0.9``, ``smvi_high_sell_cross_up_net_25_14_500_0.9``, ``smvi_high_buy_cross_down_net_25_14_500_0.9``, ``smvi_high_sell_cross_down_net_25_14_500_0.9``.

Column meaning + practical usage:
    smvi_buy_index_net_25_14_500_0.9:
        Output component; interpret its level or state using the Description and Formula above.
    smvi_sell_index_net_25_14_500_0.9:
        Output component; interpret its level or state using the Description and Formula above.
    smvi_net_index_net_25_14_500_0.9:
        Output component; interpret its level or state using the Description and Formula above.
    smvi_signal_buy_net_25_14_500_0.9:
        Output component; interpret its level or state using the Description and Formula above.
    smvi_signal_sell_net_25_14_500_0.9:
        Output component; interpret its level or state using the Description and Formula above.
    smvi_high_buy_net_25_14_500_0.9:
        Output component; interpret its level or state using the Description and Formula above.
    smvi_high_sell_net_25_14_500_0.9:
        Output component; interpret its level or state using the Description and Formula above.
    smvi_high_buy_cross_up_net_25_14_500_0.9:
        Output component; interpret its level or state using the Description and Formula above.
    smvi_high_sell_cross_up_net_25_14_500_0.9:
        Output component; interpret its level or state using the Description and Formula above.
    smvi_high_buy_cross_down_net_25_14_500_0.9:
        Output component; interpret its level or state using the Description and Formula above.
    smvi_high_sell_cross_down_net_25_14_500_0.9:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['smvi_buy_index_net_25_14_500_0.9', 'smvi_sell_index_net_25_14_500_0.9', 'smvi_net_index_net_25_14_500_0.9', 'smvi_signal_buy_net_25_14_500_0.9', 'smvi_signal_sell_net_25_14_500_0.9', 'smvi_high_buy_net_25_14_500_0.9', 'smvi_high_sell_net_25_14_500_0.9', 'smvi_high_buy_cross_up_net_25_14_500_0.9', 'smvi_high_sell_cross_up_net_25_14_500_0.9', 'smvi_high_buy_cross_down_net_25_14_500_0.9', 'smvi_high_sell_cross_down_net_25_14_500_0.9']
    df[columns] = bta.smart_money_volume_index(df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.smart_money_volume_index(df['close'], df['volume'])
    df['custom_smvi_buy_index_net_25_14_500_0.9'] = result['smvi_buy_index_net_25_14_500_0.9']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.smart_money_volume_index(df['close'], df['volume']).add_prefix('smart_money_volume_index_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'smvi_buy_index_net_25_14_500_0.9']].dropna()

More info:
    - Pine logic from: interesting_pinescripts/smart_money_volume_index.pine

## Supply Demand Volume
Name:
    Supply Demand Volume

Description:
    Closed-bar outputs for RedK_Supply/Demand Volume Viewer v3.0.
    First finite candle on the reference path (one-based):
    sd_demand=12, sd_supply=12, sd_net=12.

Sources:
    RedKTrader - May 14 2021, Pine Script v5, archive 34824, revision 65517.
    https://github.com/regalouisei/collect-tradingview/blob/246585fa868efd79b3c8b8d56a9b7b5e19851742/pinescript/editors_picks/redk-supplydemand-volume-viewer-v1.pine

Formula:
    Allocate volume by candle direction and wick fraction then apply two WMAs.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 10.
    - smoothing (int): Smoothing in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sd_demand, sd_supply, sd_net.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['sd_demand', 'sd_supply', 'sd_net']
    df[columns] = bta.supply_demand_volume(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.supply_demand_volume(length=12, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Time Relative Volume Oscillator
Name:
    Time Relative Volume Oscillator

Description:
    Time Relative Volume Oscillator

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - column (str): Controls the column calculation. Default is 'close'.
    - relative_len (int): Controls the relative len calculation. Default is 6.
    - delta_smoothing (int): Controls the delta smoothing calculation. Default is 9.
    - smoothing_line (bool): Controls the smoothing line calculation. Default is True.
    - show_total_volume (bool): Controls the show total volume calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``relative_buy_volume``, ``relative_sell_volume``, ``buy_vs_sell``, ``smoothed_delta``.

Column meaning + practical usage:
    relative_buy_volume:
        Output component; interpret its level or state using the Description and Formula above.
    relative_sell_volume:
        Output component; interpret its level or state using the Description and Formula above.
    buy_vs_sell:
        Output component; interpret its level or state using the Description and Formula above.
    smoothed_delta:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.time_relative_volume_oscillator(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Access an individual output
    result = bta.time_relative_volume_oscillator(df['high'], df['low'], df['close'], df['volume'])
    primary = result['relative_buy_volume']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.

## Trailing Average Dollar Volume
Name:
    Trailing Average Dollar Volume

Description:
    Closed-bar calculations for Trailing Average $ Volume.
    First finite candle on the reference path (one-based): tadv=20.

Sources:
    joshdm_94, Pine Script v5, archive 113764, revision 209513 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/aPFmSv42_Trailing%20Average%20%24%20Volume.pine

Formula:
    Average close times base volume in quote currency units.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns tadv.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['tadv']] = bta.trailing_average_dollar_volume(df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.trailing_average_dollar_volume(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Up Down Volume Ratio
Name:
    Up/Dn Volume Ratio

Description:
    Unchanged closes contribute to neither side. No down volume means an undefined
    ratio.
    Earliest meaningful default value or event on a dense series: candle 50.

Sources:
    teamtomkins23, Pine Script v5, archive 63717, revision 138809.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/github/n8rzz/trading-view-indicators/up-down-volume-ratio.pine

Formula:
    Divide rolling volume on rising closes by rolling volume on falling closes.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Calculation window. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns up_down_volume_ratio.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['up_down_volume_ratio']
    df[columns] = bta.up_down_volume_ratio(df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.up_down_volume_ratio(length=15, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Value Traded Per Day
Name:
    Value Traded Per Day

Description:
    Closed-bar calculations for Value traded per day.
    First finite candle on the reference path (one-based): vtpd_value=1, vtpd_mean=10.

Sources:
    doppelgunner, Pine Script v5, archive 4838, revision 4852 (MPL-2.0).
    https://www.tradingview.com/script/XEAcNBSS-Value-traded-per-day/

Formula:
    Multiply OHLC4 by volume and smooth over bars. Daily turnover requires daily candles.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vtpd_value, vtpd_mean.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vtpd_value', 'vtpd_mean']] = bta.value_traded_per_day(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.value_traded_per_day(length=13, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Vffv
Name:
    Vffv

Description:
    Closed-bar calculations for VFFV.
    First finite candle on the reference path (one-based): fv=1, vf_est=1, vf=1, vffv=1.

Sources:
    Rezazade, Pine Script v4, archive 133168, revision 233765 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/vbt9y7Ex_VFFV.pine

Formula:
    Scale candle range per volume by 100, volume per rolling range by 1/1000 and volume per bar range by 1/10000. Divide the latter by the first.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 9.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns fv, vf_est, vf, vffv.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['fv', 'vf_est', 'vf', 'vffv']] = bta.vffv(df['high'], df['low'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.vffv(length=12, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Volume Breakout Signals
Name:
    Volume Breakout Signals

Description:
    Closed-bar calculations for Volume Breakout Trading System.
    First finite candle on the reference path (one-based): vbs_buy=1, vbs_sell=1.

Sources:
    ceyhun, Pine Script v4, archive 129799, revision 229533 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/rs6zJcxR_Volume%20Breakout%20Trading%20System.pine

Formula:
    Require volume at least 1.5 times the previous bar and above average. Price relative to its mean determines direction.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 20.
    - volume_length (int): Volume length in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vbs_buy, vbs_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vbs_buy', 'vbs_sell']] = bta.volume_breakout_signals(df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volume_breakout_signals(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Volume Deviation Zones
Name:
    Volume Deviation Zones

Description:
    Closed-bar calculations for Volume with SD+2.
    First finite candle on the reference path (one-based): vdz_mean=20, vdz_upper=20, vdz_less=1, vdz_more=1, vdz_climax=1.

Sources:
    WaveRiders, Pine Script v4, archive 115507, revision 211697 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/cKkD67bs_Volume%20with%20SD%2B2.pine

Formula:
    Classify volume using strict comparisons against its mean and upper population deviation band.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 20.
    - multiplier (float): Scale factor. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vdz_mean, vdz_upper, vdz_less, vdz_more, vdz_climax.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vdz_mean', 'vdz_upper', 'vdz_less', 'vdz_more', 'vdz_climax']] = bta.volume_deviation_zones(df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volume_deviation_zones(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.

## Volume Flow Indicator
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
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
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

## Volume Momentum
Name:
    Volume Momentum

Description:
    Closed-bar outputs for Volume Momentum [BackQuant].
    First finite candle on the reference path (one-based):
    vol_momentum=68.
    Event or state columns: vm_up, vm_down.

Sources:
    BackQuant, Pine Script v6, archive 95120, revision 186454.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/GZi1DSfx_Volume%20Momentum%20%5BBackQuant%5D.pine

Formula:
    EMA of weighted interpolated percentiles of signed relative volume.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 5.
    - window (int): Window in bars. Default is 5.
    - percentile (float): Percentile from 0 to 100. Default is 50.0.
    - weight (int): Weight in bars. Default is 38.
    - smoothing (int): Smoothing in bars. Default is 23.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vol_momentum, vm_up, vm_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['vol_momentum', 'vm_up', 'vm_down']
    df[columns] = bta.volume_momentum(df['open'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volume_momentum(length=7, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Volume Profile
Name:
    Volume Profile

Description:
    Volume Profile (VP)

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - width (int): Controls the width calculation. Default is 10.
    - sort_close (bool): Controls the sort close calculation. Default is False.

Returns:
    pd.DataFrame: Columns ``low_price``, ``mean_price``, ``high_price``, ``pos_volume``, ``neg_volume``, ``total_volume``.

Column meaning + practical usage:
    low_price:
        Output component; interpret its level or state using the Description and Formula above.
    mean_price:
        Output component; interpret its level or state using the Description and Formula above.
    high_price:
        Output component; interpret its level or state using the Description and Formula above.
    pos_volume:
        Output component; interpret its level or state using the Description and Formula above.
    neg_volume:
        Output component; interpret its level or state using the Description and Formula above.
    total_volume:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.volume_profile(df['close'], df['volume'])

    # Method 2: Access an individual output
    result = bta.volume_profile(df['close'], df['volume'])
    primary = result['low_price']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.

## Volume Range Imbalance
Name:
    Volume vs Range  Imbalance Detector

Description:
    Anomalies start after the ATR seed. Hidden activity requires rising volume and
    shrinking range outside anomalies.
    Earliest meaningful default value or event on a dense series: candle 2.

Sources:
    biokon70, Pine Script v5, archive 96713, revision 188432.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/IEF92YFI_Volume%20vs%20Range%20%20Imbalance%20Detector.pine

Formula:
    Compare volume to its mean and candle width to Wilder ATR. Split anomalies by
    the closing position.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Calculation window. Default is 50.
    - volume_mult (float): Volume threshold multiplier. Default is 1.618.
    - range_mult (float): Range threshold multiplier. Default is 1.272.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns imbalance_bull, imbalance_bear, hidden_activity.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['imbalance_bull', 'imbalance_bear', 'hidden_activity']
    df[columns] = bta.volume_range_imbalance(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.volume_range_imbalance(length=20, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Volume Spread Signals
Name:
    Volume on bar VSA - signal

Description:
    The high tier includes its threshold. Equal buying and selling pressure gives no
    signal.
    Earliest meaningful default value or event on a dense series: candle 51.

Sources:
    Alex_Dyuk, Pine Script v4, archive 125974, revision 224770.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/nj1pPkYg_Volume%20on%20bar%20VSA%20-%20signal.pine

Formula:
    Rank volume and classify closes above or below the midpoint of the range
    extended by the prior close.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Calculation window. Default is 50.
    - high_rank (float): High volume percentile. Default is 85.0.
    - medium_rank (float): Medium volume percentile. Default is 40.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vsa_up, vsa_down, vsa_mid_up, vsa_mid_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['vsa_up', 'vsa_down', 'vsa_mid_up', 'vsa_mid_down']
    df[columns] = bta.volume_spread_signals(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.volume_spread_signals(length=20, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.

## Volume Supported Regression
Name:
    Volume Supported Regression

Description:
    Closed-bar outputs for TTB Volume-Supported Linear Regression Trend.
    First finite candle on the reference path (one-based):
    vsr_fast=20, vsr_slow=50, vsr_buy=20, vsr_sell=20, vsr_buy_long=50, vsr_sell_long=50.

Sources:
    LonesomeTheBlue, Pine Script v5, archive 50230, revision 91925.
    https://github.com/btcjon/pine/blob/256c5497a9a9a9dc5eecf58ed91b5f1c78edacd0/archive/TTB_VSLRT.pine

Formula:
    Scaled price slopes and short and long slopes of wick-adjusted directional volume.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - fast (int): Fast in bars. Default is 20.
    - slow (int): Slow in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vsr_fast, vsr_slow, vsr_buy, vsr_sell, vsr_buy_long, vsr_sell_long.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['vsr_fast', 'vsr_slow', 'vsr_buy', 'vsr_sell', 'vsr_buy_long', 'vsr_sell_long']
    df[columns] = bta.volume_supported_regression(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volume_supported_regression(fast=22, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.

## Volume Weighted Average Price
Name:
    Volume Weighted Average Price

Description:
    Volume Weighted Average Price

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - length (optional): Alias for window. None is ignored. Both names must agree if set.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - window (int): Controls the window calculation. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``vwap``.

Column meaning + practical usage:
    vwap:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['vwap'] = bta.volume_weighted_average_price(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.volume_weighted_average_price(df['high'], df['low'], df['close'], df['volume'])
    df['custom_volume_weighted_average_price'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.volume_weighted_average_price(df['high'], df['low'], df['close'], df['volume']).rename('volume_weighted_average_price_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'vwap']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.

## Volume Weighted Average Price Bands
Name:
    Volume Weighted Average Price Bands

Description:
    Calculates cumulative HLC3 VWAP and places bands around it using the rolling
    standard deviation of the VWAP series. ``window_size`` controls only the
    standard-deviation window; the center line remains cumulative from the first row.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - close (pd.Series): Closing prices.
    - volume (pd.Series): Traded volume.
    - window_size (int): VWAP standard-deviation window. Default is 20.
    - num_of_std (float): Band-width multiplier. Default is 1.0.
    - offset (int): Number of rows to shift all outputs. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive.
    - prefix (str): Optional prefix applied to every output column.

Returns:
    pd.DataFrame: Columns ``vwap_low``, ``vwap``, and ``vwap_high``
    (prefixed when requested).

Examples:
    import bamboo_ta as bta

    # Method 1: Return the standalone analysis table
    result = bta.volume_weighted_average_price_bands(
        df['high'], df['low'], df['close'], df['volume'], window_size=20
    )

    # Method 2: Access an individual output
    result = bta.volume_weighted_average_price_bands(
        df['high'], df['low'], df['close'], df['volume'], window_size=20
    )
    primary = result['vwap_low']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    Repository-specific cumulative VWAP band implementation.

## Vwap Divergence
Name:
    VWAP Divergence

Description:
    Calculates cumulative volume-weighted average price, a rolling-SMA ATR,
    VWAP direction, and filtered bullish/bearish divergence events. A bullish
    event requires price to rise while VWAP falls; a bearish event requires the
    inverse, with ATR, gap, range, and signal-spacing filters.

Parameters:
    - lookahead (optional): False selects backtest mode. None preserves legacy behavior. True allows chart features.
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - close (pd.Series): Closing prices.
    - open_ (pd.Series): Opening prices.
    - volume (pd.Series): Traded volume.
    - divergence_lookback (int): Price-move comparison window. Default is 5.
    - divergence_atr_multiplier (float): Required move in ATR units. Default is 3.0.
    - atr_length (int): Rolling ATR length. Default is 14.
    - min_bars_between_signals (int): Minimum signal spacing. Default is 15.
    - gap_threshold_multiplier (float): Gap rejection threshold in ATR units. Default is 1.0.
    - anchor (str): VWAP anchoring mode. Default is ``session``.
    - source (str): One of ``hlc3``, ``hl2``, ``ohlc4``, or ``close``.
    - volume_col (str): Internal volume column name. Default is ``volume``.
    - offset (int): Number of rows to shift all outputs. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive.
    - prefix (str): Optional prefix applied to every output column.

Returns:
    pd.DataFrame: Columns ``vwap``, ``atr``, ``vwap_trend``,
    ``bullish_divergence``, and ``bearish_divergence`` (prefixed when requested).

Examples:
    import bamboo_ta as bta
    columns = ['vwap', 'atr', 'vwap_trend', 'bullish_divergence', 'bearish_divergence']

    # Method 1: Return the standalone analysis table
    result = bta.vwap_divergence(
        df['high'], df['low'], df['close'], df['open'], df['volume']
    )

    # Method 2: Access an individual output
    result = bta.vwap_divergence(
        df['high'], df['low'], df['close'], df['open'], df['volume']
    )
    primary = result['vwap']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    Repository-specific divergence algorithm; formulas and filters are documented in this module.

