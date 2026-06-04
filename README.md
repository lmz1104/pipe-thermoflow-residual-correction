# Pipe Thermo-Flow Residual Correction v3

本项目是一个面向管道热流耦合问题的 **COMSOL 高保真数据 + Python 一维物理模型 + 残差修正** 建模闭环。  
当前版本为 **v3 residual correction model**，目标不是用机器学习替代物理模型，而是在一维物理模型的基础上学习其相对 COMSOL 高保真结果的系统偏差。

---

## 1. Project Overview

管道热流耦合问题中，压降 `Δp` 与出口温度 `T_out` 是两个核心指标。Python 一维模型计算快、物理含义清楚，但由于忽略径向温度梯度、入口发展段、近壁面换热差异等因素，与 COMSOL 二维轴对称模型存在偏差。

本项目采用如下技术路线：

```text
COMSOL 2D axisymmetric thermo-flow simulation
        ↓
36-case parameter sweep dataset
        ↓
Python 1D physics baseline model
        ↓
Error analysis between Python and COMSOL
        ↓
v3 residual correction model
        ↓
Leave-one-out validation
        ↓
Figures + reproducible project files
```

---

## 2. Main Idea

v3 模型的核心是残差修正：

```text
y_python = f_physics(x)
residual = y_comsol - y_python
y_v3 = y_python + residual_correction
```

在当前实现中，修正分为两部分：

### 2.1 Pressure-drop correction

```text
f_v3 = 64 / Re + K_used · D / L
Δp_v3 = f_v3 · L/D · ρu²/2
```

### 2.2 Outlet-temperature correction

```text
θ_python = (T_out_python - T_amb) / (T_in - T_amb)
T_out_v3 = T_amb + (T_in - T_amb) · θ_python ^ U_used
```

当前拟合得到：

```text
K_used = 1.667856
U_used = 2.414000
```

---

## 3. Results

当前数据集包含 36 组 COMSOL 参数扫描结果。v3 修正后，压降与出口温度误差均明显下降。

| Model | T MAE / K | T RMSE / K | Δp MAE / Pa | Δp RMSE / Pa | Δp MAPE / % |
|---|---:|---:|---:|---:|---:|
| Python baseline | 16.4688 | 17.9900 | 3.9946 | 4.9435 | 26.1501 |
| v3 correction | 2.3026 | 2.8937 | 0.3167 | 0.4847 | 1.8536 |
| v3 leave-one-out | 2.3894 | 3.0351 | 0.3395 | 0.5093 | 1.9857 |

说明：leave-one-out 指每次拿掉一组工况，用剩余 35 组拟合参数，再预测被拿掉的工况，用于检验初步泛化能力。

---

## 4. Figures

### Python baseline vs COMSOL

![fig1](figures/fig1_python_vs_comsol_dp.png)

![fig2](figures/fig2_python_vs_comsol_tout.png)

### v3 correction vs COMSOL

![fig3](figures/fig3_v3_vs_comsol_dp.png)

![fig4](figures/fig4_v3_vs_comsol_tout.png)

### Error comparison and leave-one-out validation

![fig5](figures/fig5_error_comparison.png)

![fig6](figures/fig6_leave_one_out.png)

---

## 5. Repository Structure

```text
project_v3/
│
├── code/
│   ├── python_baseline_model.py       # 1D physics baseline model
│   ├── train_v3_residual_model.py     # Train/apply v3 residual correction
│   ├── leave_one_out_validation.py    # Leave-one-out validation
│   ├── plot_v3_results.py             # Generate figures
│   ├── run_all.py                     # Run the full pipeline
│   └── README_code_usage.md
│
├── data/
│   ├── comsol_36cases.csv             # COMSOL high-fidelity dataset
│   ├── python_baseline_results.csv    # Python baseline outputs
│   ├── v3_results.csv                 # v3 corrected outputs
│   ├── v3_summary_metrics.csv         # Error summary
│   ├── v3_fitted_params.csv           # Fitted correction parameters
│   ├── v3_leaveout_predictions.csv    # LOO prediction details
│   ├── v3_leaveout_metrics.csv        # LOO summary metrics
│   └── README.md
│
├── figures/
│   ├── fig1_python_vs_comsol_dp.png
│   ├── fig2_python_vs_comsol_tout.png
│   ├── fig3_v3_vs_comsol_dp.png
│   ├── fig4_v3_vs_comsol_tout.png
│   ├── fig5_error_comparison.png
│   ├── fig6_leave_one_out.png
│   └── README.md
│
├── report/
│   └── v3_model_analysis.md           # Chinese technical report
│
├── docs/
│   └── github_upload_guide.md         # How to upload this repo to GitHub
│
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
```

---

## 6. Quick Start

### 6.1 Create environment

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

macOS / Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 6.2 Run the full pipeline

```bash
cd code
python run_all.py
```

The script will regenerate:

```text
data/python_baseline_results.csv
data/v3_results.csv
data/v3_summary_metrics.csv
data/v3_fitted_params.csv
data/v3_leaveout_predictions.csv
data/v3_leaveout_metrics.csv
figures/fig1_python_vs_comsol_dp.png
figures/fig2_python_vs_comsol_tout.png
figures/fig3_v3_vs_comsol_dp.png
figures/fig4_v3_vs_comsol_tout.png
figures/fig5_error_comparison.png
figures/fig6_leave_one_out.png
```

---

## 7. Technical Summary

本项目展示了一种面向管道热流耦合快速预测的混合建模流程。COMSOL 二维轴对称模型用于提供高保真参考数据，Python 一维物理模型用于建立快速、可解释的 baseline，v3 残差修正模型用于校正一维模型相对高保真结果的系统偏差。

从当前 36 组参数扫描结果看，v3 模型在保持物理模型简洁性的同时，显著降低了压降与出口温度预测误差。leave-one-out 结果表明，该修正方法在当前参数空间内具有初步的泛化能力。

该项目的主要特点包括：

1. 建立了从 COMSOL 数据、Python 物理模型到残差修正的完整数据链路；
2. 同时关注压降与出口温度两个典型热流耦合指标；
3. 通过误差对比和 leave-one-out 验证评估模型修正效果；
4. 将代码、数据、图像与结果文件整理为可复现的工程化项目结构。

---

## 8. Limitations and Future Work

当前项目已经完成第一轮闭环，但仍有局限：

1. 数据量仅为 36 组，结论主要适用于当前参数空间；
2. 当前 COMSOL 设置为常密度空气，尚未扩展到高压可压缩工况；
3. 温度场仍可进一步做空间分布分析，而不仅仅是出口平均温度；
4. 后续可引入 POD-ROM，将二维温度场或速度场快照降阶；
5. 可扩展更多管径、管长、速度、入口温度与环境温度组合，用于验证模型外推能力。

---

## 9. Project Status

- Full workflow tested: `python run_all.py`
- Dataset: 36 COMSOL cases
- Main version: v3 residual correction model
- Current stage: reproducible GitHub project and technical documentation
