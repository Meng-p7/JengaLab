# JengaLab

面向**物理参数不确定与结构扰动下的 Jenga 安全稳健抽取**的本地 CPU 科研项目。项目以 MuJoCo 为唯一核心物理引擎，目标是从文献与可检验假设出发，完成仿真、Benchmark、基线、真实批量实验、统计分析和论文初稿。

> 当前仓库保持 Private。仿真结果不等同于现实世界物理验证；未经许可不得公开仓库、镜像、数据或论文。

## 研究问题

在摩擦、质量、接触和初始姿态存在不确定性时，AI 能否通过自主实验与物理推理，发现比随机或简单静力学启发式更安全、更稳健的积木抽取策略？

项目不预设强化学习、MCTS 或神经网络；算法选择由可复现实验决定。

## 环境要求与复现

已验证环境：

- Windows 11
- Python 3.13.14（64-bit）
- AMD Ryzen 7 8845H，8 核 16 线程
- 约 31.3 GiB RAM
- AMD Radeon 780M 集成显卡
- MuJoCo 4.1.0（官方 Python 绑定，CPU 仿真）

在仓库根目录执行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
```

`requirements.txt` 记录直接依赖，`requirements-lock.txt` 记录完整锁定版本。项目依赖不得安装到系统全局 Python；`.venv/` 已加入 `.gitignore`。

## MuJoCo 预检

无界面 CPU 预检（1000 步）：

```powershell
.\.venv\Scripts\python.exe scripts/mujoco_precheck.py --steps 1000 --output artifacts/mujoco_precheck_headless.json
```

独立 Viewer 图形预检：

```powershell
.\.venv\Scripts\python.exe scripts/mujoco_precheck.py --viewer --output artifacts/mujoco_precheck_viewer.json
```

2026-12-04 的实际结果：

- MuJoCo 4.1.0 导入成功。
- MJCF、`MjModel`、`MjData` 创建成功。
- 简单落球模型连续执行 1000 个物理时间步，模拟 2.0 s。
- 全部 `qpos/qvel/qacc` 状态有限，最终球体静止在接触高度附近。
- 简单模型 CPU 吞吐约 200,333 steps/s；该数值**不能**外推为 54 块 Jenga 的吞吐。
- 独立 GLFW Viewer 成功渲染 30 帧。

原始记录见 `artifacts/mujoco_precheck_headless.json` 和 `artifacts/mujoco_precheck_viewer.json`。

## 目录结构

```text
.
├── configs/             # 物理与实验配置
├── jengalab/            # 仿真、Benchmark、策略与评分模块
├── scripts/             # 预检、验证与批量实验入口
├── tests/               # 物理与 Benchmark 自动测试
├── docs/                # 文献、研究假设、Benchmark 规范与论文
├── artifacts/           # 可复现的小型原始结果与验证记录
├── results/             # 批量实验原始数据与统计分析
└── figures/             # 由真实结果生成的图表
```

## 实验原则

1. 所有策略在本地独立运行，不在每个物理时间步调用模型 API。
2. 每个实验保存配置、随机种子、代码版本、物理参数、原始结果、失败原因和运行时间。
3. 正式测试前冻结 Benchmark 版本、指标和独立测试集，不根据算法表现事后修改规则。
4. 保留失败实验；报告置信区间、适当统计检验和消融/泛化结果。
5. 不使用云端 GPU，不上传 `.venv/`、`.env`、密钥、个人文件或大型缓存。

## 物理验证与实验入口

54 块物理验证：

```powershell
.\.venv\Scripts\python.exe scripts/validate_physics.py
```

开发集批量实验（正式 test 冻结前禁止使用 test）：

```powershell
.\.venv\Scripts\python.exe scripts/run_benchmark.py `
  --split dev --count 12 --start-seed 10100 `
  --algorithms random static_com robust_com static_com_gated `
  --output results/dev_confirmation.jsonl --max-seconds 8 --settle-seconds 1
```

正式 test（已按冻结规则执行一次，仅作复现记录，不应重复选型）：

```powershell
.\.venv\Scripts\python.exe scripts\run_benchmark.py `
  --split test --count 12 --start-seed 20000 `
  --algorithms random static_com robust_com static_com_gated `
  --output results/formal_test_v1.jsonl --max-seconds 8 --settle-seconds 1 `
  --benchmark-version 1.0.0 --formal-test
```

统计分析：

```powershell
.\.venv\Scripts\python.exe scripts/analyze_results.py `
  --input results/formal_test_v1.jsonl --output-dir results/formal_test_v1_analysis `
  --group-by algorithm --group-by difficulty `
  --baseline static_com --metric success --metric non_target_max_displacement
```

## 当前进展

- [x] 克隆并核对现有 Private 仓库，保持 `main` 与远程同步。
- [x] 创建 `.venv` 并锁定依赖。
- [x] 完成 MuJoCo CPU 与 Viewer 预检。
- [x] 建立 26 条文献/资料数据库、29 条 BibTeX 和 4 个可证伪假设。
- [x] 实现 54 块 Jenga 仿真，并通过静态、摩擦、抽取、确定性和求解器敏感性验证。
- [x] 完成文献库、Benchmark 草案、四类基线、dev 试点与安全门控消融。
- [x] 建立英文论文工作稿、中文摘要、研究日志和模型假设文档。
- [x] 新 dev seeds 确认实验与 Benchmark v1.0.0 正式冻结。
- [x] 独立 test 一次运行、配对统计与图表分析。
- [x] 英文论文工作稿、中文摘要、正式 test 报告与复现文档定稿。

当前 Benchmark 为 `1.0.0` 冻结版；独立 test 已执行一次。结果限于 MuJoCo 仿真和小样本，不得外推为真机安全保证或公开排名。
