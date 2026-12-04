# 第二阶段 OOD 评估

- 状态：v2.0.0 冻结后执行，未用于调参。
- 场景：12 个 OOD，摩擦均值 0.20/0.80、摩擦标准差 0.12、质量相对标准差 0.10、姿态扰动 3 mm。
- 数据：`results/phase2_ood_v2.jsonl`。

## 结果

| 方法 | 成功 | 安全违规 | 结构坍塌 | 主动弃权 | RiskAdjustedUtility |
|---|---:|---:|---:|---:|---:|
| no_probe_static | 5/12 | 6 | 0 | 0 | -0.083 |
| random_probe_static | 4/12 | 4 | 0 | 0 | 0.000 |
| active_probe_static | 3/12 | 6 | 0 | 0 | -0.250 |
| active_probe_risk_aware | 3/12 | 0 | 0 | 6 | 0.250 |
| oracle_risk_aware | 5/12 | 1 | 0 | 5 | 0.333 |

`RiskAdjustedUtility = SuccessRate - SafetyViolationRate`。

## 解释

- 主动风险感知在 OOD 上保持方向一致：安全性显著改善，但成功率低于零探测和 Oracle。
- 高摩擦 OOD 的 6 个场景全部主动弃权，因此该档 coverage 为 0；不能把零安全违规解释为任务成功。
- 完美信息弃权上界为 0.333，主动方法为 0.250，说明还有可观信息/决策差距。
- 所有方法均无结构坍塌，主差异是安全违规、主动弃权、目标脱落和超时。
