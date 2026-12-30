"""Small deterministic contracts for strategy extraction and rejection boundaries."""

import importlib.util

import numpy as np
import pytest

from tools.local_pine.generate import generate
from tools.local_pine.parser import Blocked
from tools.local_pine.runtime import evaluate
from tools.local_pine.slicing import candidate, strategy_plan
from tools.local_pine.references import price_bands, rsi_states
from tools.validate_pine import datasets

HEAD = '//@version=6\nindicator("Extract")\n'


def test_outputs_and_omissions(tmp_path):
    source = (
        HEAD
        + """
unrelated = request.security("OTHER", "D", close)
fast = ta.sma(close, 3)
buy = ta.crossover(close, fast)
plot(fast, title="Mean", color=buy ? color.green : color.red, offset=-3)
plotshape(buy, title="Arrow", style=shape.triangleup)
alertcondition(buy, "Buy", "Message")
plot(unrelated, "Unsupported")
"""
    )
    plan = candidate(source)
    assert plan["mode"] == "partial"
    assert plan["kinds"] == {"Mean": "value", "Arrow": "marker", "Buy": "alert", "buy": "color"}
    assert "timeframe" in plan["omitted"][0][1]
    frame = datasets()["wave"]
    result = evaluate(frame, plan)
    mean = frame.close.rolling(3).mean()
    events = (frame.close > mean) & (frame.close.shift() <= mean.shift())
    assert result.Mean.equals(mean)
    for name in ("buy", "Buy", "Arrow"):
        assert result[name].equals(events)
    generate(tmp_path, 42, plan, {})
    spec = importlib.util.spec_from_file_location("pine_42", tmp_path / "pine_42.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.pine_42(*(frame[k] for k in frame)).equals(result)


def test_pure_function_and_branch():
    plan = strategy_plan(
        HEAD
        + """
n = input.int(3)
diff(float x, int length) => x - x[length]
value = if close > open
    diff(close, n)
else
    diff(open, n)
plot(value)
if value > 0
    alert("positive")
"""
    )
    frame = datasets()["wave"]
    expected = frame.close.diff(3).where(frame.close > frame.open, frame.open.diff(3))
    result = evaluate(frame, plan)
    assert result.value.equals(expected)
    assert result.iloc[:, 1].equals(expected > 0)


def test_persistent_guard():
    plan = strategy_plan(
        HEAD
        + """
var float last = na
if close > open
    last := close
plot(last)
"""
    )
    frame = datasets()["wave"]
    actual = evaluate(frame, plan)
    assert actual["last"].equals(frame.close.where(frame.close > frame.open).ffill())
    assert actual.iloc[:100].equals(evaluate(frame.iloc[:100], plan))


def test_confirmed_pivot():
    frame = datasets()["wave"].iloc[:7].copy()
    frame["high"] = [1.0, 3.0, 5.0, 5.0, 4.0, 1.0, 3.0]
    plan = strategy_plan(HEAD + 'plot(ta.pivothigh(2, 2), "Pivot", offset=-2)')
    result = evaluate(frame, plan)
    assert np.flatnonzero(result.Pivot.notna()).tolist() == [5]
    assert result.Pivot.iloc[5] == 5
    assert evaluate(frame.iloc[:5], plan).Pivot.isna().all()


def test_extra_operations():
    plan = strategy_plan(
        HEAD
        + """
plot(ta.vwma(close, 3), "weighted")
plot(ta.stoch(close, high, low, 3), "stoch")
plot(ta.roc(close, 3), "roc")
plot(ta.mom(close, 3), "mom")
plot(ta.percentrank(close, 3), "rank")
plot(ta.hma(close, 4), "hull")
"""
    )
    frame = datasets()["synthetic"]
    result = evaluate(frame, plan)
    last = frame.iloc[-3:]
    close = frame.close.iloc[-1]
    earlier = frame.close.iloc[-4]
    assert result.weighted.iloc[-1] == pytest.approx(np.average(last.close, weights=last.volume))
    assert result.stoch.iloc[-1] == pytest.approx(
        100 * (close - last.low.min()) / (last.high.max() - last.low.min())
    )
    assert result.roc.iloc[-1] == pytest.approx(100 * (close / earlier - 1))
    assert result.mom.iloc[-1] == pytest.approx(close - earlier)
    assert result["rank"].iloc[-1] == pytest.approx(100 * (frame.close.iloc[-4:-1] <= close).mean())
    assert result.hull.iloc[:4].isna().all() and np.isfinite(result.hull.iloc[4])


@pytest.mark.parametrize(
    "body",
    [
        "plot(close[-1])",
        "n = close\nplot(close[n])",
        "f(x) => f(x)\nplot(f(close))",
        'plot(request.security(syminfo.tickerid, "60", close))',
        "if close > open\n    plot(close)",
        "plot(color.green)",
        "barcolor(color.red)",
    ],
)
def test_fail_closed(body):
    with pytest.raises(Blocked):
        strategy_plan(HEAD + body)


def test_independent_states_and_bands():
    frame = datasets()["btc"]
    plan = strategy_plan(
        HEAD
        + """
r = ta.rsi(close, 14)
rsilong = r > 51
rsishort = r < 49
rsi50 = r >= 49 and r <= 51
bgcolor(rsilong ? color.green : na)
bgcolor(rsishort ? color.red : na)
bgcolor(rsi50 ? color.gray : na)
"""
    )
    assert evaluate(frame, plan).equals(rsi_states(frame))
    assert price_bands(frame).iloc[:20].isna().all().all()


def test_review_queue(tmp_path):
    import json
    from tools.local_pine.survey import review_queue

    row = dict(
        id=1,
        revision=3,
        sha256="test",
        status="consistent",
        mode="extracted",
        kinds={"alert": 1},
        notes=[],
        omitted=0,
    )
    cases = [
        row,
        dict(row, id=2, notes=["unmapped drawing or dynamic event"]),
        dict(row, id=3, mode="partial", status="partial", omitted=2),
        dict(row, id=4, status="empty_plot"),
    ]
    (tmp_path / "trial.jsonl").write_text("\n".join(map(json.dumps, cases)))
    assert review_queue(tmp_path) == {"candidate": 1, "check_events": 1, "partial": 1}
    assert len((tmp_path / "review.csv").read_text().splitlines()) == 4
