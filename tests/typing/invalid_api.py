import pandas as pd

import bamboo_ta as bta
from bamboo_ta.accessor import BambooTAAccessor


close = pd.Series([1.0, 2.0, 3.0])
frame = pd.DataFrame({"close": close})

bta.relative_strength_index(close, length=14)
BambooTAAccessor(frame).average_true_range(period=14)
