# Pre-684d383 replay vs GitHub CSV on the 173-file list

| detector | n | mae | max_abs | spearman | n_ae_lt_1e_12 |
| --- | --- | --- | --- | --- | --- |
| IForest | 173 | 1.39009e-16 | 4.996e-16 | 1 | 173 |
| PCA | 173 | 0.00411618 | 0.06556 | 0.997086 | 104 |

IForest: no Window.convert, zscore axis=1. PCA: no Window.convert (PyPI TSB-AD==1.5
detector, which still has the `6342f12` zscore). CSV PCA was StandardScaler
without zscore (TSB-AD#97 / PR #100). 104/173 PCA rows agree to 1e-12; leftover
is that scaler gap, largest on Exathlon and SVDB.
