# Phase-3 novelty and prior-art review

Date: 2026-12-05
Scope: MuJoCo/ODE friction semantics, contact-parameter identifiability, tactile/force-based friction estimation, multi-contact identification, partial identifiability, and simulation-benchmark validity.
Companion bibliography: `docs/phase4/references_phase4.bib`.

## 1. Executive judgment

1. **The core simulator formulas are not new.** MuJoCo 4.1.0 documents `max`, `geometric`, and `min` friction mixing, and Gazebo Classic documents that its ODE backend combines two colliding surfaces by selecting the smaller `mu` and `mu2` [@mujoco410docs; @gazebo_classic_friction]. The non-injectivity of these maps is elementary mathematics. A paper must not present either point as a discovery.
2. **The strongest Phase-3 result is empirical and benchmark-specific:** in the implemented Jenga probe, an aggregate maximum contact-force ratio under MuJoCo `max` is almost exactly the neighborhood maximum effective friction, not the target block's per-geom friction. The same nominal friction vectors produce materially different extraction outcomes under different mixing rules. That is a useful measurement-validity warning, but it is narrower than a general theory of friction identification.
3. **“Partial identifiability” is an established concept, not a new contribution by itself.** Fazeli, Tedrake, and Rodriguez had already analyzed identifiability in planar frictional contact, including coupling between inertial parameters and contact forces [@fazeli2017identifiability; @fazeli2017parameter]. Profile-likelihood and structural/practical identifiability methods also predate this project [@raue2009structural; @wieland2021identifiability].
4. **Force-ratio friction estimation and multi-contact parameter identification are mature prior areas.** Tactile friction estimation, incipient-slip detection, and active in-hand friction inference are reviewed and demonstrated in [@chen2018tactile; @sundaralingam2021inhand]. Multi-point contact identification, including geometric uncertainty and observability, is demonstrated in [@verscheure2009multipoint; @verscheure2009contact].
5. **Current package assessment:** as written, Phase 3 is better viewed as a reproducible simulation audit or short workshop note than as a standalone journal paper. A small specialist-journal paper becomes plausible only after adding (i) a formal graph/observation identifiability result, (ii) cross-engine and physical validation, and (iii) a decision experiment showing why the identified quantity matters.
6. **Strongest defensible research question:** *Under what contact-graph, friction-mixing, observation, and calibration conditions do force–motion probes identify per-body friction, only partially identify it, or identify decision-sufficient bounds; and how do those conditions affect the validity and ranking of contact-rich manipulation benchmarks?*

## 2. Claim-by-claim novelty audit

| Phase-3 claim | What is actually supported | Novelty assessment |
|---|---|---|
| MuJoCo effective friction is `max`, `sqrt(mu_a*mu_b)`, or `min` | Directly documented for MuJoCo 4.1.0 [@mujoco410docs] | **Restatement of documentation; not novel.** |
| ODE/Gazebo uses a different mixing semantics | Gazebo Classic states that ODE uses the smaller of two colliding surfaces' `mu` and `mu2` [@gazebo_classic_friction] | **Documented engine semantics; not novel.** Useful only as a warning against transporting MuJoCo results unchanged. |
| A sliding tangential/normal force ratio estimates effective mixed friction | Standard Coulomb-friction measurement logic, with qualifications for stick/slip, regularization, contact geometry, and force allocation | **Known principle; not novel.** Tactile and force-based estimation have a substantial literature [@chen2018tactile; @sundaralingam2021inhand]. |
| `max`/`min` are non-injective; `geometric` identifies a product | True for the idealized two-body observation map | **Elementary mathematics; not a research contribution alone.** |
| The aggregate Jenga probe measures a neighborhood maximum under `max` | Strong empirical evidence in this implementation: frozen audit MAE about `0.0028`, correlation about `0.9968`; fresh data reproduce the mixing relation | **Modest, genuinely new empirical result for this benchmark.** It is not yet a universal property of aggregate force observations. |
| Contact-resolved pairwise inference improves calibration | Reproducible for the implemented symmetric Gaussian pairwise likelihood; under `max`, MAE `0.131 -> 0.081` and coverage `45.8% -> 87.5%` on 24 seeds | **Useful engineering result, but exploratory.** The implementation is not a censored-data posterior, and multiplicity-controlled confirmation is absent. |
| Friction mixing changes extraction success and safety | Paired 24-seed result: `max` 4/24 successes and 19 safety violations; `min` 16/24 and 4 | **Descriptive benchmark-validity evidence.** The result shows sensitivity to simulator semantics, not that one rule is physically correct. |
| Benchmarks must report mixing, contact resolution, and latent quantity | Sound recommendation | **Largely a restatement of general verification/validation practice**, with a valuable Jenga-specific example. Engine contact-force and multi-point-contact differences were already studied by Yoon et al. [@yoon2023comparative]. |
| Phase 3 establishes general friction/contact non-identifiability | It establishes a special case of observation-map non-injectivity in one simulator and probe design | **Overclaim.** General contact identifiability is already studied in [@fazeli2017identifiability; @fazeli2017parameter], and practical identifiability requires more than a non-injective example. |

## 3. Prior-work map and required distinction

### 3.1 Simulator semantics and benchmark validity

- **MuJoCo documentation** defines the three mixing rules, contact dimensions, friction coefficients, solver parameters, and slow-slip behavior [@mujoco410docs]. The original MuJoCo paper supplies the broader model-based-control and contact-simulation context [@todorov2012mujoco]. Phase 3 should cite the documentation as the source of the formulas and should treat the two-block experiment as a regression test of the implementation, not as discovery of the rule.
- **Stewart's review** explains why frictional rigid-body contact involves complementarity, discontinuity, and possible non-unique solutions [@stewart2000rigid]. This supports a conservative reading of force-ratio measurements: they are model- and contact-state-dependent, not direct material probes.
- **Gazebo Classic/ODE documentation** states that the ODE backend uses `mu` and `mu2` for two orthogonal friction directions and chooses the smaller value from each colliding object [@gazebo_classic_friction]. This is direct evidence that “same hidden friction” does not mean “same effective contact” across simulators.
- **Yoon, Son, and Lee** compared ODE, Bullet, Vortex, and MuJoCo on simple and complex mechanical-interaction scenarios, including analytic friction-force checks and multi-point-contact behavior [@yoon2023comparative]. Therefore, “physics engines differ in contact behavior” is prior art. The possible new contribution is the *identifiability consequence* of those differences for a stated latent parameter and observation operator.
- **Henderson et al.** and **Colas et al.** show why reproducibility, variance, and seed-count/power analysis are necessary for credible benchmark claims [@henderson2018deep; @colas2018seeds]. Phase 3's small confirmation sets and unadjusted inference p-values cannot support broad confirmatory language.

### 3.2 Contact identifiability and multi-contact identification

- **Fazeli et al. (2017)** explicitly study identifiability of planar rigid-body frictional contact. Their IJRR paper shows that passive observation can leave mass, inertia, and contact-force ratios coupled, while known external forcing can decouple them [@fazeli2017parameter]. The earlier identifiability analysis is direct prior art for the general question “what can contact motion/force identify?” [@fazeli2017identifiability].
- **Verscheure et al. (2009)** identify contact dynamics parameters for stiff payloads and derive limits based on position resolution, force capacity, and structural stiffness [@verscheure2009contact]. Their multi-point-contact paper handles geometric uncertainty, observability, and regularization [@verscheure2009multipoint]. Thus, “multiple contacts complicate parameter identification” is not new.
- **Kolev and Todorov** jointly solve state estimation and system identification for contacts and discuss why separating them is difficult in the presence of discontinuous contact phenomena [@kolev2015physically]. Phase 3 should distinguish its mixing-induced observation ambiguity from generic state/parameter estimation difficulty.

**Required distinction for a publishable claim:** do not say “contact parameters are hard to identify.” Say precisely which *observation operator* is non-injective, which *parameter transformation* is unidentifiable, and which *graph/calibration conditions* remove or reduce the ambiguity.

### 3.3 Tactile and force-based friction estimation

- **Chen et al.** review tactile sensors for gross slip, incipient slip, and direct friction measurement, and argue that sensor mechanics and contact geometry are part of the measurement model [@chen2018tactile]. This is direct prior art for the proposition that tactile/force signals contain friction information but do not automatically isolate a material coefficient.
- **Sundaralingam and Hermans** estimate in-hand object dynamics from tactile fingertips; they actively interact until slip is detected and jointly estimate friction and inertial parameters [@sundaralingam2021inhand]. Thus, “actively probe until slip, then infer friction” is not new.
- **Required distinction:** Phase 3 does not introduce a new friction estimator. Its possible contribution is showing that, in a multi-body simulator, the *latent variable addressed by an existing estimator* can be a mixed contact quantity rather than the per-body parameter assumed by the benchmark.

### 3.4 Partial identifiability and statistical validity

- **Raue et al.** introduce profile-likelihood-based detection of structural and practical non-identifiability [@raue2009structural]. **Wieland et al.** review structural and practical identifiability and discuss limitations of Fisher-information-only approaches [@wieland2021identifiability]. Phase 3 should use this terminology consistently: a non-injective idealized map is structural non-identifiability; wide or unstable posteriors under finite noisy data are practical non-identifiability.
- **Henderson et al.** demonstrate that environment nondeterminism, method variance, and weak reporting standards can reverse interpretations of RL benchmark results [@henderson2018deep]. **Colas et al.** relate seed count to statistical power and warn about violations of test assumptions [@colas2018seeds]. A 24-seed paired simulation study can be informative, but only with pre-specified endpoints, adequate power, and multiplicity control.
- **Required distinction:** do not equate a high posterior-coverage improvement with confirmatory evidence. Report effect sizes and intervals, define the comparison family, and separate exploratory diagnostics from confirmatory tests.

### 3.5 Jenga prior work

Real-robot Jenga extraction, multisensory inference, and graph/dynamics-based selection are established topics [@wang2009robot; @fazeli2019see; @puthuveetil2025strategic]. Therefore, “Jenga is a contact-rich benchmark” and “force/vision help Jenga manipulation” are not novel. Phase 3's defensible niche is the *measurement semantics of hidden friction in a heterogeneous simulated Jenga tower*.

## 4. Strongest defensible research question

> **Under what contact-graph, friction-mixing, observation, and calibration conditions do force–motion probes identify per-body friction, only partially identify it, or identify decision-sufficient bounds; and how do those conditions affect the validity and ranking of contact-rich manipulation benchmarks?**

This question is stronger than “what does MuJoCo friction mixing do?” because it connects a formal identifiability problem to an experimental and benchmark consequence.

### 4.1 Candidate contributions

1. **An observation-map and graph classification.** For a contact graph `G`, define the observation map from per-body friction to edge ratios and any aggregate statistic. Classify injectivity, quotient observables, and anchor conditions for `max`, `geometric`, and `min`.
2. **A calibration-contact result.** Show when one or more known-friction contacts remove scale or ordering ambiguities, and when they cannot. The existing graph note proposes a connected-graph plus anchor result for `geometric`; this is promising but must be checked against prior graph-identification literature before being called novel.
3. **A practical-identifiability study.** Separate structural ambiguity from noise, load sharing, contact-state uncertainty, soft-contact regularization, and solver error. Use profile likelihood or sensitivity analysis rather than only posterior coverage [@raue2009structural; @wieland2021identifiability].
4. **A benchmark-validity experiment.** Measure how friction mixing and contact semantics change parameter recovery, policy ranking, and safety outcomes across MuJoCo and an ODE/Gazebo configuration. Compare *matched effective contact behavior*, not merely identical nominal per-geom coefficients.
5. **A decision-relevance result.** Test whether the identifiable quotient or bounds improve a fixed-budget probe/abstain/extract decision. Parameter recovery alone is insufficient if it does not change risk-adjusted utility.

### 4.2 Falsifiable hypotheses

- **H1 (geometric graph):** with exact edge ratios, a connected contact graph and one known-friction anchor identify all node frictions; without an anchor, only a one-parameter scale ambiguity remains.
- **H2 (max/min graph):** edge ratios generally provide inequalities or extrema, not point identification; anchors reduce but do not eliminate ambiguity in arbitrary graphs.
- **H3 (observation resolution):** contact-resolved observations contain more decision-relevant information than an aggregate maximum, but the gain depends on graph structure and which contacts actually slide.
- **H4 (benchmark validity):** changing friction mixing changes both inferred latent parameters and policy/safety rankings; calibrating to matched effective contact response reduces but does not eliminate cross-engine disagreement.
- **H5 (decision relevance):** a method that reports the identifiable quotient or conservative bounds matches or exceeds a forced point-estimate method in risk-adjusted utility at equal probe and action budgets.

## 5. Most dangerous prior-art and methodological counterarguments

1. **“The formulas are just MuJoCo documentation.”** Correct. The two-block experiment is a useful regression test, but the mixing rules cannot carry the paper's novelty claim [@mujoco410docs].
2. **“ODE already has a min-like rule, so engine-dependent friction is known.”** Correct. Gazebo Classic documents the ODE combination rule [@gazebo_classic_friction]. The new result would need to be the identifiability consequence, not the existence of different rules.
3. **“Fazeli et al. already proved contact identifiability results.”** They analyzed planar frictional contact, coupling of inertial/contact-force quantities, and the effect of known forcing [@fazeli2017identifiability; @fazeli2017parameter]. A new paper must provide a distinct graph/mixing theorem or a clearly new empirical benchmark result.
4. **“Multi-contact identification and observability are solved or well studied.”** Verscheure et al. already handle stiff multi-point contact and geometric uncertainty [@verscheure2009multipoint]. “Many contacts make estimation hard” is not enough.
5. **“Force-ratio friction estimation is standard tactile sensing.”** Chen et al. and Sundaralingam and Hermans cover friction measurement and active slip-based inference [@chen2018tactile; @sundaralingam2021inhand]. The estimator itself is not novel.
6. **“Partial identifiability is a relabeling of elementary non-injectivity.”** This is the largest theoretical risk. A max/min/geometric example is trivial; a publishable contribution needs general conditions, a graph-level result, or an experimentally validated boundary between structural and practical identifiability.
7. **“Engine-dependent contact behavior is already known.”** Yoon et al. compare friction-force accuracy and multi-point-contact behavior across engines [@yoon2023comparative]. The benchmark warning must be sharper: which latent parameter, policy ranking, or safety conclusion changes, and why?
8. **“The experiment is simulation-only and identifies simulator parameters, not physical friction.”** Correct. MuJoCo per-geom friction is a model input, not a measured wood–wood material property. Physical claims require a force/tactile bench and independent friction measurements.
9. **“The aggregate-maximum result is an artifact of the probe.”** The Jenga experiment fixes target block 51, top-edge geometry, table friction, force ramp, and aggregation rule. Load sharing, contact activation, and temporal selection can produce a neighborhood extremum without establishing a general observation law.
10. **“The inference improvement is exploratory and mislabeled.”** The implemented posterior uses a symmetric Gaussian pairwise likelihood, not a censored likelihood. The 24-seed inference improvements are not multiplicity-controlled; the internal Phase-4 erratum reports Holm-adjusted inference p-values above 0.05.
11. **“Mixing changes outcomes by construction, so the result is tautological.”** Different mixing rules necessarily change effective contact friction. The scientific question is whether the change is large enough to invalidate a benchmark conclusion and whether matched effective dynamics would restore agreement.
12. **“No decision benefit has been demonstrated.”** Coverage and MAE improvements do not establish safer or better manipulation. Risk-classification differences on 24 seeds are inconclusive, and the `0.62` threshold is not tied to a validated physical safety margin.

## 6. Minimum additional experiments for a small-journal paper

### P0. Repair the current evidence package first

- Replace “censored posterior” with **pairwise Gaussian-mixture posterior** unless a genuinely one-sided/censored observation model is implemented and tested.
- Separate structural from practical identifiability; do not use “partial identifiability” as a synonym for any estimation error.
- Pre-register endpoints, risk thresholds, paired tests, multiplicity families, and sample-size justification. Report Wilson or exact intervals for proportions and cluster repeated observations by tower/scenario where appropriate.
- Freeze code, data, and analysis before the next confirmation run. The current post-hoc/incomplete freeze is a credibility risk even though the reported descriptive numbers reproduce.
- Remove or qualify claims of confirmatory inference improvement; treat the current 24-seed posterior result as exploratory.

### P1. Formal graph/observation result

- Model bodies as nodes and contacts as edges. Define edge observations `r_ij`, aggregate observations, and known calibration anchors.
- Prove exact identifiability conditions for noiseless `geometric` mixing on connected graphs; characterize the no-anchor scale quotient.
- For `max` and `min`, characterize the feasible-set constraints and prove which graph/anchor configurations do or do not yield point identification. Avoid claiming a general classification if only examples are proved.
- Compare the result explicitly with Fazeli et al.'s contact-identifiability formulation and with graph-identification literature. The contribution must be the mixing/observation quotient, not generic graph linear algebra.

### P2. Cross-engine contact-semantics experiment

- Run the same two-body and small multi-contact tasks in MuJoCo (`max`, `geometric`, `min`) and Gazebo Classic/ODE (documented minimum combination).
- Do not compare identical per-geom coefficients as if they represented identical physics. Construct matched-effective-friction conditions and measure residual disagreement.
- Report contact-force error, slip onset, force ratio, contact count, and solver/time-step sensitivity. Yoon et al. provide a baseline for why this matters [@yoon2023comparative].

### P3. Graph-resolved Jenga study

- Vary target layer, block orientation, table friction, neighbor-friction distribution, contact graph, and probe direction.
- Compare aggregate maximum, per-contact ratios, contact-resolved graph inference, and a known-friction calibration contact.
- Test whether the neighborhood-maximum interpretation survives load sharing, mixed stick/slip states, and contacts that do not reach the friction-cone boundary.
- Report structural and practical identifiability separately, including profile-likelihood or sensitivity diagnostics.

### P4. Physical force/tactile validation

- Build a low-risk bench with a six-axis force/torque sensor and, if available, a tactile array. Use wood or controlled material pairs with independently measured friction.
- Measure static and kinetic friction, normal-load dependence, contact compliance, sensor drift, and partial slip. The tactile literature shows why sensor mechanics and contact geometry belong in the measurement model [@chen2018tactile].
- Validate the *effective contact observation* before claiming validation of per-body material friction.

### P5. Decision-relevance experiment

- Use same-block probe -> inference -> abstain/extract decisions at equal probe and action budgets.
- Compare no probe, direct aggregate point estimate, pairwise/quotient estimate, conservative bound, known calibration contact, and an oracle diagnostic.
- Pre-register risk-adjusted utility, safety violations, success, abstention rate, and coverage. A parameter-estimation win without a decision win should be reported as such.

### P6. Benchmark-validity and statistical package

- Measure rank stability across mixing rules, engines, time steps, solvers, and contact parameters using paired outcomes and rank-correlation or rank-reversal summaries.
- Report confidence intervals and exact/Monte Carlo permutation or McNemar tests as appropriate, with a pre-specified Holm family.
- Perform a power analysis rather than treating 24 seeds as inherently confirmatory [@colas2018seeds]. Release all seeds, failures, and analysis code; follow the reproducibility lessons in [@henderson2018deep].

## 7. Recommended claim language

| Avoid | Use instead |
|---|---|
| “We prove that contact force ratios identify mixed friction.” | “Under sustained sliding at the friction-cone boundary, the ratio estimates the effective mixed coefficient; we derive the resulting observation map and test its limits.” |
| “MuJoCo has three friction mixing rules.” | “We use MuJoCo's documented mixing rules as a controlled semantic perturbation.” |
| “We discover partial identifiability in friction contacts.” | “We characterize a specific non-injective observation map and its graph/calibration conditions, distinguishing structural from practical non-identifiability.” |
| “The censored posterior improves calibration.” | “The pairwise Gaussian-mixture posterior improves exploratory interval coverage on the 24-seed confirmation set.” |
| “Friction mixing is a benchmark semantic variable.” | “In this Jenga benchmark, friction mixing changes inferred latent quantities and task outcomes; cross-engine and physical validation are still required.” |
| “Correct measurement modeling improves decisions.” | “Correct measurement modeling improves calibration here; decision improvement remains to be demonstrated.” |

## 8. Metadata and source verification

The companion bibliography uses DOI resolver URLs for journal/conference works and stable arXiv or versioned official-documentation URLs for preprints and documentation. Metadata were cross-checked against Crossref DOI records, arXiv metadata, and the official MuJoCo 4.1.0 and Gazebo Classic pages on 2026-12-05. No citation was added solely on the basis of an unverified secondary summary.

Key source categories:

- **Official simulator semantics:** `mujoco410docs`, `gazebo_classic_friction`.
- **Simulation validity:** `yoon2023comparative`, `todorov2012mujoco`, `stewart2000rigid`.
- **Contact identifiability and multi-contact identification:** `fazeli2017identifiability`, `fazeli2017parameter`, `verscheure2009contact`, `verscheure2009multipoint`, `kolev2015physically`.
- **Tactile/force friction estimation:** `chen2018tactile`, `sundaralingam2021inhand`.
- **Partial identifiability and statistics:** `raue2009structural`, `wieland2021identifiability`, `henderson2018deep`, `colas2018seeds`.
- **Jenga prior work:** `wang2009robot`, `fazeli2019see`, `puthuveetil2025strategic`.

## 9. Bottom line

Phase 3 should **not** claim a new friction-mixing law, a new general theory of contact identifiability, or a new tactile friction estimator. Its credible contribution is a **benchmark-specific demonstration that simulator friction semantics can change the latent quantity inferred by a probe and can change task outcomes**. With a formal graph-level identifiability result, cross-engine tests, physical force/tactile validation, and a decision-relevance experiment, that contribution could support a small specialist-journal paper. Without those additions, it is best positioned as a careful reproducibility and measurement-validity note.
