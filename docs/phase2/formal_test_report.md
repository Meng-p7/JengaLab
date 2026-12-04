# JengaBench Phase-2 v2.0.0 正式测试报告

- 状态：正式 test 已执行一次；未重跑、未替换场景、未修改冻结阈值或代码。
- 冻结提交：`d9c188f`；冻结记录提交：`db50856`。
- Test：24 场景，seed 由冻结承诺生成；场景列表 SHA-256 `3f575bd21fcd9c392c2cec9f7480754b60cdfd73c945ebd692c0fced351fdf73`。
- 数据：`results/phase2_formal_test_v2.jsonl`，24 场景 × 5 方法 = 120 episodes。

## 1. 总体结果

| 方法 | 成功 | 安全违规 | 结构坍塌 | 主动弃权 | RiskAdjustedUtility |
|---|---:|---:|---:|---:|---:|
| no_probe_static | 10/24 | 9 | 0 | 0 | 0.042 |
| random_probe_static | 11/24 | 8 | 0 | 0 | 0.125 |
| active_probe_static | 5/24 | 19 | 0 | 0 | -0.583 |
| active_probe_risk_aware | 4/24 | 9 | 0 | 11 | -0.208 |
| oracle_risk_aware | 10/24 | 4 | 0 | 7 | 0.250 |

`RiskAdjustedUtility = SuccessRate - SafetyViolationRate`。

## 2. 分难度

| 方法 | low | mid | high |
|---|---:|---:|---:|
| no_probe_static | 5/8 | 5/8 | 0/8 |
| random_probe_static | 5/8 | 6/8 | 0/8 |
| active_probe_static | 4/8 | 0/8 | 1/8 |
| active_probe_risk_aware | 4/8 | 0/8 | 0/8 |
| oracle_risk_aware | 5/8 | 5/8 | 0/8 |

主动风险感知在 high 档 8 次全部弃权，mid 档弃权 3 次但其余 5 次全部安全违规；low 档 8 次全部执行，其中 4 次安全违规。

## 3. 确认性比较

预注册确认族：

1. `active_probe_risk_aware` vs `no_probe_static` 的 structural_collapse：差 0，p=1.0。
2. `active_probe_risk_aware` vs `random_probe_static` 的 success：差 -29.2 个百分点，95% CI [-50.0, -8.3]，精确符号翻转 p=0.0391。

Holm 校正后第二项 p=0.0781；没有确认性信号。

探索性结果：

- vs no_probe_static：success 差 -25.0 个百分点（p=0.109），safety_violation 差 0（p=1.0），utility 差 -25.0 个百分点（p=0.401）。
- Oracle risk-aware vs no_probe_static：success 差 0，safety_violation 差 -20.8 个百分点（p=0.058），utility 差 +20.8 个百分点（p=0.058）。

## 4. 机制诊断

主动方法的后验校准仍然良好：与场景摩擦均值相关约 0.961，MAE 约 0.091。失败主要来自决策映射：

- 探测估计的是探测块的全局摩擦后验；
- 抽取选择未探测块，块间摩擦差异使全局均值不能代表目标块；
- 单一 0.62 阈值无法同时处理低摩擦档的局部结构风险和中摩擦档的接触变化；
- Oracle 使用被抽取块的真实摩擦，效用 0.250，说明完美信息有帮助，但当前主动方法没有把信息转化为正确的目标级风险决策。

## 5. 结论

**主假设被拒绝。** 主动接触辨识在隐藏摩擦下可校准后验，但“探测一个块→估计全局均值→抽取另一个块→按单阈值弃权”的策略没有在独立 test 上改善风险调整效用，且显著低于随机探测的成功率。

科学贡献是负结果与机制识别：在不可逆 Jenga 抽取中，**全局辨识精度不是充分条件；目标级接触状态、块间异质性和结构性风险必须联合建模**。不在 test 后重调阈值或重跑。
