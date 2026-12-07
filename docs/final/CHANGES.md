# Change notes — final manuscript visual enhancement

**Date:** 2026-12-07
**Scope:** `docs/final/` only. No protected path was written to.

---

## 1. What was wrong with the PDF

`docs/final/paper.md` referenced six figures, but `docs/final/paper.pdf`
contained **zero embedded images**. This was independently verified before any
change was made:

```
$ python -c "import pymupdf; d=pymupdf.open('docs/final/paper.pdf'); \
    print(sum(len(p.get_images(full=True)) for p in d))"
0
```

**Root cause.** Python-Markdown renders `![alt](src)` as `<p><img ...></p>`, so
the `<img>` element is never a top-level child of the document. The existing
`scripts/render_final_pdf.py` walks only `soup.children` and handles a bare
`node.name == "img"`. Every figure therefore fell through to the `<p>` branch,
where `inline_markup(node)` returned an empty string and the paragraph was
skipped by `if not text: continue`. Confirmed directly:

```
top-level <img> count: 0
all <img> count: 6
NESTED: <p><img alt="Figure 1. ..." src="../../results/phase4_figures/graph_identifiability.png"/></p>
...
```

**Fix.** A manuscript-specific renderer, `docs/final/render_paper_pdf.py`, now
handles `<p><img></p>`, keeps each figure together with its caption, understands
display math and nested `\frac`/`\sqrt`, sizes figures to the column, and prints
a build report listing every image it placed. `scripts/render_final_pdf.py` was
**not** modified.

Three further defects were found while inspecting the rendered pages and fixed in
the new renderer:

| Defect | Cause | Fix |
|---|---|---|
| Unordered lists rendered with numeric markers `1, 1, 1, …` | `ListFlowable` received `start="1"` together with `bulletType="bullet"` and fell back to numbering | `start` is now passed only for ordered lists |
| References were justified at 9.3 pt body size instead of the 8 pt hanging-indent Reference style | The reference list is authored as `1. … 2. …`, so Markdown emits an `<ol>` and it took the list branch | `list_flowable` now takes a `references` flag and applies the Reference style |
| A near-empty last page containing only reference 20 | The two defects above inflated the reference block | Both fixed; the document is now 18 pages with no orphan page |

The same `KeepTogether` aliasing bug that emptied every figure group in the old
renderer (`KeepTogether(pending_figure)` followed by `pending_figure.clear()`)
is avoided by passing a copy.

---

## 2. New figure system

Twelve figures replace the previous six. Five are new concept/mechanism figures,
four are redesigns, and four fill result sections that previously had no figure
at all. Full design rationale is in `figure_plan.md`.

| Fig | File | Status | Manuscript position |
|---|---|---|---|
| 1 | `fig01_measurement_framework` | new | §1.2 |
| 2 | `fig02_contact_mechanism` | new | §3.3 |
| 3 | `fig03_measurement_regimes` | new | §3.4 |
| 4 | `fig04_simulation_environment` | new | §4.1 |
| 5 | `fig05_measurement_pipeline` | new | §4.2 |
| 6 | `fig06_mixing_task_safety` | new | §5.1 |
| 7 | `fig07_graph_identifiability` | redesign | §5.2 |
| 8 | `fig08_practical_identifiability` | new | §5.2 |
| 9 | `fig09_cone_scalar` | redesign | §5.3 |
| 10 | `fig10_phase5_generalization_dropout` | redesign, merges old Figs 3 + 4 | §5.4 |
| 11 | `fig11_phase6_noise_coverage` | redesign, merges old Figs 5 + 6 | §5.5 |
| 12 | `fig12_decision_relevance` | new | §5.6 |

**Result sections that previously had no figure:** §5.1 (mixing semantics and
task safety), §5.2 second half (practical identifiability), §5.3 (noise fragility
of exact recovery) and §5.6 (decision relevance).

Every figure is exported as **SVG** (text preserved as text, editable), **PDF**
(vector, Type 42 fonts) and **PNG** (300 dpi, consumed by the renderer). All
plotting code is in `docs/final/figures/src/`; `build_all_figures.py` rebuilds
everything.

**Data provenance.** `extract_figure_data.py` opens `results/` in read mode and
writes only to `docs/final/figures/data/`. The four derived tables are:

| File | Derived from | Used by |
|---|---|---|
| `fig02_probe_actions.csv` | `results/phase4_contact_trace_audit.jsonl` → `metadata.action`, `observable.probe` | Figure 4d |
| `fig03_fig05_contact_traces.csv` | same file → `oracle.traces` (seed 44001, max rule) | Figure 2c |
| `fig09_seed44007_contact.csv` | same file (seed 44007, max rule, block 52) | Figure 9b |
| `fig05_contact_census.csv` | same file, per-probe contact census | Figure 3a |

The contact-trace selection rule is declared in the script, not tuned: the
*saturated* contact is the one with the most trace points whose maximum
pyramidal L1 ratio reaches the theoretical mixed friction to within 1e-12; the
*stick* contact is the one with the most trace points whose maximum ratio stays
below 98 % of it. All other panels read the frozen analysis CSVs directly.

**One derived statistic was added.** Figure 6a shows Wilson 95 % score intervals
for the per-rule episode rates. These are a deterministic function of the
recorded counts (`12/48`, `29/48`, …) and are labelled as such in the figure and
caption. No other statistic was computed that is not already in a frozen
artifact.

---

## 3. MuJoCo screenshot — slot filled

**Figure 4 panel (c) now carries a real MuJoCo render** of the settled initial
state. It is produced by `docs/final/figures/src/capture_mujoco_tower.py`, which
builds the environment from `jengalab.simulation.JengaEnvironment`, resets to
seed 0, settles for 1.0 s — the same default `scripts/run_benchmark.py` uses —
and renders offscreen with MuJoCo 4.1.0 at 1720 x 2400 px.

No new experiment was run and no result file was read or written: the capture
touches only `docs/final/figures/`. The script refuses to publish a frame if the
tower is not at rest. Measured state of the captured frame: residual speed
1.51e-6 m/s, 624 active contacts, maximum tilt 0.004 deg, 0 fallen blocks,
tower height 0.2675 m.

Two deviations from a plain viewer screenshot, both recorded in
`MUJOCO_SCREENSHOT_GUIDE.md`:

1. The headlight is raised from the default (diffuse 0.4, ambient 0.1) to
   (0.90, 0.15). The MJCF declares one downward light, so with the default
   headlight every vertical face renders almost black and the layer boundaries
   are unreadable at print size. `vis.headlight` is a `<visual>` rendering
   setting; geometry, mass, friction, contacts, solver and integrator are
   untouched.
2. Target block 51 is tinted blue and anchor 48 green, matching the colour key
   already used by Figure 4a. This is a geom material override applied before
   rendering, not an overlay. `mujoco_tower_plain.png` is the identical frame
   with the model's own wood colours.

---

## 4. Contradictions and observations found

These are **reported, not silently fixed**. No research result or experimental
record was altered.

### 4.1 The PDF validation claim in two frozen documents was false — now corrected

| Document | Original claim | Verified state |
|---|---|---|
| `docs/final/reproduction_check.md` | "PDF validation \| 12 pages; 6 figures embedded" | The 2026-12-05 `paper.pdf` had **0** embedded images |
| `docs/final/artifact_manifest.md` | "Rendered paper \| `docs/final/paper.pdf` \| 12-page PDF with six embedded figures" | same |

Both documents also state "Final manuscript figure links \| 6/6 resolve", which
**is** true: the six Markdown links resolved to real files. The failure was
purely in the renderer. The link check appears to have been mistaken for an
embedding check.

**Corrected on 2026-12-07 at the author's request.** Both documents now state
the verified finding and carry a dated correction note that preserves the
original claim rather than silently rewriting it. `artifact_manifest.md` also
records that the six phase figures are retained but no longer referenced by the
manuscript, and that `scripts/render_final_pdf.py` is superseded for the
manuscript by `docs/final/render_paper_pdf.py`.

Both files are hash-frozen in `docs/final/freeze_manifest.json`, so
`scripts/verify_final.py` now reports four mismatches: `paper.md` and
`paper.pdf` (changed by the figure rebuild) plus these two documents. The
manifest was deliberately **not** refreshed — see section 7.

### 4.2 `plateau5` and `stable5` produce identical selections on all 12 Phase-5 configurations

`results/phase5_analysis/detector_summary.csv` shows identical `n_episodes`,
`mae` and `dropout_rate` for `plateau5` and `stable5` in every one of the 12
target × direction × rule cells. Reading
`jengalab/phase5/online_saturation.py` explains it: after the review repair both
use an independent 5-sample window, `stable5` requiring rolling CV ≤ 0.01 and
`plateau5` requiring range ≤ 1e-3. On saturated contacts the ratio sits at the
cone boundary to machine precision, so both criteria fire together. `stable10`
differs because it needs 10 samples.

This is consistent with the data and is not a numerical defect, but §4.4 of the
manuscript describes the two as distinct detectors without noting that they
coincide on this dataset. The author may wish to say so.

### 4.3 The `disconnected` graph family is never identifiable, even with an anchor

`results/phase4_analysis/graph_summary.csv` gives `structural_rate = 0.0` for
`disconnected` in both the anchored and unanchored geometric cells. This is
correct — the family is two separate bipartite components and
`scripts/phase4_graph_synthetic.py` anchors only node 1 — and it is the cleanest
illustration of the "each bipartite component needs its own anchor" rule.
Figure 7 panel (b) now shows it explicitly rather than leaving the reader to
infer it.

### 4.4 No other contradiction found

The manuscript's numeric claims were cross-checked against the frozen analysis
tables for every figure: 33,860 graphs, 24/24 coverage per rule, 1.78e-16 anchor
recovery, 8.18e-17 speed-only neighbour MAE, 29/2/1 and 26/26 practical
identifiability counts, 0/8/28 and 0/6/30 Phase-5 detector counts, 36/12 with
the nine zero-noise caveat, q95 coverage 94.4 %–95.0 % under nonzero force
noise, 48-seed common-state counts, and the corrected decision counts. All
reproduce. The seed-44007 counterexample reproduces exactly (pyramidal L1
0.6389095, Euclidean 0.5519231).

---

## 5. Files added

```text
docs/final/figure_plan.md                        new
docs/final/CHANGES.md                            new (this file)
docs/final/MUJOCO_SCREENSHOT_GUIDE.md            new
docs/final/render_paper_pdf.py                   new
docs/final/figures/fig01..fig12  (svg/pdf/png)   new, 36 files
docs/final/figures/data/*.csv                    new, 4 derived tables
docs/final/figures/src/*.py                      new, 16 modules
docs/final/figures/mujoco_tower.png              new, real MuJoCo render (Figure 4c)
docs/final/figures/mujoco_tower_plain.png        new, same frame untinted
```

## 6. Files modified

| File | Change |
|---|---|
| `docs/final/paper.md` | Six old figure references replaced by twelve new ones, each with a caption; the Figure 4 caption now describes panel (c) as a real render. **No body text, no number, no claim and no reference entry was changed.** |
| `docs/final/paper.pdf` | Regenerated from the updated `paper.md`. |
| `docs/final/figure_plan.md` | Figure 4 entry and the screenshot section updated for the filled slot. |
| `docs/final/MUJOCO_SCREENSHOT_GUIDE.md` | Rewritten: the slot is filled, with the capture specification and both deviations. |
| `docs/final/reproduction_check.md` | False "6 figures embedded" claim corrected, with a dated note preserving the original. |
| `docs/final/artifact_manifest.md` | Manuscript and figure counts corrected, renderer superseded, phase figures marked retained but unreferenced. |

## 7. Files deliberately not touched

`results/**`, `docs/phase2/**` … `docs/phase6/**`, `jengalab/**`, `scripts/**`,
`tests/**`, `configs/**`, `artifacts/**`, `docs/final/references.bib`,
`docs/final/freeze_manifest.json`, `docs/final/adversarial_review.md`,
`docs/final/adversarial_review_resolution.md`, `docs/final/README.md`, and the
repository `README.md`.

`docs/final/freeze_manifest.json` is the one file that is now knowingly stale.
It pins hashes for `paper.md`, `paper.pdf`, `reproduction_check.md` and
`artifact_manifest.md`, all four of which changed for the reasons above.
Refreshing a freeze manifest is a research-integrity decision, so it was left
for the author: re-running `scripts/freeze_final.py` would clear all four
mismatches.

## 8. Rebuilding

```powershell
.\.venv\Scripts\python.exe docs/final/figures/src/capture_mujoco_tower.py
.\.venv\Scripts\python.exe docs/final/figures/src/build_all_figures.py
.\.venv\Scripts\python.exe docs/final/render_paper_pdf.py
```

The first line is only needed to re-render Figure 4c; `build_all_figures.py`
picks up whatever is already at `docs/final/figures/mujoco_tower.png`.

## 9. Skill attribution

Two skills were read and followed: **K-Dense AI Scientific Visualization**
(https://github.com/K-Dense-AI/scientific-agent-skills/tree/main/skills/scientific-visualization)
and **Academic Diagram Skill**
(https://github.com/plbbl/academic-diagram-skill). Neither was installed into
this repository; both were used as design guidance only. Per the K-Dense skill's
own instruction, if its guidance materially contributed to the manuscript, the
following should be cited in the software or acknowledgements section:

> Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026).
> Scientific Agent Skills: A Library of Procedural Knowledge for Research
> Agents. arXiv:2609.00065. https://doi.org/10.48550/arXiv.2609.00065

This has **not** been added to `references.bib` or the manuscript reference
list, because doing so would change the frozen bibliography. The author should
decide.
