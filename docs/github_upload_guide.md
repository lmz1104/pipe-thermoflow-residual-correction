# GitHub Upload Guide

推荐仓库名：

```text
pipe-thermoflow-residual-correction
```

或者：

```text
comsol-python-pipe-residual-learning
```

## 1. 在 GitHub 创建空仓库

进入 GitHub，点击：

```text
New repository
```

建议设置：

```text
Repository name: pipe-thermoflow-residual-correction
Description: Hybrid thermo-flow pipeline modeling using COMSOL data, 1D physics model, and residual correction.
Public / Private: 你自己选择
```

不要勾选自动生成 README，因为本项目已经有 README。

## 2. 本地上传命令

在本项目文件夹下打开终端：

```bash
git init
git add .
git commit -m "Initial commit: v3 residual correction model"
git branch -M main
git remote add origin https://github.com/YOUR_NAME/pipe-thermoflow-residual-correction.git
git push -u origin main
```

把 `YOUR_NAME` 改成你的 GitHub 用户名。

## 3. 推荐的 GitHub About 描述

```text
Hybrid pipeline thermo-flow modeling with COMSOL high-fidelity data, Python 1D physics baseline, residual correction, and leave-one-out validation.
```

## 4. 推荐 Topics

```text
comsol
python
cfd
thermo-fluid
pipeline
residual-learning
physics-informed
reduced-order-modeling
engineering-simulation
```

## 5. 第一次 push 之后要检查

1. README 首页图片是否正常显示；
2. `figures/` 下 6 张图是否存在；
3. `data/` 下 csv 是否存在；
4. `code/run_all.py` 是否能被看到；
5. GitHub 页面是否显示项目逻辑，而不是只有一堆文件。
