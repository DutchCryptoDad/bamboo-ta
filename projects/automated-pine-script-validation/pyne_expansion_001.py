"""@pyne
Independent fixed configurations for the first five archive ports.
"""
from pynecore.lib import close, high, low, math, na, open, plot, script, ta, volume
from pynecore.types import Persistent, Series


def smooth(x: float, period: int) -> float:
    # First-observation EMA including the initial value.
    state: Persistent[float] = na
    if not na(x):
        state = x if na(state) else state + 2 * (x - state) / (period + 1)
    return state


def ranks(n: int, window: int, span: int, edge: int):
    value: Series[float] = ta.atr(n)
    rank = ta.percentrank(value, window)
    return rank, smooth(rank, span), rank if rank < edge else na, rank if rank > 100 - edge else na


def chandelier(n: int, factor: float):
    distance = ta.atr(n) * factor
    return ta.highest(high, n) - distance, ta.lowest(low, n) + distance


def flow(n: int):
    wick = high - math.max(open, close) + math.min(open, close) - low
    shared = volume * wick / (2 * (high - low))
    buy = smooth(volume - shared if close > open else shared, n)
    sell = smooth(volume - shared if close < open else shared, n)
    return buy, sell, smooth(math.max(buy, sell), n), buy - sell


def bands(n: int, factor: float):
    basis, top, bottom = ta.bb(close, n, factor)
    return 10 * (close - bottom) / (top - bottom), 10 * (top - bottom) / basis


def schwager(n: int, level: float):
    upper = math.max(ta.highest(high, n), close[n])
    lower = math.min(ta.lowest(low, n), close[n])
    ratio: Series[float] = ta.tr(False) / (upper - lower)
    up = ta.crossover(ratio, level)
    down = ta.crossunder(ratio, level)
    trough = ta.lowest(close, 5)
    peak = ta.highest(close, 5)
    return ratio, 1 if up and close > trough else 0, 1 if down and close < peak else 0


@script.indicator("Archive expansion 001")
def main():
    plot(1.23456789012345, "precision")
    plot(open, "input_open")
    plot(high, "input_high")
    plot(low, "input_low")
    plot(close, "input_close")
    plot(volume, "input_volume")
    atr_rank, atr_rank_ema, atr_rank_low, atr_rank_high = ranks(10, 50, 20, 10)
    plot(atr_rank, "atr_rank")
    plot(atr_rank_ema, "atr_rank_ema")
    plot(atr_rank_low, "atr_rank_low")
    plot(atr_rank_high, "atr_rank_high")
    ce_long, ce_short = chandelier(22, 3.0)
    plot(ce_long, "ce_long")
    plot(ce_short, "ce_short")
    cvd_buy, cvd_sell, cvd_strength, cvd = flow(14)
    plot(cvd_buy, "cvd_buy")
    plot(cvd_sell, "cvd_sell")
    plot(cvd_strength, "cvd_strength")
    plot(cvd, "cvd")
    bb_percent_b, bb_width = bands(20, 2.0)
    plot(bb_percent_b, "bb_percent_b")
    plot(bb_width, "bb_width")
    schwager_ratio, buy_signal, sell_signal = schwager(13, 0.6)
    plot(schwager_ratio, "schwager_ratio")
    plot(buy_signal, "buy_signal")
    plot(sell_signal, "sell_signal")
    atr_rank_alt, atr_rank_ema_alt, atr_rank_low_alt, atr_rank_high_alt = ranks(5, 17, 7, 20)
    plot(atr_rank_alt, "atr_rank_alt")
    plot(atr_rank_ema_alt, "atr_rank_ema_alt")
    plot(atr_rank_low_alt, "atr_rank_low_alt")
    plot(atr_rank_high_alt, "atr_rank_high_alt")
    ce_long_alt, ce_short_alt = chandelier(7, 1.5)
    plot(ce_long_alt, "ce_long_alt")
    plot(ce_short_alt, "ce_short_alt")
    cvd_buy_alt, cvd_sell_alt, cvd_strength_alt, cvd_alt = flow(5)
    plot(cvd_buy_alt, "cvd_buy_alt")
    plot(cvd_sell_alt, "cvd_sell_alt")
    plot(cvd_strength_alt, "cvd_strength_alt")
    plot(cvd_alt, "cvd_alt")
    bb_percent_b_alt, bb_width_alt = bands(8, 1.25)
    plot(bb_percent_b_alt, "bb_percent_b_alt")
    plot(bb_width_alt, "bb_width_alt")
    schwager_ratio_alt, buy_signal_alt, sell_signal_alt = schwager(7, 0.4)
    plot(schwager_ratio_alt, "schwager_ratio_alt")
    plot(buy_signal_alt, "buy_signal_alt")
    plot(sell_signal_alt, "sell_signal_alt")
