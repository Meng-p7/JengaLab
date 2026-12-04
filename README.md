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

## 第二阶段：不可逆风险约束下的主动接触辨识

第二阶段没有继续微调 COM 启发式，而是研究“探测本身可能摧毁塔”时的主动辨识问题。主要成果：

- 审计并量化 v1 的真实质量泄漏和完整 env/model 访问风险。
- 建立无泄漏 v2：策略只接收不可变 Observation，物理/扰动/策略随机流域分离。
- 实现受限力斜坡探测、摩擦后验、风险归一化信息增益、主动弃权和 Oracle 诊断。
- dev/OOD 中风险感知版本曾显示收益；冻结独立 test 拒绝主假设。
- 正式 test：主动风险感知 4/24 成功、9 次安全违规、效用 -0.208；零探测 10/24、9 次、0.042；Oracle 0.250。
- 核心科学结论：全局摩擦后验校准良好，但不能直接迁移到未探测目标块；目标级接触异质性和结构风险必须联合建模。

复现入口见 [第二阶段 README](docs/phase2/README.md)，论文工作稿见 [paper_draft.md](docs/phase2/paper_draft.md)，正式报告见 [formal_test_report.md](docs/phase2/formal_test_report.md)。

## 第三阶段：摩擦混合与单块摩擦可辨识性

第三阶段没有继续训练目标级风险算法，而是先复核“探测到底测到了什么”。主要发现：

- v2 的探测 `safety_violation` 混淆目标块到限与真实非目标风险；正式 test 48 次探测全部是目标到限，非目标超限为 0。
- v2 后验的高相关主要由难度分层驱动；同层与真实探测块摩擦相关约 0.274，95% 区间覆盖率仅 25%–54%。
- 接触力比测到的是混合接触摩擦，不是单块材料摩擦。默认 `max` 规则会把低摩擦块隐藏在高摩擦邻居后。
- 受控两块 81 组实验与理论混合值误差接近机器精度。
- 异质 Jenga 中，观测比与邻域最大有效摩擦 MAE 0.0028，与目标块摩擦 MAE 0.0931。
- 相同隐藏摩擦下，`max/geometric/min` 规则的成功率分别为 4/24、10/24、16/24；安全违规分别为 19、12、4。混合规则是 Benchmark 语义变量。
- 接触分辨删失后验改善覆盖率，但不保证点估计或风险分类改善。

复现入口见 [第三阶段 README](docs/phase3/README.md)，论文工作稿见 [paper_draft.md](docs/phase3/paper_draft.md)，结果报告见 [results_report.md](docs/phase3/results_report.md)。

## 第四阶段：图结构摩擦可辨识性

反方审查后，研究转向更一般的测量问题：

- 几何混合下，接触图是否为非二部图、是否有锚点决定单块摩擦能否唯一恢复；33,860 个分量级合成图验证 0 mismatch。
- MuJoCo 默认金字塔锥使用切向 L1 力比；同步接触状态后，速度筛选 max 上界覆盖 24/24，geometric 锚点恢复保持机器精度。
- 实际可辨识性 32 项比较为 29 改善、2 退化、1 不显著；26 个可恢复且模型正确格点全部改善。正噪声下 max 上估计仅覆盖约 46%–55%，不稳健。
- 共同初始状态 48-seed 实验确认安全违规敏感性，但成功率排名不确认；修正后 E6 使用全新 seeds，仍只作探索性证据。

详细结果见 [results_report.md](docs/phase4/results_report.md)，论文工作稿见 [paper_draft.md](docs/phase4/paper_draft.md)。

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
- [x] v1.0.0 独立 test、论文工作稿与复现文档。
- [x] 第二阶段文献深读、v1 科学审计、无泄漏 v2.0.0 冻结。
- [x] 第二阶段 dev/OOD/正式 test、负结果机制分析和英文论文工作稿。
- [x] 第三阶段独立证据复核、摩擦混合/可辨识性实验、24-seed 确认和论文工作稿。

当前保留 v1.0.0、v2.0.0 冻结结果及第三阶段独立实验。结果限于 MuJoCo 仿真，不得外推为真机安全保证或公开排名。
