# Phase-2 Related Work: Irreversible Risk-Aware Contact Identification for Jenga

- **Audit date:** 2026-12-04.
- **Purpose:** verify the closest prior work, identify what JengaLab v1 does and does not establish, and state a research gap that is not another contact-graph selector or a small success-rate improvement.
- **Evidence rule:** claims below were checked against paper full text when available, arXiv metadata, and Crossref DOI records. `P` = peer-reviewed; `R` = preprint verified only as a preprint. A DOI is not treated as evidence of peer review for arXiv-only papers.
- **Companion bibliography:** `docs/phase2/references_phase2.bib`. The bibliography is self-contained and does not modify `docs/references.bib`.

## 1. Executive findings

1. **Robotic Jenga is already solved as a feasibility task.** Wang et al. (2009), Fazeli et al. (2019), and Luo et al. (2025) demonstrate real-robot extraction with, respectively, planning/vision, multisensory probabilistic learning, and learned dynamic whipping. The research question cannot be “can a robot remove a block?”
2. **GBDM is the closest methodological prior, but it is not a safety paper.** Puthuveetil et al. (2025) learn a contact-graph block-failure classifier and a graph-network dynamics model for MPPI. Its extraction policy minimizes predicted non-target displacement in a deterministic simulator; it does not estimate collapse probability, calibrate tail risk, choose informative probes, or guarantee safety under model error.
3. **JengaLab v1 supplies a useful negative result, not a competitive learned controller.** On the frozen 12-scenario CPU test, `static_com`, `robust_com`, and `static_com_gated` achieved 6/12, 7/12, and 5/12 successes; the gate reduced collapses from 6/12 to 0/12 but converted seven cases into active aborts and achieved 0/4 perturbed-scene coverage. This establishes a safety–coverage trade-off in the current model, not robust extraction.
4. **The missing object is a decision rule for irreversible experiments.** The agent must choose whether to probe, extract, retreat, or abstain when (i) contact parameters are hidden, (ii) observations are partial/noisy, (iii) a bad probe can destroy the tower, and (iv) training and deployment episodes are not freely resettable. Existing active-identification methods optimize information but generally assume safe/resettable exploration; safe-exploration methods assume a known cost, a safe seed policy, or a smooth control-affine model; conformal methods control statistical risk only under explicit exchangeability/monotonicity or an eventually safe decision family.
5. **Proposed primary gap:** *risk-calibrated active contact identification under irreversibility*: select low-risk, informative contact probes; update a contact/friction posterior from force–motion evidence; and use the posterior to choose extraction or abstention while explicitly accounting for the possibility that the probe itself causes collapse. Success must be evaluated by risk-adjusted completion and information gained per safe probe, not only average extraction success.

## 2. Core Jenga papers: verified setting, information, method, and evidence

### 2.1 Puthuveetil et al. (2025), *Strategic Jenga Play via Graph Based Dynamics Modeling* — R

**Metadata.** Kavya Puthuveetil, Xinyi Zhang, Kazuto Yokoyama, Tetsuya Narita. arXiv:2505.09377v1, 14 May 2025. Stable URL: <https://arxiv.org/abs/2505.09377>; DOI: <https://doi.org/10.48550/arXiv.2505.09377>. No journal DOI or peer-review status was verified.

**Exact problem setting.** Isaac Lab / Isaac Sim, not MuJoCo. A 54-block, initially 18-level full-size tower is instantiated at random game rounds 1–15. The robot is a 7-DoF Franka with a parallel-jaw gripper, turntable, and push-stick. Block dimensions and masses are sampled from distributions based on measurements of one real Jenga set. Friction is manually tuned so that 47% of blocks in a random initial tower are movable, matching an empirical statistic attributed to Fazeli et al.; this is not contact-level parameter identification. A hand-built state machine rotates the tower, pushes the target about 2 cm with the stick, rotates 180°, and grasps it. The learned extraction controller starts only after this initial push.

**Observations and privileged information.**

- Selection graph: one node per block; node features are 3D dimensions, weight, and a candidate-block one-hot flag. Directed edges connect a block to blocks immediately below with which it is in contact. The primary graph deliberately omits 7D pose.
- Extraction graph: nodes contain weight, candidate flag, and 7D block pose; dimensions are removed. The proposed 3D end-effector displacement is appended as a global graph vector.
- Both models use simulator ground-truth geometry, mass, contact edges, and full tower state. The extraction model therefore has **privileged simulator information** that a real robot would not obtain from an ordinary camera. Fingertip contact traces appear only as qualitative future-work evidence; they are not inputs to the reported controller.
- Selection training targets exclude some obviously invalid removals (for example, a center block in a two-block level). Thus 74% accuracy is on a filtered candidate distribution, not all 54 blocks in arbitrary towers.

**Method.**

- *Selection:* six-layer graph convolutional network, binary classifier for “failure,” where failure includes either a stuck candidate or tower collapse. Training uses 2,000 simulated `(tower, candidate, failure)` pairs and a 4:1 train/test split; 400 held-out rollouts are evaluated.
- *Extraction:* four-layer GNS-style graph network predicts the displacement of every block from the extraction graph and action. Training uses 12,000 transition pairs from random extraction trajectories of 51 timesteps. MPPI uses a five-step horizon, 100 samples per step, and a cost comprising end-effector progress/lateral deviation plus displacement of every non-target block. Reported control frequency is about 30 Hz, limited by graph composition.

**Baselines and metrics.**

- Selection: the same GCN with 7D pose added (`Gsp`) versus the primary pose-free graph (`Gs`). Metric: binary classification accuracy. Results: 0.74 for `Gs`, 0.62 for `Gsp`.
- Extraction: full objective versus an “action-only” naive objective. Metric: fraction of 100 random-target simulation rollouts that remove the block without collapse. Results: 0.65 full objective versus 0.54 action-only.
- No confidence intervals, collapse-severity metric, false-negative cost, risk–coverage curve, probe budget, or real-robot evaluation is reported.

**Verified limitations and what remains unsolved.**

- The initial push is a naive state machine and sometimes moves whole layers; the authors identify integration of selection and extraction, and dynamic control of the initial push, as future work.
- The model is deterministic and trained/evaluated in the same simulator family. There is no calibrated epistemic uncertainty, out-of-distribution detector, formal safety filter, or guarantee under contact-model error.
- No active parameter identification, no comparison to force/tactile feedback, no recovery after a bad push, and no sequential non-resettable evaluation of a policy are reported.
- The 65% and 74% numbers are not directly comparable to JengaLab v1: robot embodiment, candidate filtering, action space, initial push, simulator, tower initialization, and failure semantics differ.

### 2.2 Fazeli et al. (2019), *See, feel, act* — P

**Metadata.** Nima Fazeli, Miquel Oller, Jiajun Wu, Zheng Wu, Joshua B. Tenenbaum, Alberto Rodriguez. *Science Robotics* 4(26), eaav3123, 30 January 2019. DOI: <https://doi.org/10.1126/scirobotics.aav3123>. Open author manuscript: <https://hdl.handle.net/1721.1/126656>.

**Exact problem setting.** Both MuJoCo simulation and a real robot play sequential Jenga on randomly generated towers. The real setup uses an RGB RealSense D415, a wrist-mounted ATI Gamma six-axis force/torque sensor, a compliant/pronged gripper, and proprioception. Actions are a 1 mm push primitive with selectable contact location/heading and retraction, followed by a separately planned extract/place primitive. A run ends when all blocks are explored, a block is dropped outside the tower, or the tower topples. The real experiment adds supervisor logic and uses 10 mm displacement / 15° rotation limits partly because vision becomes unreliable beyond them.

**Observations and privileged information.** Simulation directly observes robot/block states and forces; the real robot observes noisy estimated block poses, proprioception, and force/torque measurements. The learned state includes block configuration, force, tower perturbation, and robot push variables. Unlike GBDM, tactile/force evidence is central to inference.

**Method.** A temporal hierarchical Bayesian model clusters force–motion trajectories into four interpretable modes (no contact, stuck/no move, easy move, hard move), then learns mode-conditioned Bayesian neural-network transition models in the joint force/visual domain. Hamiltonian MCMC infers latent states/modes online; a five-step sampling-based greedy MPC penalizes predicted tower perturbation and stuck behavior.

**Baselines and metrics.** Simulation baselines are a feed-forward neural network, mixture of regressions, and PPO, with matched states/actions/MPC where applicable. The main metric is consecutive successful extractions versus interaction samples. HMA reaches the expected roughly 21 movable blocks within about 100 samples; mixture of regressions needs roughly an order of magnitude more. In the real pre/post exploration test, block-extraction success rises from 56% to 88%, side-block extraction from 42.6% to 78.3%, and 42.7% of blocks are displaced. The paper reports these as task metrics, not as calibrated collapse-risk bounds.

**Limitations and unsolved questions.** The real system includes a hand-coded supervisor explicitly tuned to allow mistakes; exploration is random rather than safety-constrained information gathering. The paper does not provide cross-batch friction identification, distribution-free risk guarantees, a formal stopping certificate, or a controlled study of irreversible probe risk. Its strongest lesson for JengaLab is evidentiary: force–motion data can distinguish contact regimes that vision alone cannot.

### 2.3 Wang et al. (2009), *Robot Jenga: Autonomous and Strategic Block Extraction* — P

**Metadata.** Jiuguang Wang, Philip Rogers, Lonnie Parker, Douglas Brooks, Mike Stilman. IROS 2009, pp. 5248–5253. DOI: <https://doi.org/10.1109/IROS.2009.5354303>.

**Exact problem setting.** A real 5-DoF Pioneer arm with two CMOS cameras and no force sensor. Important corrections to common summaries: the experimental tower has **nine levels**, not 18; side blocks are pre-pulled about 0.5 cm; removed blocks are dropped aside rather than placed on top; disturbed blocks are not repaired. These simplifications matter when comparing success rates.

**Observations and privileged information.** Monocular active-contour pose estimation plus overhead optical-flow tower-motion estimation. There is no tactile/force observation and no hidden-parameter estimator. Camera calibration and known block geometry are assumed.

**Method.** Three-stage planner: restrict to side blocks; rank candidates using a history-based decision table and revisit neighbors after successful removals; then run a Newton physics simulation to test removability. During execution, optical-flow motion above an experimentally set threshold triggers a stop and updates the decision table.

**Baselines and metrics.** No controlled algorithmic baseline is reported. Metrics are attempts, successful extractions, motion-triggered aborts, and per-trial success percentage over 20 trials. Nine trials extracted three blocks, two extracted none, and one extracted five; about half the trials had at least 90% successful attempts.

**Limitations and unsolved questions.** The authors state that physics simulation often failed to detect instability in the reduced tower and did not play a significant role in their experiments. Vision error was a critical failure source. There is no uncertainty calibration, force-based contact identification, statistical risk bound, or general guarantee under unknown friction. The paper is evidence that reactive stopping and history matter, not that a simulator alone can certify safe extraction.

### 2.4 Luo et al. (2025), *Precise and dexterous robotic manipulation via human-in-the-loop reinforcement learning* — P

**Metadata.** Jianlan Luo, Charles Xu, Jeffrey Wu, Sergey Levine. *Science Robotics* 10(105), eads5033, 20 August 2025. DOI: <https://doi.org/10.1126/scirobotics.ads5033>. Open manuscript: arXiv:2410.21845v3, <https://arxiv.org/abs/2410.21845>.

**Exact problem setting.** HIL-SERL is evaluated on seven real-robot task families. The Jenga task is **dynamic whipping of a specified block**, not strategic selection or slow quasistatic extraction. A deformable whip strikes the block at high speed; the desired behavior is deliberately open-loop and repeatable.

**Observations and privileged information.** Wrist/side RGB images, end-effector poses/twists, forces/torques when available, and gripper state. Actions are Cartesian twists for impedance-controlled tasks or feedforward end-effector wrenches for dynamic tasks. No simulator ground truth is used at deployment.

**Method and Jenga-specific caveat.** The general system combines RLPD, pretrained vision features, a binary success classifier, demonstrations, and human corrections. However, the Jenga task deliberately uses **30 expert demonstrations and no real-time human corrections**, because intervention during whipping is impractical. This distinction must not be lost when citing “human-in-the-loop” as the safety mechanism for Jenga.

**Baselines and metrics.** The Jenga comparison is against flat behavior cloning trained on 50 demonstrations. Over 100 evaluation trials, HIL-SERL reports 100% success versus 8% BC after 1.25 hours of real training; Jenga cycle time is not reported. Other tasks compare to HG-DAgger and prior RL methods, but those aggregate numbers are not Jenga risk estimates.

**Limitations and unsolved questions.** The target block is specified; there is no strategic block-selection result, hidden-friction identification, calibrated collapse probability, or quantified Jenga disturbance benchmark. The policy’s low action variance is interpreted as consistent open-loop execution, not epistemic certainty. Near-perfect success on the reported task distribution does not establish safety under arbitrary tower states, contact parameters, or irreversible failures.

## 3. Adjacent work that constrains the claimed novelty

### 3.1 Contact-grounded dynamics and contact-safe learning

| Paper and verified metadata | Setting / observations | Method / baselines / metrics | Limitations relevant to Jenga |
|---|---|---|---|
| **Khader et al. (2020), Data-Efficient Model Learning and Prediction for Contact-Rich Manipulation Tasks.** *IEEE RA-L* 5(3), 4321–4328. DOI: [10.1109/LRA.2020.2996067](https://doi.org/10.1109/LRA.2020.2996067). **P** | Simulated 1D sliding block with stick/slip/free modes; real bimanual 7-DoF YuMi peg contacting wood and steel. State is joint position/velocity; action is joint torque; observation noise is not modeled. | Hybrid automata: DP-GMM mode discovery, GP mode dynamics, SVM guard, GP reset maps, unscented/Monte Carlo uncertainty propagation. Baselines: GP, manifold GP, PETS-style probabilistic ANN. Metrics: multi-step NLL/RMSE on D15/D40 datasets and controller-gain shift tests. | Directly shows why contact-mode changes and reset maps matter for long-horizon prediction, but does not optimize safe probes, estimate collapse risk, or handle many mutually moving bodies. GP scaling and occasional variance underestimation remain. |
| **Kuo et al. (2021), Uncertainty-Aware Contact-Safe Model-Based Reinforcement Learning.** *IEEE RA-L* 6(2), 3918–3925. DOI: [10.1109/LRA.2021.3065271](https://doi.org/10.1109/LRA.2021.3065271). **P** | Simulated and real bowl mixing with a stick; real scooping. Position/velocity and force/torque or torque measurements; reference trajectories intentionally avoid stiff contact. | Approximate GP dynamics with probabilistic MPC. Model uncertainty scales down control amplitude and biases controls toward velocity reduction. Baselines: contact-unsafe MBRL and global sample-count uncertainty. Metrics: tracking error, top 3/5/10% stick forces, joint torque, and scattered material. | “Safe” means reduced contact intensity, not a formal guarantee. Parameters are tuned from conservative settings; workspace is limited; independent output GPs miss correlations; execution-time safety is future work. |
| **Sánchez-González et al. (2020), Learning to Simulate Complex Physics with Graph Networks.** ICML 2020, PMLR 8459–8468. Stable URL: [PMLR](https://proceedings.mlr.press/v119/sanchez-gonzalez20a.html). **P** | Particle/rigid/deformable systems with connectivity and node state; learned interaction dynamics. | Graph Network-based Simulator; message passing with learned dynamics. Evaluated by rollout accuracy and generalization to more particles/longer horizons, not robot safety. | GBDM’s direct architectural foundation. Learned graph dynamics do not automatically enforce friction cones, non-penetration, calibrated uncertainty, or safety. |

**Implication.** “Use a contact graph” and “predict all blocks” are already prior art. A Jenga contribution must instead change the **decision objective and guarantee**: contact-mode-aware risk estimation, informative probing, irreversibility, and calibrated failure control.

### 3.2 Active system identification and safe exploration

| Paper and verified metadata | Setting / observations | Method / baselines / metrics | Limitations relevant to Jenga |
|---|---|---|---|
| **Sukhija et al. (2023), Optimistic Active Exploration of Dynamical Systems (OPAX).** NeurIPS 2023; arXiv:2306.12371v2. Stable URL: [arXiv](https://arxiv.org/abs/2306.12371). **P** | Episodic continuous-state/action systems with resets; full state/action transitions; calibrated probabilistic dynamics. | Maximize information gain / epistemic uncertainty with an optimistic optimal-control planner. Baselines: random, mean active exploration, PETS active exploration, H-UCRL. Metrics: uncertainty reduction and zero-shot downstream return on Pendulum, MountainCar, Reacher, Swimmer, Cheetah, and simulated manipulation. | No safety constraint and no irreversibility. Guarantees assume calibration, Lipschitz continuity or RKHS structure, and noise conditions; contact-induced stick/slip violates a globally smooth-model assumption. |
| **Dhiman et al. (2023), Control Barriers in Bayesian Learning of System Dynamics.** *IEEE TAC* 68(1), 214–229; online 2021. DOI: [10.1109/TAC.2021.3137059](https://doi.org/10.1109/TAC.2021.3137059). **P** | Unknown control-affine dynamics; observed state, control, and derivative; known safe set and relative degree. | Matrix-variate GP learns drift/input gain; probabilistic CLF/CBF chance constraints become an SOCP; self-triggering extends safety between updates. Baselines: mean CBF, no-learning CBF, CoGP/diagonal GP. Metrics: weighted prediction error, runtime, obstacle avoidance, and uncertainty. | Simulation on pendulum/Ackermann, not real contact manipulation. Safety depends on a known barrier, smooth control-affine dynamics, and Bayesian calibration; it does not solve hybrid contact topology or irreversible tower damage. |
| **As et al. (2025), ActSafe: Active Exploration with Safety Constraints for Reinforcement Learning.** ICLR 2025; arXiv:2410.09486v3. Stable URL: [arXiv](https://arxiv.org/abs/2410.09486). **P** | Episodic CMDP with known bounded reward/cost, unknown dynamics, additive noise, and an initial nonempty safe policy set. | Pessimistic safety-set maintenance plus optimistic epistemic-uncertainty exploration and safe-set expansion. Baselines include CPO, Lambda, BSRP-LAG, greedy, uniform, and optimistic exploration. Metrics: return and constraint cost on Safety-Gym/RWRL; 10 seeds for vision experiments. | Guarantees require calibration/RKHS/continuity assumptions and constrain expected cumulative cost, not zero probability of a catastrophic irreversible event. The practical vision variant assumes a 200k-step warm-up data period. |

**Implication.** Active identification under a hard “do not destroy the tower” constraint is not equivalent to OPAX plus a collapse penalty. It needs a feasible safe action set, a model of probe-induced risk, and a notion of recoverability or acceptable risk budget.

### 3.3 Conformal and uncertainty-aware risk control

| Paper and verified metadata | Setting / observations | Method / baselines / metrics | Limitations relevant to Jenga |
|---|---|---|---|
| **Angelopoulos et al. (2022; v4 2025), Conformal Risk Control.** arXiv:2208.02814. Stable URL: [arXiv](https://arxiv.org/abs/2208.02814). **R** | Exchangeable calibration/test losses; bounded monotone loss in a conservativeness parameter; an eventually safe maximum-conservatism choice. | Choose a threshold so expected test loss is at most a target, tight up to O(1/n). Extensions discuss distribution shift, quantile, multiple/adversarial risk, and U-statistics. Examples use vision/language losses. | Exchangeability and monotonicity are substantive. Calibration on random simulator rollouts does not automatically transfer to sequentially selected, state-changing probes; marginal expected risk is not a per-episode safety certificate. |
| **Lekeufack et al. (2024), Conformal Decision Theory: Safe Autonomous Decisions from Imperfect Predictions.** arXiv:2310.05921v3. Stable URL: [arXiv](https://arxiv.org/abs/2310.05921). **R** | Online decisions with delayed bounded loss; an eventually safe family of decision rules indexed by one conservativeness variable. No world-model assumption. | Update the decision parameter to control realized empirical risk over history. Baselines: aggressive/conservative planners, ACI, UCB/LCB, and oracles. Metrics: collision/success/time/distance, grasp throughput/failure risk, and trading loss/return. | The bound is retrospective average risk and assumes an eventually safe decision family exists. It does not predict contact dynamics, and a single scalar controller cannot by itself certify that a probe is safe. |

### 3.4 Irreversibility and non-resettable interaction

**Grinsztajn et al. (2021), There Is No Turning Back: A Self-Supervised Approach for Reversibility-Aware Reinforcement Learning.** NeurIPS 2021; arXiv:2106.04480v3. Stable URL: [arXiv](https://arxiv.org/abs/2106.04480). **P**

- **Setting/observations:** tabular or pixel observations from Cartpole, a synthetic turf-side-effect environment, and Sokoban. Some experiments deliberately do not reset after failure; reversibility is learned from observed trajectories.
- **Method:** learn temporal order between state pairs with a Siamese classifier; use estimated reversibility either as an exploration penalty (RAE) or an action-rejection filter (RAC).
- **Baselines/metrics:** PPO, IMPALA, DQN, and M-DQN; episode length, solved Sokoban levels, spoiled-grass side effects, and reversibility-threshold sweeps.
- **Limitations:** no physical contact dynamics, no calibrated risk, and reversibility is policy/coverage dependent. It supplies the correct conceptual distinction—reversible probe versus irreversible damage—but not a Jenga safety controller.

**Historical robotic precursor.** Kruusmaa, Gavshin, and Eppendahl (2007), *Don't Do Things You Can't Undo: Reversibility Models for Generating Safe Behaviours*, ICRA 2007, pp. 1134–1139, DOI: [10.1109/ROBOT.2007.363137](https://doi.org/10.1109/ROBOT.2007.363137). **P.** The metadata and DOI were verified with Crossref; full text was not accessible in this audit, so no quantitative result is attributed to it. Grinsztajn et al. (2021) summarize it as an early robotic reversibility model that requires explicit state–action pairs and their reversal actions. It establishes that irreversibility-aware robot control predates current RL methods, but it does not supply hidden-contact identification or calibrated Jenga risk.

**Synthesis across these literatures.** Among the directly reviewed work, none jointly provides (i) contact-grounded dynamics, (ii) hidden-parameter posterior identification from safe probes, (iii) an explicit irreversibility/recoverability constraint, and (iv) calibrated evaluation on sequential non-resettable tower states. That intersection is the proposed gap.

## 4. GBDM versus JengaLab v1

| Dimension | GBDM (Puthuveetil et al., 2025) | JengaLab v1 | Consequence for comparison |
|---|---|---|---|
| Simulator / embodiment | Isaac Lab; Franka, gripper, turntable, push-stick | MuJoCo 4.1.0 CPU; 54 free blocks; world-frame wrench, no arm/gripper | Different contact solver, action space, and embodiment; success rates cannot be ranked across papers. |
| Tower distribution | Full 54-block towers at random rounds 1–15; randomized dimensions/mass; friction manually tuned | Fresh 54-block, 18-layer tower; nominal/uncertain/perturbed mass, friction, and pose; one extraction per episode | GBDM covers more advanced static configurations; v1 isolates parameter uncertainty and single-action safety. |
| Observations | Ground-truth contact graph, dimensions/mass; extraction uses full 7D pose of every block | Block IDs/layers, poses, velocities, action history; no true friction/mass or contact-force input to policies | GBDM has a stronger state-estimation assumption. A fair v2 comparison must give every method the same restricted observation interface. |
| Selection | GCN predicts stuck-or-collapse failure; 74% accuracy on filtered candidates | Static/uncertainty-aware COM and support-aware heuristics; no learned contact graph | v1 does not reproduce or surpass GBDM selection. Adding a graph alone would be replication, not novelty. |
| Dynamics / control | Learned GNS dynamics in MPPI; penalizes predicted non-target displacement | Hand-designed force/velocity wrench controller; optional 15 mm displacement gate | v1’s gate is reactive and conservative; GBDM is predictive but not risk-calibrated. |
| Uncertainty | No predictive uncertainty or risk bound in reported controller | Samples mass/friction for COM scoring; no learned posterior from interactions | Neither performs safe active identification. This is the open space. |
| Safety semantics | Binary success without collapse; no confidence level | Explicit collapse and `safety_abort`; frozen paired test | v1 is better suited to risk–coverage analysis, but its thresholds are provisional and simulation-only. |
| Sequential play | Selection and extraction evaluated separately on spawned round states | One extraction from a fresh tower | Neither establishes a safe non-resettable sequential policy under hidden contact parameters. |

**What v1 actually supports.** The frozen test supports only this statement: in this MuJoCo benchmark, a 15 mm early-motion gate reduced simulated collapses and non-target displacement at the cost of extraction coverage. It does **not** support a claim of general robustness, real-robot safety, or superiority to GBDM. The zero-collapse gate result is compatible with pervasive abstention: all seven gated failures were safety aborts, and perturbed coverage was 0/4.

**What would be incremental rather than a research contribution.** Replacing COM features with a contact graph, adding a larger GNN, or tuning the gate to gain a few percentage points would not address the central issue. Those changes leave the experiment-selection problem untouched: the agent still either acts once under uncertainty or stops after motion is already visible.

## 5. Research gap and testable claim

### 5.1 Gap statement

**When contact parameters are hidden and a failed probe is irreversible, how should a robot choose a sequence of informative but risk-limited interactions, update its contact model from force–motion evidence, and decide when extraction is justified?**

This is distinct from prior work because the object being identified is also the object that can be destroyed. The unit of analysis is not a single prediction or a single extraction; it is the **safe information gained per unit of irreversible risk**.

### 5.2 Primary falsifiable claim

> Under matched observations, action/probe budgets, and physical scenarios, a risk-constrained active contact-identification policy will improve the collapse–completion frontier over zero-probe, random-probe, and fixed-grid-probe policies, and the improvement will remain after matching probe count and controller conservatism. If gains disappear under these controls, or if posterior calibration improves without better task-level risk, the claim is rejected.

The claim is stronger than “higher success rate” because it requires all of the following:

1. lower collapse risk at matched completion rate, or higher completion at matched collapse budget;
2. informative force–motion observations rather than access to hidden simulator parameters;
3. a measured posterior-calibration improvement that is causally used by the controller;
4. no hidden advantage from extra probes, longer wall time, or a more conservative extraction controller;
5. consistent direction under held-out friction/contact/pose shifts.

## 6. Candidate falsifiable directions

### Direction A — Risk-constrained active contact identification under irreversibility (**recommended primary**)

**Hypothesis.** A micro-probe policy maximizing expected posterior information gain subject to a predicted collapse-risk constraint and a hard motion/force filter will dominate no-probe, random-probe, and grid-probe baselines on a risk-adjusted completion metric.

**Method.** Maintain per-block or per-contact friction/contact posterior from complete force–displacement/velocity traces, not only peak slip force. Candidate probes are scored by expected information gain divided by predicted irreversible risk, then passed through a separate hard safety filter. Extraction uses posterior quantiles and can abstain when the posterior remains indeterminate.

**Baselines.** Zero probe; random safe-region probe; fixed force grid; active information gain without risk normalization; active policy with oracle friction as a diagnostic upper bound only; matched-probe-count and matched-controller ablations.

**Metrics.** Collapse rate, safe completion rate, risk-adjusted completion, posterior coverage and interval width, information gain per safe probe, probe count, wall time, and OOD transfer. Pre-register a non-inferiority margin for completion and a minimum collapse-rate improvement.

**Differentiation.** OPAX supplies information-driven exploration but no safety; ActSafe supplies safe exploration but assumes a known cost and safe seed policy; Fazeli supplies tactile inference but random exploration; GBDM supplies learned dynamics but no active identification or calibrated risk. The contribution is their missing intersection, not a new graph architecture.

**CPU-MuJoCo feasibility.** High. Use short force ramps on low-risk candidates, existing 54-body MuJoCo rollouts, a small discrete/Beta or Gaussian posterior, and lightweight risk features. No GPU, arm kinematics, or large GNN is required. The main compute cost is repeated paired rollouts for uncertainty/risk estimation.

**Falsification.** Reject if active probing only helps by using more actions, if random probes match it, if the posterior is not calibrated on held-out contact conditions, or if improved parameter estimates do not improve the collapse–completion frontier.

### Direction B — Contact-mode-resolved counterfactual risk envelopes

**Hypothesis.** A hybrid contact-mode model with learned reset/transition behavior will provide earlier and better-calibrated warnings of impending non-target motion than pose-only GBDM-style dynamics or a displacement gate.

**Method.** Represent free, stick, slip, and support-loss modes; learn or fit mode dynamics and reset maps; propagate a small ensemble/particle set over candidate extraction actions. Report an upper confidence envelope for non-target displacement and a separate stuck probability.

**Baselines.** Static COM, v1 displacement gate, GBDM-like deterministic graph dynamics reimplemented under the same observations, Khader-style hybrid predictor without risk propagation, and an oracle simulator diagnostic.

**Metrics.** Time-to-threshold warning, false alarms per successful extraction, tail coverage of non-target displacement, Brier score for collapse/stuck, and risk–coverage area under the curve.

**Differentiation.** Khader et al. validate hybrid prediction on one manipulated object; GBDM predicts all blocks but not calibrated failure risk. The new object is a contact-grounded, mode-resolved **risk envelope for irreversible tower interactions**.

**CPU-MuJoCo feasibility.** Medium-high. A low-dimensional hybrid model or ensemble of short MuJoCo rollouts is sufficient; exact 54-body graph learning is unnecessary for the first study.

**Falsification.** Reject if the hybrid envelope does not improve held-out tail coverage or warning lead time over a well-tuned velocity/displacement predictor, or if its computational cost eliminates online usefulness.

### Direction C — Conformal decision-level risk control for non-resettable probe sequences

**Hypothesis.** Calibrating the probe/extract/abstain decision threshold on independent development sequences can control empirical irreversible risk while preserving more completion than a fixed displacement gate, even when the underlying dynamics predictor is imperfect.

**Method.** Use conformal risk control for a monotone loss over a conservativeness parameter, and conformal decision theory for online threshold adaptation. Treat sequential dependence explicitly with blocked/weighted calibration or by calibrating at the episode level; report the exact exchangeability assumption rather than claiming conditional safety.

**Baselines.** Fixed 5/10/15/20 mm gates, fixed collapse-risk thresholds, ACI prediction-set control, and an oracle-risk threshold.

**Metrics.** Empirical collapse risk versus target, completion at matched risk, calibration slope, interval width, regret to oracle frontier, and performance under deliberate distribution shift.

**Differentiation.** Existing conformal work calibrates generic prediction sets or abstract decisions; it does not address state-changing, non-resettable contact experiments. The contribution is a careful formulation of what conformal guarantees do and do not survive sequential intervention, not a claim that conformal prediction makes unsafe physics safe.

**CPU-MuJoCo feasibility.** High for calibration and policy evaluation; the main requirement is a large bank of independent development episodes and a clear episode-level risk unit.

**Falsification.** Reject if nominal coverage fails under blocked sequential evaluation, if the method is more conservative than a tuned fixed gate at equal completion, or if its benefit vanishes when the base predictor is strengthened.

### Direction D — Non-resettable multi-extraction survival benchmark

**Hypothesis.** Policies optimized for one fresh-tower extraction will be suboptimal for expected safe blocks before collapse once extraction history changes contact state and support.

**Method.** Freeze a sequential benchmark with no tower reset within an episode, no free placement, hidden per-block friction/pose perturbations, optional retreat/abstention, and a fixed action/time budget. Evaluate policies trained or selected under the same sequential objective.

**Baselines.** Random, static COM, GBDM-style selector/dynamics where implementable, v1 gated COM, and recovery-aware variants. Use shared scenario manifests and paired seeds.

**Metrics.** Expected number of safe extractions before collapse, survival curve, collapse severity, CVaR of blocks lost, abort/recovery rate, and cumulative non-target displacement—not only per-attempt success.

**Differentiation.** Real-robot Jenga papers demonstrate sequential play, and GBDM spawns advanced rounds, but neither provides a controlled hidden-parameter, non-resettable benchmark with calibrated risk and matched observations. The contribution is the benchmark and the demonstration that single-extraction rankings do not predict sequential safety.

**CPU-MuJoCo feasibility.** Medium. Episodes are longer, but 54-body CPU rollouts and a few policies are tractable with a fixed extraction/time cap and staged dev/test runs.

**Falsification.** Reject if single-extraction and sequential rankings are identical across policies and perturbations, or if sequential outcomes are dominated by trivial early-abstention without a meaningful completion metric.

## 7. Recommended evidence package for Phase 2

1. **Reproduce the comparison interface, not the headline percentage.** Implement a common observation mask and action budget before comparing any learned method with v1.
2. **Separate stuck, slip, local support loss, global collapse, perception/state-estimation failure, and active abort.** GBDM merges stuck and collapse in selection; Jenga risk analysis should not.
3. **Use hidden parameters honestly.** True friction, mass, contact forces, and simulator state must not leak into policies. Oracle runs are diagnostic only.
4. **Pre-register risk–completion endpoints.** Primary: collapse rate and safe completion under matched budgets. Secondary: posterior calibration, information gain, severity, runtime, and OOD behavior.
5. **Keep negative results.** A safe policy that always abstains, a probe that improves posterior calibration but not task risk, and a conformal method that fails under sequential dependence are all informative falsifications.
6. **Do not claim real-world safety from MuJoCo.** The current physical parameters are provisional, and no real Jenga batch, gripper, or force-sensor dataset has been measured by JengaLab.

## 8. Source-access notes

- Full text was read for Puthuveetil 2025, Fazeli 2019 (open author manuscript), Wang 2009 (institutional repository), Luo 2025 (arXiv v3), Khader 2020, Kuo 2021, Dhiman 2023 (arXiv v2), OPAX, ActSafe, Grinsztajn et al. 2021, Conformal Risk Control, and Conformal Decision Theory. Kruusmaa et al. (2007) was used only as a metadata-verified historical precursor because its full text was not accessible.
- Crossref was used to verify author/title/venue/year/DOI for DOI-bearing peer-reviewed entries. Venue/year for DOI-less conference entries was checked against paper headers and arXiv metadata; arXiv metadata was also used for preprint versions and author lists.
- No claim of peer review is made for GBDM, Conformal Risk Control, or Conformal Decision Theory because only preprint versions were verified.
- The existing `docs/literature.md` remains a useful broader database, but this Phase-2 file corrects/qualifies several details: Wang’s experiment used a nine-level tower and no force sensor; Luo’s Jenga task used demonstrations without online corrections; GBDM’s 74% selection result uses filtered candidates and privileged simulator features.
