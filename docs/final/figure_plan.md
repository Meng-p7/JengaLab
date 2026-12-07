# Figure plan — *What Does a Friction Probe Identify?*

**Scope.** This plan covers the complete illustration system for `docs/final/paper.md`.
It is derived from the manuscript text, the Phase 3–6 result reports, and the frozen
analysis artifacts. It does **not** propose new experiments and does **not** alter any
result. Every quantitative panel is drawn from an existing file under `results/`.

**Design authority.** Two skills were read and followed:

- *K-Dense AI Scientific Visualization* — honest encoding, named uncertainty intervals with
  `n` and the unit of replication, colour used redundantly with marker/line style, no dual
  axes, log axes labelled with their base, explicit export with provenance, and inspection
  of the delivered files rather than of the plotting defaults.
- *Academic Diagram Skill* — concept and mechanism figures are built as editable vector
  objects with shared position/spacing/colour parameters, concise labels, restrained
  colour (one hue per role), arrows that start and end on real object boundaries, and a
  mandatory render → inspect → revise → re-render loop.

---

## 1. Diagnosis of the current figure set

| Current figure | Problem | Decision |
|---|---|---|
| `graph_identifiability.png` | Single colour for all bars; zero-height bars for identifiable cells are invisible; unidentifiable cells are drawn as ordinary MAE bars even though they are gauge choices (flagged as P3-2 by the final adversarial review) | **Redesign** as Fig. 7, three panels, unidentifiable cells explicitly marked as gauge |
| `saturated_recovery.png` | Two panels, one bar each; the seed-44007 cone-scalar counterexample — the actual scientific content of §5.3 — is absent | **Redesign** as Fig. 9, driven by `friction_cone_summary.csv` and the recorded trace |
| `speed_generalization.png` | Six near-identical bars at 1e-16; no visible variation, no dropout information | **Merge** into Fig. 10 panel (a) |
| `online_detector_dropout.png` | Legitimate content, but no error bars, no `n`, and no link to the paired test outcome | **Merge** into Fig. 10 panels (b)–(d) |
| `neighbor_error_noise.png` | Linear y-axis makes the zero-noise condition unreadable; no uncertainty; no `n` | **Redesign** as Fig. 11 panel (a) on a log axis |
| `max_coverage_noise.png` | 15 legend entries with **repeated colours** across dropout levels; legend overlaps the data; the preregistered 95% criterion is a bare dashed line with no label | **Redesign** as Fig. 11 panels (b)–(c) |

**Coverage gaps in the current manuscript** (results reported in text with no figure at all):

| Section | Result | Currently |
|---|---|---|
| §5.1 | Mixing semantics change safety violations (48 paired seeds, Holm p = 0.0024) | text only |
| §5.2 | Practical identifiability: 29 improvements / 2 degradations / 1 inconclusive over 32 cells | text only |
| §5.3 | Exact recovery does not survive noise (max upper-bound coverage 1.00 → 0.457) | text only |
| §5.6 | Decision relevance not established (dev/test direction reversal) | text only |

All four are filled by new figures below.

---

## 2. Visual language (shared by every figure)

| Role | Value | Use |
|---|---|---|
| Ink | `#1B2A38` | All text, axis lines, arrowheads |
| Muted ink | `#5A6B7C` | Secondary labels, tick labels |
| Hairline | `#C9D3DD` | Grid, separators, connector lines |
| Panel fill | `#F5F7F9` | Group containers, alternating bands |
| Blue | `#0072B2` | `max` mixing rule · `max` aggregator · `speed` detector |
| Green | `#009E73` | `geometric` mixing rule · `q95` aggregator · `plateau5` detector |
| Vermillion | `#D55E00` | `min` mixing rule · `stable5_max` aggregator |
| Amber | `#E69F00` | `top3_mean` aggregator · `stable5` detector |
| Purple | `#CC79A7` | `top5_median` aggregator · `stable10` detector |

The five hues are the Okabe–Ito subset that reaches ≥ 3:1 against white. Because the same
hue can denote different series in different figure families, **every figure carries a
legend or direct labels**, and every multi-series panel additionally encodes series with
a distinct marker shape or line style.

**Typography.** Arial throughout (matching the PDF body text). Panel letters (a), (b), …
at 8 pt bold; panel titles 8 pt; axis labels 7.5 pt; tick labels 7 pt; in-figure
annotations 6.5 pt. Figure titles are **not** drawn inside the image — they live in the
manuscript caption, so the image contains only scientific content.

**Geometry.** Target print width 170 mm (full A4 text width in the manuscript renderer).
Line weights 0.6 pt for axes, 1.2 pt for data lines, 0.8 pt for connectors. Rounded module
boxes use a 2 pt radius. No gradients, no drop shadows, no 3-D.

**Output.** Every figure is exported as **SVG** (editable, text preserved as text),
**PDF** (vector, Type 42 fonts) and **PNG** (300 dpi, for the manuscript renderer).

---

## 3. Figure-by-figure plan

Figures are numbered by order of first reference in the manuscript:/nframework (1), mechanism (2), measurement regimes (3), environment (4),
pipeline (5), then the six results figures (6–12).

### Figure 1 — The measurement-validity audit: question, four claims, evidence, verdicts

- **Purpose.** Give the reader the whole argument in one view. This is deliberately *not* a
  Phase 1–6 timeline: it is organised by *claim*, because the paper's contribution is the
  separation of four claims that are usually conflated.
- **Content.** A top band states the question. Below it, four horizontal layers —
  observation semantics, structural identifiability, practical estimability, decision
  relevance — each showing (i) what it asks, (ii) the evidence that tests it, and (iii) a
  verdict chip. A right-hand column carries the verdicts, so the reader can see that the
  chain does *not* imply the next link.
- **Position.** End of §1, after the contributions list.
- **Data source.** Manuscript §1.1, §3.4, §5.7 (hypothesis-audit table). No numeric data.
- **Method.** Hand-designed vector diagram; verdict chips are qualitative labels taken
  verbatim from §5.7 dispositions.

### Figure 2 — Why a force ratio is not a per-body friction coefficient

- **Purpose.** The physical mechanism. This is the figure that explains the paper's title.
- **Content.**
  - (a) Two-body contact: bodies *i* and *j* with per-body μ_i, μ_j; normal force *n* and
    tangential components t₁, t₂ in the contact frame; the simulator's mixing rule produces
    μ_ij. Three rule variants shown with the same input pair.
  - (b) Cone geometry: pyramidal (L1) and elliptic (L2) cross-sections in the (t₁, t₂)
    plane, with the 45° direction marked and the resulting boundary scalars annotated.
  - (c) Contact state: a real recorded ratio trajectory that sits *inside* the cone
    (sticking / low tangential demand) versus one that reaches the boundary.
- **Position.** §3.1–§3.3 (Figure 2).
- **Data source.** `results/phase4_analysis/friction_cone_summary.csv`;
  `results/phase4_contact_trace_audit.jsonl` (real per-contact time series).
- **Method.** Vector diagram for (a); analytic cone curves plus real measured points for
  (b); real recorded traces for (c).

### Figure 3 — Four regimes of a friction-probe measurement

- **Purpose.** The intuition figure requested for measurement validity: how contact state,
  observation noise and contact dropout each change what the probe reports.
- **Content.** Four panels, all on real data:
  - (a) *Saturated slip* — a recorded contact whose pyramidal L1 ratio reaches the
    theoretical mixed friction exactly. Valid observation.
  - (b) *Stick / low tangential demand* — a recorded contact whose ratio stays strictly
    below the boundary for its whole lifetime. Silent failure: the ratio is not μ.
  - (c) *Force noise* — the recorded Phase-6 neighbour error at 10 % force CV for the five
    aggregators, showing the maximum aggregator's upward bias.
  - (d) *Contact dropout* — the recorded Phase-5 neighbour dropout rate per detector,
    against the unchanged 100 % target-level coverage. Redundancy hides the loss.
- **Position.** §3.4, at the end of the framework section, as the bridge into §5 (Figure 3).
- **Data source.** `results/phase4_contact_trace_audit.jsonl`;
  `results/phase6_analysis/condition_summary.csv`; `results/phase5_analysis/detector_summary.csv`,
  `target_summary.csv`.
- **Method.** (a)–(b) real time series; (c)–(d) small real-data summaries, deliberately
  schematic in scale because the full results appear in Figs. 10–11.

### Figure 4 — Simulation environment and probe

- **Purpose.** Show the physical setting that the audit is about, with a real
  MuJoCo render of the scene alongside the schematic.
- **Content.**
  - (a) Tower schematic: 18 layers × 3 blocks with alternating yaw, drawn to scale from
    `configs/physics_default.yaml` (75 × 25 × 15 mm blocks, 0.1 mm layer gap, 0.2 mm
    in-layer gap). Target block 51, predefined anchor 48, neighbours 49/50/52 highlighted.
  - (b) Top view of layer 17 over layer 16, showing that block 51 crosses all three blocks
    beneath it and touches block 52 beside it — four neighbour contacts.
  - (c) **Real MuJoCo render** of the settled initial state, produced by
    `docs/final/figures/src/capture_mujoco_tower.py` from the repository's own
    environment. Target 51 tinted blue, anchor 48 green, matching panel (a).
  - (d) Probe force ramp: 0 → 0.22 N over 0.45 s along the target's long axis, with the
    10 mm target-displacement cap and 15 mm non-target cap marked.
- **Position.** §4.1 (Figure 4).
- **Data source.** `configs/physics_default.yaml`; `results/phase4_contact_trace_audit.jsonl`
  → `metadata.action`; manuscript §4.1–§4.2; panel (c) is rendered live from
  `jengalab/simulation.py`.
- **Method.** Vector diagram drawn to scale; the ramp uses the recorded action parameters;
  panel (c) is an offscreen MuJoCo render, not a redrawn illustration.

### Figure 5 — Measurement pipeline and the observable/oracle boundary

- **Purpose.** Show the experimental flow *and* the methodological safeguard that the
  adversarial review insisted on: oracle fields never enter the detectors.
- **Content.** Left-to-right chain: probe input → MuJoCo step + `mj_forward` → contact trace
  → state selection (slip speed) → temporal aggregator → neighbour reduction → target
  estimate → evaluation. A hard vertical boundary separates the **observable** namespace
  (contact force components, normal force, slip speed) from the **oracle** namespace
  (true per-body friction, theoretical mixed friction), which reaches only the evaluation
  stage.
- **Position.** §4.2, immediately after the probe description (Figure 5).
- **Data source.** Manuscript §4.2; `jengalab/phase4/contact_trace.py`,
  `jengalab/phase4/contact_observables.py`, `jengalab/phase6/noise_aggregation.py`.
- **Method.** Vector flow diagram; no numeric data.

### Figure 6 — Mixing semantics change task safety, not a confirmed success ranking *(new)*

- **Purpose.** Visualise the §5.1 result, which currently exists only as prose.
- **Content.**
  - (a) Success rate and safety-violation rate per mixing rule under restored common
    initial states, n = 48 paired seeds, with paired bootstrap intervals.
  - (b) Paired differences for the three contrasts × two metrics, with 95 % CI and
    Holm-adjusted *p*. The safety contrast max − min is significant; the success contrasts
    are not.
- **Position.** §5.1.
- **Data source.** `results/phase4_common_state_confirmation.jsonl`;
  `results/phase4_analysis/common_state_confirmation_paired.csv`.
- **Method.** Grouped bars with intervals + forest plot.

### Figure 7 — Structural identifiability: graph structure, anchors, feasible sets *(redesign)*

- **Purpose.** Replace the current single-colour bar chart and fix the P3-2 issue.
- **Content.**
  - (a) Graph gallery: the five families used in the experiments, with their structural
    class (non-bipartite / bipartite / disconnected) and the anchor requirement.
  - (b) Geometric mixing: target-friction MAE by family × anchor condition. Cells that are
    **not** structurally identifiable are hatched and labelled *gauge, not recovery*, so
    their MAE is never read as recovery evidence.
  - (c) Maximum and minimum mixing: point-identification rate (0 – 0.75, never 1.0) and
    mean feasible-set width (finite for `max`, unbounded for `min`).
- **Position.** §5.2, first half.
- **Data source.** `results/phase4_analysis/graph_summary.csv`;
  graph definitions in `scripts/phase4_graph_synthetic.py`.
- **Method.** Node-link gallery + grouped bars with hatching + dot plot.

### Figure 8 — Practical identifiability: recovery is conditional on structure and model *(new)*

- **Purpose.** Visualise the 29 / 2 / 1 result and the wrong-rule degradation.
- **Content.**
  - (a) Forest plot of all 32 paired comparisons (graph least squares − aggregate
    max-incident MAE), 95 % CI, grouped by graph family, with recovery-eligible and
    non-eligible cells distinguished.
  - (b) Small multiples: MAE by estimator × condition for each family, showing that
    `wrong_rule` degrades chain and star while cyclic graphs stay robust, and that
    `missing_edge` leaves chain and star as gauge solutions.
- **Position.** §5.2, second half.
- **Data source.** `results/phase4_analysis/practical_identifiability_summary.csv`,
  `practical_identifiability_paired.csv`.
- **Method.** Forest plot + small-multiple dot plots on a shared log axis.

### Figure 9 — The cone scalar and state synchronization *(redesign)*

- **Purpose.** Replace the two-one-bar figure with the actual content of §5.3.
- **Content.**
  - (a) Cone-scalar validation: for pyramidal and elliptic cones at 0° and 45°, the L1
    ratio, the Euclidean norm and the maximum tangential component against the true
    μ = 0.5. Shows that the Euclidean norm is not the pyramidal boundary scalar.
  - (b) The seed-44007 counterexample: the recorded contact whose pyramidal L1 ratio equals
    the theoretical mixed friction (0.6389095) while its Euclidean norm is 0.5519231.
  - (c) Initial Jenga audit outcome: 24/24 upper-bound coverage per rule and geometric
    anchor recovery at machine precision, on a log axis.
- **Position.** §5.3.
- **Data source.** `results/phase4_analysis/friction_cone_summary.csv`;
  `results/phase4_contact_trace_audit.jsonl` (seed 44007, `max` rule, contact 52);
  `results/phase4_analysis/contact_trace_summary.csv`.
- **Method.** Grouped dot plot + annotated comparison + log-scale summary.

### Figure 10 — Speed-only generalization and online-filter dropout *(redesign, merges old Figs 3 + 4)*

- **Purpose.** Show both that the ideal estimator generalises and that conservative online
  filters buy nothing, and make the measurement-level / target-level divergence explicit.
- **Content.**
  - (a) Speed-only neighbour MAE and geometric anchor MAE across all 12
    target × direction × rule configurations, log axis, machine-precision regime.
  - (b) Neighbour dropout rate by detector × target.
  - (c) Paired effect forest plot for the 36 online comparisons: 0 improvements, 8
    degradations, 28 inconclusive.
  - (d) The divergence panel: anchor-selection rate and max-rule coverage stay at 100 % for
    every detector while neighbour dropout reaches 27.5 %.
- **Position.** §5.4.
- **Data source.** `results/phase5_analysis/detector_summary.csv`, `target_summary.csv`,
  `paired_detector_gain.csv`.
- **Method.** Log-scale dot plot + grouped bars + forest plot + paired comparison.

### Figure 11 — Noise and dropout expose a bias–coverage tradeoff *(redesign, merges old Figs 5 + 6)*

- **Purpose.** Replace the two weak figures with a readable account of the Phase-6 result.
- **Content.**
  - (a) Mean neighbour absolute error vs force-noise CV, three dropout panels, log y axis,
    five aggregators, n = 288 probes × 50 replicates per condition.
  - (b) Max-rule target coverage vs force-noise CV, with the preregistered 95 % criterion
    drawn and labelled.
  - (c) The tradeoff itself: error against coverage at 10 % force noise, one point per
    aggregator, with `stable5_max` annotated as a coverage collapse rather than a success.
  - (d) Holm-corrected paired outcome counts, separating the nine zero-noise numerical
    differences from the 27 nonzero-noise improvements and the 12 degradations.
- **Position.** §5.5.
- **Data source.** `results/phase6_analysis/condition_summary.csv`, `paired_seed_tests.csv`.
- **Method.** Small-multiple log line plots + threshold line + tradeoff scatter + stacked
  count bars.

### Figure 12 — Decision relevance has not been established *(new)*

- **Purpose.** Visualise the §5.6 negative result, including the dev/test direction reversal
  that the manuscript explicitly notes.
- **Content.**
  - (a) Phase-2 formal test: success and safety-violation rates for the risk-aware policy
    against the no-probe baseline, 24 paired scenarios, Holm-adjusted *p*.
  - (b) Corrected exploratory decision test: success rate, safety-violation rate and
    utility for no-probe, oracle-abstain and anchor-abstain, dev and test, n = 24 each.
  - (c) Holm-adjusted *p* annotations showing that no success or safety contrast survives
    correction.
- **Position.** §5.6.
- **Data source.** `results/phase2_formal_test_v2_analysis/grouped_summary.csv`,
  `paired_comparisons.csv`; `results/phase4_analysis/decision_dev_summary.csv`,
  `decision_test_summary.csv`, `decision_dev_paired.csv`, `decision_test_paired.csv`.
- **Method.** Grouped bars with intervals + utility dot plot + significance table strip.

---

## 4. MuJoCo screenshot slots

Exactly **one** real-simulation slot exists, in Figure 4 panel (c). It is **filled**: the
panel shows a real MuJoCo render of the settled initial state, produced by
`docs/final/figures/src/capture_mujoco_tower.py` from the repository's own environment.
No generated or simulated-for-display imagery is used anywhere in the figure set. See
`MUJOCO_SCREENSHOT_GUIDE.md` for the capture specification, the one lighting deviation and
how to replace the image.

---

## 5. Files produced

```text
docs/final/
├── figure_plan.md                    # this file
├── CHANGES.md                        # change notes + contradiction log
├── MUJOCO_SCREENSHOT_GUIDE.md        # capture spec for Figure 4c; slot now filled
├── render_paper_pdf.py               # paper-specific renderer (fixes the image bug)
├── figures/
│   ├── fig01_measurement_framework.{svg,pdf,png}
│   ├── fig02_contact_mechanism.{svg,pdf,png}
│   ├── fig03_measurement_regimes.{svg,pdf,png}
│   ├── fig04_simulation_environment.{svg,pdf,png}
│   ├── fig05_measurement_pipeline.{svg,pdf,png}
│   ├── fig06_mixing_task_safety.{svg,pdf,png}
│   ├── fig07_graph_identifiability.{svg,pdf,png}
│   ├── fig08_practical_identifiability.{svg,pdf,png}
│   ├── fig09_cone_scalar.{svg,pdf,png}
│   ├── fig10_phase5_generalization_dropout.{svg,pdf,png}
│   ├── fig11_phase6_noise_coverage.{svg,pdf,png}
│   ├── fig12_decision_relevance.{svg,pdf,png}
│   ├── mujoco_tower.png              # real MuJoCo render, Figure 4c
│   ├── mujoco_tower_plain.png        # same frame, untinted
│   ├── data/                         # figure source data, derived read-only from results/
│   └── src/                          # all plotting code
│       ├── jengalab_figstyle.py      # shared palette, typography, export helpers
│       ├── extract_figure_data.py    # results/ -> figures/data/ (read-only derivation)
│       ├── fig01_*.py … fig12_*.py
│       ├── capture_mujoco_tower.py   # renders Figure 4c from jengalab/simulation.py
│       └── build_all_figures.py
```

Figure numbers follow the order of first reference in the manuscript, so the
file index matches the printed figure number.

## 6. Protection rules observed

- `results/**`, `docs/phase*/**`, `jengalab/**`, `scripts/**`, `tests/**`, `configs/**`,
  `artifacts/**` and the repository `README.md` are **read-only** for this task.
- Figure source data under `docs/final/figures/data/` is *derived* from `results/` by
  `extract_figure_data.py`, which opens the originals in read mode only and never writes
  outside `docs/final/figures/data/`.
- No new simulation is run. No MuJoCo process is started. No image is generated by a model.
