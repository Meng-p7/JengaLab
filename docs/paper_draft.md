# Safe and Robust Jenga Block Extraction under Parameter Uncertainty: A CPU MuJoCo Benchmark and Support-Aware Baseline

**Working draft — 2026-12-04. Not for submission or public release.**

## Abstract

Robotic Jenga has been demonstrated with planning, multisensory learning, and human-in-the-loop reinforcement learning, but these results do not establish safety under uncertain contact parameters, local support changes, and initial pose perturbations. We present JengaBench, a CPU-only MuJoCo benchmark for single-block extraction from a 54-block tower. The benchmark isolates high-level block selection and force/velocity control from arm kinematics and object placement. We implement random, static center-of-mass (COM), uncertainty-aware COM, and support-aware policies, and evaluate them on shared development scenarios with nominal, uncertain, and perturbed dynamics. Physical validation confirms a stable static stack, active frictional contact, deterministic reset/rollout, and finite states across multiple timestep/solver settings. Development experiments showed that local support failures can be hidden by global COM reasoning and that conservative control alone may become stuck. We therefore evaluated a 15 mm early-motion safety gate around static COM selection. In the frozen 12-scenario independent test, random, static COM, uncertainty-aware COM, and gated static COM achieved 1/12, 6/12, 7/12, and 5/12 successes, respectively. The gated method had zero collapses, compared with 6/12 for static COM, but seven of its failures were active safety aborts. The result supports a safety–coverage trade-off rather than a uniformly better extraction policy. All conclusions are simulation-only and limited by the small test set and provisional physical parameters.

**Keywords:** Jenga; rigid-body contact; friction uncertainty; structural stability; safe extraction; MuJoCo; benchmark.

## 1. Introduction

The research question is not whether a robot can remove a Jenga block. Prior work has answered this affirmatively with autonomous planning [Wang et al., 2009], hierarchical multisensory learning [Fazeli et al., 2019], and human-in-the-loop reinforcement learning [Luo et al., 2025]. The open question is whether an agent can choose and execute extractions that remain safe when friction, mass, contact compliance, and initial geometry are uncertain.

This distinction matters because a block that is geometrically removable may still be dynamically unsafe. A globally small COM shift can coexist with a local support failure, as when a middle block is pulled from a three-block layer and its two neighbors lose support. Conversely, a locally conservative action may stop before catastrophic motion but fail to complete the extraction. Average success rate alone cannot characterize this trade-off.

We make three contributions:

1. **A reproducible CPU MuJoCo environment** for a 54-block tower with deterministic material/pose randomization and physically applied extraction wrenches.
2. **A single-block safety benchmark** with shared seeds, explicit collapse and early-stop semantics, raw episode records, and paired statistical analysis.
3. **An empirical failure analysis and support-aware baseline** that combines local support, tilt, clearance, and early non-target motion gating.

All experiments in this draft use development data. The independent test set has not been used for policy selection.

## 2. Related Work

### 2.1 Robotic Jenga

Wang et al. [2009] combined visual tracking, planning, and control for autonomous Jenga, including block selection and extraction order. Fazeli et al. [2019] used a hierarchical probabilistic model with visual and force/tactile feedback on a real robot. Luo et al. [2025] demonstrated precise contact-rich manipulation with human-in-the-loop RL, including Jenga block extraction. A recent preprint by Puthuveetil et al. [2025] combines contact-graph features with learned dynamics for simulated Jenga selection and control.

These works establish task feasibility and the value of coupling selection with execution. They do not provide a general safety guarantee under unknown contact topology, uncertain friction, and external perturbations.

### 2.2 Contact, friction, and stability

MuJoCo provides a mature contact engine for model-based control [Todorov et al., 2012], but regularized soft contact does not guarantee exact stick behavior even when the required friction is inside the friction cone. Coulomb friction contact can exhibit non-uniqueness and stick–slip behavior [Stewart, 2000; Cho and Barber, 1999]. Wood contact behavior also depends on normal load, surface state, and compliance [Xie et al., 2021].

Structural stability depends on support and force paths, not only material strength [Heyman, 1995; Cundall and Strack, 1979]. For Jenga, this motivates separate tracking of global COM, local support, and non-target motion.

### 2.3 Learning, planning, and autonomous experimentation

Task and motion planning integrates discrete selection with continuous execution [Garrett et al., 2021]. Learned graph-network dynamics can predict complex interactions [Sánchez-González et al., 2020], while domain and dynamics randomization can improve transfer [Tobin et al., 2017; Peng et al., 2018]. However, neither learning nor randomization is a safety certificate, especially when collapse is irreversible.

Autonomous experiment loops have been demonstrated in genomics, chemistry, and materials [King et al., 2004, 2009; Boiko et al., 2023; Szymanski et al., 2023; MacLeod et al., 2020]. Jenga adds a distinctive constraint: a failed probe can destroy the object being studied. This motivates risk-aware experiment design and explicit recovery/stop behavior.

## 3. Problem Formulation

Let a tower contain 54 free rigid bodies arranged in 18 alternating layers. At the start of an episode, the tower is settled under gravity with optional pose perturbation and material randomization. A policy observes block poses, velocities, layer metadata, and its own action history. It selects a target block, extraction direction, target speed, lift fraction, force limit, and optional early-stop displacement.

The controller applies a world-frame wrench to the target body. At each physics step it clears the previous wrench and applies a new one based on signed velocity error. The episode succeeds if the target block reaches a clearance of `1.1 × block_length` and the remaining tower stays within safety limits during a 0.5 s observation window.

Collapse is defined by any of the following for non-target blocks: displacement above 0.025 m, tower height loss above 0.020 m, tilt above 45°, or a non-finite state. An optional early-stop threshold can terminate an episode as `safety_abort` before the collapse threshold is crossed. Early abort is not counted as success.

## 4. Simulation Environment

The environment uses official MuJoCo 4.1.0 on CPU. Blocks have nominal dimensions `0.075 × 0.025 × 0.015 m` and provisional mass `0.020 kg`. The dimensions are a common nominal value supported only by tertiary sources in our literature review; no reliable official batch-level mass or wood–wood friction measurement was found. The default friction coefficient `0.55` is therefore a simulation prior, not a measured material property.

The MJCF model contains 54 free joints and box geoms. Reset supports deterministic pose perturbation and per-block mass/friction randomization. Extraction uses `xfrc_applied`; the policy cannot teleport blocks or directly modify contact state.

Physical validation produced the following results:

- Static settling for 2.5 s: zero fallen blocks, maximum tilt `0.00417°`, 624 active contacts.
- Friction check: displacement `0.00429 m` below the nominal static threshold, `0.28083 m` above it, and `0.40756 m` without friction.
- Repeated reset and rollout: exactly zero difference for the same seed.
- Five timestep/solver combinations remained finite; this is a sensitivity check, not a convergence proof.

Full assumptions and limitations are recorded in `docs/model_assumptions.md`.

## 5. Benchmark Design

JengaBench v1 evaluates one extraction from a fresh tower. This deliberately excludes arm kinematics, grasping, transport, and placement so that structural safety and high-level selection can be studied independently. A more complete extraction-to-tray task is retained as a future benchmark extension.

Three difficulty profiles are used:

| Profile | Position perturbation | Mass relative std. | Friction std. |
|---|---:|---:|---:|
| nominal | 0 m | 0 | 0 |
| uncertain | 0.001 m | 0.10 | 0.05 |
| perturbed | 0.003 m | 0.15 | 0.10 |

Train, development, and test splits use disjoint seed ranges. All algorithms share the same scenario seed, controller framework, termination rules, and compute budget. The test split is reserved until the benchmark, metrics, and hyperparameters are frozen.

The primary endpoint is success rate. Secondary endpoints include collapse rate, target extraction rate, maximum non-target displacement, tower height loss, maximum tilt, extraction time, and wall time. Method comparisons use shared scenario/seed pairs, paired bootstrap intervals, and paired permutation tests. Small-sample results are labeled exploratory.

## 6. Methodology

### 6.1 Random policy

The random policy selects a block, direction, speed, lift fraction, and force limit uniformly from predefined ranges. It is a lower-bound baseline.

### 6.2 Static COM policy

The static COM policy removes each candidate in turn and computes the nominal equal-mass COM shift. A mild accessibility penalty favors upper and locally supported blocks. An early version used only COM shift and selected a middle block from the top layer; this caused both neighbors to lose support. The revised policy adds a same-layer neighbor penalty.

### 6.3 Uncertainty-aware COM policy

The uncertainty-aware policy samples nominal mass and friction uncertainty for each candidate and scores the mean plus dispersion of the COM-margin proxy. It uses conservative speed, lift, and force settings. In the pilot it did not outperform static COM, suggesting that material sampling alone does not capture local pose/contact perturbations.

### 6.4 Support-aware policy with early safety gating

The support-aware policy adds same-layer support, above-load, local tilt, and endpoint-clearance features. It also exposes an early-stop displacement threshold. When non-target motion crosses this threshold, the controller removes the wrench and observes the tower for 0.5 s. The episode is recorded as `safety_abort` if the tower remains stable, or `post_abort_collapse` if it does not.

This design makes the safety–success trade-off explicit. It avoids changing the collapse definition after observing failures.

## 7. Experimental Setup

The development pilot used six scenarios with seeds 10000–10005, two per difficulty profile, and three algorithms: random, static COM, and uncertainty-aware COM. Each episode used `timestep=0.002 s`, Newton solver with 100 iterations, 1.0 s initial settling, an 8.0 s extraction budget, and a 0.5 s post-action observation window.

Raw results are stored in `results/dev_pilot_v1.jsonl`; summaries and figures are in `results/dev_pilot_v1_analysis/`. The pilot is not a formal test and is underpowered for confirmatory claims.

## 8. Results and Analysis

### 8.1 Pilot outcomes

| Algorithm | Success | Collapse | Success rate | Mean max non-target displacement |
|---|---:|---:|---:|---:|
| random | 0/6 | 6/6 | 0.0% | 0.02502 m |
| static COM | 4/6 | 2/6 | 66.7% | 0.01217 m |
| uncertainty-aware COM | 3/6 | 3/6 | 50.0% | 0.01400 m |

By difficulty, static COM succeeded in 2/2 nominal and 2/2 uncertain scenarios but 0/2 perturbed scenarios. Uncertainty-aware COM succeeded in 2/2 nominal, 1/2 uncertain, and 0/2 perturbed scenarios. Random failed in every scenario.

All pilot failures were caused by non-target displacement exceeding 0.025 m. No failure was attributed to timeout or non-finite state.

### 8.2 Failure analysis

The random baseline frequently selected lower middle blocks, disrupting local support. The initial static COM policy also selected a top-layer middle block because it minimized first-order COM shift; both adjacent top blocks then lost support. Adding a same-layer neighbor penalty shifted selection to top-layer edge blocks, which succeeded in nominal and uncertain scenarios.

A targeted diagnostic on the two perturbed scenes tested top-layer edge blocks in both directions with reduced speed (`0.01 m/s`), lift (`0.20` of body weight), and force limit (`2 N`). All eight diagnostic episodes still crossed the collapse displacement threshold. In one case the target reached approximately `0.0814 m` clearance, but a non-target block crossed the safety threshold at nearly the same time. Thus, simply reducing force or speed was insufficient.

### 8.3 Early safety gating

The first support-aware configuration used a 5 mm early-stop threshold. All six development episodes terminated as `safety_abort`, with zero collapses and zero successes. Nominal episodes stopped after approximately 38.9 mm target clearance; perturbed episodes stopped after approximately 5.8–13.8 mm. This demonstrates that the gate can prevent catastrophic motion but is too conservative at 5 mm.

A development-only sweep over 5/10/15/20 mm thresholds completed 24 episodes. With the conservative support-aware controller, 5 mm produced six safety aborts and zero collapses; 10 mm produced five safety aborts, one timeout, and zero collapses; 15 mm produced three safety aborts, three timeouts, and zero collapses; 20 mm produced two safety aborts, three timeouts, and one post-abort collapse. No threshold produced a success. This negative result shows that the conservative controller can become stuck and that zero collapse alone is not evidence of a useful policy. A matched-controller ablation using static COM selection and the default controller showed a different trade-off. The 5 mm and 10 mm gates each produced 3/6 successes with zero collapses; the 15 mm gate produced 4/6 successes with zero collapses and two safety aborts; the 20 mm gate produced 4/6 successes but one post-abort collapse. A support-aware selection variant with the default controller and a 5 mm gate produced 3/6 successes, zero collapses, and three safety aborts. We therefore select `static_com_gated`, which wraps static COM selection with a 15 mm early-stop threshold, as the current improved method. A confirmation run on 12 new development scenes (48 episodes) found 1/12 successes for random, 7/12 for static COM, 7/12 for uncertainty-aware COM, and 6/12 for static COM with the 15 mm gate. The gated method had zero collapses, compared with four for each ungated COM method, but also recorded five safety aborts and one timeout. By difficulty, the gated method succeeded in 4/4 nominal, 2/4 uncertain, and 0/4 perturbed scenes; it avoided all perturbed collapses by actively abstaining. This supports a safety–coverage trade-off, not a claim of uniformly higher success. No test data are used.

### 8.4 Statistical interpretation

With only six paired scenarios, all confidence intervals are marked unreliable. Random versus static COM had a paired success difference of -66.7 percentage points and an exact sign-flip p-value of 0.125. Uncertainty-aware COM versus static COM had a difference of -16.7 points and p=1.0. These results are descriptive and do not support confirmatory claims.

### 8.5 Frozen independent test

After freezing the benchmark, we ran one independent test on 12 new scenes. Random, static COM, uncertainty-aware COM, and gated static COM achieved 1/12, 6/12, 7/12, and 5/12 successes, respectively. Collapse counts were 11/12, 6/12, 5/12, and 0/12. The gated method's seven failures were all active safety aborts.

Relative to static COM, the gated method had a success difference of -8.3 percentage points (95% CI [-25.0, 0.0], p=1.0), a collapse difference of -50.0 points (95% CI [-75.0, -25.0], p=0.03125), and a mean non-target displacement difference of -0.00378 m (95% CI [-0.00554, -0.00193], p=0.015625). Uncertainty-aware COM did not show a success advantage over static COM (+8.3 points, p=1.0).

The test therefore supports a safety–coverage trade-off. It does not support a claim that the gate improves overall success, and the zero perturbed-scene coverage shows that active abstention can hide unresolved task difficulty. No test-driven rule changes or reruns were made.

## 9. Ablation Studies

The benchmark is designed to separate three factors:

1. **Selection:** random vs static COM vs support-aware selection.
2. **Control:** default vs conservative speed/lift/force settings.
3. **Safety gate:** no gate vs early non-target motion stop.

The matched-controller ablation shows that selection and control both matter. With static COM selection and the default controller, a 15 mm gate preserved 4/6 development successes while reducing collapses from two to zero. With the more conservative support-aware controller, no gate threshold produced a success, demonstrating that safety behavior cannot be interpreted independently of task completion. The current improved method is therefore a safety wrapper around static COM rather than a new learned selector.

Additional planned ablations isolate mass, friction, and pose perturbation; evaluate transfer from nominal/uncertain to perturbed scenarios; and test sensitivity to the early-stop threshold. These are development analyses, not test-set tuning.

## 10. Limitations

- The simulation uses provisional mass, friction, and contact parameters. No real Jenga batch was measured.
- The extraction actuator is a world-frame wrench, not a robotic gripper. Grasping, slip, transport, and placement are outside v1.
- The support polygon is a geometric proxy, not a contact-force or quasistatic feasibility analysis.
- The benchmark evaluates one extraction from a fresh tower, not cumulative multi-extraction damage.
- The development pilot has only six scenarios per algorithm and is underpowered.
- MuJoCo regularized contact can exhibit slow slip; small motions may include numerical artifacts.
- Short simulated stability does not establish long-term or real-world safety.

## 11. Conclusion

We presented a CPU-only MuJoCo Jenga environment, a single-block safety benchmark, and an initial empirical study of random, COM-based, and support-aware extraction policies. Physical validation confirms that the simulator is numerically usable for this task. The development pilot shows that local support failures can be hidden by global COM reasoning, that conservative control alone may not prevent perturbed collapses, and that early safety gating can trade success for catastrophe avoidance.

The frozen independent test confirmed that the 15 mm gate reduces simulated collapses and non-target motion but also reduces extraction coverage. Future work should target perturbed-scene feasibility with better local contact-risk prediction, controlled retreat/regrasp, or a different extraction mechanism, and must use a new benchmark version with fresh development and test data. The current results remain simulation-only.

## References

- Fazeli, N., Oller, M., Wu, J., Wu, Z., Tenenbaum, J. B., and Rodriguez, A. (2019). See, feel, act: Hierarchical learning for complex manipulation skills with multisensory fusion. *Science Robotics*, 4(26), eaav3123. https://doi.org/10.1126/scirobotics.aav3123
- Wang, J., Rogers, P., Parker, L., Brooks, D., and Stilman, M. (2009). Robot Jenga: Autonomous and strategic block extraction. *IROS*. https://doi.org/10.1109/IROS.2009.5354303
- Luo, J., Xu, C., Wu, J., and Levine, S. (2025). Precise and dexterous robotic manipulation via human-in-the-loop reinforcement learning. *Science Robotics*, 10(105), eads5033. https://doi.org/10.1126/scirobotics.ads5033
- Puthuveetil, K. P., Zhang, X., Yokoyama, K., and Narita, T. (2025). Strategic Jenga play via graph based dynamics modeling. arXiv:2505.09377. https://arxiv.org/abs/2505.09377
- Todorov, E., Erez, T., and Tassa, Y. (2012). MuJoCo: A physics engine for model-based control. *IROS*, 5026–5033. https://doi.org/10.1109/IROS.2012.6386109
- Stewart, D. E. (2000). Rigid-body dynamics with friction and impact. *SIAM Review*, 42(1), 3–39. https://doi.org/10.1137/S0036144599360110
- Cho, H., and Barber, J. R. (1999). Stability of the three-dimensional Coulomb friction law. *Proceedings of the Royal Society A*, 455, 839–861. https://doi.org/10.1098/rspa.1999.0337
- Xie, Q., Zhang, B., Zhang, L., Guo, T., and Wu, Y. (2021). Normal contact performance of mortise and tenon joint. *Journal of Wood Science*, 67, 31. https://doi.org/10.1186/s10086-021-01963-x
- Heyman, J. (1995). *The Stone Skeleton*. Cambridge University Press. https://doi.org/10.1017/CBO9781107050310
- Cundall, P. A., and Strack, O. D. L. (1979). A discrete numerical model for granular assemblies. *Géotechnique*, 29(1), 47–65. https://doi.org/10.1680/geot.1979.29.1.47
- Garrett, C. R., et al. (2021). Integrated task and motion planning. *Annual Review of Control, Robotics, and Autonomous Systems*, 4, 265–293. https://doi.org/10.1146/annurev-control-091420-084139
- Sánchez-González, Á., et al. (2020). Learning to simulate complex physics with graph networks. *ICML*, 8459–8468. https://proceedings.mlr.press/v119/sanchez-gonzalez20a.html
- Tobin, J., et al. (2017). Domain randomization for transferring deep neural networks from simulation to the real world. *IROS*, 23–30. https://doi.org/10.1109/IROS.2017.8202133
- Peng, X. B., et al. (2018). Sim-to-real transfer of robotic control with dynamics randomization. *ICRA*, 3803–3810. https://doi.org/10.1109/ICRA.2018.8460528
- King, R. D., et al. (2004). Functional genomic hypothesis generation and experimentation by a robot scientist. *Nature*, 427, 247–252. https://doi.org/10.1038/nature02236
- King, R. D., et al. (2009). The automation of science. *Science*, 324, 85–89. https://doi.org/10.1126/science.1165620
- Boiko, D. A., et al. (2023). Autonomous chemical research with large language models. *Nature*, 624, 570–578. https://doi.org/10.1038/s41586-023-06792-0
- Szymanski, N. J., et al. (2023). An autonomous laboratory for the accelerated synthesis of inorganic materials. *Nature*, 624, 86–91. https://doi.org/10.1038/s41586-023-06734-w
- MacLeod, B. P., et al. (2020). Self-driving laboratory for accelerated discovery of thin-film materials. *Science Advances*, 6, eaaz8867. https://doi.org/10.1126/sciadv.aaz8867

The complete bibliography, including official MuJoCo documentation and parameter sources, is in `docs/references.bib`.

## 中文摘要

本项目研究在摩擦、质量和初始姿态不确定时，如何从标准 54 块 Jenga 塔中安全抽取单块积木。我们构建了仅依赖 CPU 的 MuJoCo 刚体仿真环境，以及带共享随机种子、明确坍塌/主动安全停止语义和原始记录的单块抽取 Benchmark。物理验证表明静态塔可稳定沉降、摩擦接触有效、重置与 rollout 完全确定，多组时间步长/求解器设置保持有限状态。

开发实验发现，全局重心稳定可能掩盖局部支撑失效，单纯降低抽取力/速度也不能消除扰动场景下的坍塌。阈值扫描与匹配控制器消融后，我们选择静态重心策略加 15 mm 早期运动门控作为安全优先改进。冻结的 12 场景独立测试中，随机、静态重心、不确定性感知重心和门控静态重心分别成功 1/12、6/12、7/12、5/12；坍塌分别为 11/12、6/12、5/12、0/12。门控策略的 7 次失败全部是主动安全停止，说明它用覆盖率换取更低的灾难风险，而不是全面提高成功率。

当前结果仅覆盖 MuJoCo 仿真和小样本独立测试，不代表现实物理验证。后续需要新的研究版本来改进扰动场景的可抽取性，并使用新的 dev/test 数据。

## 中文研究总结

- **已解决工程问题**：54 块 MuJoCo 环境、确定性随机化、物理抽取、Benchmark 运行器、四类策略、原始数据与统计分析均已实现并通过自动测试。
- **已得到实证认识**：随机选块极不安全；纯 COM 选块会忽略同层支撑；仅做材料不确定性采样不足以解释扰动失败；更低力/速度不必然避免邻块运动；早期门控可把灾难性坍塌转化为主动安全停止。
- **尚未解决的问题**：安全阈值的最优权衡、匹配控制器消融、正式独立测试、真机参数标定、夹爪/搬运/多块累积抽取。
- **科学边界**：所有结论限于 MuJoCo 仿真和开发集；不得外推为真机安全保证或正式排名。
