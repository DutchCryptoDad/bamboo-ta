# Bamboo-TA

![Bamboo-ta](./bamboo_ta/images/bamboo.png)

> Modern, Series-first technical analysis indicators for pandas.

[![license](https://img.shields.io/github/license/DutchCryptoDad/bamboo-ta)](#license)
[![Python Version](https://img.shields.io/pypi/pyversions/bamboo-ta?style=flat)](https://pypi.org/project/bamboo-ta/)
[![PyPi Version](https://img.shields.io/pypi/v/bamboo-ta?style=flat)](https://pypi.org/project/bamboo-ta/)
[![Package Status](https://img.shields.io/pypi/status/bamboo-ta?style=flat)](https://pypi.org/project/bamboo-ta/)
[![Downloads](https://img.shields.io/pypi/dm/bamboo_ta?style=flat)](https://pypistats.org/packages/bamboo_ta)
[![Stars](https://img.shields.io/github/stars/DutchCryptoDad/bamboo-ta?style=flat)](https://github.com/DutchCryptoDad/bamboo-ta/stargazers)
[![Forks](https://img.shields.io/github/forks/DutchCryptoDad/bamboo-ta?style=flat)](https://github.com/DutchCryptoDad/bamboo-ta/forks)
[![Contributors](https://img.shields.io/github/contributors/DutchCryptoDad/bamboo-ta?style=flat)](https://github.com/DutchCryptoDad/bamboo-ta/graphs/contributors)
[![Issues](https://img.shields.io/github/issues-raw/DutchCryptoDad/bamboo-ta?style=flat)](https://github.com/DutchCryptoDad/bamboo-ta/issues)
[![Closed Issues](https://img.shields.io/github/issues-closed-raw/DutchCryptoDad/bamboo-ta?style=flat)](https://github.com/DutchCryptoDad/bamboo-ta/issues?q=is%3Aissue+is%3Aclosed)

Bamboo-TA provides **1,001 functions** across two APIs. The indicator registry
contains 869 functions, including existing aliases and utilities. The 132
[research tools](documentation/research.md) use a separate namespace for
portfolio matrices, fills, backtest audits and other offline results.
Try `python tools/test_indicator.py research.expected_shortfall` for a synthetic
research example, or `python tools/test_indicator.py rolling_beta 1d` for a
two-market demonstration with a synthetic benchmark. Supply your own aligned
data for real comparisons. Most indicators take pandas Series.
Some utilities take a DataFrame or an array. Use the function signature
to determine the required inputs. Shared calculations use NumPy, pandas,
SciPy and internal helpers. The [quick start](#quick-start) demonstrates
direct calls, the DataFrame accessor and named output columns.

**Upgrading from 1.3.4?** Read the [migration guide](documentation/migration_202612.md)
before reusing cached features. Historical signals can change with confirmed
pivots and fractals. Check the installed version before running a saved strategy.

[Installation](#installation) · [Quick Start](#quick-start) · [Indicator Browser](#indicator-browser-interactive) · [Pipeline](#indicator-pipeline-tutorial)

## Documentation index

See [selective releases](RELEASE.md#selective-transfer-from-dev-to-main)
for the handoff from `dev` to `main`. Pine compiler, conversion and archive
instructions in this index apply to the `dev` branch.

| Topic | Guides |
| --- | --- |
| Road to 1001 | [Expansions 009–018 and validation scope](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/road-to-1001/README.md) |
| Research | [Inputs, signatures and runnable recipes for 132 tools](documentation/research.md) |
| Pine discovery | [Indicator Discovery & Uniqueness Framework](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-discovery-uniqueness/README.md) |
| TradingView V4 | [Generate four studies and verify Expansion 002 exports](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/automated-tradingview-v4-validation/README.md) |
| Indicator quality | [Standardization and documentation](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-standardization-documentation-quality/README.md) |
| 100 Pine studies | [Expansion 009 and scope of archived comparisons](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-009/README.md) |
| 100 Pine calculations | [Expansion 008, calculation scope and validation](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-008/README.md) |
| 33 Pine calculations | [Expansion 007, calculation scope and import exclusions](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-007/README.md) |
| 35 Pine calculations | [Expansion 006 and the 100 candidate decisions](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-006/README.md) |
| 40 Pine ports | [Expansion 005 and the 51 candidate decisions](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-005/README.md) |
| 31 Pine ports | [Expansion 004 and follow-up research](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-004/README.md) |
| 52 Pine ports | [Expansion 003 usage, source versions and six TradingView studies](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-003/README.md) |
| 25 Pine ports | [Expansion 002 usage, verification and source versions](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-002/README.md) |
| Five Pine ports | [Expansion 001 usage, validation and source versions](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-001/README.md) |
| Pine coverage | [Archive comparison and implementation queue](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion/OVERLAP.md) |
| Pine research | [Pine Script Indicator Expansion](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion/README.md) |
| Pine implementation | [Four project tracks](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion/README.md#implementation-projects-on-dev) and [Squeeze Momentum validation](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion/popular-tradingview-indicators/README.md) |
| Automated Pine checks | [Automated Pine Script Validation](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/automated-pine-script-validation/README.md) |
| Offline conversion | [Search the database, convert one indicator and use the Python output](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/local-pine-script-compiler/README.md) |
| Compiler roadmap | [Verified v3 status and v4 handoff](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/local-pine-script-compiler/V4.md) |
| Compiler verification | [Pine Compiler Verification Framework](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-compiler-verification-framework/README.md) |
| Compiler reliability | [Pine Compiler Correctness & Reliability](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-compiler-correctness-reliability/README.md) |
| Native TradingView verification | [Reference scripts, export instructions and offline comparison](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/native-tradingview-compiler-verification/README.md) |
| Validation levels | [V0 through V5](documentation/validation_levels.md) |
| Independent engine | [Reproduce the V3 analytical pilot](documentation/validation_levels.md#reproduce-the-v3-analytical-pilot) |
| Validation | [Indicator Validation Framework](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-validation-framework/README.md) |
| Getting started | [Installation](#installation) · [Quick start](#quick-start) · [Interactive browser](#indicator-browser-interactive) |
| Indicators | [Category list](#indicator-categories) · [Full reference](documentation/indicators.md) · [ATR variants](documentation/atr_variants.md) |
| Strategies | [Backtest options](#backtest-options) · [Pipeline tutorial](#indicator-pipeline-tutorial) · [Pipeline behavior](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-correctness/pipeline-improvements.md) |
| Upgrading | [Migration guide](documentation/migration_202612.md) · [Historical comparison](documentation/historical_compatibility.md) · [Changelog](CHANGELOG.md) |
| Correctness | [Project overview](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-correctness/README.md) · [Audit inventory](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-correctness/issue-inventory.md) · [Availability at candle close](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-correctness/lookahead-audit.md) |
| Compatibility | [API decisions](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-api-consistency/README.md) · [Indexes and dependencies](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-correctness/index-compatibility.md) · [Parameter audit](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-correctness/parameter-audit.md) · [External references](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-correctness/reference-validation.md) |
| Indicator Browser | [Indicator Browser 2.0](documentation/browser.md) |
| Development | [Workflow](WORKFLOW.md) · [Indicator development](documentation/indicator_development.md) · [Tools](documentation/Development-Tools.md) · [Repository guidelines](AGENTS.md) |
| Verification | [Baselines](documentation/indicator_baselines.md) · [Property tests](documentation/property_testing.md) · [Fixture download](bamboo_ta/data/DOWNLOAD-FT-DATA.md) |
| Performance | [Optimization project](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/optimization-202612/README.md) · [Timings](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/optimization-202612/indicator-timings.csv) · [Benchmarks](benchmarks/README.md) |
| Distribution | [Release manager](RELEASE.md#release-manager) · [Release guide](RELEASE.md) · [Build the wheel](RELEASE.md#build-the-wheel-and-source-distribution) · [TestPyPI](RELEASE.md#publish-to-testpypi) · [Production PyPI](RELEASE.md#publish-to-pypi) · [PyPI](https://pypi.org/project/bamboo-ta/) |

## Installation

Use Python 3.10 or newer. Create an environment once and activate it in
each new terminal. On macOS or Linux run

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell run

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Install from PyPI

```bash
python -m pip install --upgrade pip
python -m pip install --upgrade bamboo-ta
python -c "import bamboo_ta as bta; print(bta.__version__)"
```

This installs the latest published release. To pin the January 2027 version,
run `python -m pip install "bamboo-ta==202701"`.

### Install 202701 from source

In the root of the 202701 checkout, with your environment activated, run

```bash
python -m pip install .
bta-start-here --version
```

Both installation methods install the browser commands with the package.
Run `start-here` in a terminal to browse. If the command is missing from
your PATH, use `python -m bamboo_ta.start_here` with the same interpreter.
Check the installed version before running a saved strategy.

### For local development

From the repository root, run the following command.

```bash
python -m pip install -e '.[dev]'
```

The development extra installs the test, Hypothesis property-testing,
benchmarking, validation, build, and distribution tools. Editable installs
ensure changes under `bamboo_ta/` are immediately available to the CLI tests.

## Quick Start

Run the following examples in order. The daily BTC/USDT example works
offline from any directory after installing 202701. To use your own data,
replace `load()` with `load("candles.csv")` for a file with time, open,
high, low, close and volume columns.

```python
import pandas as pd
import bamboo_ta as bta
from bamboo_ta.browser import load

df = load()
print(df.tail(5))
print(bta.relative_strength_index(df["close"], period=14).tail())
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
df_bta.bta.bollinger_bands(length=20, std_dev=2.0, append=True)
df_bta.bta.relative_strength_index(length=14, drift=5, append=True)
```


RSI accepts either `period` or `length` on all three routes. A null alias
is ignored. If both values are supplied, they must agree. For parameter
discovery, exclude keys returned by `bta.parameter_aliases(function)` from
the optimization space. See the [202612 migration guide](documentation/migration_202612.md)
for the full alias list, accepted calculation changes and cache guidance.
All three accept a positive integer `drift` for the distance between prices.
The default keeps `RSI_14`. A five-bar difference yields `RSI_14_D5`.
Bollinger Bands accepts `std_dev` everywhere. The accessor also accepts
`std` as an alternative spelling.

Appending with `append=True` checks all output names before writing. Choose
a distinct prefix when supported, or use `overwrite=True` to replace an
existing indicator column deliberately. Existing OHLCV columns are protected.

### Find the right call for any indicator

With Bamboo TA imported and an OHLCV DataFrame named `df`, use the following
commands in a notebook or Python shell.

```python
import inspect
import bamboo_ta as bta

df.bta.help()                         # List every public name
df.bta.help("relative_strength_index")
print(inspect.signature(df.bta.relative_strength_index))
help(bta.relative_strength_index)
```

The [full reference](documentation/indicators.md) includes direct calls,
pandas accessor calls and pipelines. Each numbered example uses the imports
and preparation above Method 1. Supply explicit inputs for utilities that
require arrays, another series or a prepared frame. Retrieve original
results, including tuples and scalar values, with `pipeline.get_result(alias)`.
Changing the input frame requires rebuilding configurations that capture
explicit Series or DataFrame arguments.

For historical compatibility the SMA and EMA accessors default to 20 and 12
bars respectively. Direct calls and pipelines default to 21 for both.
Pass `length=21` explicitly to compare the three routes.

## Backtest options

Use `lookahead=False` for closed-candle calculations. Omitting it preserves
legacy chart behavior and output conventions. Explicit `True` selects uniform
output options while permitting retrospective chart features.

```python
safe = bta.IndicatorPipeline(lookahead=False)
safe.add("relative_strength_index", length=14, prefix="fast")
safe.add("ichimoku_cloud", tenkan=9, kijun=26)
features = safe.run(df, show_progress=False)
assert "fast_RSI_14" in features and "ICS_26" not in features
```

[Read the migration guide and all 19 project decisions](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-api-consistency/README.md)
before changing existing strategies. Safe mode changes the availability of
some outputs. Always supply chronological input and evaluate after candle close.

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

btc_features = pipeline.run(df)
# To reuse the pipeline with your own second market, uncomment the next line.
# eth_features = pipeline.run(load("ETH_USDT-1d.csv"))
```

The first call uses the Quick Start DataFrame. Each additional market needs
its own DataFrame with the required OHLCV columns.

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
example, Stochastic RSI has separate `length_rsi` and `length_stoch` windows.
This ambiguous configuration is rejected before any calculation starts.

```python
pipeline.add("stochastic_rsi", length=14)  # ValueError: choose a specific window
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
pipeline = bta.IndicatorPipeline().add("average_true_range", length=14)
pipeline.run(df)
expected = bta.average_true_range(
    df["high"], df["low"], df["close"], length=14
)
actual = pipeline.get_result("average_true_range")
pd.testing.assert_series_equal(expected, actual)
```

### Repeated indicators and dependent calculations

A Series alias becomes its column name. A DataFrame alias prefixes each
column with the alias and an underscore. Raw results retain their original
names. Aliases must be unique and cannot shadow public indicator names.

```python
pipeline = bta.IndicatorPipeline("smoothed-rsi")
pipeline.add("relative_strength_index", period=7, alias="fast_rsi")
pipeline.add("relative_strength_index", period=14, alias="slow_rsi")
pipeline.add("simple_moving_average", column="fast_rsi", length=10, alias="smooth")
result = pipeline.run(df)
fast = pipeline.get_result("fast_rsi")
slow = pipeline.get_result("relative_strength_index", occurrence=1)
```

Numbering starts at zero in configuration order, including failed calls.
A repeated name alone is ambiguous. A new run or configuration change clears
previous results. If two outputs would have the same column name, give them
distinct aliases.

### Multiprocessing and compatibility

For parallel execution, save your code in a Python file and run the file
from a terminal. In a notebook, interactive shell or script read from
standard input, use `pipeline.run(df)` to avoid worker startup errors.

```python
if __name__ == "__main__":
    result = pipeline.run(df, multiprocess=True, num_processes=4)
```

Both modes wait for required inputs, including outputs named by `column`
or `columns`. Independent calls can run together. Single ready calls run
locally. Workers receive only the bound arguments. The returned columns
follow configuration order. Check the execution log for missing inputs,
alias cycles and output collisions. Put multiprocessing calls inside an
`if __name__ == "__main__":` guard when running a script on spawn platforms.

`Strategy` remains an alias for compatibility with existing code. The older
DataFrame-first form continues to work:

```python
strategy = bta.Strategy(df, name="legacy-feature-set")
strategy.add("simple_moving_average", length=21)
result = strategy.run()
```

## Indicator Browser (Interactive)

In 202701, [Indicator Browser 2.0](documentation/browser.md)
searches all 1,001 functions offline. Run any one of these commands in
your activated environment.

```bash
bta-start-here
start-here
python -m bamboo_ta.start_here
```

Press `/`, type `rsi` and press Enter. Press `p` to change parameters,
`t` to calculate, `v` to chart or `c` to generate Python code. Press
Space to mark two configurations and `m` to compare them.

### Search, inspect and calculate from the command line

```bash
bta-start-here --help
bta-start-here --version
bta-start-here --search "rel str"
bta-start-here --search rsi --category momentum
bta-start-here --tag breakout
bta-start-here --info rsi
bta-start-here --params rsi
bta-start-here --run rsi --set length=7 --chart
bta-start-here --compare rsi rsi --set 1.length=7 --set 2.length=21
bta-start-here --benchmark rsi --repeat 10
bta-start-here --check rsi
```

`--check` tests three historical prefixes for changes when later candles
are added. A match does not establish a validation level.

### Generate examples and use your own data

```bash
bta-start-here --example rsi --route direct
bta-start-here --example rsi --route accessor
bta-start-here --example rsi --route pipeline
bta-start-here --example rsi --route freqtrade
```

For a local TradingView CSV, supply the file path and a new export name.
Use complete candles and check the timestamp and volume columns.

```bash
bta-start-here --run rsi --data candles.csv --export rsi.csv
```

See the [browser guide](documentation/browser.md) for timeframes, column
mapping, favorites, shortcuts and export formats.

What it does:
- Automatically discovers every public indicator from the package registry.
- Includes multiple indicators implemented in a shared module.
- Lets you drill down into indicator categories and functions.
- Shows the selected function's documentation, falling back to module help when needed.
- Lists the new `analytics`, `pine_studies` and `research` categories. Research tools
  run with their own synthetic examples, independently of the selected timeframe.
- Lists [Expansion 008](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-008/README.md) under
  `candles`, `cycles`, `momentum`, `trend`, `volatility` and `volume`.
- Lists [Expansion 007](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-007/README.md) under
  `candles`, `cycles`, `momentum`, `trend`, `volatility` and `volume`.
- Lists [Expansion 006](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-006/README.md) under
  `candles`, `cycles`, `momentum`, `trend`, `volatility` and `volume`.
- Lists [Expansion 005](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-005/README.md) under
  `candles`, `momentum`, `trend`, `volatility` and `volume`.
- Lists [Expansion 004](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-004/README.md) under
  `candles`, `momentum`, `trend`, `volatility` and `volume`.
- Lists [Expansion 003](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-003/README.md) under
  `candles`, `cycles`, `momentum`, `trend`, `volatility` and `volume`.
- Lists [Expansion 002](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-002/README.md) under
  `trend`, `momentum`, `volume` and `volatility`.
- Lists [Expansion 001](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-001/README.md)
  under `volatility` (ATR Percentile Rank, Chandelier Exit, Bollinger Bands %B
  and Schwager Volatility Ratio) and `volume` (Cumulative Volume Delta).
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

Use Tab and arrows to navigate, `d` for help on a function, `p` for
parameters, `t` to calculate, `c` for code and `?` for all shortcuts.
Use Esc to return and `q` to quit. Python builds without curses support
line commands. No Rich or Textual installation is required.

---

## Accessing information

Use Python's built-in help to see the installed signature, parameters and
examples. The [indicator reference](documentation/indicators.md) is generated
from the same docstrings.

```python
import bamboo_ta as bta
help(bta.absolute_price_oscillator)
```

With the Quick Start DataFrame, compute the oscillator and mark zero crossings.

```python
apo = bta.absolute_price_oscillator(df["close"], fast=12, slow=26, mamode="sma")
df["signal_long"] = (apo > 0) & (apo.shift(1) <= 0)
df["signal_short"] = (apo < 0) & (apo.shift(1) >= 0)
```

---

## Indicator Categories

Bamboo-TA includes a wide range of technical analysis indicators organized into the following categories:

### Analytics

Statistical, cross-market and price structure calculations.

- Absolute Breadth Index
- Advance Decline Line
- Alpha Beta Filter
- Amihud Illiquidity
- Approximate Entropy
- Arms Index
- Autocorrelation Periodogram
- Band Occupancy
- Band Reentry Delay
- Bayesian Change Probability
- Biweight Midvariance
- Bowley Skewness
- Breadth Divergence
- Breadth Thrust
- Breakout Acceptance
- Butterworth Lowpass
- Causal Wiener Filter
- Chebyshev Lowpass
- Congestion Density
- Corwin Schultz Spread
- Cross Sectional Dispersion
- Cusum Breaks
- Detrended Fluctuation Exponent
- Deviation Asymmetry
- Directional Change Events
- Directional Change Overshoot
- Dollar Volume Shock
- Dominant Fft Period
- Downside Beta
- Downside Semivariance
- Ehlers Roofing Filter
- Engle Granger Test
- Equal Weight Return
- Event Anchored VWAP
- Ewma Variance
- Excursion Area
- Excursion Duration
- False Breakout Rate
- Frog In Pan Momentum
- Garman Klass Volatility
- Gaussian Causal Filter
- Hampel Filter
- Har Volatility Forecast
- Hedge Ratio Instability
- Hedged Spread Zscore
- High Low Liquidity Ratio
- High Volume Nodes
- Holt Linear Smoothing
- Hour Of Week Volatility
- Huber Trend
- Information Ratio
- Interquartile Range
- Intraday Seasonality
- Jump Variation
- Kalman Hedge Ratio
- Kalman Local Level
- Kalman Local Trend
- Kyle Lambda Proxy
- Lead Lag Correlation
- Lempel Ziv Complexity
- Level Retest Latency
- Log Price Spread
- Lomb Scargle Period
- Low Volume Nodes
- Mann Kendall Trend
- Mcclellan Oscillator
- Mcclellan Summation Index
- Mean Crossing Rate
- Medcouple
- Median Absolute Deviation
- Median Constituent Return
- Median Hybrid Filter
- Momentum Breadth By Horizon
- Momentum Half Life
- Momentum Turnover
- Mutual Information
- New High Low Index
- One Euro Filter
- Opening Range
- Ou Equilibrium Distance
- Ou Half Life
- Overnight Return
- Page Hinkley Change
- Partial Autocorrelation
- Path Consistency
- Percent Above Average
- Percentile Rank
- Permutation Entropy
- Point Of Control Shift
- Previous Session Levels
- Price Discovery Ratio
- Price Level Age
- Price Ratio Spread
- Profile Entropy
- Profile Overlap
- Qn Scale
- Quantile Regression Channel
- Range Rotation Factor
- Realized Bipower Variation
- Realized Quarticity
- Record High Intensity
- Regime Dwell Time
- Regression Prediction Interval
- Regression Residual Zscore
- Relative Strength Line
- Residual Momentum
- Return Acceleration Zscore
- Return Reversal Score
- Reversion Hit Rate
- Reversion Speed
- Risk Adjusted Momentum
- Robust Zscore
- Rogers Satchell Volatility
- Roll Spread Estimate
- Rolling Alpha
- Rolling Ar1 Coefficient
- Rolling Beta
- Rolling Cointegration Residual
- Rolling Cosine Similarity
- Rolling Curvature
- Rolling Hedge Ratio
- Rolling Hurst Rs
- Rolling Kendall
- Rolling Log Trend
- Rolling Mode
- Rolling Pearson
- Rolling Slope Tstat
- Rolling Spearman
- Runs Test Zscore
- Sample Entropy
- Segmented Trend Break
- Session Close Location
- Session Gap Fill
- Session Range Percentile
- Session Return
- Session Volume Curve
- Siegel Repeated Median
- Sign Persistence
- Skip Period Momentum
- Spectral Centroid
- Spectral Entropy
- Spread Crossing Frequency
- Spread Divergence Events
- Spread Holding Time
- Stationary Spread Test
- Support Touch Count
- Swing Extension Ratio
- Swing Leg Duration
- Swing Retracement Depth
- Tail Dependence
- Theil Sen Slope
- Time To Session Extreme
- Time Under Trend
- Tracking Error
- Trailing Savitzky Golay
- Transition Probabilities
- Trend Line Violations
- Trimmed Mean
- Turnover Velocity
- Up Down Capture Momentum
- Upside Beta
- Upside Semivariance
- Value Area Levels
- Variance Ratio Test
- Volatility Of Volatility
- Volatility Term Slope
- Volume At Cost Skew
- Volume Autocorrelation
- Volume Clock Speed
- Volume Concentration
- Volume Return Lead Lag
- VWAP Crossing Frequency
- VWAP Distance In ATR
- VWAP Drift
- VWAP Volume Quantiles
- Wavelet Band Energy
- Weekday Return Profile
- Winsorized Mean
- Yang Zhang Volatility
- Zero Return Fraction

### Candles

Indicators for candlestick pattern analysis and transformations:

- Bar Overlap
- Candle Details
- Candle Range Reversal
- Candle Spread Oscillator
- Candle Trigrams
- Candlestick Patterns
- Centered Candles
- Consecutive Gap Displacement
- Displacement Gap
- Doji Pattern
- Donchian Wicks
- Dynamic Exhaustion Bars
- Engulfing Sweeps
- Exhaustion Bars
- Extreme Engulfing
- Hammer Range Signals
- Hansen Heiken Ashi
- Heiken Ashi
- Hl2
- Hlc3
- Hull Candle Strength
- Impulse Base
- Inside Bar Pattern
- Linear Regression Candles
- Midpoint
- Midprice
- Ohlc4
- Pipe Reversals
- Popgun Pattern
- Redk Bar Strength
- Roc Candles
- Short Term Reversals
- Smoothed Heiken Ashi
- Stocashi
- Strat Candles
- Third Day Breakout
- Three Bar Triangle
- Trending Highs Lows
- Tweezers And Kangaroo Tail
- Volume Star Reversal
- Weighted Close Price
- Wick Size
- Zscore Candles

### Cycles

Indicators for analyzing market cycles:

- Autocorrelation
- Detrended Synthetic Price
- Ehlers Price Radio
- Even Better Sinewave
- Fractal Dimension Index
- Fractal Leg Ratios
- Goertzel
- High Low Cycles
- Hilbert Transformer
- Hurst Pivot Cycles
- Normalized EMA Cycle
- Pi Cycle Top
- Pi Cycle Zscore
- Volume Adjusted Schaff Trend Cycle

### Momentum

Indicators that measure the rate of change in price movements:

- Absolute Price Oscillator
- Accelerator Oscillator Plus
- Adaptive Connors RSI
- Adaptive Price Zone Oscillator
- Amazing Oscillator
- Average Sentiment Oscillator
- Awesome Oscillator
- Balance Of Power
- Bias
- Bias And Sentiment Strength
- Bias Ratio Arbiter Ratio
- Body Swing Oscillator
- Bounded Slope
- Calculate Intraday Momentum Index
- Center Of Gravity
- Chande Forecast Oscillator
- Chande Momentum Oscillator
- Chaos Weighted RSI
- Commodity Channel Index
- Composite Index
- Coppock Curve
- Correlation Trend Indicator
- Cyclic Exhaustion
- Dahl Oscillator
- Delta RSI Oscillator
- Demarker
- Denoised Momentum
- Directional Movement
- Double MACD X
- Double Roc
- Dual RSI Smoother
- Effective Velocity
- Efficiency Ratio
- Ehlers Fisher Stochastic Center Of Gravity
- Ehlers Ray Index
- Elemental Force
- Elliott Wave Oscillator
- Extreme Duration
- Filtered Momentum
- Fisher Transform
- Godmode
- Heartbeat Momentum
- Hull Spread Oscillator
- Inertia
- Intraday Momentum Index
- Kaufmans Adaptive Moving Average
- Kdj
- Kijun Oscillator
- Know Sure Thing
- Laguerre RSI
- Larry Williams Proxy Index
- Lbr Three Ten
- Log Wilder Shift
- Logistic Equation
- Long Short Momentum
- MA Streak
- MACD
- MACD As
- MACD Leader
- MACD V
- Market Forecast Cluster
- Mean Deviation Detector
- Median MACD
- Momentum
- Momentum Acceleration
- Momentum Bias Index
- Momentum Burst
- Momentum Divergence
- Momentum Pinball
- Momentum Score
- Momentum Trail Oscillator
- Moving Average Contrarian Indicator
- Moving Average Convergence Divergence
- Moving Average Divergence
- Nested RSI
- Normalized Jurik Moving Average
- Oscillating Snake
- Percentage Price Oscillator
- Percentage Volume Oscillator
- Percentile Mean Reversion
- Pivot EMA Separation
- Polychromatic Momentum
- Pretty Good Oscillator
- Price Acceleration Convergence
- Price Acceleration Momentum
- Price Change Sentiment Index
- Price Delta Signals
- Price Deviation Reversal
- Price Heat Meter
- Projection Oscillator
- Psychological Line
- QQE Mod
- Range Strength Oscillator
- Raschke Compass
- Rate Of Change
- Ravi Fx Fisher
- Redk Relative Dual Roc
- Regression Slope Oscillator
- Relative Momentum Index
- Relative Strength Index
- Relative Strength Index Exponential
- Relative Vigor Index
- Roc Alert
- Roc Screener
- Rolling Sharpe Oscillator
- Root Derivation Loop
- RSI Chop Filter
- RSI Normalized Fisher
- RSI Pullback Memory
- RSI Range Breakouts
- RSI Swing Indicator
- Schaff Trend Cycle
- Slope Vortex
- Slow Stochastic Exits
- SMI Ergodic Indicator
- Smoothed Rate Of Change
- Squeeze Momentum
- Standardized MA Difference
- Stochastic Candles
- Stochastic Distance
- Stochastic Momentum Index
- Stochastic Momentum Index MFI
- Stochastic RSI
- Stochastic Trading Signals
- Stochastics Oscillator
- Super Smoother MA Oscillator
- TD Sequential
- Triple Exponential Average
- Triple Momentum
- Triple Smoothed Signals
- TRIX Histogram
- True Strength Index
- TTM Squeeze
- TTM Squeeze Pro
- Two Pole Oscillator
- Two Pole Oscillator Fixed
- Ultimate Oscillator
- Urika Relative Price
- Varadi Oscillator
- Velocity Acceleration Jerk
- Volume Weighted MACD
- Waddah Attar Explosion
- Waddah Attar Explosion ATR
- Wave Trend
- Wave Trend Oscillator
- Webbys RSI
- Wick Pressure Score
- Williams Pro Go
- Williams R

### Pine Studies

Numerical Pine studies evaluated on closed candles.

- Aegis Power Candles
- Aegis Prime Flow
- ATR Expansion Direction
- ATR Tail Bands
- Aura Squeeze
- Aura Volume Delta
- Average Proportional Capital
- Bandwidth Expansion State
- Bang For Buck
- Bull Bear Strength
- Buy Hold Entry Filter
- Candle Scale Comparison
- Cdc RSI Divergences
- Close Floor Position Size
- Close Location Pressure
- Close Trend Stochastic
- Coefficient Variation Bands
- Compact Range Breakout
- Crash Finder
- Days Drop
- Deltalex
- Dema RSI
- Dip Buyer Levels
- Directional Candle Streaks
- Doda Stochastic
- Dominant Directional ATR
- Donchian Extreme Age
- Double Donchian Pullback
- Dual Center Squeeze
- Edward Dynamic Channel
- EMA Deviation Breaks
- Engulfing Band Trend
- Engulfing Strength
- Fibonacci Ghost Cloud
- Fibonacci Wick Rejection
- Fractal Extension Anchors
- Full Candle EMA Cross
- Gamma Inspired Walls
- Gedhusek Trend Fibonacci
- Harkat Momentum
- Hhv Llv Trend
- Hi Lo Trend Bars
- High Low Poc
- Historical Close Extremes
- Historical Volatility Stochastic
- Ict Session Accumulation
- Inside Pin Bar
- Jxmodi Cross
- Last Extreme Bodies
- Liquidity Flow Zones
- Long Wick Trial
- Lumina Trend Channel
- Luminous Breakout Matrix
- Luminous Volume Flow
- MA Deviation Rate
- Mac Zlsma
- Marsi
- Matp RSI Position
- Midpoint Oscillation
- Momentum Flow Stochastic
- Multi Band Breakout
- Normalized Momentum
- Num Day Strength Index
- Paired Support Bands
- Pivot Crossover
- Power Bar Ratio
- Price Exhaustion
- Price Movement Factor
- Price Oscillator TR
- Price Weighted Volume Ribbon
- Pro Stochastics
- Profit Trailing Stop
- Progo
- Relative Volume Breakout
- Return Volatility Volume
- Saint Stochastic Alerts
- Short Cycle Rollover
- Smart Regression Signals
- Squid Channel
- Stochastic Rmi
- Strat Inside Sequences
- Strict Fractal Levels
- Swing Filter Ndos
- Taylor High Volume Filter
- Tema WMA Retest
- Three Four Bar Plays
- Tma Residual Bands
- Top Bottom Age
- Trap Car Extremes
- Trend Zone Averages
- Volatility Guppy
- Volume Balance
- Vpa Volume
- Vpe Volume Patterns
- Vsa Volume Spread
- Webby Tightness
- Webby Year Distance
- Wick Body Averages
- Year Price Extremes
- Zero Lag Lsma Turns

### Trend

Indicators that help identify the direction of market trends:

- Adaptive Harmonic Forecast
- Adaptive Super Smoother
- Adaptive Supertrend
- Adx Divergence Gap Monitor
- Alligator Bands
- Alligator Reclaim
- Alpha Sutte
- Archer Moving Averages Trends
- Arnaud Legoux Moving Average
- Aroon
- Average Directional Index
- Averager
- Bollinger Ott Spread
- Bollinger Trend
- Bollinger Trend Fast With MA
- Box Retracement
- Breakeven Failure
- Breakout Follow Through
- Breakouts
- BTC Macro Bull Bear Cycles
- Candle Pivot Stops
- Chande Kroll Stop
- Choppiness Index
- Confirmed Pivot Breakout
- Consolidation Breakout
- Cross Signals
- Decay
- Decreasing
- Detrended Price Oscillator
- Directional Sentiment Line
- Divergence Weighted Supertrend
- Donchian Percent
- Double Exponential Moving Average
- Dual Fibonacci Ranges
- Dual Volume Rma Bands
- Dynamic Extreme Channels Reversals
- Elder Impulse Snapshot
- EMA High Cross
- Equal High Low
- Evasive Supertrend
- Expanded Cloud
- Exponential Moving Average
- Extreme Age Cross
- Extreme HMA ATR Bands
- Fibonacci Range Signals
- Filtered False Breakout
- Fractal Weighted Moving Average
- Frama Channel
- Gann Hilo Activator
- Gaussian Channel
- Gk Trend Ribbon Spring And Prepare Hud
- Guppy Group Oscillator
- Halftrend
- Harmonic System
- Heikin Pivot Trail
- High Low Difference
- Higher Order Pivots
- Holt Winters Moving Average
- Hull Moving Average
- Hull Swing Points
- Hull Trend Continuation
- Icc Market Structure
- Ichimoku Cloud
- Impulse Trend Levels
- Increasing
- Jim Berg Volatility
- Jkk Ranging Filter
- Jurik MA Trend Breakouts
- Jurik Moving Average
- Katsanos Congestion Index
- Laguerre Filter
- Least Squares Moving Average
- Liquidity Pools
- Liquidity Rejection Targets
- Liquidity Sweeps
- Long Run
- Madrid Ribbon
- Max Gain Loss
- Mcginley Dynamic
- Mobo Bands
- Monster Breakout Index
- Moving Average Ratio Extremes
- Moving Average Shift
- Nadaraya Watson Smoothers
- Neural Probability Channel
- Open Close Trigger
- Parabolic SAR
- Pascals Weighted Moving Average
- Percent Price Channel
- Pivot Comparison
- Pivot Point Supertrend
- Pivot Price Change Rate
- Pivot Structure Events
- Pmax
- Polynomial Regression Clustering
- Predictive Weighted Average
- Price Channel
- Progressive Trend Tracker
- Q Stick
- R Squared Trend Strength
- Rainbow Moving Average
- Range Filter
- Range Return Signals
- Redk Auto Stepping Ladder
- Redk Slow Smooth Average
- Redk Williams Channel
- Rolling Moving Average
- Rolling Pivot Range
- Rolling Pivot Support Resistance
- Rolling Range Midpoint
- Rollover Lte
- Sequential Weighted Moving Average
- Short Run
- Simple Moving Average
- Sine Weighted Moving Average
- Smart Pivot Trend
- Smooth And Lazy Moving Average
- SSL Channels
- SSL Channels ATR
- Strict Fractals
- Super Smoother Filter
- Supertrend
- Supertrend Recovery
- Support And Resistance Zones
- Support Resistance Crossings
- Support Resistance Trail
- Swing Failure Pattern
- Swing Flow Indicator
- Swing Percentile Lines
- Symmetric Weighted Moving Average
- T3 Average
- Time Series Lag Reduction Filter
- Trend Magic Enhanced
- Trend Sentiment
- Trend Shift Events
- Trend Signals
- Trendilo Lsma
- Triangle Breakout
- Triangular Moving Average
- Triple Average Entries
- Triple Exponential Moving Average
- Triple Fibonacci Zones
- TTM Trend
- Turbulence Alignment
- Turtle Soup Extremes
- Twin Range Filter
- Uhl MA Crossover
- Urika Trend Strength
- Ut Bot
- Variable Index Dynamic Average
- Vertical Horizontal Filter
- Volatility Adjusted Ewma
- Volatility Contraction Breakout
- Volumatic Variable Index Dynamic Average
- Volume Volatility Strength
- Volume Weighted Moving Average
- Volume Weighted Trend
- Vortex Indicator
- Weighted Moving Average
- Wilders Moving Average
- Williams Fractal Trailing Stops
- Z Score Predictive Zones
- Zero Exponential Moving Average
- Zero Lag Exponential Moving Average

### Utility

Utility functions and indicators for various calculations:

- Calculate ATR Stop Loss Take Profit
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
- TOS Standard Deviation All
- Variance
- Year To Date
- Z Score

### Volatility

Indicators that measure the rate and magnitude of price changes:

- Aberration Bands
- Acceleration Bands
- Adx Volatility Waves
- Aegis Quantum Volatility Band
- ATR Caterpillar
- ATR Momentum
- ATR Percentile Rank
- ATR Price Distance
- ATR Probability Index
- Average True Range
- Balanced Price Range
- Bbw Expansion
- Bermaui Bands
- Bollinger Band Crossings
- Bollinger Bands
- Bollinger Bands Nadaraya Smoothed
- Bollinger Bands Percent B
- Chandelier Exit
- Current Band Crossings
- Dirty Market Index
- Distance Bands Oscillator
- Donchian Channel
- Donchian Squeeze
- Dual Bollinger Average
- Exertion Meter
- Exhaustion Rebound
- Exponential Deviation Width
- Fair Value Gap Detector
- Fibonacci Deviation Bands
- Fibonacci Volatility Bands
- Gap Size
- Garman Klass Yang Zhang
- Geometric Brownian Bands
- Grid Trading Delta
- Hg Standard Deviation
- High Low Cloud
- Historical Volatility Cross
- Historical Volatility Differential
- Hurst Winter Channel
- Intrabar Excursions
- Jon Andersen Standard Error Bands
- K Volatility Bands
- Keltner Channel
- Luminous Mean Reversion Channels
- Mass Index
- Mean Open Close Percentage
- Median Deviation Channel
- Momentum Weighted Bands
- Normalized Average True Range
- Parkinson Volatility
- Percentage Distance
- Radiant Mean Reversion
- Range Reentry Signals
- Range Spike Ladder
- Relative Range Zones
- Relative Volatility Index
- Relative Volatility Measure
- Rolling ATR Bands
- Rolling Quartiles
- RSI Bands
- Schwager Volatility Ratio
- Short Long Volatility
- Sortino Ratio
- Spread Deviation Bands
- Statistical Reliability Index
- System Quality Number
- Thermometer
- True Range
- True Range Quarter Channel
- Ulcer Index
- Value Chart
- Variation Oscillator
- Vix Spike Reversal
- Volatility Arbitrage
- Volatility Compression Breakout
- Volatility Cone
- Volatility Contraction Score
- Volatility Measure
- Volatility Meter
- Volatility Of Returns
- Volatility Speedometer
- Volatility Trigger Index
- Volatility Zscore
- Wilder Weighted Channel
- Williams Vix Fix
- Z Trend Channel

### Volume

Indicators that incorporate trading volume to confirm price movements:

- Absorption Bubbles
- Accumulation Distribution Index
- Accumulation Distribution Oscillator
- Accumulation On Balance Volume
- Adaptive Money Flow Index
- Breakout Volume
- Buy Sell Volume Period
- Chaikin Money Flow
- Closing Range
- Closing Volume Filter
- Cumulative Volume Delta
- Cvd Divergence Volume Profile
- Directional Volume Average
- Double Volume Oscillator
- Dynamic Money Flow
- Ease Of Movement
- Exceptional Volume Spike
- Extreme Volumes
- Faith Indicator
- Fear Greed Oscillator
- Flow Weighted Volume Oscillator
- Force Index
- Gary Oscillator
- High Liquidity Threshold
- Hybrid Volume Spread
- Klinger Volume Oscillator
- Linearity Finder
- Market Pressure Differential
- Money Flow Index
- Negative Volume Index
- Normalized Volume Pressure
- OBV Divergence
- On Balance Volume
- On Balance Volume Oscillator
- Per Volume Price Impact
- Positive Volume Index
- Price Volume
- Price Volume Coherence
- Price Volume Rank
- Price Volume Stochastic Divergence
- Price Volume Trend
- Relative Volume
- Rolling Volume Peak
- Smart Money Interest Index
- Smart Money Volume Index
- Smoothed Volume Roc
- Stopping Volume
- Supply Demand Volume
- Time Relative Volume Oscillator
- Trailing Average Dollar Volume
- True Range Momentum Volume
- Up Down Volume Ratio
- Value Traded Per Day
- Vffv
- Volume Body Surge
- Volume Breakout Signals
- Volume Climax
- Volume Deviation Zones
- Volume Exhaustion
- Volume Flag
- Volume Flow Indicator
- Volume Momentum
- Volume Momentum Index
- Volume Per Point
- Volume Pressure Analysis
- Volume Profile
- Volume Pump Wave
- Volume Range Imbalance
- Volume Reversals
- Volume Spike Direction
- Volume Spike RSI
- Volume Spread Events
- Volume Spread Signals
- Volume Supported Regression
- Volume Trend Sentiment
- Volume Weighted Average Price
- Volume Weighted Average Price Bands
- Vulture Bands
- VWAP Divergence
- Waters Williams Accumulation

---

## Testing & Validation

Repository tests use compact JSON OHLCV fixtures under `bamboo_ta/data/`, with
rows ordered as `[timestamp_ms, open, high, low, close, volume]`.

After `python -m pip install -e '.[dev]'`, run:

```bash
python tools/test_indicator.py heiken_ashi 1d           # focused public-indicator CLI
bta-test-indicators heiken_ashi 1d                # same command after installation
python -m bamboo_ta.candles.heiken_ashi           # module smoke test
python -m unittest discover -s tests -v           # regression tests
python tools/test_all_indicators.py                     # broad regression sweep
bta-test-all-indicators 1d                        # installed strict regression sweep
python tools/validate_indicator_docstrings.py           # docstring contract
python tools/validate_indicator_examples.py             # executable examples
python tools/indicator_baselines.py compare             # exact calculation parity
python tools/generate_type_stubs.py --check              # public typing/API drift
python -m mypy --strict --ignore-missing-imports tests/typing/valid_api.py
BAMBOO_TA_HYPOTHESIS_PROFILE=ci python -m pytest -q tests/test_property_contracts.py
```

`tools/test_indicator.py` resolves only functions in the public package export registry.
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
test. See [RELEASE.md](RELEASE.md) for the scope of local verification and
the dependency matrix.

## Repository maintenance scripts

Maintainers can run `./publish.sh --help` in the repository to see the
[release manager](RELEASE.md#release-manager). Use `--check` and `--build`
for local verification. Publishing requires a reviewed release on `main`
and explicit confirmation for each destination.

The scripts below are repository-maintainer tools and are not installed as wheel
commands. Run them from the repository root in an editable development
environment.

### End-to-end maintainer workflow for PyPI

Use this workflow when adding a public indicator or correcting an existing
calculation. It leads from the pre-change evidence through documentation,
reviewed baselines, the local release gate, and packaging for PyPI.
The detailed reference sections below explain each tool individually.

#### Which script is responsible for what?

| Tool | Purpose | Run for every indicator change? |
| --- | --- | --- |
| `tools/test_indicator.py` | Focused execution of one public indicator | Yes |
| `tools/test_all_indicators.py` | Registry, execution, and result-contract sweep | Yes |
| `tools/indicator_baselines.py compare` | Read-only exact comparison with reviewed calculations | Before and after |
| `tools/indicator_baselines.py generate/diff` | Creates and reviews a candidate baseline | Only for a new indicator or approved calculation change |
| `tools/validate_indicator_docstrings.py` | Checks the indicator documentation contract | Yes |
| `tools/validate_indicator_examples.py` | Executes documented example methods | Yes |
| `tools/fetchdocstrings.py` | Regenerates `documentation/indicators.md` and the README inventory | Yes for public indicators/docstrings |
| `tools/export_indicator_values.py` | Creates a local HTML values-and-parameters review report | Yes for new or corrected calculations |
| `tools/generate_type_stubs.py` | Auto-discovers the public registry and updates or checks packaged `.pyi` files | Update for a new/signature-changed indicator; checked automatically at release |
| `tools/benchmark_indicators.py` | Detects major runtime or memory regressions | Recommended before release |
| `download-data.py` | Deliberately refreshes the bundled OHLCV fixture | No; only when the fixture itself must change |
| `release-check.sh` | Complete local tests, baselines, docs, export, benchmark, portable wheel, and installed-CLI gate | Once the release checkout is ready |

#### Step 1: prepare the development checkout

```bash
python -m pip install -e '.[dev]'
git status --short
python tools/indicator_baselines.py compare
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
follow [the indicator development guide](documentation/indicator_development.md). Add its public exports to the category
`__init__.py` and `bamboo_ta/__init__.py`, include its module `test()` hook,
type hints, output naming, and complete docstring examples.

After the indicator is publicly registered, regenerate the PEP 561 typing
metadata:

```bash
python tools/generate_type_stubs.py
python tools/generate_type_stubs.py --check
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
python tools/test_indicator.py <indicator_name> 1d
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
python tools/indicator_baselines.py generate --review \
  --output /tmp/indicator_baselines.json.gz \
  --manifest-output /tmp/indicator_baseline_manifest.json
```

Review exactly one intended correction:

```bash
python tools/indicator_baselines.py diff \
  --candidate-baseline /tmp/indicator_baselines.json.gz \
  --candidate-manifest /tmp/indicator_baseline_manifest.json \
  --expect-changed <indicator_name>
```

For a new indicator, replace `--expect-changed` with `--expect-added`. Repeat
the option only when multiple changes are intentional. The diff must reject all
unlisted calculation, signature, schema, registry, and ATR-inventory drift.

Verify the candidate before promoting it:

```bash
python tools/indicator_baselines.py compare \
  --baseline /tmp/indicator_baselines.json.gz \
  --manifest /tmp/indicator_baseline_manifest.json
```

After reviewing the independent evidence and exact candidate diff, promote it:

```bash
cp /tmp/indicator_baselines.json.gz tests/baselines/indicator_baselines.json.gz
cp /tmp/indicator_baseline_manifest.json tests/baselines/indicator_baseline_manifest.json
python tools/indicator_baselines.py compare
shasum -a 256 tests/baselines/indicator_baselines.json.gz \
  tests/baselines/indicator_baseline_manifest.json
```

Record the before/after hashes and exact allowed indicator names in the issue or
pull request. Never promote a baseline simply to make a failing test pass.

#### Step 5: regenerate documentation and inspect calculated values

```bash
python tools/validate_indicator_docstrings.py
python tools/validate_indicator_examples.py
python tools/fetchdocstrings.py
python tools/generate_type_stubs.py --check
python tools/export_indicator_values.py
python tools/test_all_indicators.py 1d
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
3. Leave a new empty `Unreleased` section.
4. Review `RELEASE.md` and update release-specific status where necessary.
5. Commit the complete release contents and confirm `git status --short` is
   empty.

Run the complete local release gate from that exact clean commit:

```bash
./release-check.sh
git status --short
git rev-parse HEAD
```

The gate must pass and must not leave generated documentation or typing drift.
It checks the stubs without rewriting them, then confirms that the portable
wheel contains every generated `.pyi` file and `py.typed`. Record the commit
hash and build from that same commit.

#### Step 7: prepare the PyPI distributions

Run `python -m build` to create the source archive and portable wheel in
`dist/`. The wheel built by `./release-check.sh` is temporary.

Follow the [wheel build instructions](RELEASE.md#build-the-wheel-and-source-distribution)
to check both files, [test the upload on TestPyPI](RELEASE.md#publish-to-testpypi)
and [publish the same files to PyPI](RELEASE.md#publish-to-pypi).

### Verify authoritative indicator calculations

The reviewed baseline suite protects every public indicator against accidental
value or result-contract drift without standardizing intentional formulas:

```bash
python tools/indicator_baselines.py compare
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

- `python tools/indicator_baselines.py compare`, the explicit calculation-protection
  command;
- `tests/test_indicator_baselines.py`, which runs as part of
  `python -m pytest`; and
- `release-check.sh`, which runs both pytest and the explicit comparator as part
  of the maintained local release gate.

`tools/test_all_indicators.py` checks whether every indicator executes and satisfies
its result contract, but it does not compare all values with the saved corpus.
`tools/export_indicator_values.py` creates a visual before/after investigation report;
it neither reads nor updates the authoritative hashes.

#### Correct a wrong indicator or add a new one

A committed baseline records the last reviewed behavior; it is not proof that
the behavior is mathematically correct. Never regenerate it first when an
indicator appears wrong, because that would merely approve the suspected bug.

1. Record the current protection result and artifact hashes:

   ```bash
   python tools/indicator_baselines.py compare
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
   python tools/indicator_baselines.py generate --review \
     --output /tmp/indicator_baselines.json.gz \
     --manifest-output /tmp/indicator_baseline_manifest.json
   ```

6. Require an exact candidate diff. Use `--expect-changed` for a corrected
   existing indicator, or `--expect-added` for a newly registered indicator;
   repeat either option when intentionally handling more than one:

   ```bash
   # Existing indicator with an intentional calculation correction
   python tools/indicator_baselines.py diff \
     --candidate-baseline /tmp/indicator_baselines.json.gz \
     --candidate-manifest /tmp/indicator_baseline_manifest.json \
     --expect-changed relative_strength_index

   # Newly added indicator
   python tools/indicator_baselines.py diff \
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
   python tools/indicator_baselines.py compare \
     --baseline /tmp/indicator_baselines.json.gz \
     --manifest /tmp/indicator_baseline_manifest.json
   python -m pytest -q
   python tools/test_all_indicators.py 1d
   python tools/validate_indicator_docstrings.py
   python tools/validate_indicator_examples.py
   python tools/export_indicator_values.py
   ```

   Use the HTML export to inspect the corrected values and parameters, but use
   the independent regression test and candidate comparator as the acceptance
   evidence.

8. Only after review, explicitly promote the candidate and rerun the normal
   protection:

   ```bash
   cp /tmp/indicator_baselines.json.gz tests/baselines/indicator_baselines.json.gz
   cp /tmp/indicator_baseline_manifest.json tests/baselines/indicator_baseline_manifest.json
   python tools/indicator_baselines.py compare
   shasum -a 256 tests/baselines/indicator_baselines.json.gz \
     tests/baselines/indicator_baseline_manifest.json
   git diff --check
   ```

Document the source, focused expected values, exact diff, before/after hashes,
and verification commands in the issue or pull request. Mention an intentional
formula correction in `CHANGELOG.md`, because downstream stored values and
signals may change.

### Measure runtime and memory

See the [202612 optimization project](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/optimization-202612/README.md)
for the seven-indicator benchmark and parity checks.

Run the quick structural benchmark after calculation correctness passes:

```bash
python tools/benchmark_indicators.py run \
  --profile quick \
  --artifact-kind checkout \
  --output /tmp/bamboo-ta-quick.json
```

The full profile measures representative direct, accessor, sequential pipeline,
and multiprocessing paths at 1,500, 100,000, and 1,000,000 rows. Reports record
machine, interpreter, dependency, package location, runtime, and peak resident
memory metadata. Compare only like-for-like environments. See the installed
wheel instructions and regression thresholds in
[benchmarks/README.md](benchmarks/README.md).

### Download or refresh OHLCV fixture data

`download-data.py` downloads Binance spot candles through CCXT and writes the
compact format expected by Bamboo-TA. CCXT is optional and must be installed
separately:

```bash
python -m pip install -e '.[data]'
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
is `bamboo_ta/data/BTC_USDT-1d.json`. See [the data download notes](bamboo_ta/data/DOWNLOAD-FT-DATA.md).

Because this command accesses Binance, it requires network access. A successful
`--dry-run` does not write any file.

### Generate the combined indicator documentation

Indicator docstrings are the source of truth for the generated reference at
`documentation/indicators.md`. `tools/fetchdocstrings.py` imports each primary
indicator module, extracts the function or module docstring, writes the combined
Markdown reference, and refreshes this README's generated category inventory:

```bash
python tools/fetchdocstrings.py
```

Both generated files are committed. Validate docstrings and executable examples
before regenerating them:

```bash
python tools/validate_indicator_docstrings.py
python tools/validate_indicator_examples.py
python tools/fetchdocstrings.py
```

Then inspect the changes. To confirm a clean checkout has no generated drift:

```bash
python tools/fetchdocstrings.py
git diff --exit-code -- documentation/indicators.md README.md
```

The regression suite also reruns the generator and checks that it reproduces the
committed files.

### Create the indicator-values overview

The example validator and HTML exporter execute Python from indicator docstrings
with your local permissions. Run them only from a checkout you trust.

`tools/export_indicator_values.py` creates a human-readable HTML calculation overview
from the bundled fixture. It discovers the authoritative public registry, reads
each indicator's `Examples:` section, executes every complete and independently
numbered method, and captures all returned Series, DataFrames, arrays, tuple
parts, and stdout:

```bash
python tools/export_indicator_values.py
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
python tools/validate_indicator_docstrings.py
python tools/validate_indicator_examples.py
python tools/fetchdocstrings.py
python tools/export_indicator_values.py
python tools/indicator_baselines.py compare
python tools/benchmark_indicators.py run --profile quick --output /tmp/bamboo-ta-quick.json
python -m pytest -q
python tools/test_all_indicators.py 1d
git diff --check
```

Review fixture, generated Markdown/README, and HTML-report changes before
committing. Timestamped HTML reports are local review artifacts unless a release
process explicitly asks for one to be retained.

---

## Contributing

1. `python -m pip install -e '.[dev]'`
2. Implement the indicator under the appropriate category using the Series-first contract from [the indicator development guide](documentation/indicator_development.md).
3. Register it in the category `__all__` plus the top-level `bamboo_ta/__init__.py`.
4. Update focused regression tests under `tests/` and, if applicable, fixtures/baselines.
5. Document behavioural changes in the indicator docstring and the README if it affects usage.
6. Run the validators and `tools/fetchdocstrings.py`, then inspect the generated changes.

Please run the commands listed in the testing section before opening a PR.

---

## Disclaimer

Indicator results depend on the input data, settings and available history.
Review the [validation levels](documentation/validation_levels.md) and check
your strategy on closed candles before relying on its signals. No guarantee
of accuracy or trading performance is provided.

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
