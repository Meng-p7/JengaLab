# Phase-6 结果报告：力测量噪声与接触漏检下的稳健聚合

状态：确认性实验、分析、图表和测试已完成；最终反方审查的 P1/P2 项已修复，Phase-6 已冻结。

## 1. 实验范围

- dev：Phase-5 轨迹 seeds 61004–61015，144 probes。
- confirmatory：新轨迹 seeds 62001–62024，288 probes。
- 力噪声：0%、1%、5%、10% 独立 lognormal 乘子。
- 接触漏检：0%、5%、10%。
- 12 条件 × 50 replicate × 5 聚合器。
- 聚合器：max、top3_mean、top5_median、q95、stable5_max。

## 2. 主检验

confirmatory 主检验以 seed 为独立单位，先对 12 个配置、50 replicate 和邻居取平均，再比较非 max 聚合器与 max。48 项 Holm 比较：

- 显著改善：36（其中 9 项是零力噪声下的机器精度数值差异，实际非零噪声改善为 27 项）。
- 显著退化：12。
- 不显著：0。
- q95、top3_mean、top5_median 在 9 个非零力噪声条件上均显著改善；stable5_max 在 12 个条件上均显著退化。
- 零噪声下 top-k/q95 的“改善”不作为实际收益解释。

## 3. 偏差—覆盖权衡

无接触漏检时，q95 的结果：

| 力噪声 CV | max 邻居 MAE | q95 邻居 MAE | max geo MAE | q95 geo MAE | max 覆盖 | q95 覆盖 | max excess | q95 excess |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1% | 0.0181 | 0.0070 | 0.0364 | 0.0130 | 0.9578 | 0.9563 | 0.0367 | 0.0274 |
| 5% | 0.0976 | 0.0368 | 0.2151 | 0.0707 | 0.9538 | 0.9510 | 0.0970 | 0.0486 |
| 10% | 0.2153 | 0.0790 | 0.5315 | 0.1578 | 0.9540 | 0.9518 | 0.1803 | 0.0790 |

在非零力噪声下加入接触漏检后，q95 覆盖约为 94.4%–95.0%，不能 uniform 满足预注册的 95% 门槛。top3_mean 与 top5_median 的覆盖更低（约 86.7%–91.7%）。stable5_max 在 5%/10% 力噪声下出现大规模漏检，覆盖降至约 2%–24%；其 geometric MAE 仅在约 1.7% 的锚点仍被选中的 trial 上有条件定义，不与全选锚点的聚合器直接比较。

## 4. 假设判定

- H6-1：**未完全确认**。q95 显著降低邻居/geo 误差和 excess，但覆盖在组合噪声+漏检下低于 95%。
- H6-2：部分支持。漏检总体增加邻居误差；max/q95/top-k 的覆盖不提高，但 stable5_max 在 1% 力噪声下随漏检略有覆盖上升，因此不作全称表述。
- H6-3：支持。top-k 聚合器降低误差但损伤覆盖，属于权衡失败而非无条件成功。

## 5. 结论

Phase-6 表明 max 的时间最大值在力噪声下呈明显上偏；q95 是较有效的稳健聚合器，但只能提供约 94%–95% 的最大规则覆盖，不能称为保证性上界。接触漏检的影响相对小于力噪声，但会进一步降低覆盖。稳定5判据在噪声下不可用。

## 6. 产物

- 原始 trial：`results/phase6_noise/target_trials.csv.gz`
- 邻居汇总：`results/phase6_noise/neighbor_summary.csv.gz`
- seed 汇总：`results/phase6_noise/seed_summary.csv`
- 主检验：`results/phase6_analysis/paired_seed_tests.csv`
- 条件汇总：`results/phase6_analysis/condition_summary.csv`
- 图表：`results/phase6_figures/`
