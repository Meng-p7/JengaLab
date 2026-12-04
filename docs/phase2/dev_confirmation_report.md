# 第二阶段 Dev 确认与风险感知迭代

## 1. 12 场景确认（replicate 1）

| 方法 | 成功 | 安全违规 | 结构坍塌 | 平均探测数 |
|---|---:|---:|---:|---:|
| no_probe_static | 4/12 | 4 | 0 | 0 |
| random_probe_static | 3/12 | 6 | 0 | 1 |
| grid_probe_static | 2/12 | 7 | 0 | 2 |
| active_probe_static | 4/12 | 7 | 0 | 2 |
| active_probe_no_risk | 4/12 | 7 | 0 | 2 |
| oracle_friction | 3/12 | 5 | 0 | 0 |

主动辨识的后验校准仍然良好（与场景摩擦均值相关约 0.971），但原始任务指标没有超过零探测，且安全违规更多。这是重要的负结果：**识别准确不等于控制策略会正确使用信息**。

## 2. 风险感知迭代

基于确认实验，新增 `active_probe_risk_aware`：当后验摩擦均值 >0.62 时主动弃权，否则使用与零探测相同的控制器抽取未探测块。阈值 0.62 仅在 dev 上选择。

| 方法 | 成功 | 安全违规 | 主动弃权 | RiskAdjustedUtility |
|---|---:|---:|---:|---:|
| no_probe_static | 4/12 | 4 | 0 | 0.000 |
| active_probe_static | 4/12 | 7 | 0 | -0.250 |
| active_probe_risk_aware | 4/12 | 2 | 5 | 0.167 |
| oracle_risk_aware（旧控制器映射） | 3/12 | 2 | 3 | 0.083 |

`RiskAdjustedUtility = SuccessRate - SafetyViolationRate`。

风险感知版本保持 4/12 成功，同时把安全违规从 4 次降到 2 次；high 档 4 次全部主动弃权，因此该档成功仍为 0，但不再不安全执行。这说明主动辨识的价值首先体现在**避免高风险动作**，而不是提高所有场景的抽取成功率。

## 3. Oracle 修正

旧 Oracle 风险感知策略同时改变了控制器，导致目标脱落，不能作为干净上界。已修正为：Oracle 只用真实摩擦决定是否弃权，抽取时使用与 no_probe_static 完全相同的选块和控制器。修正后的 Oracle 结果为 4/12 成功、1 次安全违规、3 次主动弃权，RiskAdjustedUtility=0.250；高于 active_probe_risk_aware 的 0.167，符合“完美信息上界”方向。修正后的结果单独保存，不覆盖旧数据。

## 4. 当前结论

- 支持继续投入：信息被用于预动作弃权时，风险调整指标改善。
- 不支持：声称主动辨识提高原始成功率或解决高摩擦可抽取性。
- 需要正式 test/OOD 检验：0.62 阈值和风险调整收益是否泛化。
