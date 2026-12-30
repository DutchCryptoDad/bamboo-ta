"""Generate local, review-only Python modules from validated instruction graphs."""

import json
from pathlib import Path

SIGNATURE = """(open_: pd.Series, high: pd.Series, low: pd.Series,
              close: pd.Series, volume: pd.Series, *, offset: int = 0,
              fillna: bool | float | str | None = None, prefix: str = "") -> pd.DataFrame"""
HEADER = '''"""Generated fixed-default candidate for local review. Do not redistribute."""
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series

'''
BODY = '''
    """Return raw plot series, including sparse marker values."""
    inputs = (open_, high, low, close, volume)
    if any(verify_series(x, 1) is None or not x.index.equals(close.index) for x in inputs):
        raise ValueError("Supply aligned nonempty OHLCV series")
    frame = pd.DataFrame(dict(zip(("open", "high", "low", "close", "volume"), inputs)))
    series, step = operations(frame, PINE_VERSION)
    with np.errstate(all="ignore"):
'''
END = """
    output = pd.DataFrame(plots)
    if np.isinf(output.to_numpy(dtype=float)).any():
        raise ValueError("Non-finite output")
    output.index = close.index
    if prefix:
        output = output.add_prefix(prefix + "_")
    return finalize_dataframe(output, offset=get_offset(offset), fillna=fillna)
"""
TEST = """
import numpy as np
import pandas as pd


def test_history():
    x = pd.Series(100 + np.sin(np.arange(320)))
    args = (x, x + 1, x - 1, x, x * 10)
    full = candidate(*args)
    assert list(full) == LABELS
    pd.testing.assert_frame_equal(candidate(*(s[:160] for s in args)), full[:160])
    pd.testing.assert_frame_equal(candidate(*args, offset=1, prefix="X"),
                                  full.shift().add_prefix("X_"))
"""


def render(sid, plan):
    """Emit only compiler-owned statements, integer references and quoted constants."""
    if type(sid) is not int or sid < 1:
        raise ValueError("Expected a positive script id")
    name = f"pine_{sid}"
    support = Path(__file__).with_name("runtime.py").read_text().split("def evaluate(")[0]
    body = [
        HEADER,
        support,
        f"def {name}{SIGNATURE}:",
        BODY.replace("PINE_VERSION", str(int(plan["version"]))),
    ]
    for i, (op, value, refs) in enumerate(plan["nodes"]):
        args = ", ".join(f"v{j}" for j in refs)
        body.append(f"        v{i} = step({op!r}, {value!r}, [{args}])")
    body.append("    plots = {")
    for title, ref in plan["outputs"].items():
        body.append(f"        {title!r}: series(v{ref}),")
    body.extend(["    }", END])
    module = "\n".join(body)
    compile(module, name, "exec")
    return module


def generate(directory, sid, plan, metadata):
    module = render(sid, plan)
    name = f"pine_{sid}"
    (directory / f"{name}.py").write_text(module)
    (directory / f"{name}.pyi").write_text(f"import pandas as pd\n\ndef {name}{SIGNATURE}: ...\n")
    (directory / f"test_{name}.py").write_text(
        f"from {name} import {name} as candidate\nLABELS = {list(plan['outputs'])!r}\n" + TEST
    )
    (directory / "plan.json").write_text(json.dumps(plan, indent=2))
    (directory / "usage.txt").write_text(
        f"Local review only. Pine v{plan['version']}. Verify source rights before reuse.\n"
        f"from {name} import {name}\n"
        f"result = {name}(bars.open, bars.high, bars.low, bars.close, bars.volume)\n"
        "Fixed defaults, dense aligned bars. Check plan.json for mapped outputs and omissions.\n"
        "Review warm-up, missing data, marker presence and first usable row before promotion.\n"
        + json.dumps(
            dict(metadata=metadata, inputs=plan["inputs"], plots=list(plan["outputs"])), indent=2
        )
    )
