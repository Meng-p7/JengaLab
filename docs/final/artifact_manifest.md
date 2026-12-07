# Final artifact manifest

## Manuscript

| Artifact | Path | Status |
|---|---|---|
| Main manuscript | `docs/final/paper.md` | Complete draft with twelve figures |
| Rendered paper | `docs/final/paper.pdf` | 19-page PDF with twelve embedded figures; references start on page 18 |
| PDF renderer | `scripts/render_final_pdf.py` | Markdown/ReportLab build script; superseded for the manuscript |
| Manuscript renderer | `docs/final/render_paper_pdf.py` | Builds `paper.pdf`; fixes the dropped-image defect |
| PDF dependencies | `requirements-pdf.txt` | Local Python dependencies |
| Bibliography | `docs/final/references.bib` | 20 verified references |
| Package guide | `docs/final/README.md` | This package |
| Adversarial review | `docs/final/adversarial_review.md` | Independent review; P1/P2 repairs incorporated |
| Reproduction check | `docs/final/reproduction_check.md` | Final verification record |

## Code

| Component | Paths | Purpose |
|---|---|---|
| Phase-3 mixing/inference | `jengalab/phase3/`, `scripts/phase3_*.py` | Historical mixing semantics and inference; frozen |
| Phase-4 graph/contact audit | `jengalab/phase4/`, `scripts/phase4_*.py` | Graph identifiability, feasible sets, cone-aware traces; frozen |
| Phase-5 generalization | `jengalab/phase5/`, `scripts/phase5_*.py` | Multi-target/direction/anchor audit and causal detectors; frozen |
| Phase-6 noise/dropout | `jengalab/phase6/`, `scripts/phase6_*.py` | Force-noise injection, dropout, robust aggregation; frozen |
| Tests | `tests/test_phase3_*`, `tests/test_phase4_*`, `tests/test_phase5_*`, `tests/test_phase6_*` | Unit, artifact, and regression coverage |

## Raw data and analysis

| Evidence | Paths | Notes |
|---|---|---|
| Phase-3 raw mixing/inference | `results/phase3_*.jsonl`, `results/phase3_*_analysis/` | Historical frozen evidence |
| Phase-4 raw graphs/contacts/tasks | `results/phase4_*.jsonl`, `results/phase4_analysis/` | 33,860-graph enumeration, contact traces, common-state and decision data |
| Phase-5 raw generalization | `results/phase5_contact_generalization.jsonl.gz`, `results/phase5_pilot.jsonl`, `results/phase5_analysis/` | 288 confirmatory probes; pilot seeds disjoint |
| Phase-5 review history | `results/phase5_history/` | Preserved pre-review artifacts; not confirmatory |
| Phase-6 raw traces | `results/phase6_contact_traces.jsonl.gz` | 288 confirmatory probes |
| Phase-6 noise trials | `results/phase6_noise/` | 1,296,000 target trials plus neighbor/seed summaries |
| Phase-6 analysis | `results/phase6_analysis/` | 48 paired tests and condition/config summaries |
| Phase-6 review history | `results/phase6_history/` | Preserved pre-schema-fix artifacts; not confirmatory |

## Figures

The final manuscript uses the twelve-figure system in `docs/final/figures/`,
built by `docs/final/figures/src/build_all_figures.py`. Every figure is
exported as editable SVG, vector PDF and 300 dpi PNG. Figure 4c is a real
MuJoCo render of the settled initial state, produced by
`docs/final/figures/src/capture_mujoco_tower.py`.

The six phase figures below are frozen phase artifacts. They are retained and
still verified by their phase manifests, but the final manuscript no longer
references them.

- `results/phase4_figures/graph_identifiability.png`
- `results/phase4_figures/saturated_recovery.png`
- `results/phase5_figures/speed_generalization.png`
- `results/phase5_figures/online_detector_dropout.png`
- `results/phase6_figures/neighbor_error_noise.png`
- `results/phase6_figures/max_coverage_noise.png`

SVG versions are stored beside each PNG.

> **Correction, 2026-12-07.** This manifest previously described `paper.pdf` as
> a "12-page PDF with six embedded figures". The 2026-12-05 file embedded no
> images at all; see the correction note in `docs/final/reproduction_check.md`.

## Reviews and freezes

| Phase | Review | Freeze | Files | Hash check |
|---|---|---|---:|---|
| Phase-3 | `docs/phase4/phase3_erratum.md` | `docs/phase3/freeze_manifest.json` | 29 | 0 mismatch |
| Phase-4 | theory, reproducibility, simulator, publication, final audits | `docs/phase4/freeze_manifest.json` | 103 | 0 mismatch |
| Phase-5 | `docs/phase5/independent_review.md`, `independent_review_resolution.md` | `docs/phase5/freeze_manifest.json` | 49 | 0 mismatch |
| Phase-6 | final adversarial review in `docs/final/adversarial_review.md` | `docs/phase6/freeze_manifest.json` | 37 | 0 mismatch |
| Final package | `docs/final/adversarial_review_resolution.md` | `docs/final/freeze_manifest.json` | 17 | 0 mismatch |

## Reproduction

```powershell
.\.venv\Scripts\python.exe scripts\reproduce_phase4.py
.\.venv\Scripts\python.exe scripts\reproduce_phase5.py
.\.venv\Scripts\python.exe scripts\reproduce_phase6.py
.\.venv\Scripts\python.exe -m pytest -q
```

The Phase-3 two-body mixing script remains available at `scripts/phase3_two_block_mixing.py`; its frozen outputs are verified by the Phase-3 manifest.

## Known non-blocking packaging issue

Two compressed raw artifacts exceed GitHub's recommended 50 MB file size (Phase-5 current/history and Phase-6 traces/trials). They are below GitHub's hard limit and were pushed successfully, but Git LFS or external archival storage would be preferable for long-term distribution.
