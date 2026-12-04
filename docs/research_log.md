# JengaLab 研究日志

本日志记录关键决策、真实运行结果和失败/修正。未验证的推断会明确标注。

## 2026-12-04

### 仓库与环境核对

- 初始工作目录 `D:/JengaLab` 为空且不是 Git 仓库。
- 通过 GitHub CLI 确认 `Meng-p7/JengaLab` 存在、当前用户具 ADMIN 权限、仓库为 Private。
- 使用 `git clone` 克隆现有仓库，没有执行 `git init`。
- 克隆后 `main` 与 `origin/main` 均指向初始提交 `8fb104f`，工作区干净，仅含 `LICENSE`。
- 本机没有 `py` 启动器；可用 `python` 为 Python 3.13.14。
- 硬件：Windows 11、Ryzen 7 8845H（8C/16T）、约 31.3 GiB RAM、Radeon 780M。

### 环境与预检

- 在仓库根目录创建 `.venv`，所有依赖仅安装到该环境。
- 安装官方 `mujoco==4.1.0`，没有使用 `mujoco-py`。
- `pip freeze` 保存为 `requirements-lock.txt`；直接依赖保存为 `requirements.txt`。
- 无界面预检：简单落球模型执行 1000 步（2.0 s 模拟时间），耗时约 0.00499 s，约 200,333 steps/s。
- 数值检查：`qpos`、`qvel`、`qacc` 全部有限；最终球体高度约 0.09963 m，接近球半径 0.1 m 的接触静止位置。
- 独立 GLFW Viewer 预检：成功渲染 30 帧，耗时约 1.56 s。
- 注意：简单落球模型的吞吐不能用于估计 54 块接触密集的 Jenga 场景；后者需单独测量。

### 里程碑提交

- `91d31ce`：环境搭建、依赖锁定、MuJoCo CPU/Viewer 预检及 `.gitignore`。
- `45561ce`：文献库、54 块仿真、Benchmark 草案、四类策略、dev 试点、统计分析和论文工作稿。
- 两次提交均已推送至 Private 远程 `origin/main`。
- 冻结清单 `docs/benchmark_freeze_v1.json` 记录 12 个 test 场景承诺哈希和 17 个 artifact 哈希；正式 test 后将只更新结果文档，不修改冻结规则。

### 文献与研究假设

- 文献库收录 26 条论文/官方资料/预印本/三级参数线索，BibTeX 共 29 条。
- 已确认真机 Jenga 抽取已有规划、多感官学习和人在环 RL 成果；本项目不重复“能否抽出”这一已解决问题。
- 研究切入点确定为：未知摩擦/接触拓扑下的安全选块与抽取、在线安全度量、不可逆风险约束下的主动实验设计。
- 标准尺寸 `75×25×15 mm` 仅为三级线索；没有可靠的官方单块质量或 Jenga 专用木—木摩擦实测值。20 g 与 μ=0.55 保持暂定仿真参数。

### 54 块仿真与物理验证

- 实现 18 层×3 块自由刚体、相邻层正交、确定性 reset、质量/摩擦随机化、姿态扰动和持续外力抽取。
- `tests/test_simulation.py`：7 passed。
- `scripts/validate_physics.py`：全部通过，耗时 37.34 s。
- 静态沉降 2.5 s：0 块倒塌，最大倾角 0.00417°，624 个接触。
- 摩擦对照位移：低力 0.00429 m、高力 0.28083 m、无摩擦 0.40756 m。
- 相同 seed 的 reset 与 rollout 最大差异均为 0.0。
- 0.001/0.002/0.004 s 与 Newton/CG/PGS 组合均保持有限状态；这是局部敏感性检查，不是收敛性证明。

### Benchmark 与基线

- v1 聚焦单块安全抽取；完整 extraction-to-tray 设计保留为未来 v2 草案。
- 实现 random、static_com、robust_com 三类策略和共享力/速度控制器。
- 修复了 MuJoCo `wxyz` 四元数与 SciPy `xyzw` 顺序不一致、外力累加、同层邻居识别和倾角坍塌判据问题。
- 增加回归测试后，全套测试达到 41 passed。

### 真实实验诊断

- 初版 static_com 选择顶层中间块，导致邻块失去支撑并倾倒；保留失败结果 `results/smoke_static_com.jsonl`。
- 修正局部支撑惩罚和四元数顺序后，static_com 选择顶层边缘块 51，robust_com 选择边缘块 53。
- 两个 nominal 冒烟 episode 均成功：约 3.14 s 达到净空阈值，0.5 s 观察窗内无坍塌；非目标最大位移约 3.75 mm，最大倾角约 0.37°。
- 54 块场景实测约 200–250 physical steps/s（取决于接触状态），不能使用简单落球模型的 200k steps/s 进行实验规模估算。

### 确认实验与冻结

- 安全阈值扫描（24 episodes）显示 support-aware 保守控制器在所有阈值下均无成功；5/10/15 mm 零坍塌，20 mm 出现 1 次停止后坍塌。
- static COM 匹配消融显示 15 mm 门控为 4/6 成功、0 坍塌，优于 20 mm 的 4/6 成功、1 坍塌。
- 新 dev seeds 10100–10111 的 48-episode 确认实验：random 1/12 成功、11 坍塌；static_com 7/12、4 坍塌；robust_com 7/12、4 坍塌；static_com_gated 6/12、0 坍塌、5 次主动停止、1 次超时。
- 结果表明 static_com_gated 是安全优先改进，不是全面成功率提升；perturbed 场景全部主动放弃。
- 全套自动测试达到 43 passed。
- Benchmark v1.0.0 已冻结，test 场景承诺哈希为 `b62324523cb52290892c273624ea3913bc7ba45d073d78e47f14d5c9e909a58a`。
- 冻结后执行唯一一次独立 test（48 episodes）：random 1/12 成功、11 坍塌；static_com 6/12、6 坍塌；robust_com 7/12、5 坍塌；static_com_gated 5/12、0 坍塌、7 次主动安全停止。
- static_com_gated 相对 static_com 的坍塌率差为 -50 个百分点（95% CI [-75, -25]，p=0.03125），成功率差为 -8.3 个百分点（p=1.0）；结论是安全性—覆盖率权衡，不是全面成功率提升。
- 正式 test 后未修改冻结代码、配置、指标或阈值，只更新结果报告和论文文档。

### 协作与 API 使用

- 文献、Benchmark、仿真、分析任务使用独立子 Agent；写入范围互不重叠。
- 首批两个子 Agent 因默认模型路由不可用而失败，未产生文件或 token 输出；改用显式 `step-api/step-5` 后重启。
- 已报告的子 Agent 用量：文献 183,176 in / 35,690 out；仿真 173,386 / 42,087；Benchmark 规范 107,534 / 32,710；分析 92,310 / 38,090。
- 物理仿真循环完全本地执行，不在每个时间步调用模型 API。

## 第二阶段：不可逆风险约束下的主动接触辨识

### 审计与新问题

- 审计发现 v1 策略可读取完整 env/model/data，且 `get_block_state()` 暴露真实质量；static/support 策略和控制器实际使用真实质量。
- 策略 RNG 与物理随机化共用公开小 seed，审计通过暴力搜索恢复 seed 20007。
- 真实质量泄漏影响实验：true mass 7/12 成功、4 坍塌；nominal mass 8/12、4 坍塌，但多个场景结果改变。
- 深读 GBDM 后确认：其使用仿真真值质量、接触边和全塔状态，没有主动探测、后验校准或不可逆风险约束。
- 选择新课题：不可逆风险约束下的主动接触辨识。

### v2 实现

- 建立不可变 Observation，策略不接收 env/model/data 或真实材料参数。
- 物理、扰动、策略随机流域分离。
- 实现接触力观测、受限力斜坡探测、摩擦后验、风险归一化信息增益、主动弃权和 Oracle 诊断。
- 分离 safety_violation 与 structural_collapse；控制器使用名义质量并限制最终三维力。

### 实验结果

- 微探测 9/9 无结构坍塌；统一 10 mm 上限下，摩擦 0.3/0.5/0.7 的到限时间约 0.249/0.311/0.353 s。
- Dev pilot：active_probe_static 4/6 成功，no_probe 1/6，random probe 3/6；后验相关约 0.986。
- 12 场景 dev 确认：active_probe_static 与 no_probe 均 4/12 成功，但 active 安全违规 7 vs 4；辨识校准好但任务收益消失。
- 风险感知迭代：0.62 阈值下 4/12 成功、2 安全违规、5 弃权，utility 0.167；Oracle 0.250。
- OOD：active risk-aware utility 0.250，no_probe -0.083，random 0.000，Oracle 0.333。
- 冻结正式 test（24 场景×5 方法）：active risk-aware 4/24 成功、9 安全违规、utility -0.208；no_probe 10/24、9、0.042；random 11/24、8、0.125；Oracle 10/24、4、0.250。
- 确认性比较 Holm 校正后无显著信号；主假设被拒绝。

### 科学结论

- 全局摩擦后验校准良好（test 相关约 0.961），但不能迁移到未探测目标块。
- 单阈值弃权忽略块间异质性和局部结构状态；信息增益不等于任务效用。
- 第二阶段形成真实负结果和机制解释，未用 test 重调阈值或重跑。
- 下一研究问题：目标级接触状态、块间异质性与结构风险联合建模，或同块探测—恢复—抽取。

### 第二阶段 API 使用

- 文献子 Agent：294,621 in / 34,998 out。
- 审计子 Agent：219,050 in / 33,670 out。
- 环境子 Agent：166,067 in / 47,020 out（连接错误终止，但文件已交付并测试）。
- 批量仿真全部本地 CPU 执行，4 workers；未使用云端 GPU。
