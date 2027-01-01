"""Local-only data loading. Timestamps denote candle opens in UTC."""

from __future__ import annotations
from functools import lru_cache
import json
from pathlib import Path
import re
import numpy as np
import pandas as pd

FIELDS = ["open", "high", "low", "close", "volume"]
FIXTURE = Path(__file__).resolve().parents[1] / "data" / "BTC_USDT-1d.json"


def _read(path: Path):
    if not path.is_file():
        raise ValueError(f"Local file not found: {path}")
    ext = path.suffix.lower()
    if ext == ".csv":
        return pd.read_csv(path, encoding="utf-8-sig")
    if ext in (".parquet", ".feather"):
        try:
            return pd.read_parquet(path) if ext == ".parquet" else pd.read_feather(path)
        except ImportError as exc:
            raise ValueError(
                f"{ext} requires an installed pandas reader. CSV and JSON need no extras."
            ) from exc
    if ext in (".json", ".jsonl"):
        if ext == ".jsonl":
            return pd.read_json(path, lines=True)
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(raw, list) and raw and isinstance(raw[0], list):
            return pd.DataFrame(raw, columns=["time", *FIELDS])
        return pd.DataFrame(raw)
    raise ValueError("Expected CSV, JSON, JSONL, Feather or Parquet")


def duration(text):
    if not re.fullmatch(r"[1-9]\d*(?:s|m|h|d|w)", text):
        raise ValueError("Use a fixed timeframe such as 15m, 4h or 1d")
    return pd.Timedelta(
        int(text[:-1]), unit={"s": "s", "m": "min", "h": "h", "d": "D", "w": "W"}[text[-1]]
    )


@lru_cache(maxsize=1)
def _demo():
    return _load(FIXTURE, None, None)


def load(path=None, timeframe=None, *, columns=None):
    """Read fresh user files, or copy the immutable daily sample on each call."""
    if not path and not timeframe and not columns:
        return _demo().copy(deep=True)
    return _load(path, timeframe, columns)


def _load(path, timeframe, columns):
    """Read candles without sorting, filling gaps, inventing volume or downloading data."""
    x = _read(Path(path).expanduser() if path else FIXTURE)
    x.columns = [str(c).strip().lower() for c in x.columns]
    mapping = {v.lower(): k.lower() for k, v in (columns or {}).items()}
    x = x.rename(columns=mapping)
    if x.empty or not x.columns.is_unique:
        raise ValueError("Provide nonempty data with unique columns")
    key = next((k for k in ("time", "date", "timestamp", "datetime", "open_time") if k in x), None)
    if key:
        stamp = x.pop(key)
        if pd.api.types.is_numeric_dtype(stamp):
            size = stamp.abs().max()
            unit = "ns" if size >= 1e17 else "us" if size >= 1e14 else "ms" if size >= 1e11 else "s"
            x.index = pd.to_datetime(stamp, unit=unit, utc=True)
        else:
            x.index = pd.to_datetime(stamp, utc=True)
    elif isinstance(x.index, pd.DatetimeIndex):
        x.index = pd.to_datetime(x.index, utc=True)
    else:
        raise ValueError("A time, date or timestamp column is required")
    if x.index.hasnans or not x.index.is_unique or not x.index.is_monotonic_increasing:
        raise ValueError("Timestamps must be unique, valid and increasing")
    x.index.name = "date"
    if "volume" not in x:
        candidates = [c for c in x if c.endswith("_bta_volume")]
        if len(candidates) == 1:
            x = x.rename(columns={candidates[0]: "volume"})
    for c in FIELDS:
        if c not in x:
            raise ValueError(f"Missing {c}. Map a column with --map {c}=NAME")
        x[c] = pd.to_numeric(x[c], errors="raise").astype(float)
    if (
        not np.isfinite(x[FIELDS].values).all()
        or (x.volume < 0).any()
        or (x.high < x[["open", "close", "low"]].max(axis=1)).any()
        or (x.low > x[["open", "close"]].min(axis=1)).any()
    ):
        raise ValueError("Invalid OHLCV values, candle range or volume")
    if timeframe:
        target = duration(timeframe)
        if len(x) < 2:
            raise ValueError("Cannot infer candle duration from one row")
        step = x.index.to_series().diff().min()
        if target < step or target % step:
            raise ValueError(
                "Cannot upsample. Supply finer candles or use a multiple of the source interval"
            )
        if target > step:
            if not x.index.equals(x.index.floor(step)):
                raise ValueError("Source timestamps must align to the UTC candle grid")
            # Monday begins a trading week. Drop partial buckets at either edge and across gaps.
            origin = pd.Timestamp("1970-01-05", tz="UTC") if timeframe.endswith("w") else "epoch"
            groups = x.resample(pd.offsets.Second(int(target.total_seconds())), origin=origin)
            ops = dict(zip(FIELDS, ["first", "max", "min", "last", "sum"]))
            ops.update({k: "last" for k in x if k not in FIELDS})
            x = groups.agg(ops).loc[groups.size() == target // step]
            if x.empty:
                raise ValueError("No complete target candles")
    return x
