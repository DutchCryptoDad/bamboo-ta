"""Search only registered functions. Never import a module named by the user."""

from __future__ import annotations
from dataclasses import dataclass
from difflib import get_close_matches
from functools import lru_cache
import inspect
import re
from typing import Any, Callable

import bamboo_ta as bta
from bamboo_ta.testing import public_indicators

SHORT = {
    "rsi": "relative_strength_index",
    "ema": "exponential_moving_average",
    "atr": "average_true_range",
    "bb": "bollinger_bands",
    "bbands": "bollinger_bands",
    "mfi": "money_flow_index",
    "sma": "simple_moving_average",
    "stochrsi": "stochastic_rsi",
    "macd": "macd",
    "adx": "average_directional_index",
    "vwap": "volume_weighted_average_price",
    "obv": "on_balance_volume",
    "roc": "rate_of_change",
    "dpo": "detrended_price_oscillator",
    "es": "expected_shortfall",
}
# Discovery aids, not investment recommendations. Require name/summary evidence.
TAGS = {
    "trend-following": r"trend|moving average|directional movement|ichimoku|parabolic sar",
    "mean-reversion": r"reversion|reverting|z score|bollinger|equilibrium|ornstein|oversold",
    "breakout": r"breakout|breakdown|donchian|squeeze|range expansion",
    "reversal": r"reversal|turning point|pivot|swing failure|turtle soup",
    "divergence": r"divergence|divergences",
    "market-regime": r"regime|choppiness|hurst|fractal dimension|trend strength|sideways|range bound",
    "overbought": r"overbought|relative strength index|stochastic|money flow index|williams percent",
    "oversold": r"oversold|relative strength index|stochastic|money flow index|williams percent",
    "volatility": r"volatility|true range|dispersion|standard deviation|bollinger|variance",
    "volume-confirmation": r"volume|money flow|accumulation distribution|on balance",
    "risk-management": r"risk|drawdown|stop loss|trailing stop|shortfall|value at risk",
    "position-sizing": r"sizing|position size|kelly|leverage|risk budget|risk per trade",
    "portfolio": r"portfolio|covariance|diversification|weights|asset allocation",
    "backtesting": r"backtest|walk forward|trade|leakage|bootstrap|replay|slippage",
}
SYNONYMS = {
    "sideways market": "market regime",
    "ranging": "market regime",
    "risk control": "risk management",
    "volume breakout": "volume breakout",
    "moving averages": "moving average",
    "omkering": "reversal",
    "zijwaarts": "market regime",
    "volatiliteit": "volatility",
    "voortschrijdend gemiddelde": "moving average",
    "uitbraak": "breakout",
    "risico": "risk",
}
CAUTIONS = {
    "ichimoku_cloud": "Chikou shifts values into the past. Keep projections separate from closed history.",
    "detrended_price_oscillator": "Centered DPO can read future prices. Use a causal variant.",
    "adaptive_harmonic_forecast": "Separate historical reconstruction and projected values from causal output.",
    "tos_standard_deviation_all": "A full-sample fit can repaint history.",
    "double_macd_x": "Use the confirmation candle, not an earlier plotted fractal.",
    "volumatic_vidya": "Pivot events require confirmation.",
}


def clean(s: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", s.casefold()))


@dataclass(frozen=True)
class Entry:
    name: str
    category: str
    func: Callable[..., Any]
    summary: str
    tags: tuple[str, ...]
    text: str
    words: str
    acronym: str

    @property
    def key(self):
        return f"{self.category}.{self.name}"

    @property
    def research(self):
        return self.category == "research"

    @property
    def parameters(self):
        return inspect.signature(self.func).parameters

    def warning(self, params=None):
        params = params or {}
        notes = []
        if self.research:
            notes.append(
                "Offline research. Full-sample statistics and future outcomes must not drive earlier trades."
            )
        if self.name in CAUTIONS:
            notes.append(CAUTIONS[self.name])
        if any(
            k in self.words
            for k in (
                "pivot",
                "fractal",
                "forecast",
                "projection",
                "zigzag",
                "centered",
                "divergence",
            )
        ):
            notes.append(
                "Check repainting, right-hand bars and confirmation timing in the documentation."
            )
        if params.get("lookahead") is True:
            notes.append("Lookahead explicitly enabled.")
        if any(
            isinstance(v, (int, float)) and v < 0
            for k, v in params.items()
            if k.endswith(("offset", "shift", "lag", "drift"))
        ):
            notes.append("Negative shift may bring future data into earlier rows.")
        if params.get("fillna") in ("bfill", "backfill"):
            notes.append("Backfilling can leak future data.")
        return (
            " ".join(notes)
            or "Backtest safety not independently certified. Check warm-up and availability."
        )

    def describe(self):
        return dict(
            name=self.name,
            category=self.category,
            summary=self.summary,
            tags=list(self.tags),
            signature=str(inspect.signature(self.func)),
            aliases=bta.parameter_aliases(self.func),
            validation="Not verified for this configuration",
            safety=self.warning(),
        )


@lru_cache(maxsize=1)
def entries() -> dict[str, Entry]:
    result = {}
    for category, functions in [
        (None, public_indicators()),
        ("research", {n: getattr(bta.research, n) for n in bta.research.__all__}),
    ]:
        for n, f in functions.items():
            cat = category or f.__module__.split(".")[1]
            doc = inspect.getdoc(f) or ""
            summary = " ".join(doc.split("\n\n")[0].split())[:280]
            words = clean(n)
            tags = [
                t for t, pattern in TAGS.items() if re.search(pattern, words + " " + clean(summary))
            ]
            if cat == "research" and "backtesting" not in tags:
                tags.append("backtesting")
            extra = " ".join(k for k, v in SHORT.items() if v == n)
            text = clean(" ".join([words, cat, extra, *tags, doc.split("Examples")[0][:1800]]))
            item = Entry(
                n, cat, f, summary, tuple(tags), text, words, "".join(w[0] for w in words.split())
            )
            result[item.key] = item
    return result


def resolve(query: str) -> Entry:
    q = query.strip().casefold()
    if q in entries():
        return entries()[q]
    matches = [e for e in entries().values() if clean(q) == e.words]
    if not matches and q in SHORT:
        matches = [e for e in entries().values() if e.name == SHORT[q]]
    if len(matches) == 1:
        return matches[0]
    suggestions = ", ".join(e.key for e in search(q)[:5])
    raise ValueError(f"Unknown or ambiguous function {query!r}. Use a full name. {suggestions}")


@lru_cache(maxsize=128)
def search(query="", category="", tags=()) -> tuple[Entry, ...]:
    q = clean(query)
    q = SYNONYMS.get(q, q)
    pool = [
        e
        for e in entries().values()
        if (not category or e.category == category) and set(tags).issubset(e.tags)
    ]
    if not q:
        return tuple(sorted(pool, key=lambda e: (e.category, e.name)))
    terms = q.split()

    def rank(e):
        if q == e.words or SHORT.get(q) == e.name:
            return 0
        if e.acronym == q and q not in SHORT:
            return 1
        if e.words.startswith(q):
            return 2
        if all((" " + t in " " + e.words) if t in SHORT else t in e.words for t in terms):
            return 3
        if all(" " + t in " " + e.text for t in terms):
            return 4
        return 5

    hits = sorted(((rank(e), len(e.name), e.key, e) for e in pool), key=lambda row: row[:3])
    answers = tuple(e for score, _, _, e in hits if score < 5)
    if answers or len(q) < 3:
        return answers
    similar = get_close_matches(q, [e.words for e in pool] + list(SHORT), n=5, cutoff=0.68)
    return tuple(
        dict.fromkeys(e for s in similar for e in pool if e.words == s or e.name == SHORT.get(s))
    )
