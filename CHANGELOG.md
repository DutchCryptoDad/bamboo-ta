# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

## [202701] - 2027-01-01

### 🎉 Bamboo TA breaks the 1,000 mark!

**1,001 functions. One offline browser.** In December, Bamboo TA shipped
267 entries in its indicator registry. This January, that number jumps to
**869**, including aliases and utilities. Add **132 new research tools**
and you can go from spotting a signal to auditing a backtest in one library.

Try it on your own candles. Run `bta-start-here`, search for RSI, change
the lookback and compare the results side by side. Export the example as
Python and take it straight into your notebook.

### Calculation and validation notes

Keep future trade outcomes out of features. Existing parameter names and
the reviewed numerical baselines are preserved. Engine checks cover specific
settings and datasets. They do not establish TradingView parity for every
function or certify a strategy for live use.

- Make both mean and median block bootstrap intervals type-check with NumPy 2.6.
- Clarify fixed Pine switch selection and distinguish Squeeze Momentum
  startup diagnostics from raw engine results.
- Normalize Python formatting and remove redundant operations.

### Added since 202612

- Use the exact PyPI version for new GitHub tags, starting with `202701`.
- Add a maintainer release menu with isolated checks, archive privacy
  inspection, TestPyPI verification and separate production and GitHub approvals.

- Indicator Browser 2.0 brings offline live search, settings, runnable examples,
  favorites, local candle imports, comparisons, timing checks and exports to
  the installed browser commands. No additional runtime packages are required.

- Add 100 numerical Pine profiles and 180 analytical functions across 15 families.
  The indicator registry now exposes 869 names. Cross-asset studies require
  explicitly aligned secondary inputs.
- Add 132 offline research tools. Use `bta.research`, `df.bta.research(...)`
  or `bta.research.run_many(...)` for heterogeneous results. The browser
  and smoke tests now cover 1,001 public functions across both APIs.

- Add 100 closed-candle functions in Expansion 008 across six categories.
  The public registry reaches 589 functions. The new studies expose 296
  columns including 104 discrete outputs. Pivot events use confirmation
  time. Targets and statistical scores do not simulate order execution.

- Add 33 closed-candle calculations in Expansion 007 across six categories.
  The 132 columns include 53 discrete outputs. The registry now exposes
  489 functions. Exclude 32 reviewed scripts from discovery and conversion.

- Add 35 indicators across six categories in Expansion 006, including cycle
  analysis, OHLC volatility estimators, momentum filters and candle signals.
  The 124 output columns include 44 discrete series. All 456 public functions
  are available in the catalog. Existing signatures and results are unchanged.

- Standardize help and executable examples across 421 public names. Include
  aliases and shared modules in the browser and generated reference. Forward
  explicit column names to frame utilities in the accessor and pipeline.

- Add [40 closed-bar calculations](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-005/README.md)
  including 182 outputs and 57 signals. The registry now contains 421 public
  functions. Native TradingView validation is pending.

- Add [31 closed-bar calculations](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-004/README.md)
  with 108 outputs across candles, momentum, trend, volatility and volume.
  The registry reached 381 public functions. Native TradingView checks
  remain pending.

- Add [52 Pine calculations](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-003/README.md)
  across six categories, with independent formulas and six native validation
  studies. The public registry reached 350 functions. TradingView review
  is pending.

- Correct Gap Size signals at the inclusive threshold using nine-decimal
  comparisons. The raw gap stays unchanged. Recalculate cached signals near
  the threshold. See the [DOGEBTC review](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/automated-tradingview-v4-validation/README.md#supplemental-dogebtc-daily-review).

- Correct the initial EMA of Time Series Lag Reduction Filter, Katsanos
  Congestion Index, Larry Williams Proxy Index and Dahl Oscillator in
  Expansion 002. They now seed from a complete mean. Recalculate cached
  values and signals for these four ports. See the [native comparison](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/automated-tradingview-v4-validation/README.md#ema-review).

- Add [25 Pine studies](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-002/README.md)
  with 54 candle-aligned outputs, local formula checks, PyneCore validation,
  category exports, browser help and pipeline support.

- Add ATR Percentile Rank, Chandelier Exit, Cumulative Volume Delta,
  Bollinger Bands %B with width, and Schwager Volatility Ratio.
  See [Expansion 001](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion-001/README.md)
  for output scales, timing and independent validation.

- Add the development-only [automated Pine validation pilot](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/automated-pine-script-validation/README.md)
  with offline engine comparisons, catalog matching and timing reports.

- Add LazyBear Squeeze Momentum with independent BB and KC multipliers,
  regression momentum and three channel states. The existing TTM Squeeze
  functions retain their calculations. [Validation and examples](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-script-indicator-expansion/popular-tradingview-indicators/README.md).

- Add regression, mathematical and external [validation profiles](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-validation-framework/README.md#validation-profiles).
  Only external numeric comparisons allow a relative tolerance.

- Add optional Wilder ATR and RSI, chart Supertrend, window-local Bollinger
  deviation and two SMI MFI modes. Preserve all existing calculation defaults.
  See the [chart compatibility review](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-validation-framework/README.md#chart-compatibility-review)
  for parameters, independent diagnostics and unresolved export differences.

## [202612] - 2026-12-26

This release follows the calendar version `202611` on PyPI.
It adds explicit closed-candle calculations, improves indicator
performance and preserves existing parameter names. Review the
[migration guide](documentation/migration_202612.md) before upgrading.
Rebuild feature caches and check strategy version guards.

See the [historical comparison](documentation/historical_compatibility.md)
before reusing 1.3.4 signals. Strategies using VIDYA pivots or Double MACD X
fractals can produce different trades.

### Indexes, compatibility and performance

- Preserved labels in stop-loss and min/max calculations and supported
  repeated labels in Thermometer, TOS and Ichimoku.
- Normalized nullable Float64 candle inputs and added tests for historical
  1.3.4 defaults and non-default parameters.
- Reused harmonic basis terms and evaluated only the current fitted point
  for each safe Adaptive Harmonic Forecast window. All horizons remain available.
- Updated NumPy array typing for the supported dependency floors.

### Indicator API consistency and backtest safety

- Added [202612 migration guidance](documentation/migration_202612.md).
  Optimizers can use `parameter_aliases()` to avoid duplicate search dimensions.
  A null alias is ignored, matching values are accepted and conflicts raise.
  This applies to the 23 length aliases and the Bollinger Bands accessor.

- Added [explicit calculation modes](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-api-consistency/README.md),
  23 length aliases and uniform candle output options. Omitted policies
  preserve legacy results. Backtest mode rejects future shifts and backward
  fills, dates pivots at confirmation and evaluates retrospective fits at
  each candle close.

### Accessor and pipeline

- RSI now honors positive integer drift across direct, accessor and pipeline
  calls. The default stays at one bar. Larger lags add a D suffix to the name.
- Appending to an existing column now raises by default. Deliberate
  replacement requires overwrite=True and excludes existing OHLCV columns.
- Sequential and parallel pipelines resolve dependent columns, support
  aliases and retain repeated raw results by occurrence. Ambiguous result
  lookups raise. Worker inputs are limited to bound arguments.
- Corrected package examples and added executable README and accessor checks.

### Performance

- Reduced per-candle pandas indexing and repeated window calculations
  across the library. Reused regression matrices, bounded temporary arrays
  and preserved the original rounding order for weighted averages.
  See the [65-candidate review](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/optimization-202612/README.md).

- Optimized Linear Regression Candles, Geometric Mean, Log Geometric Mean
  and Pivot Point Supertrend. Added the `optimization-2` benchmark profile
  and optional exact output checks to `indicator_baselines.py compare`.

- Optimized SMI MFI, TD Sequential, Ehlers Fisher Stochastic Center of Gravity,
  Root Derivation Loop, Nadaraya Watson Smoothers, VWAP Divergence and
  Polynomial Regression Clustering. Added an `optimization` benchmark profile
  and regression tests for the 202612 project.

### Fixed

- Ichimoku projects kijun - 1 spans on the candle cadence, supports an
  explicit `freq` for irregular timestamps and applies fill options consistently.
- Double MACD X confirms fractals through the last candle and honors odd
  window widths of at least three. Volumatic VIDYA now uses closing prices
  for low pivots and selects the last equal extremum. Recheck strategies
  that used earlier flags. Chart pivots still require confirmation.
- Nadaraya-Watson suppresses roundoff trends and premature fixed-divisor
  signals. See the [historical availability review](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-correctness/lookahead-audit.md)
  for timing guidance on all eight indicators.

- Preserve timestamps, duplicate labels and row order in Pump Dump Protection
  and Populate LELEDC Major Minor. LELEDC now requires a full prior window
  before emitting an extreme on short histories. See the
  [index checks](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-correctness/index-compatibility.md).

- Fit polynomials directly by least squares in `polynomial_regression_clustering`
  to reduce rounding errors in narrow clusters. Historical fits and projections
  may differ slightly. The absolute comparison tolerance remains `1e-9`.
- Display pandas Series and DataFrame annotations as `pd.Series` and
  `pd.DataFrame` in HTML reports.

## [1.3.4] - 2026-08-16

### Fixed

- Corrected the manylinux repaired-wheel lookup so CPython interpreter/ABI tags
  are not duplicated during installed-artifact validation.
- Preserved Python string literals through the nested host, Docker, and Python
  command layers in the compiled-module smoke test.
- Made manylinux installed-wheel validation use binary runtime dependency floors
  and a compatible CPython 3.14 runtime image, preventing unsupported NumPy,
  pandas, or SciPy source builds inside the portable build image.

## [1.3.3] - 2026-08-15

### Fixed

- Made pandas mutation sites safe under mandatory Copy-on-Write and compiled
  Cython reference-count behavior without changing reviewed indicator values.
- Preserved boolean dtype for GK prepare transitions, removing pandas object
  downcasting and Python bitwise-bool deprecations.
- Made rolling kurtosis use a deterministic unbiased Fisher estimator matching
  SciPy across pandas 2 and pandas 3; this intentionally updates its reviewed
  baseline values where pandas' online kernels differed numerically.
- Made BTC cycle timestamp handling explicit across pandas and NumPy versions,
  including timezone-aware datetime indexes and timedelta units.

### Changed

- Promoted all compatibility warnings to errors in source and installed-wheel
  gates, removed the pandas warning allowlist, and documented the pandas 2/3
  source plus Linux/macOS compiled-artifact matrix.

## [1.3.1] - 2026-08-14

### Added

- Added registry-driven PEP 561 stub generation for all public indicators,
  dynamic DataFrame-accessor methods, and `IndicatorPipeline`, including a
  read-only drift check and packaged `py.typed` marker for source and compiled
  wheels.
- Added release and native-wheel checks that reject missing or stale typing
  metadata, plus a documented new-indicator-to-wheel stub workflow.

## [1.3.0] - 2026-08-14

### Added

- Added explicit Linux and macOS wheel-host prerequisite installers with
  read-only checks, dry runs, confirmation before administrator changes, and
  platform-specific verification. The macOS helper validates Apple's signature
  chain, notarization, and the exact reviewed PSF or legacy Python release
  manager team ID; the Linux helper provisions Docker and host utilities while
  relying on the manylinux image for the Python matrix.
- Added a single end-to-end README workflow covering new indicators, formula
  corrections, exact candidate-baseline review, generated documentation,
  release preparation, native Linux/macOS wheel builds, artifact verification,
  distribution, and tagging.
- Added `release-check.sh`, a single local gate for calculation baselines,
  tests, documentation/examples, indicator exports, benchmarks, wheel
  inspection, and installed-artifact smoke tests.

### Removed

- Removed the Gitea Actions workflow and dedicated-runner requirement; local
  release verification avoids disproportionate CI infrastructure for this
  private single-maintainer library.

### Fixed

- Corrected macOS prerequisite verification for the official Python 3.10.11
  installer, which legitimately uses release manager Ned Deily's Apple
  Developer ID, while retaining exact signer-team validation for all pinned
  Python.org packages.

## [1.2.2] - 2026-08-14

### Added

- Added an authoritative, versioned calculation corpus for all 267 public
  indicators, including deterministic full-value comparisons, declared
  parameters and input bindings, provenance, output contracts, explicit
  accessor/pipeline coverage, and protected ATR/TR variant identities.
- Added a least-privilege Gitea Actions safety gate covering CPython 3.10-3.14,
  minimum/latest dependencies, calculation baselines, validators, exports,
  benchmarks, wheel inspection, and installed-wheel CLI smoke tests.
- Added Hypothesis property tests for every public indicator contract plus
  representative constant-price, missing-data, zero-volume, index-alignment,
  and parameter-validation edge cases.
- Added reproducible per-indicator/API runtime and peak-memory benchmarks for
  direct, accessor, sequential pipeline, and multiprocessing execution.
- Added `GITEA.md` with Gitea Actions, dedicated runner, label, security,
  branch-protection, and troubleshooting instructions.
- Added a read-only baseline candidate diff gate with exact allow-lists for
  intentionally corrected and newly added indicators, plus a documented safe
  correction and baseline-promotion workflow.

### Changed

- Expanded the development dependency set with Hypothesis and psutil and made
  library-owned deprecation and future warnings fail the test suite.
- Updated release and contributor guidance for calculation baselines,
  property-based testing, benchmarks, and the Gitea safety gate.
- Replaced deprecated lowercase pandas Timedelta day units in Ichimoku date
  generation with their equivalent canonical spelling; protected indicator
  values, NaN placement, indexes, names, columns, and ATR variants are
  unchanged.

### Removed

- Removed the obsolete standalone Python 3.13 recovery note; the maintained
  Python 3.10-3.14 dependency and environment guidance now lives in the release
  runbook and CI constraints.

## [1.2.1] - 2026-08-14

### Added

- Added `MACOS-DISTRIBUTION.md` with the complete native Apple Silicon and
  Intel build, packaging, validation, and troubleshooting procedure.

### Changed

- Aligned the Linux and cross-platform wheel documentation with the maintained
  CPython 3.10-3.14 build scripts and linked the platform-specific guides from
  the README and release runbook.

### Removed

- Removed previously committed Linux wheel ZIP bundles from the source tree.
  Generated wheel, package, and build outputs are now explicitly kept out of
  version control.

## [1.2.0] - 2026-08-14

### Added

- Added the reusable `IndicatorPipeline` feature builder with automatic public
  indicator discovery, signature-based DataFrame binding, immediate
  configuration validation, strict or collected errors, exact raw-result
  access, multiprocessing parity, and a backward-compatible `Strategy` alias.
- Added `MACOS-CREATE-WHEELS.sh`, a native macOS cibuildwheel wrapper that
  builds CPython 3.10-3.14 Cython wheels, supports Apple Silicon and Intel
  targets, smoke-tests artifacts, audits packaged Python sources, and creates
  distribution ZIPs.
- Added `download-data.py`, a paginated Binance OHLCV fixture downloader with
  closed-candle defaults, dry-run support, validation, and atomic replacement.
- Added deterministic docstring validation and generation tooling for
  `documentation/indicators.md` and the README indicator inventory, including
  regression coverage for generated-file drift.
- Added `export_indicator_values.py`, which executes documented indicator
  examples against bundled data and writes a timestamped local HTML overview.
- Added package-owned single- and all-indicator CLI entry points, plus an
  authoritative public-indicator registry and stricter result-contract checks.
- Added explicit Python 3.14 dependency support, centralized runtime
  dependency floors, and maintained pure-Python and opt-in compiled-wheel
  procedures.
- Added an inventory and regression coverage protecting intentional ATR/TR
  formula variants inherited from source indicators such as TradingView Pine
  implementations.
- Added coverage for DataFrame accessor integration, preservation of caller
  indexes, and aligned inputs to multi-Series indicators.

### Changed

- Shared DataFrame input binding between the accessor and indicator pipeline,
  removing their duplicated hardcoded indicator routing without changing
  direct indicator calculations.
- Standardized indicator docstrings and regenerated the complete indicator
  reference from source. The README now documents the maintained data,
  docstring, and indicator-value workflows.
- Centralized runtime requirements in `requirements-runtime.txt` and separated
  optional data-download and development dependencies.
- Made the root test scripts delegate to package-owned runners with strict
  registry, calculation, naming, and result-contract failure handling.
- Consolidated wheel guidance into the maintained release documents and made
  the manual state of multi-platform releases explicit.
- Reduced bundled market data to the maintained `BTC_USDT-1d.json` fixture.
- Reworked the pandas DataFrame accessor to bind indicators from their
  signatures, increasing valid accessor coverage and correcting column
  selection without changing direct-function results.
- Replaced mutation-prone RSI gain/loss assignments with Copy-on-Write-safe
  clipping.

### Fixed

- Made the indicator-values exporter capture cached accessor and equivalent
  alias calls correctly, eliminating misleading "method did not invoke"
  failures, and added each declared function signature below its indicator
  header.
- Made the interactive indicator browser auto-discover every public function
  from the package registry, including multiple indicators defined in one
  module, and made direct repository execution resolve the local package.
- Recognized compiled Cython functions in the installed public-indicator
  registry and alignment wrapper so packaged CLI commands work from compiled
  wheels as well as source installations.
- Corrected Positive and Negative Volume Index calculations to conventional
  recursive, 1000-based compounding with aligned pandas indexes.
- Corrected the DataFrame accessor call for `vwap_divergence`; the former
  positional binding could silently return values for the wrong inputs.
- Preserved RangeIndex, DatetimeIndex, and custom caller indexes across 18
  affected time-series indicators.
- Multi-Series indicators now reject mismatched indexes instead of silently
  accepting pandas alignment that can change calculated values.
- Kept MACD-V output numeric by using NumPy missing values rather than
  `pd.NA` in numeric calculations.
- Restored the canonical SMI-MFI module/export, corrected the HalfTrend return
  annotation, and repaired module-level smoke-test hooks.

### Breaking changes

- Positive and Negative Volume Index values intentionally change because their
  former additive, zero-based implementation was mathematically incorrect.
  Consumers with stored PVI/NVI baselines should regenerate them.
- Code that relied on silently aligning differently indexed multi-Series
  inputs now receives a validation error and must align the inputs explicitly.
- DataFrame-accessor callers that relied on the former incorrect
  `vwap_divergence` binding will receive corrected values and should refresh
  saved baselines.

### Removed

- Removed the obsolete WordPress publishing script, guide, and tests. CMS
  publishing is no longer part of the project; docstring-based Markdown
  generation remains supported.
- Removed obsolete repository helpers and generated category files, including
  the duplicate SMI-MFI backup module, retired workflow helpers, and the stale
  root wheel-workflow file.

### Release readiness

- The complete pytest and public-indicator suites pass on the current branch.
- The indicator-values exporter completes all 908 documented methods without
  failures and includes each indicator's declared signature in its report.

## [1.0.0] - 2026-03-24

### Added

- Complete documentation for all indicators
- Complete documentation for all candles
- Complete documentation for all cycles
- Complete documentation for all momentum
- Complete documentation for all performance
- Complete documentation for all trend
- Complete documentation for all utility
- Complete documentation for all volume
- Complete documentation for all volatility

## [0.9.16] - 2026-03-15

### Added

- Impulse Trend Levels
- **15 New Indicators (Pandas-TA-Classic Port)**:
  - Ichimoku Cloud (`ichimoku_cloud`)
  - Gann HiLo Activator (`gann_hilo_activator`)
  - Rainbow Moving Average (`rainbow_moving_average`)
  - Ehlers Super Smoother Filter (`super_smoother_filter`)
  - Symmetric Weighted Moving Average (`symmetric_weighted_moving_average`)
  - Price Transforms (`hl2`, `hlc3`, `ohlc4`, `weighted_close_price`, `midpoint`, `midprice`)
  - Volume Flow Indicator (`volume_flow_indicator`)
  - Doji Pattern (`doji_pattern`)
  - Inside Bar Pattern (`inside_bar_pattern`)
  - Z-Score Candles (`zscore_candles`)
  - Detrended Synthetic Price (`detrended_synthetic_price`)
  - Laguerre RSI (`laguerre_rsi`)
  - Projection Oscillator (`projection_oscillator`)
  - TRIX Histogram (`trix_histogram`)
  - Squeeze Momentum PRO (`ttm_squeeze_pro`)
  - Volume Weighted MACD (`volume_weighted_macd`)

### Fixed

- **Pandas 3.0 Compatibility**: Removed all deprecated `inplace=True` operations and chained assignment patterns to prevent FutureWarnings and ensure compatibility with pandas 3.0 Copy-on-Write behavior
  - Updated `bamboo_ta/utils.py` - `apply_offset_and_fill()` function now uses proper assignment patterns with `.ffill()` and `.bfill()` instead of deprecated `fillna(method=...)` 
  - Updated indicators: `center_of_gravity`, `chande_forecast_oscillator`, `commodity_channel_index`, `relative_strength_index`, `coppock_curve`, `williams_r`
  - Updated candles: `dynamic_exhaustion_bars`
  - All indicators now use `result = result.fillna(value)` pattern instead of `result.fillna(value, inplace=True)`
  - No behavior changes, indicators produce identical results with modern pandas API

## [0.9.15] - 2026-03-02

### Added

- Helper scripts: 
  - bta-start-here / start-here
  - bta-test-indicators relative_strength_index 1d
  - bta-test-all-indicators

## [0.9.14] - 2026-02-25

### Added

- Price volume stochastic divergence
- Adaptive supertrend
- Chaos Weighted RSI
- Adaptive Harmonic Forecast
- BTC Macro Bull & Bear Cycles
- Dynamic Extreme Channels & Reversals
- Evasive SuperTrend
- Extreme HMA ATR Bands
- GK Trend Ribbon SWING + PREPARE HUD
- Z-Score Predictive Zones
- Volatility Contraction Score
- Swing Flow Indicator
- Support & Resistance Zones Strength Classifier
- SuperTrend Recovery
- Smart Pivot Trend
- Smart Money Volume Index
- Root Deviation Loop
- Regression Slope Oscillator
- Neural Probability Channel
- Impulse Trend Levels

## [0.9.13] – 2026-02-12

### Added

- FRAMA Channel indicator
- Godmode indicator
- Halftrend indicator

## [0.9.12] – 2025-11-18

### Added

- Updated the Moving Average Shift Indicator [ChartPrime].
- Added the Percentile Mean Reversion Indicator

## [0.9.11] – 2025-11-18

### Added

- Wilders Moving Average (RMA).

## [0.9.10] – 2025-11-16

### Added

- Initial commercial release of bamboo_ta.
- Added `__info__()` environment/debug info utility.
- Madrid Ribbon

### Changed

- Complete refactoring of calling the indicators and returning values. Now only necessary information is passed instead of providing the complete dataframe. And only indicator columns are returned back

### Fixed

- All documentation

### Removed

- Unnecessary stuff and scripts (too much to mention)
