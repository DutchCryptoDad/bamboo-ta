"""Discovery must distinguish comparable data from missing, rare and shifted signals."""

import numpy as np
import pandas as pd
import pytest

from tools import discover_indicators as d


def test_event_alignment_and_coverage():
    a = np.tile([0.0, 0.0, 1.0], (3, 200))
    shifted = np.roll(a, 1, axis=1)
    assert d.channel("alert", a) == "event"
    assert d.scores(a[None], shifted[None], True).item() == 0
    assert d.scores(a[None], a[None], True).item() == 1
    assert d.channel("alert", a * 0) == "rare"
    a[1, 0] = np.nan
    assert d.channel("marker", a) == "missing"


def test_redundancy_requires_all_markets_and_changes():
    x = np.random.default_rng(42).normal(size=(3, 600))
    assert d.scores(x[None], (-3 * x + 5)[None], False).item() == pytest.approx(1)
    other = x.copy()
    other[1] = np.roll(x[1], 10)
    assert d.scores(x[None], other[None], False).item() < 0.2
    trend = np.arange(600) + x
    assert d.scores(trend[None], (trend - 2 * x)[None], False).item() < 0.1


def test_same_script_outputs_never_become_peers():
    x = np.random.default_rng(17).normal(size=(3, 600))
    rows = [dict(id=1, state="replayed", prior="consistent", priority="P2", timing="unflagged")]
    d.compare(
        rows, {"base": ("value", x)}, {1: {"a": ("value", x), "b": ("value", x)}}, np.zeros_like(x)
    )
    assert all(m["peer"] is None for m in rows[0]["matches"])
    assert d.decide(rows[0]) == "sample_match"
    rows[0]["skipped"]["c"] = "missing"
    assert d.decide(rows[0]) == "incomplete_outputs"
    rows[0]["prior"] = "empty_plot"
    assert d.decide(rows[0]) == "compiler_review"


def test_blocked_and_held_records_cannot_advance():
    assert d.decide(dict(priority="hold")) == "hold"
    assert d.decide(dict(priority="P2", state="partial")) == "compiler_review"


def test_window_probe_changes_only_selected_input():
    source = (
        '// @version=5\nindicator("Example")\nlength = input.int(10)\nplot(ta.sma(close,length)+10)'
    )
    source = source.replace("// @", "//@")
    plan = d.candidate(source)
    alt, label = d.alternate(source, plan)
    assert label == "length 10->12"
    assert plan["inputs"]["length"] == 10 and alt["inputs"]["length"] == 12
    assert any(node[:2] == ("literal", 10) for node in alt["nodes"])


def test_timing_leak_blocks_replay(monkeypatch):
    def leak(bars, plan):
        return bars.shift(-1)

    monkeypatch.setattr(d, "evaluate", leak)
    with pytest.raises(ValueError, match="timing_difference"):
        d.replay({}, {}, pd.DataFrame(np.ones((1500, 5))))


def test_expansion_007_exclusions_apply_before_any_archive_lookup():
    from argparse import Namespace
    import pytest
    from tools import pine_compiler

    assert len(d.index.EXCLUDED) == 32
    assert not d.index.EXCLUDED.intersection(d.index.pinned())
    for script_id in d.index.EXCLUDED:
        assert d.index.classify({"id": script_id}, {}, {}, {}, {}) == ("excluded", "")
        with pytest.raises(ValueError, match="excluded from Bamboo TA import"):
            pine_compiler.convert(Namespace(script_id=script_id))


def test_expansion_008_revisions_are_already_ported():
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    sources = json.loads(
        (root / "projects/pine-script-indicator-expansion-008/sources.json").read_text()
    )
    ports = d.index.pinned()
    assert len(sources) == 100
    for name, source in sources.items():
        row = dict(
            id=source["script_id"], version_id=source["version_id"], actual_sha256=source["sha256"]
        )
        assert d.index.classify(row, ports, {}, {}, {}) == ("ported", name)
