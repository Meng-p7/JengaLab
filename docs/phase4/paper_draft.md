# What Does a Friction Probe Identify? Mixing Semantics, Contact State, and Measurement Validity in MuJoCo

**Working draft — 2026-12-05. Simulation-only. Major revision in progress.**

## Abstract

Force–motion probes are widely used to estimate friction before contact-rich manipulation. In multi-body simulators, however, the measured tangential/normal force ratio is a function of friction-mixing semantics, contact state, and friction-cone geometry. We present a measurement-validity study of friction probes in MuJoCo. First, we formulate the observation map for max, geometric, and min mixing and use exact feasible sets to distinguish point identification from bounds. For geometric mixing, the log-observation matrix is the standard unsigned incidence matrix: nonbipartite components are identifiable without calibration, while bipartite components require one anchor. We validate this componentwise classification on 33,860 graphs. Second, we show that MuJoCo's default pyramidal `condim=3` cone requires the tangential L1 ratio, not the Euclidean norm. With this correction and forward-synchronized contact states, speed-only max bounds cover all 24 recorded Jenga probes and geometric anchor recovery is exact to floating-point precision. Third, practical-identifiability experiments show that graph least squares improves in all 26 structurally identifiable, correctly specified cells, but can fail under mixing-rule misspecification; noisy max upper estimates are not robust. Finally, a common-state Jenga experiment confirms that mixing semantics affect safety-violation rates but not a confirmatory success-rate ranking. A post-review decision experiment is exploratory and does not establish Holm-significant benefit. The paper provides a reproducible audit of what simulator friction probes identify and a set of measurement requirements for contact-rich benchmarks.

**Keywords:** friction identification; measurement validity; contact graphs; MuJoCo; tactile sensing; benchmark validity.

## 1. Introduction

Robotic manipulation often uses force–motion probes to estimate friction before contact-rich actions. Prior work has studied planar frictional-contact identifiability, multi-point contact identification, and tactile incipient-slip sensing. Simulator benchmarks add a further issue: per-body friction parameters are combined by engine-specific mixing rules before entering the contact model.

We ask a narrower question than general contact identifiability: **given a simulator, mixing rule, contact graph, and observation state, what latent quantity does a force-ratio probe identify?** We show that the answer can be a per-body parameter, a mixed contact coefficient, a graph quotient, or only a bound. We then test when idealized algebraic identification survives contact-state uncertainty, noise, and model misspecification.

## 2. Observation Model

For contacting bodies i and j with per-body sliding friction `mu_i` and `mu_j`, MuJoCo forms an effective coefficient using max, geometric, or min mixing. During developed sliding, an appropriate cone-consistent force statistic approximates this effective coefficient. During sticking, the tangential force is bounded above by it and may be much smaller.

Two distinctions are essential. First, sliding velocity is not a general proof of force saturation. Second, MuJoCo's default `condim=3` contact uses a pyramidal friction cone, so the Euclidean norm of two tangential components is not the correct boundary scalar. The pyramidal scalar is `(|t1|+|t2|)/n`; the elliptic scalar is `sqrt(t1^2+t2^2)/n`. We record contact-frame components, normal force, relative velocity, cone type, and contact state after `mj_forward` synchronization.

## 3. Graph Identifiability

### 3.1 Geometric mixing

With exact developed-slide ratios under geometric mixing, `log r_ij = (log mu_i + log mu_j)/2`. The observation matrix is the unsigned incidence matrix of the contact graph. Its rank classification is standard: a connected nonbipartite component has full column rank; a connected bipartite component has a one-dimensional alternating-sign nullspace removed by one anchor; disconnected components are independent.

We do not claim this rank theorem as new. Its value here is the friction-specific observation operator and the resulting calibration requirements for simulator probes.

### 3.2 Max/min feasible sets

Noiseless max observations satisfy `mu_i <= r_ij`, `mu_j <= r_ij`, with at least one equality. Min observations are the reciprocal analogue. These constraints define coupled feasible sets. A hidden strict local maximum is not an observable identification certificate: a star with center friction 1 and leaf frictions 0.1 produces the same edge ratios as a center 0.5 and leaves 1.

We implement an exact endpoint-assignment solver for small graphs and report sharp per-node bounds and point-identification rates. This replaces an earlier invalid comparison that used the same maximum-based estimator for both max and min.

## 4. Experiments

### 4.1 Graph validation

We enumerated 33,860 nonempty simple graphs with 3–6 nodes and compared the implementation with an independent componentwise oracle. Tests include no anchors, one anchor per bipartite component, insufficient anchors, disconnected nonbipartite components, and mixed component types. The classification had zero mismatches.

### 4.2 Controlled contacts and Jenga traces

Two-body experiments reproduce the documented mixing formulas under both pyramidal and elliptic cones. In heterogeneous Jenga, we record full contact traces rather than only a snapshot. Geometric edge observations match theory to numerical precision, and a known neighbor anchor recovers target friction by single-edge inversion. Under max mixing, speed-only selection with the pyramidal L1 scalar covers all 24 probes. Seed 44007 is a counterexample to the Euclidean-norm scalar, not to saturation: its rotated contact has L1/n equal to the theoretical mixed friction while its Euclidean norm is below it.

### 4.3 Practical identifiability

We evaluate prior-only, aggregate-max-incident, graph least-squares, and oracle methods on four graph families under exact observations, positive ratio noise, anchor noise, missing edges, and wrong mixing rules. Each cell uses 200 seeds. Across all 32 paired comparisons, graph least squares has 29 Holm-significant improvements, two significant degradations, and one inconclusive result. Restricting to the 26 structurally identifiable, correctly specified cells gives 26 improvements. Missing-edge chain and star fits are gauge solutions and are not counted as recovery evidence. Under wrong mixing rules, chain and star estimates significantly degrade, although cyclic graphs can remain robust.

On recorded Jenga traces, geometric anchor recovery has MAE approximately 0.0084, 0.0406, and 0.0836 under 1%, 5%, and 10% lognormal noise. Without truth-based selection or ad hoc inflation, noisy max upper estimates cover only 55.1%, 49.6%, and 45.7% of targets. Thus the noise study establishes sensitivity, not a calibrated or robust upper bound.

### 4.4 Friction-cone geometry

Rotated two-body probes include pyramidal and elliptic controls. In all nine pyramidal snapshots at 1 mm and all nine sustained 10 mm snapshots, L1/n equals 0.5. In the elliptic control, L2/n equals 0.5. At 45° under the pyramidal cone, the Euclidean norm and maximum component are below 0.5 because neither is the cone boundary scalar. The applied force is also recorded in the actual contact tangent frame. These data support the cone-specific observation rule, not a general cross-engine friction law.

### 4.5 Common-state task experiment

We restored identical qpos/qvel states and applied the same target, direction, and controller under each mixing rule. In 48 paired seeds, max mixing produced 29 safety violations versus 6 for min mixing, a 47.9 percentage-point difference (Holm-adjusted p=0.0024). The success-rate difference was -31.25 points but did not survive correction (adjusted p=0.092). The data support a safety effect, not a confirmatory success ranking.

### 4.6 Decision transfer

After the cone correction, we reran the decision experiment on new dev seeds 54001–54024 and test seeds 55001–55024 with the threshold fixed at 0.62. On test, anchor-assisted abstention yielded 9/24 successes and seven safety violations (utility 0.083), compared with 7/24 and ten for no probing (utility -0.125), and 4/24 and eight for oracle abstention (utility -0.167). Neither the success nor safety difference survived Holm correction (all adjusted p≥0.497), and the dev direction was unfavorable. Because this rerun followed review, we treat it as exploratory: accurate identification has not been shown to improve decisions under the tested controller and utility.

## 5. Implications for Benchmark Design

Contact-rich benchmarks should report mixing rules, contact dimension and cone geometry, per-body versus mixed latent variables, stick/slip diagnostics, contact resolution, anchor assumptions, and observation noise. Aggregate force ratios should not be interpreted as material friction without these conditions. Common-state and fixed-action comparisons are necessary to separate contact semantics from settling and policy-mediated effects.

## 6. Limitations

- All experiments are simulation-only; cross-engine and physical validation are absent.
- The Jenga trace study uses one top-edge target and a local contact pattern.
- Slip-speed selection is an empirical diagnostic, not a general saturation theorem or online detector.
- The graph theorem assumes exact positive frictions and developed-slide observations.
- Practical-identifiability studies use synthetic positive noise and missing-edge models, not measured sensor errors.
- Noisy max upper estimates are not robust; no calibrated noise bound is claimed.
- The corrected decision experiment uses new seeds after review and is exploratory, not confirmatory.

## 7. Conclusion

Simulator friction probes do not automatically identify per-body friction. The inferred quantity depends on mixing semantics, graph structure, contact state, and cone geometry. Exact graph recovery is possible under strong assumptions, and anchor-assisted inversion works in the recorded Jenga probe, but practical identification is sensitive to noise and model misspecification. Mixing semantics also affect safety outcomes without establishing a success-rate ranking. These results motivate measurement-validity audits for contact-rich benchmarks and honest separation of structural identifiability, practical estimation, and decision relevance.

## 中文摘要

本研究追问接触丰富仿真中的力—位移探测到底辨识什么。我们证明并实验表明：观测量的含义取决于摩擦混合规则、接触图、粘滞/滑动状态和摩擦锥几何。geometric 混合把边力比转换为对数线性方程，其可辨识性由标准无向关联矩阵的二分性决定；max/min 混合通常只给出可行界。33,860 个图的分量验证零 mismatch。MuJoCo 默认金字塔锥要求切向 L1 力比；修正并同步接触状态后，max 上界覆盖 24/24，geometric 锚点恢复达机器精度。实际可辨识性在 26 个结构可辨识且模型正确的格点全部改善，但错误规则可使 chain/star 失效；噪声下 max 上估计覆盖降至约 46%–55%，不稳健。共同状态实验确认混合规则影响安全违规，但不确认成功率排名；审查后决策重分析仅作探索性证据。贡献是测量有效性审计，而非新的通用摩擦理论。

## 中文研究总结

- **新知识**：明确力比观测的潜变量、图可辨识性条件、饱和/锥几何要求和模型失配边界。
- **关键负结果**：精确辨识不自动带来决策收益；混合规则改变安全违规但不确认成功率排名。
- **已修复缺陷**：错误 max/min 实验、严格局部最大值命题、不连通图 API、饱和筛选、四元数/接触坐标系、多重比较和复现缺口。
- **剩余局限**：仅 MuJoCo、单一 Jenga 目标配置、滑移筛选只是一般性经验诊断、噪声上界不稳健、缺跨引擎/物理实测。

## References

- MuJoCo 4.1.0 documentation. https://github.com/google-deepmind/mujoco/blob/4.1.0/doc/modeling.rst
- Fazeli et al. (2017). Identifiability analysis of planar rigid-body frictional contact. https://doi.org/10.1007/978-3-319-60916-4_38
- Fazeli et al. (2017). Parameter and contact force estimation of planar rigid-bodies undergoing frictional contact. https://doi.org/10.1177/0278364917698749
- Verscheure et al. (2009). Identification of contact parameters from stiff multi-point contact robotic operations. https://doi.org/10.1177/0278364909336805
- Chen et al. (2018). Tactile sensors for friction estimation and incipient slip detection. https://doi.org/10.1109/JSEN.2018.2868340
- Sundaralingam and Hermans (2021). In-hand object-dynamics inference using tactile fingertips. https://doi.org/10.1109/TRO.2020.3043675
- Yoon et al. (2023). Comparative study of physics engines for robot simulation with mechanical interaction. https://doi.org/10.3390/app13020680
- Zaslavsky (2013). Matrices in the theory of signed simple graphs. https://arxiv.org/abs/1303.3083
- Gopalan and Ramasubramanian (2013). On the maximum number of linearly independent cycles and paths in a network. https://doi.org/10.1109/TNET.2013.2291208
- Henderson et al. (2018). Deep reinforcement learning that matters. https://doi.org/10.1609/aaai.v32i1.11694
- Agarwal et al. (2021). Deep reinforcement learning at the edge of the statistical precipice. https://arxiv.org/abs/2108.13264
