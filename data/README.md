# Data Folder

本文件夹保存 COMSOL 高保真数据、Python baseline 结果、v3 修正结果与 leave-one-out 验证结果。

## Main Files

| File | Description |
|---|---|
| `comsol_36cases.csv` | COMSOL 二维轴对称热流耦合模型导出的 36 组高保真结果 |
| `python_baseline_results.csv` | Python 一维物理模型计算结果 |
| `v3_results.csv` | v3 残差修正模型输出结果 |
| `v3_summary_metrics.csv` | Python baseline 与 v3 correction 的总体误差对比 |
| `v3_fitted_params.csv` | v3 拟合得到的修正参数 |
| `v3_leaveout_predictions.csv` | leave-one-out 每个工况的预测明细 |
| `v3_leaveout_metrics.csv` | leave-one-out 总体指标 |
| `figure_error_metrics.csv` | 用于绘图展示的误差指标表 |
| `MANIFEST.csv` | 文件清单 |

## COMSOL Input Columns

`comsol_36cases.csv` 中核心字段包括：

```text
u_in
Tin
Tamb
T_out_mass
T_out_used
delta_p
Re
f_COMSOL
rho_used
mu_used
D_used
L_used
```

## Current Fitted Parameters

```text
K_used = 1.667856
U_used = 2.414000
```

## Current Error Summary

| Model | T MAE / K | T RMSE / K | Δp MAE / Pa | Δp RMSE / Pa | Δp MAPE / % |
|---|---:|---:|---:|---:|---:|
| Python baseline | 16.4688 | 17.9900 | 3.9946 | 4.9435 | 26.1501 |
| v3 correction | 2.3026 | 2.8937 | 0.3167 | 0.4847 | 1.8536 |
| v3 leave-one-out | 2.3894 | 3.0351 | 0.3395 | 0.5093 | 1.9857 |
