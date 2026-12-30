"""Offline v2 language and numerical contracts."""

import importlib.util
import statistics

import numpy as np
import pandas as pd
import pytest

from tools.local_pine.generate import generate
from tools.local_pine.parser import Blocked, compile_source
from tools.local_pine.runtime import evaluate
from tools.local_pine.references import directional, fibonacci, macd, wave, williams
from tools.validate_pine import datasets

HEADER = '//@version=6\nindicator("Offline")\n'


def run(body, n=100):
    data = datasets()["wave"].iloc[:n]
    return evaluate(data, compile_source(HEADER + body)), data


def test_typed_inputs_and_switch():
    result, bars = run("""
const string group = "View"
string method = input.string("Mean", "Method", ["Mean", "Close"], group=group)
color ink = input.color(color.green)
float value = switch method
    "Mean" => ta.sma(close, 3)
    "Close" => close
plot(value, "Price", ink, offset=0)
plot(method == "Mean" ? high : low, "Selected")
""")
    assert result.Price.equals(bars.close.rolling(3).mean())
    assert result.Selected.equals(bars.high)


def test_tuple_macd_and_bands():
    result, bars = run("""
[base, top, bottom] = ta.bb(close, 10, 2)
[m, s, h] = ta.macd(close, 12, 26, 9)
[_, upper, _] = ta.kc(close, 10, 1)
plot(top, "Top")
plot(h, "Histogram")
plot(upper, "Channel")
""")
    windows = list(bars.close)[-10:]
    assert result.Top.iloc[-1] == pytest.approx(
        statistics.mean(windows) + 2 * statistics.pstdev(windows), abs=1e-9
    )
    assert result.Channel.notna().sum() == len(bars) - 10
    assert result.Histogram.first_valid_index() == bars.index[33]

    def seeded(series, length):
        valid = series.dropna()
        inputs = valid.iloc[length - 1 :].copy()
        inputs.iloc[0] = statistics.mean(valid.iloc[:length])
        return inputs.ewm(span=length, adjust=False).mean().reindex(series.index)

    line = seeded(bars.close, 12) - seeded(bars.close, 26)
    np.testing.assert_allclose(result.Histogram, line - seeded(line, 9), atol=1e-9, rtol=0)
    legacy = (
        HEADER.replace("version=6", "version=5")
        + """
[m, s, h] = ta.macd(close, 12, 26, 9)
plot(h, "Histogram")
"""
    )
    result = evaluate(bars, compile_source(legacy))

    def ema(n):
        return bars.close.ewm(span=n, adjust=False).mean()

    line = ema(12) - ema(26)
    np.testing.assert_allclose(
        result.Histogram, line - line.ewm(span=9, adjust=False).mean(), atol=1e-9, rtol=0
    )


def test_chart_security():
    result, bars = run("""
res = input.timeframe("60", options=["60", "D"])
period = input.bool(true)
tf = period ? timeframe.period : res
plot(request.security(syminfo.tickerid, tf, close), "Price")
""")
    assert result.Price.equals(bars.close)


@pytest.mark.parametrize(
    "snippet",
    [
        'plot(request.security(syminfo.tickerid, "60", close))',
        'plot(request.security("OTHER", timeframe.period, close))',
        "plot(request.security(syminfo.tickerid, timeframe.period, close, lookahead=true))",
        "plot(input.color(color.red))",
        "plot(ta.macd(close, 12, 26, 9))",
        "[a, b, b] = ta.bb(close, 3, 1)\nplot(a)",
        "var float x = 0\nx := x[2] + close\nplot(x)",
        "var float x = 0\nx := ta.ema(x, 3)\nplot(x)",
        "var float x = 0\nx := x + 1\nx := x + 1\nplot(x)",
        "var float x = 0\ny = x\nx := x + 1\nplot(y)",
        "plot(close, offset=-1)",
    ],
)
def test_unsupported(snippet):
    with pytest.raises(Blocked):
        compile_source(HEADER + snippet)


def test_feedback_generation(tmp_path):
    source = (
        HEADER
        + """
var float sum = 2.0
sum := sum + close
smooth = 0.0
smooth := nz(smooth[1]) * 0.75 + close
plot(sum, "Total")
plot(smooth, "Smoothed")
"""
    )
    plan = compile_source(source)
    frame = datasets()["wave"]
    result = evaluate(frame, plan)
    expected = []
    value = 0
    for x in frame.close:
        value = value * 0.75 + x
        expected.append(value)
    np.testing.assert_allclose(result.Smoothed, expected, atol=1e-9, rtol=0)
    np.testing.assert_allclose(result.Total, 2 + frame.close.cumsum(), atol=1e-9, rtol=0)
    assert result.iloc[:37].equals(evaluate(frame.iloc[:37], plan))
    assert result.equals(evaluate(frame, compile_source(source, False)))
    generate(tmp_path, 42, plan, {})
    spec = importlib.util.spec_from_file_location("pine_42", tmp_path / "pine_42.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.pine_42(*(frame[k] for k in frame)).equals(result)


def test_population_stability():
    data = datasets()["btc"]
    result = evaluate(
        data,
        compile_source(
            HEADER
            + """
[b, u, d] = ta.bb(close, 100, 2)
plot(u, "Upper")
"""
        ),
    )
    np.testing.assert_allclose(result.Upper, fibonacci(data).Upper, atol=1e-9, rtol=0)


def test_scalar_references():
    frame = pd.DataFrame(dict(high=[5.0, 8.0], low=[3.0, 6.0], close=[4.0, 7.0]))
    assert directional(frame)["DI+"].iloc[0] == 100
    assert williams(frame).iloc[0, 0] == 25
    assert wave(frame).wt1.iloc[1] == pytest.approx(11 / 0.03)
    assert macd(frame).MACD.isna().all()


def test_snapshot_comparison(tmp_path):
    import json
    from tools.local_pine.survey import compare_trials

    a, b = tmp_path / "before", tmp_path / "after"
    row = dict(id=1, revision=2, sha256="test", status="consistent")
    a.write_text(json.dumps(row))
    b.write_text(json.dumps(dict(row, status="blocked")))
    assert compare_trials(a, b)["lost"] == [1]
    b.write_text(json.dumps(dict(row, revision=3)))
    with pytest.raises(ValueError):
        compare_trials(a, b)


@pytest.mark.parametrize("profile", ["mathematical", "external"])
def test_new_reference_policy(profile):
    from tools.validate_tradingview import compare

    source = pd.Series([3.12349876, -3.12349876, 3.12349999, np.nan, 0.0000999])
    values = pd.Series([3.12345678, -3.12345678, 3.12350001, 0.0, 0.0001])
    opts = dict(profile=profile, decimals=4, new_indicator=True)
    metric = compare(source, values, **opts)
    assert metric["positions"] == [2, 3, 4]
    assert metric["strict_differences"] == 5 and metric["accepted_by_prefix"] == 2
    assert compare(source[:2], values[:2], **opts)["status"] == "MATCH"
    assert compare(source, values, exact=True, **opts)["differences"] == 5
    assert compare(source, values, profile=profile, decimals=16)["differences"] == 5
    assert compare(source, values, profile="regression", new_indicator=True)["differences"] == 5
    opts["decimals"] = 3
    assert compare(source[:2], values[:2], **opts)["status"] == "INSUFFICIENT_PRECISION"
    with pytest.raises(ValueError):
        compare(source, values, profile=profile, new_indicator="false")


def test_switch_resets_choice_and_rejects_missing_case():
    selector = 'string method = input.string("Other", "Method")\n'
    result, bars = run(
        selector
        + """
float first = switch method
    "Other" => low
float second = switch method
    "High" => high
    => close
plot(first, "First")
plot(second, "Second")
"""
    )
    assert result.First.equals(bars.low)
    assert result.Second.equals(bars.close)
    with pytest.raises(Blocked, match="unmatched switch"):
        run(selector + 'float result = switch method\n    "High" => high\nplot(result)')
