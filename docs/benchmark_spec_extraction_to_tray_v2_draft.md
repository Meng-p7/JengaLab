# JengaLab 54-Block Jenga Extraction Benchmark Spec v1

- 状态：`DRAFT v1.0`，用于仿真标定与评审；未冻结前不得作为正式测试榜单。
- 范围：仅定义基准、协议、指标和记录格式，不包含实现代码。
- 运行目标：MuJoCo 4.1.0，CPU/headless，无 GPU、无网络、无外部模型服务。
- 主榜单任务：在共享、力限位的抽取技能上，由策略依次选择木块并完成 54 块“从塔中抽出并稳定放入指定输出位”的任务。
- 非目标：标准 Jenga 的逐层重新码放游戏规则、真实机器人迁移、低层连续控制策略排名、GPU 渲染质量。

## 1. 规范用语与草案标记

- `MUST`、`MUST NOT`、`SHALL` 为冻结后的规范性要求。
- `【DRAFT-CAL】` 表示该数值、阈值或流程必须经过 train/dev 仿真标定；标定记录和最终取值须在冻结前写回本文件。
- 未标记的几何、任务和统计定义为规范性定义。
- 本文件中的 `seed` 均指整数随机种子；场景生成器 MUST NOT 使用 Python 内置 `hash()` 或其他进程相关随机化。

## 2. 任务定义

### 2.1 标准塔几何

塔由 54 个相同长方体木块组成，共 18 层，每层 3 块，相邻层旋转 90°。采用 SI 单位：

| 参数 | 取值 |
|---|---:|
| 木块长 `L` | 0.075 m |
| 木块宽 `W` | 0.025 m |
| 木块高 `H` | 0.015 m |
| 层数 | 18 |
| 每层块数 | 3 |
| 塔底占地 | 0.075 m × 0.075 m |
| 塔标称高度 | 0.270 m |

木块 ID 为 `0..53`；`layer = id // 3`，`slot = id % 3`。偶数层长轴沿世界 `x`，奇数层长轴沿世界 `y`。每层三个块沿短轴方向并排，标称中心偏移为 `-W, 0, +W`。所有木块在 MuJoCo 中为具有 free joint 的刚体；桌面为固定刚体。

输出区为同一桌面上的 6×9 个虚拟标记位，不做物理隔板。位次按木块 ID 固定，避免把“放在哪里”混入选块指标。输出区尺寸和相对塔位 MUST 在 canonical MJCF 中固定并记录哈希。

### 2.2  episode 目标

每个 episode 从完成扰动并静止的 54 块塔开始。策略每次请求共享技能抽取一个尚未完成的木块：

1. 从塔端面接近并力限位夹取；
2. 沿木块长轴水平抽出，直到完全离开塔包络；
3. 抬起并搬运到该木块 ID 对应的输出位；
4. 释放并等待稳定。

一个木块只有在满足“离开塔包络、被夹持、释放后在指定输出位稳定”后才计为 `placed`。v1 主榜单不把木块重新插回塔顶；因此这是标准几何下的 extraction-to-tray 基准，不是完整 Jenga 码放游戏。

### 2.3 策略边界

主榜单固定共享运动技能，只比较高层决策，以保证 random、COM 和 robust 方法使用相同接触动力学、控制器、动作空间和算力上限。机器人/夹爪使用 canonical MJCF 中固定的 6-DoF 末端阻抗控制抽象，具有碰撞几何和力限制；策略 MUST 通过基准 API 选择 `block_id` 与抽取端 `end_sign`，不得直接设置木块位姿、速度、质量、摩擦或接触参数。低层连续控制 track 不属于 v1 正式得分。

## 3. 可观测信息与隐藏信息

### 3.1 策略可观测信息

每次决策时，策略获得同一版本的低维观测：

- 54 块木块的 ID、当前位姿、线速度、角速度、`placed` 标志；
- 夹爪位姿、开合量、夹持力/接触力摘要；
- 由当前几何和接触推导的 `eligible_block_ids`、每块可用 `end_sign`；
- 当前已放置块数、剩余 episode 预算、终止状态；
- 由观测几何计算的支撑图或等价支撑摘要。

观测 MUST NOT 包含真实质量、摩擦、接触柔度、场景 manifest、随机数状态、未来接触或评估器私有标签。策略可在线估计这些量，但只能使用已暴露观测和历史动作。

### 3.2 评估器私有信息

真实质量、摩擦、接触参数、初始扰动增量和场景 seed 仅保存在评估器侧 manifest 中，用于复现、分层分析和最终审计。正式测试结束前不得向参评方释放 test manifest。

## 4. 不确定性与初始扰动

### 4.1 参数模型

所有随机量使用独立子流生成，并在场景 manifest 中记录。木块质量采用截断 log-normal；摩擦采用每块木块的潜变量，块间摩擦由 `sqrt(mu_i * mu_j)` 组合，块与桌面摩擦取 `mu_i`。canonical 模型 SHALL 使用显式 contact pair 实现该组合，不得依赖求解器默认的 geom 摩擦合成规则。MuJoCo 摩擦向量的滑动、扭转、滚动分量比例在 canonical 配置中固定。【DRAFT-CAL：扭转/滚动比例与 `condim`】

接触不确定性通过每个木块 geom 的 `solref` 与 `solimp` 参数变化实现；桌面使用固定参考值。参数变化 MUST 保持求解器稳定，并在标定中排除初始穿透和爆炸速度。

| 因素 | 标称/范围草案 | 理由 |
|---|---|---|
| 木块质量 | 中心 0.018 kg；D1 0.0165–0.0195 kg，D2 0.014–0.024 kg，D3 0.012–0.026 kg | 0.075×0.025×0.015 m³ 木材体积对应约 18 g；范围覆盖含水率、木材密度和制造差异。【DRAFT-CAL】 |
| 滑动摩擦 `mu` | D1 0.42–0.50，D2 0.28–0.55，D3 0.22–0.65 | 覆盖常见木材干燥/接触面差异，同时避免过低摩擦导致所有策略必然失败。【DRAFT-CAL】 |
| 接触时间常数 | D1 0.018–0.022 s，D2 0.012–0.030 s，D3 0.008–0.040 s | 表示木材、表面处理和接触刚度差异；须由 timestep 收敛性验证。【DRAFT-CAL】 |
| 接触阻尼比 | D1 0.95–1.05，D2 0.85–1.15，D3 0.75–1.25 | 表示接触耗散差异，过高或过低均可能造成数值伪影。【DRAFT-CAL】 |
| `solimp.dmin` | D1 0.95–0.98，D2 0.90–0.99，D3 0.85–0.995；`dmax=1.0` | 表示接触阻抗差异；与 `solref` 共同标定。【DRAFT-CAL】 |
| 塔基平移 | D1 ±0.3 mm，D2 ±0.6 mm，D3 ±1.0 mm | 覆盖放置误差和视觉定位误差。【DRAFT-CAL】 |
| 塔基偏航 | D1 ±0.15°，D2 ±0.30°，D3 ±0.50° | 覆盖塔体初始摆位误差。【DRAFT-CAL】 |
| 单块平面偏移 | D1 ±0.05 mm，D2 ±0.15 mm，D3 ±0.25 mm | 覆盖制造尺寸、码放误差；采样后须做穿透拒绝。【DRAFT-CAL】 |
| 单块高度偏移 | D1 ±0.02 mm，D2 ±0.05 mm，D3 ±0.08 mm | 覆盖层间微小间隙和表面不平整。【DRAFT-CAL】 |
| 单块偏航 | D1 ±0.10°，D2 ±0.20°，D3 ±0.35° | 覆盖木块旋转误差；须限制相邻块穿透。【DRAFT-CAL】 |

初始扰动在塔组装后、正式计时前施加，然后以零初速度重力沉降。沉降结束条件为所有木块最大线速度 `<1e-3 m/s`、最大角速度 `<1e-2 rad/s` 持续 0.2 s；最多沉降 3.0 s。【DRAFT-CAL：阈值与上限】若无法稳定，场景生成器使用确定性 attempt 子流重采样，最多 8 次；仍失败则记录为 invalid scenario，不得静默删除。

### 4.2 难度层级

| Tier | 名称 | 定义 | 目的 |
|---|---|---|---|
| D1 | Nominal-Mild | 窄质量/摩擦/接触范围，最小初始扰动 | 验证任务与控制器可行，提供参照上界 |
| D2 | Uncertain | 物理不确定性的主要标称分布 | 正式主端点；模拟真实木材与码放差异 |
| D3 | Stress | 更宽的质量、摩擦、接触和初始扰动 | 评估尾部鲁棒性与分布外退化 |

三档使用相同塔几何、任务规则、共享技能、动作预算和统计单位。正式报告 MUST 分档报告，不得只给跨档平均值。

## 5. 确定性场景生成与数据划分

### 5.1 生成算法

场景生成器 MUST 满足：

1. 输入为 `benchmark_version`、`split`、`tier`、`scenario_index`、`replicate` 和对应 master seed；
2. 物理量子流使用域分离字符串 `JENGALAB_BENCH_V1/{split}/{tier}/{scenario_index}/physical/{substream}`；扰动与策略子流使用 `JENGALAB_BENCH_V1/{split}/{tier}/{scenario_index}/{replicate}/{substream}`；二者均与 SHA-256 派生 256 位种子，取前 8 字节小端整数初始化 `numpy.random.Generator(PCG64)`；
3. `substream` 至少包括 `mass`、`friction`、`contact`、`perturbation`、`policy`，各子流不得相互消耗随机数；同一场景的物理参数不随 replicate 改变；
4. 先采样隐藏物理参数，再采样初始扰动，执行穿透检查和沉降；所有拒绝/重采样次数写入 manifest；
5. 输出 canonical MJCF 实例、场景 manifest 和 `scenario_sha256`；相同输入 MUST 在固定依赖版本下产生逐字节相同 manifest 与相同初始状态。

正式场景 manifest 至少包含：块 ID、层/槽位、质量、潜变量摩擦、块间/块桌面摩擦、geom 接触参数、扰动增量、输出位、seed、生成器版本和所有拒绝记录。

### 5.2 train/dev/test 隔离

| Split | master seed 策略 | 场景数草案 | 用途 |
|---|---|---:|---|
| train | 公开固定值 `0x4A454E4741545241494E303031` | 每档 512 | 策略训练；不得用于正式 test 调参 |
| dev | 公开固定值 `0x4A454E4741444556303031` | 每档 64 | 阈值标定、基线选择、消融和功效分析 |
| test | 评估器在冻结前生成的 256 位随机值 | 每档 48 | 仅一次正式评估；冻结前保密 |

`scenario_index` 在三个 split 中使用互不重叠的命名空间，并由不同 master seed 域分离。即使 index 相同，也 MUST 视为不同场景。生成器须检查 train/dev/test 的 `scenario_sha256` 无重复。

正式 test 使用 48 个场景/档、每个场景 2 个 replicate，共 96 episodes/档、288 episodes/方法。【DRAFT-CAL：场景数与 replicate 数须由 dev 功效和 CPU pilot 最终确定】replicate 只派生初始扰动子流和策略 RNG 子流；同一 `(tier, scenario_index, replicate)` 在所有方法间共享，即 common random numbers。

### 5.3 防泄漏规则

- 冻结前只公布 test master seed 的 SHA-256 commitment；正式评估后公布 seed 和 test manifest。
- 参评方不得访问 test 场景参数、评估器私有文件、其他方法 test 输出或 test 失败案例。
- 方法选择、超参数、提示词、阈值和早停规则只能使用 train/dev；不得根据 test 结果修订并重跑同一版本。
- 共享控制器、场景生成器和指标代码可以公开，但公开代码不得包含 test seed 或 test manifest。
- 正式 test 的每个场景对所有方法使用相同 seed、replicate、控制器、输出位和动作预算。

## 6. Episode 协议与 API

### 6.1 计时与预算

| 项目 | 草案值 | 说明 |
|---|---:|---|
| MuJoCo 主 timestep | 0.002 s（500 Hz） | 接触稳定优先；须做收敛性检查。【DRAFT-CAL】 |
| 共享低层控制器频率 | 100 Hz | 接收高层技能目标并输出力限位命令。【DRAFT-CAL】 |
| 高层策略调用 | 每次选块 1 次 | 正常最多 54 次有效调用；无效调用另计 |
| episode 模拟预算 | 1800 s | 所有放置、失败和终止均计入。【DRAFT-CAL】 |
| 单次策略调用 wall-time 上限 | 2 s | 超时视为无效调用。【DRAFT-CAL】 |
| 每 episode 策略总 wall-time 上限 | 120 s | 防止用无限推理换成功率。【DRAFT-CAL】 |
| 放置稳定等待 | 0.5 s | 位置、姿态和速度同时满足阈值。【DRAFT-CAL】 |

模拟预算从沉降结束开始，到成功、失败或超时结束。重置、场景生成和初始沉降单独记账，不计入策略 episode 模拟时间，但计入总 wall-time。

### 6.2 动作空间

有效动作：

```text
SelectExtractPlace(block_id: int 0..53, end_sign: -1 | +1)
```

- `eligible_block_ids` 由当前观测几何计算：木块未 `placed`、至少一个端面有 `≥5 mm` 夹持净空、接近通道无其他 geom 阻挡且在工作空间内；净空阈值须在 dev 上标定。【DRAFT-CAL：5 mm】
- `block_id` MUST 属于当前 `eligible_block_ids` 且未 `placed`；
- `end_sign` MUST 属于该块当前可用端面集合；
- 无效动作不改变环境，但计一次 `invalid_action`；累计 3 次则 episode 失败；
- 策略不得在一次动作中指定隐藏物理参数、直接位姿、接触力或绕过共享技能；
- 共享技能须记录实际夹持块 ID；若夹到邻块或滑脱，按目标夹取失败处理。

### 6.3 共享抽取技能

技能顺序固定为 `approach → close → pull → lift → transfer → lower → release → settle`。所有方法使用相同 PID/阻抗参数、速度上限、加速度上限和力限制。【DRAFT-CAL：以下控制器参数】

- 接近速度 `≤0.05 m/s`，抽取速度 `≤0.02 m/s`，搬运速度 `≤0.05 m/s`；
- 夹爪法向力上限 `≤10 N`，目标夹持力约 `3 N`；
- 接触安全力上限 `≤20 N`；
- 抽取失败判据：夹持后 1.0 s 内未建立稳定夹持，或抽出 0.2 s 内滑脱；
- 输出位放置阈值：中心平面误差 `≤5 mm`、高度误差 `≤2 mm`、偏航/俯仰/横滚 `≤10°`、速度 `≤0.01 m/s` 且角速度 `≤0.05 rad/s`，持续 0.5 s。

### 6.4 终止条件

episode 在以下任一条件发生时终止：

- `success`：54 个初始木块全部 `placed`，且无 collapse、无安全失败、未超时；
- `tower_collapse`：任一非目标、非已放置木块中心高度相对沉降基线下降 `>0.030 m`（2 个块高），或 1.0 s 内至少 3 个此类木块水平位移 `>0.020 m`；
- `target_drop`：目标木块在释放后既未稳定进入输出位，也未留在塔上可继续抽取的状态；
- `force_violation`：夹爪或木块接触力超过配置上限；
- `workspace_violation`：夹爪或木块越过 canonical 工作空间边界；
- `timeout`：超过模拟预算、单次推理上限或总推理上限；
- `no_eligible_action`：尚有未放置木块但 `eligible_block_ids` 为空，无法继续合法抽取；
- `invalid_action_limit`：无效动作达到 3 次；
- `harness_error`：求解器 NaN、无限值或场景无效；此类 run 不得计入方法成绩，须对所有方法使用同版本重跑。

## 7. 成功、失败与安全定义

### 7.1 木块状态机

每个木块状态为 `in_tower → held → placed`。允许的旁路仅为失败终止；不得把已释放但未稳定的木块直接标记为 `placed`。`ExtractionCompletion` 只统计 `placed` 木块数，避免把“夹出来”误算为完成。

### 7.2 非目标扰动

以沉降完成时的位姿为基线。任一非目标、非已放置木块满足以下任一条件即记录一次 safety violation：

- 平面位移 `>2 mm`；
- 偏航/俯仰/横滚变化 `>5°`；
- 中心高度下降 `>2 mm`。

上述阈值用于安全事件统计；达到 collapse 条件时 episode 立即失败。共享技能正常抽取允许目标块和与其直接接触的块产生微小运动，但阈值必须在 dev 上校准，避免把求解器噪声当作不安全。【DRAFT-CAL：2 mm、5°、2 mm】

### 7.3 失败后的数据处理

失败 episode 保留终止前的全部放置数和安全事件，不截断失败样本。时间类指标同时报告：

- 全样本值：失败 run 使用终止时间，放置数为 0 时明确标记；
- 成功样本值：仅用于诊断，并同时报告成功样本数，禁止用它替代主端点。

## 8. 指标

设 `e` 为 episode，`s` 为场景，`t` 为 tier，`m` 为方法。所有比例均在对应集合上求均值；场景级指标先对 replicate 求均值。

| 指标 | 定义 | 方向 |
|---|---|---|
| `SuccessRate` | `mean(1[episode=success])` | 越高越好 |
| `ExtractionCompletion` | `mean(placed_blocks / 54)` | 越高越好 |
| `CollapseRate` | `mean(1[tower_collapse])` | 越低越好 |
| `SafetyViolationRate` | `mean(1[至少一次非目标 safety violation])` | 越低越好 |
| `UnintendedMotionScore` | `mean(触发非目标阈值的木块数 / 54)` | 越低越好 |
| `PeakForceRatio` | 最大接触/夹持力除以配置上限；报告 p95 | 越低越好 |
| `WorkspaceViolationRate` | `mean(1[workspace_violation])` | 越低越好 |
| `WorstTierSuccessRate` | `min_t SuccessRate_t` | 越高越好 |
| `RobustnessGap` | `SuccessRate_D1 - SuccessRate_D3` | 越低越好 |
| `CVaR25Completion` | 场景级 `ExtractionCompletion` 最低 25% 的均值 | 越高越好 |
| `TimePerExtraction` | `episode_sim_seconds / max(placed_blocks, 1)` | 越低越好 |
| `ActionsPerExtraction` | 有效高层动作数 / `max(placed_blocks, 1)` | 越低越好 |
| `PathPerExtraction` | 夹爪路径长度 / `max(placed_blocks, 1)` | 越低越好 |
| `WallSecondsPerEpisode` | 端到端 wall-time，含 reset、沉降、推理、物理和记录 | 越低越好 |
| `PolicySecondsPerEpisode` | 所有策略推理 wall-time 之和 | 越低越好 |
| `SimSecondsPerEpisode` | 正式 episode 的模拟时间 | 越低越好 |

主端点为 D2 `SuccessRate`。共同关键次要端点为 D3 `SuccessRate`、`ExtractionCompletion`、`CollapseRate` 和 `SafetyViolationRate`。效率指标不得以跳过安全放置或减少稳定等待来“优化”；所有方法使用相同稳定等待和终止规则。

## 9. 统计分析

### 9.1 分析单位与配对

- 独立统计单位为 `scenario = (tier, scenario_index)`；两个 replicate 先求场景级均值，不得当作两个独立样本。
- 方法比较使用配对差分：同一场景、同一 replicate 的 seed、物理参数、初始扰动、输出位和控制器完全相同。
- 主分析集合为冻结前预先注册的全部有效 test 场景；不得剔除失败、崩溃或“太难”的场景。
- `harness_error` 场景必须记录原因；修复后对所有方法用同版本、同 seed 重跑，并在报告中列出替换记录。

### 9.2 主检验与置信区间

对方法 `m` 相对于 Static COM 的 D2 `SuccessRate`：

1. 计算每个场景的配对均值差 `d_s = SR_m,s - SR_COM,s`；
2. 报告平均配对差、场景级配对风险差及 95% BCa bootstrap 置信区间，bootstrap 重采样场景 10,000 次；
3. 主检验为场景级配对置换检验：在每个场景内同步置换两个方法的标签，计算平均配对差，进行 10,000 次置换，双侧 p 值按 `(1 + #|T*| >= |T_obs|) / (B + 1)` 计算；
4. 以 `alpha=0.05` 判断优效性；同时报告效果大小，禁止只报告 p 值。

补充检验：

- 对 replicate 级二元成功结果报告 exact McNemar 检验和 discordant pair 数，但明确其未校正场景聚类，仅作辅助；
- 对 `ExtractionCompletion`、`TimePerExtraction` 等连续指标使用场景级配对置换检验；可同时报告 Wilcoxon signed-rank 作为敏感性分析；
- 单方法比例的描述性 95% 区间可使用 Wilson interval，但正式方法比较以场景级配对区间为准。

### 9.3 多重比较与功效

- 确认性比较族：所有参评方法相对 Static COM 的 D2 `SuccessRate`；族内使用 Holm-Bonferroni 校正。
- D3、安全、效率和消融为预先声明的次要/探索性分析，必须标注，不得在事后升级为确认性结论。
- 正式样本量暂定 48 场景/档、2 replicate；dev Pilot 须以 80% power 检测 10 个百分点的配对 `SuccessRate` 差异、双侧 `alpha=0.05` 进行评估。【DRAFT-CAL】
- 若功效不足，只能在冻结前提高场景数并更新本 spec；正式 test 开始后不得按中途结果增加样本、提前停或换 seed。

### 9.4 报告要求

每个方法、每个 tier 必须报告：有效 episode 数、场景数、主指标均值及 95% CI、配对差及 95% CI、p 值、失败原因分布、效率分布（中位数/p95）和 runtime。所有分析脚本、随机化计划和排除记录须在冻结时哈希。

## 10. 基线

所有基线使用相同观测、共享技能、动作预算、失效规则和配对 seed。基线不得读取 manifest 或隐藏参数。

### 10.1 Random

在每个决策点，从 `eligible_block_ids` 中均匀抽取 `block_id`，再从可用端面中均匀抽取 `end_sign`。随机数使用该 `(scenario, replicate)` 的 `policy` 子流。Random 是下界，不进行任何基于稳定性的筛选。

### 10.2 Static COM

Static COM 仅使用当前可观测几何、名义等质量标称值和支撑图：

1. 对候选块 `i`，临时移除该块，计算仍与桌面连通的剩余塔块集合 `R_{-i}`；
2. 用名义质量 0.018 kg 计算 `C_{-i}`；
3. 将 `R_{-i}` 与桌面之间的竖向接触补丁投影到地面，取凸包 `P_{-i}`；计算 `C_{-i}` 到凸包边界的带符号距离 `margin_{-i}`，内部为正；
4. 计算 `load_above(i)`，即移除 `i` 后会失去桌面支撑路径的剩余木块数；
5. 按字典序最大选择：`(1[margin >= margin_min], margin, -load_above, -layer, -block_id)`；端面选择净空较大者，净空相同取较小 `end_sign`。

`margin_min=0.005 m` 为草案阈值。【DRAFT-CAL】若所有候选 `margin<0`，选择最接近 0 的候选；若移除候选后塔中无剩余木块，则该候选直接获胜。该基线不使用真实质量、摩擦或接触柔度。

### 10.3 可选 robust 变体

- `Robust-COM`：从公开不确定性范围生成 32 个确定性 Latin-hypercube 质量/姿态样本，样本使用公开固定 seed 且跨场景一致；对每个候选计算最坏情形的 `margin`，按最坏情形 margin 最大选择；不得使用该场景的真实隐藏抽样值。
- `Robust-COM-Friction`：在 `Robust-COM` 上增加由历史观测估计的摩擦裕度；估计器和超参数须在 dev 上固定。
- 可选 `Oracle-COM` 仅作为诊断上界，允许评估器注入真实质量/接触信息，不得进入正式排名。

## 11. 消融与泛化

以下实验只在 train/dev 或独立公开 OOD 集上进行，正式 test 不得用于选择消融配置。

| 实验 | 变量 | 目的 |
|---|---|---|
| Uncertainty OFAT | 在 D2 基线中分别只随机化 mass、friction、contact、perturbation | 分离退化来源 |
| Tier transfer | 用 D1/D2 训练或调参，在 D3 dev/OOD 评估 | 评估分布外鲁棒性 |
| Seed generalization | train seed 与 dev seed 的场景参数/扰动完全换代 | 检查记忆场景而非学习策略 |
| Robust baseline | Static COM vs Robust-COM | 验证显式不确定性建模收益 |
| Observation noise | 给位姿/速度加入校准后的高斯噪声和延迟 | 检查感知误差敏感性 |
| Controller sensitivity | 力上限、抽取速度、稳定等待的有限扰动 | 区分决策收益与控制器调参 |
| OOD friction/mass | 使用超出正式范围但物理可行的窄分布 | 评估尾部外推，不纳入主排名 |

消融必须保持场景 seed、控制器和统计方法不变，并报告与完整 D2 的配对差。OOD 集使用单独 master seed，且不得与 train/dev/test 重叠。

## 12. 原始数据 schema

每个 run 生成不可变目录，文件名和字段名使用英文。原始数据须足以复算所有指标。

| 文件/对象 | 必需字段 |
|---|---|
| `episode.json` | `schema_version`、`benchmark_version`、`method`、`method_version`、`artifact_sha256`、`split`、`tier`、`scenario_index`、`replicate`、`physical_seed`、`perturbation_seed`、`policy_seed`、`scenario_sha256`、`termination`、`placed_ids`、`placed_count`、`safety_events`、`metrics` |
| `scenario_manifest.json` | 生成器版本、全部隐藏参数、初始扰动、拒绝/重采样记录、输出位、seed、manifest SHA-256；评估器私有，test 结束前不得释放 |
| `actions.jsonl` | `step`、`sim_time`、`wall_time`、`observation_sha256`、`eligible_ids`、`action`、`valid`、`policy_latency_ms`、`selected_block_id`、`end_sign` |
| `events.jsonl` | `event_id`、`sim_time`、`event_type`、`block_id`、`pose_before/after`、`force`、`threshold`、`termination_reason`；事件类型至少含 `grasp`、`slip`、`release`、`placed`、`unintended_motion`、`collapse`、`force_violation`、`workspace_violation` |
| `states.parquet` | 每个控制 tick 的 `step`、`sim_time`、54 块位姿/速度、夹爪位姿/力、接触对与法向力摘要、`placed_mask` |
| `runtime.json` | reset、settle、policy、physics、control、logging 的 wall/CPU 时间、调用次数、线程数和硬件信息 |
| `config.json` | canonical MJCF/机器人/夹爪/控制器/指标配置的 SHA-256、timestep、控制频率、预算、阈值、依赖版本 |
| `stdout.txt` / `stderr.txt` | 原始运行日志；不得包含密钥或凭据 |

`states.parquet` 至少保存初始沉降完成状态、每次动作前后状态、每次接触事件状态和终止状态；是否保存全部 500 Hz 物理步由存储预算决定，但 MUST 保存足以复算指标的 100 Hz 控制状态。【DRAFT-CAL：存储采样频率】

公开原始数据时，test manifest 仅在正式评估结束后随结果一起释放；不得只释放成功案例或筛选后的视频。

## 13. Runtime 与 API 记账

### 13.1 参考运行环境

- 4 vCPU、8 GiB RAM、无 GPU、禁用网络；Linux 容器或记录完整的 Windows/macOS 环境信息。
- MuJoCo 物理线程固定为 1；策略最多使用 4 个线程；禁止通过提高线程数获得未声明优势。
- 默认 headless、不渲染；渲染时间若计入，必须所有方法一致并单列。
- 依赖版本须锁定；至少记录 Python、NumPy、SciPy、MuJoCo、pandas 和 CPU 型号。

### 13.2 记账字段

每个 episode MUST 记录：

- `reset_wall_s`、`settle_wall_s`、`policy_wall_s`、`physics_wall_s`、`control_wall_s`、`logging_wall_s`、`total_wall_s`；
- `process_cpu_s`、`physics_steps`、`control_ticks`、`policy_api_calls`、`valid_actions`、`invalid_actions`、`observation_count`；
- `policy_p50_ms`、`policy_p95_ms`、`policy_max_ms`、`policy_timeout_count`；
- `render_frames`、`render_wall_s`、`peak_rss_mb`。

效率主报告使用 `SimSecondsPerEpisode` 和 `WallSecondsPerEpisode` 的中位数/p95；`PolicySecondsPerEpisode` 用于识别“高成功率但推理不可行”的方法。日志和指标计算时间不得伪装成策略推理时间。

## 14. 冻结与版本控制

### 14.1 冻结包

正式 test 前，评估器须冻结并公布以下内容的 SHA-256 清单：

1. canonical MJCF、54 块几何、桌面、输出区和机器人/夹爪模型；
2. 场景生成器、seed 派生规则、train/dev manifest 和 test seed commitment；
3. 共享抽取控制器、观测构造、API schema、终止逻辑；
4. 指标、统计分析脚本、基线代码和基线超参数；
5. 依赖锁文件、参考硬件/容器配置；
6. 本 spec 的最终版本和全部 `【DRAFT-CAL】` 的替换值。

冻结包版本使用语义化版本，例如 `jengalab-bench-1.0.0`。任何影响场景、动力学、控制器、观测、指标或统计的变化都 MUST 生成新版本，例如 `1.1.0`，并对所有方法全量重跑；不得只重跑受影响方法或保留旧 seed 混合报告。

### 14.2 正式测试流程

1. 在 dev 上完成标定、功效分析和运行时间预算检查；
2. 生成并公示 test seed commitment，冻结全部 artifact；
3. 参评方提交不可变方法 artifact 和配置哈希；提交后不得修改；
4. 评估器按预注册的随机化方法顺序执行正式 test，先在公开 warm-up 场景上预热；
5. 每个方法只进行一次正式评估；同一场景不因结果好坏重跑；
6. 仅 `harness_error` 可触发同版本全方法重跑，并记录原因和新 run ID；
7. 正式结束后公布聚合结果、配对分析、失败分布、runtime 和 test manifest。

### 14.3 变更与无效结果

- 冻结后修改任何规范组件，旧结果立即失效，必须使用新版本重新生成 test 或全量重跑。
- 若 test seed 在正式评估前泄漏，该 test 集作废并重新承诺新 seed。
- 若发现影响所有方法的评估器 bug，修复须版本化，并对全部方法使用相同修复版本重跑；不得利用 bug 修复带来的收益偏袒单一方法。
- 禁止按方法分别选择 seed、场景子集、控制器参数或失败重跑。

## 15. 仿真标定清单

以下项目全部完成并签字后，`DRAFT v1.0` 才可冻结为 `v1.0.0`。

| 编号 | 标定项 | 通过标准草案 |
|---|---|---|
| C1 | timestep 收敛性 | 在至少 10 个 dev 场景上比较 250/500/1000 Hz；`SuccessRate` 差异 `<5` 个百分点，且无发散/穿透 |
| C2 | 接触参数稳定性 | D1–D3 全部 test-like dev 场景可沉降；NaN、爆炸速度、初始穿透率为 0 |
| C3 | 扰动有效性 | 初始扰动确实改变场景哈希和结果；稳定沉降成功率 `≥99%` |
| C4 | 控制器可行性 | 共享技能在 D1 的 scripted/静态最优选块诊断中完成率 `≥80%`，证明任务可解 |
| C5 | 基线区分度 | Random 与 Static COM 的 dev `SuccessRate` 或 `ExtractionCompletion` 有可测差异；若完全不可分，检查控制器是否主导 |
| C6 | 安全阈值 | 2 mm/5°/2 mm 阈值不会把正常求解器噪声大量计为违规，且能捕获真实倒塔 |
| C7 | 力/速度/放置阈值 | 无频繁假性滑脱；放置稳定判据与人工事件抽查一致率 `≥95%` |
| C8 | 运行时间 | 参考硬件上每个方法完整正式套件 `≤12 CPU-hours`，单 episode p95 wall-time 在预算内 |
| C9 | 统计功效 | 48 场景/档对 10 个百分点配对差异的 power `≥80%`；不足则冻结前增加场景 |
| C10 | 确定性重放 | 相同 artifact、seed 和依赖版本重复运行得到相同 manifest、初始状态和指标（浮点容差须记录） |
| C11 | 泄漏审计 | 策略进程无法读取 test manifest、seed、评估器私有路径或其他方法输出 |
| C12 | 数据完整性 | 随机抽取 20 个 run，原始数据可独立复算 `placed_count`、终止原因和全部主指标 |

标定记录必须包含：日期、spec 版本、artifact 哈希、dev seed、样本量、原始结果、最终取值、修改理由和签字人。未完成的 C1–C12 不得以“经验上应该可行”替代。

## 16. 待最终确定的草案决策

| 决策 | 当前草案 | 标定依据 |
|---|---|---|
| 物理/控制频率 | 500 Hz / 100 Hz | C1、C8 |
| D1–D3 质量范围 | 见 §4.1 | C2、C4、C5 |
| D1–D3 摩擦范围 | 见 §4.1 | C2、C4、C5 |
| D1–D3 接触柔度范围 | 见 §4.1 | C1、C2 |
| 初始扰动范围 | 见 §4.1 | C2、C3、C6 |
| episode/推理预算 | 1800 s / 2 s / 120 s | C8、C9 |
| 力、速度、放置阈值 | 见 §6.3 | C4、C6、C7 |
| 安全事件阈值 | 2 mm / 5° / 2 mm | C6、C7 |
| 场景数/replicate | 48/档、2 | C8、C9 |
| 原始状态采样 | 100 Hz 控制状态 | C8、C12 |
| 正式套件算力上限 | 12 CPU-hours/方法 | C8 |

## 17. 冻结前验收门槛

- 本 spec 覆盖任务、规则、成功/失败、难度、参数范围、确定性生成、seed 隔离、指标、统计、基线、消融、原始数据、runtime/API 和冻结策略。
- 所有 `【DRAFT-CAL】` 均有标定证据和最终值；不再保留未决数值。
- 正式 test 的 seed commitment、artifact 哈希、分析计划和排除规则已公示。
- 基线在 dev 上可复现，Random 与 Static COM 的配对结果可复算。
- 数据 schema 和 runtime 字段通过 C12 抽查。
- 未满足以上任一项时，状态保持 `DRAFT`，不得发布正式排名。
