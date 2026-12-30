"""Offline browser contracts, including the complete public catalog and code routes."""

import json
import types

import pandas as pd
import pytest

import bamboo_ta as bta
from bamboo_ta import browser, start_here
from bamboo_ta.browser import engine
from bamboo_ta.browser.presentation import Preferences, chart, export
from bamboo_ta.browser.terminal import Browser
from tools.indicator_baselines import encode_result, result_digest
from tools.research_baselines import encode, digest


@pytest.fixture(autouse=True)
def config(monkeypatch, tmp_path):
    monkeypatch.setenv("BAMBOO_TA_HOME", str(tmp_path))
    monkeypatch.delenv("BAMBOO_TA_NO_HISTORY", raising=False)


def test_all_browser_results_and_generated_examples():
    data = browser.load()
    before = data.copy()
    catalog = browser.entries()
    assert len(catalog) == 1001
    assert {e.name for e in catalog.values()} == {
        k for cat in start_here._discover_categories() for k in start_here._discover_indicators(cat)
    }
    for item in catalog.values():
        assert browser.resolve(item.key) is item
        assert item.summary and item.describe()["signature"]
        value = browser.run(item.key, data, demo=True)
        assert isinstance(engine.table(value), pd.DataFrame)
        # Execute library-generated source only, never arbitrary user text.
        env = {}
        exec(browser.code(item.key), env)
        if item.research:
            assert digest(encode(value)) == digest(encode(env["result"])), item.key
        else:
            assert result_digest(encode_result(value)) == result_digest(
                encode_result(env["result"])
            ), item.key
    pd.testing.assert_frame_equal(data, before)


@pytest.mark.parametrize(
    "query,first",
    [
        ("rsi", "relative_strength_index"),
        ("EMA", "exponential_moving_average"),
        ("macd", "macd"),
        ("double mac", "double_macd_x"),
        ("relative-strength-index", "relative_strength_index"),
        ("supertrned", "supertrend"),
    ],
)
def test_search(query, first):
    assert browser.search(query)[0].name == first


def test_discovery():
    assert "relative_strength_index" in [x.name for x in browser.search("rel str")]
    assert any(e.name == "double_macd_x" for e in browser.search("macd", "momentum"))
    assert browser.search("sideways market")
    assert all("volatility" in e.tags for e in browser.search(tags=("volatility",)))
    assert not browser.search("xyzzy12345")
    with pytest.raises(ValueError):
        browser.resolve("rel str")


@pytest.mark.parametrize(
    "name",
    ["ema", "sma", "rsi", "macd", "supertrend", "rolling_beta", "research.expected_shortfall"],
)
def test_routes(name):
    value = browser.run(name)
    for route in ["accessor", "pipeline"]:
        env = {}
        exec(browser.code(name, route), env)
        assert digest(encode(env["result"])) == digest(encode(value))


def test_alias_and_strategy():
    assert browser.run("rsi", settings={"length": 7}).equals(
        browser.run("rsi", settings={"period": 7})
    )
    with pytest.raises((TypeError, ValueError)):
        browser.run("rsi", settings={"length": 7, "period": 8})
    with pytest.raises(ValueError):
        browser.code("rsi", "freqtrade", {"offset": -1})
    with pytest.raises(ValueError):
        browser.code("expected_shortfall", "freqtrade")
    env = {}
    exec(browser.code("rsi", "freqtrade", {"length": 7}), env)
    data = browser.load()
    values = env["populate_indicators"](None, data, {})
    result = bta.relative_strength_index(data.close, period=7, lookahead=False)
    assert values[result.name].equals(result)
    with pytest.raises(ValueError):
        browser.run("rsi", settings={"fake": 1})


def test_frames(tmp_path):
    data = browser.load().iloc[:8].copy()
    data["btc"] = data.close * 2
    src = tmp_path / "ohlcv.csv"
    data.reset_index().rename(columns={"volume": "qty"}).to_csv(src, index=False)
    got = browser.load(src, columns={"volume": "qty"}, timeframe="2d")
    assert got.volume.eq(data.volume.resample("48h", origin="epoch").sum().reindex(got.index)).all()
    assert got.index.tz is not None
    with pytest.raises(ValueError):
        browser.load(src, "4h", columns={"volume": "qty"})
    with pytest.raises(ValueError):
        browser.run("rolling_beta", data)
    assert "benchmark" in browser.prepare(
        "rolling_beta", data, bindings={"benchmark": "btc"}, demo=False
    )
    data.iloc[::-1].to_csv(src)
    with pytest.raises(ValueError):
        browser.load(src)
    data.drop(data.index[3]).to_csv(src)
    assert len(browser.load(src, "2d")) < len(got)
    data.index = data.index.astype("int64")
    data.to_csv(src)
    assert len(browser.load(src)) == 8


def test_tradingview_and_closed_groups(tmp_path):
    path = tmp_path / "tv.csv"
    path.write_text(
        "time,open,high,low,close,bta_x_bta_volume\n1704067200,10,12,8,11,100\n1704070800,11,13,9,10,200\n1704074400,12,13,11,12,500\n"
    )
    df = browser.load(path, "2h")
    assert df.iloc[0].tolist() == [10, 13, 8, 10, 300] and len(df) == 1
    assert df.index[0] == pd.Timestamp("2024-01-01", tz="UTC")
    with pytest.raises(ValueError):
        browser.load("https://example.invalid/test.csv")


def test_compare_and_causality():
    data = browser.load()
    summary, pairs = browser.compare(["rsi", "rsi"], data, demo=True)
    assert summary.missing.iloc[0] == summary.missing.iloc[1]
    assert pairs.correlation.iloc[0] == pytest.approx(1)
    assert pd.isna(pairs.agreement_pct.iloc[0])
    assert engine.check_history("rsi", data, demo=True).prefix.eq("MATCH").all()
    assert (
        engine.check_history("rsi", data, {"offset": -2}, demo=True).prefix.eq("DIFFERENCE").all()
    )
    with pytest.raises(ValueError):
        browser.compare(["rsi", "expected_shortfall"], data)
    assert browser.benchmark("rsi", data, repeats=1)["peak_python_bytes"] > 0


def test_cli_and_preferences(tmp_path, capsys):
    cli = start_here.main
    with pytest.raises(SystemExit) as version:
        cli(["--version"])
    assert version.value.code == 0 and bta.__version__ in capsys.readouterr().out
    assert cli(["--search", "RSI", "--category", "momentum"]) == 0
    assert "relative_strength_index" in capsys.readouterr().out
    assert cli(["--favorite", "rsi", "--group", "BTC"]) == 0
    assert cli(["--favorites", "--group", "BTC"]) == 0
    assert "Total: 1" in capsys.readouterr().out
    assert cli(["--unfavorite", "rsi", "--group", "BTC"]) == 0
    assert cli(["--theme", "light", "--key", "favorite=z", "--info", "rsi"]) == 0
    assert (
        cli(["--run", "rsi", "--set", "length=7", "--chart", "--export", str(tmp_path / "r.csv")])
        == 0
    )
    assert (tmp_path / "r.csv").exists()
    assert cli(["--check", "rsi"]) == 0
    assert cli(["--compare", "rsi", "rsi", "--set", "2.length=10"]) == 0
    assert cli(["--run", "rsi", "--set", "invalid=7"]) == 2
    assert cli(["--run", "expected_shortfall"]) == 0
    assert cli(["--example", "rsi", "--save", str(tmp_path / "call.py")]) == 0
    state = Preferences()
    assert state.data["theme"] == "light" and state.keys["favorite"] == "z"
    assert state.data["history"] == ["RSI"] and state.data["recent"]
    assert cli(["--clear-history"]) == 0
    assert not Preferences().data["history"]


def test_export(tmp_path):
    data = pd.DataFrame({"n": [1.0, 2.0, 3.0], "label": ["<script>", "=1+2", "é"]})
    for ext in ["json", "csv", "html"]:
        export(tmp_path / f"x.{ext}", data, "<test>")
    assert json.loads((tmp_path / "x.json").read_text())["data"][0] == [1.0, "<script>"]
    assert "<script>" not in (tmp_path / "x.html").read_text()
    assert "'=1+2" in (tmp_path / "x.csv").read_text()
    with pytest.raises(FileExistsError):
        export(tmp_path / "x.csv", data, "table")
    assert "█" in chart(data)


def test_live_keyboard_and_mouse():
    c = types.SimpleNamespace(
        **{
            f"KEY_{key}": i
            for i, key in enumerate(
                "DOWN UP BACKSPACE ENTER LEFT RIGHT NPAGE PPAGE HOME END MOUSE".split(), 100
            )
        },
        A_BOLD=1,
        A_REVERSE=2,
        has_colors=lambda: False,
        curs_set=lambda *_: None,
        error=RuntimeError,
        mousemask=lambda _: None,
        ALL_MOUSE_EVENTS=1,
        BUTTON1_DOUBLE_CLICKED=4,
        getmouse=lambda: (0, 25, 4, 0, 1),
    )
    screen = types.SimpleNamespace(
        getmaxyx=lambda: (30, 125),
        keypad=lambda _: None,
        addnstr=lambda *_: None,
        erase=lambda: None,
        refresh=lambda: None,
    )
    view = Browser(screen, c, Preferences())
    for k in "/rsi":
        view.handle(k)
    assert view.items[0].name == "relative_strength_index"
    view.handle("\n")
    view.draw()
    view.handle(c.KEY_MOUSE)
    assert view.index == 1
    view.handle("f")
    assert view.items[1].key in Preferences().data["groups"]["Favorites"]
    view.handle("\x1b")
    assert len(view.items) == 1001
    assert not view.handle("q")
