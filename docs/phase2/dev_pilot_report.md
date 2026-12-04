# 第二阶段 Dev Pilot 报告

- 状态：探索性开发集结果，不用于正式 test 结论。
- 数据：`results/phase2_dev_pilot.jsonl`，6 场景 × 7 方法 = 42 episodes。
- 设置：隐藏摩擦 low/mid/high 各 2 场景；10 mm 探测位移上限；15 mm 非目标安全阈值；8 s 抽取预算。

## 1. 总体结果

| 方法 | 成功 | 安全违规 | 结构坍塌 | 平均探测数 | 平均 wall time |
|---|---:|---:|---:|---:|---:|
| no_probe_static | 1/6 | 3 | 0 | 0 | 34.6 s |
| contact_graph_static | 1/6 | 3 | 0 | 0 | 35.1 s |
| random_probe_static | 3/6 | 2 | 0 | 1 | 17.4 s |
| grid_probe_static | 2/6 | 3 | 0 | 2 | 23.3 s |
| active_probe_static | 4/6 | 2 | 0 | 2 | 15.7 s |
| active_probe_no_risk | 3/6 | 3 | 0 | 2 | 25.5 s |
| active_probe_control | 2/6 | 2 | 0 | 2 | 20.3 s |

所有方法均无结构坍塌，因为 15 mm 安全违规阈值在结构坍塌前终止。主要失败是安全违规、目标脱落和超时，而不是塔倒。

## 2. 分难度

| 方法 | low | mid | high |
|---|---:|---:|---:|
| no_probe_static | 1/2 | 0/2 | 0/2 |
| random_probe_static | 2/2 | 1/2 | 0/2 |
| grid_probe_static | 1/2 | 1/2 | 0/2 |
| active_probe_static | 2/2 | 1/2 | 1/2 |
| active_probe_no_risk | 2/2 | 1/2 | 0/2 |
| active_probe_control | 1/2 | 0/2 | 1/2 |

## 3. 后验校准

对主动探测方法，后验均值与场景摩擦均值的平均绝对误差约 0.069–0.088，相关系数约 0.975–0.986。`active_probe_static` 的 MAE 为 0.069，说明力摩擦比和到限时间确实提供了可泛化的辨识信号。

## 4. 初步判断

- 主动辨识在 pilot 中同时提高成功率和降低安全违规，优于随机/网格探测。
- 风险归一化相对无风险归一化有初步优势（4/6 vs 3/6），但样本小。
- 后验控制消融没有收益，且出现目标脱落；当前不把控制映射作为主贡献。
- 所有方法零结构坍塌，说明该阈值下主端点应同时报告 success 和 safety_violation，不能只报坍塌。

## 5. 下一步

使用 replicate 1 的 12 个新 dev 场景确认核心方法和 Oracle 上界；若方向一致，再冻结 v2.0.0 并运行独立 test/OOD。
