# Phase-3 方法学更正与局限声明

本文件记录独立复现审查发现的問題；不修改已冻结的 Phase-3 代码/数据，而是对论文措辞和后续使用进行更正。

## 1. “删失后验”用词错误

`jengalab/phase3/inference.py` 实际使用对称高斯似然 `N(r | mix(mu_i,mu_j), sigma)`，不是对删失数据的似然。原始接触比中约一半低于理论混合值，正是对称噪声模型适用的范围。

**更正**：后续论文应称为 **pairwise Gaussian-mixture posterior**，不得称为 censored posterior。若研究真正删失观测，需要新的阈值/超额数据实验。

## 2. 多重比较

Phase-3 推断配对文件中的 p 值未校正。对 12 项比较做 Holm 后：

- max coverage：p_holm≈0.0762；
- geometric coverage：p_holm≈0.0859；
- min MAE：p_holm≈0.2420。

因此 Phase-3 只能报告探索性校准改善，不能报告确认性显著收益。

## 3. Log score 定义

当前 log score 是离散网格后验质量的对数，不是连续概率密度对数。网格间距固定时排序不变，但绝对值不能解释为连续 log density。后续应改称 `grid_log_mass` 或除以网格间距。

## 4. 冻结覆盖不完整

Phase-3 冻结清单生成于分析之后，且遗漏部分 pilot/audit JSONL 与 confirmation posterior_rows.csv。29/29 已列哈希匹配，但清单不覆盖全部原始证据。Phase-4 将建立扩展证据清单，不篡改 Phase-3 冻结文件。

## 5. 预注册细节不足

Phase-3 预注册未明确 0.62 阈值来源、配对检验类型和多重比较族。后续实验必须在运行前记录这些细节。

## 6. 不受影响的结论

- 两块混合规则与理论值一致。
- 聚合接触比在 max 规则下匹配邻域最大有效摩擦。
- 摩擦混合规则改变抽取成功率/安全违规。
- 这些描述性结论经独立复现确认，仍成立。
