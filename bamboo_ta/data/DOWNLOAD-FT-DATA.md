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

## Legacy Freqtrade procedure

## Downloading / Updating data

Using Freqtrade to download data to a specific /opt/user_data directory and using a specific json with configuration:

```
opt/freqtrade/.venv/bin/python /opt/freqtrade/.venv/bin/freqtrade download-data -c /opt/user_data/spot2026_config.json --datadir /opt/user_data/data/binance --timerange 20130101- --timeframes 5m 15m 30m 1h 4h 8h 12h 1d -v
```

## Converting the data

Data is downloaded in feather format by default. Feather format can be read by jupyter notebook and pandas.
However many notebooks already use json so this is a preferred format to update regularly.

Command to download feather to json in Freqtrade:

```
/opt/freqtrade/.venv/bin/python /opt/freqtrade/.venv/bin/freqtrade convert-data -c /opt/user_data/spot2026_config.json --datadir /opt/user_data/data/binance -p BTC/USDT ETH/USDT SOL/USDT --format-from feather --format-to json
```
