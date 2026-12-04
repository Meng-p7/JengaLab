# Phase 3 adversarial theory and experiment review

**Review date:** 2026-12-05
**Scope:** `docs/phase3/{preregistration,technical_note,results_report,paper_draft}.md`, `jengalab/phase3/inference.py`, `scripts/phase3_*.py`, Phase-3 raw results and analysis tables, plus the Phase-2 code needed to interpret contact observations and extraction pairing.
**Method:** static review plus read-only numerical replays. No git commands were run. No code or other documentation was modified.

## Executive verdict

The central algebraic observation survives adversarial review: MuJoCo's `max` and `min` friction-mixing maps are non-injective, and a saturated sliding force ratio is a mixed-contact quantity rather than a direct observation of either body's friction. The fresh Jenga data also support the narrower statement that, when at least one incident contact saturates, the aggregate maximum equals the maximum mixed friction over the **actual incident contacts**.

The current Phase-3 manuscript is nevertheless **not ready to support its strongest claims as written**:

1. The implementation called a "censored posterior" is a symmetric Gaussian likelihood over a selected, partly unsaturated snapshot. It is not censored, and it fails catastrophically on valid low-ratio sticking contacts.
2. The reported historical `MAE=0.0028` audit uses an incomplete static neighborhood. A read-only replay against actual contacts gives machine-zero error for all 48 probes. The qualitative claim is strengthened, but the reported analysis is wrong.
3. The reported `max` risk-accuracy gain from 58.3% to 75.0% is entirely an all-negative-classifier artifact: the posterior predicts zero high-risk cases and misses all six.
4. The extraction comparison changes the post-reset tower state and usually the selected action. It supports an effect of the **bundled simulator intervention**, not an isolated extraction-contact mechanism.
5. Coverage improves mainly because intervals become 2.3–3.2 times wider. The evidence is descriptive improvement over a deliberately misspecified direct model, not demonstrated calibrated inference.

None of these findings refutes the non-injectivity theorem. They do refute or materially qualify the empirical calibration, decision, historical-audit, and mechanistic claims built on top of it.

## Claim-by-claim disposition

| Claim | Disposition | Reason |
|---|---|---|
| Contact force ratio identifies mixed rather than individual friction | **Qualified survive** | True for saturated sliding. False as a universal statement: sticking ratios can be below either friction, and the mixed value can equal the target's friction. |
| `max` mixing causes partial non-identifiability | **Survive mathematically** | `max(a,b)` is non-injective. In a network, noiseless saturated contacts generally identify a feasible upper bound, not a unique target value. |
| Aggregate probe measures neighborhood maximum | **Survive under explicit conditions** | Requires saturated sliding and the actual incident-contact graph. The frozen `0.0028` number is an artifact of the wrong graph. |
| Correct censored posterior improves calibration | **Refuted as implemented** | No censoring is implemented; selected sticking observations are treated as symmetric Gaussian errors. Coverage gains are confounded with interval inflation and are not supported after a 12-test Holm family. |
| Friction mixing changes task outcomes | **Broad claim survives; mechanism claim confounded** | Raw outcomes differ strongly, but reset settling and action selection differ across rules in most paired seeds. |

## Severity-ranked findings

### P0-1 — The "censored posterior" is not censored and yields invalid upper bounds

**Evidence.**

- `jengalab/phase3/inference.py:71-85` deduplicates contacts and applies
  `exp(-0.5*((ratio-expected)/sigma)^2)` independently for each neighbor. There is no stick/slip state, inequality likelihood, selection likelihood, or censoring mechanism.
- `scripts/phase3_jenga_mixing.py:77-80` saves only the contact list at the timestep with the largest aggregate ratio. Other contacts at that timestep may still be sticking.
- In the confirmation data, after taking the maximum over contact patches for each neighbor, 17/67 `max`, 19/71 `geometric`, and 21/70 `min` observations lie strictly below the theoretical mixed value; none lies above it. These are under-saturated force-demand observations (or solver transients), not zero-mean Gaussian errors.
- Concrete failure: `results/phase3_jenga_mixing_confirmation.jsonl:12` (`max`, seed 36012) has target friction `0.5961`, but several low-neighbor contact ratios are `0.319–0.400` while the high neighbor saturates at `0.7402`. The posterior collapses to mean `0.3089`, 95% interval `[0.070, 0.430]`, and log score `-23.45` (`results/phase3_inference_confirmation_analysis/posterior_rows.csv:47`).
- Concrete failure: `results/phase3_jenga_mixing_confirmation.jsonl:22` (`max`, seed 36022) has target friction `0.5675`, low-neighbor ratios near `0.11–0.14`, and a saturated high-neighbor ratio `0.8456`. The posterior mean is `0.1248`, interval `[0.050, 0.205]`, log score `-34.54` (`posterior_rows.csv:87`).

**Why this is fatal to the calibration claim.**

Coulomb friction supplies an inequality during stick, `||f_t|| <= mu_eff f_n`, and equality only during developed sliding. A low sticking ratio is not evidence that `mu_eff` is low. The implemented Gaussian does exactly that: it treats `r=0.12` as evidence against `mu_eff=0.57`. This creates contradictory pseudo-observations and catastrophic posteriors that aggregate MAE/coverage conceal.

It also invalidates the proposed Phase-4 bound in `docs/phase4/preregistration_draft.md:11-20`. The assertion `mu_target <= min_c r_c` is false for unsaturated contacts. Seed 36012 is a direct counterexample: `min_c r_c ~= 0.319 < mu_target = 0.596`. Only contacts known to be saturated support that bound.

**Required follow-up.**

1. Record full contact trajectories, tangential slip velocity, normal/tangential force components, and a saturation indicator.
2. Use a stick/slip mixture likelihood: sliding observations may be Gaussian/delta around `mix`; sticking observations require a force-balance model or, at minimum, a one-sided constraint `mix >= r`.
3. Store the per-neighbor maximum over the whole probe, not only the global-maximum snapshot. In a read-only replay of `max` seed 36002, every per-neighbor temporal maximum reached its theoretical mixed value exactly, while the saved snapshot contained large negative residuals.
4. Add regression tests asserting that low sticking ratios cannot drive a saturated-contact upper bound below a known target.

### P0-2 — The headline risk-classification improvement is an all-negative artifact

**Evidence.**

`scripts/phase3_analyze_inference.py:69-70` defines "high risk" as `true_target_friction > 0.62` and predicts high risk when the posterior mean exceeds the same threshold. This is friction thresholding, not a validated task-risk label.

For `max` on the 24-seed confirmation set:

| Method | True high | Predicted high | TP | FN | FP | Accuracy | Balanced accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|
| `aggregate_direct` | 6 | 16 | 6 | 0 | 10 | 58.3% | 72.2% |
| `pairwise_max` | 6 | 0 | 0 | 6 | 0 | 75.0% | 50.0% |

The reported gain is produced by predicting "low" for every case. The apparent decision improvement is actually a complete loss of sensitivity. Similar degeneracy occurs for `pairwise_geometric`: one positive prediction, zero true positives, accuracy 70.8%.

**Why this matters.**

The paper's careful phrase "not statistically conclusive" does not neutralize the misleading 58.3% to 75.0% headline. Balanced accuracy, precision/recall, Brier score, PR-AUC, and actual extraction utility all tell a different story. Moreover, no experiment establishes that friction above 0.62 is the relevant safety boundary.

**Required follow-up.**

- Replace threshold accuracy with balanced accuracy, sensitivity, specificity, Brier score, calibration intercept/slope, and decision-curve utility.
- Define risk labels from observed safety/collapse outcomes or a pre-registered structural-risk model, not an arbitrary friction cutoff.
- For partial identification, evaluate one-sided abstention rules directly instead of thresholding a non-identified posterior mean.

### P0-3 — The frozen historical neighborhood audit uses the wrong contact graph

**Evidence.**

- `results/phase3_effective_friction_audit.jsonl:36` records `test-high-017-r0`, action 1, target 51, observed ratio `0.807260`, but `max_effective_mu=0.716286`; its neighbor list is only `[48,49,50]`.
- A read-only replay shows the maximizing contact is target 51 with same-layer neighbor 52, whose friction is `0.807260`. The observed ratio equals `max(mu_51, mu_52)` to machine precision.
- Across all 48 frozen probes, 23 had an actual incident neighbor outside the audit's static `[48,49,50]` list. In most cases this did not change the maximum; in `test-high-017-r0` it did.
- Two other audit discrepancies come from including high-friction static neighbors that were not incident during the probe: `test-mid-004-r0` and `test-high-005-r0`.
- Recomputing the theoretical maximum from the **actual incident contacts over the full probe** gives, for all 48 probes, MAE `7.98e-17`, maximum absolute error `1.11e-16`, and exact agreement in 48/48 cases.

**Why this is fatal to the reported number, not to the hypothesis.**

The manuscript's `MAE=0.0028`, correlation `0.9968`, and "neighborhood maximum" reconstruction are artifacts of an incomplete static graph. The corrected result is stronger: the aggregate ratio equals the actual-contact mixed maximum to machine precision in this frozen sample. But the current numerical claim and its provenance must be withdrawn or corrected.

The generator for this audit is not present among `scripts/phase3_*.py`, so the frozen JSONL alone does not expose the graph construction.

**Required follow-up.**

- Regenerate the audit from `env.observe().contacts` at every timestep, using the union of actual incident neighbors and the true per-geom frictions.
- Commit the generator and include contact IDs, per-contact expected values, saturation status, and timestep in the output.
- Report the corrected machine-zero result with the exact assumptions under which it holds.

### P0-4 — Extraction rules are not compared from a common state or action

**Evidence.**

- `scripts/phase3_mixing_extraction_effect.py:35-45` sets `fricmix` and then calls `run_phase2_episode`.
- `jengalab/phase2/benchmark.py:136` calls `env.reset`.
- `jengalab/phase2/environment.py:154-214` performs a 0.5 s settle inside `reset`; that settle depends on `fricmix`.
- The no-probe policy then chooses a block and direction from the resulting observation (`jengalab/phase2/policies.py:124-135`).
- The Phase-3 extraction output omits the selected action and target friction (`scripts/phase3_mixing_extraction_effect.py:46-59`).

A read-only replay of reset plus policy selection for all 24 confirmation seeds found:

- only 7/24 seeds select the same block and direction under all three rules;
- `max` vs `min` differ in block or direction in 16/24 seeds;
- `max` vs `geometric` differ in 15/24 seeds;
- all 54 block positions differ after reset for every seed and every rule pair;
- the largest max-vs-min post-reset displacement difference is `5.95 mm`.

**Interpretation.**

The McNemar pairing is valid for the total intervention "change `fricmix` before reset and let the policy react." It is not a controlled test of extraction friction from identical initial conditions. Different targets, directions, and settled contact states are post-treatment mediators and confounders for the claimed contact mechanism.

**Required follow-up.**

- Create one canonical settled state per seed, restore identical `qpos`, `qvel`, contact state, and hidden frictions for each rule, then apply the same fixed target/direction/controller.
- Run a second, separate policy-level experiment if the intended estimand includes rule-dependent settling and action selection.
- Log actions, target IDs, target/neighbor frictions, initial-state hashes, and contact-force traces.

### P1-5 — Coverage improvement is mostly interval inflation, and inferential significance is overstated

**Evidence.**

Mean 95% interval widths on the confirmation set:

| Rule | Direct width | Correct-rule pairwise width | Ratio |
|---|---:|---:|---:|
| `max` | 0.1956 | 0.4575 | 2.34x |
| `geometric` | 0.1963 | 0.6192 | 3.16x |
| `min` | 0.1960 | 0.4925 | 2.51x |

The prior-only interval `[0.05,1.0]` covers 24/24 targets in every rule. Pairwise coverage is 21/24 for `max` and 24/24 for `geometric`/`min`; 100% coverage is overcoverage, not proof of calibration.

The paired coverage p-values are unadjusted: `max p=0.00635`, `geometric p=0.00781` (`results/phase3_paired_inference_results.jsonl:2,6`). If all 12 reported inference tests are treated as one confirmatory family, Holm-adjusted p-values are `0.0762` and `0.0859`. No confirmatory family was specified in the preregistration.

Log-score differences are also weak: paired p-values are `0.0858` (`max`), `0.8949` (`geometric`), and `0.9535` (`min`). The statement that the correct likelihood "improves calibration" is therefore broader than the evidence.

**Required follow-up.**

- Compare against prior-only, inflated-sigma direct, temporal-max direct, and correctly censored models.
- Report interval width, empirical coverage with binomial intervals, PIT histograms, calibration slope/intercept, and proper continuous log score.
- Pre-register the confirmatory family and use interval estimates rather than only binary coverage tests.

### P1-6 — The universal force-ratio claim omits stick/slip state and MuJoCo's friction-cone geometry

**Evidence.**

- The theory states `r ≈ mu_eff` during sliding (`docs/phase3/technical_note.md:11`; `docs/phase3/paper_draft.md:27`), but the abstract and conclusion often drop the sliding condition.
- The fresh data themselves contain many under-saturated contact ratios (P0-1).
- `jengalab/phase2/environment.py:251-255` uses the Euclidean norm of both tangential force components. MuJoCo 4.1.0 uses a pyramidal friction cone for `condim=3`; a two-component norm is not generally bounded by the scalar sliding coefficient in the same way as a one-component or circular-cone ratio.
- The controlled two-block experiment applies force along an aligned single direction and records the peak over the ramp (`scripts/phase3_two_block_mixing.py:85-105`). It therefore verifies the software's saturated one-dimensional limit, not general 3D contact observability.
- The three seeds per factorial cell produce effectively identical results. There are 27 distinct parameter combinations, not 81 independent noisy experimental conditions.

**Required follow-up.**

- Rotate the sliding direction through 0°, 45°, and 90° in a two-contact geometry and compare each tangential component, their norm, and the maximum component with `mu_eff`.
- Separate stick, incipient slip, and developed slide using tangential velocity and force saturation.
- Vary timestep, solver, `solref`, `solimp`, mass, contact orientation, and sensor noise while holding the mixing rule fixed.

### P1-7 — Multiplicity and endpoint reporting do not match the preregistration

**Evidence.**

`docs/phase3/preregistration.md:34` lists four extraction endpoints: success, safety violation, structural collapse, and target loss. The paper reports Holm correction across nine contrasts (`docs/phase3/paper_draft.md:45`), silently dropping the three all-zero structural-collapse tests.

Including all 12 pre-registered rule-by-endpoint tests changes the Holm-adjusted values to:

- `max-min` success: `p_adj=0.0460` (reported `0.0334`);
- `max-min` safety: `p_adj=0.00330` (reported `0.00247`).

The substantive max-vs-min conclusion survives, but narrowly for success, and the reported family is not the pre-registered family.

**Required follow-up.**

- State whether all-zero endpoints remain in the multiplicity family and why.
- Pre-register primary versus secondary endpoints and the exact Holm/Bonferroni family before the next confirmation run.

### P1-8 — The paper has not shown that mixing explains the Phase-2 decision failure

**Evidence.**

The Phase-3 inference experiment evaluates target-friction estimates, not the full Phase-2 policy. The Phase-2 posterior also uses time/displacement features and transfers information from probed blocks to different extraction blocks (`jengalab/phase2/policies.py:138-178`). No experiment replaces the Phase-2 measurement model with the Phase-3 posterior and measures utility.

The claim that partial non-identifiability "partially explains" the earlier decision failure (`docs/phase3/paper_draft.md:81`) is therefore a plausible mechanism, not an experimentally isolated explanation.

**Required follow-up.**

- Run the same frozen Phase-2 scenarios with direct, contact-resolved censored, and oracle measurement models while holding policy and decision rule fixed.
- Include a same-block probe/retreat/extract condition to separate measurement error from cross-block transfer error.

### P1-9 — Several central artifacts are not reproducible from committed code

**Evidence.**

The freeze manifest includes these result files but no generator scripts:

- `results/phase3_effective_friction_audit.jsonl`;
- `results/phase3_posterior_target_audit.jsonl`;
- `results/phase3_ratio_vs_posterior_audit.jsonl`;
- `results/phase3_paired_inference_results.jsonl`;
- `results/phase3_mixing_extraction_paired.jsonl`.

`docs/phase3/README.md:28-38` reproduces raw runs and the inference summary, but not the paired statistics or audits. The extraction raw file also omits actions and hidden-friction hashes.

**Required follow-up.**

- Commit deterministic generators for every frozen derivative.
- Add a single `reproduce_phase3_analysis.py` entry point that rebuilds all tables from raw JSONL and verifies hashes.
- Include enough raw state to audit pairing and contact-graph construction without hidden side information.

### P2-10 — Additional technical limitations

1. **Log score is not a continuous proper log score.** `jengalab/phase3/inference.py:37-46` interpolates posterior probability masses and takes their log. A continuous density requires dividing grid masses by grid spacing; a discrete log score requires the mass at the nearest grid point. The missing constant does not change paired rankings on the same grid, but absolute values are not valid continuous log scores.
2. **Prior/support mismatch.** Inference uses uniform `[0.05,1.0]` (`scripts/phase3_analyze_inference.py:27-28`), while generation uses clipped Gaussian frictions on `[0.05,1.2]` (`scripts/phase3_jenga_mixing.py:39`). Current targets happen to lie below 1.0, so the mismatch is hidden.
3. **Silent numerical fallback.** `_normalize` returns a uniform distribution when all weights vanish (`jengalab/phase3/inference.py:30-34`), concealing model failure instead of reporting it.
4. **Simulation convention is not physical contact mechanics.** MuJoCo's `max/geometric/min` mixing is a simulator convention. Real interface friction is not generally the max, geometric mean, or min of two body-material coefficients. The result is a benchmark-measurement warning, not a validated law of physical friction.
5. **Universal wording is too strong.** In the fresh `max` sample the aggregate equals the target exactly in 7/24 cases; under `min` it does so in 17/24. The correct statement is "not a direct observation of individual friction," not "never identifies individual friction."

## Mathematical corrections that should appear in the revised theory

1. **Friction is an inequality in stick and an equality in developed slide.** Write `r_c <= mix(mu_t,mu_n)` in stick and `r_c = mix(mu_t,mu_n) + epsilon` in slide, with the simulator's cone geometry stated explicitly.
2. **The max-network feasible set is not a point.** For noiseless saturated observations `r_j=max(mu_t,mu_nj)`, any `mu_t <= min_j r_j` can be made feasible by choosing each unknown neighbor appropriately, subject to its support. The data identify an upper bound and prior-dependent posterior, not a unique material friction.
3. **Aggregation is conditional on saturation.** `max_c r_c = max_c mix(mu_t,mu_nc)` holds when the contact attaining the maximum mixed value reaches developed slide. Otherwise the aggregate is the maximum attained tangential demand and can be below the latent neighborhood maximum.
4. **A posterior upper bound is not automatically a frequentist safety bound.** The Phase-4 rule needs either verified saturated contacts plus a high-probability noise bound, or a calibrated model with demonstrated one-sided coverage.
5. **Contact patches are not independent trials.** Multiple contact points for the same geom pair share the same two friction coefficients and must be reduced to a pair-level statistic before likelihood evaluation.

## Prioritized follow-up program

### Experiment A — Measurement validity and contact state

- Full force/velocity trajectories for two-block and Jenga probes.
- Explicit stick, incipient-slip, and developed-slide labels.
- Per-neighbor temporal maxima and per-pair aggregation.
- Rotated 3D sliding directions to expose pyramidal-cone effects.
- Sensor-noise and solver-sensitivity sweeps.

**Success criterion:** a pre-registered observation model whose one-sided bounds hold out of sample and whose sliding residuals match the stated noise model.

### Experiment B — Inference ablations and proper scoring

Compare: prior-only, aggregate-direct with inflated sigma, temporal-max direct, current Gaussian pairwise, one-sided stick/slip pairwise, and an oracle-neighbor diagnostic. Evaluate MAE, bias, interval width, coverage with binomial intervals, PIT, calibration slope, proper log score, and upper/lower bound violation rates.

**Success criterion:** improvement over prior-only and width-matched baselines, not merely over an intentionally overconfident direct model.

### Experiment C — Historical audit regeneration

Rebuild all 48 frozen probes from actual incident contacts and publish the generator. The current read-only result predicts machine-zero error; this should be independently reproduced before any manuscript revision.

### Experiment D — Common-state extraction factorial

For each seed, restore one canonical state and hidden-friction vector, then cross `fricmix` with a fixed action. Separately run the policy-level intervention if desired. Record actions, target/neighbor friction, contact forces, and initial-state hashes.

**Success criterion:** the rule effect persists under common state/action, or the manuscript explicitly limits the claim to the bundled policy-level intervention.

### Experiment E — Decision relevance

Evaluate upper-bound abstention on actual safety/collapse outcomes with asymmetric costs. Report sensitivity, specificity, abstention rate, coverage of the one-sided bound, and risk-adjusted utility. Do not use friction threshold accuracy as a proxy for task risk.

## Recommended claim language

- Replace "contact force ratio identifies mixed friction" with: **"At developed sliding, the contact force ratio equals the simulator's mixed sliding friction to solver tolerance; during stick it is only a lower-valued force-demand observable."**
- Replace "the aggregate probe measures the neighborhood maximum" with: **"When the maximum-friction incident contact reaches developed slide, the aggregate maximum equals the maximum mixed friction over actual incident contacts."**
- Replace "the correct censored posterior improves calibration" with: **"A wider pairwise Gaussian posterior improves empirical coverage relative to a misspecified direct Gaussian model, but does not establish calibrated inference and is not a censored likelihood."**
- Replace "risk classification improves" with: **"Threshold accuracy changes, but the max-rule pairwise model predicts no high-friction cases and has 50% balanced accuracy."**
- Retain "friction mixing changes task outcomes" only with the scope **"under the full reset-and-policy intervention"** until the common-state experiment is run.

## Read-only validation log

- Two-block raw results: 81 rows; maximum peak-ratio error `1.11e-15` for `geometric`, zero for `max`/`min`; no missing slip events.
- Fresh confirmation aggregate ratios versus theoretical actual-contact mixed maxima: MAE at machine precision for all three rules; max-rule target MAE `0.130996`, correlation `0.3312`.
- Historical frozen audit replay: actual-contact theoretical maximum matches all 48 observed aggregates with MAE `7.98e-17`; the frozen static-neighborhood audit omits neighbor 52 in 23/48 probes.
- Confirmation posterior summaries: interval widths and coverage reported in P1-5; max-rule pairwise risk predictions are 0/24 positive.
- Extraction reset/policy replay over seeds 38001–38024: action/state disagreement statistics reported in P0-4.
- No tests or scripts were modified; no git commands were run.
