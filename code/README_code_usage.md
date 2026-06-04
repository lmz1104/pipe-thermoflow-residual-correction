# Code Usage

本文件夹包含 v3 项目的核心代码。

## Files

| File | Function |
|---|---|
| `python_baseline_model.py` | 生成 Python 一维物理 baseline 结果 |
| `train_v3_residual_model.py` | 读取 COMSOL 数据，拟合 v3 修正参数，输出 v3 结果 |
| `leave_one_out_validation.py` | 进行 leave-one-out 泛化验证 |
| `plot_v3_results.py` | 根据结果数据生成 6 张核心图 |
| `run_all.py` | 一键运行完整流程 |

## Recommended Command

在项目根目录安装依赖：

```bash
pip install -r requirements.txt
```

然后运行：

```bash
cd code
python run_all.py
```

## Input Data

默认读取：

```text
../data/comsol_36cases.csv
```

代码同时兼容以下文件名：

```text
../data/data.xlsx
../data/comsol_36cases.xlsx
../data/comsol_36cases.csv
../data/v3_input_data.xlsx
../data/v3_input_data.csv
```

最少需要包含：

```text
u_in
Tin
Tamb
T_out_mass 或 T_out_used 或 Tout_COMSOL
delta_p 或 delta_p_COMSOL 或 dp_comsol
```

如果缺少 `D`、`L`，代码默认使用：

```text
D = 0.02 m
L = 2.0 m
```

## Output

运行完成后会输出：

```text
../data/python_baseline_results.csv
../data/v3_results.csv
../data/v3_summary_metrics.csv
../data/v3_fitted_params.csv
../data/v3_leaveout_predictions.csv
../data/v3_leaveout_metrics.csv
../figures/fig1_python_vs_comsol_dp.png
../figures/fig2_python_vs_comsol_tout.png
../figures/fig3_v3_vs_comsol_dp.png
../figures/fig4_v3_vs_comsol_tout.png
../figures/fig5_error_comparison.png
../figures/fig6_leave_one_out.png
```
