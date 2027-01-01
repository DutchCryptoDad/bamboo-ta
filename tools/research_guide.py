"""Generate and execute the research catalog using only the installed package."""

import argparse
import inspect
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from bamboo_ta import research  # noqa: E402
from bamboo_ta.research import example  # noqa: E402


def render() -> str:
    """Render one complete and runnable recipe per named function."""
    lines = [
        """# Research tools

Use `bamboo_ta.research` for offline analysis. A number, a list of folds and a table
of trades cannot safely be broadcast onto a candle history. These tools therefore
use named batch results. Never use full-sample results as features on earlier candles.
Prices and rates must use consistent units. A return of 0.01 means one percent.

## Quick start

```python
import pandas as pd
import bamboo_ta as bta

df = pd.DataFrame({"returns": [-0.06, 0.03, 0.01, -0.02, 0.04]})
tail = bta.research.expected_shortfall(df.returns, confidence=0.8)
bound = df.bta.research("expected_shortfall", returns=df.returns, confidence=0.8)
outputs = bta.research.run_many({
    "loss": ("expected_shortfall", {"returns": df.returns, "confidence": 0.8}),
    "gain_pain": ("gain_to_pain_ratio", {"returns": df.returns}),
})
assert abs(tail - 0.06) < 1e-12
assert tail == bound == outputs["loss"]
```

For a function whose first input is named `data`, the accessor supplies a copy
of the frame when that argument is omitted. Pass all other inputs explicitly.
The example builder returns fresh synthetic data. Inspect the keyword arguments
and replace them with your own aligned observations. Use `help(function)` to
inspect its contract. Each recipe below runs independently.
"""
    ]
    previous = ""
    for name in sorted(research.__all__, key=lambda n: (getattr(research, n).__module__, n)):
        fn = getattr(research, name)
        if fn.__module__ != previous:
            previous = fn.__module__
            lines += [
                "## " + previous.rsplit(".", 1)[-1].title(),
                "",
                inspect.getdoc(sys.modules[previous]) or "",
                "",
            ]
        keys = example(name)
        code = f'''import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("{name}")
direct = research.{name}(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("{name}", **inputs)
batch = research.run_many({{"result": ("{name}", inputs)}})
result = batch["result"]'''
        lines += [
            f"### {name}",
            "",
            f"`{name}{inspect.signature(fn)}`",
            "",
            inspect.getdoc(fn) or "",
            "",
            "Example inputs include " + ", ".join(f"`{k}`" for k in keys) + ".",
            "",
            "```python",
            code,
            "```",
            "",
        ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    target = ROOT / "documentation/research.md"
    content = render()
    if args.check and target.read_text(encoding="utf-8") != content:
        raise SystemExit("Research guide needs regeneration")
    for block in content.split("```python\n")[1:]:
        # Execute only examples composed here from package-owned functions, never file input.
        exec(block.split("\n```")[0], {})  # noqa: S102
    if not args.check:
        target.write_text(content, encoding="utf-8")
    print(f"Verified the quick start and {len(research.__all__)} research recipes.")


if __name__ == "__main__":
    main()
