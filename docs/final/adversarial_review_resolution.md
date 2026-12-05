# Adversarial review resolution re-check

**Date:** 2026-12-05
**Scope:** Re-check of the four original P1 findings and the requested P2/P3 repairs in the final JengaLab package.
**Constraints:** No git commands were run. No code, results, or existing documentation was modified. The only file written is this report.

## Verdict

**PASS — all original P1 items are resolved. PASS — all requested P2/P3 repairs are present in the final manuscript and current phase documents. No remaining blocking issue was found.**

| Item | Result | Exact evidence |
|---|---|---|
| P1-1 stable5_max geometric MAE comparability | **PASS** | `docs/final/paper.md:218` no longer reports a stable5-max geometric MAE beside always-anchored aggregators. It states that stable5-max selects the anchor in only about 1.7% of trials, that its conditional MAE is not comparable, and that it is not used as target-level evidence. `docs/phase6/results_report.md:34` and `docs/final/reproduction_check.md:34` repeat the caveat. |
| P1-2 two-body mixing/formula cone scope | **PASS** | `docs/final/paper.md:188` now says the mixing formulas were checked in a **default-pyramidal** two-body experiment and that cone scalars were validated separately under both pyramidal and elliptic cones. It explicitly notes that the equal-friction cone controls do not distinguish mixing rules. |
| P1-3 Phase-6 36/12 zero-noise caveat | **PASS** | `docs/final/paper.md:216` explicitly separates nine zero-force-noise floating-point improvements from the remaining 27 nonzero-force-noise improvements. The same distinction appears in `docs/phase6/results_report.md:18-22`, `docs/phase6/preregistration.md:69`, `docs/phase6/publication_readiness.md:9`, and `docs/final/reproduction_check.md:32`. |
| P1-4 manifest/reproduction files | **PASS** | `docs/final/artifact_manifest.md` and `docs/final/reproduction_check.md` exist and are listed at `docs/final/README.md:9-11`. All explicit artifact paths/globs in the manifest resolve; all six manuscript figure links resolve; freeze checks and independently reconstructed row counts match the documents. |
| P2-1 all-Jenga wording | **PASS** | `docs/final/paper.md:124` now begins “All Jenga experiments use MuJoCo 4.1.0…” rather than applying the tower statement to graph enumeration and two-body controls. |
| P2-2 Phase-5 machine-precision values | **PASS** | `docs/final/paper.md:200`, `docs/phase5/results_report.md:25-26`, `docs/phase5/preregistration.md:73`, and `docs/phase5/publication_readiness.md:9` now use `8.18e-17`, `1.04e-16`, and `1.82e-16`. Raw reconstruction gives configuration-unweighted speed MAE `8.180001928572532e-17`, maximum speed configuration MAE `1.0352079553937271e-16`, and maximum geometric configuration MAE `1.8156772381890582e-16`. |
| P2-3 q95 coverage qualifier | **PASS** | `docs/final/paper.md:220` qualifies the 94.4%–95.0% range with “Under nonzero force noise.” Confirmatory q95 coverage over the six nonzero-noise/dropout cells is exactly `0.9437500000000001` to `0.9506944444444445`. |
| P2-3 H6-2 narrowed | **PASS** | `docs/phase6/results_report.md:39` changes H6-2 to partial support and explicitly excludes a universal coverage claim because stable5_max coverage rises slightly at 1% force noise. `docs/phase6/preregistration.md:72` records “H6-2 部分支持.” |
| P2-4 Phase-6 status/freeze | **PASS** | `docs/phase6/results_report.md:3` and `docs/phase6/publication_readiness.md:3,17-18` now state that the final review repairs and freeze are complete. `docs/phase6/freeze_manifest.json:4` has `"status": "frozen"`; `scripts/verify_phase6.py` reports 37 files and zero mismatches. |
| P2-5 24 seeds per rule wording | **PASS** | `docs/final/paper.md:144` says “24 fresh seeds per mixing rule (48 probe runs),” and `:190` says “all 24 seeds per mixing rule (48 probe runs).” The raw Phase-4 audit contains 48 records: 24 max and 24 geometric, with 24 distinct seeds per rule. |
| P2-6 Phase-5 framed as dropout audit | **PASS** | `docs/phase5/results_report.md:45` explicitly says the experiment is a selection/dropout audit, not a fair test of filtering benefit under noise, and assigns the noise-benefit question to Phase-6. `docs/phase5/preregistration.md:74` and `docs/final/paper.md:202-204` are consistent. |
| P3-1 Stewart cited | **PASS** | Stewart (2000) is cited in the body at `docs/final/paper.md:47`; the reference remains at `:333` and `docs/final/references.bib:22-32`. |
| P3-2 Figure 1 gauge caveat | **PASS** | `docs/final/paper.md:184` explicitly states that MAE bars for unidentifiable cells are gauge-dependent diagnostics, not recovery evidence. |

## Independent verification evidence

### Phase 6

Read-only reconstruction of `results/phase6_analysis/paired_seed_tests.csv` gave:

- 48 comparisons, all with `n_pairs = 24`.
- 36 improvements and 12 degradations.
- Exactly nine improvements at zero force noise, all for `q95`, `top3_mean`, and `top5_median`; their absolute paired differences range from `8.647917772832528e-18` to `7.033207446222662e-17`.
- The other 27 improvements occur at nonzero force noise: nine at each of 1%, 5%, and 10%.

For the six confirmatory geometric configurations at 10% force noise and no dropout, `results/phase6_analysis/config_summary.csv` gives stable5-max anchor-selection rates from `0.0100` to `0.020833333333333332`, mean `0.016805555555555556`. The six conditional geometric MAEs have unweighted mean `0.1561080953953346`; the manuscript correctly omits that conditional value from the comparable aggregator list. Max, q95, top3_mean, and top5_median each have anchor-selection rate `1.0` in those configurations.

For H6-2, confirmatory stable5-max coverage at 1% force noise is `0.9765277777777778`, `0.9770833333333333`, and `0.9809722222222221` at 0%, 5%, and 10% dropout, respectively.

### Phase 5

Raw reconstruction from `results/phase5_contact_generalization.jsonl.gz` gave 288 probes, 24 seeds, and 12 target-direction-rule configurations. The saved analysis reproduces:

- configuration-unweighted speed-only neighbor MAE: `8.180001928572532e-17`;
- maximum speed-only configuration MAE: `1.0352079553937271e-16`;
- maximum geometric anchor configuration MAE: `1.8156772381890582e-16`.

The detector design is a fixed speed-selected reference set with online filters only deleting points (`scripts/phase5_analyze.py:32-44`), supporting the dropout-audit framing.

### Package integrity

- Phase-3 freeze: 29 files, zero mismatches using the manifest's raw-byte SHA-256 rule.
- `scripts/verify_phase4.py`: 103 files, zero mismatches.
- `scripts/verify_phase5.py`: 49 files, zero mismatches.
- `scripts/verify_phase6.py`: 37 files, zero mismatches.
- Full test suite with bytecode and pytest cache writes disabled: **123 passed in 100.77 s**.
- Final manuscript figure links: **6/6 resolve**.
- Bibliography: **20 unique entries**; Stewart is now used in the body.
- Artifact row checks: 288 Phase-5 probes; 288 Phase-6 confirmatory traces; 1,296,000 Phase-6 target-trial data rows; 25,920 Phase-6 seed-summary data rows; 33,860 graph-enumeration rows.
- All explicit paths and globs in `docs/final/artifact_manifest.md` resolve, including the Phase-5 review-resolution file and all listed reproduction entry points.

## Remaining issues

**No blocking issue remains for the reviewed final package.**

Non-blocking historical residue: `docs/research_log.md:197` still contains the old geometric value `1.75e-16`. It is a historical research log, not one of the four documents named in P2-2, the final manuscript, or a current Phase-5 status document. The corrected value `1.82e-16` is present everywhere requested. Repository-wide historical-number cleanup could be done separately, but it does not reopen P2-2 or block submission.
