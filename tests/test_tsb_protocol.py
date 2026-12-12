from pathlib import Path

import pandas as pd

from telco_ad.eval.tsb_protocol import (
    SANITY_MAE_WARN,
    compare_to_published,
    load_eval_filenames,
    load_tuning_filenames,
    summarize_distribution,
    summarize_seeds,
    tsb_dataset_family,
)
from telco_ad.data.download import telco_status


def test_eval_subset_has_at_least_20_series():
    names = load_eval_filenames()
    assert len(names) >= 20
    assert all(n.endswith(".csv") for n in names)
    assert len(set(names)) == len(names)


def test_compare_to_published_mae():
    files = [
        "002_MSL_id_1_Sensor_tr_500_1st_900.csv",
        "003_MSL_id_2_Sensor_tr_883_1st_1238.csv",
        "008_MSL_id_7_Sensor_tr_656_1st_1630.csv",
    ]
    published = pd.DataFrame(
        {
            "file": files,
            "IForest": [0.12, 0.08, 0.87],
            "LOF": [0.18, 0.08, 0.24],
            "PCA": [0.13, 0.16, 0.34],
        }
    )
    ours = pd.DataFrame(
        {
            "file": files * 2,
            "detector": ["IForest"] * 3 + ["LOF"] * 3,
            "seed": [0, 0, 0, 0, 0, 0],
            "VUS-PR": [0.12, 0.09, 0.86, 0.18, 0.08, 0.25],
        }
    )
    per_file, summary = compare_to_published(ours, published=published, iforest_seed=0)
    assert len(per_file) == 6
    iforest = summary[summary["detector"] == "IForest"].iloc[0]
    assert iforest["mae"] < SANITY_MAE_WARN
    assert bool(iforest["pipeline_ok"]) is True


def test_telco_status_is_honest_when_missing():
    status = telco_status()
    assert status["doi"] == "10.21227/skpg-0539"
    if not status["available_locally"]:
        assert status["access"] == "closed"
        assert "LOGIN" in status["note"] or "login" in status["note"].lower()


def test_tuning_subset_is_disjoint_from_eval():
    eval_names = set(load_eval_filenames())
    tune_names = load_tuning_filenames()
    assert len(tune_names) >= 4
    assert all(n.endswith(".csv") for n in tune_names)
    assert set(tune_names).isdisjoint(eval_names)


def test_summarize_seeds_reports_median():
    df = pd.DataFrame(
        {
            "file": ["a.csv"] * 3,
            "dataset": ["a"] * 3,
            "detector": ["IForest"] * 3,
            "seed": [0, 42, 123],
            "VUS-PR": [0.1, 0.9, 0.2],
            "AUC-PR": [0.1, 0.9, 0.2],
            "n": [10, 10, 10],
            "n_features": [2, 2, 2],
            "protocol": ["x"] * 3,
        }
    )
    summary = summarize_seeds(df)
    assert abs(float(summary.iloc[0]["VUS-PR_median"]) - 0.2) < 1e-9
    dist = summarize_distribution(df)
    assert abs(float(dist.iloc[0]["median"]) - 0.2) < 1e-9
    assert float(dist.iloc[0]["mean"]) > float(dist.iloc[0]["median"])


def test_multi_hp_matches_tsb_ad_optimal_multi():
    from TSB_AD.HP_list import Optimal_Multi_algo_HP_dict
    from telco_ad.eval.tsb_protocol import MULTI_HP

    for det, hp in MULTI_HP.items():
        official = Optimal_Multi_algo_HP_dict[det]
        for key, value in official.items():
            assert hp[key] == value, (det, key, hp[key], value)


def test_published_reference_table_exists():
    path = Path("results/reference/tsb_ad_m_published_vus_pr.csv")
    assert path.exists()
    df = pd.read_csv(path)
    assert {"file", "IForest", "LOF", "PCA"} <= set(df.columns)
    assert len(df) >= 100


def test_tsb_dataset_family_from_filename():
    assert tsb_dataset_family("001_Genesis_id_1_Sensor_tr_4055_1st_15538.csv") == "Genesis"
    assert tsb_dataset_family("137_CreditCard_id_1_Finance_tr_500_1st_541.csv") == "CreditCard"
    assert tsb_dataset_family("139_CATSv2_id_2_Sensor_tr_5592_1st_5692.csv") == "CATSv2"
    assert tsb_dataset_family("not-a-tsb-name.csv") == "unknown"
