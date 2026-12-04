# Phase-4 证据清单

| 主张 | 原始数据 | 生成/分析脚本 | 状态 |
|---|---|---|---|
| geometric 分量可辨识性 | `results/phase4_graph_enumeration_componentwise.jsonl` | `scripts/phase4_graph_enumeration.py` | 33,860 图，0 mismatch |
| max/min 精确可行集 | `results/phase4_graph_synthetic_exact.jsonl` | `scripts/phase4_graph_synthetic.py` | 精确界；n_assignments 为见证模式数 |
| 锥感知接触轨迹 | `results/phase4_contact_trace_audit.jsonl` | `scripts/phase4_contact_trace_audit.py` | max 24/24；geo MAE 1.78e-16 |
| 摩擦锥双控制 | `results/phase4_friction_cone.jsonl` | `scripts/phase4_friction_cone.py` | pyramidal L1=0.5；elliptic L2=0.5 |
| 实际可辨识性 | `results/phase4_practical_identifiability/` | `scripts/phase4_practical_identifiability.py` | 29 改善/2 退化/1 不显著；eligible 26/26 |
| Jenga 正噪声 | `results/phase4_jenga_noise_identifiability/` | `scripts/phase4_jenga_noise_identifiability.py` | max 覆盖 46%–55%，不稳健 |
| 饱和敏感性 | `results/phase4_saturated_sensitivity.jsonl` | `scripts/phase4_saturated_sensitivity.py` | max 48/48；geo MAE 1.69e-16 |
| 共同状态抽取 | `results/phase4_common_state_confirmation.jsonl` | `scripts/phase4_common_state_extraction.py` | 48 seed，qpos/qvel 相同 |
| 决策转移 | `results/phase4_geometric_decision_test.jsonl` | `scripts/phase4_geometric_decision.py` | 新 seeds；Holm 后无显著收益 |
| 统一统计表 | `results/phase4_analysis/` | `scripts/phase4_analyze.py` | 单入口生成 |
| 图表 | `results/phase4_figures/` | `scripts/phase4_plot_results.py` | 自动生成 |

## 审查文件

- 理论：`docs/phase4/independent_theory_review.md`
- 复现：`docs/phase4/independent_reproducibility_review.md`
- Simulator：`docs/phase4/independent_simulator_review.md`
- 发表价值：`docs/phase4/publication_review.md`

## 已撤回/降级

- 23/24 max 覆盖与 seed 44007 饱和失败：错误欧氏范数导致的伪反例。
- 真值边界过滤的 24/24：删除，不作为主结果。
- 31/32 正确模型改善：错误计数；改为 29/2/1 与 eligible 26/26。
- 3σ 噪声上界 99%+ 覆盖：删除；正噪声重跑显示不稳健。
- 原 E6 确认性解释：错误锥标量，降级为历史诊断。
