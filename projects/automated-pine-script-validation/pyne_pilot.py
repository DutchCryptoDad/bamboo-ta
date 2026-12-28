"""@pyne
Fixed Bamboo conventions evaluated independently by PyneCore on dense OHLCV bars.
"""
from pynecore.lib import bar_index, close, high, hl2, low, math, na, plot, script, ta
from pynecore.types import Persistent, Series


def first_ema(source: float, length: int) -> float:
    # Bamboo's legacy seed precedes the first full SMA window.
    state: Persistent[float] = na
    state = source if na(state) else state + (source - state) * (2.0 / (length + 1))
    return state


@script.indicator("Bamboo analytical pilot")
def main():
    plot(1.23456789012345, "precision")
    plot(close, "input_close")
    plot(ta.sma(close, 10), "sma")
    plot(first_ema(close, 20), "ema")
    # Normalize exponentially discounted changes by their total absolute movement.
    change = ta.change(close)
    gain: Persistent[float] = 0.0
    loss: Persistent[float] = 0.0
    if bar_index > 0:
        gain = gain * 13 / 14 + math.max(change, 0)
        loss = loss * 13 / 14 + math.max(-change, 0)
    plot(100 * gain / (gain + loss) if bar_index >= 14 and gain + loss > 0 else na, "rsi")
    span = ta.tr(True)
    average = ta.sma(span, 14)
    cumulative = ta.cum(span)
    plot(average if bar_index >= 13 else cumulative / (bar_index + 1), "atr")
    mid, upper, lower = ta.bb(close, 20, 2.0)
    plot(mid, "bb")
    plot(upper, "bb_upper")
    plot(lower, "bb_lower")

    line: Series[float] = first_ema(close, 12) - first_ema(close, 26)
    trigger = first_ema(line, 9)
    plot(line, "macd")
    plot(trigger, "macd_signal")
    plot(line - trigger, "macd_hist")

    width = 3 * first_ema(span, 19)
    cap: Persistent[float] = na
    floor_band: Persistent[float] = na
    side: Persistent[int] = 1
    if bar_index > 0 and close > cap:
        side = 1
    elif bar_index > 0 and close < floor_band:
        side = -1
    elif side > 0 and bar_index > 0:
        floor_band = math.max(floor_band, hl2 - width)
        cap = hl2 + width
    elif bar_index > 0:
        cap = math.min(cap, hl2 + width)
        floor_band = hl2 - width
    if bar_index == 0 or close > cap or close < floor_band:
        cap = hl2 + width
        floor_band = hl2 - width
    plot((floor_band if side > 0 else cap) if bar_index > 0 else na, "supertrend")
    plot(side if bar_index >= 10 else na, "direction")
    plot(floor_band if side > 0 and bar_index > 0 else na, "trend_long")
    plot(cap if side < 0 and bar_index > 0 else na, "trend_short")
    plot(cap, "trend_upper")
    plot(floor_band, "trend_lower")

    tenkan: Series[float] = (ta.highest(high, 9) + ta.lowest(low, 9)) / 2
    kijun: Series[float] = (ta.highest(high, 26) + ta.lowest(low, 26)) / 2
    cloud: Series[float] = (ta.highest(high, 52) + ta.lowest(low, 52)) / 2
    plot(tenkan if bar_index >= 8 else na, "tenkan")
    plot(kijun if bar_index >= 25 else na, "kijun")
    plot((tenkan[25] + kijun[25]) / 2 if bar_index >= 50 else na, "span_a")
    plot(cloud[25] if bar_index >= 76 else na, "span_b")

    weighted = 0.0
    mass = 0.0
    for lag in range(40):
        if lag <= bar_index:
            weight = math.exp(-lag * lag / 128.0)
            weighted += weight * close[lag]
            mass += weight
    kernel: Series[float] = weighted / mass
    slope: Series[float] = math.sign(ta.change(kernel))
    plot(kernel, "kernel")
    plot(slope if bar_index > 0 else na, "kernel_direction")
    plot(slope if bar_index > 1 and slope * slope[1] < 0 else 0, "reversal")
    plot(kernel if bar_index > 0 and slope > 0 else na, "bullish")
    plot(kernel if bar_index > 0 and slope < 0 else na, "bearish")

    # Double MACD X with all entry and divergence switches enabled.
    fast: Series[float] = first_ema(close, 5) - first_ema(close, 15)
    plot(fast, "second")
    spread = 20 * math.sqrt((upper - lower) / upper) if bar_index >= 19 and upper > 0 else 0.0
    plot(1 if spread <= first_ema(spread, 120) * 0.8 else 0, "atlas_zone")
    ceiling = ta.highest(math.max(high, close[1]), 14)
    bottom = ta.lowest(math.min(low, close[1]), 14)
    distance = ta.sma(span, 14) * 14
    chop = 100 * math.log10(distance / (ceiling - bottom)) / math.log10(14) if bar_index >= 14 else na
    plot(chop, "chop")
    plot(1 if bar_index >= 14 and chop >= 50 else 0, "chop_zone")
    peak = ta.highest(fast, 100)
    plot(peak * 1.5 / 8 if bar_index >= 99 else 0, "ploff")
    is_high = bar_index >= 4 and fast[2] > math.max(fast[4], fast[3], fast[1], fast)
    is_low = bar_index >= 4 and fast[2] < math.min(fast[4], fast[3], fast[1], fast)
    plot(fast[2] if is_high else na, "top")
    plot(fast[2] if is_low else na, "bottom")
    prior_high = ta.valuewhen(is_high, high[2], 1)
    prior_top = ta.valuewhen(is_high, fast[2], 1)
    prior_low = ta.valuewhen(is_low, low[2], 1)
    prior_bottom = ta.valuewhen(is_low, fast[2], 1)
    plot(1 if is_high and high[2] > prior_high and fast[2] < prior_top else 0, "regular_bearish_div")
    plot(1 if is_high and high[2] < prior_high and fast[2] > prior_top else 0, "hidden_bearish_div")
    plot(1 if is_low and low[2] < prior_low and fast[2] > prior_bottom else 0, "regular_bullish_div")
    plot(1 if is_low and low[2] > prior_low and fast[2] < prior_bottom else 0, "hidden_bullish_div")
    buy = ta.crossover(fast, 0.0) and line < 0 and line > line[1]
    sell = ta.crossunder(fast, 0.0) and line > 0 and line < line[1]
    counter_buy = ta.crossover(fast, line) and fast < 0
    counter_sell = ta.crossunder(fast, line) and fast > 0
    plot(1 if buy else 0, "long_trend_signal")
    plot(1 if sell else 0, "short_trend_signal")
    plot(1 if counter_buy else 0, "long_counter_signal")
    plot(1 if counter_sell else 0, "short_counter_signal")
    plot(1 if buy or counter_buy else 0, "buy_signal")
    plot(1 if sell or counter_sell else 0, "sell_signal")
