from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pandas as pd


@dataclass
class SeriesBundle:
    """A labelled (possibly multivariate) time series plus split metadata."""

    name: str
    values: np.ndarray  # (T,) or (T, F)
    labels: np.ndarray  # (T,) or (T, F)
    train_end: int
    feature_names: list[str] = field(default_factory=list)
    timestamps: Optional[pd.DatetimeIndex] = None
    source: str = ""
    notes: str = ""

    def __post_init__(self) -> None:
        self.values = np.asarray(self.values, dtype=float)
        self.labels = np.asarray(self.labels, dtype=int)
        if self.values.ndim == 1:
            self.values = self.values.reshape(-1, 1)
        if self.labels.ndim == 1:
            self.labels = self.labels.reshape(-1, 1)
        if not self.feature_names:
            n_feat = self.values.shape[1]
            self.feature_names = [f"f{i}" for i in range(n_feat)]
        if self.train_end <= 0 or self.train_end >= len(self.values):
            self.train_end = max(1, int(0.5 * len(self.values)))

    @property
    def n_timesteps(self) -> int:
        return int(self.values.shape[0])

    @property
    def n_features(self) -> int:
        return int(self.values.shape[1])

    @property
    def is_multivariate(self) -> bool:
        return self.n_features > 1

    def train_slice(self) -> tuple[np.ndarray, np.ndarray]:
        return self.values[: self.train_end], self.labels[: self.train_end]

    def test_slice(self) -> tuple[np.ndarray, np.ndarray]:
        return self.values[self.train_end :], self.labels[self.train_end :]

    def val_end(self, fraction: float = 0.2) -> int:
        """Last index of a time-ordered validation block taken from the train region."""
        n_val = max(1, int(self.train_end * fraction))
        return self.train_end - n_val
