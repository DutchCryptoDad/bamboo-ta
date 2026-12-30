import numpy as np
import pandas as pd

from bamboo_ta import polynomial_regression_clustering
from tools.indicator_baselines import deterministic_ohlcv


def test_quadratic_fit_and_projection_on_narrow_cluster() -> None:
    # Two disjoint price bands. Only the last 30 bars belong to the upper
    # cluster, whose exact least-squares solution is the quadratic below.
    x = np.arange(252, dtype=float)
    prices = pd.Series(
        np.where(x < 220, 10.0, 100.0 + (x - 220) ** 2 / 128),
        index=pd.date_range("2020-01-01", periods=len(x)),
    )
    result = polynomial_regression_clustering(
        prices + 1, prices - 1, k_clusters=2, project_future=3
    )
    assert result.index.equals(prices.index)
    assert result.iloc[:249].isna().all().all()
    suffix = "2_250_50_2_1_3"
    for column in ("current_cluster_fit", "fit_2"):
        np.testing.assert_allclose(
            result[f"prc_{column}_{suffix}"].iloc[249:],
            prices.iloc[249:],
            rtol=0,
            atol=1e-9,
        )
    np.testing.assert_allclose(
        result[f"prc_current_cluster_projection_{suffix}"].iloc[249:],
        100.0 + (x[249:] + 3 - 220) ** 2 / 128,
        rtol=0,
        atol=1e-9,
    )


def test_first_default_fit_matches_exact_rational_solution() -> None:
    frame = deterministic_ohlcv().iloc[:252]
    result = polynomial_regression_clustering(frame.high, frame.low)
    # Independent rational elimination on the 30 upper-cluster samples.
    actual = result["prc_fit_4_4_250_50_2_1_0"].iloc[249]
    assert abs(actual - 110.52444937236957) <= 1e-9
