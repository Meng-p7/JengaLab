# 第二阶段实验计划

状态：执行中；样本量在下一次 dev 确认后、正式 test 冻结前最终确定。

## 1. 实验问题

在隐藏摩擦、部分观测和探测可能摧毁塔的条件下，风险归一化主动辨识能否比零探测、随机探测和固定网格探测获得更好的安全性—覆盖率权衡？

## 2. 当前 dev pilot

- 6 个 dev 场景，low/mid/high 各 2 个。
- 7 个方法：no_probe_static、contact_graph_static、random_probe_static、grid_probe_static、active_probe_static、active_probe_no_risk、active_probe_control。
- 4 个 CPU workers，共享场景 seed 和独立 policy seed。
- 探测：0.22 N 峰值、0.45 s 上限、10 mm 目标位移上限、15 mm 非目标安全阈值。
- 抽取：8 s 预算、15 mm 安全违规阈值。

## 3. 预先规定的指标族

确认性主比较（若进入正式 test）：

- `active_probe_static` vs `no_probe_static` 的 `structural_collapse`；
- `active_probe_static` vs `random_probe_static` 的 `success`；
- 同一族内 Holm 校正。

共同次要端点：

- success、safety_violation、structural_collapse、target_lost、stuck/timeout；
- probe_count、wall_time、target_clearance、non_target_max_displacement；
- 后验均值/方差/熵与真实摩擦的相关/校准（评估器侧诊断）。

## 4. 计划实验

1. **Dev pilot**：检查链路、失败模式和后验校准。
2. **Dev confirmation**：新 seed，核心 4 方法 + 消融，确定阈值/探测预算。
3. **Ablation**：无风险归一化、无后验控制、随机探测、固定网格、接触图静态基线。
4. **OOD**：摩擦均值 0.20/0.80、质量扰动 10%、姿态扰动 3 mm。
5. **Formal test**：v2.0.0 冻结后一次运行，场景数由 dev 功效和 CPU 预算决定。

## 5. 公平性约束

- 所有方法只接收 `Observation`，不接收 env/model/data。
- 物理、扰动、策略随机流域分离。
- 非随机策略使用确定性端点选择；random 保留随机动作。
- 主比较使用相同探测/动作预算和控制器；后验控制作为独立消融。
- 不删除失败、坍塌或主动停止样本。

## 6. 停止/拒绝条件

- 若主动探测不提高后验校准，则拒绝“信息收益”机制。
- 若校准提高但任务指标不改善，则拒绝“信息转化为控制收益”。
- 若收益仅来自更多探测或不同控制器，则拒绝主假设。
- 若 OOD 上方向反转，报告泛化失败，不包装为稳定优势。
