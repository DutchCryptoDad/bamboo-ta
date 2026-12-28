"""@pyne
Independent PyneCore reference for the corrected LazyBear defaults."""
from pynecore.lib import close, high, low, plot, script, ta


@script.indicator("Squeeze Momentum review")
def main():
    mean = ta.sma(close, 20)
    dev = 2.0 * ta.stdev(close, 20)
    channel = 1.5 * ta.sma(ta.tr(False), 20)
    center = (ta.highest(high, 20) + ta.lowest(low, 20) + 2 * mean) / 4
    value = ta.linreg(close - center, 20, 0)
    inside = dev < channel
    outside = dev > channel
    plot(value, "sqzmom")
    plot(1 if inside else 0, "squeeze_on")
    plot(1 if outside else 0, "squeeze_off")
    plot(0 if inside or outside else 1, "squeeze_neutral")
