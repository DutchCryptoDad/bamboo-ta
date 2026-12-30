# Bamboo TA — Indicator Browser 2.0

## A–C · Start, discover and search

Follow the [installation and quick start instructions](../README.md#installation) first.
The 202701 candidate exposes 869 indicators and 132 research tools. The
browser builds its index from the installed package and works offline.
From the checkout run `python -m bamboo_ta.start_here`. Once the candidate
has been installed in your active environment, `bta-start-here` and
`start-here` open the same browser. Check `bta-start-here --version`
before using these commands with an older installation.

```bash
bta-start-here --list
bta-start-here --search "rel str"
bta-start-here --search rsi --category momentum
bta-start-here --tags
bta-start-here --tag breakout
bta-start-here --info rsi
```

Press `/` and type part of a name, abbreviation or purpose. Suggestions
update after each character. Press Enter to finish typing. Try `rsi`,
`moving average` or `volatility`. Tags describe likely uses based on the
catalog text. A fuzzy search suggestion never authorizes execution.
Use the exact displayed category.function key when names are ambiguous.

## D–F · Navigate, inspect and adjust

A wide terminal shows categories, results and a live preview. Use arrow
keys, Tab or a mouse in compatible terminals. Enlarge small windows for
more detail. Python builds without curses offer a line prompt accepting
the same CLI options. All CLI operations work without a screen library.

| Key | Action |
| --- | --- |
| `?`, `l` | Show shortcuts or switch theme |
| `n`, `a` | Next category or filter by tag |
| `d`, `p`, `i` | Read documentation, edit settings or bind input columns |
| `t`, `v`, `b`, `u` | Calculate, chart, benchmark or check history |
| `o`, `x` | Select data or reset settings |
| `c`, `y`, `s`, `e` | Generate code, copy or save source, export results in the corresponding view |
| `f`, `*`, `g` | Toggle favorite, view favorites or manage a group |
| `h`, `r` | Search history or recent functions |
| Space, `m` | Mark a configuration or compare selections |
| Esc, `q` | Back or quit |

Use `bta-start-here --params rsi` to inspect defaults and aliases.
In the parameter editor choose a Boolean or type a value. Reset an
override with an empty value. The CLI accepts repeated `--set` options
with JSON values or plain text. Conflicting alias values are rejected.

## G–I · Calculate, chart and generate code

```bash
bta-start-here --run rsi --set length=7 --chart --rows 12 --digits 4
bta-start-here --run research.expected_shortfall
bta-start-here --example rsi --route direct --save example.py
python example.py
bta-start-here --example rsi --route accessor
bta-start-here --example rsi --route pipeline
bta-start-here --example rsi --route freqtrade
```

Display precision does not round the calculation. The results view shows
up to 50 recent rows. Export the entire table for detailed inspection.
The demo uses bundled daily BTC/USDT candles and may supply synthetic
auxiliary inputs. Research demos use synthetic inputs. Read the generated
example before sharing it, since it can include a local filename.

Direct examples cover every public function. Accessor and pipeline
routes use the corresponding supported API, including research batch
execution. For nonstandard inputs use the direct route when prompted.
Freqtrade generates a method for compatible candle series. Review the
timing, column names and warm-up before integrating it into a strategy.
`--copy` requires a supported local clipboard command. Saving to a file
works independently.

## J–L · Organize, compare and measure

```bash
bta-start-here --favorite rsi --group Momentum
bta-start-here --favorites --group Momentum
bta-start-here --recent
bta-start-here --history
bta-start-here --compare rsi rsi --set 1.length=7 --set 2.length=21
bta-start-here --benchmark rsi --repeat 5
```

Mark the first configuration with Space, change settings or select another
function, mark it and press `m`. In scripts use `--output 1=column` to
select a specific result column. Correlation uses shared valid rows.
Agreement applies to discrete signals only. Neither measures profitability.
Benchmark timing and traced allocation peaks depend on the machine and
input. Traced Python allocations do not measure total process memory.

## M–O · Import, resample and check timing

```bash
bta-start-here --run rsi --data custom-volume.csv --map volume=qty
bta-start-here --run rsi --data candles.json --timeframe 4h
bta-start-here --run rsi --data candles.csv --bind close=high
bta-start-here --run rsi --timeframe 1w
bta-start-here --check rsi
```

Use chronological, unique timestamps with open, high, low, close and
volume. CSV (including TradingView), JSON and Freqtrade candle arrays
are supported. Parquet and Feather require an appropriate reader already
installed. Map unusual headers explicitly. Bind extra inputs to real
columns when required. For panels use comma-separated column names.

Use lower-case `m` for minutes. Aggregation requires a multiple of the
source interval. Weeks begin on Monday UTC. Incomplete groups are dropped
and extra columns take the last value. Supply intraday data for intraday
results. Check for gaps and exclude any still-open candle yourself.

Review the displayed timing warnings. The history probe recomputes three
prefixes to detect changes after appending candles. A match is limited to
that sample. It cannot confer V0–V5 evidence or guarantee causal execution
on other inputs. See [validation levels](validation_levels.md).

## P–R · Export, customize and protect local history

```bash
bta-start-here --run rsi --export rsi.csv
bta-start-here --search volatility --export catalog.json
bta-start-here --compare rsi rsi --set 2.length=21 --export comparison.html
bta-start-here --theme light --key search=: --list
bta-start-here --clear-history
```

Use a new filename for each export. Preferences, favorite groups,
recent names and searches live in `~/.bamboo-ta/browser.json`. Set
`BAMBOO_TA_HOME` to relocate this directory or `BAMBOO_TA_NO_HISTORY=1`
to suppress history recording. Avoid entering sensitive information in
searches. Key overrides must use distinct printable characters.

## Browser and baseline examples

The shared sample builder in `bamboo_ta/_example_inputs.py` supplies
`atr` and `atr_14` for demonstrations that need precomputed inputs. It uses
a 14-bar arithmetic mean of the absolute high-low range, fills missing
values with the expanding mean of that series and fills the remainder
with zero. This fixture ignores previous-close gaps. Use the actual ATR
variant required by your strategy when supplying your own data.

## S–T · Verify changes and installation

Run `python -m pytest -q tests/test_browser.py` for catalog, generated code,
terminal and CLI contracts. Follow the [baseline workflow](indicator_baselines.md)
for changes affecting calculations. The [release checks](../RELEASE.md)
exercise the installed entry points and a saved Python example outside
the checkout. Keep generated files and user preferences outside Git.
