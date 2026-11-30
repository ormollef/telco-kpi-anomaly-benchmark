"""Our reimplementation of MTAD-GAT (Zhao et al., ICDM 2020).

This is NOT official C-MTAD-GAT code. Malacarne et al. (arXiv 2605.00482) did not
release an implementation at the time this repository was written. We follow the
public MTAD-GAT architecture (1D conv, feature GAT, temporal GAT, GRU, forecast +
reconstruction heads) with GATv2 and a deterministic GRU autoencoder, which is the
backbone C-MTAD-GAT itself extends.

Optional timestamp context (hour, weekday) is injected via a FiLM-style modulation
of the convolution, labelled `c_mtad_gat` in result tables. Hyperparameters are
intentionally compact so a laptop can finish `reproduce.sh` in one command; they
do not match the TELCO configuration in the paper (L=577, GRU hidden=820).
"""

from __future__ import annotations

from typing import Optional

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from tqdm import tqdm


class ConvLayer(nn.Module):
    def __init__(self, n_features: int, kernel_size: int = 7) -> None:
        super().__init__()
        self.pad = nn.ConstantPad1d((kernel_size - 1) // 2, 0.0)
        self.conv = nn.Conv1d(n_features, n_features, kernel_size)
        self.relu = nn.ReLU()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x.permute(0, 2, 1)
        x = self.relu(self.conv(self.pad(x)))
        return x.permute(0, 2, 1)


class FeatureAttention(nn.Module):
    """Feature-oriented GATv2: each KPI is a node whose features are the window."""

    def __init__(self, n_features: int, window: int, dropout: float, alpha: float = 0.2) -> None:
        super().__init__()
        self.n_features = n_features
        self.window = window
        self.dropout = dropout
        self.lin = nn.Linear(2 * window, 2 * window)
        self.a = nn.Parameter(torch.empty(2 * window, 1))
        nn.init.xavier_uniform_(self.a, gain=1.414)
        self.bias = nn.Parameter(torch.zeros(n_features, n_features))
        self.act = nn.LeakyReLU(alpha)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: (B, L, F) -> nodes are features: (B, F, L)
        v = x.permute(0, 2, 1)
        b, k, _ = v.shape
        left = v.repeat_interleave(k, dim=1)
        right = v.repeat(1, k, 1)
        combo = torch.cat([left, right], dim=2).view(b, k, k, 2 * self.window)
        e = torch.matmul(self.act(self.lin(combo)), self.a).squeeze(-1) + self.bias
        attn = torch.dropout(torch.softmax(e, dim=-1), self.dropout, self.training)
        h = torch.sigmoid(torch.matmul(attn, v))
        return h.permute(0, 2, 1)


class TemporalAttention(nn.Module):
    """Time-oriented GATv2: each timestamp is a node."""

    def __init__(self, n_features: int, window: int, dropout: float, alpha: float = 0.2) -> None:
        super().__init__()
        self.n_features = n_features
        self.window = window
        self.dropout = dropout
        self.lin = nn.Linear(2 * n_features, 2 * n_features)
        self.a = nn.Parameter(torch.empty(2 * n_features, 1))
        nn.init.xavier_uniform_(self.a, gain=1.414)
        self.bias = nn.Parameter(torch.zeros(window, window))
        self.act = nn.LeakyReLU(alpha)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        b, n, _ = x.shape
        left = x.repeat_interleave(n, dim=1)
        right = x.repeat(1, n, 1)
        combo = torch.cat([left, right], dim=2).view(b, n, n, 2 * self.n_features)
        e = torch.matmul(self.act(self.lin(combo)), self.a).squeeze(-1) + self.bias
        attn = torch.dropout(torch.softmax(e, dim=-1), self.dropout, self.training)
        return torch.sigmoid(torch.matmul(attn, x))


class MTADGAT(nn.Module):
    def __init__(
        self,
        n_features: int,
        window: int,
        horizon: int = 1,
        kernel_size: int = 7,
        gru_hidden: int = 64,
        forecast_hidden: int = 64,
        recon_hidden: int = 64,
        dropout: float = 0.1,
        use_context: bool = False,
        context_dim: int = 0,
    ) -> None:
        super().__init__()
        self.n_features = n_features
        self.window = window
        self.horizon = horizon
        self.use_context = use_context and context_dim > 0
        self.conv = ConvLayer(n_features, kernel_size)
        if self.use_context:
            self.context_mlp = nn.Sequential(
                nn.Linear(context_dim, n_features * 2),
                nn.ReLU(),
                nn.Linear(n_features * 2, n_features * 2),
            )
        self.feat_gat = FeatureAttention(n_features, window, dropout)
        self.time_gat = TemporalAttention(n_features, window, dropout)
        self.gru = nn.GRU(3 * n_features, gru_hidden, batch_first=True)
        self.forecast = nn.Sequential(
            nn.Linear(gru_hidden, forecast_hidden),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(forecast_hidden, n_features * horizon),
        )
        self.recon_gru = nn.GRU(gru_hidden, recon_hidden, batch_first=True)
        self.recon_fc = nn.Linear(recon_hidden, n_features)

    def _apply_context(self, x: torch.Tensor, context: Optional[torch.Tensor]) -> torch.Tensor:
        if not self.use_context or context is None:
            return x
        gamma_beta = self.context_mlp(context.mean(dim=1))
        gamma, beta = gamma_beta.chunk(2, dim=-1)
        return x * (1.0 + gamma.unsqueeze(1)) + beta.unsqueeze(1)

    def forward(
        self, x: torch.Tensor, context: Optional[torch.Tensor] = None
    ) -> tuple[torch.Tensor, torch.Tensor]:
        h = self.conv(x)
        h = self._apply_context(h, context)
        fused = torch.cat([h, self.feat_gat(h), self.time_gat(h)], dim=-1)
        _, h_end = self.gru(fused)
        h_end = h_end[-1]
        forecast = self.forecast(h_end).view(-1, self.horizon, self.n_features)
        repeated = h_end.unsqueeze(1).repeat(1, self.window, 1)
        recon, _ = self.recon_gru(repeated)
        recon = self.recon_fc(recon)
        return forecast, recon


def _sliding_windows(
    values: np.ndarray,
    window: int,
    horizon: int,
    stride: int = 1,
    context: Optional[np.ndarray] = None,
) -> tuple[np.ndarray, np.ndarray, Optional[np.ndarray]]:
    t = values.shape[0]
    xs, ys, cs = [], [], []
    last = t - window - horizon + 1
    for start in range(0, max(0, last), stride):
        end = start + window
        xs.append(values[start:end])
        ys.append(values[end : end + horizon])
        if context is not None:
            cs.append(context[start:end])
    if not xs:
        raise ValueError("Series too short for the chosen window/horizon.")
    x = np.stack(xs).astype(np.float32)
    y = np.stack(ys).astype(np.float32)
    c = np.stack(cs).astype(np.float32) if cs else None
    return x, y, c


def _minmax_fit(train: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    lo = train.min(axis=0)
    hi = train.max(axis=0)
    span = np.where(hi - lo < 1e-8, 1.0, hi - lo)
    return lo, span


def _minmax_apply(x: np.ndarray, lo: np.ndarray, span: np.ndarray) -> np.ndarray:
    return (x - lo) / span


def _device() -> torch.device:
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def train_mtad_gat(
    train_values: np.ndarray,
    cfg: dict,
    val_values: Optional[np.ndarray] = None,
    train_context: Optional[np.ndarray] = None,
    val_context: Optional[np.ndarray] = None,
    seed: int = 42,
    verbose: bool = True,
) -> tuple[MTADGAT, dict]:
    torch.manual_seed(seed)
    window = int(cfg.get("window", 32))
    horizon = int(cfg.get("horizon", 1))
    stride = int(cfg.get("stride", 1))
    n_features = train_values.shape[1]
    context_dim = 0 if train_context is None else train_context.shape[1]
    model = MTADGAT(
        n_features=n_features,
        window=window,
        horizon=horizon,
        kernel_size=int(cfg.get("kernel_size", 7)),
        gru_hidden=int(cfg.get("gru_hidden", 64)),
        forecast_hidden=int(cfg.get("forecast_hidden", 64)),
        recon_hidden=int(cfg.get("recon_hidden", 64)),
        dropout=float(cfg.get("dropout", 0.1)),
        use_context=bool(cfg.get("use_context", False)),
        context_dim=context_dim,
    )
    device = _device()
    model.to(device)
    x, y, c = _sliding_windows(train_values, window, horizon, stride, train_context)
    tensors = [torch.from_numpy(x), torch.from_numpy(y)]
    if c is not None:
        tensors.append(torch.from_numpy(c))
    g = torch.Generator()
    g.manual_seed(int(seed))
    loader = DataLoader(
        TensorDataset(*tensors),
        batch_size=int(cfg.get("batch_size", 64)),
        shuffle=True,
        generator=g,
    )
    opt = torch.optim.Adam(model.parameters(), lr=float(cfg.get("lr", 1e-3)))
    gamma = float(cfg.get("gamma_recon", 1.0))
    epochs = int(cfg.get("epochs", 8))
    model.train()
    history = []
    for epoch in range(epochs):
        losses = []
        for batch in loader:
            xb, yb = batch[0].to(device), batch[1].to(device)
            cb = batch[2].to(device) if len(batch) > 2 else None
            forecast, recon = model(xb, cb)
            loss_f = torch.sqrt(torch.mean((forecast - yb) ** 2) + 1e-8)
            loss_r = torch.sqrt(torch.mean((recon - xb) ** 2) + 1e-8)
            loss = loss_f + gamma * loss_r
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            losses.append(float(loss.item()))
        history.append(float(np.mean(losses)))
        if verbose:
            tqdm.write(f"mtad-gat epoch {epoch + 1}/{epochs} loss={history[-1]:.4f}")
    model.eval()
    extras = {"train_loss": history, "device": str(device)}
    if val_values is not None and len(val_values) > window + horizon:
        extras["val_scores"] = score_mtad_gat(model, val_values, cfg, context=val_context)
    return model, extras


@torch.no_grad()
def score_mtad_gat(
    model: MTADGAT,
    values: np.ndarray,
    cfg: dict,
    context: Optional[np.ndarray] = None,
) -> np.ndarray:
    device = next(model.parameters()).device
    window = int(cfg.get("window", 32))
    horizon = int(cfg.get("horizon", 1))
    x, y, c = _sliding_windows(values, window, horizon, stride=1, context=context)
    loader = DataLoader(
        TensorDataset(
            torch.from_numpy(x),
            torch.from_numpy(y),
            *([torch.from_numpy(c)] if c is not None else []),
        ),
        batch_size=int(cfg.get("batch_size", 64)),
        shuffle=False,
    )
    t, f = values.shape
    rec_sum = np.zeros((t, f), dtype=np.float64)
    rec_cnt = np.zeros((t, f), dtype=np.float64)
    fc_sum = np.zeros((t, f), dtype=np.float64)
    fc_cnt = np.zeros((t, f), dtype=np.float64)
    start = 0
    model.eval()
    for batch in loader:
        xb = batch[0].to(device)
        yb = batch[1].to(device)
        cb = batch[2].to(device) if len(batch) > 2 else None
        forecast, recon = model(xb, cb)
        rec_err = ((recon - xb) ** 2).cpu().numpy()
        fc_err = ((forecast - yb) ** 2).cpu().numpy()
        bsz = xb.size(0)
        for i in range(bsz):
            s = start + i
            rec_sum[s : s + window] += rec_err[i]
            rec_cnt[s : s + window] += 1
            fc_sum[s + window : s + window + horizon] += fc_err[i]
            fc_cnt[s + window : s + window + horizon] += 1
        start += bsz
    rec = rec_sum / np.maximum(rec_cnt, 1)
    fc = fc_sum / np.maximum(fc_cnt, 1)
    combined = 0.5 * (rec + fc)
    combined[rec_cnt + fc_cnt == 0] = combined[rec_cnt + fc_cnt > 0].mean() if (rec_cnt + fc_cnt > 0).any() else 0.0
    return combined.mean(axis=1).astype(np.float64)


def build_time_context(n: int, timestamps=None) -> np.ndarray:
    """Hour-of-day and weekday as [0,1] features. Falls back to cyclic index."""
    if timestamps is not None:
        hour = timestamps.hour.to_numpy() / 23.0
        dow = timestamps.dayofweek.to_numpy() / 6.0
        return np.stack([hour, dow], axis=1).astype(np.float32)
    t = np.arange(n)
    hour = ((t % (24 * 12)) / (24 * 12 - 1)).astype(np.float32)  # 5-min cadence default
    dow = (((t // (24 * 12)) % 7) / 6.0).astype(np.float32)
    return np.stack([hour, dow], axis=1)


# Re-export scaling helpers for the pipeline.
minmax_fit = _minmax_fit
minmax_apply = _minmax_apply
