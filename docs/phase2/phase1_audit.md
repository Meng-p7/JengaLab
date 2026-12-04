# Phase-1 Scientific Audit — JengaBench v1

- **Audit date:** 2026-12-04
- **Scope:** v1 environment, policy interface, episode harness, metrics, analysis, frozen-test evidence, and scientific claims.
- **Mode:** read-only code audit. No git commands were run and no code/config/result files were modified. This report is the only write.
- **Question audited:** whether v1 supports its claimed single-block safety/robustness comparison under hidden mass/friction/initial-state uncertainty.

## 1. Executive verdict

**Verdict: v1 is a useful engineering pilot and failure-analysis artifact, but it is not yet a valid confirmatory safety/robustness benchmark.**

Three issues are release-blocking for scientific use:

1. **The policy information barrier is broken.** Policies receive the mutable `JengaEnvironment`, including true `body_mass`, `geom_friction`, `data`, reset/step/wrench methods, and evaluator-derived metrics. Current `static_com` and `support_aware` policies actually consume true mass; the shared controller also uses true target mass for lift.
2. **The policy RNG can reveal the physical scenario seed.** Reset randomization and policy randomness start from the same small, public integer seed space. An audit probe recovered seed `20007` by brute-forcing `0..30000` against `rng.bit_generator.state`; the public reset algorithm can then replay hidden mass, friction, and perturbation draws.
3. **The reported “collapse” endpoint is mostly a displacement-threshold event, not observed tower collapse.** In the frozen test, 21 of 22 episodes labelled `collapse` had both tower-height loss `<= 2 mm` and maximum tilt `<= 5°`; all 22 had height loss `<= 2 mm`.

The frozen test does support a narrower descriptive statement: **on these 12 simulated fresh-tower scenarios, a reactive 15 mm non-target displacement gate converted six static-COM threshold failures into non-collapse failures, while also converting one static-COM success into an abort.** It does not establish general safety, confirmatory significance, cumulative robustness, or real-world transfer.

## 2. Severity and classification legend

- **Critical:** invalidates the benchmark's information boundary or core comparison.
- **High:** can materially change conclusions or produces unsupported confirmatory claims.
- **Medium:** important validity, interpretation, or reproducibility limitation.
- **Low:** localized correctness or documentation issue.
- **Actual bug:** implementation contradicts its own contract or creates a concrete incorrect/vulnerable behavior.
- **Design limitation:** implementation may match the stated v1 scope, but the scope cannot support the broader scientific capability being claimed.
- **Claim mismatch:** code/evidence are narrower than the paper/report wording.

## 3. Severity-ranked findings summary

| ID | Severity | Classification | Finding |
|---|---|---|---|
| F-01 | Critical | Actual bug | Policies receive the full mutable environment and can read or alter hidden evaluator state. |
| F-02 | Critical | Actual bug | Current static/support policies and the controller consume true mass despite the nominal/unknown-mass contract. |
| F-03 | Critical | Actual bug | Policy RNG state is seed-recoverable and coupled to physical randomization. |
| F-04 | High | Actual bug + claim mismatch | `collapse` is an operational threshold label, not a validated physical-collapse construct. |
| F-05 | High | Actual statistical bug | Percentile bootstrap gives degenerate proportion CIs; `n >= 10` is treated as reliable. |
| F-06 | High | Claim mismatch | Confirmatory-sounding “significant” language is unsupported after multiplicity and small-n considerations. |
| F-07 | High | Actual spec/config inconsistency + design limitation | Frozen test used 12 scenarios although config declares 120; no power analysis; only 4 per difficulty. |
| F-08 | High | Actual benchmark-integrity bug + design limitation | Formal-test-once, hash enforcement, and test-seed secrecy are not technically enforced. |
| F-09 | Medium | Design limitation | One extraction from a fresh tower cannot measure cumulative safety, recovery, or active-experiment robustness. |
| F-10 | Medium | Actual implementation/claim mismatch | Controller and action-sampling confounds prevent clean attribution across several baselines. |
| F-11 | Medium | Actual experimental-design bug | Mass, friction, perturbation, and policy randomness are not independent substreams. |
| F-12 | Medium | Design limitation + claim mismatch | The safety gate is reactive displacement stopping, not pre-action safety filtering or guaranteed abstention. |
| F-13 | Medium | Actual metric-comparability limitation | Non-target metric populations vary with the selected target; height loss is a top-envelope proxy. |
| F-14 | Medium | Actual classification bug | Failure taxonomy conflates physical failure, numerical/harness failure, stuck, and slow extraction. |
| F-15 | Medium | Claim mismatch | Paper/report contain stale and contradictory statements about test use, method status, and controller settings. |
| F-16 | Medium | Novelty limitation | The support-aware contribution overlaps directly with prior Jenga/GBDM ideas and does not implement the stated H2 mechanism. |
| F-17 | Medium | Actual controller bug | `max_force` limits only horizontal force; lift is added afterward, gravity is hardcoded, and commands are not validated. |
| F-18 | Medium | Design limitation | Provisional physics, fixed-duration settling, and missing perturbation modalities limit robustness claims. |

## 4. Detailed findings

### F-01 — Critical — Policies receive the full mutable environment

**Classification:** Actual bug / benchmark-integrity vulnerability.

**Evidence:**

- The only policy interface is `choose(env: Any, rng: np.random.Generator)` (`jengalab/policies.py:25-30`), and the harness passes the live environment directly (`jengalab/benchmark.py:203-205`).
- The environment publicly exposes `config`, `physics`, `model`, and `data` (`jengalab/simulation.py:301-311`).
- Exposed methods include `reset`, `step`, `settle`, `apply_extraction_wrench`, and `clear_wrenches` (`jengalab/simulation.py:440-586`), plus true-mass-weighted tower metrics and collapse metrics (`jengalab/simulation.py:676-757`).
- `get_block_state` returns true mass, body/geom IDs, full pose/velocity, and applied wrench (`jengalab/simulation.py:539-556`).
- There is no read-only observation object, capability-restricted proxy, action validator, or policy sandbox between `choose` and the simulator.

**Concrete impact:**

A future policy can read `env.model.body_mass`, `env.model.geom_friction`, `env.data`, contact arrays, and evaluator metrics. It can also call `reset`, `step`, or wrench methods during `choose`, changing the evaluation scene or dynamics before the harness records the command. This is not merely a hypothetical hidden-field leak: the API grants mutation authority over the system being evaluated. Current policies do not exploit mutability, but the benchmark cannot enforce its own stated rule that policies must not read hidden parameters (`docs/benchmark_spec_v1.md:67`).

**V2 remediation:**

- Pass an immutable, serializable `Observation` containing only approved fields; never pass `env`, `model`, or `data`.
- Return a validated `PolicyAction`; the harness alone performs reset, stepping, and wrench application.
- Add negative capability tests proving policy code cannot access hidden arrays, scenario manifests, seed state, or mutator methods.
- Keep oracle access in a separate evaluator-only diagnostic path that is excluded from rankings.

### F-02 — Critical — True mass is consumed by current policies and the controller

**Classification:** Actual bug; directly violates the nominal/unknown-mass baseline definition.

**Evidence:**

- `get_block_state` includes `"mass": float(self.model.body_mass[item.body_id])` (`jengalab/simulation.py:549`).
- `_mass` uses that field whenever present (`jengalab/policies.py:77-78`), and `_com` uses `_mass` unless overridden (`jengalab/policies.py:88-99`).
- `StaticComPolicy.choose` calls `_com` without a mass override (`jengalab/policies.py:186-214`); `SupportAwarePolicy.choose` does the same (`jengalab/policies.py:289-337`). `GatedStaticComPolicy` inherits the static path (`jengalab/policies.py:256-267`).
- The shared controller obtains true target mass and computes lift as `lift_fraction * block_mass * 9.81` (`jengalab/benchmark.py:218-239`).
- This contradicts “static COM uses nominal equal mass” (`docs/benchmark_spec_v1.md:62`) and the v2 requirement that controllers use posterior/nominal information rather than hidden truth (`docs/phase2/preregistration_v2.md:47`).

**Concrete impact:**

`static_com` is not a nominal equal-mass baseline in `uncertain` or `perturbed`; it is partly oracle-mass-aware. `support_aware` has the same leak. The controller silently gives every method true-mass-dependent vertical compensation, so the benchmark does not test control under unknown mass. Comparisons between `static_com` and `robust_com` are especially hard to interpret because the former may use true mass while the latter samples a fixed prior (`jengalab/policies.py:231-253`).

**Audit probe:** on the 12 frozen test scenarios, replacing true mass with nominal mass in the static selection path did not change the selected target or direction. That limits the observed impact on this particular test set, but does not remove the information advantage or its effect on other seeds.

**V2 remediation:**

- Remove true mass from policy observations and from the default controller.
- Use nominal mass or an explicit online estimate for lift; report an `oracle_mass` diagnostic separately.
- Re-run all methods under the corrected observation contract; do not mix v1 and corrected results.

**Observation-consistency conclusion:** all policies receive the same raw environment object, but they do not operate under a consistent admissible-information contract. `static_com` and `support_aware` can consume true mass, `robust_com` substitutes a fixed sampled prior, and `random` uses only block IDs plus its RNG. V1 therefore compares algorithms with different effective access to hidden state rather than algorithms under one enforced partially observable interface.

### F-03 — Critical — The policy RNG reveals the physical seed

**Classification:** Actual bug / hidden-state leakage pathway.

**Evidence:**

- `run_episode` creates the policy RNG as `np.random.default_rng(scenario.seed)` (`jengalab/benchmark.py:203`).
- `reset` independently creates `np.random.default_rng(int(seed))` from the same scenario seed (`jengalab/simulation.py:454-456`).
- The same reset RNG generates mass, friction, and perturbation draws in a public fixed order (`jengalab/simulation.py:476-512`).
- Seed ranges are public (`docs/benchmark_spec_v1.md:46`; `configs/benchmark_v1.yaml:11-20`), and the test range is only `20000...` (`scripts/freeze_benchmark.py:58`).

**Concrete impact:**

The policy receives the `Generator` object and can inspect `rng.bit_generator.state`. Because the seed space is tiny and public, it can brute-force candidate seeds until the generator state matches, then replay the reset RNG to reconstruct hidden mass, friction, and perturbation arrays. An audit probe recovered seed `20007` from a policy-style generator by searching `0..30000`.

**V2 remediation:**

- Use domain-separated seeds for physical parameters, perturbation, and policy randomness; never reuse the physical seed for the policy stream.
- Do not expose a generator whose state is derived from a small public seed. Prefer evaluator-side random actions or a policy stream with secret/high-entropy independent seed.
- Add a leakage test that attempts seed recovery and hidden-array reconstruction from every policy-visible object.

### F-04 — High — “Collapse” is a threshold event, not validated physical collapse

**Classification:** Actual metric-validity bug plus claim mismatch.

**Evidence:**

- `_measure` records maximum non-target displacement, maximum non-target height, and maximum tilt (`jengalab/benchmark.py:165-181`).
- The harness labels an episode `collapse` when any non-target displacement exceeds 25 mm, top-envelope height loss exceeds 20 mm, tilt exceeds 45°, or state is non-finite (`jengalab/benchmark.py:245-258`).
- The frozen specification uses the same operational definition (`docs/benchmark_spec_v1.md:29-30`), but the paper/report repeatedly shorten this to “collapse” (`docs/paper_draft.md:142-146`; `docs/formal_test_report.md:47-56`).
- In `results/formal_test_v1.jsonl`, 21/22 `collapse=True` rows have both `tower_height_loss <= 0.002` and `max_tilt_deg <= 5`; all 22 have height loss `<= 0.002`. Representative rows are `results/formal_test_v1.jsonl:6-7`, `:22-23`, `:34-35`, `:42`, and `:46-47`.

**Concrete impact:**

Most reported “collapses” involve at least one non-target block crossing a 25 mm displacement threshold while the tower remains upright with negligible height loss. The gate may still be preventing a useful safety violation, but the evidence does not show prevention of physical tower collapse. This inflates the apparent catastrophe rate and the apparent benefit of the gate.

**V2 remediation:**

- Rename the current event `non_target_threshold_violation` or `safety_violation`.
- Define separate outcomes for local slip/motion, partial structural failure, global tower collapse, target loss, and numerical/harness failure.
- Validate labels against frame/video review and, eventually, physical trials; require temporal persistence or multi-signal criteria for “collapse.”
- Report both the threshold event and validated structural-collapse endpoint.

### F-05 — High — Proportion CIs are degenerate and the reliability rule is arbitrary

**Classification:** Actual statistical bug.

**Evidence:**

- `MIN_INFERENCE_PAIRS = 10` (`jengalab/analysis.py:38`) is used to mark bootstrap intervals and comparisons reliable (`jengalab/analysis.py:242-249`, `:474-525`).
- Success-rate intervals are percentile bootstraps of episode-level binary values (`jengalab/analysis.py:265-293`).
- The formal report presents these intervals without the reliability flags (`docs/formal_test_report.md:15-20`).
- The research hypotheses require Wilson or Clopper–Pearson intervals for proportions (`docs/research_hypotheses.md:30`).
- The analysis guide itself acknowledges degeneration at 0% and 100% (`docs/analysis_guide.md:83-91`), but the implementation still plots and reports them.

**Concrete impact:**

A percentile bootstrap of `0/12` returns `[0, 0]`, and `4/4` returns `[1, 1]`; these are not credible 95% confidence intervals. As an audit check, the exact Clopper–Pearson 95% interval for `0/12` is approximately `[0, 0.265]`, and for `1/12` approximately `[0.002, 0.385]`. Marking `n=12` “reliable” creates false precision and conflicts with the report’s own small-sample caveat.

**V2 remediation:**

- Use Wilson or Clopper–Pearson intervals for single proportions.
- Use pre-specified paired exact/BCa or bootstrap-t intervals for paired effects, with small-sample diagnostics.
- Remove the arbitrary `n >= 10` reliability label; report sample size, interval method, and power explicitly.
- Never display a degenerate all-zero/all-one bootstrap interval as a confirmatory CI.

### F-06 — High — Multiplicity and small-n invalidate confirmatory “significance”

**Classification:** Claim mismatch / statistical-design limitation.

**Evidence:**

- The frozen analysis compares three non-baseline algorithms on success, collapse, and displacement: nine comparisons against `static_com` (`results/formal_test_v1_analysis/summary.json:8-18`, `:392-599`).
- The implementation labels p-values exploratory and unadjusted (`jengalab/analysis.py:519-525`), and the formal report admits no multiplicity correction (`docs/formal_test_report.md:45`).
- Nevertheless, the formal conclusion says the gate “significantly reduced” simulated collapse and non-target motion (`docs/formal_test_report.md:56`).
- The benchmark specification calls for paired bootstrap/permutation and says insufficient samples are exploratory (`docs/benchmark_spec_v1.md:57`), but does not pre-register a multiplicity family.

**Concrete impact:**

The two highlighted gated-method p-values are `0.03125` and `0.015625`. Across the nine reported comparisons, Holm adjustment gives approximately `0.21875` and `0.140625`, respectively; no comparison survives. Even with a narrower two-endpoint family, the collapse result is borderline after adjustment. The data support an exploratory safety–coverage trade-off, not a confirmatory significance claim.

**V2 remediation:**

- Pre-register one primary endpoint and one confirmatory comparison family.
- Apply Holm or another pre-specified correction across that family.
- Label all secondary safety/coverage analyses exploratory.
- Report effect sizes and exact discordant-pair counts alongside adjusted intervals/p-values.

### F-07 — High — Sample-size declarations conflict and the test is underpowered

**Classification:** Actual spec/config inconsistency plus design limitation.

**Evidence:**

- `configs/benchmark_v1.yaml:18-20` declares 120 test scenarios.
- The freeze script hardcodes 12 (`scripts/freeze_benchmark.py:58`), and the formal test used 12 total, four per difficulty (`docs/formal_test_report.md:6`; `results/formal_test_v1.manifest.json:6-7`).
- The specification leaves confirmatory power analysis unchecked (`docs/benchmark_spec_v1.md:89`).
- The analysis treats 10 pairs as sufficient for a nominal signal (`jengalab/analysis.py:38`, `:500-525`).
- Difficulty-specific cells contain only four episodes (`results/formal_test_v1_analysis/summary.json:29-1049`).

**Concrete impact:**

The frozen artifact contains contradictory sample-size promises. Twelve total scenarios cannot support difficulty-specific confirmatory claims, especially when the gated method has `0/4` perturbed successes and `0/4` perturbed collapses. Pooling nominal, uncertain, and perturbed scenarios can also hide the central robustness failure.

**V2 remediation:**

- Make config, spec, freeze script, and analysis plan agree on one sample-size definition.
- Conduct dev-based power analysis using paired scenario-level effects and intra-scenario correlation.
- Pre-register the primary difficulty/tier and report other tiers as secondary or stress tests.
- Increase independent scenario count; repeated deterministic rollouts of the same seed are not additional independent evidence.

### F-08 — High — Formal-test integrity is enforced by convention, not code

**Classification:** Actual benchmark-integrity bug plus design limitation.

**Evidence:**

- `--formal-test` only checks that `--split` is `test` (`scripts/run_benchmark.py:69-82`); it does not verify version `1.0.0`, frozen hashes, output immutability, or prior use.
- `BenchmarkRunner.run` opens the output in append mode (`jengalab/benchmark.py:348-360`), so a formal command can mix or duplicate runs in one JSONL file.
- Test scenarios are deterministically generated from the public seed `20000` (`scripts/freeze_benchmark.py:58-60`; `docs/benchmark_spec_v1.md:46`), so the “commitment” does not hide the test set before freezing.
- The freeze manifest hashes working-tree files while separately recording HEAD (`scripts/freeze_benchmark.py:67-80`), which can pair uncommitted content with a commit ID.

**Concrete impact:**

The current evidence is consistent with one formal run, and all 17 frozen artifact hashes matched at audit time. However, the repository cannot prevent accidental reruns, post-test tuning, or test-seed reuse. “Independent test” is therefore an attestation, not an enforced property.

**V2 remediation:**

- Use immutable run directories and run IDs; refuse append/overwrite for formal evaluations.
- Verify benchmark version and all artifact hashes before running.
- Commit to a secret/high-entropy test seed or sealed manifest before methods are frozen.
- Record per-run artifact hashes, environment, command, and analysis plan in the manifest.

### F-09 — Medium — Fresh-tower single extraction cannot support the broad capability claim

**Classification:** Design limitation; partially acknowledged by v1.

**Evidence:**

- V1 explicitly evaluates one extraction from a fresh 54-block tower (`docs/benchmark_spec_v1.md:4-6`; `docs/paper_draft.md:68-70`).
- The paper acknowledges that cumulative multi-extraction damage and long-term stability are outside scope (`docs/paper_draft.md:160-168`; `docs/model_assumptions.md:37`).
- The research hypotheses include recovery, repeated trials, information gain, and risk-budgeted autonomous experimentation (`docs/research_hypotheses.md:21-30`, `:100-157`).
- V1 has no sequential extraction state, no recovery action, no external dynamic disturbance, and no parameter-update loop (`jengalab/benchmark.py:184-325`).

**Concrete impact:**

V1 can measure one-shot task success and short-window threshold avoidance under sampled static mass/friction/pose uncertainty. It cannot measure cumulative structural damage, adaptation across extractions, recovery after a near-failure, long-horizon safety, or the value of active experimentation. Claims must be narrowed to this one-shot proxy or the task must be extended.

**V2 remediation:**

- Keep v1 only as a calibration/smoke benchmark.
- For the main scientific claim, use a sequential extraction-to-tray or probe–extract–recover episode with explicit damage state and action budget.
- Add dynamic disturbances, observation noise/delay, and recovery outcomes if claiming robustness beyond static parameter mismatch.

### F-10 — Medium — Controller and action-sampling confounds limit attribution

**Classification:** Actual implementation/claim mismatch plus design limitation.

**Evidence:**

- `random` samples target speed, lift, force limit, direction, and block together (`jengalab/policies.py:153-164`), so its gap to COM methods is not a selection-only effect.
- `StaticComPolicy` defaults to speed `0.02`, lift `0.35`, force `3.0` (`jengalab/policies.py:172-184`).
- `RobustComPolicy` is documented as using more conservative settings (`docs/benchmark_spec_v1.md:63`; `docs/paper_draft.md:94-96`) but actually uses the same `0.02 / 0.35 / 3.0` controller (`jengalab/policies.py:252-253`).
- `SupportAwarePolicy` changes selection, direction rule, speed, lift, force, and gate simultaneously (`jengalab/policies.py:270-337`).
- Static and robust policies consume RNG differently, so their random directions are not common random numbers even when the physical scenario is shared (`jengalab/policies.py:206`, `:231-253`).

**Concrete impact:**

Random-versus-COM and support-aware-versus-static differences cannot be attributed to block selection or safety reasoning alone. The robust-versus-static comparison is not a conservative-controller test despite the text, and direction randomness adds variance to an already tiny sample.

**V2 remediation:**

- Use a factorial design: selection policy × controller × gate, with all other factors fixed.
- Give all methods the same action RNG stream or a deterministic direction rule.
- Report matched-controller and matched-selection ablations before claiming mechanism.

### F-11 — Medium — Randomization substreams are coupled

**Classification:** Actual experimental-design bug.

**Evidence:**

- A single reset RNG generates mass, then friction, then pose perturbation (`jengalab/simulation.py:456`, `:476-512`).
- The policy RNG starts from the same seed (`jengalab/benchmark.py:203`).
- The planned v1 ablation promises to randomize mass, friction, and perturbation separately (`docs/benchmark_spec_v1.md:71`).
- The v2 draft already specifies independent domain-separated substreams (`docs/benchmark_spec_extraction_to_tray_v2_draft.md:104-112`).

**Concrete impact:**

The number of RNG draws depends on whether any randomization is enabled, and all physical factors share one stream. Toggling randomization can therefore shift downstream friction/perturbation draws, so an OFAT ablation can inadvertently change other hidden variables. Even when draw counts remain fixed, the factors are not domain-separated. Policy random actions are also coupled to physical randomization through the shared seed.

**V2 remediation:**

- Derive independent `mass`, `friction`, `contact`, `perturbation`, and `policy` substreams from a master seed.
- Keep physical streams fixed across policy replicates; vary only the policy stream.
- Add tests that changing one factor leaves all other factor draws bitwise unchanged.

### F-12 — Medium — The safety gate is reactive stopping, not assured safety or abstention

**Classification:** Design limitation plus claim mismatch.

**Evidence:**

- The harness checks collapse before the gate (`jengalab/benchmark.py:251-265`), so a large one-step jump can be classified as collapse without giving the 15 mm gate a chance to fire.
- The gate monitors only non-target displacement, not height loss, tilt, contact force, or angular velocity (`jengalab/benchmark.py:259-265`).
- After an abort, the harness only clears wrench and settles for 0.5 s; there is no controlled retreat, regrasp, or recovery (`jengalab/benchmark.py:275-291`).
- The paper calls perturbed-scene gate failures “active abstention” (`docs/paper_draft.md:134-146`; `docs/formal_test_report.md:33`), but the raw test shows the target often moved substantially before abort; for perturbed gated runs, mean maximum target clearance is about 43.2 mm and maximum about 75.8 mm (`results/formal_test_v1_analysis/summary.json:900-923`).

**Concrete impact:**

The gate is a reactive threshold stop after extraction has begun. `safety_abort` means “no collapse threshold was crossed during the 0.5 s post-stop window,” not “the action was predicted safe” or “the tower recovered.” Zero collapse can be obtained by stopping almost immediately, so safety must always be paired with coverage and partial-progress metrics.

**V2 remediation:**

- Separate a pre-action risk filter from an independent hard safety monitor.
- Add controlled retreat/recovery and record stop latency, target progress, and post-abort stability.
- Report constrained success, abort rate, timeout/stuck rate, and risk-adjusted completion together.
- Use “mid-extraction safety stop,” not “abstention,” unless no extraction force was applied.

### F-13 — Medium — Metric populations are not fully comparable across policies

**Classification:** Actual metric-comparability limitation.

**Evidence:**

- `_measure` excludes the selected target from all non-target metrics (`jengalab/benchmark.py:165-181`).
- Policies select different targets; for example, frozen-test targets differ between static and robust COM in `results/formal_test_v1.jsonl:1-4` and `:37-40`.
- Height loss is `initial max(non-target z) - current max(non-target z)` (`jengalab/benchmark.py:218-220`, `:245-246`), so it measures top-envelope change, not layer-wise structural height loss.
- The target exclusion also changes the initial height reference when the target is the top block.

**Concrete impact:**

A displacement mean over 53 blocks is not the same statistic when different policies remove different blocks. This is acceptable for task-level collapse risk, but not for clean secondary-endpoint comparison. The top-envelope height metric can miss local lower-layer failure.

**V2 remediation:**

- Report all-block and target-masked metrics with explicit definitions.
- For secondary displacement comparisons, match on target block/direction or report target-stratified effects.
- Add layer-wise height loss, fallen/slipped block counts, and local support/damage measures.

### F-14 — Medium — Failure classification conflates distinct phenomena

**Classification:** Actual classification bug.

**Evidence:**

- Non-finite state is labelled `collapse` (`jengalab/benchmark.py:247-250`, `:282-284`), although it may be a numerical/harness failure.
- `timeout` covers both no-progress/stuck and merely slow extraction (`jengalab/benchmark.py:227`, `:233-273`).
- The allowed reasons do not distinguish local slip, partial collapse, global collapse, target loss, invalid scenario, or controller violation (`docs/benchmark_spec_v1.md:30`; `jengalab/benchmark.py:315-324`).
- The literature review itself recommends separating `stuck`, `slip`, partial/global collapse, perception error, and planner timeout (`docs/literature.md:232`).

**Concrete impact:**

Safety rates, controller quality, and simulator reliability cannot be diagnosed separately. A non-finite blow-up should not be counted as a physical tower collapse, and a stuck block should not be treated as the same failure mode as a slow but viable extraction.

**V2 remediation:**

- Use a typed termination taxonomy with independent `physical_failure`, `safety_violation`, `task_failure`, and `harness_error` fields.
- Add progress-based stuck detection and target-loss/slip labels.
- Define harness-error rerun rules that apply identically to all methods.

### F-15 — Medium — Documentation contains stale and contradictory claims

**Classification:** Claim mismatch / documentation bug.

**Evidence:**

- `docs/paper_draft.md:23` says all experiments use development data and the independent test has not been used, but the abstract and §8.5 report frozen test results (`docs/paper_draft.md:7`, `:140-146`).
- The Chinese summary still lists formal independent testing as unresolved (`docs/paper_draft.md:212`) after the formal report says it is complete (`docs/formal_test_report.md:1-11`).
- The paper says robust COM uses conservative speed/lift/force (`docs/paper_draft.md:96`), while code uses the same controller as static COM (`jengalab/policies.py:252-253`).
- The title/contribution emphasize a support-aware baseline (`docs/paper_draft.md:1`, `:17-21`), but the frozen test excludes `support_aware` (`results/formal_test_v1.manifest.json:14-19`).
- The formal report uses confirmatory “significantly” language despite unadjusted exploratory statistics (`docs/formal_test_report.md:45`, `:56`).

**Concrete impact:**

Readers cannot reliably tell what was pre-test development, what was formally tested, which method is the contribution, or which controller settings were actually compared. This undermines reproducibility and claim traceability even where the underlying data are intact.

**V2 remediation:**

- Maintain a claim-to-evidence table with method version, split, run ID, metric, and analysis status.
- Generate result sections from manifests where possible.
- Add a documentation consistency check for stale “test not run” and “unresolved” statements.

### F-16 — Medium — Novelty is narrower than the Jenga/GBDM framing suggests

**Classification:** Novelty limitation / claim mismatch.

**Evidence:**

- The paper claims a support-aware baseline combining local support, tilt, clearance, and early gating (`docs/paper_draft.md:17-21`, `:98-102`).
- The implemented support-aware policy is a weighted geometric/heuristic score over COM margin, same-layer neighbors, above-count, layer, local tilt, and endpoint clearance (`jengalab/policies.py:289-337`). It is not a learned contact graph, force-chain analysis, uncertainty rollout, or safety certificate.
- Prior work already covers physics-based Jenga selection/planning, multisensory contact inference, and real-robot extraction (`docs/literature.md:19-35`).
- GBDM directly combines contact-graph features, learned full-tower dynamics, and sampled MPC for simulated 54-block Jenga, including constraints on arm and other-block displacement (`docs/literature.md:37-41`; Puthuveetil et al., arXiv:2505.09377).
- The stated H2 mechanism requires contact-graph features plus uncertainty-aware short-horizon rollout (`docs/research_hypotheses.md:71-98`), which v1 does not implement.
- The phase-2 notes correctly warn that “using a contact graph” itself is not the project innovation (`docs/phase2/preregistration_v2.md:13-16`).

**Concrete impact:**

The defensible v1 contribution is a reproducible CPU MuJoCo pilot, explicit one-shot threshold/gate semantics, and an empirical failure analysis. The support-aware heuristic is incremental and overlaps with prior Jenga/GBDM ideas. V1 does not establish a new general safety capability or test H2–H4 as formulated.

**V2 remediation:**

- Frame novelty around **leakage-free, risk-constrained active contact identification under irreversible failure**, not around “support-aware Jenga” alone.
- Benchmark against direct no-probe, random-probe, grid-probe, and oracle diagnostics under identical observations and budgets.
- Deep-review GBDM's observation privileges and safety constraints before claiming differentiation.
- Keep benchmark engineering and algorithmic novelty as separate contributions.

### F-17 — Medium — Controller force-limit semantics are incorrect

**Classification:** Actual controller bug.

**Evidence:**

- Horizontal force is clipped to `[-max_force, max_force]` (`jengalab/benchmark.py:233-238`).
- Vertical lift is added after that clip (`jengalab/benchmark.py:239`), so total wrench magnitude can exceed `max_force`.
- Gravity is hardcoded as `9.81` rather than read from `env.physics.gravity_mps2` (`jengalab/benchmark.py:239`), despite configurable gravity (`jengalab/simulation.py:60-66`).
- `ExtractionCommand` has no validation of direction, speed, lift, force, or abort threshold (`jengalab/policies.py:13-22`), and the harness does not validate arbitrary policy commands before use.

**Concrete impact:**

`max_force` is not a true force-safety limit, invalidating force-budget interpretations and creating a hazard for future policies that submit malformed actions. The default benchmark gravity masks the hardcoded-gravity issue, but the controller is not configuration-correct.

**V2 remediation:**

- Validate every action at the harness boundary.
- Clip the final 3D force or wrench norm, including lift, to the declared limit.
- Use configured gravity and document whether torque is limited.
- Add boundary tests for total force, invalid actions, and non-default gravity.

### F-18 — Medium — Physics and settling assumptions limit robustness claims

**Classification:** Design limitation; mostly acknowledged.

**Evidence:**

- Mass, friction, and contact values are provisional (`configs/physics_default.yaml:1-18`; `docs/model_assumptions.md:3-18`).
- Benchmark scenarios randomize mass, friction, and pose only (`scripts/run_benchmark.py:32-50`); contact compliance, table friction, sensor noise, delay, and external disturbances are not randomized.
- Settling is a fixed 1.0 s (`jengalab/benchmark.py:200-202`), with no velocity-based convergence or initial-validity check.
- Pose perturbation has no penetration/rejection step (`jengalab/simulation.py:496-515`).
- Timestep/solver validation checks finite states, not outcome convergence (`scripts/validate_physics.py:174-211`; `docs/model_assumptions.md:22-24`).

**Concrete impact:**

Results are conditional on one uncalibrated MuJoCo contact model and may be sensitive to slow slip, initial penetration, or residual settling motion. “Robustness” currently means robustness to three static randomization profiles in this model, not robustness to real wood, grippers, sensing, or dynamic environments.

**V2 remediation:**

- Calibrate or systematically vary mass, friction, contact stiffness/damping, table friction, geometry, and solver settings.
- Use convergence-based settling and reject/log invalid initial states.
- Add outcome-level timestep/solver sensitivity on representative dev scenarios.
- Keep all real-world claims explicitly out of scope until physical validation.

## 5. What v1 does establish

To avoid over-correction, the audit found several sound properties:

- **Scenario pairing is implemented correctly for v1.** Each algorithm receives a fresh environment for the same `scenario_id`/`seed` (`jengalab/benchmark.py:349-359`), and the frozen file has 48 rows, 12 unique scenario/seed pairs, four algorithms, and no duplicate triples.
- **The frozen artifacts are internally hash-consistent at audit time.** All 17 hashes in `docs/benchmark_freeze_v1.json:15-33` matched the current files.
- **The static-versus-gated comparison is controller-matched.** `GatedStaticComPolicy` inherits the same selection and controller defaults and changes only the 15 mm abort threshold (`jengalab/policies.py:256-267`).
- **Failures are retained.** The runner appends every episode result, including aborts and collapses (`jengalab/benchmark.py:348-362`), and analysis reconciles failure reasons (`jengalab/analysis.py:316-348`).
- **The report is mostly cautious about simulation-only scope.** Limitations explicitly disclaim real-world safety and cumulative damage (`docs/paper_draft.md:160-168`; `docs/formal_test_report.md:60`).

These strengths make v1 a useful baseline for redesign, but they do not offset the leakage and construct-validity problems.

## 6. Audit checks performed

All checks were read-only or in-memory; no repository files other than this report were written.

1. Traced policy inputs from `Policy.choose` through `run_episode`, `JengaEnvironment`, controller, metrics, and analysis.
2. Verified all 17 frozen artifact SHA-256 values; **17/17 matched**.
3. Parsed `results/formal_test_v1.jsonl`; **48 episodes, 12 paired scenarios, 4 algorithms, 0 duplicate `(scenario_id, seed, algorithm)` rows**.
4. Recomputed collapse construct statistics: **21/22** collapse rows had height loss `<= 2 mm` and tilt `<= 5°`; **22/22** had height loss `<= 2 mm`.
5. Recovered a policy RNG seed by brute force: seed **20007** was identified from `rng.bit_generator.state` over `0..30000`.
6. Compared static-COM selection using true versus nominal mass on the 12 test scenarios: **0 target changes and 0 direction changes**, while confirming the code path still consumes true mass.
7. Computed exact Clopper–Pearson examples for degenerate proportion intervals and Holm-adjusted p-values for the nine reported comparisons.

## 7. V2 acceptance gates

Before v2 is frozen, all of the following should be mandatory:

1. **Leakage gate:** policy-visible objects contain no true mass, friction, contact parameters, seed state, scenario manifest, `env`, `model`, or `data`; negative tests demonstrate this.
2. **RNG gate:** physical, perturbation, and policy streams are domain-separated; seed recovery from policy-visible state is infeasible.
3. **Metric gate:** “collapse,” “safety violation,” “task failure,” and “harness error” are distinct and validated.
4. **Controller gate:** all methods share a validated controller and action space; force limits apply to the final wrench; no hidden true-mass compensation.
5. **Statistical gate:** sample size comes from dev power analysis; primary family and multiplicity rule are pre-registered; proportion CIs are non-degenerate exact/Wilson intervals.
6. **Test-integrity gate:** immutable formal run, verified hashes, sealed test commitment, and no append/rerun path.
7. **Claim gate:** every paper claim maps to a frozen run, split, method version, metric definition, and confirmatory/exploratory status.

## 8. Claim-safe replacement wording for v1

> On 12 paired MuJoCo fresh-tower scenarios, a reactive 15 mm non-target displacement gate reduced the frequency of the benchmark's operational collapse-threshold event from 6/12 to 0/12 relative to static COM, while reducing successful extraction from 6/12 to 5/12. Seven gated episodes ended in mid-extraction safety stops. These are exploratory simulation results under provisional physical parameters and a threshold-based collapse proxy; they do not establish general safety, cumulative robustness, or real-world transfer.

## 9. External reference used for novelty comparison

- Puthuveetil, K. P., Zhang, X., Yokoyama, K., and Narita, T. (2025). *Strategic Jenga Play via Graph Based Dynamics Modeling*. arXiv:2505.09377. https://arxiv.org/abs/2505.09377
