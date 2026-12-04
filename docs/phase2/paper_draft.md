# When Contact Identification Is Not Enough: Irreversible Risk Decisions in Jenga

**Working draft — 2026-12-04. Simulation-only. Not for submission or public release.**

## Abstract

Robotic Jenga has been demonstrated with planning, multisensory inference, and reinforcement learning, but these systems do not resolve how an agent should experiment when the object being identified can be destroyed by a bad probe. We study risk-constrained active contact identification in a leak-free CPU MuJoCo benchmark. A policy observes block poses, velocities, contact forces, and its own actions, but never true mass, friction, simulator state, or scenario manifests. It may perform bounded force-ramp probes before extracting an unprobed block. We compare no-probe, random-probe, grid-probe, risk-normalized information-gain, posterior-control, and oracle diagnostics. Probe responses identify friction surprisingly well: in development, posterior means correlate with scenario friction at approximately 0.97. However, the frozen independent test rejects the main hypothesis. The risk-aware active policy achieved 4/24 successes and nine safety violations, compared with 10/24 successes and nine safety violations for no probing; its risk-adjusted utility was -0.208 versus 0.042. An oracle that knows the extracted block's friction achieved 0.250. Failure analysis shows that the active policy estimates a global posterior from one probed block but extracts a different block; block-to-block friction heterogeneity and local structural state invalidate the scalar transfer assumption. The contribution is therefore a falsification and mechanism: calibrated global identification is insufficient for irreversible manipulation. Target-level contact state, heterogeneity, and structural risk must be modeled jointly.

**Keywords:** active system identification; irreversible manipulation; contact risk; Jenga; friction; safe robotics; benchmark.

## 1. Introduction

The question “can a robot remove a Jenga block?” is already answered. Wang et al. (2009) demonstrated planning-based extraction on a real arm; Fazeli et al. (2019) combined visual and force/tactile inference; Luo et al. (2025) demonstrated precise contact-rich manipulation with human-in-the-loop RL. The closest simulation work, Puthuveetil et al. (2025), combines contact-graph selection with learned dynamics and MPPI.

A different question remains largely open: **how should an agent choose an experiment when the experiment can destroy the object of study?** In Jenga, a probe can alter contact, loosen a layer, or collapse the tower. Standard active identification optimizes information gain under resettable dynamics; safe RL usually assumes a known cost or safe seed policy. Neither directly addresses hidden contact parameters, partial observations, and irreversible structural damage.

We investigate this question in a controlled CPU MuJoCo benchmark. The main hypothesis was that risk-normalized active probing would improve a pre-registered risk-adjusted utility by identifying friction before extraction. The hypothesis is rejected on the frozen independent test. The negative result is informative because posterior calibration remains high while task performance degrades, isolating the failure to the decision rule rather than the sensor model.

## 2. Related Work

### 2.1 Robotic Jenga

Wang et al. (2009) used a nine-level real tower, two cameras, no force sensor, and a reactive motion stop. Fazeli et al. (2019) used force–motion clustering and hierarchical Bayesian inference on real and simulated Jenga; exploration was random and supervised. Luo et al. (2025) used dynamic whipping of a specified block with 30 demonstrations and no online corrections for Jenga. These works establish feasibility and the value of feedback, but not risk-constrained active identification.

### 2.2 Graph-based dynamics

Puthuveetil et al. (2025) learn a contact-graph failure classifier and a graph-network dynamics model for MPPI. Their models use simulator ground-truth mass, contact edges, and full tower state. They report 74% selection accuracy on filtered candidates and 65% collision-free extraction in deterministic simulation, without calibrated uncertainty, active probes, recovery, or real-robot evaluation. Our setting is deliberately different: no privileged simulator state, hidden per-block friction, bounded probes, and explicit irreversibility.

### 2.3 Active identification and safe exploration

OPAX maximizes information gain under resettable episodic dynamics. ActSafe uses pessimistic safety sets and optimistic exploration under calibrated assumptions. Control-barrier methods assume a known safe set and smooth control-affine dynamics. Conformal risk control assumes exchangeability and an eventually safe decision family. These assumptions do not automatically hold for stick–slip contact, state-changing probes, and irreversible tower damage.

### 2.4 Reversibility

Prior reversibility-aware RL learns when actions can be undone and rejects irreversible ones. This supplies the right conceptual distinction but not a contact-dynamics risk model. Our work combines leak-free contact observation, bounded probing, and an explicit non-resettable evaluation.

## 3. Problem Formulation

An episode begins with a settled 54-block tower. Hidden friction is sampled per block from a scenario-dependent distribution; mass is fixed in the main test and perturbed in OOD. The policy receives an immutable observation containing block IDs, layers, slots, poses, velocities, contact pairs, normal/tangent forces, its own probe history, and public nominal parameters. It does not receive the environment, model, data arrays, true mass, true friction, scenario manifest, or physical RNG state.

The action space consists of:

- `Probe(block, direction, peak_force, duration)`: a bounded force ramp;
- `Extract(block, direction, speed, lift, force_limit)`: a shared velocity-controlled extraction;
- `Retreat`: clear forces and settle;
- `Abort`: stop before extraction.

A probe stops at 10 mm target displacement, 15 mm non-target displacement, structural collapse, or its time limit. Structural collapse is defined by height loss >20 mm, non-target tilt >45°, or at least three non-target blocks displaced >20 mm. A 15–25 mm non-target motion is a safety violation, not structural collapse.

The pre-registered utility is `SuccessRate - SafetyViolationRate`. Success requires extraction clearance and no safety or structural failure.

## 4. Environment and Leakage Controls

The environment wraps the validated 54-block MuJoCo model. Policy-facing observations are sanitized and array-read-only. Physical randomization uses domain-separated SHA-256 substreams for mass, friction, and perturbation; policy randomness uses a separate high-entropy stream. Controllers use nominal mass, not sampled mass, and the final three-dimensional force norm is limited.

These controls respond to a phase-1 audit that found true mass in block observations, full environment access, and a recoverable policy RNG seed. Phase 2 does not mix corrected results with v1 rankings.

## 5. Benchmark v2

The benchmark evaluates active identification before one extraction from a fresh tower. Development uses low/mid/high friction means 0.30/0.50/0.70 with standard deviation 0.08 and 1 mm pose perturbation. OOD uses means 0.20/0.80, friction standard deviation 0.12, 10% mass perturbation, and 3 mm pose perturbation. The frozen test uses 24 scenarios; OOD uses 12. All methods share scenario seeds, observations, action budgets, and termination rules.

The pre-registered confirmatory family contains two comparisons: risk-aware active probing versus no probing on structural collapse, and versus random probing on success. Secondary endpoints include safety violations, risk-adjusted utility, target loss, stuck/timeout, probe count, runtime, and posterior calibration.

## 6. Methods

### 6.1 No-probe and structural baselines

`no_probe_static` selects a top/edge block using nominal COM and local support proxies, then extracts with a fixed controller. `contact_graph_static` adds observed contact degree as a GBDM-inspired structural baseline. `random_probe_static` performs one random low-risk probe before the same extraction. `grid_probe_static` performs two fixed-force probes.

### 6.2 Friction posterior

A discrete grid posterior is updated from the observed tangent/normal friction ratio and the time required to reach the 10 mm probe limit. Development diagnostics show that these observations separate friction levels: mean times to limit were approximately 0.249/0.311/0.353 s for friction 0.3/0.5/0.7, with no structural collapses in nine feasibility probes.

### 6.3 Risk-normalized active probing

`active_probe_static` chooses probes by expected information gain divided by a simple predicted-risk proxy. After two probes, it extracts an unprobed block using the same controller as the no-probe baseline. `active_probe_no_risk` removes risk normalization. `active_probe_control` uses posterior-dependent lift/force as a controller ablation.

### 6.4 Risk-aware abstention and oracle

`active_probe_risk_aware` aborts before extraction when the posterior mean exceeds 0.62, a threshold selected only on development data. `oracle_risk_aware` is an evaluator-only diagnostic that uses the extracted block's true friction for the same abstention rule and otherwise matches the no-probe baseline exactly.

## 7. Experimental Setup

Development included a 42-episode pilot, a 72-episode confirmation on new seeds, and a 48-episode risk-aware iteration. The frozen independent test contains 120 episodes across five methods. Experiments ran on four CPU workers with MuJoCo 4.1.0 and a 2 ms timestep. Raw JSONL records include scenario seeds, actions, probe responses, posterior reports, failure taxonomy, and wall time.

## 8. Results

### 8.1 Development

In the six-scenario pilot, active probing achieved 4/6 successes versus 1/6 for no probing and 3/6 for random probing. Posterior means correlated with scenario friction at approximately 0.986. In the 12-scenario confirmation, active probing and no probing both achieved 4/12 successes, but active probing produced seven safety violations versus four. Posterior correlation remained high at approximately 0.971. This was the first warning that identification accuracy did not imply useful decisions.

### 8.2 Risk-aware development iteration

Adding a 0.62 posterior-mean abstention threshold preserved 4/12 successes while reducing safety violations from seven to two; risk-adjusted utility improved from -0.250 to 0.167. A corrected oracle diagnostic achieved 4/12 successes, one safety violation, and utility 0.250. This motivated freezing the method for independent evaluation.

### 8.3 OOD

On 12 OOD scenes, risk-aware active probing achieved 3/12 successes, zero safety violations, six abstentions, and utility 0.250. No probing achieved 5/12 successes, six safety violations, and utility -0.083. The oracle achieved 5/12 successes, one safety violation, and utility 0.333. The direction was encouraging but coverage was low.

### 8.4 Frozen independent test

| Method | Success | Safety violation | Structural collapse | Abstention | Utility |
|---|---:|---:|---:|---:|---:|
| no_probe_static | 10/24 | 9 | 0 | 0 | 0.042 |
| random_probe_static | 11/24 | 8 | 0 | 0 | 0.125 |
| active_probe_static | 5/24 | 19 | 0 | 0 | -0.583 |
| active_probe_risk_aware | 4/24 | 9 | 0 | 11 | -0.208 |
| oracle_risk_aware | 10/24 | 4 | 0 | 7 | 0.250 |

The pre-registered confirmatory family did not survive Holm correction. Risk-aware active probing versus no probing had no structural-collapse difference (p=1.0). Versus random probing, success differed by -29.2 percentage points (95% CI [-50.0, -8.3], exact p=0.0391; Holm p=0.0781).

### 8.5 Failure mechanism

Posterior calibration remained high on test (correlation approximately 0.961, MAE approximately 0.091). The active policy probed one block, formed a global posterior, and extracted a different block. Because friction varies across blocks, the global mean did not represent the target. A single threshold also could not separate low-friction scenes with local structural risk from mid-friction scenes with different contact states. The oracle, which uses the extracted block's true friction, achieved utility 0.250, confirming that target-level information matters.

## 9. Discussion

The central scientific result is a falsification: **better global identification does not automatically yield safer irreversible decisions.** The sensor model and posterior update worked, but the transfer and decision assumptions failed. This explains why development gains can reverse on independent scenes even when calibration remains good.

The result also clarifies the difference between active identification and active risk management. Information gain is not utility. A useful probe must improve a target-level decision enough to justify its own physical risk. In Jenga, the target block, local support topology, and block-to-block heterogeneity are part of the decision state.

A future method should not simply retune the scalar threshold. It should either probe and extract the same block with controlled recovery, estimate a hierarchical distribution of block friction and structural risk, or learn a target-level risk model from observable contact/force features. These are new hypotheses, not results of this paper.

## 10. Limitations

- All results are simulation-only and use provisional material parameters.
- The actuator is a world-frame wrench, not a gripper or full arm.
- The benchmark evaluates one extraction from a fresh tower, not cumulative sequential damage.
- The 15 mm safety threshold prevents most structural collapses, making structural collapse a low-information endpoint in this regime.
- The test contains 24 scenes; confidence intervals remain wide.
- The oracle is diagnostic and not eligible for ranking.
- No test-driven retuning or rerun was performed.

## 11. Conclusion

We presented a leak-free CPU MuJoCo benchmark for irreversible risk-constrained contact identification in Jenga. Bounded probes produced well-calibrated friction posteriors, and a risk-aware abstention rule improved development and OOD risk-adjusted utility. However, the frozen independent test rejected the main hypothesis: the active policy underperformed no probing and random probing because global posterior information did not transfer to the extracted block and a scalar threshold ignored local structural state.

The contribution is not a new success-rate champion. It is a reproducible negative result, a leakage-free experimental platform, and a mechanism-level explanation of why calibrated identification alone is insufficient. Future work must model target-level contact heterogeneity and structural risk jointly, and evaluate whether same-block probing with recovery can convert information into safe completion.

## References

- Puthuveetil, K. P., Zhang, X., Yokoyama, K., and Narita, T. (2025). Strategic Jenga Play via Graph Based Dynamics Modeling. arXiv:2505.09377. https://arxiv.org/abs/2505.09377
- Fazeli, N., et al. (2019). See, feel, act. *Science Robotics*, 4(26), eaav3123. https://doi.org/10.1126/scirobotics.aav3123
- Wang, J., et al. (2009). Robot Jenga. *IROS*, 5248–5253. https://doi.org/10.1109/IROS.2009.5354303
- Luo, J., et al. (2025). Precise and dexterous robotic manipulation via human-in-the-loop reinforcement learning. *Science Robotics*, 10(105), eads5033. https://doi.org/10.1126/scirobotics.ads5033
- Khader, S. A., et al. (2020). Data-efficient model learning and prediction for contact-rich manipulation tasks. *IEEE RA-L*, 5(3), 4321–4328. https://doi.org/10.1109/LRA.2020.2996067
- Kuo, C.-Y., et al. (2021). Uncertainty-aware contact-safe model-based reinforcement learning. *IEEE RA-L*, 6(2), 3918–3925. https://doi.org/10.1109/LRA.2021.3065271
- Dhiman, V., et al. (2023). Control barriers in Bayesian learning of system dynamics. *IEEE TAC*, 68(1), 214–229. https://doi.org/10.1109/TAC.2021.3137059
- Sukhija, B., et al. (2023). Optimistic active exploration of dynamical systems. *NeurIPS*. https://arxiv.org/abs/2306.12371
- As, Y., et al. (2025). ActSafe: Active exploration with safety constraints for reinforcement learning. *ICLR*. https://arxiv.org/abs/2410.09486
- Grinsztajn, N., et al. (2021). There is no turning back. *NeurIPS*. https://arxiv.org/abs/2106.04480
- Angelopoulos, A. N., et al. (2022). Conformal risk control. arXiv:2208.02814. https://arxiv.org/abs/2208.02814
- Lekeufack, J., et al. (2024). Conformal decision theory. arXiv:2310.05921. https://arxiv.org/abs/2310.05921

The complete verified bibliography is in `docs/phase2/references_phase2.bib`.

## 中文摘要

第二阶段研究“当研究对象可能被探测摧毁时，AI 应如何主动辨识接触参数”。我们建立了无泄漏的 MuJoCo Jenga 基准：策略只能观测位姿、速度、接触力和自身动作，不能读取真实质量、摩擦或仿真器状态。策略可以执行受限力斜坡探测，再决定是否抽取积木。

结果表明，探测数据能够较好校准摩擦后验（开发集相关约 0.97），但冻结独立测试拒绝了主假设。主动风险感知策略成功 4/24、安全违规 9 次、风险调整效用 -0.208；零探测成功 10/24、安全违规 9 次、效用 0.042；随机探测效用 0.125；Oracle 效用 0.250。失败机制是：策略探测一个块、估计全局摩擦，却抽取另一个块；块间摩擦异质性和局部结构状态使全局后验无法迁移到目标块，单阈值弃权也没有泛化。

因此，本阶段的科学贡献是负结果和机制解释：**全局辨识精度不是不可逆操作安全的充分条件，目标级接触状态、块间异质性与结构风险必须联合建模。** 我们没有用 test 结果重调阈值或重跑。

## 中文研究总结

- **新问题**：不可逆风险约束下的主动接触辨识，而不是再做一个 Jenga 选块启发式。
- **真实进展**：发现并量化 v1 隐藏状态泄漏；建立无泄漏 v2；证明力—位移/到限时间可校准隐藏摩擦；在 dev/OOD 展示风险感知收益；在正式 test 诚实证伪主假设。
- **关键科学发现**：校准良好的全局后验仍然可能产生错误的目标级风险决策；信息增益不等于任务效用。
- **下一步**：同块探测—恢复—抽取、层次化块间异质性、目标级接触图/力链风险模型；必须使用新版本和新独立测试。
