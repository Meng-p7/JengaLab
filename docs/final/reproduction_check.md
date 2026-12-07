# Final reproduction and statistical check

Date: 2026-12-05

## Freeze integrity

| Check | Result |
|---|---|
| Phase-3 manifest (29 files) | 0 mismatch |
| `scripts/verify_phase4.py` | 103 files, 0 mismatch |
| `scripts/verify_phase5.py` | 49 files, 0 mismatch |
| `scripts/verify_phase6.py` | 37 files, 0 mismatch |
| `scripts/verify_final.py` | 17 files, 0 mismatch |
| Final manuscript figure links | 12/12 resolve |
| PDF validation | 19 pages; 12 figures embedded; references start on page 18 with no figures on reference pages; text extraction and page renders checked |
| Bibliography | 20 unique entries |

> **Correction, 2026-12-07.** This table originally recorded "6 figures embedded"
> on the PDF validation row. That claim was wrong: the 2026-12-05 `paper.pdf`
> contained **zero** embedded images. Python-Markdown wraps `![alt](src)` in
> `<p><img></p>`, and `scripts/render_final_pdf.py` only looked for top-level
> `<img>` elements, so all six figures were silently dropped while the build
> still reported success. The "6/6 resolve" figure-link check above was and
> remains correct — it verifies that the Markdown links point at existing files,
> not that the images reach the PDF. The manuscript now uses a
> manuscript-specific renderer at `docs/final/render_paper_pdf.py`; the current
> `paper.pdf` is 19 pages with 12 embedded figures and 12 captions. A later LaTeX float fix inserted `\clearpage` before the bibliography, so Figure 12 remains on page 17 and references start on page 18 without figures.

## Pipeline execution

| Pipeline | Last complete execution |
|---|---|
| Phase-4 `reproduce_phase4.py` | 109 passed in 70.74 s at Phase-4 freeze |
| Phase-5 `reproduce_phase5.py` | 118 passed in 92.74 s after seed/window repair |
| Phase-6 50-replicate experiment | 432 probes processed; 1,296,000 target trials |
| Final full test suite | 123 passed in 93.01 s |
| Final adversarial review test run | 123 passed in 98.42 s |

The total entry point `scripts/reproduce_final.py` chains the Phase-3 two-body script and the Phase-4/5/6 pipelines. It was not rerun end-to-end after final documentation edits because each constituent pipeline had already completed and the final pass was restricted to documentation repairs.

## Independently reconstructed statistics

- Phase-5 primary: 0 improvement / 8 degradation / 28 inconclusive.
- Phase-5 neighbor-level secondary: 0 / 6 / 30.
- Phase-6 full table: 36 improvement / 12 degradation; nine improvements are zero-noise numerical effects, leaving 27 nonzero-noise improvements.
- Phase-6 q95 coverage under nonzero force noise plus dropout: approximately 94.4%–95.0%.
- Phase-6 stable5-max anchor selection at 10% force noise: approximately 1.7%; conditional geometric MAE is not used as comparable target-level evidence.
- Common-state max–min safety difference: +47.9 percentage points, Holm p=0.0024; success difference not significant.
- Corrected decision test: no Holm-significant success or safety benefit.

## Review disposition

The final adversarial review initially identified four P1 issues: conditional stable5 geometric MAE, overbroad two-body cone/mixing wording, omitted zero-noise caveat, and missing package files. All four were repaired. P2 documentation corrections were applied in the same pass. The review report is preserved at `docs/final/adversarial_review.md`.

## Known packaging warnings

- `results/phase4_contact_trace_audit.jsonl` is approximately 63.6 MB.
- Phase-5 current/history compressed traces are approximately 53.9 MB each.
- Phase-6 compressed traces/trials exceed GitHub's recommended 50 MB size.

All were pushed successfully and are below GitHub's hard file-size limit. Git LFS or external archival storage is recommended for long-term distribution.
