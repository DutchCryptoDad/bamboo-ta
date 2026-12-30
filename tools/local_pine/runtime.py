"""Vector operations for local review candidates with dense numeric OHLCV."""

import operator

import numpy as np
import pandas as pd

BINARY = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.truediv,
    "%": np.fmod,
    "<": operator.lt,
    ">": operator.gt,
    "<=": operator.le,
    ">=": operator.ge,
    "==": operator.eq,
    "!=": operator.ne,
    "and": np.logical_and,
    "or": np.logical_or,
}
MATH = {
    "math.abs": np.abs,
    "math.sqrt": np.sqrt,
    "math.log": np.log,
    "math.exp": np.exp,
    "math.floor": np.floor,
    "math.ceil": np.ceil,
}


def _length(n):
    if isinstance(n, np.integer):
        n = int(n)
    if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= 10000:
        raise ValueError("Expected fixed window in 1..10000")
    return n


def _tr(frame, fallback):
    h, low_price_value, prev = frame.high, frame.low, frame.close.shift()
    tr = np.maximum(h - low_price_value, np.maximum(abs(h - prev), abs(low_price_value - prev)))
    return tr.fillna(h - low_price_value) if fallback else tr


def _seeded(x, n, alpha):
    data = x.dropna()
    if len(data) < n:
        return x * np.nan
    seeded = data.iloc[n - 1 :].astype(float).copy()
    seeded.iloc[0] = data.iloc[:n].mean()
    return seeded.ewm(alpha=alpha, adjust=False).mean().reindex(x.index)


def _rma(x, n):
    return _seeded(x, n, 1 / n).ffill()


def _rolling(op, x, n, offset=0, *, version=5):
    n = _length(n)
    if version == 6:
        if op == "ta.ema":
            return _seeded(x, n, 2 / (n + 1))
        if op == "ta.rma":
            return _seeded(x, n, 1 / n)
        if op == "ta.rsi":
            # A change needs two adjacent prices. Skip missing changes in
            # Wilder state, leaving the corresponding output rows missing.
            change = x.diff()
            gain = _seeded(change.clip(lower=0), n, 1 / n)
            loss = _seeded(-change.clip(upper=0), n, 1 / n)
            return 100 * gain / (gain + loss)
        if op == "ta.wma" and x.hasnans:
            # Weight the last n bars, carrying a prior price inside a gap.
            # The gap itself has no output and cannot count toward warm-up.
            weights = np.arange(1.0, n + 1)
            result = x.ffill().rolling(n).apply(lambda w: w @ weights / weights.sum(), raw=True)
            return result.where(x.notna() & (x.notna().cumsum() >= n))
        if op == "ta.highest":
            return x.rolling(n).max()
        if op == "ta.lowest":
            return x.rolling(n).min()
    # Intermediate NA values consume no observations. Restore the bar axis
    # only after the calculation, so RSI differences also span missing rows.
    if op in ("ta.sma", "ta.wma", "ta.stdev", "ta.rsi") and x.hasnans:
        valid = x.dropna()
        if valid.empty:
            return pd.Series(np.nan, index=x.index)
        calculated = _rolling(op, valid, n, offset)
        return calculated.reindex(x.index, method="ffill")
    window = x.rolling(n)
    if op == "ta.sma":
        return window.mean()
    if op == "ta.stdev":
        # Fresh population variance avoids drift from incremental subtraction.
        return window.apply(np.std, raw=True)
    if op == "ta.highest":
        return x.rolling(n, min_periods=1).max()
    if op == "ta.lowest":
        return x.rolling(n, min_periods=1).min()
    if op == "ta.ema":
        return x.ewm(span=n, adjust=False, ignore_na=True).mean()
    if op == "ta.rma":
        return _rma(x, n)
    if op == "ta.rsi":
        delta = x.diff()
        up, down = _rma(delta.clip(lower=0), n), _rma(-delta.clip(upper=0), n)
        return 100 * up / (up + down)
    if op == "ta.wma":
        weights = np.arange(1.0, n + 1)
        weights /= weights.sum()
    elif op == "ta.linreg" and isinstance(offset, int):
        if n == 1:
            return x
        axis = np.arange(n) - (n - 1) / 2
        weights = 1 / n + axis * ((n - 1) / 2 - offset) / (axis @ axis)
    else:
        raise ValueError("Unsupported rolling operation")
    return window.apply(lambda a: a @ weights, raw=True)


def _feedback(program, inputs, size):
    """Fold one causal variable over the bars, keeping previous and seed distinct."""
    slot, instructions = program
    columns = [np.broadcast_to(x, (size,)) for x in inputs]
    out = np.empty(size)
    previous = np.nan
    for row in range(size):
        values = []
        for op, key, refs in instructions:
            args = [values[j] if j >= 0 else columns[-j - 1][row] for j in refs]
            if op == "previous":
                value = previous
            elif op == "current":
                value = previous if row else columns[0][0]
            elif op == "binary":
                value = np.nan if key in ("/", "%") and args[1] == 0 else BINARY[key](*args)
            elif op == "unary":
                value = {"-": operator.neg, "+": operator.pos, "not": np.logical_not}[key](*args)
            elif op == "where":
                value = args[1] if not pd.isna(args[0]) and args[0] else args[2]
            elif op == "nz":
                value = (args[1] if len(args) > 1 else 0) if pd.isna(args[0]) else args[0]
            elif op == "na":
                value = pd.isna(args[0])
            elif op == "math.abs":
                value = abs(args[0])
            elif op in ("math.min", "math.max"):
                value = (np.min if op == "math.min" else np.max)(args)
            else:
                raise ValueError("Invalid recurrence")
            values.append(value)
        previous = values[slot]
        out[row] = previous
    return pd.Series(out)


def _variance(window, biased):
    if len(window) == 1:
        return 0.0 if biased else np.nan
    # Match the chart's population moments, switching to centered differences
    # where cancellation could dominate a small variance.
    second = np.mean(window * window)
    variance = second - np.mean(window) ** 2
    if not np.isfinite(variance) or variance <= second * 1e-8:
        variance = np.var(window)
    return variance if biased else variance * len(window) / (len(window) - 1)


def _distribution(op, values, n, option=True):
    n = _length(n)
    if op == "ta.variance":
        if not isinstance(option, (bool, np.bool_)):
            raise ValueError("Expected a fixed boolean biased argument")
        return (
            values.dropna()
            .rolling(n)
            .apply(_variance, raw=True, args=(option,))
            .reindex(values.index, method="ffill")
        )
    if isinstance(option, (np.integer, np.floating)):
        option = float(option)
    if type(option) not in (int, float) or not 0 <= option <= 100:
        raise ValueError("Expected a fixed percentage in 0..100")
    rank = n * option / 100
    if op == "ta.percentile_nearest_rank":
        index = max(0, int(np.ceil(rank)) - 1)
        return values.rolling(n).apply(lambda w: np.partition(w, index)[index], raw=True)
    # Interpolate between sample midpoints with clamped endpoints.
    position = min(n - 1, max(0.0, rank - 0.5))
    if n == 1:
        return values.copy()
    return values.rolling(n).quantile(position / (n - 1))


def _event(op, condition, source=None, occurrence=0):
    if isinstance(occurrence, np.integer):
        occurrence = int(occurrence)
    if type(occurrence) is not int or occurrence < 0:
        raise ValueError("Expected a non-negative fixed occurrence")
    # Keep event positions even if the corresponding source value is NA.
    hits = np.flatnonzero(condition.fillna(False).to_numpy(dtype=bool))
    result = np.full(len(condition), np.nan)
    if occurrence < len(hits):
        rows = np.arange(hits[occurrence], len(condition))
        event = hits[np.searchsorted(hits, rows, side="right") - 1 - occurrence]
        result[rows] = rows - event if op == "ta.barssince" else source.to_numpy()[event]
    return pd.Series(result, index=condition.index)


def operations(frame, version=5):
    """Run only compiler instructions. Do not interpret text as Python."""
    bars = frame.reset_index(drop=True).astype(float)
    if not np.isfinite(bars.to_numpy()).all():
        raise ValueError("Supply finite bars")
    fields = dict(bars.items())
    fields.update(
        hl2=(bars.high + bars.low) / 2,
        hlc3=(bars.high + bars.low + bars.close) / 3,
        ohlc4=(bars.open + bars.high + bars.low + bars.close) / 4,
    )
    fields["ta.tr"] = _tr(bars, False)

    def series(value):
        return pd.Series(value, index=bars.index)

    def step(op, v, args):
        if op == "field":
            return fields[v]
        if op == "literal":
            return np.nan if v is None else v
        if op == "feedback":
            return _feedback(v, args, len(bars))
        if op == "first":
            return series(args[0]).iloc[0]
        x, *rest = args
        if op == "unary":
            return {"-": operator.neg, "+": operator.pos, "not": np.logical_not}[v](x)
        if op == "binary":
            y = rest[0]
            if v == "/" and np.isscalar(x) and np.isscalar(y):
                return x / y if y else np.nan
            if v in ("/", "%"):
                y = series(y).replace(0, np.nan)
            return BINARY[v](x, y)
        if op == "where":
            if isinstance(x, (bool, np.bool_)):
                return rest[0] if x else rest[1]
            return series(np.where(series(x).fillna(False), *rest))
        if op == "shift":
            return series(x).shift(v)
        if op == "na":
            return pd.isna(x)
        if op == "nz":
            return series(x).fillna(rest[0] if rest else 0)
        if op in ("math.floor", "math.ceil") and np.isscalar(x):
            return int(MATH[op](x))
        if op in MATH:
            return MATH[op](x)
        if op == "math.avg":
            return sum(args) / len(args)
        if op in ("math.min", "math.max"):
            fn = np.minimum if op == "math.min" else np.maximum
            for y in rest:
                x = fn(x, y)
            return x
        if op == "ta.tr":
            if not isinstance(x, bool):
                raise ValueError("Expected boolean TR mode")
            return _tr(bars, x)
        if op == "ta.atr":
            return _rma(_tr(bars, True), _length(x))
        if op in ("ta.pivothigh", "ta.pivotlow"):
            left, right = map(_length, rest)
            data = series(x)
            center = data.shift(right)
            prior = data.shift(right + 1).rolling(left)
            following = data.rolling(right)
            # A pivot is knowable only after its right-hand window has closed.
            if op == "ta.pivothigh":
                return center.where((center >= prior.max()) & (center > following.max()))
            return center.where((center <= prior.min()) & (center < following.min()))
        if op in (
            "ta.variance",
            "ta.percentile_nearest_rank",
            "ta.percentile_linear_interpolation",
        ):
            return _distribution(op, series(x), *rest)
        if op == "ta.valuewhen":
            return _event(op, series(x), series(rest[0]), rest[1])
        if op == "ta.barssince":
            return _event(op, series(x))
        if op == "ta.stoch":
            high, low, n = rest
            if version == 6:
                floor = series(low).rolling(_length(n)).min()
                span = series(high).rolling(n).max() - floor
                result = 100 * (series(x) - floor) / span.replace(0, np.nan)
                return result.mask(span.eq(0), result.ffill())
            floor = series(low).rolling(_length(n), min_periods=1).min()
            span = series(high).rolling(n, min_periods=1).max() - floor
            return 100 * (series(x) - floor) / span.replace(0, np.nan)
        if op == "ta.vwma":
            n = _length(rest[0])
            total = bars.volume.rolling(n).sum()
            return (series(x) * bars.volume).rolling(n).sum() / total.replace(0, np.nan)
        if op == "ta.roc":
            previous = series(x).shift(_length(rest[0]))
            return 100 * (series(x) - previous) / previous.replace(0, np.nan)
        if op == "ta.hma":
            n = _length(rest[0])
            reduced = 2 * _rolling("ta.wma", series(x), max(1, n // 2)) - _rolling(
                "ta.wma", series(x), n
            )
            return _rolling("ta.wma", reduced, int(n**0.5))
        if op == "ta.percentrank":
            n = _length(rest[0])
            return (
                series(x)
                .rolling(n + 1)
                .apply(lambda w: np.count_nonzero(w[:-1] <= w[-1]) * 100.0 / n, raw=True)
            )
        if op in ("ta.change", "ta.mom"):
            return series(x).diff(_length(rest[0]) if rest else 1)
        if op in ("ta.crossover", "ta.crossunder", "ta.cross"):
            delta = series(x) - rest[0]
            if version == 6 and op == "ta.cross":
                # A touch alone does not establish a change of side.
                side = np.sign(delta)
                prior = side.replace(0, np.nan).ffill().shift()
                return (side * prior < 0) & delta.shift().notna()
            up = (delta > 0) & (delta.shift() <= 0)
            down = (delta < 0) & (delta.shift() >= 0)
            return {"ta.crossover": up, "ta.crossunder": down, "ta.cross": up | down}[op]
        return _rolling(op, series(x), *rest, version=version)

    return series, step


def evaluate(frame, plan):
    series, step = operations(frame, plan["version"])
    computed = []
    with np.errstate(all="ignore"):
        for op, value, refs in plan["nodes"]:
            result = step(op, value, [computed[j] for j in refs])
            if isinstance(result, int) and result.bit_length() > 63:
                raise ValueError("Integer overflow")
            computed.append(result)
    output = pd.DataFrame({k: series(computed[i]) for k, i in plan["outputs"].items()})
    if np.isinf(output.to_numpy(dtype=float)).any():
        raise ValueError("Non-finite output")
    output.index = frame.index
    return output
