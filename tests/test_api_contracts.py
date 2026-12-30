"""Regression coverage for public call paths and pipeline scheduling."""

import re
import textwrap
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta
from bamboo_ta.strategy import IndicatorExecutionError, IndicatorPipeline
from tools.indicator_baselines import deterministic_ohlcv


@pytest.fixture
def frame():
    return deterministic_ohlcv(240)


def test_drift_weighted_reference_and_interfaces(frame):
    close = frame.close
    for drift in (1, 5):
        result = bta.relative_strength_index(close, period=7, scalar=80, drift=drift)
        assert result.first_valid_index() == close.index[drift + 6]
        for end in (15, 50, 180):
            changes = close.to_numpy()[drift : end + 1] - close.to_numpy()[: end + 1 - drift]
            weights = (6 / 7) ** np.arange(len(changes))[::-1]
            expected = 80 * (weights @ np.maximum(changes, 0)) / (weights @ np.abs(changes))
            assert result.iloc[end] == pytest.approx(expected, abs=1e-9, rel=0)
        accessor = frame.bta.relative_strength_index(length=7, drift=drift, scalar=80)
        pipeline = IndicatorPipeline().add(
            "relative_strength_index", period=7, drift=drift, scalar=80
        )
        pipeline.run(frame, show_progress=False)
        for actual in (accessor, pipeline.get_result("relative_strength_index")):
            pd.testing.assert_series_equal(actual, result, check_exact=True)
    assert not frame.bta.relative_strength_index(drift=1).equals(
        frame.bta.relative_strength_index(drift=5)
    )


@pytest.mark.parametrize("drift", [0, -1, 1.5, True])
def test_bad_drift(frame, drift):
    with pytest.raises(ValueError, match="drift"):
        frame.bta.relative_strength_index(drift=drift)


def test_append_collision_is_atomic(frame):
    frame["bb_lower"] = -42.0
    original = frame.copy()
    with pytest.raises(ValueError, match="bb_lower"):
        frame.bta.bollinger_bands(append=True)
    pd.testing.assert_frame_equal(frame, original)
    bands = frame.bta.bollinger_bands(append=True, overwrite=True)
    pd.testing.assert_frame_equal(frame[bands.columns], bands)
    frame.bta.relative_strength_index(append=True)
    with pytest.raises(ValueError, match="RSI_14"):
        frame.bta.relative_strength_index(append=True)
    frame.bta.relative_strength_index(append=True, overwrite=True, scalar=50)
    assert frame.RSI_14.max() <= 50


def test_repeated_raw_results(frame):
    name = "relative_strength_index"
    p = IndicatorPipeline().add(name, period=7).add(name, period=14)
    out = p.run(frame, show_progress=False)
    for i, period in enumerate([7, 14]):
        pd.testing.assert_series_equal(p.get_result(name, occurrence=i), out[f"RSI_{period}"])
    with pytest.raises(ValueError, match="ambiguous"):
        p.get_result(name)
    p.run(frame.drop(columns="close"), errors="collect", show_progress=False)
    with pytest.raises(KeyError):
        p.get_result(name, occurrence=0)


@pytest.mark.parametrize("parallel", [False, True])
def test_dependency_layers_and_aliases(frame, parallel):
    original = frame.copy()
    p = IndicatorPipeline()
    p.add("simple_moving_average", column="fast", length=10, alias="smooth")
    p.add("relative_strength_index", period=7, alias="fast")
    p.add("relative_strength_index", period=14, alias="slow")
    p.add("bollinger_bands", alias="bands")
    p.add("first_crossed_above_second", columns={"series1": "smooth", "series2": "slow"})
    out = p.run(frame, multiprocess=parallel, num_processes=2, show_progress=False)
    assert list(out.columns[5:8]) == ["smooth", "fast", "slow"]
    assert "bands_bb_upper" in out
    assert p.get_result("fast").name == "RSI_7"
    pd.testing.assert_series_equal(out.smooth, out.fast.rolling(10).mean(), check_names=False)
    pd.testing.assert_series_equal(
        p.get_result("first_crossed_above_second"),
        bta.first_crossed_above_second(out.smooth, out.slow),
    )
    pd.testing.assert_frame_equal(frame, original)


def test_parallel_read_generated_name(frame):
    p = IndicatorPipeline().add("relative_strength_index", period=14)
    p.add("simple_moving_average", column="RSI_14", length=10)
    p.add("simple_moving_average", length=12, alias="price_average")
    seq = p.run(frame, show_progress=False)
    parallel = p.run(frame, multiprocess=True, num_processes=2, show_progress=False)
    pd.testing.assert_frame_equal(seq, parallel, check_exact=True)
    pd.testing.assert_series_equal(seq.sma, seq.RSI_14.rolling(10).mean(), check_names=False)


def test_alias_conflicts_and_cycles(frame):
    p = IndicatorPipeline().add("simple_moving_average", column="second", alias="first")
    with pytest.raises(ValueError, match="alias"):
        p.add("relative_strength_index", alias="first")
    p.add("simple_moving_average", column="first", alias="second")
    with pytest.raises(IndicatorExecutionError, match="cycle"):
        p.run(frame, show_progress=False)
    p.add("relative_strength_index")
    assert "RSI_14" in p.run(frame, errors="collect", show_progress=False)
    assert p.summary()["failed"] == 2


def test_package_usage():
    example = bta.__doc__.split("Usage:\n", 1)[1].split("\nDocs / Reference:")[0]
    exec(textwrap.dedent(example), {})


def test_readme_tutorial(frame, monkeypatch):
    monkeypatch.setenv("PAGER", "cat")
    text = Path("README.md").read_text().split("## Quick Start", 1)[1]
    tutorial = text.split("## Indicator Categories", 1)[0]
    blocks = re.findall(r"```python\n(.*?)```", tutorial, flags=re.S)
    assert len(blocks) >= 10
    scope = {"btc_df": frame.copy(), "eth_df": frame.copy()}
    for block in blocks:
        if "# ValueError:" in block:
            with pytest.raises(ValueError):
                exec(block, scope)
        else:
            exec(block, scope)


def test_accessor_examples(frame):
    from bamboo_ta.accessor import BambooTAAccessor

    for method in [BambooTAAccessor, *vars(BambooTAAccessor).values()]:
        if not callable(method):
            continue
        scope = {"df": frame.copy(), "bta": bta, "pd": pd}
        for line in (method.__doc__ or "").splitlines():
            if line.strip().startswith(">>> "):
                exec(line.strip()[4:], scope)


def test_accessor_duplicate_inputs_outputs_and_protected_columns(frame, monkeypatch):
    original = frame.copy()
    for names in [["same", "same"], ["feature", "close"]]:
        invalid = pd.DataFrame(1.0, index=frame.index, columns=names)
        monkeypatch.setattr(frame.bta, "_resolve_indicator", lambda name: lambda: invalid)
        with pytest.raises(ValueError):
            frame.bta._call_indicator("invalid", append=True, overwrite=True)
        pd.testing.assert_frame_equal(frame, original)
    duplicate = pd.concat([frame, frame.close], axis=1)
    with pytest.raises(ValueError, match="duplicate"):
        duplicate.bta.relative_strength_index(append=True)


def test_bands_prefix_and_alias_conflict(frame):
    frame.bta.bollinger_bands(prefix="two", std=2, append=True)
    frame.bta.bollinger_bands(prefix="three", std_dev=3, append=True)
    assert (frame.three_bb_upper.dropna() > frame.two_bb_upper.dropna()).all()
    with pytest.raises(ValueError, match="std_dev"):
        frame.bta.bollinger_bands(std=2, std_dev=3)


def test_worker_failures_and_missing_inputs(frame):
    pipeline = IndicatorPipeline().add("relative_strength_index", drift=-2, alias="bad")
    pipeline.add("simple_moving_average", alias="ok")
    pipeline.add("simple_moving_average", column="bad", alias="dependent")
    pipeline.add("simple_moving_average", column="absent", alias="missing")

    def run(parallel):
        result = pipeline.run(
            frame, multiprocess=parallel, num_processes=2, errors="collect", show_progress=False
        )
        assert list(result.columns) == [*frame.columns, "ok"]
        assert pipeline.summary()["failed"] == 3
        return pipeline.get_log()

    assert run(False) == run(True)


def test_worker_payload_and_timeout(frame, monkeypatch):
    from concurrent.futures import Future
    from bamboo_ta import strategy

    sent = []

    class Pool:
        def __init__(self, max_workers):
            assert max_workers == 2

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def submit(self, func, name, kwargs):
            sent.append(kwargs)
            future = Future()
            if len(sent) == 1:
                future.set_exception(strategy.WorkerTimeout())
            else:
                future.set_result(func(name, kwargs))
            return future

    monkeypatch.setattr(strategy, "ProcessPoolExecutor", Pool)
    p = IndicatorPipeline().add("relative_strength_index", period=7)
    p.add("relative_strength_index", period=14)
    out = p.run(frame, multiprocess=True, num_processes=2, show_progress=False, errors="collect")
    assert len(sent) == 2 and all(set(task) == {"close", "period"} for task in sent)
    assert "timeout" in p.get_log()[0]["error"]
    assert "RSI_14" in out and "RSI_7" not in out
    with pytest.raises(KeyError):
        p.get_result("relative_strength_index", occurrence=0)
    assert p.get_result("relative_strength_index", occurrence=1).name == "RSI_14"


def test_named_frames_and_collision_on_second_output(frame):
    p = IndicatorPipeline().add("bollinger_bands", alias="first")
    p.add("bollinger_bands", std_dev=3, alias="second")
    result = p.run(frame, show_progress=False)
    assert list(p.get_result("first")) == ["bb_upper", "bb_middle", "bb_lower"]
    assert result.second_bb_upper.max() > result.first_bb_upper.max()
    original = frame.copy()
    result.iloc[0, 0] = -1
    pd.testing.assert_frame_equal(frame, original)
    p.remove("second")
    with pytest.raises(KeyError):
        p.get_result("first")
    assert len(p.indicators) == 1
    p.add("simple_moving_average", alias="close")
    with pytest.raises(IndicatorExecutionError, match="overwrite"):
        p.run(frame, show_progress=False)


def test_accessor_godmode_and_tuple_append(frame):
    result = frame.bta.ichimoku_cloud(append=True)
    assert result.index.equals(frame.index)
    with pytest.raises(ValueError, match="overwrite"):
        frame.bta.ichimoku_cloud(append=True)
    frame.bta.godmode(append=True)
    with pytest.raises(ValueError, match="overwrite"):
        frame.bta.godmode(append=True)
    assert frame.bta.godmode(append=True, overwrite=True) is frame
