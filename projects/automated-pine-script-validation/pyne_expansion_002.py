"""@pyne
Fixed independent PyneCore scenarios for Pine expansion 002.
"""
from pynecore.lib import bar_index, close, high, low, math, na, open, plot, script, ta, volume
from pynecore.types import Persistent, Series


def failure(n: int, skip: int):
    hi: Series[float] = ta.highest(high, n)
    lo: Series[float] = ta.lowest(low, n)
    short_hi: Series[float] = ta.highest(high, skip)
    short_lo: Series[float] = ta.lowest(low, skip)
    return (1 if low < lo[1] and close > lo[1] and short_lo[1] != lo[1] else 0,
            1 if high > hi[1] and close < hi[1] and short_hi[1] != hi[1] else 0)


def turtle(n: int, quiet: int):
    top = high == ta.highest(high, n)
    bot = low == ta.lowest(low, n)
    hit: Series[float] = 1.0 if top or bot else 0.0
    last: Series[float] = ta.highest(hit, quiet)
    return 1 if top and last[1] == 0 else 0, 1 if bot and last[1] == 0 else 0


def false_break(n: int, use: bool):
    h: Series[float] = ta.highest(high, n)
    l: Series[float] = ta.lowest(low, n)
    ok = not use or volume[1] > volume[2]
    return (1 if ok and low[2] <= l[3] and low[1] < low[2] and close > low[2] else 0,
            1 if ok and high[2] >= h[3] and high[1] > high[2] and close < high[2] else 0)


def swings(n: int):
    a: Persistent[float] = na
    b: Persistent[float] = na
    ph = ta.pivothigh(high, n, n)
    pl = ta.pivotlow(low, n, n)
    if not na(ph):
        a = ph
    if not na(pl):
        b = pl
    return a, b, (3*b+a)/4, (a+b)/2, (b+3*a)/4


def pivots(n: int, w: int):
    hi = ta.highest(high, n)
    lo = ta.lowest(low, n)
    center: Series[float] = (hi + lo + ta.sma(close, n)) / 3
    a: Series[float] = 2 * ta.lowest(center, w) - hi
    b: Series[float] = 2 * ta.highest(center, w) - lo
    return a, b, 1 if close > a and close[1] < a[1] else 0, 1 if close < b and close[1] > b[1] else 0


def monster(n: int):
    mid: Series[float] = (high + low) / 2
    hi: Series[float] = ta.highest(mid, n)
    lo: Series[float] = ta.lowest(mid, n)
    return 1 if close > hi[1] else -1 if close < lo[1] else 0


def varadi(n: int, w: int):
    x: Series[float] = ta.sma(close / ((high+low)/2), w)
    return ta.percentrank(x, n)


def sentiment(n: int, mode: int):
    hi = ta.highest(high, n)
    lo = ta.lowest(low, n)
    a = high-low if high > low else 1.0
    b = hi-lo if hi > lo else 1.0
    p = 50 * (close-low+high-open) / a
    q = 50 * (close-lo+hi-open) / b
    u = 50 * (high-close+open-low) / a
    v = 50 * (hi-close+open-lo) / b
    return (ta.sma(p if mode == 1 else q if mode == 2 else (p+q)/2, n),
            ta.sma(u if mode == 1 else v if mode == 2 else (u+v)/2, n))


def proxy(n: int):
    return 50 + 50 * ta.ema(open-close, n) / ta.atr(n)


def composite_study(n: int, m: int, w: int, f: int, s: int):
    x: Series[float] = ta.rsi(close, n)
    y: Series[float] = x - x[m] + ta.sma(x, w)
    a = ta.sma(y, f)
    b: Series[float] = ta.sma(y, s)
    return y, a, b, 1 if ta.crossover(y, b) else 0, 1 if ta.crossunder(y, b) else 0


def dahl_study(n: int, lag: int, w: int):
    average: Series[float] = ta.sma(close, n)
    x: Series[float] = average - average[lag]
    lo = ta.lowest(x, w)
    hi = ta.highest(x, w)
    return 100 * ta.ema((x-lo)/(hi-lo) if hi > lo else na, w)


def extremes(n: int, upper: float, lower: float, count: int):
    x: Series[float] = ta.rsi(close, n)
    hi: Series[float] = ta.highest(x, count)
    lo: Series[float] = ta.lowest(x, count)
    ready = bar_index >= n + count + 1
    return (1 if ready and hi[2] < lower and x[1] > lower and x[1] < 50 and low < open[1] else 0,
            1 if ready and lo[2] > upper and x[1] < upper and x[1] > 50 and high > open[1] else 0)


def change_score(n: int):
    score = 50 + 50 * (close-close[1]) / (high-low)
    return ta.sma(math.min(math.max(score, 0), 100), n)


def impact(logarithmic: bool):
    x = (high-low)/volume
    return math.log(x) if logarithmic else x


def imbalance(n: int, vm: float, rm: float):
    unusual = volume > ta.sma(volume, n) * vm
    narrow = high-low < ta.atr(n) * rm
    event = unusual and narrow
    bull = (close-low)/(high-low) >= 0.5
    hidden = high-low < high[1]-low[1] and volume > volume[1]
    return 1 if event and bull else 0, 1 if event and not bull else 0, 1 if hidden and not event else 0


def vsa(n: int, upper: float, lower: float):
    score = ta.percentrank(volume, n)
    hi = math.max(high, close[1])
    lo = math.min(low, close[1])
    bear = (hi-close)/(hi-lo)
    strong = score >= upper
    mid = score < upper and score >= lower
    return (1 if strong and bear < 0.5 else 0, 1 if strong and bear > 0.5 else 0,
            1 if mid and bear < 0.5 else 0, 1 if mid and bear > 0.5 else 0)


def volumes(n: int):
    u = ta.sma(volume if close > close[1] else 0.0, n)
    d = ta.sma(volume if close < close[1] else 0.0, n)
    return u/d if d > 0 else na


def wick(n: int, w: int):
    x: Series[float] = (close/low)/(high/close)
    score: Series[float] = ta.hma(x, n)/ta.stdev(x, n)
    return score, ta.hma(score, w)


def dirty(n: int):
    shadows = high-math.max(close, open)+math.min(close, open)-low
    return ta.sma(shadows/(high-low), n)


def katsanos(n: int, w: int):
    bottom = ta.lowest(low, n)
    channel = ta.highest(high, n)-bottom
    return ta.ema(ta.roc(close, n-1)/(channel/(bottom+0.01)+0.000001), w)


def history(f: int, s: int, w: int):
    x: Series[float] = math.log(close/close[1])
    a = ta.stdev(x, f) * math.sqrt(365) * 100
    b = ta.stdev(x, s) * math.sqrt(365) * 100
    return ta.wma((a-b)/b*100, w)


def trigger(n: int):
    x: Series[float] = ta.roc(close, n)
    return ta.stdev(x, n)


def gaps(pct: bool, level: float):
    x = 100*(1-close[1]/open) if pct else open-close[1]
    hit = math.round(math.abs(x), 9) >= math.round(level, 9)
    return x, 1 if hit else 0, 1 if hit and open > close[1] else 0, 1 if hit and open < close[1] else 0


def sutte(n: int):
    a = close[1]*(close[1]-close[2])/(close[1]+close[2])
    b = close[2]*(close[2]-close[3])/(close[2]+close[3])
    c = close[3]*(close[3]-close[4])/(close[3]+close[4])
    forecast = close[1] + (a+b+c)/6
    base = (close+close[1])/2
    lower = base + (close-low)
    upper = base + (high-close)
    return forecast, ta.sma(lower, n), ta.sma(upper, n), (forecast+(lower+upper)/2)/2


def reduce_lag(n: int, power: float):
    x: Series[float] = ta.ema(close, n)
    return math.exp(power*math.log(x/x[1]))*x, x


@script.indicator("Archive expansion 002")
def main():
    plot(1.23456789012345, "precision")
    plot(open, "input_open")
    plot(high, "input_high")
    plot(low, "input_low")
    plot(close, "input_close")
    plot(volume, "input_volume")
    sfp_bull, sfp_bear = failure(100, 10)
    plot(sfp_bull, "sfp_bull")
    plot(sfp_bear, "sfp_bear")
    turtle_high, turtle_low = turtle(20, 4)
    plot(turtle_high, "turtle_high")
    plot(turtle_low, "turtle_low")
    fbo_bull, fbo_bear = false_break(5, True)
    plot(fbo_bull, "fbo_bull")
    plot(fbo_bear, "fbo_bear")
    swing_high, swing_low, swing_25, swing_50, swing_75 = swings(9)
    plot(swing_high, "swing_high")
    plot(swing_low, "swing_low")
    plot(swing_25, "swing_25")
    plot(swing_50, "swing_50")
    plot(swing_75, "swing_75")
    pivot_support, pivot_resistance, support_cross, resistance_cross = pivots(24, 12)
    plot(pivot_support, "pivot_support")
    plot(pivot_resistance, "pivot_resistance")
    plot(support_cross, "support_cross")
    plot(resistance_cross, "resistance_cross")
    monster_direction = monster(12)
    plot(monster_direction, "monster_direction")
    dvo = varadi(14, 14)
    plot(dvo, "dvo")
    aso_bulls, aso_bears = sentiment(10, 0)
    plot(aso_bulls, "aso_bulls")
    plot(aso_bears, "aso_bears")
    lwpi = proxy(8)
    plot(lwpi, "lwpi")
    composite, composite_fast, composite_slow, composite_up, composite_down = composite_study(14, 9, 3, 13, 33)
    plot(composite, "composite")
    plot(composite_fast, "composite_fast")
    plot(composite_slow, "composite_slow")
    plot(composite_up, "composite_up")
    plot(composite_down, "composite_down")
    dahl = dahl_study(55, 15, 14)
    plot(dahl, "dahl")
    duration_buy, duration_sell = extremes(8, 65.0, 35.0, 5)
    plot(duration_buy, "duration_buy")
    plot(duration_sell, "duration_sell")
    price_sentiment = change_score(3)
    plot(price_sentiment, "price_sentiment")
    price_impact = impact(True)
    plot(price_impact, "price_impact")
    imbalance_bull, imbalance_bear, hidden_activity = imbalance(50, 1.618, 1.272)
    plot(imbalance_bull, "imbalance_bull")
    plot(imbalance_bear, "imbalance_bear")
    plot(hidden_activity, "hidden_activity")
    vsa_up, vsa_down, vsa_mid_up, vsa_mid_down = vsa(50, 85.0, 40.0)
    plot(vsa_up, "vsa_up")
    plot(vsa_down, "vsa_down")
    plot(vsa_mid_up, "vsa_mid_up")
    plot(vsa_mid_down, "vsa_mid_down")
    up_down_volume_ratio = volumes(50)
    plot(up_down_volume_ratio, "up_down_volume_ratio")
    wick_score, wick_signal = wick(21, 50)
    plot(wick_score, "wick_score")
    plot(wick_signal, "wick_signal")
    dirty_index = dirty(100)
    plot(dirty_index, "dirty_index")
    congestion = katsanos(15, 3)
    plot(congestion, "congestion")
    hv_differential = history(26, 130, 10)
    plot(hv_differential, "hv_differential")
    volatility_trigger = trigger(20)
    plot(volatility_trigger, "volatility_trigger")
    gap_value, gap_trigger, gap_up, gap_down = gaps(True, 1.0)
    plot(gap_value, "gap_value")
    plot(gap_trigger, "gap_trigger")
    plot(gap_up, "gap_up")
    plot(gap_down, "gap_down")
    sutte_estimate, sutte_low, sutte_high, sutte_combo = sutte(1)
    plot(sutte_estimate, "sutte_estimate")
    plot(sutte_low, "sutte_low")
    plot(sutte_high, "sutte_high")
    plot(sutte_combo, "sutte_combo")
    lag_filtered, lag_ema = reduce_lag(100, 20.0)
    plot(lag_filtered, "lag_filtered")
    plot(lag_ema, "lag_ema")
    sfp_bull_alt, sfp_bear_alt = failure(25, 3)
    plot(sfp_bull_alt, "sfp_bull_alt")
    plot(sfp_bear_alt, "sfp_bear_alt")
    turtle_high_alt, turtle_low_alt = turtle(12, 2)
    plot(turtle_high_alt, "turtle_high_alt")
    plot(turtle_low_alt, "turtle_low_alt")
    fbo_bull_alt, fbo_bear_alt = false_break(8, False)
    plot(fbo_bull_alt, "fbo_bull_alt")
    plot(fbo_bear_alt, "fbo_bear_alt")
    swing_high_alt, swing_low_alt, swing_25_alt, swing_50_alt, swing_75_alt = swings(4)
    plot(swing_high_alt, "swing_high_alt")
    plot(swing_low_alt, "swing_low_alt")
    plot(swing_25_alt, "swing_25_alt")
    plot(swing_50_alt, "swing_50_alt")
    plot(swing_75_alt, "swing_75_alt")
    pivot_support_alt, pivot_resistance_alt, support_cross_alt, resistance_cross_alt = pivots(12, 6)
    plot(pivot_support_alt, "pivot_support_alt")
    plot(pivot_resistance_alt, "pivot_resistance_alt")
    plot(support_cross_alt, "support_cross_alt")
    plot(resistance_cross_alt, "resistance_cross_alt")
    monster_direction_alt = monster(6)
    plot(monster_direction_alt, "monster_direction_alt")
    dvo_alt = varadi(10, 7)
    plot(dvo_alt, "dvo_alt")
    aso_bulls_alt, aso_bears_alt = sentiment(6, 2)
    plot(aso_bulls_alt, "aso_bulls_alt")
    plot(aso_bears_alt, "aso_bears_alt")
    lwpi_alt = proxy(5)
    plot(lwpi_alt, "lwpi_alt")
    composite_alt, composite_fast_alt, composite_slow_alt, composite_up_alt, composite_down_alt = composite_study(8, 5, 4, 7, 18)
    plot(composite_alt, "composite_alt")
    plot(composite_fast_alt, "composite_fast_alt")
    plot(composite_slow_alt, "composite_slow_alt")
    plot(composite_up_alt, "composite_up_alt")
    plot(composite_down_alt, "composite_down_alt")
    dahl_alt = dahl_study(24, 9, 7)
    plot(dahl_alt, "dahl_alt")
    duration_buy_alt, duration_sell_alt = extremes(5, 60.0, 40.0, 3)
    plot(duration_buy_alt, "duration_buy_alt")
    plot(duration_sell_alt, "duration_sell_alt")
    price_sentiment_alt = change_score(7)
    plot(price_sentiment_alt, "price_sentiment_alt")
    price_impact_alt = impact(False)
    plot(price_impact_alt, "price_impact_alt")
    imbalance_bull_alt, imbalance_bear_alt, hidden_activity_alt = imbalance(20, 1.3, 1.1)
    plot(imbalance_bull_alt, "imbalance_bull_alt")
    plot(imbalance_bear_alt, "imbalance_bear_alt")
    plot(hidden_activity_alt, "hidden_activity_alt")
    vsa_up_alt, vsa_down_alt, vsa_mid_up_alt, vsa_mid_down_alt = vsa(20, 80.0, 35.0)
    plot(vsa_up_alt, "vsa_up_alt")
    plot(vsa_down_alt, "vsa_down_alt")
    plot(vsa_mid_up_alt, "vsa_mid_up_alt")
    plot(vsa_mid_down_alt, "vsa_mid_down_alt")
    up_down_volume_ratio_alt = volumes(15)
    plot(up_down_volume_ratio_alt, "up_down_volume_ratio_alt")
    wick_score_alt, wick_signal_alt = wick(16, 25)
    plot(wick_score_alt, "wick_score_alt")
    plot(wick_signal_alt, "wick_signal_alt")
    dirty_index_alt = dirty(25)
    plot(dirty_index_alt, "dirty_index_alt")
    congestion_alt = katsanos(10, 5)
    plot(congestion_alt, "congestion_alt")
    hv_differential_alt = history(12, 40, 5)
    plot(hv_differential_alt, "hv_differential_alt")
    volatility_trigger_alt = trigger(10)
    plot(volatility_trigger_alt, "volatility_trigger_alt")
    gap_value_alt, gap_trigger_alt, gap_up_alt, gap_down_alt = gaps(False, 0.5)
    plot(gap_value_alt, "gap_value_alt")
    plot(gap_trigger_alt, "gap_trigger_alt")
    plot(gap_up_alt, "gap_up_alt")
    plot(gap_down_alt, "gap_down_alt")
    sutte_estimate_alt, sutte_low_alt, sutte_high_alt, sutte_combo_alt = sutte(5)
    plot(sutte_estimate_alt, "sutte_estimate_alt")
    plot(sutte_low_alt, "sutte_low_alt")
    plot(sutte_high_alt, "sutte_high_alt")
    plot(sutte_combo_alt, "sutte_combo_alt")
    lag_filtered_alt, lag_ema_alt = reduce_lag(35, 8.0)
    plot(lag_filtered_alt, "lag_filtered_alt")
    plot(lag_ema_alt, "lag_ema_alt")
