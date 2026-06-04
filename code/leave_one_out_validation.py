# -*- coding: utf-8 -*-
"""
leave_one_out_validation.py

作用：
对 v3 修正模型进行严格 leave-one-out 验证。

每次拿掉 1 组工况：
    1. 用其余 n-1 组拟合 K_used 和 U_used
    2. 对被拿掉的 1 组进行预测
    3. 循环所有工况
    4. 输出每个 case 的泛化误差

输入：
    ../data/v3_results.csv
如果没有该文件，请先运行：
    python train_v3_residual_model.py

输出：
    ../data/v3_leaveout_predictions.csv
    ../data/v3_leaveout_metrics.csv
    ../figures/fig6_leave_one_out.png

运行方式：
    cd project_v3/code
    python leave_one_out_validation.py
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


RHO = 1.2043
MU = 1.85e-5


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


def fit_k_minor(train_df: pd.DataFrame) -> float:
    k_each = (train_df["f_comsol"] - train_df["f_laminar_64Re"]) * train_df["L"] / train_df["D"]
    valid = k_each.replace([np.inf, -np.inf], np.nan).dropna()
    valid = valid[(valid > -10) & (valid < 10)]
    if len(valid) == 0:
        return 0.0
    return float(valid.median())


def fit_u_correction(train_df: pd.DataFrame) -> float:
    valid = (
        train_df["theta_python"].between(1e-9, 1 - 1e-9)
        & train_df["theta_comsol"].between(1e-9, 1 - 1e-9)
        & np.isfinite(train_df["theta_python"])
        & np.isfinite(train_df["theta_comsol"])
    )
    sub = train_df.loc[valid].copy()
    if len(sub) == 0:
        return 1.0

    grid = np.linspace(0.1, 10.0, 9901)
    theta = sub["theta_python"].to_numpy(dtype=float)
    tin = sub["Tin"].to_numpy(dtype=float)
    tamb = sub["Tamb"].to_numpy(dtype=float)
    target = sub["Tout_comsol"].to_numpy(dtype=float)

    best_u = 1.0
    best_rmse = np.inf
    for u_corr in grid:
        pred = tamb + (tin - tamb) * (theta ** u_corr)
        r = np.sqrt(np.mean((pred - target) ** 2))
        if r < best_rmse:
            best_rmse = r
            best_u = float(u_corr)

    return best_u


def apply_v3_to_row(row: pd.Series, K_used: float, U_used: float) -> dict:
    f_v3 = row["f_laminar_64Re"] + K_used * row["D"] / row["L"]
    dp_v3 = f_v3 * (row["L"] / row["D"]) * (RHO * row["u_in"] ** 2 / 2.0)

    theta = row["theta_python"]
    if np.isfinite(theta) and 1e-9 < theta < 1 - 1e-9:
        Tout_v3 = row["Tamb"] + (row["Tin"] - row["Tamb"]) * (theta ** U_used)
    else:
        Tout_v3 = row["Tout_python"]

    return {
        "Tout_loo_v3": Tout_v3,
        "dp_loo_v3": dp_v3,
        "f_loo_v3": f_v3,
    }


def prepare_df(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()

    required = [
        "case_id", "D", "L", "u_in", "Tin", "Tamb",
        "Tout_comsol", "dp_comsol", "f_comsol",
        "Tout_python", "dp_python", "f_python",
    ]
    for col in required:
        if col not in out.columns:
            raise KeyError(f"v3_results.csv 缺少必要列：{col}")
        out[col] = pd.to_numeric(out[col], errors="coerce")

    out = out.dropna(subset=required).reset_index(drop=True)

    out["Re"] = RHO * out["u_in"] * out["D"] / MU
    out["f_laminar_64Re"] = 64.0 / out["Re"]

    den = out["Tin"] - out["Tamb"]
    out["theta_python"] = (out["Tout_python"] - out["Tamb"]) / den
    out["theta_comsol"] = (out["Tout_comsol"] - out["Tamb"]) / den

    return out


def main() -> None:
    code_dir = Path(__file__).resolve().parent
    project_dir = code_dir.parent
    data_dir = project_dir / "data"
    fig_dir = project_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    input_path = data_dir / "v3_results.csv"
    if not input_path.exists():
        raise FileNotFoundError(
            f"没有找到 {input_path}。请先运行 train_v3_residual_model.py。"
        )

    df = pd.read_csv(input_path)
    df = prepare_df(df)

    pred_rows = []
    for i in range(len(df)):
        train = df.drop(index=i).copy()
        test = df.iloc[i].copy()

        K_used = fit_k_minor(train)
        U_used = fit_u_correction(train)

        pred = apply_v3_to_row(test, K_used, U_used)

        row = test.to_dict()
        row.update(pred)
        row["K_used_loo"] = K_used
        row["U_used_loo"] = U_used

        row["Tout_loo_error_K"] = row["Tout_loo_v3"] - row["Tout_comsol"]
        row["dp_loo_error_Pa"] = row["dp_loo_v3"] - row["dp_comsol"]
        row["f_loo_error"] = row["f_loo_v3"] - row["f_comsol"]

        row["Tout_loo_abs_error_K"] = abs(row["Tout_loo_error_K"])
        row["dp_loo_abs_error_Pa"] = abs(row["dp_loo_error_Pa"])
        row["Tout_loo_abs_rel_error_pct"] = (
            abs(row["Tout_loo_error_K"] / row["Tout_comsol"]) * 100.0
            if abs(row["Tout_comsol"]) > 1e-12 else np.nan
        )
        row["dp_loo_abs_rel_error_pct"] = (
            abs(row["dp_loo_error_Pa"] / row["dp_comsol"]) * 100.0
            if abs(row["dp_comsol"]) > 1e-12 else np.nan
        )

        pred_rows.append(row)

    pred_df = pd.DataFrame(pred_rows)

    metrics = pd.DataFrame([
        {
            "model": "python_baseline",
            "n": int(len(pred_df)),
            "T_MAE_K": mae(pred_df["Tout_python"] - pred_df["Tout_comsol"]),
            "T_RMSE_K": rmse(pred_df["Tout_python"] - pred_df["Tout_comsol"]),
            "T_MAPE_pct": mape(pred_df["Tout_python"], pred_df["Tout_comsol"]),
            "dp_MAE_Pa": mae(pred_df["dp_python"] - pred_df["dp_comsol"]),
            "dp_RMSE_Pa": rmse(pred_df["dp_python"] - pred_df["dp_comsol"]),
            "dp_MAPE_pct": mape(pred_df["dp_python"], pred_df["dp_comsol"]),
            "f_MAE": mae(pred_df["f_python"] - pred_df["f_comsol"]),
            "f_RMSE": rmse(pred_df["f_python"] - pred_df["f_comsol"]),
            "f_MAPE_pct": mape(pred_df["f_python"], pred_df["f_comsol"]),
        },
        {
            "model": "v3_leave_one_out",
            "n": int(len(pred_df)),
            "T_MAE_K": mae(pred_df["Tout_loo_v3"] - pred_df["Tout_comsol"]),
            "T_RMSE_K": rmse(pred_df["Tout_loo_v3"] - pred_df["Tout_comsol"]),
            "T_MAPE_pct": mape(pred_df["Tout_loo_v3"], pred_df["Tout_comsol"]),
            "dp_MAE_Pa": mae(pred_df["dp_loo_v3"] - pred_df["dp_comsol"]),
            "dp_RMSE_Pa": rmse(pred_df["dp_loo_v3"] - pred_df["dp_comsol"]),
            "dp_MAPE_pct": mape(pred_df["dp_loo_v3"], pred_df["dp_comsol"]),
            "f_MAE": mae(pred_df["f_loo_v3"] - pred_df["f_comsol"]),
            "f_RMSE": rmse(pred_df["f_loo_v3"] - pred_df["f_comsol"]),
            "f_MAPE_pct": mape(pred_df["f_loo_v3"], pred_df["f_comsol"]),
        },
    ])

    pred_df.to_csv(data_dir / "v3_leaveout_predictions.csv", index=False, encoding="utf-8-sig")
    metrics.to_csv(data_dir / "v3_leaveout_metrics.csv", index=False, encoding="utf-8-sig")

    with pd.ExcelWriter(data_dir / "v3_leaveout_validation.xlsx", engine="openpyxl") as writer:
        pred_df.to_excel(writer, sheet_name="leaveout_predictions", index=False)
        metrics.to_excel(writer, sheet_name="metrics", index=False)

    # fig6: LOO 误差图
    x = np.arange(len(pred_df))
    labels = pred_df["case_id"].astype(str).to_numpy()

    plt.figure(figsize=(10.0, 5.4))
    plt.bar(x, pred_df["Tout_loo_abs_error_K"])
    plt.xticks(x, labels, rotation=90)
    plt.xlabel("case_id")
    plt.ylabel("LOO absolute error of T_out (K)")
    plt.title("fig6 leave-one-out validation: outlet temperature")
    plt.grid(True, axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(fig_dir / "fig6_leave_one_out.png", dpi=300)
    plt.close()

    print("========== Leave-one-out 验证完成 ==========")
    print(f"预测明细：{data_dir / 'v3_leaveout_predictions.csv'}")
    print(f"指标汇总：{data_dir / 'v3_leaveout_metrics.csv'}")
    print(f"图像输出：{fig_dir / 'fig6_leave_one_out.png'}")
    print("\nLOO 总体指标：")
    print(metrics.to_string(index=False))


if __name__ == "__main__":
    main()
