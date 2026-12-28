"""Run a reviewed Pyne script with an isolated development interpreter."""
import json
import math
import sys
from importlib.metadata import version
from pathlib import Path

from pynecore.core.script_runner import ScriptRunner
from pynecore.core.syminfo import SymInfo
from pynecore.types.ohlcv import OHLCV

data = json.load(sys.stdin)
info = SymInfo(prefix="LOCAL", ticker="FIXTURE", currency="USDT", basecurrency="BTC",
               description="Offline test", period=data["period"], type="crypto",
               mintick=0.01, pricescale=100, minmove=1, pointvalue=1.0, mincontract=0.00001,
               timezone="UTC", volumetype="base", opening_hours=[], session_starts=[], session_ends=[])
bars = [OHLCV(*row) for row in data["rows"]]
runner = ScriptRunner(Path("study.py").resolve(), bars, info, last_bar_index=len(bars)-1)
rows = []
for candle, values in runner.run_iter():
    rows.append([candle.timestamp, {k: None if v is None or math.isnan(float(v)) else float(v)
                                    for k, v in values.items()}])
print(json.dumps(dict(version=version("pynesys-pynecore"), rows=rows), allow_nan=False))
