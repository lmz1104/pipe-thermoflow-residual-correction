# -*- coding: utf-8 -*-
"""
train_v3_residual_model.py

作用：
读取 COMSOL 数据与 Python baseline 结果，训练 v3 残差修正模型，并输出：
    ../data/v3_results.csv
    ../data/v3_summary_metrics.csv
    ../data/v3_fitted_params.csv

v3 修正形式：
1. 压降/摩擦因子修正：
    f_v3 = 64/Re + K_minor * D/L

2. 温度修正：
    theta = (Tout - Tamb)/(Tin - Tamb)
    theta_v3 = theta_python ** U_correction
    Tout_v3 = Tamb + (Tin - Tamb) * theta_v3

运行方式：
    cd project_v3/code
    python train_v3_residual_model.py

输入文件优先级：
    ../data/data.xlsx
    ../data/comsol_36cases.xlsx
    ../data/comsol_36cases.csv
    ../data/python_baseline_results.csv

说明：
- 如果 Excel 里已经含有 Python baseline 列，会直接使用。
- 如果只有 COMSOL 结果，会自动用 python_baseline_model.py 重新计算 baseline。
"""

from __future__ import annotations

from pathlib import Path
import sys
import numpy as np
import pandas as pd


RHO = 1.2043
MU = 1.85e-5
D_PIPE = 0.02
L_PIPE = 2.0


def clean_col_name(name: str) -> str:
    return str(name).strip().replace("\n", " ").replace("\r", " ")


def norm_key(name: str) -> str:
    return clean_col_name(name).lower().replace(" ", "").replace("_", "").replace("-", "")


def find_col(df: pd.DataFrame, candidates, required: bool = True):
    if isinstance(candidates, str):
        candidates = [candidates]

    normalized = {norm_key(c): c for c in df.columns}

    for cand in candidates:
        key = norm_key(cand)
        if key in normalized:
            return normalized[key]

    for cand in candidates:
        key = norm_key(cand)
        for n, original in normalized.items():
            if key in n or n in key:
                return original

    if required:
        raise KeyError(f"找不到列：{candidates}；当前列名：{list(df.columns)}")
    return None


def find_col_exact(df: pd.DataFrame, candidates):
    """只做严格列名匹配，避免把 COMSOL 的 delta_p 误认为 Python baseline 的 delta_p_py_v2。"""
    if isinstance(candidates, str):
        candidates = [candidates]
    normalized = {norm_key(c): c for c in df.columns}
    for cand in candidates:
        key = norm_key(cand)
        if key in normalized:
            return normalized[key]
    return None


def read_table(path: Path) -> pd.DataFrame:
    if path.suffix.lower() in [".xlsx", ".xls"]:
        return pd.read_excel(path)
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path)
    raise ValueError(f"不支持的文件格式：{path}")


def load_input_data(project_dir: Path) -> tuple[pd.DataFrame, Path]:
    data_dir = project_dir / "data"
    candidates = [
        data_dir / "data.xlsx",
        data_dir / "comsol_36cases.xlsx",
        data_dir / "comsol_36cases.csv",
        data_dir / "v3_input_data.xlsx",
        data_dir / "v3_input_data.csv",
    ]

    for p in candidates:
        if p.exists():
            df = read_table(p)
            df.columns = [clean_col_name(c) for c in df.columns]
            return df, p

    raise FileNotFoundError(
        "没有找到输入数据。请把 data.xlsx 或 comsol_36cases.xlsx 放入 project_v3/data/。"
    )


def standardize_columns(df_raw: pd.DataFrame) -> pd.DataFrame:
    df = df_raw.copy()
    df.columns = [clean_col_name(c) for c in df.columns]

    rename = {}

    # 工况列
    rename[find_col(df, ["case_id", "case", "序号"], required=False) or ""] = "case_id"
    rename[find_col(df, ["D", "D_m", "D PIPE", "D_used", "D used", "管径"], required=False) or ""] = "D"
    rename[find_col(df, ["L", "L_m", "L PIPE", "L_used", "L used", "管长"], required=False) or ""] = "L"
    rename[find_col(df, ["u_in", "u_in (m/s)", "u", "u_in_m_s", "入口速度"])] = "u_in"
    rename[find_col(df, ["Tin", "Tin (K)", "Tin_K", "入口温度"])] = "Tin"
    rename[find_col(df, ["Tamb", "Tamb (K)", "Tamb_K", "环境温度"])] = "Tamb"

    # COMSOL 结果列
    rename[find_col(df, [
        "T_out_mass_COMSOL", "Tout_mass_COMSOL", "T_out_mass",
        "T_out_used", "Tout_used", "T_out_line",
        "Tout_COMSOL", "T_out_COMSOL", "T outlet COMSOL", "出口温度"
    ])] = "Tout_comsol"

    rename[find_col(df, [
        "delta_p_COMSOL", "Delta_p_COMSOL", "delta_p _COMSOL",
        "delta_p", "Delta_p", "dp", "p_in_minus_p_out",
        "dp_comsol", "Delta p COMSOL", "压降"
    ])] = "dp_comsol"

    f_comsol_col = find_col(df, ["f_COMSOL", "f comsol", "f_equiv_COMSOL"], required=False)
    if f_comsol_col:
        rename[f_comsol_col] = "f_comsol"

    # Python baseline 结果列，可选
    tout_py_col = find_col_exact(df, [
        "Tout_python", "Tout_py_v2", "T_out_py_v2", "Tout py v2", "Tout_K"
    ])
    if tout_py_col:
        rename[tout_py_col] = "Tout_python"

    dp_py_col = find_col_exact(df, [
        "dp_python", "Delta_p_py_v2", "delta_p_py_v2", "Delta p py v2"
    ])
    if dp_py_col:
        rename[dp_py_col] = "dp_python"

    f_py_col = find_col_exact(df, [
        "f_python", "f_py_v2", "f py v2", "f_Darcy_smooth"
    ])
    if f_py_col:
        rename[f_py_col] = "f_python"

    rename = {k: v for k, v in rename.items() if k}
    df = df.rename(columns=rename)

    if "case_id" not in df.columns:
        df.insert(0, "case_id", np.arange(1, len(df) + 1))

    if "D" not in df.columns:
        df["D"] = D_PIPE
    if "L" not in df.columns:
        df["L"] = L_PIPE

    required = ["case_id", "D", "L", "u_in", "Tin", "Tamb", "Tout_comsol", "dp_comsol"]
    for col in required:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    if "f_comsol" in df.columns:
        df["f_comsol"] = pd.to_numeric(df["f_comsol"], errors="coerce")

    for col in ["Tout_python", "dp_python", "f_python"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=required).reset_index(drop=True)
    return df


def ensure_baseline(df: pd.DataFrame, project_dir: Path) -> pd.DataFrame:
    """如果输入表里没有 baseline 列，则调用 python_baseline_model 的函数现场计算。"""
    need_calc = any(col not in df.columns for col in ["Tout_python", "dp_python", "f_python"])
    if not need_calc:
        return df

    code_dir = project_dir / "code"
    sys.path.insert(0, str(code_dir))
    try:
        from python_baseline_model import Params, calc_1d_pipeline
    except Exception as exc:
        raise ImportError(
            "无法导入 python_baseline_model.py。请确认该文件在 project_v3/code/ 下。"
        ) from exc

    rows = []
    for _, row in df.iterrows():
        p = Params(
            D=float(row["D"]),
            L=float(row["L"]),
            u_in=float(row["u_in"]),
            Tin=float(row["Tin"]),
            Tamb=float(row["Tamb"]),
        )
        r = calc_1d_pipeline(p)
        rows.append(r)

    base = pd.DataFrame(rows)
    df["Tout_python"] = base["Tout_python"].to_numpy()
    df["dp_python"] = base["dp_python"].to_numpy()
    df["f_python"] = base["f_python"].to_numpy()
    df["Re"] = base["Re"].to_numpy()
    return df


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


def apply_v3(df: pd.DataFrame, K_used: float, U_used: float) -> pd.DataFrame:
    out = df.copy()

    out["f_v3"] = out["f_laminar_64Re"] + K_used * out["D"] / out["L"]
    out["dp_v3"] = out["f_v3"] * (out["L"] / out["D"]) * (RHO * out["u_in"] ** 2 / 2.0)

    out["Tout_v3"] = np.nan
    valid = out["theta_python"].between(1e-9, 1 - 1e-9) & np.isfinite(out["theta_python"])
    out.loc[valid, "Tout_v3"] = (
        out.loc[valid, "Tamb"]
        + (out.loc[valid, "Tin"] - out.loc[valid, "Tamb"])
        * (out.loc[valid, "theta_python"] ** U_used)
    )
    out["Tout_v3"] = out["Tout_v3"].fillna(out["Tout_python"])
    return out


def add_error_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for label, pred_t, pred_dp, pred_f in [
        ("python", "Tout_python", "dp_python", "f_python"),
        ("v3", "Tout_v3", "dp_v3", "f_v3"),
    ]:
        out[f"Tout_error_{label}"] = out[pred_t] - out["Tout_comsol"]
        out[f"Tout_abs_error_{label}"] = np.abs(out[f"Tout_error_{label}"])
        out[f"Tout_abs_rel_error_{label}_pct"] = np.where(
            np.abs(out["Tout_comsol"]) > 1e-12,
            np.abs(out[f"Tout_error_{label}"] / out["Tout_comsol"]) * 100.0,
            np.nan,
        )

        out[f"dp_error_{label}"] = out[pred_dp] - out["dp_comsol"]
        out[f"dp_abs_error_{label}"] = np.abs(out[f"dp_error_{label}"])
        out[f"dp_abs_rel_error_{label}_pct"] = np.where(
            np.abs(out["dp_comsol"]) > 1e-12,
            np.abs(out[f"dp_error_{label}"] / out["dp_comsol"]) * 100.0,
            np.nan,
        )

        out[f"f_error_{label}"] = out[pred_f] - out["f_comsol"]
    return out


def summary_row(df: pd.DataFrame, model: str, tout_col: str, dp_col: str, f_col: str) -> dict:
    return {
        "model": model,
        "n": int(len(df)),
        "T_MAE_K": mae(df[tout_col] - df["Tout_comsol"]),
        "T_RMSE_K": rmse(df[tout_col] - df["Tout_comsol"]),
        "T_MAPE_pct": mape(df[tout_col], df["Tout_comsol"]),
        "dp_MAE_Pa": mae(df[dp_col] - df["dp_comsol"]),
        "dp_RMSE_Pa": rmse(df[dp_col] - df["dp_comsol"]),
        "dp_MAPE_pct": mape(df[dp_col], df["dp_comsol"]),
        "f_MAE": mae(df[f_col] - df["f_comsol"]),
        "f_RMSE": rmse(df[f_col] - df["f_comsol"]),
        "f_MAPE_pct": mape(df[f_col], df["f_comsol"]),
    }


def main() -> None:
    code_dir = Path(__file__).resolve().parent
    project_dir = code_dir.parent
    data_dir = project_dir / "data"

    raw, input_path = load_input_data(project_dir)
    df = standardize_columns(raw)
    df = ensure_baseline(df, project_dir)

    df["Re"] = RHO * df["u_in"] * df["D"] / MU
    df["f_laminar_64Re"] = 64.0 / df["Re"]

    if "f_comsol" not in df.columns or df["f_comsol"].isna().all():
        df["f_comsol"] = df["dp_comsol"] / ((df["L"] / df["D"]) * (RHO * df["u_in"] ** 2 / 2.0))

    den = df["Tin"] - df["Tamb"]
    df["theta_python"] = (df["Tout_python"] - df["Tamb"]) / den
    df["theta_comsol"] = (df["Tout_comsol"] - df["Tamb"]) / den

    K_used = fit_k_minor(df)
    U_used = fit_u_correction(df)

    result = apply_v3(df, K_used, U_used)
    result = add_error_columns(result)

    summary = pd.DataFrame([
        summary_row(result, "python_baseline", "Tout_python", "dp_python", "f_python"),
        summary_row(result, "v3_correction", "Tout_v3", "dp_v3", "f_v3"),
    ])

    params = pd.DataFrame([
        {"parameter": "input_file", "value": str(input_path)},
        {"parameter": "rho", "value": RHO},
        {"parameter": "mu", "value": MU},
        {"parameter": "K_used", "value": K_used},
        {"parameter": "U_used", "value": U_used},
        {"parameter": "pressure_correction", "value": "f_v3 = 64/Re + K_used*D/L"},
        {"parameter": "temperature_correction", "value": "Tout_v3 = Tamb + (Tin-Tamb)*theta_python^U_used"},
    ])

    data_dir.mkdir(parents=True, exist_ok=True)
    result.to_csv(data_dir / "v3_results.csv", index=False, encoding="utf-8-sig")
    summary.to_csv(data_dir / "v3_summary_metrics.csv", index=False, encoding="utf-8-sig")
    params.to_csv(data_dir / "v3_fitted_params.csv", index=False, encoding="utf-8-sig")

    with pd.ExcelWriter(data_dir / "v3_results.xlsx", engine="openpyxl") as writer:
        result.to_excel(writer, sheet_name="v3_results", index=False)
        summary.to_excel(writer, sheet_name="summary_metrics", index=False)
        params.to_excel(writer, sheet_name="fitted_params", index=False)

    print("========== v3 修正模型训练完成 ==========")
    print(f"输入文件：{input_path}")
    print(f"输出文件：{data_dir / 'v3_results.csv'}")
    print(f"K_used = {K_used:.6f}")
    print(f"U_used = {U_used:.6f}")
    print("\n总体误差对比：")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
