# -*- coding: utf-8 -*-
"""
plot_v3_results.py

作用：
根据 project_v3/data 中的数据生成 v3 阶段 6 张核心图。

输入：
    ../data/v3_results.csv
    ../data/v3_leaveout_predictions.csv    可选
    ../data/v3_leaveout_metrics.csv        可选

输出：
    ../figures/fig1_python_vs_comsol_dp.png
    ../figures/fig2_python_vs_comsol_tout.png
    ../figures/fig3_v3_vs_comsol_dp.png
    ../figures/fig4_v3_vs_comsol_tout.png
    ../figures/fig5_error_comparison.png
    ../figures/fig6_leave_one_out.png

运行方式：
    cd project_v3/code
    python plot_v3_results.py

说明：
fig1-fig5 依赖 v3_results.csv。
fig6 优先使用 v3_leaveout_predictions.csv。
如果没有 v3_leaveout_predictions.csv，则自动使用 v3_leaveout_metrics.csv。
因此你现在只有 v3_leaveout_metrics.csv 也可以生成 fig6。
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# =========================
# 1. 基础误差函数
# =========================

def mae(x) -> float:
    x = np.asarray(x, dtype=float)
    return float(np.nanmean(np.abs(x)))


def rmse(x) -> float:
    x = np.asarray(x, dtype=float)
    return float(np.sqrt(np.nanmean(x ** 2)))


def mape(pred, true) -> float:
    pred = np.asarray(pred, dtype=float)
    true = np.asarray(true, dtype=float)
    mask = np.abs(true) > 1e-12
    if not np.any(mask):
        return float("nan")
    return float(np.nanmean(np.abs((pred[mask] - true[mask]) / true[mask])) * 100.0)


# =========================
# 2. 通用绘图函数
# =========================

def scatter_with_ideal(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    xlabel: str,
    ylabel: str,
    title: str,
    out_path: Path,
) -> None:
    """
    画预测值 vs COMSOL 参考值散点图，并添加 y=x 理想线。
    """
    plt.figure(figsize=(6.8, 5.4))
    plt.scatter(df[x_col], df[y_col], alpha=0.85)

    values = pd.concat([df[x_col], df[y_col]], axis=0).astype(float)
    vmin = float(np.nanmin(values))
    vmax = float(np.nanmax(values))
    pad = 0.05 * (vmax - vmin) if vmax > vmin else 1.0

    plt.plot(
        [vmin - pad, vmax + pad],
        [vmin - pad, vmax + pad],
        linestyle="--",
        label="ideal y=x",
    )

    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.title(title)
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    plt.close()


def make_error_comparison(df: pd.DataFrame, out_path: Path) -> pd.DataFrame:
    """
    生成 fig5：Python baseline 与 v3 的总体误差对比图。
    同时返回 metrics 表。
    """
    metrics = pd.DataFrame([
        {
            "model": "Python baseline",
            "T_MAE_K": mae(df["Tout_python"] - df["Tout_comsol"]),
            "T_RMSE_K": rmse(df["Tout_python"] - df["Tout_comsol"]),
            "T_MAPE_pct": mape(df["Tout_python"], df["Tout_comsol"]),
            "dp_MAE_Pa": mae(df["dp_python"] - df["dp_comsol"]),
            "dp_RMSE_Pa": rmse(df["dp_python"] - df["dp_comsol"]),
            "dp_MAPE_pct": mape(df["dp_python"], df["dp_comsol"]),
        },
        {
            "model": "v3 correction",
            "T_MAE_K": mae(df["Tout_v3"] - df["Tout_comsol"]),
            "T_RMSE_K": rmse(df["Tout_v3"] - df["Tout_comsol"]),
            "T_MAPE_pct": mape(df["Tout_v3"], df["Tout_comsol"]),
            "dp_MAE_Pa": mae(df["dp_v3"] - df["dp_comsol"]),
            "dp_RMSE_Pa": rmse(df["dp_v3"] - df["dp_comsol"]),
            "dp_MAPE_pct": mape(df["dp_v3"], df["dp_comsol"]),
        },
    ])

    # 当前图用于快速展示：温度 MAE 和压降 MAPE 放在同一张图里
    plot_df = metrics.set_index("model")[["T_MAE_K", "dp_MAPE_pct"]]

    ax = plot_df.plot(kind="bar", figsize=(7.8, 5.2), rot=0)
    ax.set_ylabel("Error metric")
    ax.set_title("fig5 error comparison: Python baseline vs v3")
    ax.grid(True, axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    plt.close()

    return metrics


# =========================
# 3. fig6 生成函数：已经集成到本脚本
# =========================

def make_fig6_from_predictions(data_dir: Path, fig_dir: Path) -> bool:
    """
    优先方式：
    如果存在 v3_leaveout_predictions.csv，则画逐 case 的 leave-one-out 误差图。

    需要的列：
    - case_id
    - Tout_loo_abs_error_K

    如果没有 Tout_loo_abs_error_K，但有 Tout_loo_v3 和 Tout_comsol，
    则自动计算绝对误差。
    """
    pred_path = data_dir / "v3_leaveout_predictions.csv"
    if not pred_path.exists():
        return False

    df = pd.read_csv(pred_path)

    if "case_id" not in df.columns:
        df["case_id"] = np.arange(1, len(df) + 1)

    if "Tout_loo_abs_error_K" in df.columns:
        err_col = "Tout_loo_abs_error_K"
    elif "T_abs_error_K" in df.columns:
        err_col = "T_abs_error_K"
    elif "Tout_abs_error_v3" in df.columns:
        err_col = "Tout_abs_error_v3"
    elif {"Tout_loo_v3", "Tout_comsol"}.issubset(df.columns):
        df["Tout_loo_abs_error_K"] = (df["Tout_loo_v3"] - df["Tout_comsol"]).abs()
        err_col = "Tout_loo_abs_error_K"
    else:
        raise KeyError(
            "v3_leaveout_predictions.csv 中找不到可用于 fig6 的温度误差列。"
        )

    x = np.arange(len(df))
    labels = df["case_id"].astype(str).to_numpy()

    plt.figure(figsize=(10.0, 5.4))
    plt.bar(x, df[err_col])
    plt.xticks(x, labels, rotation=90)
    plt.xlabel("case_id")
    plt.ylabel("Leave-one-out absolute error of T_out (K)")
    plt.title("fig6 leave-one-out validation: T_out absolute error")
    plt.grid(True, axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(fig_dir / "fig6_leave_one_out.png", dpi=300)
    plt.close()

    print("fig6 已使用 v3_leaveout_predictions.csv 生成。")
    return True


def make_fig6_from_metrics(data_dir: Path, fig_dir: Path) -> bool:
    """
    兼容方式：
    如果没有 v3_leaveout_predictions.csv，但存在 v3_leaveout_metrics.csv，
    则使用 validation split 的 T_MAE_K 画 fig6。

    这适合你当前已有的 3 case 留出验证：
    - Test1_leave_u2
    - Test2_leave_u4
    - Test3_leave_Tin370
    """
    metrics_path = data_dir / "v3_leaveout_metrics.csv"
    if not metrics_path.exists():
        return False

    df = pd.read_csv(metrics_path)

    required = {"case", "split", "model", "T_MAE_K"}
    missing = required - set(df.columns)
    if missing:
        raise KeyError(f"v3_leaveout_metrics.csv 缺少必要列：{missing}")

    val = df[df["split"].astype(str).str.lower() == "validation"].copy()
    if len(val) == 0:
        raise ValueError("v3_leaveout_metrics.csv 中没有 split=validation 的行。")

    pivot = val.pivot(index="case", columns="model", values="T_MAE_K")

    preferred_order = ["Test1_leave_u2", "Test2_leave_u4", "Test3_leave_Tin370"]
    ordered_index = [x for x in preferred_order if x in pivot.index]
    ordered_index += [x for x in pivot.index if x not in ordered_index]
    pivot = pivot.loc[ordered_index]

    ax = pivot.plot(kind="bar", figsize=(9.2, 5.4), rot=20)
    ax.set_xlabel("leave-out validation case")
    ax.set_ylabel("Validation MAE of T_out (K)")
    ax.set_title("fig6 leave-out validation: Python baseline vs v3")
    ax.grid(True, axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(fig_dir / "fig6_leave_one_out.png", dpi=300)
    plt.close()

    print("fig6 已使用 v3_leaveout_metrics.csv 生成。")
    return True


def make_fig6_leaveout(data_dir: Path, fig_dir: Path) -> None:
    """
    统一 fig6 入口。

    优先级：
    1. v3_leaveout_predictions.csv
    2. v3_leaveout_metrics.csv
    """
    if make_fig6_from_predictions(data_dir, fig_dir):
        return

    if make_fig6_from_metrics(data_dir, fig_dir):
        return

    print("未找到 v3_leaveout_predictions.csv 或 v3_leaveout_metrics.csv，fig6 未生成。")


# =========================
# 4. 主程序
# =========================

def main() -> None:
    code_dir = Path(__file__).resolve().parent
    project_dir = code_dir.parent
    data_dir = project_dir / "data"
    fig_dir = project_dir / "figures"

    fig_dir.mkdir(parents=True, exist_ok=True)

    input_path = data_dir / "v3_results.csv"
    if not input_path.exists():
        raise FileNotFoundError(
            f"没有找到 {input_path}。请确认 data/v3_results.csv 存在。"
        )

    df = pd.read_csv(input_path)

    required = [
        "Tout_comsol", "Tout_python", "Tout_v3",
        "dp_comsol", "dp_python", "dp_v3",
    ]
    for col in required:
        if col not in df.columns:
            raise KeyError(f"v3_results.csv 缺少必要列：{col}")

    # fig1
    scatter_with_ideal(
        df,
        x_col="dp_comsol",
        y_col="dp_python",
        xlabel="COMSOL delta_p (Pa)",
        ylabel="Python baseline delta_p (Pa)",
        title="fig1 Python baseline vs COMSOL: pressure drop",
        out_path=fig_dir / "fig1_python_vs_comsol_dp.png",
    )

    # fig2
    scatter_with_ideal(
        df,
        x_col="Tout_comsol",
        y_col="Tout_python",
        xlabel="COMSOL mass-averaged T_out (K)",
        ylabel="Python baseline T_out (K)",
        title="fig2 Python baseline vs COMSOL: outlet temperature",
        out_path=fig_dir / "fig2_python_vs_comsol_tout.png",
    )

    # fig3
    scatter_with_ideal(
        df,
        x_col="dp_comsol",
        y_col="dp_v3",
        xlabel="COMSOL delta_p (Pa)",
        ylabel="v3 delta_p (Pa)",
        title="fig3 v3 vs COMSOL: pressure drop",
        out_path=fig_dir / "fig3_v3_vs_comsol_dp.png",
    )

    # fig4
    scatter_with_ideal(
        df,
        x_col="Tout_comsol",
        y_col="Tout_v3",
        xlabel="COMSOL mass-averaged T_out (K)",
        ylabel="v3 T_out (K)",
        title="fig4 v3 vs COMSOL: outlet temperature",
        out_path=fig_dir / "fig4_v3_vs_comsol_tout.png",
    )

    # fig5
    metrics = make_error_comparison(df, fig_dir / "fig5_error_comparison.png")
    metrics.to_csv(data_dir / "figure_error_metrics.csv", index=False, encoding="utf-8-sig")

    # fig6：已集成到本脚本
    make_fig6_leaveout(data_dir, fig_dir)

    print("\n========== v3 图表生成完成 ==========")
    print(f"图像文件夹：{fig_dir}")

    for name in [
        "fig1_python_vs_comsol_dp.png",
        "fig2_python_vs_comsol_tout.png",
        "fig3_v3_vs_comsol_dp.png",
        "fig4_v3_vs_comsol_tout.png",
        "fig5_error_comparison.png",
        "fig6_leave_one_out.png",
    ]:
        status = "存在" if (fig_dir / name).exists() else "未生成"
        print(f"  - {name}: {status}")


if __name__ == "__main__":
    main()
