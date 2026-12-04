# Independent Phase-4 MuJoCo/contact-mechanics review

> **Historical review — findings subsequently repaired.** This file preserves the review-time assessment. The corrected implementation and results are documented in `evidence_inventory.md`, `results_report.md`, and `paper_draft.md`; the pyramidal-L1 scalar, forward synchronization, no-oracle aggregation, practical-status counting, and positive-noise study have since been implemented and re-frozen.

**Review date:** 2026-12-05
**Scope:** `jengalab/phase4/{contact_trace,saturated_probe,feasible,graph_identifiability}.py`; `scripts/{phase4_contact_trace_audit,phase4_friction_cone,phase4_jenga_noise_identifiability,phase4_practical_identifiability}.py`; their raw JSONL/CSV results; and the repaired claims in `docs/phase4/{paper_draft,results_report}.md`.
**Method:** static review plus read-only numerical checks against the installed MuJoCo 4.1.0 package and its bundled documentation. No git commands were run. No code or other documentation was modified.

## Executive verdict

The componentwise geometric-graph classification and the exact small-graph max/min feasible-set solver are substantially repaired and are supported under their stated noiseless assumptions. The contact-mechanics repair is not yet correct: the analysis uses the Euclidean tangential norm for MuJoCo's default **pyramidal** `condim=3` cone, whose isotropic boundary scalar is the **L1 norm** `(abs(t1)+abs(t2))/normal`. This single error changes the interpretation of the seed-44007 “counterexample,” makes the new boundary filter mathematically mis-specified, and contaminates the saturation and noise claims.

The raw components are sufficient to repair the central Jenga result without ground-truth filtering: using the correct pyramidal L1 statistic and the existing slip threshold, all 82 max-rule and all 77 geometric per-neighbor maxima match their theoretical mixed frictions to machine precision; the max target upper bound covers 24/24 and geometric anchor-48 recovery is exact to floating-point precision. The current scripts do not compute that statistic.

Two further issues prevent a clean endorsement: contact/velocity observations are read across MuJoCo's pre-/post-integration boundary, and the practical-identifiability summary both counts unidentifiable gauge fits as recovery evidence and misreports the direction/count of the paired results.

## Conventions that are correct

- `mj_contactForce` returns force components in the contact frame; for the current non-adhesive contacts, index `0` is normal force and indices `1:3` are the two tangential forces. The indexing in `contact_trace.py:111-118` and `saturated_probe.py:111-118` is correct.
- `contact.frame` is row-major with the normal in the first row. `frame[1:] @ relative_velocity` therefore projects world-frame relative velocity into the tangent plane correctly.
- `_body_velocity_at` correctly converts a world-oriented body twist to point velocity with `v + omega x (point - xpos)`. The sign of `body_a - body_b` does not affect the slip-speed norm.
- The numeric `fricmix` mapping `max=0`, `geometric=1`, `min=2` is correct for MuJoCo 4.1.0.
- The geometric observation equation `log(r_ij) = (log(mu_i)+log(mu_j))/2`, unsigned-incidence rank argument, and per-component anchor rule are correct for exact positive observations.
- The max feasible constraints `mu_i <= r_ij`, `mu_j <= r_ij`, with at least one equality, and the reciprocal transformation for min are correct. The endpoint-assignment enumeration computes sharp extrema for the supported small graphs.

## Severity-ranked findings

### F-1 — Critical: Euclidean norm is the wrong friction-cone scalar for the configured model

**Evidence.** Jenga uses `condim=3` and does not set `option/cone`, so MuJoCo 4.1.0 uses the default pyramidal cone (`jengalab/simulation.py:326-336`). For equal tangential coefficients, the pyramidal boundary is

```text
(abs(t1) + abs(t2)) / normal = mu_eff,
```

whereas the elliptic boundary is `sqrt(t1^2 + t2^2) / normal = mu_eff`. The maximum component is not the rotated-direction boundary scalar.

The raw friction-cone experiment makes this unambiguous. In all 18 stored snapshots, the L1 ratio is exactly `0.5`; at 45° the incipient-slip mean L1 ratio is `0.5`, while the stored Euclidean norm is `0.3537846` and the maximum component is `0.2590436`. The current script records the latter two but not the correct L1 statistic (`scripts/phase4_friction_cone.py:70-82`).

The same error reverses the seed-44007 interpretation. For max rule, seed 44007, neighbor 52:

```text
target truth              = 0.6071938971201127
expected mixed friction   = 0.6389095285876765
Euclidean norm / normal   = 0.5535471874048041
max component / normal    = 0.5456314605113153
L1 / normal               = 0.6389095285876765
slip speed                = 0.1167995868600354 m/s
```

Thus the contact is on the correct pyramidal boundary. It is a counterexample to using the elliptic norm, not a counterexample to saturation. Existing reviews and the current draft describe the Euclidean-norm result as a failed max bound; that conclusion is not valid for the configured cone.

**Impact.** `contact_trace.py`, `saturated_probe.py`, `phase4_contact_trace_audit.py`, `phase4_friction_cone.py`, and the Jenga noise study all use the wrong scalar for boundary/saturation interpretation. The old 23/24 max coverage and the seed-44007 failure are metric artifacts.

**Concrete fix.**

1. Add `tangent_l1_ratio = (abs(t1)+abs(t2))/normal` to contact traces and saturated contacts.
2. Use L1 for pyramidal cones and Euclidean norm only for elliptic cones; branch on `model.opt.cone` and record `contact.condim`.
3. Update the seed-44007 regression to assert `L1/n == expected_mixed_friction` and to assert that the Euclidean norm is not the cone scalar.
4. Recompute all saturation, bound, sensitivity, and noise summaries from the corrected statistic.

### F-2 — Critical: the “boundary filter” is ground-truth-dependent and discards valid rotated contacts

**Evidence.** `phase4_contact_trace_audit.py:41-63` computes `expected_mixed_friction` from the hidden true target and neighbor frictions and stores it in every trace row. `aggregate("boundary")` then keeps only rows whose Euclidean norm is within `1e-3` of that hidden value (`:66-75`). This is an oracle filter, not an observable saturation detector. The draft's limitation at `paper_draft.md:73` acknowledges the ground-truth use, but the abstract and result language still present the restored coverage as a measurement result.

The filter is also mathematically wrong under F-1. It selects 9,134 of 37,753 max-rule slip points by Euclidean-norm proximity, while 11,687 points satisfy the correct L1 boundary test; 2,553 valid rotated boundary points are missed. In seed 44007 it drops neighbor 52 precisely because that contact is rotated and saturated under the pyramidal cone.

**Impact.** The 24/24 “boundary-filtered” max coverage is reproducible as an oracle diagnostic, but it is not independent evidence for an online or force-only bound. The noise study then applies synthetic noise after this oracle selection, so its coverage is conditional on truth-based selection.

**Concrete fix.** Remove the truth-based filter from the estimator. With the correct L1 statistic, the existing slip-only per-neighbor maxima already attain theory in this dataset, so no boundary filter is needed for the reported empirical result. If a boundary diagnostic is retained, label it `oracle_boundary_diagnostic`, use L1, and never feed it into practical/noise claims as if it were observable.

### F-3 — High: contact state and relative velocity are read on opposite sides of `mj_step`

**Evidence.** MuJoCo documents that after `mj_step`, derived fields describe the state before the last substep because forward dynamics is computed before integration. The probe loops call `env._env.step(1)` and then read post-integration `qvel`/`xpos` together with `contact.pos`, `contact.frame`, and contact forces (`contact_trace.py:82-111`; `saturated_probe.py:79-111`; `phase4_friction_cone.py:58-82`).

A read-only two-body check confirmed the mismatch: after `mj_step2`, time and `qpos` advanced while all four contact positions remained unchanged; `mj_forward` then moved the contact geometry to the new state. The velocity formula itself is correct, but it is evaluated at the wrong contact point/time.

**Impact.** Slip speeds near the `1e-5 m/s` threshold and force/velocity pairing are not guaranteed to represent one MuJoCo state. This weakens any claim of exact synchronization or precise saturation diagnostics.

**Concrete fix.** Either log between `mj_step1` and `mj_step2`, or call `mj_forward` after `mj_step` and before reading contact geometry, forces, positions, and velocities. Add a regression test that contact position/frame, force, body position, and body velocity are from the same forward state.

### F-4 — High: practical-identifiability counts and gauge handling are incorrect

**Evidence.** The draft and results report state that graph least squares improves 31 of 32 comparisons after Holm correction. The raw paired file shows:

```text
32 comparisons = 29 significant improvements
               + 2 significant degradations (wrong-rule chain and star)
               + 1 nonsignificant comparison (missing-edge star)
```

In addition, all 200 missing-edge chain cases have `recovery_status="least_squares_gauge"` and all 200 missing-edge star cases are also gauge fits. Nevertheless, missing-edge chain is reported as a significant improvement: mean MAE difference `-0.0224967`, Holm `p=0.0001888`. A minimum-norm solution in an unidentifiable gauge is not a recovery result.

**Impact.** The “31/32” claim is false as written, and one of its apparent wins is not identifiable. The aggregate-direct baseline is also weak for geometric mixing, so the size of the win should not be generalized.

**Concrete fix.**

1. Gate recovery claims on structural identifiability; report unidentifiable cases as abstention/failure or evaluate a specified prior/gauge convention separately.
2. Report directional counts: 29 significant improvements, 2 significant degradations, 1 inconclusive result in the current 32-cell table.
3. A defensible narrower statement is: among the 26 structurally identifiable, correctly specified cells, graph LS has lower MAE in 26/26; the two missing-edge chain/star cells are not recovery evidence.
4. Rename or strengthen `aggregate_direct` before claiming broad practical superiority.

### F-5 — High/medium: the noise study reports heuristic empirical coverage, not noise bounds

**Evidence.** `phase4_jenga_noise_identifiability.py:49-73` starts from the oracle-filtered Euclidean-norm aggregates, applies independent multiplicative Gaussian noise, and forms `upper = min(noisy) * (1 + 3*noise)`. The `3*sigma` inflation has no derivation as an upper confidence bound; with unbounded Gaussian errors the minimum can be arbitrarily small. The Gaussian can also generate nonpositive ratios/anchors. The reported `p95_abs_error` is the mean of per-seed 95th percentiles, not a pooled 95th percentile, and no across-seed uncertainty interval is reported.

**Impact.** The values are reproducible descriptive simulations, but they do not establish calibrated intervals, deterministic noise bounds, or robustness to the selection process that created the base observations.

**Concrete fix.** Use a positive noise model such as lognormal or an explicitly bounded error model; propagate noise through contact selection and aggregation; derive the interval or call it a heuristic; pool replicates for quantiles; save replicate-level errors; and report across-seed confidence intervals. Rerun after F-1/F-2 rather than reusing the current coverage numbers.

### F-6 — Medium: graph recovery status conflates structural identifiability with exact data consistency

**Evidence.** In `graph_identifiability.py:131-146`, any residual above the exact-equation tolerance is labeled `"infeasible"` before structural identifiability is considered. Consequently, every noisy cyclic case in the practical study is labeled infeasible even though it is structurally identifiable. The `"least_squares"` branch for structurally identifiable inconsistent data is unreachable. The `identifiable` property also requires `data_consistent`, conflating two different concepts.

**Impact.** Noisy but identifiable graphs are mislabeled, and practical summaries can mix exact feasibility with estimator behavior.

**Concrete fix.** Use separate fields and statuses such as `exact`, `least_squares_inconsistent`, `least_squares_gauge`, and `non_finite`. Keep `structurally_identifiable` independent of residual tolerance; use residual/chi-square diagnostics for noisy data consistency.

### F-7 — Medium: raw results are not self-describing and mix oracle truth into trace rows

**Evidence.** The contact-trace JSONL does not record cone type, `condim`, timestep, solver, action peak/requested duration, contact effective friction, contact frame, or code version. It does include `other_true_friction` and `expected_mixed_friction` beside observable fields. The friction-cone JSONL records neither cone type nor the applied-force angle relative to the actual contact frame. Practical-identifiability episodes retain aggregate MAE/status but not node-level truth and estimates.

**Impact.** Independent verification depends on rereading hardcoded scripts, and the raw schema creates a leakage hazard for future estimator work.

**Concrete fix.** Split `observable` and `oracle` namespaces; record model/action metadata and contact-frame/cone fields; save node-level truth/estimates for synthetic graph studies; and include a content hash or manifest reference.

### F-8 — Medium: the rotated-cone experiment supports an L1 result, not the broader claim currently written

**Evidence.** `phase4_friction_cone.py` runs 3 angles × 3 seeds, uses the default pyramidal cone, records the first contact after displacement thresholds, and does not measure the applied direction relative to the actual contact tangent axes. There is no elliptic-cone control. The raw data strongly support the specific L1 observation in F-1, but not a general comparison of pyramidal and elliptic dynamics or a claim about sustained developed sliding. The draft's “81 runs” controlled-contact claim is not backed by this 9-row raw file.

**Concrete fix.** Record `model.opt.cone`, `contact.condim`, contact ID/frame, and the applied force projected into that frame; add an elliptic control; use sustained-stage criteria and more seeds; and cite the separate Phase-3 raw artifact if retaining the 81-run statement.

### F-9 — Low: `slip_force` is a displacement-threshold force, not a contact-slip measurement

`contact_trace.py:95-96` and `saturated_probe.py:92-93` set `slip_force` when target displacement reaches 1 mm. That is a target-motion threshold, not incipient contact slip. Rename it to `force_at_1mm_target_displacement` or compute it from contact relative velocity.

## Claim-support assessment after the repairs

| Claim | Disposition | Independent basis |
|---|---|---|
| 33,860 componentwise graph classifications, zero mismatch | **Supported for exact noiseless graphs** | Raw componentwise enumeration contains 7 + 63 + 1,023 + 32,767 = 33,860 nonempty-edge graphs and zero mismatches against the per-component oracle. Edgeless graphs are excluded; fixed truth vectors do not stress numerical rank thresholds. |
| Exact max/min feasible bounds | **Supported for the implemented small noiseless graphs** | Endpoint-assignment logic correctly encodes “at least one endpoint equals the edge ratio”; min is the reciprocal max problem. `n_assignments` counts witness choice patterns, not distinct feasible assignments, and should be documented as such. |
| Speed-only max bound fails on seed 44007 | **Not supported as a cone-mechanics claim** | The failure uses the Euclidean norm. The same contact has L1/n exactly equal to the theoretical mixed friction. |
| Boundary-filtered max bound covers 24/24 | **Numerically reproducible, but not independent practical evidence** | The filter uses hidden truth and the wrong norm, and drops valid rotated contact 52 in seed 44007. |
| Correct pyramidal L1 speed-only max bound | **Supported empirically on the recorded 24 probes** | All 82 per-neighbor maxima match theory with MAE `8.60e-17`, maximum error `2.22e-16`; the minimum across neighbors covers 24/24, with MAE `0.0421474`. This is coverage, not tight calibration. |
| Geometric anchor-48 recovery | **Supported empirically after using L1** | All 77 per-neighbor maxima match theory with MAE `7.71e-17`; anchor recovery over 24 probes has MAE `1.60e-16`, maximum error `3.33e-16`. |
| Slip speed alone proves saturation | **Still not a theorem** | Many individual slip samples are below the cone boundary. The corrected per-neighbor time maxima attain the boundary in this dataset, but that is an empirical regularity, not a guarantee for other probes. |
| Rotated two-body data demonstrate cone geometry | **Supported only in the narrow L1 sense** | All 18 snapshots have L1/n `=0.5`; Euclidean norm and max component vary at 45°. No elliptic control or frame-relative angle measurement is present. |
| Jenga noise coverage 99.8%/99.4%/98.7% | **Descriptive synthetic results only** | They are conditional on oracle filtering and the wrong scalar, use an ad hoc 3σ inflation, and are not calibrated bounds. |
| Graph LS improves 31/32 practical cells | **False as written** | Raw paired results give 29 significant improvements, 2 significant degradations, and 1 nonsignificant result. The missing-edge chain “win” is an unidentifiable gauge fit. |
| Sensitivity preserves the conclusions | **Needs rerun after the contact fixes** | The 48/48 sensitivity coverage is descriptive and uses the old norm-based `saturated_probe.py`; it does not repair or validate the corrected cone statistic. |

## Required acceptance checks before the next claim freeze

1. **Cone scalar regression:** for every pyramidal `condim=3` trace, compute and store `tangent_l1_ratio`; for seed 44007/neighbor 52 assert L1/n equals `0.6389095285876765` while the Euclidean norm does not.
2. **Friction-cone regression:** assert L1/n `=0.5` in all 18 existing snapshots, including 45°, and add an elliptic-cone control where L2/n is the boundary scalar.
3. **No-oracle estimator path:** reproduce 82/82 max and 77/77 geometric per-neighbor maxima, 24/24 max coverage, and machine-precision anchor recovery using only slip speed, contact force components, and normal force.
4. **State synchronization regression:** verify that contact position/frame/force and body velocity are read from the same forward state.
5. **Practical-status regression:** missing-edge chain/star must be reported as unidentifiable/gauge, not recovery wins; directional counts must be 29/2/1 for the current table or 26/26 improvements after restricting to identifiable, correctly specified cells.
6. **Noise-study rerun:** use the corrected observable, a positive error model, replicate-level records, pooled quantiles, and across-seed uncertainty; do not label the output a bound without a derivation.
7. **Raw-schema audit:** separate observable and oracle fields and record cone, `condim`, action, solver/timestep, contact frame/effective friction, and code/config hashes.

## Read-only validation log

- Installed package: MuJoCo `4.1.0`; `mjtFricMix` values confirmed as max `0`, geometric `1`, min `2`; `mjtCone` values confirmed as pyramidal `0`, elliptic `1`.
- Bundled MuJoCo documentation confirmed: contact normal is the first frame axis; `mj_contactForce` is in the contact frame; pyramidal and elliptic cones are distinct; derived fields after `mj_step` precede the last integration.
- `results/phase4_friction_cone.jsonl`: 9 rows, 18 snapshots; L1/n is `0.5` in 18/18. At 45° incipient slip, mean L1/n is `0.5`, mean Euclidean norm/n is `0.3537846`, and mean max-component/n is `0.2590436`.
- `results/phase4_contact_trace_audit.jsonl`: 48 records, 72,761 trace points. Current Euclidean-norm speed aggregation covers 23/24 max targets; current truth-based boundary aggregation covers 24/24. Correct L1 speed aggregation covers 24/24 and reproduces all per-neighbor mixed frictions to floating-point precision.
- `results/phase4_graph_enumeration_componentwise.jsonl`: 33,860 rows; zero mismatches for no-anchor, component-anchor, and insufficient-single-anchor classifications.
- `results/phase4_practical_identifiability/paired_graph_gain.csv`: 32 rows; 29 Holm-significant improvements, 2 Holm-significant degradations, 1 nonsignificant result. `episodes.csv` marks all 200 chain missing-edge and all 200 star missing-edge graph-LS fits as `least_squares_gauge`.
- No full test suite was run; the checks above were focused read-only Python/JSON/CSV inspections intended to avoid writes outside this review file.

## References

- MuJoCo 4.1.0 documentation, Computation chapter (contact frame, condim, pyramidal/elliptic cones): https://mujoco.readthedocs.io/en/stable/computation/index.html
- MuJoCo 4.1.0 documentation, Programming chapter (simulation pipeline and state consistency): https://mujoco.readthedocs.io/en/stable/programming/simulation.html
- MuJoCo 4.1.0 documentation, Modeling chapter (friction mixing): https://mujoco.readthedocs.io/en/stable/modeling.html
- MuJoCo 4.1.0 API reference (`mj_contactForce`, `mj_objectVelocity`, `mj_step1/2`): https://mujoco.readthedocs.io/en/stable/APIreference/APIfunctions.html
- MuJoCo 4.1.0 source tree: https://github.com/google-deepmind/mujoco/tree/4.1.0
