"""
DataFrame Accessor for Bamboo-TA Indicators

This module implements the .bta accessor for pandas DataFrames, providing convenient
access to all Bamboo-TA indicators using the familiar pandas extension API.

Usage:
    df.bta.relative_strength_index(length=14)
    df.bta.moving_average_convergence_divergence(fast=12, slow=26, signal=9, append=True)
    df.bta.bollinger_bands(length=20, std=2.0, append=True)
"""

import inspect
from typing import Any, Optional, Union

import pandas as pd

from bamboo_ta._options import _merge_alias, accessor_alias, parameter_aliases
from bamboo_ta.strategy import (
    DEFAULT_SERIES_COLUMNS,
    _is_series_parameter,
    _public_indicators,
    bind_indicator_inputs,
    public_indicator,
)


def _accessor_signature(function):
    """Expose keyword inputs without requiring the Series supplied by pandas."""
    signature = inspect.signature(function)
    options = []
    for param in signature.parameters.values():
        if param.name in DEFAULT_SERIES_COLUMNS and _is_series_parameter(function, param):
            continue
        if function.__name__ == "tos_standard_deviation_all" and param.name == "df":
            continue
        options.append(param.replace(kind=inspect.Parameter.KEYWORD_ONLY))
    controls = {"column": (str | None, None), "append": (bool, False), "overwrite": (bool, False)}
    if function.__name__ == "bollinger_bands":
        controls["std"] = (float | None, None)
    for name, (annotation, default) in controls.items():
        if name not in signature.parameters:
            options.append(
                inspect.Parameter(
                    name, inspect.Parameter.KEYWORD_ONLY, annotation=annotation, default=default
                )
            )
    return signature.replace(parameters=options)


def _accessor_help(name, function):
    """Keep accessor-specific instructions separate from the direct parameter list."""
    return (
        f"df.bta.{name} — see the bound signature for accepted keywords.\n"
        "The frame supplies matching OHLCV inputs. Pass other required inputs explicitly.\n"
        "Use append only for aligned results. Direct function reference follows.\n\n"
        + (inspect.getdoc(function) or "")
    )


def _attach_help(exports):
    """Attach the final public documentation after the package installs its adapters."""
    for name, method in vars(BambooTAAccessor).items():
        if not name.startswith("_") and name in exports and inspect.isfunction(method):
            method.__doc__ = _accessor_help(name, exports[name])


# Note: Indicators are imported at method-level to avoid circular imports
# The accessor methods dynamically import indicators from their category modules
# This allows the library to work before all indicators are refactored


@pd.api.extensions.register_dataframe_accessor("bta")
class BambooTAAccessor:
    """
    Pandas DataFrame accessor for Bamboo-TA indicators.

    Provides convenient access to all technical analysis indicators through
    the .bta namespace on DataFrame objects.

    With append=True, column conflicts raise before any output is written.
    Use overwrite=True to replace existing indicator columns. Existing OHLCV
    columns are always protected.

    Examples:
        >>> import bamboo_ta as bta
        >>> import pandas as pd
        >>>
        >>> df = pd.read_json('bamboo_ta/data/BTC_USDT-1d.json')
        >>> df.columns = ['date', 'open', 'high', 'low', 'close', 'volume']
        >>>
        >>> # Single indicator
        >>> df.bta.relative_strength_index(length=14)  # Returns Series
        >>>
        >>> # Append to DataFrame
        >>> df.bta.relative_strength_index(length=14, append=True)  # Modifies df in place
        >>>
        >>> # Multi-column result
        >>> df.bta.bollinger_bands(length=20, std=2.0, append=True)
        >>>
        >>> # Multiple indicators at once
        >>> df.bta.exponential_moving_average(length=12, append=True)
        >>> df.bta.relative_strength_index(length=7, append=True)
        >>> df.bta.moving_average_convergence_divergence(fast=12, slow=26, signal=9, append=True)
    """

    def __init__(self, pandas_obj: pd.DataFrame):
        """
        Initialize the accessor with a DataFrame.

        Args:
            pandas_obj: The DataFrame to attach to
        """
        self._df = pandas_obj
        self._indicator_cache: dict[str, callable] = {}

    def research(self, name: str, /, **kwargs: Any) -> Any:
        """Run an offline tool without appending or broadcasting its result.

        The frame supplies a missing first argument named data. Use explicit
        keyword inputs for returns, weights, trade logs and other domains.
        """
        from bamboo_ta import research

        if name not in research.__all__:
            raise ValueError(f"Unknown research function: {name!r}")
        function = getattr(research, name)
        first = next(iter(inspect.signature(function).parameters), None)
        if first == "data" and "data" not in kwargs:
            kwargs["data"] = self._df.copy(deep=True)
        return function(**kwargs)

    def _resolve_indicator(self, indicator_name: str):
        """Resolve an auto-discovered public indicator function (cached)."""
        if indicator_name in self._indicator_cache:
            return self._indicator_cache[indicator_name]

        try:
            function = public_indicator(indicator_name)
        except ValueError:
            return None
        self._indicator_cache[indicator_name] = function
        return function

    def _append_checked(self, result: pd.Series | pd.DataFrame, overwrite: bool) -> None:
        """Validate every destination before the first assignment."""
        if not isinstance(result, (pd.Series, pd.DataFrame)):
            return
        columns = result.to_frame() if isinstance(result, pd.Series) else result
        if not self._df.columns.is_unique or not columns.columns.is_unique:
            raise ValueError("Cannot append with duplicate column names")
        if not columns.index.equals(self._df.index):
            raise ValueError("Cannot append results with a different index")
        overlap = self._df.columns.intersection(columns.columns)
        protected = {"open", "high", "low", "close", "volume"}
        if len(overlap) and (not overwrite or any(str(c).lower() in protected for c in overlap)):
            raise ValueError(f"Cannot overwrite existing columns: {list(overlap)}")
        for name in columns:
            self._df[name] = columns[name]

    def _call_indicator(
        self,
        indicator_name: str,
        column: Optional[str] = None,
        append: bool = False,
        overwrite: bool = False,
        **kwargs,
    ) -> Union[pd.Series, pd.DataFrame, None]:
        """
        Internal method to call an indicator function with proper column handling.

        Args:
            indicator_name: Name of the indicator function to call (e.g., 'relative_strength_index')
            column: Column name to use (auto-detected from signature if None)
            append: Whether to append result to DataFrame
            **kwargs: Arguments to pass to the indicator function

        Returns:
            Series or DataFrame result, or None if error
        """
        indicator_func = self._resolve_indicator(indicator_name)
        if indicator_func is None:
            raise ValueError(f"Indicator '{indicator_name}' not found in any category")

        if append and not self._df.columns.is_unique:
            raise ValueError("Cannot append with duplicate column names")
        call_kwargs = dict(kwargs)
        # Some frame utilities take a literal column argument, not an OHLCV override.
        if (
            column is not None
            and "df" in kwargs
            and "column" in inspect.signature(indicator_func).parameters
        ):
            call_kwargs["column"] = column
        if indicator_name == "bollinger_bands":
            _merge_alias(call_kwargs, "std", "std_dev", error=ValueError)
        call_kwargs = bind_indicator_inputs(
            indicator_func,
            self._df,
            params=call_kwargs,
            column=column,
        )
        result = indicator_func(**call_kwargs)

        # Append to DataFrame if requested
        if append and result is not None:
            if isinstance(result, tuple) and len(result) > 0:
                result = result[0]
            self._append_checked(result, overwrite)

        return result

    # Momentum Indicators

    @accessor_alias("period", "length")
    def relative_strength_index(
        self,
        column: str = "close",
        length: int = 14,
        scalar: float = 100.0,
        drift: int = 1,
        offset: int = 0,
        fillna: bool | float | str | None = False,
        append: bool = False,
        *,
        overwrite: bool = False,
        prefix: str = "",
        lookahead: bool | None = None,
        tradingview: bool = False,
    ) -> Union[pd.Series, None]:
        """
        Relative Strength Index (RSI).

        Momentum oscillator measuring magnitude of recent price changes.

        Args:
            column: Column to calculate RSI on (default: 'close')
            length: Period length (default: 14)
            scalar: Scaling factor (default: 100.0)
            drift: Difference period (default: 1)
            offset: Shift results by N periods (default: 0)
            fillna: Fill NaN values (default: False)
            append: Append result to DataFrame (default: False)

        Returns:
            Series of RSI values, or None

        Examples:
            >>> df.bta.relative_strength_index(length=14)
            >>> df.bta.relative_strength_index(length=7, append=True)
        """
        return self._call_indicator(
            "relative_strength_index",
            column=column,
            append=append,
            overwrite=overwrite,
            prefix=prefix,
            lookahead=lookahead,
            period=length,
            tradingview=tradingview,
            drift=drift,
            scalar=scalar,
            offset=offset,
            fillna=None if fillna is False else fillna,
        )

    def moving_average_convergence_divergence(
        self,
        column: str = "close",
        fast: int = 12,
        slow: int = 26,
        signal: int = 9,
        offset: int = 0,
        fillna: bool | float | str | None = False,
        append: bool = False,
        *,
        overwrite: bool = False,
        prefix: str = "",
        lookahead: bool | None = None,
    ) -> Union[pd.DataFrame, None]:
        """
        Moving Average Convergence Divergence (MACD).

        Trend-following momentum indicator showing relationship between two MAs.

        Args:
            column: Column to calculate MACD on (default: 'close')
            fast: Fast EMA period (default: 12)
            slow: Slow EMA period (default: 26)
            signal: Signal line period (default: 9)
            offset: Shift results by N periods (default: 0)
            fillna: Fill NaN values (default: False)
            append: Append result to DataFrame (default: False)

        Returns:
            DataFrame with MACD, Signal, Histogram columns, or None

        Examples:
            >>> df.bta.moving_average_convergence_divergence(fast=12, slow=26, signal=9)
            >>> df.bta.moving_average_convergence_divergence(fast=12, slow=26, signal=9, append=True)
        """
        return self._call_indicator(
            "moving_average_convergence_divergence",
            column=column,
            append=append,
            overwrite=overwrite,
            prefix=prefix,
            lookahead=lookahead,
            fast=fast,
            slow=slow,
            signal=signal,
            offset=offset,
            fillna=fillna,
        )

    # Trend Indicators

    def simple_moving_average(
        self,
        column: str = "close",
        length: int = 20,
        offset: int = 0,
        fillna: bool | float | str | None = False,
        append: bool = False,
        *,
        overwrite: bool = False,
        prefix: str = "",
        lookahead: bool | None = None,
    ) -> Union[pd.Series, None]:
        """
        Simple Moving Average (SMA).

        Arithmetic mean of prices over specified period.

        Args:
            column: Column to calculate SMA on (default: 'close')
            length: Period length (default: 20)
            offset: Shift results by N periods (default: 0)
            fillna: Fill NaN values (default: False)
            append: Append result to DataFrame (default: False)

        Returns:
            Series of SMA values, or None

        Examples:
            >>> df.bta.simple_moving_average(length=20)
            >>> df.bta.simple_moving_average(length=20, append=True)
        """
        return self._call_indicator(
            "simple_moving_average",
            column=column,
            append=append,
            overwrite=overwrite,
            prefix=prefix,
            lookahead=lookahead,
            length=length,
            offset=offset,
            fillna=fillna,
        )

    def exponential_moving_average(
        self,
        column: str = "close",
        length: int = 12,
        offset: int = 0,
        fillna: bool | float | str | None = False,
        append: bool = False,
        *,
        overwrite: bool = False,
        prefix: str = "",
        lookahead: bool | None = None,
    ) -> Union[pd.Series, None]:
        """
        Exponential Moving Average (EMA).

        Weighted moving average giving more importance to recent prices.

        Args:
            column: Column to calculate EMA on (default: 'close')
            length: Period length (default: 12)
            offset: Shift results by N periods (default: 0)
            fillna: Fill NaN values (default: False)
            append: Append result to DataFrame (default: False)

        Returns:
            Series of EMA values, or None

        Examples:
            >>> df.bta.exponential_moving_average(length=12)
            >>> df.bta.exponential_moving_average(length=12, append=True)
        """
        return self._call_indicator(
            "exponential_moving_average",
            column=column,
            append=append,
            overwrite=overwrite,
            prefix=prefix,
            lookahead=lookahead,
            length=length,
            offset=offset,
            fillna=fillna,
        )

    # Cycle Indicators

    def even_better_sinewave(
        self,
        column: str = "close",
        length: int = 40,
        bars: int = 10,
        offset: int = 0,
        fillna: bool | float | str | None = False,
        append: bool = False,
        *,
        overwrite: bool = False,
        prefix: str = "",
        lookahead: bool | None = None,
    ) -> Union[pd.Series, None]:
        """
        Even Better SineWave (EBSW).

        Measures market cycles using a low pass filter to remove noise.

        Args:
            column: Column to calculate EBSW on (default: 'close')
            length: Maximum cycle/trend period (default: 40)
            bars: Period of low pass filtering (default: 10)
            offset: Shift results by N periods (default: 0)
            fillna: Fill NaN values (default: False)
            append: Append result to DataFrame (default: False)

        Returns:
            Series of EBSW values, or None

        Examples:
            >>> df.bta.even_better_sinewave(length=40)
            >>> df.bta.even_better_sinewave(length=40, append=True)
        """
        return self._call_indicator(
            "even_better_sinewave",
            column=column,
            append=append,
            overwrite=overwrite,
            prefix=prefix,
            lookahead=lookahead,
            length=length,
            bars=bars,
            offset=offset,
            fillna=fillna,
        )

    def heiken_ashi(
        self,
        pre_smoothing_period: int = None,
        post_smoothing_period: int = None,
        offset: int = 0,
        fillna: bool | float | str | None = False,
        append: bool = False,
        *,
        overwrite: bool = False,
        prefix: str = "",
        lookahead: bool | None = None,
    ) -> Union[pd.DataFrame, None]:
        """
        Heiken Ashi (HA) with Optional Pre and Post Smoothing.

        Heiken Ashi is a type of price chart that shares some characteristics with
        candlestick charts but differs due to the values used to plot them.

        Args:
            pre_smoothing_period: Period for EMA pre-smoothing (default: None)
            post_smoothing_period: Period for EMA post-smoothing (default: None)
            offset: Shift results by N periods (default: 0)
            fillna: Fill NaN values (default: False)
            append: Append result to DataFrame (default: False)

        Returns:
            DataFrame with HA columns, or None

        Examples:
            >>> df.bta.heiken_ashi()
            >>> df.bta.heiken_ashi(pre_smoothing_period=3, append=True)
        """
        return self._call_indicator(
            "heiken_ashi",
            append=append,
            overwrite=overwrite,
            prefix=prefix,
            lookahead=lookahead,
            pre_smoothing_period=pre_smoothing_period,
            post_smoothing_period=post_smoothing_period,
            offset=offset,
            fillna=fillna,
        )

    def smoothed_heiken_ashi(
        self,
        len_: int = 10,
        len2: int = 10,
        offset: int = 0,
        fillna: bool | float | str | None = False,
        append: bool = False,
        *,
        overwrite: bool = False,
        prefix: str = "",
        lookahead: bool | None = None,
    ) -> Union[pd.DataFrame, None]:
        """
        Smoothed Heiken Ashi with dual-level EMA smoothing.

        Applies EMA smoothing to input OHLC data, then calculates Heiken Ashi,
        then applies another EMA smoothing to the result.

        Args:
            len_: Period for first EMA smoothing (default: 10)
            len2: Period for second EMA smoothing (default: 10)
            offset: Shift results by N periods (default: 0)
            fillna: Fill NaN values (default: False)
            append: Append result to DataFrame (default: False)

        Returns:
            DataFrame with smoothed HA columns, or None

        Examples:
            >>> df.bta.smoothed_heiken_ashi()
            >>> df.bta.smoothed_heiken_ashi(len_=15, len2=15, append=True)
        """
        return self._call_indicator(
            "smoothed_heiken_ashi",
            append=append,
            overwrite=overwrite,
            prefix=prefix,
            lookahead=lookahead,
            len_=len_,
            len2=len2,
            offset=offset,
            fillna=fillna,
        )

    @accessor_alias("length", "period")
    def hansen_heiken_ashi(
        self,
        period: int = 6,
        offset: int = 0,
        fillna: bool | float | str | None = False,
        append: bool = False,
        *,
        overwrite: bool = False,
        prefix: str = "",
        lookahead: bool | None = None,
    ) -> Union[pd.DataFrame, None]:
        """
        Hansen Heiken Ashi with SMA smoothing.

        A variation of Heiken Ashi that uses SMA smoothing on OHLC values
        before calculating the Heiken Ashi transformation.

        Args:
            period: Period for SMA smoothing (default: 6)
            offset: Shift results by N periods (default: 0)
            fillna: Fill NaN values (default: False)
            append: Append result to DataFrame (default: False)

        Returns:
            DataFrame with Hansen HA columns, or None

        Examples:
            >>> df.bta.hansen_heiken_ashi()
            >>> df.bta.hansen_heiken_ashi(period=10, append=True)
        """
        return self._call_indicator(
            "hansen_heiken_ashi",
            append=append,
            overwrite=overwrite,
            prefix=prefix,
            lookahead=lookahead,
            period=period,
            offset=offset,
            fillna=fillna,
        )

    @accessor_alias("length", "window")
    def dynamic_exhaustion_bars(
        self,
        column: str = "close",
        window: int = 500,
        offset: int = 0,
        fillna: bool | float | str | None = False,
        append: bool = False,
        *,
        overwrite: bool = False,
        prefix: str = "",
        lookahead: bool | None = None,
    ) -> Union[pd.DataFrame, None]:
        """
        Dynamic Leledc Exhaustion Bars using z-score analysis.

        Identifies exhaustion conditions in price movements using statistical
        z-score analysis over a rolling window.

        Args:
            column: Column to use (default: 'close')
            window: Rolling window for z-score calculation (default: 500)
            offset: Shift results by N periods (default: 0)
            fillna: Fill NaN values (default: False)
            append: Append result to DataFrame (default: False)

        Returns:
            DataFrame with leledc_major and leledc_minor columns, or None

        Examples:
            >>> df.bta.dynamic_exhaustion_bars()
            >>> df.bta.dynamic_exhaustion_bars(window=300, append=True)
        """
        return self._call_indicator(
            "dynamic_exhaustion_bars",
            column=column,
            append=append,
            overwrite=overwrite,
            prefix=prefix,
            lookahead=lookahead,
            window=window,
            offset=offset,
            fillna=fillna,
        )

    def exhaustion_bars(
        self,
        maj_qual: int = 6,
        maj_len: int = 30,
        min_qual: int = 5,
        min_len: int = 5,
        core_length: int = 4,
        offset: int = 0,
        fillna: bool | float | str | None = False,
        append: bool = False,
        *,
        overwrite: bool = False,
        prefix: str = "",
        lookahead: bool | None = None,
    ) -> Union[pd.DataFrame, None]:
        """
        Leledc Exhaustion Bars with state-tracking pattern detection.

        Identifies major and minor exhaustion patterns through bar-by-bar
        state tracking and pattern qualification.

        Args:
            maj_qual: Qualification threshold for major exhaustion (default: 6)
            maj_len: Length for major exhaustion detection (default: 30)
            min_qual: Qualification threshold for minor exhaustion (default: 5)
            min_len: Length for minor exhaustion detection (default: 5)
            core_length: Core pattern length (default: 4)
            offset: Shift results by N periods (default: 0)
            fillna: Fill NaN values (default: False)
            append: Append result to DataFrame (default: False)

        Returns:
            DataFrame with leledc_major and leledc_minor columns, or None

        Examples:
            >>> df.bta.exhaustion_bars()
            >>> df.bta.exhaustion_bars(maj_qual=8, maj_len=40, append=True)
        """
        return self._call_indicator(
            "exhaustion_bars",
            append=append,
            overwrite=overwrite,
            prefix=prefix,
            lookahead=lookahead,
            maj_qual=maj_qual,
            maj_len=maj_len,
            min_qual=min_qual,
            min_len=min_len,
            core_length=core_length,
            offset=offset,
            fillna=fillna,
        )

    def linear_regression_candles(
        self,
        length: int = 11,
        signal_length: int = 11,
        signal_type: str = "sma",
        offset: int = 0,
        fillna: bool | float | str | None = False,
        append: bool = False,
        *,
        overwrite: bool = False,
        prefix: str = "",
        lookahead: bool | None = None,
    ) -> Union[pd.DataFrame, None]:
        """
        Linear Regression Candles with signal line.

        Transforms OHLC data using linear regression to create smoother
        candles, with an optional signal line (SMA or EMA).

        Args:
            length: Period for linear regression (default: 11)
            signal_length: Period for signal line (default: 11)
            signal_type: Type of signal line - 'sma' or 'ema' (default: 'sma')
            offset: Shift results by N periods (default: 0)
            fillna: Fill NaN values (default: False)
            append: Append result to DataFrame (default: False)

        Returns:
            DataFrame with LRC OHLC and signal columns, or None

        Examples:
            >>> df.bta.linear_regression_candles()
            >>> df.bta.linear_regression_candles(length=20, signal_type='ema', append=True)
        """
        return self._call_indicator(
            "linear_regression_candles",
            append=append,
            overwrite=overwrite,
            prefix=prefix,
            lookahead=lookahead,
            length=length,
            signal_length=signal_length,
            signal_type=signal_type,
            offset=offset,
            fillna=fillna,
        )

    def candlestick_patterns(
        self,
        offset: int = 0,
        fillna: bool | float | str | None = False,
        append: bool = False,
        include_indicators: bool = False,
        *,
        overwrite: bool = False,
        prefix: str = "",
        lookahead: bool | None = None,
    ) -> Union[pd.DataFrame, None]:
        """
        Comprehensive Candlestick Patterns Detection.

        Identifies multiple candlestick patterns including doji, engulfing,
        morning star, evening star, hammer, shooting star, and more.

        Args:
            offset: Shift results by N periods (default: 0)
            fillna: Fill NaN values (default: False)
            append: Append result to DataFrame (default: False)

        Returns:
            DataFrame with 'type' and 'pattern' columns, or None

        Examples:
            >>> df.bta.candlestick_patterns()
            >>> df.bta.candlestick_patterns(append=True)
        """
        return self._call_indicator(
            "candlestick_patterns",
            append=append,
            overwrite=overwrite,
            prefix=prefix,
            lookahead=lookahead,
            offset=offset,
            fillna=fillna,
            include_indicators=include_indicators,
        )

    def intraday_momentum_index(
        self,
        length: int = 14,
        offset: int = 0,
        fillna: bool | float | str | None = False,
        append: bool = False,
        *,
        overwrite: bool = False,
        prefix: str = "",
        lookahead: bool | None = None,
    ) -> Union[pd.Series, None]:
        """Intraday Momentum Index (IMI)."""
        return self._call_indicator(
            "intraday_momentum_index",
            append=append,
            overwrite=overwrite,
            prefix=prefix,
            lookahead=lookahead,
            length=length,
            offset=offset,
            fillna=fillna,
        )

    def godmode(
        self,
        channel_length: int = 17,
        average_length: int = 6,
        short_length: int = 4,
        signal_length: int = 6,
        multi_exchange: bool = False,
        bitfinex_source: pd.Series | None = None,
        bitstamp_source: pd.Series | None = None,
        binance_source: pd.Series | None = None,
        coinbase_source: pd.Series | None = None,
        offset: int = 0,
        fillna: bool | float | str | None = None,
        prefix: str = "",
        append: bool = False,
        *,
        overwrite: bool = False,
        lookahead: bool | None = None,
    ) -> Union[pd.DataFrame, None]:
        """Godmode 3.1 oscillator."""
        required = ["high", "low", "close", "volume"]
        if not all(col in self._df.columns for col in required):
            raise ValueError("DataFrame must contain 'high', 'low', 'close', and 'volume' columns")

        indicator_func = self._resolve_indicator("godmode")
        if indicator_func is None:
            raise ValueError("Indicator 'godmode' not found in any category")

        result = indicator_func(
            self._df["high"].copy(),
            self._df["low"].copy(),
            self._df["close"].copy(),
            self._df["volume"].copy(),
            channel_length=channel_length,
            average_length=average_length,
            short_length=short_length,
            signal_length=signal_length,
            multi_exchange=multi_exchange,
            bitfinex_source=bitfinex_source,
            bitstamp_source=bitstamp_source,
            binance_source=binance_source,
            coinbase_source=coinbase_source,
            offset=offset,
            fillna=fillna,
            prefix=prefix,
            lookahead=lookahead,
        )

        if append and result is not None:
            self._append_checked(result, overwrite)
            return self._df

        return result

    def __getattr__(self, name: str):
        """Dynamically expose indicators through the accessor."""
        if name.startswith("_"):
            raise AttributeError(f"{type(self).__name__!r} object has no attribute {name!r}")

        function = self._resolve_indicator(name)
        if function is None:
            raise AttributeError(f"{type(self).__name__!r} object has no attribute {name!r}")

        def indicator_method(*args, column: str | None = None, append: bool = False, **kwargs):
            if args:
                raise TypeError(f"{name} only accepts keyword arguments when used via the accessor")
            return self._call_indicator(name, column=column, append=append, **kwargs)

        indicator_method.__name__ = name
        indicator_method.__doc__ = _accessor_help(name, function)
        indicator_method.__signature__ = _accessor_signature(function)
        indicator_method.__bta_aliases__ = parameter_aliases(function)
        if name == "bollinger_bands":
            indicator_method.__bta_aliases__["std"] = "std_dev"
        return indicator_method

    def __dir__(self):
        """Include new public exports in notebook completion."""
        return sorted(set(super().__dir__()).union(_public_indicators()))

    def help(self, name: str | None = None):
        """List the registry or show a single bound signature and its examples."""
        if name is None:
            print("Available Bamboo-TA Indicators (.bta accessor)")
            print("\n".join(sorted(_public_indicators())))
            return
        public_indicator(name)
        method = getattr(self, name)
        print(f"df.bta.{name}{inspect.signature(method)}")
        print(inspect.getdoc(method))


def setup_accessor():
    """
    Setup the .bta accessor registration.

    This function is called when the module is imported.
    It registers the BambooTAAccessor with pandas.
    """
    # The decorator already handles registration
    # This function is here for explicit registration if needed
    pass
