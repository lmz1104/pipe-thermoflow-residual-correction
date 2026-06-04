# -*- coding: utf-8 -*-
"""
python_baseline_model.py

作用：
生成 Python 一维物理 baseline 结果，输出到：
    ../data/python_baseline_results.csv

当前模型设置用于匹配你的 COMSOL 设置：
1. 管内流体 = 空气
2. 出口压力 = 0 Pa 表压
3. 入口速度 = 平均速度
4. 管径 D = 0.02 m
5. 管长 L = 2.0 m
6. 光滑壁面
7. 常密度 rho = 1.2043 kg/m^3

运行方式：
    cd project_v3/code
    python python_baseline_model.py
"""

from __future__ import annotations

import math
import csv
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass
class Params:
    # 几何参数
    D: float = 0.02
    L: float = 2.0
    t_wall: float = 0.002

    # 工况
    u_in: float = 3.0
    Tin: float = 350.0
    Tamb: float = 293.0

    # 压力设置
    Pout_gauge: float = 0.0
    p_atm: float = 101325.0

    # 常值空气物性：用于匹配 COMSOL 常密度设置
    rho_const: float = 1.2043
    mu_const: float = 1.85e-5
    k_const: float = 0.0263
    Cp_const: float = 1007.0

    # 管壁与外部换热参数
    k_wall: float = 15.0
    h_ext: float = 10.0

    # baseline 保持 1.0，不在这里做修正
    U_correction: float = 1.0


def calc_nusselt_number(Re: float, Pr: float) -> float:
    """管内对流换热 Nu。"""
    if Re < 2300:
        return 3.66
    if Re < 10000:
        Nu_lam = 3.66
        Nu_turb = 0.023 * (Re ** 0.8) * (Pr ** 0.4)
        w = (Re - 2300.0) / (10000.0 - 2300.0)
        return (1.0 - w) * Nu_lam + w * Nu_turb
    return 0.023 * (Re ** 0.8) * (Pr ** 0.4)


def smooth_pipe_friction_factor(Re: float) -> float:
    """光滑圆管 Darcy 摩擦因子。"""
    if Re <= 0:
        return float("nan")
    if Re < 2300:
        return 64.0 / Re
    if Re < 4000:
        f_lam_2300 = 64.0 / 2300.0
        f_turb_4000 = 0.3164 / (4000.0 ** 0.25)
        w = (Re - 2300.0) / (4000.0 - 2300.0)
        return (1.0 - w) * f_lam_2300 + w * f_turb_4000
    return 0.3164 / (Re ** 0.25)


def calc_1d_pipeline(p: Params) -> dict:
    """计算单组一维管道热流结果。"""
    if p.D <= 0:
        raise ValueError("D 必须大于 0")
    if p.L <= 0:
        raise ValueError("L 必须大于 0")
    if p.u_in <= 0:
        raise ValueError("u_in 必须大于 0")
    if p.k_wall <= 0:
        raise ValueError("k_wall 必须大于 0")
    if p.h_ext <= 0:
        raise ValueError("h_ext 必须大于 0")

    rho = p.rho_const
    mu = p.mu_const
    k = p.k_const
    Cp = p.Cp_const

    Di = p.D
    Do = p.D + 2.0 * p.t_wall
    A_flow = math.pi * Di ** 2 / 4.0
    P_inner = math.pi * Di
    m_dot = rho * p.u_in * A_flow

    Re = rho * p.u_in * Di / mu
    Pr = Cp * mu / k

    Nu = calc_nusselt_number(Re, Pr)
    h_in = Nu * k / Di

    R_total = (
        1.0 / h_in
        + Di / (2.0 * p.k_wall) * math.log(Do / Di)
        + Di / (Do * p.h_ext)
    )

    U_i_raw = 1.0 / R_total
    U_i = p.U_correction * U_i_raw

    K_heat = U_i * P_inner / (m_dot * Cp)
    Tout = p.Tamb + (p.Tin - p.Tamb) * math.exp(-K_heat * p.L)

    Cooling = p.Tin - Tout
    Heat_loss_ratio = Cooling / (p.Tin - p.Tamb) if abs(p.Tin - p.Tamb) > 1e-12 else float("nan")
    Q_loss = m_dot * Cp * Cooling

    f = smooth_pipe_friction_factor(Re)
    Delta_p = f * (p.L / Di) * (rho * p.u_in ** 2 / 2.0)
    Pin_gauge = p.Pout_gauge + Delta_p
    Pin_abs = p.p_atm + Pin_gauge

    return {
        "D": p.D,
        "L": p.L,
        "u_in": p.u_in,
        "Tin": p.Tin,
        "Tamb": p.Tamb,
        "Tout_python": Tout,
        "dp_python": Delta_p,
        "f_python": f,
        "Re": Re,
        "Pr": Pr,
        "Nu": Nu,
        "h_in": h_in,
        "U_i_raw": U_i_raw,
        "U_i_eff": U_i,
        "m_dot": m_dot,
        "Cooling_K": Cooling,
        "Heat_loss_ratio": Heat_loss_ratio,
        "Q_loss_W": Q_loss,
        "Pin_gauge_Pa": Pin_gauge,
        "Pin_abs_Pa": Pin_abs,
        "rho_used": rho,
        "mu_used": mu,
        "k_air_used": k,
        "Cp_used": Cp,
        "t_wall": p.t_wall,
        "k_wall": p.k_wall,
        "h_ext": p.h_ext,
    }


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError("没有可写入的数据。")
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def run_param_sweep() -> list[dict]:
    """默认生成 4*3*3 = 36 组参数扫描。"""
    base = Params()

    u_list = [1.0, 2.0, 3.0, 4.0]
    Tin_list = [330.0, 350.0, 370.0]
    Tamb_list = [283.0, 293.0, 303.0]

    rows = []
    case_id = 0
    for u in u_list:
        for Tin in Tin_list:
            for Tamb in Tamb_list:
                case_id += 1
                p = Params(**asdict(base))
                p.u_in = u
                p.Tin = Tin
                p.Tamb = Tamb

                r = calc_1d_pipeline(p)
                rows.append({"case_id": case_id, **r})

    return rows


def main() -> None:
    code_dir = Path(__file__).resolve().parent
    project_dir = code_dir.parent
    out_path = project_dir / "data" / "python_baseline_results.csv"

    rows = run_param_sweep()
    write_csv(out_path, rows)

    print("========== Python baseline 计算完成 ==========")
    print(f"输出文件：{out_path}")
    print("核心输出列：Tout_python, dp_python, f_python, Re")


if __name__ == "__main__":
    main()
