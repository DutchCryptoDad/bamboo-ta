"""Independent scalar expectations for pinned, fixed-default archive revisions."""

import statistics

import numpy as np
import pandas as pd


def fibonacci(frame):
    ratios = [0.786, 0.618, 0.382, 0.236, 1.618, 1.272, -0.272, -0.618]
    columns = ["Basis MA", "Upper", "Lower", "IN1", "IN2", "IN3", "IN4", "EX1", "EX2", "EX3", "EX4"]
    rows = np.full((len(frame), len(columns)), np.nan)
    prices = frame.close.tolist()
    for i in range(99, len(frame)):
        window = prices[i - 99 : i + 1]
        mean = statistics.fmean(window)
        width = 2 * statistics.pstdev(window)
        rows[i] = [mean, mean + width, mean - width, *(mean + (2 * r - 1) * width for r in ratios)]
    return pd.DataFrame(rows, index=frame.index, columns=columns)


def directional(frame):
    prev_h = prev_l = prev_c = 0.0
    total = up = down = 0.0
    dx, rows = [], []
    for h, low_price_value, c in zip(frame.high, frame.low, frame.close):
        dh, dl = h - prev_h, prev_l - low_price_value
        total = total * (13 / 14) + max(h, prev_c) - min(low_price_value, prev_c)
        up = up * (13 / 14) + (max(0.0, dh) if dh > dl else 0.0)
        down = down * (13 / 14) + (max(0.0, dl) if dl > dh else 0.0)
        if up + down:
            dx.append(100 * abs(up - down) / (up + down))
        rows.append(
            (
                100 * up / total if total else np.nan,
                100 * down / total if total else np.nan,
                statistics.fmean(dx[-14:]) if len(dx) >= 14 else np.nan,
            )
        )
        prev_h, prev_l, prev_c = h, low_price_value, c
    return pd.DataFrame(rows, index=frame.index, columns=["DI+", "DI-", "ADX"])


def wave(frame):
    mean = deviation = smooth = None
    values, rows = [], []
    for h, low_price_value, c in zip(frame.high, frame.low, frame.close):
        price = (h + low_price_value + c) / 3
        mean = price if mean is None else mean + (price - mean) * 2 / 11
        distance = abs(price - mean)
        deviation = distance if deviation is None else deviation + (distance - deviation) * 2 / 11
        if deviation:
            index = (price - mean) / (0.015 * deviation)
            smooth = index if smooth is None else smooth + (index - smooth) / 11
        if smooth is not None:
            values.append(smooth)
        rows.append((smooth, statistics.fmean(values[-4:]) if len(values) >= 4 else np.nan))
    return pd.DataFrame(rows, index=frame.index, columns=["wt1", "wt2"])


def williams(frame):
    prices = frame.close.tolist()
    result = []
    for i, low in enumerate(frame.low):
        peak = max(prices[max(0, i - 21) : i + 1])
        result.append(100 * (1 - low / peak) if peak else np.nan)
    return pd.DataFrame({"Williams Vix Fix": result}, index=frame.index)


# Revision, SHA-256, scalar function. Only local, previously inspected sources.
CASES = {
    7063: (7088, "d0853c4724651a1d3c63542a2ae767861030137cb1c75ea57a376c53a1630499", directional),
    18305: (31617, "3944c0377ac0da943324dae005ad6f9ee8e53f3bb61958a12fbf54e15739f027", fibonacci),
    21993: (38889, "bcb681bfb71fa12703f3da9d9e02f979f6d366f5b5c81cdd3a4c564652e796d4", williams),
}


def macd(frame):
    """Chart-timeframe defaults, simple signal line and sparse crossover markers."""
    fast = slow = last = None
    history, rows = [], []
    for i, close in enumerate(frame.close):
        if i == 11:
            fast = statistics.fmean(frame.close.iloc[:12])
        elif i > 11:
            fast += (close - fast) * 2 / 13
        if i < 25:
            rows.append((np.nan,) * 4)
            continue
        if i == 25:
            slow = statistics.fmean(frame.close.iloc[:26])
        else:
            slow += (close - slow) * 2 / 27
        line = fast - slow
        history.append(line)
        signal = statistics.fmean(history[-9:]) if len(history) >= 9 else np.nan
        diff = line - signal
        crossed = last is not None and last * diff < 0
        rows.append(
            (line or np.nan, signal or np.nan, diff or np.nan, signal if crossed else np.nan)
        )
        if diff:
            last = diff
    return pd.DataFrame(
        rows, index=frame.index, columns=["MACD", "Signal Line", "Histogram", "Cross"]
    )


CASES[54012] = (99557, "04d4d0c1e7ca5cc6c6c71d9d94730dd01dd6a3062d9194b85cddbbe15194c084", macd)


def price_bands(frame):
    """Three separate 21-bar means and two ranges, independent of graph operations."""
    rows = np.full((len(frame), 5), np.nan)
    series = [frame[k].tolist() for k in ("high", "low", "close")]
    for i in range(20, len(frame)):
        high, low, close = (statistics.fmean(s[i - 20 : i + 1]) for s in series)
        rows[i] = high, low, close, close + 2 * (high - low), close - 2 * (high - low)
    return pd.DataFrame(
        rows,
        index=frame.index,
        columns=["High average", "Low average", "Close average", "High band", "Low band"],
    )


def rsi_states(frame):
    """Scalar Wilder seed and three exact conditions behind background colors."""
    result = np.zeros((len(frame), 3), dtype=bool)
    gain = loss = 0.0
    for i, delta in enumerate(np.diff(frame.close.to_numpy()), 1):
        up, down = max(0.0, delta), max(0.0, -delta)
        if i <= 14:
            gain += up
            loss += down
        else:
            gain = gain * 13 / 14 + up
            loss = loss * 13 / 14 + down
        if i >= 14 and gain + loss:
            value = 100 * gain / (gain + loss)
            result[i] = value > 51, value < 49, 49 <= value <= 51
    return pd.DataFrame(result, index=frame.index, columns=["rsilong", "rsishort", "rsi50"])


CASES.update(
    {
        119: (119, "92c9d9614eb8d69d45d19c309d81259862065f079b707ec46d39ce0114b77d86", price_bands),
        4118: (
            4132,
            "6eb11ece79acdb8fb7644b717c110ed2721401319e8c124d568ece0abf700024",
            rsi_states,
        ),
    }
)
