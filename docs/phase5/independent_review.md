# Independent Phase-5 review

> **Historical review — superseded by the repair resolution.** The three blocking findings were subsequently repaired and independently verified in `independent_review_resolution.md`; remaining documentation counts were corrected afterward.

## Verdict

**NOT READY FOR PUBLICATION OR FREEZE.** The core empirical pattern is reproducible, the detectors are causal, pyramidal L1 is used, and the reported 36-comparison `0 improvement / 10 degradation / 26 inconclusive` result reproduces under the implemented seed-level analysis. However, three issues block an unqualified preregistration/publication claim:

1. the implemented primary analysis unit differs from the written preregistration;
2. 36 of the 288 formal probes are exact pilot reruns, so “288 fresh probes” is false and the reported count is sensitive to that overlap;
3. `stable5` and `plateau5` use up to 10 samples rather than the preregistered 5.

The third issue does not change the primary selected maxima or the 0/10/26 counts on the current raw data, but it changes the stored per-neighbor selected-point counts in every probe and is therefore still a code/preregistration conformance defect.

## Scope and method

Reviewed the four requested Phase-5 documents, `jengalab/phase5/online_saturation.py`, the three requested Phase-5 scripts, `scripts/reproduce_phase5.py`, both Phase-5 test files, all six `results/phase5_analysis/*.csv` files, and the compressed formal JSONL. I also read the Phase-4 contact-observable dependency and the Phase-5 pilot JSONL because the results report makes pilot claims.

All checks were read-only. No git command was run. No file other than this review was written. I did not execute `reproduce_phase5.py` itself because it overwrites raw results, CSVs, reports, and figures; its step coverage was inspected statically.

## Severity-ranked findings

### 1. High — blocking: primary pairing unit is not the preregistered unit

**Evidence.**

- `docs/phase5/preregistration.md:45` defines the paired unit as “同一配置、seed、邻居” (configuration × seed × neighbor).
- `scripts/phase5_analyze.py:104-107` instead averages neighbor errors within each configuration × seed × detector before testing.
- Consequently every row of `results/phase5_analysis/paired_detector_gain.csv` has `n_pairs = 24`, not the 75–102 neighbor episodes per configuration that the written unit implies.

**Impact.** The reported 0/10/26 counts are reproducible, but only for the implemented seed-level mean analysis. A literal neighbor-episode Wilcoxon implementation of the written unit gives **0 improvement / 4 degradation / 32 inconclusive** with Holm correction over the same 36 comparisons. That literal test is not necessarily preferable because neighbors are clustered within probe and treating them as independent would be pseudoreplication; the problem is the undisclosed change of estimand and pairing unit, not that the seed-level analysis is inherently wrong.

**Required resolution.** Either (a) issue a transparent analysis amendment stating that the primary unit is the seed-level mean of neighbor absolute errors, with a clustering justification, or (b) rerun a preregistered cluster-aware neighbor-level analysis. The current text should not describe 0/10/26 as an unqualified reproduction of the written preregistration.

### 2. High — blocking: the formal set is not 288 unseen/fresh probes

**Evidence.**

- `docs/phase5/results_report.md:15-19` reports a 36-probe pilot.
- `docs/phase5/paper_addendum.md:7` calls the formal dataset “288 fresh probes.”
- `results/phase5_pilot.jsonl` uses seeds 61001–61003; the formal JSONL uses 61001–61024. All 36 overlapping configuration/seed rows have exactly equal `oracle` and `observable.probe` sections.
- The Phase-5 detector code hash changed between pilot and formal: pilot `online_saturation.py` hash `1301243c...` versus formal/current hash `bf70b616...`. The stored `plateau5` selected maxima differ between pilot and formal for 17 of those 36 overlapping probes.

**Impact.** The formal dataset contains 252 new seed-configuration runs plus 36 exact pilot simulation reruns, not 288 probes unseen by the pilot. Under the implemented seed-level test, excluding pilot seeds 61001–61003 gives **0 improvement / 8 degradation / 28 inconclusive** (`n_pairs = 21`), rather than 0/10/26. The qualitative conclusion remains, but the exact confirmatory count and “fresh” claim do not.

**Required resolution.** Remove “fresh,” explicitly disclose the 36-row pilot overlap and code change, and label the result as including pilot reruns. If the intended claim is a fully independent confirmatory 288-probe experiment, run 288 genuinely fresh seeds.

### 3. Medium — blocking conformance: `stable5` and `plateau5` use a 10-sample window

**Evidence.**

- `docs/phase5/preregistration.md:28-30` specifies the last 5 sliding samples for `stable5` and `plateau5`, and the last 10 for `stable10`.
- `jengalab/phase5/online_saturation.py:57-65` creates one `deque(maxlen=10)` per neighbor and uses that same deque for `stable5`, `stable10`, and `plateau5`. After ten samples, `stable5` and `plateau5` therefore use ten samples, not five.
- `tests/test_phase5_online_saturation.py:39-51` uses constant values or a single jump and cannot distinguish a 5-sample window from a 10-sample window.

**Impact.** An independent corrected 5-sample rerun over all 442,143 raw trace points leaves every selected maximum, dropout flag, paired effect, Holm decision, and the 0/10/26 counts unchanged on this dataset. However, the stored per-neighbor selected-point counts are not invariant: corrected counts differ in all 288 probes, with 10,640 absolute count changes for `stable5` and 10,780 for `plateau5`. Those counts are a preregistered secondary endpoint (`preregistration.md:41`).

**Required resolution.** Use separate 5- and 10-sample windows, add a regression test where the sixth-through-tenth samples change the decision, and regenerate the raw detector states and dependent artifacts.

## Requested verification results

### Causal detectors: PASS

- `detect_saturation` iterates traces in stored time order and reads only `slip_speed`, `other_block`, and `cone_ratio` (`online_saturation.py:52-65`).
- `run_one` calls the detector at `scripts/phase5_contact_generalization.py:64`, before constructing oracle expectations at lines 65–69.
- All 288 raw trace sequences are time-monotone.
- Recomputing all four detectors from the raw `observable` fields reproduced every stored selected maximum and selected count exactly.
- No future or oracle field is accepted by the detector API or used in its update path.

### Pyramidal L1: PASS

- `jengalab/phase4/contact_observables.py:30-40` defines `cone_ratio` as `(|t1| + |t2|) / n` for pyramidal cones and as the norm only for elliptic cones.
- All 288 formal probes report `cone_type = pyramidal`, `condim = 3`.
- Across all 442,143 trace points, `cone_ratio == (abs(tangent_1) + abs(tangent_2)) / normal_force` exactly; the maximum observed gap to the tangent norm ratio was `0.23502453765308462`, confirming that the norm was not substituted.

### Holm family and 0/10/26 counts: PASS under the implemented seed-level analysis

- `scripts/phase5_analyze.py:110-143` creates 3 online detectors × 12 configurations = 36 comparisons and applies `holm_adjust` to that family.
- Independent reconstruction from raw JSONL matched `paired_detector_gain.csv` exactly for all 36 effects, p-values, Holm p-values, and directions.
- `results/phase5_analysis/direction_summary.csv:2-3` contains 10 degradations and 26 inconclusive rows; there are no improvement rows.
- All 10 degradations are for target 52. This count is subject to blocking findings 1 and 2 above.

### Dropout penalty: PASS

- `scripts/phase5_analyze.py:36-44` fixes the comparison set to speed-selected neighbors and assigns `abs_error = 1.0` exactly when a neighbor is missing.
- The 352 online-detector dropout rows in `neighbor_episodes.csv` all have `abs_error == 1.0`; retained-contact errors are at most `2.22e-16`.
- Minor wording issue: `preregistration.md:38` says 1.0 is greater than the friction range, but the configured upper friction is 1.2. The penalty is greater than the observed speed-only errors, not greater than the full configured range.

### Target-level 100% does not hide the neighbor-level result: PASS, with masking correctly disclosed

- `scripts/phase5_analyze.py:72-82` computes max-rule target coverage from the minimum selected neighbor and geometric recovery from the selected anchor.
- All detectors have 100% anchor selection and 100% max-rule target coverage in `target_summary.csv`.
- The primary neighbor table nevertheless records 352 dropouts among 3,096 online-detector neighbor episodes. Every dropout is for a non-anchor neighbor; anchors 48/49/50 have zero dropouts.
- `docs/phase5/results_report.md:42-50` and `docs/phase5/paper_addendum.md:29-33` explicitly explain that target-level redundancy masks neighbor-level loss and that the penalized primary endpoint prevents this from being interpreted as detector success.

### Generalization numbers: PASS

Independent aggregation reproduced:

- 288 unique formal probes; 12 configurations; 24 seeds per configuration.
- 442,143 trace points.
- Speed-only neighbor MAE: configuration-cell mean `8.239104469652738e-17`; largest configuration mean `1.0362081563168128e-16`.
- Geometric anchor maximum configuration MAE `1.746288299149986e-16`; anchor selection 100%.
- Max-rule coverage 100%; mean target MAE `0.02705698269117975`.
- Zero non-target safety violations and zero structural collapses.

### Claim scope: PASS

`docs/phase5/results_report.md:30,46-51` and `docs/phase5/paper_addendum.md:33-35` explicitly limit the claim to MuJoCo, one tower construction, top-layer targets, long-axis loading, pyramidal cones, and noiseless simulator contact forces. They do not claim a cross-engine result, a physical saturation theorem, lower-layer validity, lateral-loading validity, elliptic-cone validity, or noise robustness.

### `reproduce_phase5.py` coverage: PASS for the formal pipeline, incomplete for archival reproduction

- `scripts/reproduce_phase5.py:19-31` runs formal data generation, analysis, plotting, and the full test suite.
- It does not regenerate the pilot or invoke `freeze_phase5.py` / `verify_phase5.py`; those are separate commands in `docs/phase5/README.md:19-24`.
- The narrower claim in `paper_addendum.md:39`—regenerating the 288-probe dataset, tables, figures, and tests—is accurate.

## Optional improvements

1. **Define the dropout denominator.** The reported 3.7%–27.0% range and 10.7% mean reproduce as the range and unweighted mean of the 36 online configuration×detector rows in `detector_summary.csv` (`0.1066508987`). The mean of the 36 seed-level `dropout_rate` values in `paired_detector_gain.csv` is `0.0953125`, while the neighbor-episode-weighted rate is `352/3096 = 0.1136950904`. State which is intended.
2. **Complete secondary reporting.** The preregistration mentions max-rule excess, per-neighbor selected-point summaries, and exact/permutation coverage/safety tests (`preregistration.md:39-48`). The CSVs contain the raw ingredients for some of these but do not report all of them.
3. **Strengthen tests.** `tests/test_phase5_analysis.py:11-32` validates stored CSVs rather than recomputing them from raw JSONL. Add raw-to-CSV consistency tests, a 5-versus-10-window test, a prefix-causality test, and a test that mutating oracle fields cannot affect detector outputs.
4. **Clarify raw schema naming.** `scripts/phase5_contact_generalization.py:145-151` stores the trace array under `oracle`, although each element contains separate `observable` and `oracle` objects. There is no detector leakage, but a top-level `traces` key would make the observable/oracle separation clearer.
5. **Report realized probe duration.** All 288 probes reached the 0.010 m target cap; realized durations were 0.228–0.428 s, although the nominal action duration is 0.45 s. This is consistent with the stopping rule but should be stated in the methods/results.

## Validation log

- Focused Phase-5 tests: **7 passed in 0.78 s**.
- Full suite with bytecode and pytest cache disabled: **116 passed in 85.40 s**.
- Independent raw-data checks: all detector reconstructions, L1 identities, episode penalties, paired effects, p-values, Holm adjustments, and summary aggregates matched the stored formal artifacts, subject to the analysis-unit and pilot-overlap findings above.
- Current source hashes for `contact_trace.py`, `online_saturation.py`, and `phase5_contact_generalization.py` match the hash recorded in the formal JSONL.

## Final assessment

The package supports a narrower, defensible conclusion: in this MuJoCo top-layer pyramidal-cone dataset, speed-only temporal maxima recover the tested theoretical neighbor values, while conservative stability filters add dropouts without improving the implemented primary endpoint. The target-level/neighbor-level discrepancy is real and well disclosed.

It does **not** yet support an unqualified claim that a frozen preregistered protocol was followed exactly, that all 288 probes were fresh confirmatory probes, or that the implemented `stable5`/`plateau5` code matches the written 5-sample definitions. Resolve the three blocking findings, regenerate affected artifacts, and repeat the independent checks before publication or freeze.
