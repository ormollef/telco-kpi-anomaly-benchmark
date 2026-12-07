from pathlib import Path

import pandas as pd

from telco_ad.eval.stats import holm_adjust, pairwise_wilcoxon_holm


ROOT = Path(__file__).resolve().parents[1]


def test_holm_matches_v011_mtad_gat_family():
    p = [0.5822249948978424, 6.16908073425293e-06, 0.353321224451065]
    adj = holm_adjust(p)
    assert adj[1] == p[1] * 3
    assert abs(adj[2] - p[2] * 2) < 1e-15
    assert abs(adj[0] - adj[2]) < 1e-15  # monotonic


def test_wilcoxon_holm_reproduces_our_runs_table():
    wide = pd.read_csv(ROOT / "results" / "our_runs_per_series.csv").set_index("file")
    cols = ["MTAD-GAT", "IForest", "LOF", "PCA"]
    got = pairwise_wilcoxon_holm(
        wide[cols],
        detectors=cols,
        holm_pairs=[("MTAD-GAT", "IForest"), ("MTAD-GAT", "LOF"), ("MTAD-GAT", "PCA")],
        family_label="MTAD-GAT vs {IForest,LOF,PCA}",
    )
    published = pd.read_csv(ROOT / "results" / "our_runs_wilcoxon.csv")
    for _, row in published.iterrows():
        match = got[(got["a"] == row["a"]) & (got["b"] == row["b"])].iloc[0]
        assert int(match["n"]) == int(row["n"])
        assert abs(match["p"] - row["p"]) < 1e-10
        if pd.notna(row["p_holm"]):
            assert abs(match["p_holm"] - row["p_holm"]) < 1e-10
