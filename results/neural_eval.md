# MTAD-GAT compact reimplementation (mean/median over seeds; not a ranking vs baselines)

| file | dataset | detector | n_seeds | VUS-PR_mean | VUS-PR_median | VUS-PR_std | AUC-PR_mean | n | n_features |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 002_MSL_id_1_Sensor_tr_500_1st_900.csv | 002_MSL_id_1_Sensor_tr_500_1st_900 | MTAD-GAT (our reimplementation, compact) | 3 | 0.2048 | 0.2064 | 0.0062 | 0.2844 | 1827 | 55 |
| 003_MSL_id_2_Sensor_tr_883_1st_1238.csv | 003_MSL_id_2_Sensor_tr_883_1st_1238 | MTAD-GAT (our reimplementation, compact) | 3 | 0.2117 | 0.2163 | 0.0138 | 0.1893 | 3535 | 55 |
| 005_MSL_id_4_Sensor_tr_855_1st_2700.csv | 005_MSL_id_4_Sensor_tr_855_1st_2700 | MTAD-GAT (our reimplementation, compact) | 3 | 0.0744 | 0.0735 | 0.0030 | 0.0540 | 3422 | 55 |
| 006_MSL_id_5_Sensor_tr_1150_1st_1250.csv | 006_MSL_id_5_Sensor_tr_1150_1st_1250 | MTAD-GAT (our reimplementation, compact) | 3 | 0.1154 | 0.1151 | 0.0007 | 0.1127 | 5054 | 55 |
| 007_MSL_id_6_Sensor_tr_980_1st_3550.csv | 007_MSL_id_6_Sensor_tr_980_1st_3550 | MTAD-GAT (our reimplementation, compact) | 3 | 0.6700 | 0.6929 | 0.0398 | 0.6467 | 3922 | 55 |
| 008_MSL_id_7_Sensor_tr_656_1st_1630.csv | 008_MSL_id_7_Sensor_tr_656_1st_1630 | MTAD-GAT (our reimplementation, compact) | 3 | 0.9318 | 0.9312 | 0.0040 | 0.8876 | 2625 | 55 |
| 009_MSL_id_8_Sensor_tr_714_1st_1390.csv | 009_MSL_id_8_Sensor_tr_714_1st_1390 | MTAD-GAT (our reimplementation, compact) | 3 | 0.0181 | 0.0155 | 0.0045 | 0.0121 | 2856 | 55 |
| 010_MSL_id_9_Sensor_tr_554_1st_1172.csv | 010_MSL_id_9_Sensor_tr_554_1st_1172 | MTAD-GAT (our reimplementation, compact) | 3 | 0.0807 | 0.0816 | 0.0045 | 0.0928 | 2217 | 55 |
| 012_MSL_id_11_Sensor_tr_539_1st_940.csv | 012_MSL_id_11_Sensor_tr_539_1st_940 | MTAD-GAT (our reimplementation, compact) | 3 | 0.4491 | 0.4552 | 0.0107 | 0.3706 | 2156 | 55 |
| 013_MSL_id_12_Sensor_tr_554_1st_1200.csv | 013_MSL_id_12_Sensor_tr_554_1st_1200 | MTAD-GAT (our reimplementation, compact) | 3 | 0.1895 | 0.1787 | 0.0260 | 0.2269 | 2218 | 55 |
| 014_MSL_id_13_Sensor_tr_1525_1st_4575.csv | 014_MSL_id_13_Sensor_tr_1525_1st_4575 | MTAD-GAT (our reimplementation, compact) | 3 | 0.4545 | 0.4544 | 0.0010 | 0.2760 | 6100 | 55 |
| 015_MSL_id_14_Sensor_tr_575_1st_1250.csv | 015_MSL_id_14_Sensor_tr_575_1st_1250 | MTAD-GAT (our reimplementation, compact) | 3 | 0.1340 | 0.1326 | 0.0063 | 0.1310 | 2303 | 55 |
| 016_MSL_id_15_Sensor_tr_500_1st_780.csv | 016_MSL_id_15_Sensor_tr_500_1st_780 | MTAD-GAT (our reimplementation, compact) | 3 | 0.4753 | 0.4753 | 0.0001 | 0.4650 | 1096 | 55 |
| 017_MSL_id_16_Sensor_tr_512_1st_1850.csv | 017_MSL_id_16_Sensor_tr_512_1st_1850 | MTAD-GAT (our reimplementation, compact) | 3 | 0.9849 | 0.9873 | 0.0127 | 0.9247 | 2049 | 55 |
| 116_TAO_id_1_Environment_tr_500_1st_3.csv | 116_TAO_id_1_Environment_tr_500_1st_3 | MTAD-GAT (our reimplementation, compact) | 3 | 0.9996 | 0.9996 | 0.0000 | 1.0000 | 10000 | 3 |
| 117_TAO_id_2_Environment_tr_500_1st_1.csv | 117_TAO_id_2_Environment_tr_500_1st_1 | MTAD-GAT (our reimplementation, compact) | 3 | 0.9999 | 0.9999 | 0.0000 | 1.0000 | 10000 | 3 |
| 118_TAO_id_3_Environment_tr_500_1st_7.csv | 118_TAO_id_3_Environment_tr_500_1st_7 | MTAD-GAT (our reimplementation, compact) | 3 | 0.9985 | 0.9985 | 0.0000 | 1.0000 | 10000 | 3 |
| 119_TAO_id_4_Environment_tr_500_1st_1.csv | 119_TAO_id_4_Environment_tr_500_1st_1 | MTAD-GAT (our reimplementation, compact) | 3 | 1.0000 | 1.0000 | 0.0000 | 1.0000 | 10000 | 3 |
| 144_SMAP_id_1_Sensor_tr_2052_1st_5300.csv | 144_SMAP_id_1_Sensor_tr_2052_1st_5300 | MTAD-GAT (our reimplementation, compact) | 3 | 0.6657 | 0.6659 | 0.0069 | 0.6638 | 8209 | 25 |
| 145_SMAP_id_2_Sensor_tr_2133_1st_5400.csv | 145_SMAP_id_2_Sensor_tr_2133_1st_5400 | MTAD-GAT (our reimplementation, compact) | 3 | 0.1689 | 0.1687 | 0.0014 | 0.1616 | 8532 | 25 |
| 146_SMAP_id_3_Sensor_tr_2128_1st_5000.csv | 146_SMAP_id_3_Sensor_tr_2128_1st_5000 | MTAD-GAT (our reimplementation, compact) | 3 | 0.2619 | 0.2266 | 0.0738 | 0.2428 | 8514 | 25 |
| 147_SMAP_id_4_Sensor_tr_2160_1st_6449.csv | 147_SMAP_id_4_Sensor_tr_2160_1st_6449 | MTAD-GAT (our reimplementation, compact) | 3 | 0.0244 | 0.0225 | 0.0034 | 0.0192 | 8640 | 25 |
| 148_SMAP_id_5_Sensor_tr_2011_1st_5060.csv | 148_SMAP_id_5_Sensor_tr_2011_1st_5060 | MTAD-GAT (our reimplementation, compact) | 3 | 0.0612 | 0.0747 | 0.0387 | 0.1148 | 8044 | 25 |
| 150_SMAP_id_7_Sensor_tr_2077_1st_5394.csv | 150_SMAP_id_7_Sensor_tr_2077_1st_5394 | MTAD-GAT (our reimplementation, compact) | 3 | 0.2064 | 0.2002 | 0.0132 | 0.2081 | 8310 | 25 |
| 151_SMAP_id_8_Sensor_tr_1971_1st_4870.csv | 151_SMAP_id_8_Sensor_tr_1971_1st_4870 | MTAD-GAT (our reimplementation, compact) | 3 | 0.0684 | 0.0678 | 0.0041 | 0.0866 | 7884 | 25 |
| 152_SMAP_id_9_Sensor_tr_2073_1st_5600.csv | 152_SMAP_id_9_Sensor_tr_2073_1st_5600 | MTAD-GAT (our reimplementation, compact) | 3 | 0.0529 | 0.0532 | 0.0036 | 0.0575 | 8294 | 25 |
