import numpy as np

from telco_ad.eval.metrics import event_affiliation, pointwise_prf, vus_pr_approx
from telco_ad.eval.threshold import exponential_quantile_threshold
from telco_ad.seed import set_seed


def test_perfect_detection():
    y = np.array([0, 0, 1, 1, 0, 0])
    p = y.copy()
    m = pointwise_prf(y, p)
    assert m["f1"] == 1.0
    a = event_affiliation(y, p)
    assert a["f1"] == 1.0


def test_event_overlap_is_forgiving():
    y = np.array([0, 1, 1, 1, 0, 0, 0])
    p = np.array([0, 0, 1, 0, 0, 0, 0])
    a = event_affiliation(y, p)
    assert a["tp"] == 1
    assert a["fn"] == 0


def test_vus_ranks_better_scores_higher():
    set_seed(0)
    y = np.zeros(200, dtype=int)
    y[80:90] = 1
    good = y.astype(float) + 0.01 * np.random.randn(200)
    bad = np.random.randn(200)
    assert vus_pr_approx(y, good) > vus_pr_approx(y, bad)


def test_exponential_threshold_positive():
    scores = np.abs(np.random.default_rng(0).normal(0.1, 0.05, size=500))
    tau = exponential_quantile_threshold(scores, p=0.99)
    assert tau > 0
    assert (scores > tau).mean() < 0.2
