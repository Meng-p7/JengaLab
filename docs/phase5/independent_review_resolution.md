# Independent Phase-5 repair resolution

Date: 2026-12-05

## Verdict

| Item | Result |
|---|---|
| Original blocker 1: primary pairing unit and neighbor-level secondary analysis | **PASS** |
| Original blocker 2: disjoint pilot/confirmatory seeds and preserved history | **PASS** |
| Original blocker 3: independent 5/10-sample windows and distinguishing regression test | **PASS** |
| Remaining blocking issues | **FAIL** |
| Overall | The three original blockers are resolved, but the package is not yet ready for freeze/publication because the remaining issues below can invalidate reproduction or leave false claims in publication-facing documents. |

## Scope and constraints

This review used the current source, tests, CSVs, raw JSONL/JSONL.gz, and historical artifacts. No git command was run. No code, result, other document, or git state was modified. The only file written is this report. The full test suite was run with bytecode and pytest cache writes disabled.

## Blocker 1 — primary pairing unit and secondary analysis: PASS

### Documentation and implementation

- `docs/phase5/preregistration.md:64-69` explicitly amends the primary unit to the configuration × seed mean neighbor absolute error and justifies it by within-probe neighbor clustering; it retains a neighbor-level secondary analysis.
- `docs/phase5/results_report.md:34-39` and `docs/phase5/paper_addendum.md:21,27` disclose the same primary unit and report the neighbor-level secondary result.
- `scripts/phase5_analyze.py:103-145` implements the primary test by averaging `abs_error` within configuration × seed × detector, then pairing each online detector against speed at the seed level. Every primary row is labeled `seed_mean_neighbor_error`.
- `scripts/phase5_analyze.py:148-179` implements the neighbor-level secondary test using configuration × seed × neighbor episodes. Every secondary row is labeled `neighbor_episode_secondary`.
- `results/phase5_analysis/paired_detector_gain.csv` has 36 rows, all with `n_pairs = 24` and `pairing_unit = seed_mean_neighbor_error`.
- `results/phase5_analysis/paired_neighbor_level_secondary.csv` has 36 rows, all with `pairing_unit = neighbor_episode_secondary`; per-comparison `n_pairs` ranges from 74 to 102.

### Independent raw-data recomputation

I independently reconstructed all four detectors from the 288 current raw probes and their 442,101 stored trace points, then rebuilt neighbor episodes and both Wilcoxon/Holm analysis tables without calling the analysis script.

- Detector `selected_max`, `selected_count`, and `point_count` mismatches against stored raw states: **0**.
- `neighbor_episodes.csv` cell mismatches against the raw reconstruction at absolute tolerance `1e-15`: **0**.
- `paired_detector_gain.csv` cell mismatches against the raw reconstruction at absolute tolerance `1e-15`: **0**.
- `paired_neighbor_level_secondary.csv` cell mismatches against the raw reconstruction at absolute tolerance `1e-15`: **0**.
- Primary directional counts: **0 improvement / 8 degradation / 28 inconclusive**.
- Secondary directional counts: **0 improvement / 6 degradation / 30 inconclusive**.
- All primary and secondary degradations are for target 52.

## Blocker 2 — seed separation and historical preservation: PASS

### Current pilot and confirmatory data

- `results/phase5_pilot.jsonl`: 36 rows, 36 unique configuration/seed keys, seeds **61001–61003**.
- `results/phase5_contact_generalization.jsonl.gz`: 288 rows, 288 unique configuration/seed keys, seeds **61004–61027**.
- Pilot/formal configuration-seed key overlap: **0**.
- Pilot/formal seed overlap: **0**.
- Current pilot and formal metadata both record `online_saturation.py` SHA-256 `33f7d1ef635dde59f6343305553f1f8a6eacd276830cd05f679e7f21cdcaa4f0`, which matches the current source file.
- Current formal raw SHA-256: `8dab2658bb65e1f59035d7ade50de90e10130af54ed6d9ed82d67002220cf2ca`.

### Preserved pre-review artifacts

`results/phase5_history/` contains 16 files: the pre-review pilot and formal raw data, all six pre-review analysis CSVs, the pre-review analysis report and stdout, and all six pre-review figures.

The preserved formal raw file still has seeds **61001–61024**, 288 rows, and the old detector hash `bf70b616c7741a34198edf2e4ad9ef263cf4e9b881605df8f553fe0c7d61281c`. Its SHA-256 is `e05d3e504e992c6b85ec2b85ceb1a4095bec2f5a61751dad03c844b2f75c5356`. The preserved `phase5_analysis_pre_review/paired_detector_gain.csv` still reproduces **0/10/26** and has SHA-256 `3a6816b978b17edda43cff7d5859bc3e6d6d4bf46cf2e2a08308a669219268ef`. Thus the old evidence is retained but separated from the current confirmatory evidence.

### Requested stale-claim scan

No stale `0/10/26` or `61001–61024` formal claim remains in:

- `docs/phase5/preregistration.md`
- `docs/phase5/results_report.md`
- `docs/phase5/paper_addendum.md`
- `docs/phase5/publication_readiness.md`

Those documents now state the current 0/8/28 primary and 0/6/30 secondary results and the 61001–61003 versus 61004–61027 seed partition.

## Blocker 3 — independent windows and regression coverage: PASS

- `jengalab/phase5/online_saturation.py:51-68` maintains separate per-neighbor `deque(maxlen=5)` and `deque(maxlen=10)` windows.
- `stable5` and `plateau5` read only `window5`; `stable10` reads only `window10`.
- `tests/test_phase5_online_saturation.py:54-65` supplies five varying samples followed by five constant samples. At the tenth sample, the 5-sample windows select once for `stable5` and `plateau5`, while the 10-sample window selects zero times for `stable10`. This distinguishes 5-sample from 10-sample behavior.
- Independent reconstruction from all current raw traces found zero stored detector-state mismatches, confirming that the current raw detector states use the repaired windows.

## Test validation

Command:

```text
PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider
```

Result: **118 passed in 93.74s (0:01:33)**.

## Remaining blocking issues

### 1. Reproduction guide can recreate the forbidden overlapping dataset — FAIL

`docs/phase5/README.md:14` still instructs:

```text
scripts/phase5_contact_generalization.py --start-seed 61001 --count 24 --output results/phase5_contact_generalization.jsonl.gz
```

That command generates seeds **61001–61024** and overwrites the current confirmatory raw file, directly reintroducing blocker 2. It must use `--start-seed 61004 --count 24` before the package is considered reproducibly repaired.

### 2. Publication-facing trace-point count is stale — FAIL

The current raw file has **442,101** trace points, both by direct traversal and by the sum of `observable.probe.n_trace_points`. The preserved pre-review raw file has 442,143. However, the current documents still claim 442,143:

- `docs/phase5/results_report.md:10`
- `docs/phase5/paper_addendum.md:7`
- `docs/phase5/publication_readiness.md:8`

These claims must be corrected to 442,101 before publication.

### Additional non-blocking documentation defect

`docs/phase5/results_report.md:59` and `docs/phase5/publication_readiness.md:13,18` still report 117 tests. The current suite has 118 tests because of the new window regression test, and this review observed 118 passing. The documented test count and timing should be updated before freeze.

## Final assessment

The substantive repairs requested in the original independent review are present and independently verified: the seed-level primary estimand is transparent, the neighbor-level secondary analysis is reported, the current pilot and confirmatory seeds are disjoint with old artifacts preserved, and the 5/10-sample windows are correctly separated and regression-tested. The current data reproduce primary **0/8/28** and secondary **0/6/30**, and all **118 tests pass**.

Publication/freeze should nevertheless remain blocked until the README reproduction command and stale publication-facing counts are corrected.
