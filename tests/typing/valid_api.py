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

rsi: pd.Series = bta.relative_strength_index(frame["close"], period=14)
bands: pd.DataFrame = bta.bollinger_bands(frame["close"], length=20, std_dev=2.0)
atr: pd.Series = BambooTAAccessor(frame).average_true_range(length=14)

pipeline = bta.IndicatorPipeline("typed-features")
pipeline.add("average_true_range", length=14)
features: pd.DataFrame = pipeline.run(frame, show_progress=False)
