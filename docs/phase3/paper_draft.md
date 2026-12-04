# What Does a Contact Force Ratio Identify? Friction Mixing and Partial Identifiability in Jenga

**Working draft — 2026-12-04. Simulation-only.**

## Abstract

Active contact identification promises that force–motion probes can reveal hidden friction before manipulation. We show that in frictional assemblies, the measured quantity depends critically on the simulator's friction-mixing rule. In MuJoCo, a sliding contact force ratio approximates the mixed friction, not the friction of an individual block. Under the default `max` rule, a low-friction block paired with a high-friction neighbor is indistinguishable from the reverse pairing. Controlled two-block experiments confirm the theoretical `max`, `geometric`, and `min` mappings to numerical precision. Reanalysis of a frozen Jenga active-identification experiment shows that its aggregate probe ratio matches the neighborhood maximum effective friction with MAE 0.0028, while differing from the target block's friction by MAE 0.0931. Fresh heterogeneous-Jenga experiments show that target-level inference depends on the mixing rule: under `max`, aggregate observations correlate only 0.369 with target friction; under `geometric` and `min`, correlation increases. A contact-resolved censored posterior improves interval coverage under `max` and `geometric`, but does not uniformly improve point estimation or risk classification. The mixing rule also changes extraction outcomes: under identical hidden frictions, `max` produced 4/24 successes versus 16/24 for `min`, with more safety violations. The paper's contribution is a partial-identifiability result and a measurement-validity warning: active identification claims must specify friction mixing, contact resolution, and the latent quantity being inferred.

**Keywords:** friction identifiability; contact modeling; active system identification; Jenga; MuJoCo; robust manipulation.

## 1. Introduction

Robotic manipulation increasingly relies on active contact identification: probe an object, observe force–motion response, update a dynamics model, and act. Jenga is a compelling testbed because contact parameters are uncertain and a bad probe can irreversibly collapse the tower. Prior Jenga work demonstrates planning, multisensory inference, and reinforcement learning, but does not fully specify what contact measurements identify in a heterogeneous frictional assembly.

We independently audited a previous Jenga active-identification study. Its posterior correlated strongly with scenario-level friction means, but interval coverage was only 25–54%, and within-difficulty correlation with the probed block was weak. The key question became: is the estimator wrong, or is the inferred latent quantity wrong?

We answer this by analyzing MuJoCo friction mixing. The main result is that contact force ratio identifies mixed contact friction, not individual block friction. Under `max` mixing, aggregate probe measurements identify a neighborhood maximum and cannot reveal a low-friction block hidden by a high-friction neighbor.

## 2. Theory

Let two contacting geoms have sliding friction coefficients `mu_a` and `mu_b`. MuJoCo computes an effective coefficient:

- `max`: `max(mu_a, mu_b)`;
- `geometric`: `sqrt(mu_a * mu_b)`;
- `min`: `min(mu_a, mu_b)`.

During sliding, the tangential/normal force ratio approximates this effective coefficient. Therefore the measurement model is `r ≈ mix(mu_a, mu_b)`, not `r ≈ mu_a`.

The `max` and `min` maps are non-injective. For example, `(0.2,0.8)` and `(0.8,0.2)` both yield 0.8 under `max`. The geometric map identifies only the product unless one factor is known.

An aggregate probe that takes the maximum ratio over all contacts further reduces the observation to a neighborhood maximum under `max` mixing. This is a censored observation: it gives an upper bound on unobserved lower frictions and cannot identify which block attains the maximum.

## 3. Controlled Two-Block Experiment

We built a static lower block and a free upper block, applied a horizontal force ramp to the upper block, and measured the contact force ratio at incipient slip. The factorial design used three mixing rules, three friction levels per block, and three seeds: 81 conditions.

The observed ratio matched the theoretical mixed friction to numerical precision for all three rules. The experiment also shows why single-block identification can be impossible: under `max`, changing which block has friction 0.2 versus 0.8 leaves the measurement unchanged.

## 4. Jenga Validation

We replayed the frozen Phase-2 formal test and compared each aggregate probe ratio with true single-block and mixed-contact frictions reconstructed from the same seeds. The aggregate ratio matched the maximum effective contact friction with MAE 0.0028 and correlation 0.9968, but differed from the probed block's friction by MAE 0.0931.

Fresh heterogeneous-Jenga experiments used new seeds and all three mixing rules. Under `max`, aggregate ratio versus target friction had MAE 0.176 and correlation 0.369. Under `geometric`, MAE was 0.107 and correlation 0.705; under `min`, MAE was 0.057 and correlation 0.683. These results support the mixed-friction interpretation and show that the default rule is particularly hostile to target-level identification.

The mixing rule also changes task dynamics. In a paired 24-seed no-probe extraction experiment with identical hidden frictions and policy, `max` achieved 4/24 successes and 19 safety violations, `geometric` achieved 10/24 and 12, and `min` achieved 16/24 and 4. After Holm correction across nine contrasts, `max` remained worse than `min` for success (difference -50 percentage points, adjusted p=0.033) and safety violations (+62.5 points, adjusted p=0.0025). Friction mixing is therefore a benchmark semantic variable, not a neutral implementation detail.

## 5. Contact-Resolved Censored Inference

We compared a direct aggregate posterior with a contact-resolved posterior that marginalizes unknown neighbor friction under the correct mixing likelihood. Repeated contacts with the same neighbor were deduplicated.

On a fresh 24-seed confirmation set:

- Under `max`, the correct censored posterior reduced target-friction MAE from 0.131 to 0.081 and increased 95% coverage from 45.8% to 87.5%. Risk-classification accuracy improved from 58.3% to 75.0%, but the paired difference was not statistically conclusive.
- Under `geometric`, coverage increased to 100%, while point-estimation and risk-classification gains were small or absent.
- Under `min`, the direct aggregate observation was already accurate; the censored posterior improved log score and coverage but worsened point MAE.

Thus correct measurement modeling improves calibration, but does not guarantee better decisions. Neighbor uncertainty and structural risk remain.

## 6. Implications for Benchmark Design

Active-identification benchmarks must report:

1. friction mixing rule and contact dimension;
2. whether friction is per-geom, per-body, or global;
3. whether observations are aggregate or contact-resolved;
4. whether the target latent is individual friction, pair friction, or neighborhood maximum;
5. how probe limits are distinguished from safety violations.

A probe that reaches a 10 mm target-displacement limit is not necessarily unsafe. The previous study conflated `target_limit_reached` with `safety_violation`, obscuring the interpretation of probe risk.

## 7. Limitations

- All experiments are simulation-only.
- The controlled two-block system has one contact pair and no structural network.
- Jenga probes target top-edge blocks; lower layers may have different contact topology.
- The confirmation set contains 24 seeds per mixing rule.
- Correct mixing likelihood improves calibration but does not solve unknown-neighbor non-identifiability under `max`/`min`.

## 8. Conclusion

Contact force ratios do not directly identify individual block friction. They identify mixed contact friction, and aggregate probes can reduce this to a neighborhood extremum. This partially explains why a well-correlated active-identification posterior failed to improve irreversible Jenga decisions. Future work should use contact-resolved sensing, calibration contacts, hierarchical neighbor models, or mixing rules that preserve individual information, and must validate the inferred latent quantity before optimizing manipulation policy.

## References

- MuJoCo 4.1.0 documentation: friction mixing and contact parameters. https://github.com/google-deepmind/mujoco/blob/4.1.0/doc/modeling.rst
- Puthuveetil et al. (2025). Strategic Jenga Play via Graph Based Dynamics Modeling. https://arxiv.org/abs/2505.09377
- Fazeli et al. (2019). See, feel, act. https://doi.org/10.1126/scirobotics.aav3123
- Stewart (2000). Rigid-body dynamics with friction and impact. https://doi.org/10.1137/S0036144599360110
- Cho and Barber (1999). Stability of the three-dimensional Coulomb friction law. https://doi.org/10.1098/rspa.1999.0337

## 中文摘要

本阶段研究接触力比在摩擦装配体中到底辨识什么。我们证明并实验验证：MuJoCo 的接触力比近似摩擦混合后的有效值，而不是单块材料摩擦。默认 `max` 规则下，低摩擦块会被高摩擦邻居掩盖；聚合探测进一步只测到邻域最大摩擦。受控两块 81 组实验与理论混合值误差接近机器精度。冻结 Jenga 数据中，观测比与邻域最大有效摩擦 MAE 仅 0.0028，与目标块摩擦 MAE 为 0.0931。新 24-seed 实验中，接触分辨删失后验在 max 规则下把 MAE 从 0.131 降到 0.081、覆盖率从 45.8% 提到 87.5%，但风险分类改善未达统计确认。核心贡献是可辨识性边界和测量效度警告，而不是新的成功率冠军。
