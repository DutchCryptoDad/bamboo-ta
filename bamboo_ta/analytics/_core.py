"""Common index-preserving operations for analytical studies."""

from collections.abc import Callable
from numbers import Integral, Real

import numpy as np
import pandas as pd
from scipy import signal, special, stats


def count(n: int, minimum: int = 2) -> int:
    if isinstance(n, bool) or not isinstance(n, Integral) or n < minimum:
        raise ValueError(f"Expected an integer of at least {minimum}")
    return int(n)


def number(x: float, name: str, fraction: bool) -> None:
    if (
        isinstance(x, bool)
        or not isinstance(x, Real)
        or not np.isfinite(x)
        or x <= 0
        or (fraction and x >= 1)
    ):
        raise ValueError(f"{name} must be finite and positive" + (" below one" if fraction else ""))


def validate(first, *others) -> bool:
    if any(not x.index.equals(first.index) for x in others):
        raise ValueError("Indexes must match")
    return not first.empty


def clean(x: pd.Series) -> pd.Series:
    return x.astype(float).replace([np.inf, -np.inf], np.nan)


def panel(x: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(x, pd.DataFrame) or not x.columns.is_unique:
        raise ValueError("Expected distinct asset columns")
    return x.astype(float).replace([np.inf, -np.inf], np.nan)


def output(x, index, name, prefix):
    return pd.Series(
        np.asarray(x, dtype=float), index=index, name=f"{prefix}_{name}" if prefix else name
    ).replace([np.inf, -np.inf], np.nan)


def ratio(a, b):
    if np.isscalar(b):
        return a / b if b else a * np.nan
    return a / b.where(b != 0)


def log(x):
    return np.log(x.where(x > 0))


def ret(x):
    return ratio(x.diff(), x.shift())


def flags(event, valid):
    return event.astype(float).where(valid.notna())


def windows(x, n, fn: Callable, *others):
    """Call a vectorized reducer on bounded batches of complete trailing windows."""
    out = np.full(len(x), np.nan)
    if len(x) < n:
        return pd.Series(out, index=x.index)
    views = [np.lib.stride_tricks.sliding_window_view(s.to_numpy(), n) for s in (x, *others)]
    batch = max(1, min(1024, 500000 // (n * n)))
    for i in range(0, len(views[0]), batch):
        blocks = [v[i : i + batch] for v in views]
        ok = np.logical_and.reduce([np.isfinite(b).all(axis=1) for b in blocks])
        if ok.any():
            with np.errstate(divide="ignore", invalid="ignore"):
                out[n - 1 + i : n - 1 + i + batch][ok] = fn(*(b[ok] for b in blocks))
    return pd.Series(out, index=x.index)


def recurrence(x, step, seed):
    """Restart recursive estimates after each missing observation."""
    out = np.full(len(x), np.nan)
    state = None
    for i, v in enumerate(x):
        if not np.isfinite(v):
            state = None
            continue
        state = seed(v) if state is None else step(state, v)
        out[i] = state[0]
    return pd.Series(out, index=x.index)


def scale_exponent(a, dfa=False):
    """Fit the log slope over scales using non-overlapping trailing blocks."""
    n = a.shape[1]
    scales = np.unique(np.geomspace(4, n, 6).astype(int))
    values = []
    for size in scales:
        blocks = a[:, -(n // size) * size :].reshape(len(a), -1, size)
        path = np.cumsum(blocks - blocks.mean(axis=2, keepdims=True), axis=2)
        if dfa:
            t = np.arange(size) - (size - 1) / 2
            resid = path - path.mean(axis=2, keepdims=True) - (path @ t)[..., None] * t / (t @ t)
            values.append(np.sqrt((resid**2).mean(axis=(1, 2))))
        else:
            values.append(np.mean(np.ptp(path, axis=2) / blocks.std(axis=2, ddof=1), axis=1))
    u = np.log(scales)
    u -= u.mean()
    return np.log(np.array(values).T) @ u / (u @ u)


def run_score(a):
    s = np.sign(a)
    up = (s > 0).sum(axis=1)
    down = (s < 0).sum(axis=1)
    n = up + down
    # Propagate the preceding sign over ties to count only nonzero runs.
    j = np.maximum.accumulate(np.where(s != 0, np.arange(s.shape[1]), -1), axis=1)
    signs = np.where(j >= 0, np.take_along_axis(s, j, axis=1), 0)
    runs = (np.diff(signs, axis=1) != 0).sum(axis=1) + (s[:, 0] != 0)
    m = 2.0 * up * down / n
    return (runs - 1 - m) / np.sqrt(m * (m - 1) / (n - 1))


def duration(x):
    groups = (x.ne(x.shift()) | x.isna()).cumsum()
    return (x.groupby(groups).cumcount() + 1).where(x.notna())


def change(x, threshold, mode):
    def step(state, v):
        _, hi, lo, trend, anchor = state
        hi, lo = max(v, hi), min(v, lo)
        fired = 0
        if trend >= 0 and v <= hi * (1 - threshold):
            trend = fired = -1
            lo = v
        elif trend <= 0 and v >= lo * (1 + threshold):
            trend = fired = 1
            hi = v
        extreme = hi if trend > 0 else lo
        if fired:
            anchor = v
        res = fired if mode == "event" else (extreme / anchor - 1 if trend else np.nan)
        return res, hi, lo, trend, anchor

    return recurrence(
        x.where(x > 0), step, lambda v: (0 if mode == "event" else np.nan, v, v, 0, v)
    )


def change_test(x, n, limit, page=False):
    """Accumulate standardized surprises and reset the detector at each alarm."""
    prior = x.shift().rolling(n)
    z = ratio(x - prior.mean(), prior.std())

    def update(state, v):
        _, pos, neg = state
        pos = max(0.0, pos + v - (0.05 if page else 0.5))
        neg = min(0.0, neg + v + 0.5)
        direction = 1 if pos >= limit else (-1 if neg <= -limit and not page else 0)
        return (direction, 0.0, 0.0) if direction else (0.0, pos, neg)

    return recurrence(z, update, lambda v: update((0, 0.0, 0.0), v))


def change_odds(a, h, noise):
    """Conjugate normal mean shift, unknown split with equal conditional prior."""

    # The null and every proposed segment use N(0,noise²) for their own
    # latent mean. Terms shared by the null and split likelihoods cancel.
    def evidence(total, n):
        return 0.5 * (total**2 / (1 + n) - np.log1p(n))

    count = a.shape[1]
    split = np.arange(1, count)
    sums = np.cumsum(a / noise, axis=1)
    left = sums[:, :-1]
    full = sums[:, [-1]]
    ratio = evidence(left, split) + evidence(full - left, count - split) - evidence(full, count)
    return special.expit(np.log(h / (1 - h)) + special.logsumexp(ratio, axis=1) - np.log(count - 1))


def mad(a):
    return np.median(np.abs(a - np.median(a, axis=1, keepdims=True)), axis=1)


def medcouple(x):
    v = np.sort(x) - np.median(x)
    a = v[v <= 0][:, None]
    b = v[v >= 0][None, :]
    # At median ties, the kernel depends on the ranks within the tied block.
    k = (a + b) / (b - a)
    return np.median(
        np.where(a == b, np.sign(np.arange(len(a))[:, None] + np.arange(b.size) - len(a) + 1), k)
    )


def biweight(a):
    d = a - np.median(a, axis=1, keepdims=True)
    u = (d / (9 * mad(a)[:, None])) ** 2
    keep = u < 1
    num = np.sum(np.where(keep, d**2 * (1 - u) ** 4, 0), axis=1)
    den = np.sum(np.where(keep, (1 - u) * (1 - 5 * u), 0), axis=1)
    return len(a[0]) * num / den**2


def pair_differences(a):
    i, j = np.triu_indices(a.shape[1], 1)
    return a[:, j] - a[:, i]


def qn(a):
    h = a.shape[1] // 2 + 1
    index = h * (h - 1) // 2 - 1
    return 2.219144465985076 * np.partition(abs(pair_differences(a)), index, axis=1)[:, index]


def mode(x):
    u, c = np.unique(x, return_counts=True)
    return u[c.argmax()]


def rogers(h, low_price_value, o, c):
    return log(h / o) * log(h / c) + log(low_price_value / o) * log(low_price_value / c)


def realized(c, n):
    return log(c).diff().pow(2).rolling(n).sum()


def bipower(c, n):
    r = log(c).diff().abs()
    return (r * r.shift()).rolling(n - 1).sum() * np.pi / 2


def slope(a):
    t = np.arange(a.shape[1]) - (a.shape[1] - 1) / 2
    return (a - a[:, :1]) @ t / (t @ t)


def linear(a, mode):
    n = a.shape[1]
    t = np.arange(n) - (n - 1) / 2
    b = slope(a)
    err = center(a) - b[:, None] * t
    # Numerical residue on an exact line is not evidence of residual variance.
    err[np.max(abs(err), axis=1) <= 8 * np.spacing(np.max(abs(a), axis=1))] = 0
    sd = np.sqrt((err**2).sum(axis=1) / (n - 2))
    if mode == "slope":
        return b * np.sqrt(t @ t) / sd
    if mode == "residual":
        return err[:, -1] / sd
    if mode == "violations":
        return np.sum(abs(err) > 2 * sd[:, None], axis=1)
    return stats.t.ppf(0.975, n - 2) * sd * np.sqrt(1 + 1 / n + ((n + 1) / 2) ** 2 / (t @ t))


def robust_trend(a, mode):
    n = a.shape[1]
    x = np.arange(n)
    if mode == "siegel":
        d = x[None, :] - x[:, None]
        return np.median(np.nanmedian((a[:, None, :] - a[:, :, None]) / d, axis=2), axis=1)
    i, j = np.triu_indices(n, 1)
    slopes = (a[:, j] - a[:, i]) / (j - i)
    b = np.median(slopes, axis=1)
    if mode == "theil":
        return b
    c = np.median(a - b[:, None] * x, axis=1)
    for _ in range(10):
        residual = a - (c[:, None] + b[:, None] * x)
        cutoff = np.maximum(1.345 * 1.4826 * mad(residual), np.finfo(float).eps)
        w = 1 / np.maximum(1, abs(residual) / cutoff[:, None])
        w /= w.sum(axis=1, keepdims=True)
        u = w @ x
        v = (w * a).sum(axis=1)
        b = np.sum(w * (x - u[:, None]) * (a - v[:, None]), axis=1) / np.sum(
            w * (x - u[:, None]) ** 2, axis=1
        )
        c = v - b * u
    return b


def quantile_fit(a, q):
    # Convex piecewise-linear loss reaches a minimum at a pairwise slope.
    n = a.shape[1]
    x = np.arange(n)
    i, j = np.triu_indices(n, 1)
    slopes = np.sort((a[:, j] - a[:, i]) / (j - i), axis=1)
    rank = int(np.ceil(q * n)) - 1

    def loss(k):
        b = slopes[np.arange(len(a)), k]
        y = a - b[:, None] * x
        c = np.partition(y, rank, axis=1)[:, rank]
        e = y - c[:, None]
        return np.maximum(e * q, e * (q - 1)).sum(axis=1), c + b * (n - 1)

    lo = np.zeros(len(a), dtype=int)
    # Equal slopes are common with tick-rounded prices. Collapse repeats
    # before the convex search, as equal neighbors alone do not mark a minimum.
    distinct = np.c_[np.ones(len(a), dtype=bool), np.diff(slopes, axis=1) > 0]
    hi = distinct.sum(axis=1) - 1
    slopes[np.arange(len(a))[:, None], np.cumsum(distinct, axis=1) - 1] = slopes.copy()
    while (lo < hi).any():
        mid = (lo + hi) // 2
        advance = (lo < hi) & (loss(mid)[0] > loss(np.minimum(hi, mid + 1))[0])
        lo = np.where(advance, mid + 1, lo)
        hi = np.where(advance, hi, mid)
    return loss(lo)[1]


def kendall(a, b=None):
    if b is None:
        b = np.broadcast_to(np.arange(a.shape[1]), a.shape)
    x = np.sign(pair_differences(a))
    y = np.sign(pair_differences(b))
    return (x * y).sum(axis=1) / np.sqrt((x * x).sum(axis=1) * (y * y).sum(axis=1))


def kalman(x, q, trend=False):
    f = np.array([[1.0, 1.0], [0.0, 1.0]]) if trend else np.array([[1.0]])
    eye = np.eye(len(f))

    def update(state, v):
        _, m, p = state
        m = f @ m
        p = f @ p @ f.T + q * eye
        k = p[:, 0] / (p[0, 0] + 1.0)
        m = m + k * (v - m[0])
        return m[-1], m, p - np.outer(k, p[0])

    return recurrence(
        x, update, lambda v: (0 if trend else v, np.array([v, 0.0] if trend else [v]), eye)
    )


def euro(x, beta):
    def step(state, v):
        _, last, d = state
        d = 0.5 * (v - last) + 0.5 * d
        alpha = 1 / (1 + 1 / (2 * np.pi * (0.05 + beta * abs(d))))
        return state[0] + alpha * (v - state[0]), v, d

    return recurrence(x, step, lambda v: (v, v, 0.0))


def lowpass(x, n, kind):
    if kind == "roof":
        h = (
            np.cos(np.sqrt(2) * np.pi / (2 * n)) + np.sin(np.sqrt(2) * np.pi / (2 * n)) - 1
        ) / np.cos(np.sqrt(2) * np.pi / (2 * n))
        a = np.exp(-np.sqrt(2) * np.pi / n)
        b = 2 * a * np.cos(np.sqrt(2) * np.pi / n)
        hp = signal.tf2sos(
            (1 - h / 2) ** 2 * np.array([1.0, -2.0, 1.0]), [1.0, -2 * (1 - h), (1 - h) ** 2]
        )
        lp = signal.tf2sos(np.repeat((1 - b + a * a) / 2, 2), [1.0, -b, a * a])
        sos = np.vstack([hp, lp])
    elif kind == "butter":
        sos = signal.butter(2, 2 / n, output="sos")
    else:
        sos = signal.cheby1(2, 0.5, 2 / n, output="sos")
    y = np.full(len(x), np.nan)
    for start, end in np.flatnonzero(np.diff(np.r_[False, x.notna(), False])).reshape(-1, 2):
        section = x.iloc[start:end].to_numpy()
        y[start:end] = signal.sosfilt(sos, section, zi=section[0] * signal.sosfilt_zi(sos))[0]
    return y


def spectrum(a, mode):
    n = a.shape[1]
    f = np.fft.rfftfreq(n)[1:]
    p = abs(np.fft.rfft(center(a), axis=1)[:, 1:]) ** 2
    p /= p.sum(axis=1, keepdims=True)
    if mode == "centroid":
        return p @ f
    if mode == "period":
        return np.where(np.isfinite(p[:, 0]), 1 / f[p.argmax(axis=1)], np.nan)
    return special.entr(p).sum(axis=1) / np.log(len(f))


def lomb(x, n):
    if not isinstance(x.index, pd.DatetimeIndex) or not x.index.is_monotonic_increasing:
        raise ValueError("Expected a time-ordered DatetimeIndex")
    # Use relative coordinates to avoid calendar-origin cancellation.
    t = (x.index - x.index[0]).total_seconds().to_numpy() / 86400

    def select(y, times):
        span = times[-1] - times[0]
        if span <= 0 or np.ptp(y) == 0 or len(np.unique(times)) < 3:
            return np.nan
        f = np.linspace(1, (n - 1) / 2, 2 * n) / (span * n / (n - 1))
        power = signal.lombscargle(times - times[0], y - y.mean(), 2 * np.pi * f)
        return 1 / f[power.argmax()]

    return windows(
        x,
        n,
        lambda a, b: np.array([select(y, tv) for y, tv in zip(a, b)]),
        pd.Series(t, index=x.index),
    )


def acf_period(a):
    n = a.shape[1]
    z = a - a.mean(axis=1, keepdims=True)
    r = np.fft.rfft(z, n=2 * n, axis=1)
    ac = np.fft.irfft(abs(r) ** 2, axis=1)[:, 1 : n // 2 + 1]
    lags = np.arange(1, ac.shape[1] + 1)
    periods = np.arange(3, n // 2 + 1)
    power = abs(ac @ np.exp(2j * np.pi * lags[:, None] / periods)) ** 2
    return np.where(np.ptp(a, axis=1) > 0, periods[power.argmax(axis=1)], np.nan)


def permutation(a):
    triples = np.lib.stride_tricks.sliding_window_view(a, 3, axis=1)
    idx = triples.argsort(axis=2, kind="stable")
    code = idx[:, :, 0] * 3 + idx[:, :, 1]
    return sum(special.entr((code == k).mean(axis=1)) for k in range(9)) / np.log(6)


def embedding_entropy(a, approx):
    # Approximate entropy admits self matches. Sample entropy excludes them
    # and uses exactly the same start positions at lengths two and three.
    scores = []
    eps = 0.2 * a.std(axis=1)[:, None, None]
    for size in (2, 3):
        blocks = np.lib.stride_tricks.sliding_window_view(a, size, axis=1)
        if not approx:
            blocks = blocks[:, : a.shape[1] - 2]
        distance = np.max(abs(blocks[:, :, None, :] - blocks[:, None, :, :]), axis=3)
        count = (distance <= eps).sum(axis=2)
        scores.append(
            np.log(count / blocks.shape[1]).mean(axis=1)
            if approx
            else np.log((count - 1).sum(axis=1))
        )
    return scores[0] - scores[1]


def lz(x):
    # LZ78 parsing of a median-thresholded binary sequence.
    codes = set()
    bits = 0
    count = 0
    for bit in x > np.median(x):
        bits = 2 * (bits or 1) + int(bit)
        if bits not in codes:
            codes.add(bits)
            count += 1
            bits = 0
    return float(count + bool(bits))


def information(a):
    x = a > np.median(a, axis=1, keepdims=True)

    def entropy(t):
        return sum(special.entr((t == i).mean(axis=1)) for i in range(4))

    return entropy(x[:, :-1]) + entropy(x[:, 1:]) - entropy(2 * x[:, :-1] + x[:, 1:])


def center(a):
    # Remove the price level first, preserving zero variance on constant rows.
    d = a - a[:, :1]
    return d - d.mean(axis=1, keepdims=True)


def corr(a, b):
    x, y = center(a), center(b)
    return (x * y).sum(axis=1) / np.sqrt((x * x).sum(axis=1) * (y * y).sum(axis=1))


def ols(a, b):
    """Fit a on b with an intercept independently in each row."""
    x, y = center(b), center(a)
    beta = (x * y).sum(axis=1) / (x * x).sum(axis=1)
    err = y - beta[:, None] * x
    err[np.max(abs(err), axis=1) <= 8 * np.spacing(np.max(abs(a), axis=1))] = 0
    return beta, err


def ar(a, mode):
    x, y = a[:, :-1], a[:, 1:]
    phi, err = ols(y, x)
    if mode == "phi":
        return phi
    if mode == "half":
        return np.where((phi > 0) & (phi < 1), -np.log(2) / np.log(phi), np.nan)
    if mode == "distance":
        equilibrium = (y.mean(axis=1) - phi * x.mean(axis=1)) / (1 - phi)
        return np.where((phi > 0) & (phi < 1), y[:, -1] - equilibrium, np.nan)
    se = np.sqrt((err**2).sum(axis=1) / ((x.shape[1] - 2) * (center(x) ** 2).sum(axis=1)))
    return (phi - 1) / se


def crossing(x):
    return flags((x.gt(0) & x.shift().le(0)) | (x.lt(0) & x.shift().ge(0)), x + x.shift())


def distance(x, n):
    mean = x.rolling(n).mean()
    return ratio(x - mean, x.rolling(n).std())


def since(event):
    pos = pd.Series(np.arange(len(event)), index=event.index)
    return pos - pos.where(event == 1).ffill()


def deviation_time(z):
    outside = abs(z) > 1
    groups = (~outside).cumsum()
    return outside.groupby(groups).cumsum().where(z.notna())


def swings(x, n, kind):
    # Direction follows rolling breakouts. Record extrema only when the
    # opposite breakout confirms a change in direction.
    top = x > x.shift().rolling(n).max()
    bottom = x < x.shift().rolling(n).min()
    out = np.full(len(x), np.nan)
    direction = 0
    for i, (up, down, v) in enumerate(zip(top, bottom, x)):
        if not np.isfinite(v):
            direction = 0
            continue
        event = int(up) - int(down)
        if not direction:
            if not event:
                continue
            direction = event
            start = peak = v
            prior = np.nan
            entry = i
        elif event == -direction:
            prior = abs(peak - start)
            start, peak = peak, v
            direction = event
            entry = i
        elif direction * (v - peak) > 0:
            peak = v
        if kind == "duration":
            out[i] = i - entry + 1
        elif kind == "depth" and peak != start:
            out[i] = abs(v - peak) / abs(peak - start)
        elif kind == "extension" and prior > 0:
            out[i] = abs(peak - start) / prior
    return out


def breakout(x, n, mode):
    level = x.shift().rolling(n).max()
    hit = flags(x > level, level + x)
    if mode == "retest":
        active = level.where(hit == 1).ffill()
        touch = x.le(active) & x.shift().gt(active)
        return since(hit).where(touch)
    if mode == "acceptance":
        return flags((x > level.shift()) & (hit.shift() == 1), hit.shift() + x)
    fail = flags(x <= level.shift(), hit.shift() + x) * hit.shift()
    return ratio(fail.rolling(n).sum(), hit.shift().rolling(n).sum())


def calendar(values):
    index = values.index
    if (
        not isinstance(index, pd.DatetimeIndex)
        or not index.is_monotonic_increasing
        or index.hasnans
    ):
        raise ValueError("Provide a chronological DatetimeIndex")
    return index.normalize()


def previous(values, mode):
    day = calendar(values)
    levels = values.groupby(day).agg(mode).shift()
    return pd.Series(levels.reindex(day).to_numpy(), index=values.index)


def opening(x):
    first = ~calendar(x).duplicated()
    return x.where(first).groupby(calendar(x)).transform("first")


def opening_range(h, low_price_value, n):
    day = calendar(h)
    valid = h.groupby(day).cumcount() == n - 1
    width = h.groupby(day).cummax() - low_price_value.groupby(day).cummin()
    return width.where(valid).groupby(day).ffill()


def extreme_time(h):
    pos = h.groupby(calendar(h)).cumcount()
    record = h.eq(h.groupby(calendar(h)).cummax())
    return pos.where(record).groupby(calendar(h)).ffill()


def slot(x, key, n, mode):
    # A shifted rolling calculation avoids including the current observation.
    pieces = x.reset_index(drop=True).groupby(key)
    windows = pieces.shift().groupby(key).rolling(n)
    out = getattr(windows, mode)().droplevel(0).sort_index()
    return pd.Series(out.to_numpy(), index=x.index)


def spread(h, low_price_value):
    beta = log(h / low_price_value).pow(2).rolling(2).sum()
    gamma = log(h.rolling(2).max() / low_price_value.rolling(2).min()) ** 2
    k = 3 - 2 * np.sqrt(2)
    a = ((np.sqrt(2 * beta) - np.sqrt(beta)) / k - np.sqrt(gamma / k)).clip(lower=0)
    return 2 * np.tanh(a / 2)


def weighted(x, v, n):
    v = v.where((v >= 0) & x.notna())
    return ratio((x * v).rolling(n).sum(), v.rolling(n).sum())


def distribution(c, v, n, kind, bins, coverage=0.7):
    """Allocate close volume to equal-width bins on the trailing price range."""

    if kind == "entropy" and bins < 2:
        raise ValueError("Normalized entropy requires at least two bins")

    def calc(a, b):
        lower = a.min(axis=1)
        width = np.ptp(a, axis=1) / bins
        k = np.clip(
            np.floor((a - lower[:, None]) / np.where(width > 0, width, 1)[:, None]), 0, bins - 1
        ).astype(int)
        hist = np.zeros((len(a), bins))
        np.add.at(hist, (np.arange(len(a))[:, None], k), b)
        prob = hist / hist.sum(axis=1, keepdims=True)
        if kind == "entropy":
            value = special.entr(prob).sum(axis=1) / np.log(bins)
        elif kind == "skew":
            delta = a - a[:, :1]
            t = delta - (delta * b).sum(axis=1, keepdims=True) / b.sum(axis=1, keepdims=True)
            value = ((t**3 * b).sum(axis=1) / b.sum(axis=1)) / (
                (t**2 * b).sum(axis=1) / b.sum(axis=1)
            ) ** 1.5
        elif kind == "area":
            center = prob.argmax(axis=1)
            lo, hi = center.copy(), center.copy()
            rows = np.arange(len(a))
            total = prob[rows, lo]
            for _ in range(bins - 1):
                left = np.where(lo > 0, prob[rows, lo - 1], -1)
                right = np.where(hi + 1 < bins, prob[rows, np.minimum(hi + 1, bins - 1)], -1)
                expand = total < coverage
                lo -= (left >= right) & expand
                hi += (right > left) & expand
                total += np.where(expand, np.maximum(left, right), 0)
            value = (hi - lo + 1) * width
        elif kind == "overlap":

            def half(s):
                h = np.zeros_like(hist)
                np.add.at(h, (np.arange(len(a))[:, None], k[:, s]), b[:, s])
                return h / h.sum(axis=1, keepdims=True)

            value = np.minimum(half(slice(None, n // 2)), half(slice(n // 2, None))).sum(axis=1)
        else:
            if kind == "high":
                bins_at = prob.argmax(axis=1)
            else:
                bins_at = np.where(prob > 0, prob, np.inf).argmin(axis=1)
            value = lower + (bins_at + 0.5) * width
        return np.where(b.sum(axis=1) > 0, value, np.nan)

    return windows(c, n, calc, v.where(v >= 0))


def quantile_price(c, v, n, q):
    def calc(a, b):
        order = a.argsort(axis=1)
        cum = np.cumsum(np.take_along_axis(b, order, axis=1), axis=1)
        rank = (cum >= q * cum[:, [-1]]).argmax(axis=1)
        return np.where(cum[:, -1] > 0, np.sort(a, axis=1)[np.arange(len(a)), rank], np.nan)

    return windows(c, n, calc, v.where(v >= 0))


def conditional_beta(a, b, positive):
    mask = (b > 0) if positive else (b < 0)
    n = mask.sum(axis=1, keepdims=True)
    x = np.where(mask, a - (a * mask).sum(axis=1, keepdims=True) / n, 0)
    y = np.where(mask, b - (b * mask).sum(axis=1, keepdims=True) / n, 0)
    return (x * y).sum(axis=1) / (y * y).sum(axis=1)


def hedge_kalman(close, benchmark, q):
    p = 1.0
    beta = 0.0
    out = np.full(len(close), np.nan)
    for i, (y, x) in enumerate(zip(close, benchmark)):
        if not np.isfinite(y + x):
            p, beta = 1.0, 0.0
            continue
        p += q
        gain = p * x / (1 + x * x * p)
        beta += gain * (y - beta * x)
        p /= 1 + x * x * p
        out[i] = beta
    return out


def engle_granger(a, b):
    # Stage one includes an intercept. The residual DF stage has no intercept.
    _, e = ols(a, b)
    x, y = e[:, :-1], np.diff(e, axis=1)
    ss = (x * x).sum(axis=1)
    slope = (x * y).sum(axis=1) / ss
    err = y - slope[:, None] * x
    t = slope / np.sqrt((err**2).sum(axis=1) / (x.shape[1] - 1) / ss)
    return np.where(np.max(abs(e), axis=1) > np.max(abs(a), axis=1) * 1e-12, t, np.nan)


def participation(universe):
    valid = universe.diff()
    return valid.gt(0).sum(axis=1).where(valid.count(axis=1) > 0), valid.lt(0).sum(axis=1).where(
        valid.count(axis=1) > 0
    )


def net(universe):
    advances, declines = participation(universe)
    return advances - declines
