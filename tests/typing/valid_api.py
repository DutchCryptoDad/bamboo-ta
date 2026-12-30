import pandas as pd

import bamboo_ta as bta
from bamboo_ta.accessor import BambooTAAccessor


frame = pd.DataFrame(
    {
        "open": [1.0, 2.0, 3.0],
        "high": [2.0, 3.0, 4.0],
        "low": [0.5, 1.5, 2.5],
        "close": [1.5, 2.5, 3.5],
        "volume": [10.0, 11.0, 12.0],
    }
)

frame = pd.concat([frame] * 10, ignore_index=True)

rsi: pd.Series = bta.relative_strength_index(frame["close"], period=14)
bands: pd.DataFrame = bta.bollinger_bands(frame["close"], length=20, std_dev=2.0)
atr: pd.Series = BambooTAAccessor(frame).average_true_range(length=14)

pipeline = bta.IndicatorPipeline("typed-features")
pipeline.add("average_true_range", length=14)
features: pd.DataFrame = pipeline.run(frame, show_progress=False)

lagged: pd.Series = bta.relative_strength_index(frame["close"], period=14, drift=5)
BambooTAAccessor(frame).bollinger_bands(std=2.0, append=True, overwrite=True)
pipeline.add("relative_strength_index", period=7, alias="fast")
pipeline.run(frame, show_progress=False)
pipeline.get_result("relative_strength_index", occurrence=0)

safe_pipeline = bta.IndicatorPipeline(lookahead=False)
safe_pipeline.add("relative_strength_index", length=7)
safe_rsi: pd.Series = bta.relative_strength_index(
    frame["close"], length=7, lookahead=False, prefix="short"
)
safe_std: pd.Series = bta.st_dev(frame["close"], length=7, lookahead=False)
BambooTAAccessor(frame).relative_strength_index(period=7, lookahead=False, prefix="safe")
BambooTAAccessor(frame).tos_standard_deviation_all(lookahead=False)
aliases: dict[str, str] = bta.parameter_aliases(bta.relative_strength_index)
BambooTAAccessor(frame).bollinger_bands(std_dev=3, std=None)

# Exercise the NumPy reduction branches through the public research API.
interval: pd.Series = bta.research.bootstrap_metric_interval(frame["close"], metric="median")
