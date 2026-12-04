# Independent publication-value review — JengaLab Phase 4

> **Historical review — superseded in part.** This file preserves the publication assessment at review time. The revised package and withdrawn claims are documented in `evidence_inventory.md`, `results_report.md`, and `publication_readiness.md`.

**Review date:** 2026-12-05
**Recommendation:** **Major revision** (not acceptable as submitted; close to reject if the authors retain the current general-theory framing).
**Likely venue class:** a specialist journal or substantial conference/workshop paper on robot sensing, simulation benchmarking, or measurement validity. The current evidence is stronger than a routine simulator note, but weaker than a general contact-identifiability paper.

## Scope and method

I read the Phase-4 paper draft, graph theory note, results report, preregistration, adversarial review, prior novelty review, bibliography, publication-readiness and reproducibility reviews. I also inspected the Phase-4 graph, saturated-probe, sensitivity, common-state, friction-cone, and decision scripts and their saved analysis outputs. I ran only read-only checks over saved JSONL/JSON files; no git commands were used, and this review is the only file written.

The key question is not whether the reported simulator relations are real. They are. The question is whether their combination supplies enough new knowledge, beyond documented simulator semantics, standard tactile-measurement principles, and elementary graph algebra, to justify a specialist-journal article.

## 1. Executive judgment

The current draft has a defensible **measurement-validity contribution**:

> In a contact-rich simulator, a saturated contact-force ratio can identify a mixed contact coefficient rather than either body's per-geom friction. The interpretation depends on the simulator's mixing rule, contact graph, slip state, and friction-cone geometry. In one heterogeneous Jenga implementation, a known neighbor anchor permits exact geometric-mixing recovery, while max-mixing usually yields only an upper bound. Changing mixing rules from one common initial state changes safety outcomes for one fixed action, but does not establish a confirmatory success-rate ranking.

That is useful, reproducible, and relevant to benchmark design. It is **not yet a new general theory of friction identifiability**, and the draft sometimes writes as if it were.

Three facts determine the publication assessment:

1. **The geometric graph result is a direct application of the rank/nullspace theorem for an unsigned incidence matrix.** The log transform is elementary; the bipartite alternating null vector is elementary; one anchor per bipartite component is the standard gauge-fixing conclusion. Applying this observation to MuJoCo friction semantics is a reasonable contextual contribution, but it is not a new graph theorem.
2. **The strongest numerical results are semantic regression tests, not noisy identification studies.** Machine-precision recovery is expected when exact simulator force ratios are inserted into the inverse of the same mixing formula. The experiments do not yet show practical identifiability under realistic sensor noise, unknown edges, slip-state errors, or calibration uncertainty.
3. **The decision-relevance result is negative/inconclusive and is missing from the draft.** The saved independent test does not show a Holm-significant benefit of anchor abstention over no probe, and the oracle does not outperform no probe on success. This does not invalidate the measurement result, but it prevents the paper from claiming that better identification improves manipulation decisions.

A small specialist journal could consider a **substantially narrowed and repaired** paper. The current manuscript, with its present title, abstraction, incomplete max/min treatment, and incomplete experimental reporting, is below that standard.

## 2. Claim-by-claim novelty and evidence audit

| Draft claim | What is actually established | Publication-value assessment |
|---|---|---|
| MuJoCo uses `max`, `geometric`, and `min` friction mixing | Documented simulator semantics; two-body tests reproduce it | **Not novel.** Useful as a regression test and motivation only. |
| A developed-sliding tangential/normal ratio measures mixed friction | Standard Coulomb-friction measurement logic, qualified by simulator cone geometry and contact state | **Known principle.** The contribution is the simulator-specific latent-variable warning, not the measurement principle. |
| Geometric mixing becomes linear in log-friction | `log r_ij = (log μ_i + log μ_j)/2` | **Elementary transformation.** Not a standalone contribution. |
| Connected non-bipartite geometric graphs are identifiable without an anchor; bipartite graphs need one | Rank/nullspace theorem for the unsigned incidence matrix | **Correct but standard graph algebra.** The application to friction is modestly useful; the theorem itself is not new. |
| Disconnected graphs need independent anchors | True for bipartite components; non-bipartite components need none | **Correct in the theory note, but the general disconnected case is not validated by the enumeration experiment.** |
| Max/min saturated observations generally give bounds rather than point identification | True from the definitions of `max`/`min` | **Elementary and incomplete.** The draft does not classify the graph/anchor cases that do yield point identification, and the synthetic experiment uses an unsuitable common estimator for both rules. |
| 1,093 synthetic graphs validate the classification | The implementation agrees with a connected-graph proxy over 3–5 nodes | **Limited validation.** It does not exercise the disconnected all-non-bipartite case or the general multi-component anchor rule. |
| Two-body tests validate the mixing formulas across 81 runs | 27 friction/rule combinations × 3 effectively deterministic repeats | **Simulator documentation/regression evidence.** Not 81 independent conditions and not a scientific discovery. |
| Geometric anchor recovery in Jenga is at machine precision | Exact algebraic inversion on one target and one known neighbor anchor | **Technically correct, empirically narrow.** It does not establish practical identifiability. |
| Max saturated contacts give a valid upper bound in 23/24 scenes | Useful one-sided result under the implemented saturation detector | **Genuine but modest empirical contribution.** Needs a noise-aware and out-of-sample coverage analysis. |
| Solver/timestep/compliance/mass changes preserve recovery | Robustness of the same exact inversion over 48 probes | **Useful engineering sensitivity evidence.** Not a practical-identifiability study. |
| Mixing rules change benchmark outcomes | Common-state, fixed-action experiment shows a max–min safety difference | **Genuine benchmark-specific evidence.** It does not establish policy-rank instability or a general benchmark-validity law. |
| Better identification is decision-relevant | Independent test is inconclusive after Holm correction; oracle also fails to improve success | **Not established.** The draft must report this negative result explicitly. |

## 3. What is genuinely new here

### 3.1 Defensible new contributions

1. **A simulator-specific latent-variable audit.** The project connects documented friction-mixing semantics to the interpretation of force-ratio probes. The valuable statement is not “friction is hard to identify,” but “this observation operator identifies this quotient/mixed quantity under these conditions.”
2. **A graph-level corollary specialized to geometric friction mixing.** The unsigned-incidence result is old, but making the bipartite/anchor consequence explicit for simulator contact graphs is useful for readers who design or interpret contact benchmarks.
3. **A saturated-contact measurement protocol.** Separating developed slip from sticking avoids the Phase-3 error in which low sticking ratios were treated as symmetric observations of low friction. This is a sound measurement-validity improvement, even though it is not a new tactile sensor or estimator.
4. **A controlled common-state semantic-perturbation experiment.** The 48-seed confirmation removes the earlier reset-settling and action-selection confound. It supports a narrow safety effect of mixing semantics for one fixed Jenga action.
5. **An honest negative decision result, if reported.** Accurate anchor recovery did not translate into a confirmatory utility or success benefit. That is scientifically useful because it separates parameter recoverability from decision sufficiency.

### 3.2 Contributions that should not be advertised as new

- The three MuJoCo mixing formulas.
- The Coulomb stick inequality and developed-slide equality.
- Non-injectivity of `max` and `min`.
- Log-linearization of a product.
- Rank and nullspace of an unsigned incidence matrix.
- The need for anchors/calibration in a gauge-ambiguous linear system.
- The general proposition that contact parameters are difficult to identify.
- The general proposition that simulators differ and benchmark conclusions can be fragile.

The prior novelty review already anticipated the graph direction and explicitly warned that its value depended on comparison with graph-identification literature (`docs/phase4/novelty_review.md:70-75, 111-116`). Phase 4 supplies the corollary but does not supply that literature comparison.

## 4. Comparison with the strongest prior work

| Area | Strongest relevant prior work | What it already establishes | Required Phase-4 delta |
|---|---|---|---|
| Contact identifiability | Fazeli, Tedrake & Rodriguez, *Identifiability Analysis of Planar Rigid-Body Frictional Contact*; Fazeli et al., *Parameter and Contact Force Estimation…* | Identifiability of dynamic planar contact, coupling among mass/inertia/contact quantities, and the role of known forcing | Phase 4 studies a different, narrower instantaneous simulator observation map. It must say so and must not claim to solve general contact identifiability. |
| Multi-contact identification | Verscheure et al. (2009), contact-dynamics and stiff multi-point-contact identification | Practical limits from force capacity, stiffness, geometric uncertainty, and multi-contact observability | Phase 4 must distinguish its mixing-induced structural ambiguity from generic multi-contact estimation difficulty. |
| Tactile friction estimation | Chen et al. (2018) review; Sundaralingam & Hermans (2021) | Force/tactile friction measurement, incipient/gross slip, active interaction, joint friction/inertia inference, and sensor/contact-geometry dependence | Phase 4 introduces no new sensor, slip detector, or friction estimator. Its delta is the simulator latent-variable and benchmark interpretation. |
| Graph observability and identification | Classical algebraic graph theory, e.g. Biggs; network tomography such as Gopalan & Ramasubramanian; network observability such as Liu, Slotine & Barabási | Linear observation operators, rank/nullspace gauge freedoms, sensor/anchor placement, and identifiability from network measurements are mature subjects | The unsigned-incidence bipartite result must be presented as a standard corollary. Novelty must come from the friction-specific observation model and its empirical consequences. |
| Simulator contact validity | Yoon, Son & Lee (2023); Stewart (2000); MuJoCo documentation | Engines differ in contact/friction behavior; rigid frictional contact is model-, solver-, and state-dependent | Phase 4 should quantify a specific inferential consequence, not merely announce that engines differ. |
| Benchmark/statistical validity | Henderson et al. (2018); Colas et al.; Agarwal et al. (2021) | Seed variability, uncertain rankings, interval estimates, and rigorous comparative evaluation are necessary | The current 48-seed fixed-action experiment is informative but not a policy-ranking study. Claims must match the estimand. |

The bibliography is therefore **not yet sufficient for the claimed contribution area**. It is strong on contact mechanics and tactile sensing but thin on graph observability/network identification and modern benchmark statistics. The draft's seven-item reference list also omits much of the stronger material already present in `references_phase4.bib`.

## 5. Blocking defects in the current evidence package

### 5.1 The graph enumeration does not validate the stated general classification

`scripts/phase4_graph_enumeration.py:51-58` defines the expected no-anchor result as:

```python
expected = bool(result.connected and not bipartite)
```

That is a connected-graph proxy, not the general componentwise theorem. For 3–5 nodes it happens to coincide with the no-anchor classification: a disconnected graph with no isolated nodes and every observed component non-bipartite would require at least two triangles, hence at least six nodes. A read-only check found **no such fully identifiable disconnected case** in the 1,093 enumerated graphs. Thus “zero mismatches” is not false for the enumerated size range, but it does not validate the disconnected non-bipartite case stated in the paper. The enumeration also cannot test multiple non-bipartite components or the general one-anchor-per-bipartite-component rule.

The enumeration also anchors only node 0. It does not independently test one-anchor-per-bipartite-component behavior, even though a separate multi-anchor implementation exists. A credible validation needs an independent componentwise oracle and tests of:

- no anchor;
- one anchor in each bipartite component;
- insufficient anchors;
- disconnected mixtures of bipartite and non-bipartite components;
- noisy and inconsistent observations.

### 5.2 The max/min synthetic comparison is not a fair partial-identification evaluation

`scripts/phase4_graph_synthetic.py:59-65` uses the same estimator for both rules:

```python
estimate = {node: max(incident[node]) for node in nodes}
identifiable = False
```

For `min`, the natural one-sided information is a lower bound/order constraint, not a maximum-based point estimate. For `max`, some nodes are point-identifiable, for example a strict local maximum whose incident contacts are all observed and saturated. The experiment therefore manufactures error for `min` and overstates universal non-identifiability for both rules.

Either:

- provide a real feasible-set/partial-identification analysis and characterize point-identifiable graph cases; or
- remove the claim that max/min have been experimentally classified and retain only the elementary inequality discussion.

### 5.3 Machine-precision recovery is expected and does not establish practical identifiability

The Jenga geometric result computes:

```python
anchor_recovery = observed_ratio ** 2 / other_true_friction
```

(`scripts/phase4_saturated_jenga.py:63-70`). With exact simulator ratios and an exact known anchor, this is direct algebra. The same is true of the solver/timestep sensitivity results. These are valuable implementation checks, but they do not answer the practical questions a journal reviewer will ask:

- What if the anchor is measured with error?
- What if the contact graph is incomplete or an edge is missed?
- What if a sticking contact is misclassified as sliding?
- What if force ratios are noisy or biased by soft contact and solver regularization?
- How do conditioning and error propagation vary with graph structure?
- Does recovery remain useful under a realistically misspecified mixing rule?

Without at least one such study, the paper establishes **structural identifiability in an idealized simulator map**, not a usable identification method.

### 5.4 The scalar force-ratio model is not valid for arbitrary friction-cone geometry

The draft states `r ≈ μ_eff` during developed sliding and uses the Euclidean norm of two tangential force components. MuJoCo's default `condim=3` contact uses a pyramidal friction cone, for which a scalar norm bound/equality is not generally the correct observable.

The project's own planned cone experiment is saved but omitted from the draft. At 45°, the developed-slide mean tangential-norm ratio is **0.4395**, while the aligned 0° and 90° values are 0.5 (`results/phase4_analysis/friction_cone_summary.csv`). This does not refute the aligned Jenga probes, but it refutes an unqualified scalar interpretation across directions. The paper must:

1. report the cone experiment;
2. state the exact cone and contact dimension;
3. use a cone-consistent statistic or explicitly restrict the theorem to aligned one-dimensional sliding;
4. treat the current three-seed cone result as exploratory, not a complete validation.

### 5.5 The Jenga evidence is narrow

The saturated Jenga study probes target block 51 in one top-edge/local-star configuration, with one direction and one controller. The known anchor is neighbor 48, and its true simulator friction is supplied to the recovery formula. This is enough for a proof of concept, not for a general contact-graph claim.

Essential generalizations include varied target layers/orientations, table and neighbor friction, probe directions, actual contact-graph shapes, and anchor-acquisition protocols. If the paper remains simulator-only, physical validation is optional; if it claims material-friction identification, a force/tactile bench with independently measured friction is essential.

### 5.6 The common-state experiment is useful but narrower than “benchmark validity”

The 48-seed confirmation is internally well controlled: all 144 rows have identical restored state hashes and one action. It supports:

- max vs min safety-violation difference: **+47.9 percentage points**, Holm-adjusted `p=0.0024`;
- max vs min success difference: **−31.25 points**, Holm-adjusted `p=0.092`, hence not confirmatory;
- geometric vs min safety difference: Holm-adjusted `p=0.0638`, not confirmatory.

This is a good **single-task semantic sensitivity** result. It is not evidence that benchmark policy rankings are unstable, because no policy population is compared. Changing friction mixing necessarily changes contact physics; the scientific value is quantifying the size and consequence of that change for a stated latent parameter and task. A benchmark-validity claim requires multiple policies/targets and rank-stability or rank-reversal analysis, ideally with matched effective contact behavior across engines.

### 5.7 The decision experiment does not support decision relevance and is missing from the draft

The saved independent test (`results/phase4_geometric_decision_test.jsonl`) gives:

| Method | Success | Safety violations | Reported utility |
|---|---:|---:|---:|
| no probe | 10/24 | 12/24 | −0.0833 |
| anchor abstain | 9/24 | 4/24 | +0.2083 |
| oracle abstain | 8/24 | 8/24 | 0.0000 |

Anchor abstention reduces safety violations descriptively, but the Holm-adjusted safety comparison against no probe is **`p=0.0944`**; success does not improve; anchor vs oracle safety is also inconclusive. The oracle's lower success count shows that the current utility omits the value/cost of abstention. In addition:

- no-probe and oracle conditions do not pay the probe-disturbance cost paid by anchor abstention;
- the utility is only `success − safety_violation`, with no probe cost, time cost, or abstention value;
- the `0.62` threshold is inherited rather than tied to a validated safety boundary;
- the anchor condition uses the true neighbor friction, so it tests an oracle-calibration assumption rather than a complete estimation pipeline;
- `scripts/reproduce_phase4.py` reruns the dev decision set but not the independent test set;
- `graph_preregistration.md` still says `DRAFT`, and no Phase-4 freeze manifest was found.

The draft's statement that decision relevance is “incompletely established” is too gentle. The current evidence **fails to establish it**. That negative result should be reported, not omitted.

### 5.8 Reproducibility is good at the script level but not yet publication-grade

The raw records and analysis scripts are above the project's earlier phases, and the saved common-state pairing is auditable. However, publication-grade reproducibility still requires:

- a prospective, immutable preregistration;
- a complete freeze manifest covering raw and derived artifacts;
- a single reproduction entry point that includes the independent decision test and friction-cone experiment;
- explicit test metadata, random seeds, and comparison families;
- independent rerun and numerical reconstruction;
- removal or quarantine of truth fields from any input consumed by an estimator.

The existing reproducibility review is for Phase 3, not an independent Phase-4 rerun.

## 6. Essential additional experiments and reviews

### P0 — Required before any journal resubmission

1. **Repair the draft and evidence inventory.** Report the decision test and 45° cone result; correct the graph-enumeration description; remove any implication of confirmatory decision benefit; update the reference list.
2. **Correct the graph validation.** Implement an independent componentwise oracle; test multi-anchor sufficiency and insufficiency; separate theorem validation from estimator performance.
3. **Freeze the confirmatory package.** Convert the preregistration from `DRAFT` to a dated immutable record, define primary endpoints and multiplicity families, and create a complete hash manifest before the next run.
4. **Complete reproduction.** One command should rebuild every paper table/figure, including the independent decision test and cone experiment. Obtain an independent Phase-4 rerun.
5. **Obtain independent theory and simulator reviews.** A graph/linear-algebra reviewer should check the componentwise theorem and max/min scope. A MuJoCo/contact-mechanics reviewer should check force extraction, saturation detection, pyramidal-cone semantics, and the claimed observation operator.

### P1 — Minimum new science needed for a credible specialist-journal paper

6. **Practical-identifiability study.** Add controlled noise and model mismatch to the graph problem: anchor uncertainty, missing/false edges, slip-state misclassification, force-ratio noise, and wrong mixing-rule assumptions. Compare prior-only, direct aggregate, graph least squares, feasible-bound, and oracle methods using MAE/bias, interval width, one-sided coverage with binomial intervals, proper scores, and conditioning/error propagation.
7. **Broader contact-graph validation.** Move beyond target 51 and neighbor 48. Vary target layer/orientation, probe direction, graph topology, and anchor location. Include at least some graphs where no anchor is needed and some disconnected cases if the graph theorem remains a central claim.
8. **Cone-consistent observation model.** Repeat the rotated-direction test with more seeds and both pyramidal and elliptic cones if supported. Show which statistic equals mixed friction and under what contact state.
9. **Honest decision analysis.** Either run a new, preregistered equal-budget decision experiment with probe cost and abstention value, or report the current result as a negative transfer result. Do not tune the threshold on the independent test.

### P2 — Required only for broader claims

10. **Cross-engine benchmark experiment.** If the paper claims general simulation-benchmark invalidity, compare MuJoCo rules and an ODE/Gazebo configuration under matched effective contact behavior. Report residual disagreement in force ratio, slip onset, contact count, and policy rank stability.
11. **Physical force/tactile validation.** Required if the claims extend from simulator parameters to material friction. Not essential for a clearly scoped simulator-measurement paper.
12. **Policy-rank stability.** Required if the title/abstract retain “benchmark validity” in a broad sense. Use multiple frozen policies and targets, not one fixed action.

## 7. Minimal credible path forward

The smallest coherent revision is **not** “add more Jenga seeds.” It is a change of framing plus one practical-identifiability study.

### Recommended framing

Retitle around **measurement validity and latent-variable interpretation in contact-rich simulation benchmarks**, for example:

> **What Does a Friction Probe Identify? Mixing Semantics, Contact Graphs, and Measurement Validity in MuJoCo**

Make four contributions only:

1. a precise observation model that includes mixing, stick/slip, and cone geometry;
2. an explicitly standard graph corollary for geometric mixing, with corrected componentwise validation;
3. a reproducible simulator/Jenga semantic audit showing when probes identify a body parameter, a mixed quantity, or only a bound;
4. a common-state task experiment plus the negative decision-transfer result.

### Minimum resubmission package

- [ ] Correct and complete theory scope; max/min demoted to feasible-set discussion unless a full classification is proved.
- [ ] Independent componentwise graph validation.
- [ ] One practical-identifiability experiment with noise, missing edges, anchor uncertainty, and proper scores.
- [ ] Cone geometry reported and the scalar observable restricted or corrected.
- [ ] More than one target/contact configuration, or an explicit statement that Jenga is a single proof-of-concept case.
- [ ] Decision test reported as negative/inconclusive; no decision-benefit claim.
- [ ] Prospective freeze, complete reproduction, and independent theory/simulator/statistical reviews.
- [ ] Literature comparison expanded to graph observability/network identification and benchmark statistics.

If the authors complete P0 and the practical-identifiability item, a small specialist journal becomes plausible. If they retain the current title and general language while adding only more exact simulator runs, the paper should be rejected as an elementary graph-algebra result wrapped around documented simulator behavior.

## 8. Final recommendation

**Major revision.** The project has a real, useful measurement-validity warning and a competent simulation audit, but the current draft overstates the theoretical novelty, understates the simplicity of the graph result, omits unfavorable decision evidence, and lacks the practical-identifiability study required to connect the algebra to usable sensing. A narrowed, honest, independently reproduced version could meet a small specialist-journal standard; the present version should not be accepted.

## References used for prior-art comparison

- Fazeli et al. (2017), *Identifiability Analysis of Planar Rigid-Body Frictional Contact*. https://doi.org/10.1007/978-3-319-60916-4_38
- Fazeli et al. (2017), *Parameter and Contact Force Estimation of Planar Rigid-Bodies Undergoing Frictional Contact*. https://doi.org/10.1177/0278364917698749
- Verscheure et al. (2009), *Identification of Contact Parameters from Stiff Multi-point Contact Robotic Operations*. https://doi.org/10.1177/0278364909336805
- Chen et al. (2018), *Tactile Sensors for Friction Estimation and Incipient Slip Detection—Toward Dexterous Robotic Manipulation: A Review*. https://doi.org/10.1109/JSEN.2018.2868340
- Sundaralingam & Hermans (2021), *In-Hand Object-Dynamics Inference Using Tactile Fingertips*. https://doi.org/10.1109/TRO.2020.3043675
- Biggs, *Algebraic Graph Theory*, Cambridge University Press. https://books.google.com/books/about/Algebraic_Graph_Theory.html?id=6TasRmIFOxQC
- Gopalan & Ramasubramanian, *On the Maximum Number of Linearly Independent Cycles and Paths in a Network*. https://doi.org/10.1109/TNET.2013.2291208
- Liu, Slotine & Barabási (2013), *Observability of Complex Systems*. https://doi.org/10.1073/pnas.1215508110
- Yoon, Son & Lee (2023), *Comparative Study of Physics Engines for Robot Simulation with Mechanical Interaction*. https://doi.org/10.3390/app13020680
- Henderson et al. (2018), *Deep Reinforcement Learning That Matters*. https://doi.org/10.1609/aaai.v32i1.11694
- Colas, Sigaud & Oudeyer, *How Many Random Seeds? Statistical Power Analysis in Deep Reinforcement Learning Experiments*. https://arxiv.org/abs/1806.08295
- Agarwal et al. (2021), *Deep Reinforcement Learning at the Edge of the Statistical Precipice*. https://arxiv.org/abs/2108.13264
- MuJoCo 4.1.0 official documentation. https://github.com/google-deepmind/mujoco/blob/4.1.0/doc/modeling.rst

## Read-only verification notes

- Saved graph enumeration: 1,093 rows over 3–5 nodes; no enumerated graph contains the disconnected, no-isolated, all-components-non-bipartite case needed to test that part of the general theorem.
- Saved common-state confirmation: 144 rows; all `state_identical=true`; one unique action; max/geometric/min successes 12/17/27 and safety violations 29/21/6.
- Saved decision test: no-probe 10 successes/12 safety violations; anchor 9/4; oracle 8/8. Holm-adjusted anchor-minus-no-probe safety `p=0.09439`.
- Saved friction-cone analysis: developed-slide tangential-norm ratios 0.5, 0.4395, and 0.5 at 0°, 45°, and 90°, respectively.
