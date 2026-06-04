# -*- coding: utf-8 -*-
"""
run_all.py

一键运行 project_v3 的代码流程。

运行方式：
    cd project_v3/code
    python run_all.py
"""

from pathlib import Path
import subprocess
import sys


def run(script_name: str) -> None:
    code_dir = Path(__file__).resolve().parent
    script = code_dir / script_name
    if not script.exists():
        raise FileNotFoundError(script)

    print(f"\n========== 正在运行 {script_name} ==========")
    subprocess.run([sys.executable, str(script)], check=True)


def main() -> None:
    # baseline 可先跑，用于生成 python_baseline_results.csv
    run("python_baseline_model.py")

    # 训练 v3，生成 v3_results.csv
    run("train_v3_residual_model.py")

    # LOO 验证，生成 v3_leaveout_predictions.csv 和 v3_leaveout_metrics.csv
    run("leave_one_out_validation.py")

    # 绘图，生成 6 张核心图
    run("plot_v3_results.py")

    print("\n========== project_v3 全流程运行完成 ==========")


if __name__ == "__main__":
    main()
