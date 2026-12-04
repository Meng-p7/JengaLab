# JengaBench v1.0.0 独立测试报告

- 状态：正式 test 已完成一次；未重跑、未替换场景、未修改冻结规则。
- Benchmark：JengaBench 1.0.0（frozen）。
- 冻结提交：`f68df24`；冻结哈希记录提交：`84444fa`。
- Test 场景：12 个，seed 20000–20011，nominal/uncertain/perturbed 各 4 个。
- 场景列表承诺 SHA-256：`b62324523cb52290892c273624ea3913bc7ba45d073d78e47f14d5c9e909a58a`。
- 参评算法：`random`、`static_com`、`robust_com`、`static_com_gated`。
- 共享设置：MuJoCo 4.1.0，54 块，`timestep=0.002 s`，Newton 100 iterations，1.0 s 初始沉降，8.0 s episode 预算，0.5 s 后处理观察窗。
- 原始结果：`results/formal_test_v1.jsonl`；manifest：`results/formal_test_v1.manifest.json`。
- 规则：正式 test 只运行一次；不根据 test 结果修改阈值、控制器、指标或统计算法。

## 1. 总体结果

| 算法 | 成功 | 坍塌 | 成功率 | 成功率 95% bootstrap CI | 非目标最大位移均值 |
|---|---:|---:|---:|---:|---:|
| random | 1/12 | 11/12 | 8.3% | 0.0%–25.0% | 0.02380 m |
| static_com | 6/12 | 6/12 | 50.0% | 25.0%–75.0% | 0.01673 m |
| robust_com | 7/12 | 5/12 | 58.3% | 33.3%–83.3% | 0.01553 m |
| static_com_gated | 5/12 | 0/12 | 41.7% | 16.7%–66.7% | 0.01295 m |

`static_com_gated` 的 7 个失败全部是 `safety_abort`，没有坍塌。它以 1 个成功场景的代价换取了 6 次坍塌的避免（相对 static_com）。

## 2. 分难度结果

| 算法 | nominal | uncertain | perturbed |
|---|---:|---:|---:|
| random | 1/4 | 0/4 | 0/4 |
| static_com | 4/4 | 1/4 | 1/4 |
| robust_com | 4/4 | 2/4 | 1/4 |
| static_com_gated | 4/4 | 1/4 | 0/4 |

`static_com_gated` 在 perturbed 上 4 次全部主动停止，因此该档覆盖率为 0；不能把零坍塌解释为该档任务成功。

## 3. 配对统计

以 `static_com` 为基线，12 个共享场景/seed：

- `static_com_gated` 成功率差：-8.3 个百分点，95% CI [-25.0, 0.0]，精确符号翻转 p=1.0。
- `static_com_gated` 坍塌率差：-50.0 个百分点，95% CI [-75.0, -25.0]，p=0.03125。
- `static_com_gated` 非目标最大位移差：-0.00378 m，95% CI [-0.00554, -0.00193]，Wilcoxon p=0.015625。
- `robust_com` 成功率差：+8.3 个百分点，95% CI [0.0, 25.0]，p=1.0；没有证据表明其成功率优于 static_com。
- `random` 成功率差：-41.7 个百分点，95% CI [-66.7, -16.7]，p=0.0625。

以上 p 值未作多重比较校正，且只覆盖 12 个场景；`nominal_signal` 仅表示探索性信号，不构成确认性结论。

## 4. 失败分布

- random：11 次坍塌，1 次成功。
- static_com：6 次坍塌，6 次成功。
- robust_com：5 次坍塌，7 次成功。
- static_com_gated：7 次主动安全停止，5 次成功，0 次坍塌。

## 5. 结论与边界

正式 test 支持一个有限但明确的结论：**15 mm 早期门控显著降低了模拟中的坍塌和非目标运动，但降低了抽取覆盖率。** 它没有提高总体成功率，也不能解决 perturbed 场景的可抽取性问题。

 test 后不调整阈值或规则。若未来要改进 perturbed 覆盖，需要新的研究版本，例如更准确的局部接触风险预测、受限回退/再抓取或不同的抽取机构，并在新的 dev/test 上重新评估。

本报告仅覆盖 MuJoCo 仿真，不代表现实物理验证或真机安全证书。
