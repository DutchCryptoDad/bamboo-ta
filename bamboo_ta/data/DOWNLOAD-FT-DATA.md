## Downloading Binance data for Bamboo-TA

## Preferred direct download

Install CCXT once:

```bash
python -m pip install -e '.[data]'
```

Preview and validate the latest 1,500 completed BTC/USDT daily candles without
changing the fixture:

```bash
python download-data.py --dry-run
```

Then update `bamboo_ta/data/BTC_USDT-1d.json`:

```bash
python download-data.py
```

The script paginates Binance responses, excludes the current incomplete candle,
validates the result, and atomically writes the same compact OHLCV JSON format as
the existing fixture. Run `python download-data.py --help` for symbol, timeframe,
limit, output, and open-candle options.

Use exchange timeframes such as `1d` for the downloader. Use pandas
frequency aliases such as `D`, `h` and `min` when constructing date indexes.
Review timestamps, duplicates, gaps and missing values before replacing
the bundled sample. Historical comparisons must use identical input files.
