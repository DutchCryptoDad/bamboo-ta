# Bamboo-TA

![Bamboo-ta](./bamboo_ta/images/bamboo.png)

> Modern, Series-first technical analysis indicators for pandas.

[![license](https://img.shields.io/github/license/DutchCryptoDad/bamboo-ta)](#license)
[![Python Version](https://img.shields.io/pypi/pyversions/bamboo-ta?style=flat)](https://pypi.org/project/bamboo-ta/)
[![PyPi Version](https://img.shields.io/pypi/v/bamboo-ta?style=flat)](https://pypi.org/project/bamboo-ta/)
[![Package Status](https://img.shields.io/pypi/status/bamboo-ta?style=flat)](https://pypi.org/project/bamboo-ta/)
[![Downloads](https://img.shields.io/pypi/dm/bamboo_ta?style=flat)](https://pypistats.org/packages/bamboo_ta)
[![Stars](https://img.shields.io/github/stars/DutchCryptoDad/bamboo-ta?style=flat)](#stars)
[![Forks](https://img.shields.io/github/forks/DutchCryptoDad/bamboo-ta?style=flat)](#forks)
[![Used By](https://img.shields.io/badge/used_by-0-orange.svg?style=flat)](#usedby)
[![Contributors](https://img.shields.io/github/contributors/DutchCryptoDad/bamboo-ta?style=flat)](#contributors)
[![Issues](https://img.shields.io/github/issues-raw/DutchCryptoDad/bamboo-ta?style=flat)](#issues)
[![Closed Issues](https://img.shields.io/github/issues-closed-raw/DutchCryptoDad/bamboo-ta?style=flat)](#closed-issues)
[![Support me on Patreon](https://img.shields.io/endpoint.svg?url=https%3A%2F%2Fshieldsio-patreon.vercel.app%2Fapi%3Fusername%3Ddutchalgotrading%26type%3Dpatrons&style=flat)](https://patreon.com/dutchalgotrading)
[![YouTube Channel Subscribers](https://img.shields.io/youtube/channel/subscribers/UC-AOcefy1x7lTc17JiqaxqA)
](https://www.youtube.com/@dutchalgotrading)
[![YouTube Channel Views](https://img.shields.io/youtube/channel/views/UC-AOcefy1x7lTc17JiqaxqA)](https://www.youtube.com/@dutchalgotrading)


Bamboo-TA currently exposes 267 public indicator and utility functions organised
by category (`candles`, `momentum`, `trend`, `volatility`, `volume`, `cycles`,
`utility`). Indicators use pandas **Series** inputs, share common calculation
utilities, and can be called directly or through the `.bta` DataFrame accessor.

Key capabilities:

- ✅ **Series-first API** – pure Series inputs make indicators composable and memory-friendly.
- ✅ **Shared utilities** – consistent ATR/EMA/SMA/stdev helpers prevent copy/paste math bugs.
- ✅ **`.bta` accessor & indicator pipelines** – call indicators via
  `df.bta.relative_strength_index(...)` or build reusable feature sets with
  `bamboo_ta.IndicatorPipeline`.
- ✅ **267 public functions** across candles, momentum, trend, volatility, volume, cycles, and utilities.
- ✅ **Testing scaffolding** – `test_indicator.py`, `test_all_indicators.py`, and the validators use bundled JSON fixtures.
- ✅ **AI enhanced** – Artificial Intelligence is used to create and refactor these indicators for the most accurate and optimal calculations.
- ✅ **Pinescript indicators** – This library also contains indicators from tradingview that are more unconventional, and sometimes even exotic.

### Why Choose Bamboo-TA?

| Feature | Bamboo-TA | pandas-ta | TA-Lib | ta (bukosabino) |
|---------|-----------|-----------|--------|-----------------|
| **Indicators and utilities** | 267 public functions | 150+ | 150+ | 40+ |
| **Self-Contained** | ✅ Each indicator is independent | ❌ Complex dependencies | ❌ C library dependency | ✅ Pure Python |
| **Freqtrade Ready** | ✅ Optimized for trading bots | ✅ Compatible | ✅ Compatible | ✅ Compatible |
| **Modern Design** | ✅ Clean, modular architecture | ✅ Extension-based | ❌ Legacy SWIG bindings | ✅ Simple API |
| **Documentation** | ✅ Comprehensive per-indicator docs | ✅ Good | ✅ Extensive | ⚠️ Basic |
| **Testing** | ✅ Built-in testing framework | ⚠️ Limited | ✅ Established | ⚠️ Basic |
| **Installation** | ✅ Simple pip install | ✅ Simple | ❌ Complex compilation | ✅ Simple |

---

## WARNING

Since version 0.9.9, direct indicator calls accept only the required Series
instead of an entire DataFrame. Code written for version 0.9.8 or older must be
updated accordingly. The Series-first API avoids copying unrelated DataFrame
columns, especially when indicators are chained.

**Please update your scripts to keep them working!**

---

## YOUR SUPPORT

Creating and maintaining such a large collection of indicators takes time and
resources. If you find Bamboo-TA useful, consider supporting the project:

- **Patreon**: Support via [Patreon](https://www.patreon.com/dutchalgotrading).
- **Ko-fi**: Make a one-time donation on [Ko-fi](https://ko-fi.com/dutchcryptodad).

### Affiliates

- [Bybit.EU affiliate](https://partner.bybit.eu/b/GETBYBIT)
- [Linode $100 Credit](https://bit.ly/Linode_Advantages)
- [TradingView Discount](https://www.tradingview.com/?aff_id=139223)
- [Saxo Bank (Dutch Only)](https://refer.saxo/fKnth)

---

## Distribution

As of mid 2025 the bamboo-ta library is distributed exclusively to Patreon members. Download packages from the Shop section on my Patreon page.

## Installation

Download the wheel file that matches your system and Python version:

- Linux x86_64: `bamboo_ta-<version>-cp3xx-cp3xx-manylinux2014_x86_64.whl`
- macOS Apple Silicon: `bamboo_ta-<version>-cp3xx-cp3xx-macosx_*_arm64.whl`
- macOS Intel: `bamboo_ta-<version>-cp3xx-cp3xx-macosx_*_x86_64.whl`

`cp3xx` must match your interpreter (for example, `cp310` = Python 3.10,
`cp311` = Python 3.11). The macOS architecture must also match the Mac. Apple
Silicon machines use `arm64`; older Intel Macs use `x86_64`.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install /path/to/bamboo_ta-<version>-cp3xx-cp3xx-<platform>.whl
python -c "import bamboo_ta as bta; print(bta.__version__)"
```

### For local development
```bash
cd /opt/bamboo-ta
python -m pip install -e '.[dev]'
```

The development extra installs the test, Hypothesis property-testing,
benchmarking, validation, build, and distribution tools. Editable installs
ensure changes under `bamboo_ta/` are immediately available to the CLI tests.

### Including Helper Scripts In Wheel Packages


If you want a helper script to be installed with the wheel as a terminal command:

1. Place the script inside the package directory (for example `bamboo_ta/my_helper.py`), not in repo root.
2. Expose a `main()` function in that script.
3. Register it in the packaging config (`setup.py`).

Use `entry_points` -> `console_scripts`:

```python
entry_points={
    "console_scripts": [
        "bta-my-helper=bamboo_ta.my_helper:main",
    ],
}
```

After installation, users can run those commands directly from terminal.

### Installing the wheel (MacOS)

Install the wheel matching both your Python version and Mac architecture.

  First list the generated wheels:

  find wheelhouse/macos/1.3.1/wheels -name '*.whl' -print | sort

  Check your current Python:

  python3 --version
  python3 -c "import platform; print(platform.machine())"

  For example, Python 3.14 on an Apple Silicon Mac needs a filename containing:

  cp314-cp314-macosx_..._arm64.whl

  Install it in a fresh environment:

  python3.14 -m venv /tmp/bamboo-ta-1.3.1
  source /tmp/bamboo-ta-1.3.1/bin/activate

  python -m pip install --upgrade pip
  python -m pip install /absolute/path/to/wheelhouse/macos/1.3.1/wheels/bamboo_ta-1.3.1-cp314-cp314-macosx_..._arm64.whl

  Then verify the installed package outside the repository:

  cd /tmp

  python -c "import bamboo_ta; print(bamboo_ta.__version__)"
  bta-start-here --help
  bta-test-indicators relative_strength_index 1d
  bta-test-all-indicators 1d

  It should report version 1.3.1.

  Important matching rules:

  - cp310 → Python 3.10
  - cp311 → Python 3.11
  - cp312 → Python 3.12
  - cp313 → Python 3.13
  - cp314 → Python 3.14
  - arm64 → native Apple Silicon Python
  - x86_64 → Intel Mac or Python running under Rosetta

  The files under wheelhouse/macos/1.3.1/package/ are ZIP delivery wrappers. Extract the ZIP first, then install the .whl inside it:

  unzip bamboo_ta_1.3.1_cp314_macosx_..._arm64.zip
  python -m pip install bamboo_ta-1.3.1-cp314-cp314-macosx_..._arm64.whl

#### Full install example on MacOS

```bash
source .venv/bin/activate
python generate_type_stubs.py
python generate_type_stubs.py --check
./release-check.sh

./MACOS-INSTALL-BUILD-PREREQUISITES.sh --check
./MACOS-CREATE-WHEELS.sh
find wheelhouse/macos/1.3.1/wheels -name '*.whl' -print | sort

python3.14 -m venv /tmp/bamboo-ta-wheel-test
source /tmp/bamboo-ta-wheel-test/bin/activate
python --version
python -c "import platform; print(platform.machine())"
python -m pip install --upgrade pip
python -m pip install /opt/bamboo-ta/wheelhouse/macos/1.3.1/wheels/bamboo_ta-1.3.1-cp314-cp314-macosx_11_0_arm64.whl
cd /tmp
python -c "import bamboo_ta; print(bamboo_ta.__version__)"
bta-test-all-indicators 1d
```

---

## Quick Start

Load the bundled fixture into a DataFrame:

```python
import pandas as pd
import bamboo_ta as bta

# Load the same fixture used by the repository tests.
df = pd.read_json("bamboo_ta/data/BTC_USDT-1d.json")
df.columns = ['date', 'open', 'high', 'low', 'close', 'volume']
df['date'] = pd.to_datetime(df['date'], unit='ms', utc=True)
df = df.set_index('date')

# Inspect the dataset.
df.describe()
df.shape
df.columns
df.dtypes
df.tail(5)
```

Calculate indicators and join their index-aligned results:

```python
# Series-first functions
rsi = bta.relative_strength_index(df['close'], period=14)
print(rsi)

bbands = bta.bollinger_bands(df['close'], length=20, std_dev=2.0)
print(bbands)

# Multi-column indicators return DataFrames with named columns.

dm_result = bta.directional_movement(df['high'], df['low'], length=14)
df['dmp'] = dm_result['DMP_14']
df['dmn'] = dm_result['DMN_14']

# Attach index-aligned results to the source DataFrame.
result = df.join([rsi.rename('RSI_14'), bbands, dm_result])
```

Assign selected output columns directly:

```python
df['er'] = bta.efficiency_ratio(df['close'], length=10, drift=1)

df[['dmp1', 'dmn1']] = bta.directional_movement(
    df['high'], df['low'], length=14
)
```

Accessor usage:

```python
df_bta = df.copy()
df_bta.bta.correlation_trend_indicator(length=12, append=True)
df_bta.bta.bollinger_bands(length=20, std=2.0, append=True)
```


## Indicator Pipeline Tutorial

`IndicatorPipeline` is a batch indicator and feature-building helper. It does
not create entry or exit signals, place orders, or perform backtests. A named
pipeline stores indicator configuration independently of market data, so the
same feature set can be applied to multiple symbols or timeframes:

```python
import bamboo_ta as bta

pipeline = bta.IndicatorPipeline("standard-volatility")
pipeline.add("average_true_range", length=14)
pipeline.add("bollinger_bands", length=20, std_dev=2)
pipeline.add("relative_strength_index", period=14)

btc_features = pipeline.run(btc_df)
eth_features = pipeline.run(eth_df)
```

Here, `btc_df` and `eth_df` are pandas DataFrames containing the OHLCV columns
required by the configured indicators.

The returned DataFrame is a copy of the input with Series and DataFrame
indicator results appended as columns. The source DataFrame is not modified.

### Discovery and DataFrame inputs

Indicators are resolved from Bamboo-TA's authoritative public registry. A
future indicator becomes available to the pipeline automatically after it is
exported by the package; `strategy.py` does not require a hardcoded category
update.

Series parameters are bound from the indicator signature. Standard parameters
such as `open_`, `high`, `low`, `close`, and `volume` use the matching OHLCV
columns automatically. Override the primary close/price input with `column`:

```python
pipeline = bta.IndicatorPipeline("open-price-momentum")
pipeline.add("relative_strength_index", column="open", period=14)
result = pipeline.run(df)
```

For indicators with nonstandard Series inputs, provide an explicit mapping
from parameter names to DataFrame columns:

```python
pipeline = bta.IndicatorPipeline("crosses")
pipeline.add(
    "first_crossed_above_second",
    columns={"series1": "close", "series2": "open"},
)
result = pipeline.run(df)
```

### Configuration validation and errors

`.add()` validates the indicator name and keyword arguments immediately. For
example, RSI uses `period`, so this invalid configuration is rejected before
any calculation starts:

```python
pipeline.add("relative_strength_index", length=14)  # ValueError: use period
```

The default `errors="raise"` mode stops on the first calculation or output
error and identifies the failing indicator:

```python
result = pipeline.run(df, errors="raise")
```

Use collection mode only when a partial feature DataFrame is acceptable. Read
the summary or execution log before consuming that result:

```python
result = pipeline.run(df, errors="collect")
print(pipeline.summary())
print(pipeline.get_log())
```

The exact raw return value from a successful direct indicator call is retained
for inspection and comparison:

```python
expected = bta.average_true_range(
    df["high"], df["low"], df["close"], length=14
)
actual = pipeline.get_result("average_true_range")
```

### Multiprocessing and compatibility

Independent indicators can run in separate processes:

```python
result = pipeline.run(df, multiprocess=True, num_processes=4)
```

Multiprocessing gives every indicator the original input DataFrame. Use the
default sequential mode if a later indicator reads a column produced earlier
in the pipeline.

`Strategy` remains an alias for compatibility with existing code. The older
DataFrame-first form continues to work:

```python
strategy = bta.Strategy(df, name="legacy-feature-set")
strategy.add("simple_moving_average", length=21)
result = strategy.run()
```

## Indicator Browser (Interactive)

After installing the wheel, you can launch the interactive indicator browser:

```bash
bta-start-here
```

Alias:

```bash
start-here
```

What it does:
- Automatically discovers every public indicator from the package registry.
- Includes multiple indicators implemented in a shared module.
- Lets you drill down into indicator categories and functions.
- Shows each indicator doc/help text (`__doc__`).
- Lets you run a quick indicator test from the indicator help screen.

New indicators appear automatically after they are exported through their
category and the top-level `bamboo_ta` package; `start_here.py` does not need
to be updated. To print the complete discovered inventory without opening the
interactive browser, run:

```bash
bta-start-here --list
```

From a source checkout, both module and direct-file execution are supported:

```bash
python -m bamboo_ta.start_here
python bamboo_ta/start_here.py --list
```

The browser does not calculate every indicator immediately. It discovers and
lists all indicators, then runs the quick test only for the indicator you
select. To calculate and validate every public indicator, use:

```bash
bta-test-all-indicators
```

Controls:
- `Up/Down` or `j/k`: move/scroll
- `Enter`: open selected item
- `T`: run test for selected indicator (inside indicator help view)
- `Esc`: back/exit

When running tests from this browser, output includes the latest rows with `date`.  
If an indicator test produces no output, it shows `No output`.

---

## Accessing information

Each indicator is provided with comprehensive, elaborate documentation about its origins, calculations, practical usage strategies, and complete code examples of how to apply it on your dataframe. This is accessible through the ``help()`` function in python:

```python
help(bta.absolute_price_oscillator)

Help on function absolute_price_oscillator in module bamboo_ta.momentum.absolute_price_oscillator:

absolute_price_oscillator(close: pandas.core.series.Series, fast: int = 12, slow: int = 26, mamode: str = 'sma', offset: int = 0, fillna: bool | float | str | None = None, prefix: str = '') -> pandas.core.series.Series
    Name:
        Absolute Price Oscillator (APO)

    Description:
        The Absolute Price Oscillator (APO) is a momentum indicator that measures
        the difference between two moving averages. It's similar to the MACD
        (Moving Average Convergence Divergence) but displays the difference in
        absolute terms rather than percentage terms.

    More info / Sources:
        https://www.tradingtechnologies.com/xtrader-help/x-study/technical-indicator-definitions/absolute-price-oscillator-apo/

    Formula:
        APO = Fast MA - Slow MA

    Parameters:
        - close (pd.Series): Close prices
        - fast (int): Period for fast moving average (default: 12)
        - slow (int): Period for slow moving average (default: 26)
        - mamode (str): Moving average type, 'sma' or 'ema' (default: "sma")
        - offset (int): Shift results by N periods (default: 0)
        - fillna (bool | float | str | None): Fill method (True=0) (default: None)
        - prefix (str): Optional column prefix (default: "")

    Returns:
        pd.Series: named ``APO_12_26_SMA`` if Series, or DataFrame if multiple. See Method 2.

    Column meaning + practical usage:
        APO_12_26_SMA:
            Provides the indicator value. Trends/momentum can be identified by its direction and zero/signal crossovers.

    Examples:
        # -----------------------------------------------------------------------
        # Setup — load OHLCV data
        # -----------------------------------------------------------------------
        import bamboo_ta as bta
        import pandas as pd

        df = pd.read_csv('BTCUSDT_1d.csv', parse_dates=['date'], index_col='date')
        df.columns = df.columns.str.lower()
        # Required columns: 'close'

        # -----------------------------------------------------------------------
        # Method 1 — Direct assignment
        # -----------------------------------------------------------------------
        df['apo'] = bta.absolute_price_oscillator(df['close'], fast=12, slow=26, mamode='sma', offset=0, fillna=None, prefix='')
        # df['apo'] — Absolute Price Oscillator (APO) values

        # -----------------------------------------------------------------------
        # Method 2 — Named result: inspect first, then assign selectively
        # -----------------------------------------------------------------------
        result = bta.absolute_price_oscillator(df['close'], fast=12, slow=26, mamode='sma', offset=0, fillna=None, prefix='')

        print(result.name)           # 'APO_12_26_SMA'
        print(result.tail(5))

        df['apo'] = result

        # -----------------------------------------------------------------------
        # Method 3 — join() appends all output columns to df
        # -----------------------------------------------------------------------
        df = df.join(
            bta.absolute_price_oscillator(df['close'], fast=12, slow=26, mamode='sma', offset=0, fillna=None, prefix='')
        )

        # -----------------------------------------------------------------------
        # Method 4 — DataFrame accessor (.bta)
        # -----------------------------------------------------------------------
        df.bta.absolute_price_oscillator(fast=12, slow=26, mamode='sma', offset=0, fillna=None, prefix='', append=True)

        # -----------------------------------------------------------------------
        # Practical usage — real strategy snippet
        # -----------------------------------------------------------------------
        # Zero-line Crossover Strategy
        # Long when APO_12_26_SMA crosses above 0
        df['signal_long'] = (df['APO_12_26_SMA'] > 0) & (df['APO_12_26_SMA'].shift(1) <= 0)
        # Short when APO_12_26_SMA crosses below 0
        df['signal_short'] = (df['APO_12_26_SMA'] < 0) & (df['APO_12_26_SMA'].shift(1) >= 0)
```
---

## Indicator Categories

Bamboo-TA includes a wide range of technical analysis indicators organized into the following categories:

### Candles

Indicators for candlestick pattern analysis and transformations:

- Candlestick Patterns
- Doji Pattern
- Dynamic Exhaustion Bars
- Exhaustion Bars
- Hansen Heiken Ashi
- Heiken Ashi
- Inside Bar Pattern
- Linear Regression Candles
- Price Transforms
- Smoothed Heiken Ashi
- Zscore Candles

### Cycles

Indicators for analyzing market cycles:

- Detrended Synthetic Price
- Even Better Sinewave

### Momentum

Indicators that measure the rate of change in price movements:

- Absolute Price Oscillator
- Awesome Oscillator
- Balance Of Power
- Bias
- Bias Ratio Arbiter Ratio
- Center Of Gravity
- Chande Forecast Oscillator
- Chande Momentum Oscillator
- Chaos Weighted Rsi
- Commodity Channel Index
- Coppock Curve
- Correlation Trend Indicator
- Directional Movement
- Double Macd X
- Efficiency Ratio
- Ehlers Fisher Stochastic Center Of Gravity
- Ehlers Ray Index
- Elliott Wave Oscillator
- Fisher Transform
- Godmode
- Inertia
- Intraday Momentum Index
- Kaufmans Adaptive Moving Average
- Kdj
- Know Sure Thing
- Laguerre Rsi
- Ma Streak
- Momentum
- Momentum Divergence
- Moving Average Convergence Divergence
- Moving Average Convergence Divergence Leader
- Moving Average Convergence Divergence V
- Percentage Price Oscillator
- Percentage Volume Oscillator
- Percentile Mean Reversion
- Pretty Good Oscillator
- Projection Oscillator
- Psychological Line
- Qualitative Quantitative Estimation
- Rate Of Change
- Regression Slope Oscillator
- Relative Momentum Index
- Relative Strength Index
- Relative Strength Index Exponential
- Relative Vigor Index
- Root Derivation Loop
- Schaff Trend Cycle
- Smi Ergodic Indicator
- Smoothed Rate Of Change
- Stochastic Momentum Index
- Stochastic Momentum Index Mfi
- Stochastic Rsi
- Stochastics Oscillator
- Td Sequential
- Triple Exponential Average
- Trix Histogram
- True Strength Index
- Ttm Squeeze
- Ttm Squeeze Pro
- Two Pole Oscillator
- Two Pole Oscillator Fixed
- Ultimate Oscillator
- Volume Weighted Macd
- Waddah Attar Explosion
- Waddah Attar Explosion Atr
- Wave Trend
- Wave Trend Oscillator
- Williams R

### Performance

*Note: This category is currently under development.*


### Statistics

*Note: This category is currently under development.*


### Trend

Indicators that help identify the direction of market trends:

- Adaptive Harmonic Forecast
- Adaptive Supertrend
- Alligator Bands
- Archer Moving Averages Trends
- Arnaud Legoux Moving Average
- Aroon
- Average Directional Index
- Bollinger Trend
- Bollinger Trend Fast With Ma
- Breakouts
- Btc Macro Bull Bear Cycles
- Chande Kroll Stop
- Choppiness Index
- Cross Signals
- Decay
- Decreasing
- Detrended Price Oscillator
- Double Exponential Moving Average
- Dynamic Extreme Channels Reversals
- Evasive Supertrend
- Expanded Cloud
- Exponential Moving Average
- Extreme Hma Atr Bands
- Fractal Weighted Moving Average
- Frama Channel
- Gann Hilo Activator
- Gaussian Channel
- Gk Trend Ribbon Spring And Prepare Hud
- Halftrend
- Holt Winters Moving Average
- Hull Moving Average
- Ichimoku Cloud
- Impulse Trend Levels
- Increasing
- Jurik Ma Trend Breakouts
- Jurik Moving Average
- Least Squares Moving Average
- Long Run
- Madrid Ribbon
- Mcginley Dynamic
- Moving Average Shift
- Nadaraya Watson Smoothers
- Neural Probability Channel
- Parabolic Sar
- Pascals Weighted Moving Average
- Percent Price Channel
- Pivot Point Supertrend
- Pmax
- Polynomial Regression Clustering
- Price Channel
- Q Stick
- Rainbow Moving Average
- Range Filter
- Rolling Moving Average
- Sequential Weighted Moving Average
- Short Run
- Simple Moving Average
- Sine Weighted Moving Average
- Smart Pivot Trend
- Ssl Channels
- Ssl Channels Atr
- Super Smoother Filter
- Supertrend
- Supertrend Recovery
- Support And Resistance Zones
- Swing Flow Indicator
- Symmetric Weighted Moving Average
- T3 Average
- Trend Signals
- Triangular Moving Average
- Triple Exponential Moving Average
- Ttm Trend
- Ut Bot
- Variable Index Dynamic Average
- Vertical Horizontal Filter
- Volumatic Variable Index Dynamic Average
- Volume Weighted Moving Average
- Volume Weighted Trend
- Vortex Indicator
- Weighted Moving Average
- Wilders Moving Average
- Z Score Predictive Zones
- Zero Exponential Moving Average
- Zero Lag Exponential Moving Average

### Utility

Utility functions and indicators for various calculations:

- Calculate Atr Stop Loss Take Profit
- Calculate Stop Loss Take Profit
- Compounded Annual Growth Rate
- Consecutive Count
- Consecutive Higher Highs
- Consecutive Lower Lows
- Cross
- Cross Value
- Cumulative Return
- Daily Log Return
- Daily Return
- Drawdown
- Drop Na
- Entropy
- Error Function
- Exhaustion Candles
- Exhaustion Lengths
- Filter By Dates
- First Crossed Above Second
- First Crossed Below Second
- Geometric Mean
- Get Min Max
- Indicator Mixin
- Is Above
- Is Above Value
- Is Below
- Is Below Value
- Kurtosis
- Linear Decay
- Linear Growth
- Linear Regression Slope
- Log Geometric Mean
- Log Return
- Mean Absolute Deviation
- Median
- Month To Date
- Overbought Oversold
- Pascals Triangle
- Percent Return
- Populate Leledc Major Minor
- Pump Dump Protection
- Quantile
- Quarter To Date
- Regression Slope
- Same Length
- Sharpe Ratio
- Skew
- St Dev
- Symmetric Triangle
- Top Percent Change
- Tos Standard Deviation All
- Variance
- Year To Date
- Z Score

### Volatility

Indicators that measure the rate and magnitude of price changes:

- Aberration Bands
- Acceleration Bands
- Average True Range
- Bbw Expansion
- Bollinger Bands
- Bollinger Bands Nadaraya Smoothed
- Donchian Channel
- Hurst Winter Channel
- Keltner Channel
- Mass Index
- Normalized Average True Range
- Percentage Distance
- Relative Volatility Index
- Thermometer
- True Range
- Ulcer Index
- Volatility Contraction Score
- Williams Vix Fix

### Volume

Indicators that incorporate trading volume to confirm price movements:

- Accumulation Distribution Index
- Accumulation Distribution Oscillator
- Accumulation On Balance Volume
- Chaikin Money Flow
- Ease Of Movement
- Force Index
- Klinger Volume Oscillator
- Money Flow Index
- Negative Volume Index
- On Balance Volume
- On Balance Volume Oscillator
- Positive Volume Index
- Price Volume
- Price Volume Rank
- Price Volume Stochastic Divergence
- Price Volume Trend
- Relative Volume
- Smart Money Volume Index
- Time Relative Volume Oscillator
- Volume Flow Indicator
- Volume Profile
- Volume Weighted Average Price
- Volume Weighted Average Price Bands
- Vwap Divergence

---

## Testing & Validation

Repository tests use compact JSON OHLCV fixtures under `bamboo_ta/data/`, with
rows ordered as `[timestamp_ms, open, high, low, close, volume]`.

After `python -m pip install -e '.[dev]'`, run:

```bash
python test_indicator.py heiken_ashi 1d           # focused public-indicator CLI
bta-test-indicators heiken_ashi 1d                # same command after installation
python -m bamboo_ta.candles.heiken_ashi           # module smoke test
python -m unittest discover -s tests -v           # regression tests
python test_all_indicators.py                     # broad regression sweep
bta-test-all-indicators 1d                        # installed strict regression sweep
python validate_indicator_docstrings.py           # docstring contract
python validate_indicator_examples.py             # executable examples
python indicator_baselines.py compare             # exact calculation parity
python generate_type_stubs.py --check              # public typing/API drift
python -m mypy --strict --ignore-missing-imports tests/typing/valid_api.py
BAMBOO_TA_HYPOTHESIS_PROFILE=ci python -m pytest -q tests/test_property_contracts.py
```

`test_indicator.py` resolves only functions in the public package export registry.
Unknown names, calculation exceptions, and invalid output contracts return a
nonzero exit code. Numerical changes should include analytical or independent
baseline assertions under `tests/`.

ATR-dependent indicators intentionally preserve multiple source-specific
smoothing, seeding, warm-up, and rounding contracts. Consult the
[ATR variant inventory](documentation/atr_variants.md) before changing or
consolidating any True Range calculation.

Separate Series passed to a multi-input indicator must have identical indexes
and lengths; Bamboo-TA rejects mismatches instead of allowing silent pandas
alignment.

The Hypothesis suite generates valid OHLCV variations for every public
indicator and verifies direct/accessor/pipeline equivalence where supported.
It also exercises representative constant-price, NaN-gap, zero-volume, index,
finite/negative/infinite numeric-Series, short-history, and
parameter-validation properties. Use
`BAMBOO_TA_HYPOTHESIS_PROFILE=full` for the broader deterministic profile; see
[documentation/property_testing.md](documentation/property_testing.md).

Run the complete local release gate with:

```bash
./release-check.sh
```

It combines the test suite, calculation baselines, validators, indicator-value
export, quick benchmark, wheel build/inspection, and an installed-wheel CLI
test. No Gitea Actions runner is required. See [GITEA.md](GITEA.md) for the
scope and [RELEASE.md](RELEASE.md) for the optional multi-version dependency
matrix.

## Repository maintenance scripts

The scripts below are repository-maintainer tools and are not installed as wheel
commands. Run them from the repository root in an editable development
environment.

### End-to-end maintainer workflow: indicator to release wheels

Use this workflow when adding a public indicator or correcting an existing
calculation. It leads from the pre-change evidence through documentation,
reviewed baselines, the local release gate, and compiled Linux/macOS wheels.
The detailed reference sections below explain each tool individually.

#### Which script is responsible for what?

| Tool | Purpose | Run for every indicator change? |
| --- | --- | --- |
| `test_indicator.py` | Focused execution of one public indicator | Yes |
| `test_all_indicators.py` | Registry, execution, and result-contract sweep | Yes |
| `indicator_baselines.py compare` | Read-only exact comparison with reviewed calculations | Before and after |
| `indicator_baselines.py generate/diff` | Creates and reviews a candidate baseline | Only for a new indicator or approved calculation change |
| `validate_indicator_docstrings.py` | Checks the indicator documentation contract | Yes |
| `validate_indicator_examples.py` | Executes documented example methods | Yes |
| `fetchdocstrings.py` | Regenerates `documentation/indicators.md` and the README inventory | Yes for public indicators/docstrings |
| `export_indicator_values.py` | Creates a local HTML values-and-parameters review report | Yes for new or corrected calculations |
| `generate_type_stubs.py` | Auto-discovers the public registry and updates or checks packaged `.pyi` files | Update for a new/signature-changed indicator; checked automatically at release |
| `benchmark_indicators.py` | Detects major runtime or memory regressions | Recommended before release |
| `download-data.py` | Deliberately refreshes the bundled OHLCV fixture | No; only when the fixture itself must change |
| `release-check.sh` | Complete local tests, baselines, docs, export, benchmark, portable wheel, and installed-CLI gate | Once the release checkout is ready |
| `*-INSTALL-BUILD-PREREQUISITES.sh` | Checks or provisions a native compiled-wheel host | Once per host, then whenever `--check` reports missing tools |
| `MANYLINUX-CREATE-WHEELS.sh` | Builds compiled Linux x86_64 wheels | For a Linux compiled-wheel release |
| `MACOS-CREATE-WHEELS.sh` | Builds compiled macOS arm64/x86_64 wheels | For a macOS compiled-wheel release |

`release-check.sh` builds and installs the portable `py3-none-any` wheel. It
does not replace the two native compiled-wheel builders.

#### Step 1: prepare the development checkout

```bash
python -m pip install -e '.[dev]'
git status --short
python indicator_baselines.py compare
shasum -a 256 tests/baselines/indicator_baselines.json.gz \
  tests/baselines/indicator_baseline_manifest.json
```

Start from understood repository changes. Save the comparison result and hashes
as the before-change evidence. Do not refresh `BTC_USDT-1d.json` merely because
an indicator is being added.

#### Step 2: establish the expected calculation

Before implementation, obtain independent evidence from the original Pine
Script, a published formula, TA-Lib or another reviewed implementation, or a
hand-calculated example. Add a focused regression test that protects values,
warm-up and NaN positions, index, output name, and DataFrame columns where
applicable.

For ATR/TR-dependent work, first read
[documentation/atr_variants.md](documentation/atr_variants.md). Source-specific
smoothing, seeding, warm-up, and rounding are intentional and must not be
standardized merely to share code.

#### Step 3: implement and register the indicator

Place a new indicator in the appropriate `bamboo_ta/<category>/` module and
follow `00.AI_INSTRUCTIONS.md`. Add its public exports to the category
`__init__.py` and `bamboo_ta/__init__.py`, include its module `test()` hook,
type hints, output naming, and complete docstring examples.

After the indicator is publicly registered, regenerate the PEP 561 typing
metadata:

```bash
python generate_type_stubs.py
python generate_type_stubs.py --check
```

The generator reads the same authoritative public registry as the indicator
test tools. It creates the direct-call module stubs, category and top-level
exports, auto-discovered `.bta` accessor methods, and the maintained
`IndicatorPipeline` surface. Review and commit these generated `.pyi` files and
`bamboo_ta/py.typed` with the indicator. Do not edit generated stubs manually.
If a new module was not exported through the package registry, it will not be
included; the registry tests treat that as an incomplete public indicator.

Run the smallest relevant checks first:

```bash
python test_indicator.py <indicator_name> 1d
python -m bamboo_ta.<category>.<module>
python -m pytest -q <focused-test-file>
```

For a correction, the focused test must demonstrate why the new result is
right. A baseline mismatch by itself is not evidence that a correction is
right.

#### Step 4: decide whether baseline promotion is required

There are three paths:

| Change | Expected baseline action |
| --- | --- |
| Refactor/documentation only; calculations unchanged | Run `compare`; it must pass. Do not regenerate. |
| Corrected existing calculation | Generate a candidate and allow exactly `--expect-changed <indicator_name>`. |
| New public indicator | Generate a candidate and allow exactly `--expect-added <indicator_name>`. |

Create review artifacts outside the repository:

```bash
python indicator_baselines.py generate --review \
  --output /tmp/indicator_baselines.json.gz \
  --manifest-output /tmp/indicator_baseline_manifest.json
```

Review exactly one intended correction:

```bash
python indicator_baselines.py diff \
  --candidate-baseline /tmp/indicator_baselines.json.gz \
  --candidate-manifest /tmp/indicator_baseline_manifest.json \
  --expect-changed <indicator_name>
```

For a new indicator, replace `--expect-changed` with `--expect-added`. Repeat
the option only when multiple changes are intentional. The diff must reject all
unlisted calculation, signature, schema, registry, and ATR-inventory drift.

Verify the candidate before promoting it:

```bash
python indicator_baselines.py compare \
  --baseline /tmp/indicator_baselines.json.gz \
  --manifest /tmp/indicator_baseline_manifest.json
```

After reviewing the independent evidence and exact candidate diff, promote it:

```bash
cp /tmp/indicator_baselines.json.gz tests/baselines/indicator_baselines.json.gz
cp /tmp/indicator_baseline_manifest.json tests/baselines/indicator_baseline_manifest.json
python indicator_baselines.py compare
shasum -a 256 tests/baselines/indicator_baselines.json.gz \
  tests/baselines/indicator_baseline_manifest.json
```

Record the before/after hashes and exact allowed indicator names in the issue or
pull request. Never promote a baseline simply to make a failing test pass.

#### Step 5: regenerate documentation and inspect calculated values

```bash
python validate_indicator_docstrings.py
python validate_indicator_examples.py
python fetchdocstrings.py
python generate_type_stubs.py --check
python export_indicator_values.py
python test_all_indicators.py 1d
python -m pytest -q
git diff --check
```

Inspect the generated changes in `documentation/indicators.md` and the README
inventory. Open the timestamped HTML report and compare its values and declared
parameters with the independent source. The HTML report is a local review
artifact and is not authoritative baseline data.

#### Step 6: prepare the release version

1. Update `bamboo_ta/__version__.py` to the intended version.
2. Move the `CHANGELOG.md` `Unreleased` notes into a dated section for exactly
   that version, explicitly identifying any calculation corrections.
3. Leave a new empty `Unreleased` section. This also prevents the Linux builder
   from modifying the changelog during an already-prepared release.
4. Review `RELEASE.md` and update release-specific status where necessary.
5. Commit the complete release contents and confirm `git status --short` is
   empty. Push the commit if the release hosts obtain it from Gitea.

Run the complete local release gate from that exact clean commit:

```bash
./release-check.sh
git status --short
git rev-parse HEAD
```

The gate must pass and must not leave generated documentation or typing drift.
It checks the stubs without rewriting them, then confirms that the portable
wheel contains every generated `.pyi` file and `py.typed`. Record the commit
hash; the Linux and macOS wheels must be built from that same version and
commit.

#### Step 7: build compiled Linux wheels

On the Linux x86_64 release host, check out the recorded clean commit and start
without old `wheelhouse/` artifacts:

```bash
./LINUX-INSTALL-BUILD-PREREQUISITES.sh --check
# If the check reports missing prerequisites:
./LINUX-INSTALL-BUILD-PREREQUISITES.sh

bash MANYLINUX-CREATE-WHEELS.sh
python -m twine check wheelhouse/repaired/*.whl
```

Distribute wheels only from `wheelhouse/repaired/`; `wheelhouse/raw/` is not
portable. ZIP deliverables are written under `wheelhouse/package/`.

#### Step 8: build compiled macOS wheels

On an Apple Silicon release host, check out the same clean commit. The default
build produces CPython 3.10-3.14 wheels for both `arm64` and `x86_64`:

```bash
./MACOS-INSTALL-BUILD-PREREQUISITES.sh --check
# If the check reports missing prerequisites:
./MACOS-INSTALL-BUILD-PREREQUISITES.sh

./MACOS-CREATE-WHEELS.sh
python -m twine check wheelhouse/macos/<version>/wheels/*.whl
```

Rosetta 2 is required to run Intel validation on Apple Silicon. An Intel Mac
can build only the Intel part of the matrix and therefore cannot produce the
complete advertised macOS release.

#### Step 9: verify, distribute, and tag

For every compiled wheel, use its matching operating system, architecture, and
Python minor version. Install it into a new environment outside the source
checkout and run:

```bash
python -m pip install /absolute/path/to/bamboo_ta-<version>-<tags>.whl
python -c "import bamboo_ta; print(bamboo_ta.__version__)"
bta-start-here --help
bta-test-indicators relative_strength_index 1d
bta-test-all-indicators 1d
```

Confirm the intended version, wheel ABI/platform tag, compiled modules, import,
fixture availability, all-indicator result contracts, and packaged typing
metadata. Both native build scripts fail when a wheel omits a generated stub or
the `py.typed` marker. Publish or distribute only after every advertised
artifact passes. Finally create and push the exact matching Git tag; never
replace a broken artifact under an existing version.

For calculation details see
[documentation/indicator_baselines.md](documentation/indicator_baselines.md).
For release policy and dependency-matrix testing see [RELEASE.md](RELEASE.md).
For platform-specific troubleshooting see
[MANYLINUX-DISTRIBUTION.md](MANYLINUX-DISTRIBUTION.md) and
[MACOS-DISTRIBUTION.md](MACOS-DISTRIBUTION.md).

### Build compiled Linux and macOS wheels

Compiled Cython wheels omit the original indicator implementation `.py` files,
making them suitable for distributing Bamboo-TA without publishing its Python
sources. Compiled binaries can still be reverse-engineered, so this raises the
effort required to inspect the implementation but is not absolute IP
protection.

The compiled extensions omit indicator implementation source, so their
registry-generated `.pyi` files provide IDE completion and static parameter and
return-type information without exposing formulas. Before creating either
Linux or macOS wheels, update stubs after any public API change and run the
read-only check:

```bash
python generate_type_stubs.py       # only when public indicators/signatures changed
python generate_type_stubs.py --check
./release-check.sh
```

`release-check.sh` never updates stubs silently. A stale check prints the exact
command above and stops the release. The native wheel scripts then verify that
all committed stubs and `py.typed` were actually packaged.

Prepare the release version and changelog, commit all intended changes, run the
test suite, and start with an empty `wheelhouse/` before either build. Each
Python ABI and operating-system architecture needs its own wheel.

#### Install wheel-build prerequisites

Use the prerequisite helper for the operating system before running its wheel
builder. A normal invocation detects what is missing, previews the changes, and
asks for confirmation before using administrator privileges:

```bash
# Linux wheel host
./LINUX-INSTALL-BUILD-PREREQUISITES.sh --check
./LINUX-INSTALL-BUILD-PREREQUISITES.sh --dry-run
./LINUX-INSTALL-BUILD-PREREQUISITES.sh

# macOS wheel host
./MACOS-INSTALL-BUILD-PREREQUISITES.sh --check
./MACOS-INSTALL-BUILD-PREREQUISITES.sh --dry-run
./MACOS-INSTALL-BUILD-PREREQUISITES.sh
```

`--check` only reports readiness and returns a nonzero status when something is
missing. `--dry-run` prints the planned actions without changing the host. Use
`--yes` only to skip the confirmation in administrator-approved automation;
Apple's Command Line Tools window can still require interaction.

The Linux helper supports common `apt-get`, `dnf`, `yum`, `pacman`, and
`zypper` hosts. It installs Docker and host utilities; CPython 3.10 through
3.14 are already supplied by the manylinux container. The macOS helper installs
only missing official Python.org frameworks after validating Apple's signature
chain, notarization when reported, and the reviewed signer team ID. Current
packages use the Python Software Foundation ID; Python 3.10.11 legitimately uses
legacy macOS release manager Ned Deily's ID. It also detects Xcode Command Line
Tools and Rosetta 2, which is required for Intel-wheel validation on Apple
Silicon.

| Target | Build host and prerequisites | Command | Distributable output |
| --- | --- | --- | --- |
| Linux x86_64 | Linux, Docker, Bash, and ZIP | `./LINUX-INSTALL-BUILD-PREREQUISITES.sh` then `bash MANYLINUX-CREATE-WHEELS.sh` | `wheelhouse/repaired/*.whl` and `wheelhouse/package/*.zip` |
| macOS arm64 and x86_64 | Apple Silicon Mac, Xcode Command Line Tools, Rosetta 2, official python.org CPython installers, and ZIP | `./MACOS-INSTALL-BUILD-PREREQUISITES.sh` then `./MACOS-CREATE-WHEELS.sh` | `wheelhouse/macos/<version>/wheels/*.whl` and `wheelhouse/macos/<version>/package/*.zip` |

#### Linux manylinux wheels

Run the Linux helper from the repository root:

```bash
./LINUX-INSTALL-BUILD-PREREQUISITES.sh
bash MANYLINUX-CREATE-WHEELS.sh
```

The helper launches `quay.io/pypa/manylinux2014_x86_64` with Docker and builds
compiled CPython 3.10 through 3.14 wheels. Set `MANYLINUX_IMAGE` only when a
different reviewed manylinux image is intentionally required. The script also
promotes a nonempty `Unreleased` changelog section to the current package
version and date, so set the release version first and review that change.

Build products are separated by purpose:

- `wheelhouse/raw/` contains the direct Linux build output. Do not distribute
  these wheels.
- `wheelhouse/repaired/` contains wheels repaired and retagged by `auditwheel`.
  These are the installable manylinux artifacts.
- `wheelhouse/package/` contains ZIP deliverables combining each repaired wheel
  with its installation README.

The Linux matrix is `x86_64` only. An arm64 Linux release requires a separate
manylinux arm64 build and native or emulated validation; renaming an x86_64
wheel does not change its architecture. See
[MANYLINUX-DISTRIBUTION.md](MANYLINUX-DISTRIBUTION.md) for the detailed Linux
procedure.

#### macOS Apple Silicon and Intel wheels

For a local cibuildwheel release, install the official universal2 macOS
installers for every requested Python version from
[python.org](https://www.python.org/downloads/macos/). Homebrew or pyenv Python
can create a native local wheel, but cibuildwheel uses the official framework
installations for a controlled portable release matrix. The helper checks these
prerequisites before downloading its build tooling.

On an Apple Silicon Mac, one command builds CPython 3.10 through 3.14 wheels for
both Apple Silicon (`arm64`) and Intel (`x86_64`):

```bash
./MACOS-INSTALL-BUILD-PREREQUISITES.sh
./MACOS-CREATE-WHEELS.sh
```

Rosetta 2 is required to execute and validate the Intel wheels. An Intel build
Mac produces Intel wheels only because it cannot execute Apple Silicon
binaries. To deliberately limit an Apple Silicon build to arm64, run:

```bash
MACOS_ARCHS=arm64 ./MACOS-CREATE-WHEELS.sh
```

To build only one Python ABI during development:

```bash
MACOS_BUILD="cp314-macosx_*" ./MACOS-CREATE-WHEELS.sh
```

The macOS helper uses cibuildwheel and delocate, smoke-tests each installed
wheel, verifies that compiled extensions are present, rejects unexpected
indicator source files, and creates a ZIP deliverable for every wheel. It
requires a clean checkout by default; `ALLOW_DIRTY=1` is reserved for deliberate
local validation builds. See
[MACOS-DISTRIBUTION.md](MACOS-DISTRIBUTION.md) for the complete native macOS
procedure and
[MULTI_OS_WHEEL_CREATION_INFORMATION.md](MULTI_OS_WHEEL_CREATION_INFORMATION.md)
for platform constraints and future automation guidance.

#### Verify before distribution

Install every wheel with its matching Python version and architecture in a
fresh environment outside the repository, then run:

```bash
python -c "import bamboo_ta; print(bamboo_ta.__version__)"
bta-start-here --help
bta-test-indicators relative_strength_index 1d
bta-test-all-indicators 1d
```

The package version, Python tag (`cp310` through `cp314`), and platform tag must
match the intended recipient. Linux cannot create or verify a macOS extension
wheel, and macOS cannot create a manylinux wheel without the maintained Linux
container workflow.

### Verify authoritative indicator calculations

The reviewed baseline suite protects every public indicator against accidental
value or result-contract drift without standardizing intentional formulas:

```bash
python indicator_baselines.py compare
```

It checks all default direct calls plus every compatible DataFrame accessor and
`IndicatorPipeline` result. Values use `1e-9` absolute tolerance; NaN positions,
indexes, names, columns, declared parameters, provenance, and documented ATR/TR
variant identities are checked separately. Normal comparison never rewrites the
expected data. See
[documentation/indicator_baselines.md](documentation/indicator_baselines.md)
for the explicitly reviewed regeneration procedure.

#### When and where the baselines are used

The baseline files are test references, not runtime inputs. Installing or using
`bamboo_ta` does not load them and indicator calculations never depend on them.
They are read by:

- `python indicator_baselines.py compare`, the explicit calculation-protection
  command;
- `tests/test_indicator_baselines.py`, which runs as part of
  `python -m pytest`; and
- `release-check.sh`, which runs both pytest and the explicit comparator as part
  of the maintained local release gate.

`test_all_indicators.py` checks whether every indicator executes and satisfies
its result contract, but it does not compare all values with the saved corpus.
`export_indicator_values.py` creates a visual before/after investigation report;
it neither reads nor updates the authoritative hashes.

#### Correct a wrong indicator or add a new one

A committed baseline records the last reviewed behavior; it is not proof that
the behavior is mathematically correct. Never regenerate it first when an
indicator appears wrong, because that would merely approve the suspected bug.

1. Record the current protection result and artifact hashes:

   ```bash
   python indicator_baselines.py compare
   shasum -a 256 tests/baselines/indicator_baselines.json.gz \
     tests/baselines/indicator_baseline_manifest.json
   ```

2. Establish the intended result from an independent source: the original Pine
   Script, a published formula, TA-Lib, or a hand-calculated small example. Add
   a focused regression test that checks numeric values, warm-up/NaN positions,
   index, output name, and DataFrame columns as applicable.

3. Implement the formula correction, or add and register the new indicator.
   Do not alter an intentional ATR/TR implementation just to make indicators
   uniform; preserve the source-specific variant recorded in
   [documentation/atr_variants.md](documentation/atr_variants.md).

4. Run the focused test. For a correction, the normal comparator should now
   fail only for the intentionally changed indicator. For a new indicator, it
   should report the expected registry difference.

5. Generate candidate artifacts outside the repository:

   ```bash
   python indicator_baselines.py generate --review \
     --output /tmp/indicator_baselines.json.gz \
     --manifest-output /tmp/indicator_baseline_manifest.json
   ```

6. Require an exact candidate diff. Use `--expect-changed` for a corrected
   existing indicator, or `--expect-added` for a newly registered indicator;
   repeat either option when intentionally handling more than one:

   ```bash
   # Existing indicator with an intentional calculation correction
   python indicator_baselines.py diff \
     --candidate-baseline /tmp/indicator_baselines.json.gz \
     --candidate-manifest /tmp/indicator_baseline_manifest.json \
     --expect-changed relative_strength_index

   # Newly added indicator
   python indicator_baselines.py diff \
     --candidate-baseline /tmp/indicator_baselines.json.gz \
     --candidate-manifest /tmp/indicator_baseline_manifest.json \
     --expect-added my_new_indicator
   ```

   The command is read-only. It rejects unlisted indicators, removed
   indicators, and top-level changes such as deterministic input, schema, or
   ATR-inventory drift. Review the reported corpus and manifest fields; a
   formula fix normally changes `result`/`result_sha256`, while signature,
   parameters, provenance, or result-contract changes require their own
   explanation.

7. Verify the complete candidate before promotion:

   ```bash
   python indicator_baselines.py compare \
     --baseline /tmp/indicator_baselines.json.gz \
     --manifest /tmp/indicator_baseline_manifest.json
   python -m pytest -q
   python test_all_indicators.py 1d
   python validate_indicator_docstrings.py
   python validate_indicator_examples.py
   python export_indicator_values.py
   ```

   Use the HTML export to inspect the corrected values and parameters, but use
   the independent regression test and candidate comparator as the acceptance
   evidence.

8. Only after review, explicitly promote the candidate and rerun the normal
   protection:

   ```bash
   cp /tmp/indicator_baselines.json.gz tests/baselines/indicator_baselines.json.gz
   cp /tmp/indicator_baseline_manifest.json tests/baselines/indicator_baseline_manifest.json
   python indicator_baselines.py compare
   shasum -a 256 tests/baselines/indicator_baselines.json.gz \
     tests/baselines/indicator_baseline_manifest.json
   git diff --check
   ```

Document the source, focused expected values, exact diff, before/after hashes,
and verification commands in the issue or pull request. Mention an intentional
formula correction in `CHANGELOG.md`, because downstream stored values and
signals may change.

### Measure runtime and memory

Run the quick structural benchmark after calculation correctness passes:

```bash
python benchmark_indicators.py run \
  --profile quick \
  --artifact-kind checkout \
  --output /tmp/bamboo-ta-quick.json
```

The full profile measures representative direct, accessor, sequential pipeline,
and multiprocessing paths at 1,500, 100,000, and 1,000,000 rows. Reports record
machine, interpreter, dependency, package location, runtime, and peak resident
memory metadata. Compare only like-for-like environments. Pure versus compiled
wheel instructions and regression thresholds are in
[benchmarks/README.md](benchmarks/README.md).

### Download or refresh OHLCV fixture data

`download-data.py` downloads Binance spot candles through CCXT and writes the
compact format expected by Bamboo-TA. CCXT is optional and must be installed
separately:

```bash
python -m pip install ccxt
```

Preview and validate the default download—1,500 completed BTC/USDT daily
candles—without changing the fixture:

```bash
python download-data.py --dry-run
```

Update the bundled fixture only after reviewing the dry-run window:

```bash
python download-data.py
```

The downloader paginates Binance responses, excludes the current incomplete
candle by default, validates timestamps/OHLCV values, and replaces the output
atomically. Use `python download-data.py --help` to set another symbol,
timeframe, limit, output path, or to include the open candle. The default output
is `bamboo_ta/data/BTC_USDT-1d.json`. The older Freqtrade conversion procedure
is retained in [the data download notes](bamboo_ta/data/DOWNLOAD-FT-DATA.md).

Because this command accesses Binance, it requires network access. A successful
`--dry-run` does not write any file.

### Generate the combined indicator documentation

Indicator docstrings are the source of truth for the generated reference at
`documentation/indicators.md`. `fetchdocstrings.py` imports each primary
indicator module, extracts the function or module docstring, writes the combined
Markdown reference, and refreshes this README's generated category inventory:

```bash
python fetchdocstrings.py
```

Both generated files are committed. Validate docstrings and executable examples
before regenerating them:

```bash
python validate_indicator_docstrings.py
python validate_indicator_examples.py
python fetchdocstrings.py
```

Then inspect the changes. To confirm a clean checkout has no generated drift:

```bash
python fetchdocstrings.py
git diff --exit-code -- documentation/indicators.md README.md
```

The regression suite also reruns the generator and checks that it reproduces the
committed files.

### Create the indicator-values overview

The example validator and HTML exporter execute Python from indicator docstrings
with your local permissions. Run them only from a checkout you trust.

`export_indicator_values.py` creates a human-readable HTML calculation overview
from the bundled fixture. It discovers the authoritative public registry, reads
each indicator's `Examples:` section, executes every complete and independently
numbered method, and captures all returned Series, DataFrames, arrays, tuple
parts, and stdout:

```bash
python export_indicator_values.py
```

The timestamped `indicator_values_YYYYMMDD_HHMMSS_TZ.html` report is written to
the repository root. It includes the last 10 source candles beside the last 10
calculated rows for each output, plus registry/method/failure totals. Directly
below each indicator heading, an `Indicator parameters` signature block shows
the function's declared parameter names, type annotations, default values, and
return type. The command returns a nonzero status if
discovery or any documented method fails, but still writes the report with the
relevant traceback for diagnosis.

This exporter does not download data and does not compare values with a remote
TradingView API. It is an overview for manually checking Bamboo-TA results
against the documented analytical, Pine Script, or third-party baseline.

### Fixture or documentation-only maintenance order

When only updating fixture data or indicator documentation, use this shorter
order. For a new or corrected indicator, follow the complete workflow above:

```bash
python download-data.py --dry-run       # networked; review the candle window
python download-data.py                 # only when intentionally refreshing data
python validate_indicator_docstrings.py
python validate_indicator_examples.py
python fetchdocstrings.py
python export_indicator_values.py
python indicator_baselines.py compare
python benchmark_indicators.py run --profile quick --output /tmp/bamboo-ta-quick.json
python -m pytest -q
python test_all_indicators.py 1d
git diff --check
```

Review fixture, generated Markdown/README, and HTML-report changes before
committing. Timestamped HTML reports are local review artifacts unless a release
process explicitly asks for one to be retained.

---

## Contributing

1. `python -m pip install -e '.[dev]'`
2. Implement the indicator under the appropriate category using the Series-first contract from `00.AI_INSTRUCTIONS.md`.
3. Register it in the category `__all__` plus the top-level `bamboo_ta/__init__.py`.
4. Update focused regression tests under `tests/` and, if applicable, fixtures/baselines.
5. Document behavioural changes in the indicator docstring and the README if it affects usage.
6. Run the validators and `fetchdocstrings.py`, then inspect the generated changes.

Please run the commands listed in the testing section before opening a PR.

---

## Disclaimer

Bamboo-TA is a personal project, and while I make every effort to ensure accuracy, I cannot guarantee the functionality of the indicators. They are tested against Binance (BTC/USDT) data and compared with similar indicators on [TradingView](https://www.tradingview.com/?aff_id=139223).

I personally use these indicators to build my own trading strategies, for backtesting and manual & bot trading using the [Freqtrade trading bot](https://www.youtube.com/watch?v=VHvikJmQrVM&list=PL8gq8aFDPpbNEx4lUvpmRjxtCkjvX-Jpg). So it is in my own personal best interest to make these indicators work as accurately as possible.

Suggestions and bug reports are welcome, but fixes will be handled on a best-effort basis. Please be patient!

## Indicator sources

- [ThinkOrSwim Tech indicators](https://tlc.thinkorswim.com/center/reference/Tech-Indicators)
- [Legendary TA](https://github.com/just-nilux/legendary_ta)
- [CryptoFrog Custom Indicators](https://github.com/froggleston/cryptofrog-strategies/blob/main/custom_indicators.py)
- [Linnsoft](https://www.linnsoft.com/techind/accumulation-distribution)
- [Profitspi](https://www.profitspi.com/stock/view.aspx?v=stock-chart-library)
- [Cybernetic Analysis](https://www.neuroshell.com/manuals/cyber/index.html)
- [TRradeStation](https://help.tradestation.com/10_00/eng/tradestationhelp/elanalysis/indicator/price_channel__percent_pc_indicator_.htm)
- [Sierra Chart](https://www.sierrachart.com/index.php?page=doc/TechnicalStudiesReference.php)
- [qtpylib](https://github.com/ranaroussi/qtpylib/blob/main/qtpylib/indicators.py)
- Tradingview
---

## License

MIT © Bamboo-TA Contributors
