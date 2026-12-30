"""Archive provenance and engine integration checks for dev."""

import json

import pandas as pd
import pytest

from tools import validate_tradingview as tv
from tools import expansion_002_reference as second
from tools.expansion_003_reference import CASES, market


@pytest.mark.parametrize("batch", ["002", "003"])
def test_reference_settings_match_archive(batch):
    source = tv.ROOT / f"projects/pine-script-indicator-expansion-{batch}/sources.json"
    archived = json.loads(source.read_text())
    cases = second.CASES if batch == "002" else CASES
    assert set(archived) == set(cases)
    for name, case in cases.items():
        assert case == {key: archived[name][key] for key in case}


def test_source_versions():
    from tools.expansion_reference import CASES
    from tools.validate_expansion_001 import PROJECT

    sources = json.loads((PROJECT / "sources.json").read_text())
    assert set(sources) == set(CASES)
    for name in CASES:
        assert sources[name]["license"] == "MPL-2.0"
        assert len(bytes.fromhex(sources[name]["sha256"])) == 32


@pytest.mark.skipif(
    not (tv.ROOT / ".pine-env/python/bin/python").is_file(), reason="Optional PyneCore"
)
def test_independent_engine():
    from tools.validate_expansion_002 import engine

    data = second.market()
    expected = engine(data, tv.ROOT / ".pine-env/python/bin/python")
    for name, case in second.CASES.items():
        for suffix, params in (("", {}), ("_alt", case["alternate"])):
            actual = tv.calculate(name, data, params)
            for k in case["outputs"]:
                result = tv.compare(
                    expected[k + suffix],
                    actual[k],
                    profile="external",
                    new_indicator=True,
                    decimals=12,
                    exact=k in case["signals"],
                )
                assert result["status"] == "MATCH", (name, k, result)


def test_native_study_scope():
    from tools.validate_expansion_003 import studies

    packs = studies()
    assert len(packs) == 6
    settings = [s for pack in packs.values() for s in pack["cases"]]
    assert len(settings) == 102
    assert {s["id"] for s in settings if not s["params"]} == set(CASES)
    assert all(s["new_indicator"] and s["decimals"] == 12 for s in settings)


def test_study_roundtrip_does_not_certify_native_parity(tmp_path):
    """Test CSV transport using fixture values only. Never count them as V4."""
    from tools.validate_expansion_003 import read_batch, studies

    packs = studies()
    bars = market().iloc[:40]
    for key, pack in packs.items():
        prefix = pack["context"]["prefix"]
        columns = {
            prefix + output: 0.0 for case in pack["cases"] for output in case["outputs"].values()
        }
        columns.update(
            {
                prefix + "bta_volume": bars.volume,
                prefix + "bta_bar": range(len(bars)),
                prefix + "bta_precision": 1.234567891234,
            }
        )
        frame = bars.drop(columns="volume").join(pd.DataFrame(columns, index=bars.index))
        path = tmp_path / (key + ".csv")
        frame.to_csv(path, index_label="time")
        _, data = read_batch(path, packs, "1D")
        assert list(data) == [key]
        assert len(data[key]) == len(bars) - 1
        assert data[key].attrs["export_decimals"] == 12
        frame.iloc[1:].to_csv(path, index_label="time")
        with pytest.raises(ValueError, match="Incomplete history"):
            read_batch(path, packs, "1D")
