# Independent Phase-4 graph-identifiability theory review

> **Historical review — superseded in part.** This file preserves the findings at review time. Later corrections are documented in `evidence_inventory.md` and `results_report.md`; the 23/24 max result, seed-44007 saturation failure, and truth-based boundary-filter explanation are withdrawn.

**Review date:** 2026-12-05
**Scope:** `docs/phase4/{graph_theorem,graph_preregistration,graph_identifiability_note,results_report}.md`, `jengalab/phase4/{graph_identifiability,saturated_probe}.py`, the graph/saturation experiment scripts and tests, and the raw graph and saturation JSONL results.
**Method:** static adversarial review, independent read-only numerical checks, and a focused test run. No git commands were run. No code or other documentation was modified.

## Executive verdict

The central geometric-mixing theorem is **correct under its unstated exact-observation assumptions**: for a finite undirected graph with positive node frictions and exact developed-slide ratios `r_ij = sqrt(mu_i mu_j)`, the log equations have the stated rank classification. A connected nonbipartite component needs no anchor; a connected bipartite component has a one-dimensional alternating-sign nullspace and needs one anchor; disconnected components must be treated independently. The proof in `graph_theorem.md` is sound for simple graphs and extends to parallel edges.

That result does **not** validate the stronger Phase-4 claims as currently written or implemented:

1. The assertion that exceeding a tangential slip-speed threshold makes the measured ratio equal the mixed friction is false. The raw max-rule data contain a high-slip contact whose ratio is below the theoretical mixed value, and the resulting purported target upper bound violates the truth in one of 24 probes.
2. The max/min synthetic experiment uses the same wrong node estimator (`max` of incident ratios) for both rules, ignores anchors, hardcodes `identifiable=False`, and reports rank zero without solving anything. Its MAE and coverage columns are not evidence for the claimed max/min theory.
3. The statement that a strict local maximum is observationally point identifiable is false. Equal edge ratios can leave the maximizing endpoint unidentified, including at the center of a star.
4. The two geometric recovery functions disagree on contradictory/noisy data, disconnected graphs, and edge cases. One can return `identifiable=True` with a large residual or infinite friction.
5. The Jenga anchor experiment validates a **single-edge geometric inversion**, not graph reconstruction, not the no-anchor odd-cycle theorem, and not the claimed comparison against a graph-level no-anchor estimator.
6. The geometric rank argument is a standard signed/unsigned incidence-matrix result applied to MuJoCo's mixing rule. A friction-specific novelty claim is not established by the current documents or the prior-art comparison.

**Recommended disposition:** retain the geometric rank theorem as a correct preliminary lemma, with explicit assumptions and terminology; downgrade or withdraw H4-G2/H4-G3 as presently tested; repair the implementation and experiments before treating the graph classification as an empirically supported contribution.

## Claim-by-claim disposition

| Claim | Disposition | Basis |
|---|---|---|
| `r_ij = sqrt(mu_i mu_j)` | **Qualified survive** | True only for the effective contact quantity at developed sliding; not for arbitrary stick/slip force ratios or arbitrary physical friction laws. |
| Connected nonbipartite geometric graph is identifiable without anchors | **Survive mathematically** | Exact log equations and full column rank; proof is correct. |
| Connected bipartite geometric graph needs one anchor | **Survive mathematically** | One-dimensional nullspace; any one correctly known node removes it. |
| Disconnected graph needs one anchor per bipartite component, none per nonbipartite component | **Survive mathematically; implementation/doc mismatch** | Correct componentwise statement, but the single-anchor API always marks disconnected graphs unidentifiable. |
| Strict local maximum under max is point identifiable | **Refuted** | Star counterexample below. |
| Max/min generally give partial feasible sets rather than point estimates | **Survive only as a generic warning** | Exact feasible-set inequalities are correct; current experiments do not characterize them. |
| Slip-speed threshold guarantees equality to mixed friction | **Refuted** | Raw seed 44007 is a counterexample with slip speed about `0.117 m/s`. |
| Minimum selected max-rule ratio is a valid target upper bound | **Refuted as implemented** | It is below truth in raw seed 44007. |
| Geometric anchor improves over graph-level direct/no-anchor solutions | **Not tested** | E3 uses one edge and aggregate direct only. |
| Contribution is distinct from prior graph/contact identification | **Unestablished** | Rank lemma is standard incidence-matrix algebra; contact identifiability and signed-graph switching have direct prior art. |

## Severity-ranked findings

### P0-1 — “Saturated” selection does not establish force saturation, and the raw data falsify the universal equality claim

`jengalab/phase4/saturated_probe.py:108-125` selects a contact using only positive normal force and tangential speed at least `1e-5 m/s`. It never checks proximity to the friction-cone boundary, tangential force direction, solver regularization, or agreement with the mixed coefficient. Tangential motion is not sufficient evidence that `||f_t||/f_n = mu_eff`.

The raw `results/phase4_saturated_jenga.jsonl` provides a direct counterexample:

- Rule `max`, seed `44007`, target truth `0.6071938971201127`.
- Contact with neighbor `52`: expected mixed friction `0.6389095285876765`, observed ratio `0.5535471874048041`, slip speed `0.1167995868600354 m/s`.
- The code defines `saturated_upper_bound` as the minimum selected ratio, giving `0.5535471874048041 < 0.6071938971201127`.
- Thus the reported max upper-bound coverage is `23/24 = 95.8%`, not `24/24`; the failure is a false safety bound, not merely an estimation error.

The remaining 81/82 max contact ratios agree with theory to numerical precision, and all 77 geometric ratios do. This supports a strong empirical regularity but not the preregistered H4-G3 statement that speed-filtered contacts necessarily attain the mixed friction. The existing test `tests/test_phase4_saturated_probe.py:10-32` checks only the speed threshold and a loose `0.03` error on one seed; it cannot detect this failure mode.

**Concrete fix:**

1. Rename the observable to `sliding_contact_ratio` unless force saturation is independently established.
2. Record both tangential components, normal force, cone geometry, relative velocity, and a force-margin diagnostic. For a scalar/pyramidal cone, compare the applicable component/norm to the mixed coefficient; do not substitute a Euclidean norm without stating the cone convention.
3. Treat a ratio as an exact equality only when both sliding and boundary evidence are present. Otherwise use a one-sided observation model with an explicit noise/regularization allowance.
4. Add a regression test using seed `44007` that rejects a deterministic upper-bound claim.

### P0-2 — The max/min synthetic experiment is not a max/min identifiability experiment

In `scripts/phase4_graph_synthetic.py:59-67`, every non-geometric rule uses

```python
estimate = {node: max(incident[node]) for node in nodes}
identifiable = False
rank = 0
residual = None
```

Consequences:

- The `min` rows use a maximum-of-incident-ratios estimator even though `min` mixing calls for a lower bound. The reported min MAE and “upper_bound_coverage” are therefore mislabeled and theoretically invalid.
- The `anchored` flag is passed into the task grid but never used for max/min. All 45 anchored/unanchored pairs per rule have identical estimates and MAE in the raw file. H4-G2's anchor claim is untested.
- `identifiable=False` is hardcoded even for graphs and anchors where exact point identification is possible.
- Rank zero is a placeholder, not a rank calculation or a statement about the nonlinear feasible set.
- Noise is injected multiplicatively into ratios, after which the columns are still interpreted as deterministic bounds. A noisy observation does not justify a noiseless inequality.

The raw file has 270 rows, including 90 max and 90 min rows. Its apparent coverage rates—particularly min coverage below 50%—are artifacts of the wrong estimator, not discoveries about partial identifiability.

**Concrete fix:** replace this branch with an exact feasible-set solver or explicitly label it a naive baseline. Implement the exact constraints from Proposition 3, enforce anchors, and report structural identifiability separately from estimator error. For min, use lower bounds (`mu_i >= r_ij`) or equivalently transform by reciprocals to the max problem. Add noisy bounds only with a specified error model.

### P0-3 — The “strict local maximum is point identifiable” statement is false

`graph_identifiability_note.md:30` says that if node `i` is a strict local maximum, all incident ratios equal `mu_i`, so it can be point identified. The first clause is true; the observational conclusion does not follow.

Counterexample: a star with center `c` and three leaves. Let the true frictions be `mu_c = 1`, `mu_leaf = 0.1`. Every edge ratio is `1`. The alternative vector `mu'_c = 0.5`, `mu'_leaf = 1` produces exactly the same three ratios. Thus the center is not identified despite being the unique strict local maximum in the truth. The leaves are not identified either.

Anchoring one low-friction leaf does not resolve a star with at least two other leaves: one remaining leaf can still be the maximizer on each edge. This directly contradicts the broad implication that one anchor generally removes max ambiguity.

**Correct statement:** with noiseless max observations, each node satisfies `mu_i <= U_i := min_{j in N(i)} r_ij`, but equality and endpoint assignment must be solved jointly. A sufficient exact formulation is

```text
U_i = min_{e incident to i} r_e
for every edge e=(i,j):
    U_i = r_e or U_j = r_e
    and the chosen endpoint's value is r_e
```

together with positivity, anchors, and consistency across edges. A local maximum in the hidden truth is not an observable certificate. For min, the symmetric statement uses `L_i = max_{j in N(i)} r_ij` and `mu_i >= L_i`.

**Concrete fix:** remove the strict-local-maximum identification claim. Prove necessary and sufficient conditions on the observation vector, or restrict the claim to specially anchored/calibrated graphs and state those conditions precisely.

### P1-1 — The two geometric APIs give conflicting identifiability decisions on the same data

`geometric_graph_recover` determines `identifiable` from connectivity and numerical rank only (`graph_identifiability.py:177-201`). It does not test whether the observations are consistent. The multi-anchor function additionally requires residual `< 1e-8` (`:115`).

Read-only counterexample:

```text
nodes = [1, 2]
edges = [(1, 2, 1.0), (1, 2, 2.0)]
anchor = {1: 0.5}
```

- `geometric_graph_recover(..., anchor_node=1, anchor_friction=0.5)` returns `identifiable=True`, rank `1`, residual `0.980258`.
- `geometric_graph_recover_multi_anchor(..., {1: 0.5})` returns `identifiable=False` with the same rank and residual.

This is not a borderline numerical issue: the two duplicate observations are exactly contradictory in log space. Noiseless rank identifies the parameter map, but there is no parameter vector satisfying the data. The current single-API result can therefore label an inconsistent estimate as identified.

**Concrete fix:** separate at least three concepts in the return type:

1. `structurally_identifiable`: rank/nullspace condition under the model;
2. `data_consistent`: residual within a declared noise/tolerance model;
3. `estimate_status`: exact, least-squares, infeasible, or non-finite.

Do not overload one Boolean. Use the same residual and tolerance policy in both APIs.

### P1-2 — Disconnected-graph behavior contradicts the theorem's componentwise corollary

The theorem correctly states that disconnected components are independent. The single-anchor function computes `connected` and then requires it for `identifiable` (`graph_identifiability.py:201`). Therefore a graph consisting of two disjoint triangles, with exact ratios and no anchors, has full rank `6` but returns `identifiable=False`, although every node is uniquely identified by Corollary 1.

Conversely, the multi-anchor function handles this case correctly. A graph with one bipartite and one nonbipartite component is identifiable when only the bipartite component has an anchor, as the theorem predicts. The current tests cover only disconnected bipartite components and do not test mixed component types.

The `connected` field is descriptive, not a valid proxy for componentwise identifiability. The docstring of the single function also says unanchored output uses `mu_anchor=1` for the first node, but the implementation returns a minimum-norm least-squares solution with no such normalization. For a three-node chain with truth `(0.2, 0.5, 0.8)`, it returns approximately `(0.2924, 0.3420, 1.1696)`, not a solution with node 1 fixed to one.

**Concrete fix:** make both APIs use componentwise structural classification. If the single API intentionally supports only connected graphs, reject disconnected input explicitly and document that limitation; do not silently contradict the theorem. Either implement the documented first-node normalization or remove that docstring claim.

### P1-3 — The Jenga experiment does not empirically test the graph theorem

`scripts/phase4_saturated_jenga.py:63-70` recovers the target from one geometric contact using

```text
mu_target = observed_ratio**2 / mu_neighbor
```

This is the two-body inversion `x_target = 2y - x_neighbor`. It does not assemble a graph incidence system, compare anchored and unanchored graph solutions, use an odd cycle, or test multi-component anchor allocation. The “best anchor” method chooses the highest-normal-force edge using hidden neighbor frictions and is an oracle diagnostic, not an available estimator.

The raw results are nevertheless useful within that narrower scope:

- Geometric: 24/24 anchor-48 recoveries, MAE about `1.28e-16`; aggregate-direct MAE about `0.0951`.
- Max: 82 selected contact ratios, mean absolute mixed-value error about `0.00104`; the minimum-ratio bound covers 23/24 targets.
- Both rules have 24/24 probes reaching the target displacement limit, with no recorded non-target safety violation or structural collapse.

These results support single-edge geometric calibration in this probe, not the claimed H4-G4 comparison against a graph-level no-anchor solution. The synthetic graph experiments test exact algebraic recovery, but only on five fixed graph motifs and three seeds per cell; they do not bridge to a noisy physical contact graph.

**Concrete fix:** either retitle E3 as a single-edge anchor check or add a genuine graph-resolved probe with multiple unknown neighbors, an unanchored geometric solve, an anchored solve, an oracle solve, and a disconnected-component case. Predefine the graph from actual incident contacts and retain per-edge saturation diagnostics.

### P1-4 — Novelty relative to graph and contact identification is not established

The geometric proof is a short nullspace argument for a signless incidence matrix. Signed-graph theory already uses incidence matrices whose negative edges have equal-sign endpoint entries; bipartiteness/balance controls the corresponding switching nullspace. Zaslavsky's treatment of signed-graph incidence matrices is direct mathematical prior art for the rank/switching pattern [@zaslavsky2013matrices]. The all-positive matrix here is a special case, not a new graph-identifiability principle.

Relative to contact identification, the result studies a different and simpler object: an algebraic observation map from per-body friction to saturated edge ratios, with inertial parameters and contact forces assumed away. Fazeli et al. analyze identifiability of planar frictional contact including coupling among inertia, contact forces, and motion [@fazeli2017identifiability; @fazeli2017parameter]. Verscheure et al. study multi-point contact identification and observability [@verscheure2009multipoint]. The Phase-4 lemma is therefore not a replacement for, or a demonstrated advance over, those results.

I did not find an identical friction-specific graph classification in the sources reviewed, but that is not proof of novelty. The defensible potential contribution is the **application of a known graph quotient to simulator friction semantics, coupled to a validated observation-state condition and decision experiment**. The current documents overstate matters by listing “an explicit mixing-rule/graph identifiability classification” without distinguishing the standard rank lemma from the genuinely new empirical questions.

**Concrete fix:** add a precise related-work subsection on signed incidence matrices/switching and pairwise-product or synchronization identifiability. State exactly what is new: the observation operator, the saturation assumptions, the quotient/bounds, or the benchmark consequence. Do not claim novelty for the incidence-matrix rank classification itself.

### P1-5 — Numerical rank decisions conflate structure, noise, and numerical failure

The incidence matrices contain only zeros and ones, so their exact singular-value pattern is benign for small graphs. `np.linalg.matrix_rank` and `lstsq(rcond=None)` are reasonable numerical tools here. The problems are semantic and defensive:

- The multi-anchor function always returns `condition_number=None`, despite condition number being a preregistered E1 metric.
- The absolute residual cutoff `1e-8` is not tied to a noise model or graph size. It makes noisy observations change the meaning of `identifiable`.
- The single-anchor function does not gate on residual at all, as P1-1 shows.
- Positive finite edge ratios are accepted, but `exp(log_friction)` can overflow. A two-node anchored graph with ratio `1e308` returns infinite friction and `identifiable=True`.
- The single-anchor function does not reject non-finite anchor friction. `inf` or `nan` anchors produce non-finite estimates, `residual=nan`, and still `identifiable=True`.
- `geometric_graph_recover([1], [], anchor_node=1, anchor_friction=0.5)` raises a `TypeError` because the no-edge return omits the `residual` argument.
- The multi-anchor function accepts an empty node set and returns `identifiable=True`, `connected=False`; isolated vertices are also not covered by the connected-component theorem as written.

**Concrete fix:** validate all anchor values with `np.isfinite`; check estimates before exponentiation; return a structured non-finite status instead of `inf`; fix the no-edge constructor; define empty/isolated-vertex behavior; and report full and reduced condition numbers with the rank tolerance. Most importantly, keep structural rank separate from residual-based consistency.

### P2-1 — Max/min “partial identifiability” is asserted but not characterized

Proposition 3 correctly states the single-edge constraints, and the note correctly warns that point identification is not generic. However, the documents do not provide a graph-level feasible-set characterization, a theorem about anchors, or a proof of which nodes are identified. The experiment then substitutes an invalid heuristic for such a characterization.

The missing result is not merely more tests. The exact noiseless feasible set is

```text
S_max(r, anchors) = {mu > 0 : anchors hold and, for every edge (i,j),
                     mu_i <= r_ij, mu_j <= r_ij,
                     max(mu_i, mu_j) = r_ij }.
```

The min set is its reciprocal analogue. From these sets one can define sharp per-node intervals, feasibility, and point-identification conditions. Without that step, “partial identifiability” means only “the map is not generally injective,” which is already covered by the elementary two-body non-injectivity result.

**Concrete fix:** prove at least one nontrivial graph-level max/min result: exact feasibility conditions, a sharp anchored bound, or a complete classification for a specified graph class such as trees or stars. State positivity/support assumptions and handle ties explicitly.

### P2-2 — Tests do not cover the claims most likely to fail

The focused suite passes (`8 passed`), but `tests/test_phase4_graph_identifiability.py` has only seven tests and omits several central cases:

- two disjoint nonbipartite components without anchors;
- mixed bipartite/nonbipartite components with one appropriate anchor;
- contradictory duplicate edges and the API disagreement in P1-1;
- noisy data where structural identifiability and residual consistency differ;
- empty graphs, isolated vertices, and the no-edge `TypeError`;
- non-finite anchors and exponential overflow;
- maximum/minimum feasible sets, tied max observations, and anchors under max/min.

The saturation test likewise uses one seed and a loose tolerance, so it misses the raw seed `44007` counterexample.

**Concrete fix:** add regression tests for every counterexample in this review before rerunning the experiments. Tests should assert the theorem's componentwise conclusion, not merely the current implementation's behavior.

## Required additional experiments

1. **Saturation validity sweep.** Across all mixing rules, vary slip direction, force ramp, timestep, solver, solref/solimp, normal load, and target/neighbor friction ordering. Record force-cone margin and test whether exact equality holds conditional on both slip and boundary diagnostics. Include seed `44007` as a mandatory failure case.
2. **Exact max/min graph benchmark.** Enumerate small graphs and random positive frictions, solve the exact feasible set, and compare against truth. Include stars, ties, low/high targets, anchors on different nodes, and disconnected components. Report feasible/infeasible rate, sharp bounds, and exact point-identification rate.
3. **Noisy bound calibration.** Replace arbitrary multiplicative noise with a declared observation-error model. Evaluate one-sided violation rates with confidence intervals against the theoretical error allowance; do not label a raw minimum a deterministic bound under noise.
4. **Genuine graph-resolved Jenga probe.** Use a fixed actual contact graph with at least one cycle and multiple unknown nodes. Compare aggregate direct, unanchored geometric, anchored geometric, oracle, and max/min feasible bounds under identical initial states and actions.
5. **Novelty-focused ablation.** Show explicitly which conclusions fail if the geometric edge equation is replaced by ordinary pairwise-product/synchronization assumptions, and which new empirical content comes from saturation, simulator semantics, or decision relevance.

## Recommended replacement claim language

- **Geometric theorem:** “For exact developed-slide ratios under geometric mixing, the log-observation matrix is the signless incidence matrix. Each nonbipartite connected component is fully identifiable without calibration; each bipartite component has a one-dimensional alternating-sign ambiguity removed by one known node friction.”
- **Max/min:** “Noiseless max/min observations define coupled inequality/equality feasible sets. They generally do not identify every node; sharp bounds and anchor effects require solving those sets. A hidden strict local maximum is not by itself an observable identification certificate.”
- **Saturation:** “In the recorded geometric probes, selected sliding ratios matched the mixed coefficient to numerical precision. In max probes, one selected high-slip contact did not; therefore slip speed alone is not a sufficient saturation certificate.”
- **Empirical contribution:** “A known-friction neighbor permits single-edge geometric inversion in this Jenga probe. Graph-level recovery and its decision value remain to be tested.”

## Read-only validation log

- Focused tests: `.venv/Scripts/python.exe -m pytest tests/test_phase4_graph_identifiability.py tests/test_phase4_saturated_probe.py -q` -> **8 passed in 5.02s**.
- Exhaustive stored enumeration: **1,093** graphs with 3–5 nodes; zero mismatches between stored unanchored decisions and the connected/nonbipartite expectation; zero stored-rank mismatches on independent recomputation; every connected anchored case is marked identifiable.
- Synthetic raw data: **270** rows. All **45/45** anchored/unanchored max pairs and all **45/45** min pairs have identical estimates and MAE, confirming that anchors are ignored.
- Saturated Jenga raw data: **48** probes. Geometric contact error: 77 observations, mean absolute error about `5.98e-17`, maximum about `1.11e-16`. Max contact error: 82 observations, mean about `0.001041`, with one material mismatch. Max minimum-ratio bound coverage: **23/24**.
- Direct API probes reproduced the contradictory-duplicate disagreement, disconnected-triangle mismatch, empty/isolated behavior, non-finite-anchor failure, no-edge `TypeError`, and exponential overflow described above.
- No files other than this review were written; no git commands were run.

## Sources

- [Zaslavsky, *Matrices in the Theory of Signed Simple Graphs*](http://arxiv.org/pdf/1303.3083v1) — signed incidence matrices and graph switching/balance prior art.
- [Incidence matrix overview](https://en.wikipedia.org/wiki/Incidence_matrix) — oriented, unoriented, and signed/bidirected incidence conventions.
- Existing verified Phase-4 bibliography entries for Fazeli et al., Verscheure et al., Raue et al., and Wieland et al. in `docs/phase4/references_phase4.bib` — contact identifiability and structural/practical identifiability context.
