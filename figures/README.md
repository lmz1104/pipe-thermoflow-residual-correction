# Figures Folder

本文件夹保存 v3 项目的 6 张核心图，构成完整的结果证据链：

```text
Python baseline error
        ↓
v3 correction performance
        ↓
error comparison
        ↓
leave-one-out validation
```

## Figure List

| Figure | Meaning |
|---|---|
| `fig1_python_vs_comsol_dp.png` | Python baseline 压降结果与 COMSOL 压降结果对比 |
| `fig2_python_vs_comsol_tout.png` | Python baseline 出口温度与 COMSOL 出口温度对比 |
| `fig3_v3_vs_comsol_dp.png` | v3 修正后压降结果与 COMSOL 对比 |
| `fig4_v3_vs_comsol_tout.png` | v3 修正后出口温度与 COMSOL 对比 |
| `fig5_error_comparison.png` | Python baseline 与 v3 correction 的总体误差对比 |
| `fig6_leave_one_out.png` | leave-one-out 验证中每个 case 的出口温度绝对误差 |

## Regenerate Figures

```bash
cd code
python plot_v3_results.py
```

或者完整重跑：

```bash
cd code
python run_all.py
```

## Suggested Explanation

- `fig1` 和 `fig2`：说明原始一维物理模型与 COMSOL 存在系统偏差；
- `fig3` 和 `fig4`：说明 v3 修正后结果更接近 COMSOL；
- `fig5`：量化展示 v3 相比 baseline 的误差下降；
- `fig6`：说明 v3 在当前 36 组参数空间内具有初步泛化能力。
