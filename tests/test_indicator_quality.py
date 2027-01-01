"""Public help, signatures and examples must follow the same registry as the browser."""

from copy import deepcopy
import inspect
import re
from pathlib import Path

import pandas as pd
import pytest

import bamboo_ta as bta
from bamboo_ta.start_here import _indicator_catalog
from tools.indicator_baselines import (
    build_call_plan,
    deterministic_ohlcv,
    encode_result,
    result_digest,
)
from tools.validate_indicator_docstrings import validate_function
from tools.validate_indicator_examples import sample_ohlcv


def test_every_public_name_is_documented_and_discoverable(capsys):
    frame = sample_ohlcv()
    accessor = frame.bta
    names = set(dir(accessor))
    accessor.help()
    listed = set(capsys.readouterr().out.splitlines())
    reference = (Path(__file__).parents[1] / "documentation/indicators.md").read_text(
        encoding="utf-8"
    )
    for group in _indicator_catalog().values():
        for name, function in group.items():
            assert re.fullmatch(r"[a-z][a-z0-9_]*", name)
            assert name in names and name in listed
            assert f"`bta.{name}` · `df.bta.{name}`" in reference
            method = getattr(accessor, name)
            assert inspect.getdoc(function) in inspect.getdoc(method), name
            assert inspect.signature(method).return_annotation is not inspect.Signature.empty, name
            errors = validate_function(Path(inspect.getfile(function)), function)
            assert not errors, (name, errors)


@pytest.mark.parametrize("name", ["is_above_value", "is_below_value", "cross_value"])
def test_frame_column_is_forwarded_to_all_routes(name):
    frame = pd.DataFrame({"close": [0.0, 0.0, 0.0], "other": [1.0, 3.0, 1.0]})
    inputs = dict(df=frame, column="other", value=2.0)
    expected = getattr(bta, name)(**inputs)
    pipeline = bta.IndicatorPipeline().add(name, **inputs)
    pipeline.run(frame, show_progress=False)
    pd.testing.assert_frame_equal(pipeline.get_result(name), expected, check_exact=True)
    pd.testing.assert_frame_equal(getattr(frame.bta, name)(**inputs), expected, check_exact=True)


def test_accessor_help_shows_signature_and_working_routes(capsys):
    frame = sample_ohlcv()
    frame.bta.help("alligator_reclaim")
    output = capsys.readouterr().out
    assert "df.bta.alligator_reclaim(" in output
    assert "jaw" in output and "pipeline.get_result" in output
    assert "high" not in inspect.signature(frame.bta.alligator_reclaim).parameters


def test_public_routes_match_the_direct_calculation_exactly():
    """Exercise actual bound methods including explicit inputs outside automatic binding."""
    source = deterministic_ohlcv()
    for group in _indicator_catalog().values():
        for name, function in group.items():
            frame = source.copy()
            plan = build_call_plan(function, frame)
            params = plan.additional_markets
            if not plan.interface_bindable:
                params = inspect.signature(function).bind(*plan.args, **plan.kwargs).arguments
            expected = result_digest(
                encode_result(function(*deepcopy(plan.args), **deepcopy(plan.kwargs)))
            )
            accessor_params = deepcopy(params)
            if name in {"simple_moving_average", "exponential_moving_average"}:
                # The public accessor has distinct historical defaults.
                accessor_params["length"] = inspect.signature(function).parameters["length"].default
            actual = getattr(frame.bta, name)(**accessor_params)
            assert result_digest(encode_result(actual)) == expected, (name, "accessor")
            pipeline = bta.IndicatorPipeline().add(name, alias="feature", **deepcopy(params))
            pipeline.run(frame, show_progress=False)
            raw = pipeline.get_result("feature")
            assert result_digest(encode_result(raw)) == expected, (name, "pipeline")
