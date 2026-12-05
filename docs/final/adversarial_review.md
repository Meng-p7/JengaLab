# Final independent adversarial review

**Review date:** 2026-12-05
**Scope:** `docs/final/paper.md`, `docs/final/references.bib`, Phase-4/5/6 reports and preregistrations, raw/analysis artifacts, figures, and reproduction/verification entry points.
**Constraints:** No git commands were run. No code, results, or other documentation was modified. The reproduction entry points were inspected but not executed because they regenerate repository artifacts; read-only verifiers, tests, and independent recalculations were used instead.

## Executive verdict

The manuscript's central question is coherent and its principal claim boundary is appropriately modest: this is a simulation-specific measurement-validity audit, not a new friction theory, not a new graph theorem, and not a demonstration of decision benefit. The standard unsigned-incidence characterization, pyramidal-L1 correction, forward synchronization, observable/oracle separation, Phase-5 directional counts, Phase-6 36/12 counts, and negative/inconclusive decision conclusion all reproduce from the current artifacts.

**The package is conditionally ready for methodological researcher review, but not submission-ready.** Four P1 issues should be resolved first: a conditionally selected Phase-6 geometric MAE is presented too comparably, the controlled-contact sentence overstates the cone coverage of the mixing-formula experiment, the Phase-6 36-improvement count needs its zero-noise caveat, and the final README advertises two absent package files.

## Severity-ranked findings

### P1 — blocking for submission

#### P1-1. Phase-6 `stable5_max` geometric MAE is conditional on rare anchor selection and is stale

`docs/final/paper.md:218` reports a 10%-noise geometric anchor MAE of `0.154` for `stable5_max`, alongside values for aggregators whose anchor is always selected. This is not a comparable target-level error.

- `scripts/phase6_noise_experiment.py:118-121` sets the geometric estimate and error to `None` when the anchor is missing.
- `scripts/phase6_noise_experiment.py:149-151` accumulates target error only when that error is non-`None`.
- In the six confirmatory geometric configurations at 10% force noise and no dropout, `stable5_max` anchor-selection rates are only `0.0100`–`0.0208` (`results/phase6_analysis/config_summary.csv:49,109,169,229,289,349`), averaging `0.016806`.
- The current unweighted mean of those six conditional geometric MAEs is `0.156108`, not `0.154`. By contrast, `max`, `q95`, `top3_mean`, and `top5_median` have anchor-selection rate `1.0` in the same artifact.

The low `stable5_max` value therefore describes roughly the 1.7% of geometric trials where the anchor survived, not overall target recovery. The manuscript should label it as conditional and report anchor selection beside it, or replace it with a missing-anchor-penalized target error. The related near-zero excess at `paper.md:218` is also conditional on the small selected subset.

#### P1-2. The controlled-contact claim asserts mixing-formula tests under both cones that were not run

`docs/final/paper.md:188` states: “Controlled two-body experiments reproduce the documented mixing formulas under both pyramidal and elliptic cones.” The available experiments support two narrower statements:

- `scripts/phase3_two_block_mixing.py:31-35` varies `fricmix` but does not set `option/cone`; it therefore uses MuJoCo's default pyramidal cone. There is no elliptic mixing-formula arm.
- `scripts/phase4_friction_cone.py:25-30` tests pyramidal and elliptic cones, but both bodies have friction `0.5`, so `max`, `geometric`, and `min` are indistinguishable. This experiment validates the cone scalar, not heterogeneous mixing formulas.
- `scripts/reproduce_phase4.py:19-60` does not invoke `scripts/phase3_two_block_mixing.py`, so the final one-click Phase-4 reproduction path does not regenerate the cited two-body mixing evidence.

Either narrow `paper.md:188` to “mixing formulas were checked in a default-pyramidal two-body experiment, and cone scalars were checked separately under both cones,” or add a cone-aware 3-rule × 2-cone controlled experiment and include it in the final reproduction entry point.

#### P1-3. The Phase-6 36/12 count is numerically correct but the manuscript omits the material zero-noise caveat

`docs/final/paper.md:216` says q95, top-three mean, and top-five median “significantly reduce neighbor error in all 12 conditions.” The count is reproducible, but nine of the 36 improvements are floating-point-zero effects:

- `results/phase6_analysis/paired_seed_tests.csv:2-12` contains nine zero-force-noise improvements for the three order-statistic aggregators, with absolute paired differences between `6.81e-18` and `1.60e-17`.
- The remaining 27 improvements occur under nonzero force noise: 3 aggregators × 9 noisy conditions.
- `docs/phase6/results_report.md:22` explicitly says the zero-noise improvements are machine-precision artifacts and are not interpreted as practical gains; the final manuscript drops that caveat.

The 36-improvement/12-degradation count should be retained only with the qualification “27 improvements under nonzero force noise plus nine numerical zero-noise differences,” or the practical summary should emphasize 27/12 and relegate the full 36/12 table to a caveat.

#### P1-4. The final package README advertises absent files

`docs/final/README.md:9-11` lists `artifact_manifest.md` and `reproduction_check.md` as main package files. At review start, `docs/final/` contained only `paper.md`, `README.md`, and `references.bib`; both advertised files were absent.

This is a package-completeness blocker for submission even though the six figure links in `paper.md` all resolve. Create the two files or remove the claims and provide the missing artifact/reproduction map elsewhere.

### P2 — recommended corrections; they do not reverse the scientific conclusions

#### P2-1. The methods sentence incorrectly says all experiments use the 54-block tower

`docs/final/paper.md:124` says, “All experiments use MuJoCo 4.1.0 and a deterministic 54-block Jenga tower.” The graph enumeration is pure synthetic graph analysis (`scripts/phase4_graph_enumeration.py:48-93`), and the controlled two-body model is not a Jenga tower (`scripts/phase3_two_block_mixing.py:31-48`). Change this to “All Jenga experiments use …” or equivalent.

#### P2-2. Phase-5 machine-precision numbers are stale after the fresh-seed rerun

`docs/final/paper.md:200`, `docs/phase5/results_report.md:25-26`, `docs/phase5/preregistration.md:73`, and `docs/phase5/publication_readiness.md:9` report speed-only mean neighbor MAE `8.24e-17` and maximum geometric configuration MAE `1.75e-16`.

Independent reconstruction from the current `results/phase5_contact_generalization.jsonl.gz` gives:

- configuration-unweighted speed-only MAE: `8.180001928572532e-17`;
- neighbor-episode-weighted speed-only MAE: `8.047506353545018e-17`;
- maximum speed-only configuration MAE: `1.0352079553937271e-16`;
- maximum geometric anchor configuration MAE: `1.8156772381890582e-16`.

The maximum speed-only value rounds correctly to `1.04e-16`, and the geometric maximum is visible at `results/phase5_analysis/target_summary.csv:19,23`. The `8.24e-17` and `1.75e-16` values appear to be pre-rerun residues. This is scientifically immaterial at machine precision but should be corrected for exact reproducibility.

#### P2-3. Phase-6 coverage wording and H6-2 disposition are overbroad

`docs/final/paper.md:220` says q95 coverage with contact dropout ranges from about 94.4% to 95.0%. That range is correct for **nonzero force noise**: the current minimum and maximum are `0.943750` and `0.950694`. With zero force noise, q95 coverage is `0.999722` and `0.998750` at 5% and 10% dropout (`results/phase6_analysis/condition_summary.csv:8,13`). Add “under nonzero force noise.”

`docs/phase6/results_report.md:40` marks H6-2 supported, including “coverage does not improve.” That is not universal for `stable5_max`: at 1% force noise, max-rule target coverage rises from `0.976528` to `0.977083` to `0.980972` as dropout increases (`results/phase6_analysis/condition_summary.csv:19,24,29`). The final manuscript avoids this universal H6-2 statement, but the phase report should narrow it to the aggregators/conditions where the direction holds.

#### P2-4. Phase-6 status documents are stale

`docs/phase6/results_report.md:3` says independent review is pending, and `docs/phase6/publication_readiness.md:3,15-19` says independent review and freeze are pending. However, `docs/phase6/freeze_manifest.json` exists and `scripts/verify_phase6.py` reports 37 files with zero mismatches. Update the status after incorporating this review; this is documentation drift, not a numerical defect.

#### P2-5. The initial Phase-4 Jenga count is ambiguous

`docs/final/paper.md:144,190` refers to 24 initial probes. The raw `results/phase4_contact_trace_audit.jsonl` contains 48 records: 24 seeds under each of two mixing rules. `results/phase4_analysis/contact_trace_summary.csv` correctly has `n=24` per rule. Say “24 seeds per mixing rule (48 probe runs)” to avoid a count challenge.

#### P2-6. Phase-5 should be framed explicitly as a dropout audit, not a fair test of possible noise-filter benefit

The Phase-5 reference set is fixed to speed-selected neighbors, and the online detectors only remove points from that set (`scripts/phase5_analyze.py:32-44`). In the noiseless data, speed-only selected-value errors are already at machine precision (`results/phase5_analysis/detector_summary.csv`, speed rows). Therefore the online filters cannot improve the selected-value error; their primary-endpoint degradation is necessarily the prescribed dropout penalty.

The manuscript mostly explains this correctly at `docs/final/paper.md:202-204`, but `docs/phase5/results_report.md:45` says H5-O1 is “rejected.” A more precise disposition is: no benefit was observed in a design that audits conservative selection/dropout on noiseless traces; Phase-6, not Phase-5, is the relevant test of whether stability selection can help under noise.

### P3 — optional polish

#### P3-1. One bibliography entry is unused in the body

`docs/final/references.bib:22-32` and `docs/final/paper.md:333` include Stewart (2000), but “Stewart” does not occur in the manuscript body before the reference list. Either cite it where friction/contact complementarity is discussed or remove it. The other 19 entries correspond to body citations, and the cited prior-work categories match the claims.

#### P3-2. Figure 1 plots gauge-dependent MAE for unidentifiable cells

`scripts/phase4_plot_results.py:32-44` plots target-friction MAE for every geometric cell, including unanchored chain/star/disconnected cases whose estimates are gauge choices. The caption at `docs/final/paper.md:182-184` is broadly correct, but the figure would be clearer if unidentifiable cells were marked “gauge/not recovery” rather than presented with ordinary MAE bars.

## Claims independently confirmed

1. **Central question and contribution:** `paper.md:18-41,250-262` consistently asks what a probe identifies and separates observation semantics, structural identifiability, practical estimability, and decision relevance. The contribution is not framed as a new incidence theorem or general friction law.
2. **Graph identifiability:** `paper.md:24,61,83-89,258-262` correctly identifies the unsigned-incidence rank result as standard. The exhaustive artifact has 33,860 graphs and zero mismatches across the three anchor conditions.
3. **Pyramidal L1 and synchronization:** `jengalab/phase4/contact_observables.py:21-40` and `jengalab/phase4/contact_trace.py:91-127` implement `mj_forward` synchronization and the L1/L2 cone branch. The controlled cone summary has pyramidal L1 and elliptic L2 equal to 0.5 in all summarized snapshots.
4. **No-oracle detector path:** `scripts/phase5_contact_generalization.py:63-111` computes detectors from `ContactTracePoint` observables before evaluation against `neighbor_expected`; oracle values are stored separately at `:145-151`. Phase-6 recomputes ratios from force components rather than consuming `effective_friction` (`jengalab/phase6/noise_aggregation.py:65-95`).
5. **Phase-5 counts:** independent reconstruction gives primary `0 improvement / 8 degradation / 28 inconclusive` and secondary `0 / 6 / 30`; every significant degradation is target 52. Dropout range is `2.7027%`–`27.4510%`, with unweighted configuration×detector mean `10.8456%`.
6. **Phase-6 counts and model:** the noise code implements independent mean-one lognormal multipliers with the requested CVs and independent contact-time-point dropout. The current 48-comparison table reproduces exactly as 36 improvements and 12 degradations, with 24 seed pairs per comparison. The q95 bias–coverage tradeoff and absence of a guaranteed bound are accurately described for nonzero force noise.
7. **Decision relevance:** the corrected test counts reproduce as anchor `9/24` successes and 7 safety violations, no-probe `7/24` and 10, oracle `4/24` and 8; no Holm-significant success or safety benefit is claimed. The common-state safety effect and non-confirmed success ranking also reproduce.
8. **Limitations and figures:** `paper.md:297-309` honestly limits the work to one MuJoCo version, one construction, top-layer long-axis pyramidal probes, synthetic noise, and an exploratory decision rerun. All six figure links resolve, and the Phase-5/6 figures match the reported qualitative patterns.

## Read-only validation log

- `scripts/verify_phase4.py`: **103 files, 0 mismatches**.
- `scripts/verify_phase5.py`: **49 files, 0 mismatches**.
- `scripts/verify_phase6.py`: **37 files, 0 mismatches**.
- Full test suite with bytecode and pytest cache writes disabled: **123 passed in 98.42 s**.
- Phase-5 raw reconstruction: **288 probes, 12 configurations, 24 seeds, 442,101 contact points, 0 safety violations, 0 collapses**; paired CSVs matched exactly.
- Phase-6 raw reconstruction: **288 confirmatory probes, 12 configurations, 24 seeds, 420,003 contact points**; 25,920 seed-summary rows and 1,296,000 target-trial rows; paired effects, p-values, Holm p-values, and directions matched the saved CSV exactly.
- Figure-link check: **6/6 present**.
- Bibliographic spot checks found no claim mismatch, but exhaustive DOI metadata verification was not possible because network/DOI resolution failed for 15 of 16 DOI lookups. This review therefore does not independently certify every bibliographic field.

## Final readiness decision

- **Researcher/methodological review:** **Ready, with this report attached.** The core scientific narrative is coherent, the standard-theory boundary is explicit, and the main empirical counts are reproducible.
- **Conference/journal submission:** **Not ready until P1-1 through P1-4 are resolved.** P2 items should be corrected in the same pass; P3 items are optional polish.
