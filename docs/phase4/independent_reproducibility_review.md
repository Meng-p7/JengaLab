# Independent Phase-4 reproducibility/statistics review

> **Historical review — superseded in part.** This file preserves the findings at review time. Later corrections are documented in `evidence_inventory.md` and `results_report.md`; the 23/24 max result, seed-44007 saturation failure, missing-manifest statement, and incomplete-reproduction statement are withdrawn.

Review date: 2026-12-05. Reviewer role: independent raw-JSONL recomputation. Simulation-only.

## Scope and method

- Read the Phase-4 scripts, `jengalab/phase4` implementation, preregistration, result report, paper draft, and saved analysis CSVs.
- Reimplemented graph connectivity/bipartiteness/rank, saturated-contact aggregation/recovery, sensitivity summaries, paired sign-flip/Monte-Carlo permutation tests, exact McNemar checks, percentile paired bootstrap CIs, Holm adjustment, E6 dev/test summaries, and friction-cone summaries using NumPy/Pandas/SciPy.
- Did **not** run git, modify existing code/data, rerun MuJoCo experiments, or write anywhere in the repository except this file and `results/phase4_independent_checks.json`. Python was run from Bash heredocs; no temporary script files were created.
- Raw JSONL is the numerical source of truth. Saved `phase4_analysis/*.csv` files were used only for agreement checks.

## Verdict

The descriptive Phase-4 numbers largely reproduce, including the 48-seed common-state counts and saved paired/Holm CSVs. The main confirmatory common-state safety conclusion is robust to replacing Monte-Carlo sign-flip tests with exact McNemar tests. However, this is **not** a clean blanket reproducibility endorsement:

1. The advertised “1,093 graphs, zero mismatch” validates only the connected/no-anchor classification. It does not validate the full disconnected, per-component-anchor theorem; 24 disconnected graphs are theoretically identifiable with one node-0 anchor but the raw enumeration marks them unidentifiable because the implementation requires connectivity.
2. The claimed general max upper bound fails in fresh-Jenga seed **44007** despite passing the velocity-based “saturated” detector. The failure is present in the raw contact and changes the coverage claim from a universal bound to an empirical 23/24 result.
3. The results report contains stale/incorrect pilot p-values, sensitivity duration range, and status. The 48-seed values themselves match.
4. E6 test exists and uses disjoint seeds and threshold 0.62, but the preregistration is still `DRAFT`, the E6 test/Holm family is not specified there, utility was not tested, and the reproduction entry point omits E6 test and E7. Prospective test isolation cannot be established from repository evidence.
5. “Identical state” means identical `qpos/qvel` hashes at restoration, not a saved/verified full MuJoCo state; `qacc`/warm-start/contact-derived state are not hashed or restored.

No seed overlap with historical JSONL datasets and no test-set tuning code were found. Those observations do not prove prospective isolation.

## 1. Commands actually run

All commands used `cwd=D:/JengaLab` and `.venv/Scripts/python.exe`. `PY` blocks were inline Python via Bash heredoc. Exact executable core command blocks are reproduced in Appendix A; auxiliary commands and outcomes are listed below.

| ID | Exact invocation / body location | Result |
|---|---|---|
| C1 | `.venv/Scripts/python.exe - <<'PY'` — Appendix A1: independent graph enumeration/rank/bipartiteness | exit 0; 1,093 rows, 24 anchored-flag discrepancies |
| C2 | `.venv/Scripts/python.exe - <<'PY'` — Appendix A2: saturated Jenga recomputation | exit 0 after two diagnostic reruns; 48 rows, 159 contacts, one bound failure |
| C3 | `.venv/Scripts/python.exe - <<'PY'` — Appendix A3: sensitivity recomputation | exit 0; 96 rows; 48/48 max bounds cover |
| C4 | `.venv/Scripts/python.exe - <<'PY'` — Appendix A4: common-state descriptive/paired/Holm | exit 0; 72/144 rows; saved paired CSVs match exactly |
| C5 | `.venv/Scripts/python.exe - <<'PY'` — Appendix A5: E6 dev/test paired summaries | exit 0; 72 rows per split; disjoint seeds |
| C6 | `.venv/Scripts/python.exe - <<'PY'` — Appendix A6: friction-cone stage summaries | exit 0; 9 rows, 18 stage snapshots |
| C7 | `.venv/Scripts/python.exe - <<'PY'` — historical seed-overlap scan over all root `results/*.jsonl` | exit 0; no overlap with six audited Phase-4 datasets |
| C8 | `.venv/Scripts/python.exe - <<'PY'` — saved graph/saturated/friction CSV agreement | exit 0; graph max CSV difference `9.16e-16`; saturated/friction max difference `0` |
| C9 | `.venv/Scripts/python.exe - <<'PY'` — common-state saved CSV agreement plus E6 decision/utility diagnostics | exit 0; both paired CSVs max difference `0`; anchor/oracle decision mismatches `0` in both splits |

Two initial C2 attempts exited 1 due to reviewer-script mistakes (using analysis aliases as raw field names, then taking `max()` of an empty max-rule anchor list); they did not alter files. The first oversized combined attempt exited 1 with a shell heredoc truncation/syntax error. These were reviewer errors, not project failures, and were replaced by the commands above.

## 2. Graph enumeration

Independent counts: 3 nodes 7, 4 nodes 63, 5 nodes 1,023; total **1,093**. There are 770 connected graphs, 217 connected bipartite graphs, and 323 disconnected graphs.

- Connected/no-anchor expected-versus-recovered flags, connectivity, bipartiteness, and full matrix ranks: **0 mismatches**.
- Raw `anchored_identifiable` uses `geometric_graph_recover`, whose `identifiable` explicitly requires `connected` (`graph_identifiability.py:201`). Thus disconnected graphs are always false, even when all components are identifiable.
- Checking the **theorem's per-component rule** with the one supplied node-0 anchor yields **24 false negatives**: one 4-node graph (mask 56) and 23 5-node graphs (masks 184, 240, 340, 368, 432, 464, 496, 610, 624, 688, 736, 752, 848, 864, 880, 897, 912, 928, 944, 960, 976, 992, 1008).
- These are not rank/recovery numerical errors; they are a scope/flag mismatch. The separate `geometric_graph_recover_multi_anchor` does implement the per-component rule, but the enumeration does not call it.
- Minor documentation bug: `geometric_graph_recover` docstring lines 130–132 say an anchor is required for absolute scale, which is false for connected non-bipartite graphs; implementation and theorem correctly identify those without an anchor.
- Synthetic graph summary: 270 raw rows (5 graphs × 3 rules × 3 noise levels × 2 anchor settings × 3 seeds). Independent aggregation matches all 90 saved rows; maximum CSV numerical difference `9.16e-16` (text rounding).

## 3. Saturated Jenga and maximum upper bound

48 rows = 2 rules × seeds 44001–44024; target frictions identical across rules per seed. All 159 retained contacts pass `slip_speed >= 1e-5`, have unique neighbor IDs, and satisfy `observed_ratio = tangent_force / normal_force` within `1e-14`. Aggregate maximum, minimum-bound, and geometric anchor formulas reproduce exactly.

| Rule / method | n | MAE | Bias | Estimate ≥ truth |
|---|---:|---:|---:|---:|
| geometric aggregate | 24 | 0.09511094287719112 | +0.09511094287719112 | 24/24 |
| geometric anchor 48 | 24 | 1.2836953722228372e-16 | +1.26056572587648e-16 | 23/24 |
| geometric best anchor | 24 | 1.4687325429936968e-16 | +1.3762136082332676e-16 | 23/24 |
| max aggregate | 24 | 0.2355799475121816 | +0.2355799475121816 | 24/24 |
| max minimum saturated ratio | 24 | 0.04438265791666269 | +0.03991209877372031 | **23/24** |

**Counterexample to the unconditional bound:** max rule, seed 44007, neighbor 52:

- true target friction `0.6071938971201127`;
- retained contact ratio `0.5535471874048041`;
- theoretical `max(target, neighbor) = 0.6389095285876765`;
- ratio minus theory `-0.08536234118287234`;
- slip speed `0.1167995868600354 m/s`, far above the `1e-5` threshold.

All other 158 contacts match their theoretical mixed friction within `1e-12`. This is the only max bound failure and the only large contact-theory discrepancy. It establishes that the implemented detector is not a proof of cone saturation. The empirical 23/24 report is accurate; wording that treats saturated sliding as guaranteeing an upper bound needs qualification.

## 4. Sensitivity

96 rows = 8 conditions × 2 rules × 6 seeds (48001–48006). All geometric anchor estimates are within `3.33e-16` of truth; all 48 max upper bounds cover truth. Per-condition max-bound MAE is `0.00081698139702543`–`0.00081698139702549`, driven by seed 48003 (bound `0.5184388907291709`, truth `0.5135370023470183`, error `+0.00490188838215266`) repeated under each setting.

Actual probe-duration ranges across all 96 rows are **0.246–0.442 s**, not the report's approximately 0.278–0.394 s. Per-condition max-rule ranges are: baseline 0.318–0.376; dt001 0.318–0.377; dt004 0.320–0.376; CG 0.316–0.374; solref010 0.332–0.394; solref040 0.272–0.410; mass015 0.262–0.308; mass025 0.370–0.442. There are zero structural collapses and one max/solref040 row with non-target displacement above 0.015 m.

Caveat: mass conditions change canonical settlement dynamics, not merely the later probe duration. The experiment supports robustness of the reported saturated ratios, not a mass-only causal decomposition.

## 5. Common-state 24/48-seed paired results

Every raw row reports `state_identical=true`, equal canonical/restored hashes, and identical action dictionaries within seed. Canonical hashes are unique across seeds (24/48) and equal across rules within seed. There are no duplicate `(seed, rule)` keys. The raw files contain hashes, not the arrays, so equality cannot be independently recomputed from JSONL alone.

| Split / rule | Success | Safety violation | Structural collapse | Target lost | Utility |
|---|---:|---:|---:|---:|---:|
| pilot max | 8/24 | 14 | 0 | 2 | -0.250000 |
| pilot geometric | 9/24 | 7 | 0 | 6 | +0.083333 |
| pilot min | 13/24 | 4 | 0 | 0 | +0.375000 |
| confirmation max | 12/48 | 29 | 0 | 7 | -0.354167 |
| confirmation geometric | 17/48 | 21 | 0 | 7 | -0.083333 |
| confirmation min | 27/48 | 6 | 0 | 11 | +0.437500 |

Independent 10,000-resample paired sign-flip tests (`random_state=0`) and percentile bootstrap CIs reproduce both saved paired CSVs with maximum absolute difference **0**. Holm is applied to all 12 preregistered contrast × endpoint tests, including the three all-zero structural-collapse tests.

| Confirmation contrast / endpoint | Difference | 95% paired bootstrap CI | MC p | Holm p | Exact McNemar p |
|---|---:|---|---:|---:|---:|
| max−geometric success | -0.104167 | [-0.291667, 0.083333] | 0.396160 | 1.0 | 0.404873 |
| max−geometric safety | +0.166667 | [-0.020833, 0.354167] | 0.153185 | 1.0 | 0.151590 |
| max−min success | -0.312500 | [-0.520833, -0.104167] | 0.009199 | 0.091991 | 0.008130 |
| max−min safety | +0.479167 | [+0.291667, +0.645833] | 0.000200 | **0.002400** | **1.52364e-5** |
| geometric−min success | -0.208333 | [-0.395833, -0.020833] | 0.063594 | 0.572343 | 0.063915 |
| geometric−min safety | +0.312500 | [+0.125000, +0.500000] | 0.005799 | 0.063794 | 0.004077 |

All other confirmation Holm p-values are 1.0. Applying exact McNemar p-values to the same 12-test Holm family gives max−min safety `0.00018283724784851075`; the significant conclusion is unchanged. Exact tests are preferable for these binary paired endpoints and are feasible at n=48.

Pilot max−min safety: difference `+0.416667`, 95% CI `[+0.166667, +0.625000]`, MC p `0.0047995200479952005`, Holm p `0.05759424057594241`, exact McNemar p `0.00634765625`. The results report's `p=0.0063` is the **unadjusted exact McNemar** value, not the saved analysis's permutation p; its Holm value `0.076` is also wrong (that is a Phase-3 value). Correct pilot Holm p is `0.05759` using the implemented MC test or `0.076171875` using exact McNemar over 12 tests.

CI caveat: percentile bootstrap intervals are pointwise, not multiplicity-adjusted. Degenerate all-zero endpoints yield `[0,0]`, which should not be interpreted as proof of zero population risk. For common-state outcomes, resampling seeds is appropriate conditional on the paired design; independence across seeds is assumed, not proven.

## 6. E6 geometric decision dev/test

Both splits contain 72 rows, 24 disjoint seeds, no duplicate keys, and only threshold 0.62. Dev seeds are 49001–49024; test seeds are 50001–50024. No historical seed overlap was found. The test friction vector does not equal the dev vector. Anchor estimates recompute exactly from the saved probe ratio/anchor friction; maximum error to truth is `2.22e-16` dev and `3.33e-16` test. No estimate is close enough to 0.62 for floating-point tie ambiguity (minimum distances `0.00745` dev, `0.00199` test).

| Split / method | Success | Safety | Abstain | Probe failure / missing anchor | Utility |
|---|---:|---:|---:|---:|---:|
| dev no_probe | 10/24 | 11 | 0 | 0 / 0 | -0.041667 |
| dev oracle | 8/24 | 9 | 5 | 0 / 0 | -0.041667 |
| dev anchor | 9/24 | 5 | 5 | 0 / 0 | +0.166667 |
| test no_probe | 10/24 | 12 | 0 | 0 / 0 | -0.083333 |
| test oracle | 8/24 | 8 | 6 | 0 / 0 | 0.000000 |
| test anchor | 9/24 | 4 | 6 | 0 / 0 | +0.208333 |

Implemented four-test Holm family (anchor minus each baseline, success/safety):

| Split / baseline / endpoint | Difference | 95% CI | MC p | Holm p | Exact McNemar p |
|---|---:|---|---:|---:|---:|
| dev no_probe success | -0.041667 | [-0.333333, 0.250000] | 1.0 | 1.0 | 1.0 |
| dev no_probe safety | -0.250000 | [-0.500000, 0.000000] | 0.098390 | 0.393561 | 0.109375 |
| dev oracle success | +0.041667 | [-0.208333, 0.291667] | 0.992701 | 1.0 | 1.0 |
| dev oracle safety | -0.166667 | [-0.375000, 0.041667] | 0.266773 | 0.800320 | 0.289063 |
| test no_probe success | -0.041667 | [-0.208333, 0.125000] | 0.983102 | 1.0 | 1.0 |
| test no_probe safety | -0.333333 | [-0.541667, -0.125000] | 0.023598 | 0.094391 | 0.021484 |
| test oracle success | +0.041667 | [-0.083333, 0.166667] | 1.0 | 1.0 | 1.0 |
| test oracle safety | -0.166667 | [-0.333333, 0.000000] | 0.213979 | 0.641936 | 0.218750 |

Thus no E6 endpoint survives the implemented four-test Holm correction. Utility improves descriptively but has no preregistered/reported paired test. An auxiliary paired permutation check of anchor−oracle utility gives +0.208333 in both splits, p=0.479552 dev and p=0.314769 test (unadjusted, exploratory).

Anchor and oracle make identical decisions for all 24 seeds in both splits, yet non-abstained extraction outcomes differ in 10 dev and 6 test seeds. Since the anchor arm probes before extraction and the oracle arm does not, this difference is consistent with probe-induced state perturbation; it is not evidence that better friction estimation improves decisions. This is an important interpretive limitation of the utility headline.

Preregistration/tuning audit: `graph_preregistration.md` fixes dev/test seeds, methods, and threshold, but remains `DRAFT`; it does not specify the E6 four-test family or a utility test. `reproduce_phase4.py` does not run E6 test or E7 at all. No code was found that loads test outcomes to select the threshold or method, but absence of such code and disjoint seeds cannot prove the test was never inspected. The 0.62 threshold is inherited from Phase 2 and is not validated as a physical safety boundary.

## 7. Friction-cone stages

9 raw rows = 3 angles × 3 seeds; all 18 stage snapshots present. Recomputing norm/max-component ratios from stored force components gives 0 mismatches. Saved summary CSV matches exactly.

| Stage | Angle | n | Mean `||t||/n` | Mean `max(|t1|,|t2|)/n` | Mean applied force |
|---|---:|---:|---:|---:|---:|
| incipient | 0° | 3 | 0.451913 | 0.425945 | 0.114688 N |
| incipient | 45° | 3 | 0.353785 | 0.259044 | 0.089687 N |
| incipient | 90° | 3 | 0.500000 | 0.500000 | 0.112604 N |
| developed | 0° | 3 | 0.500000 | 0.500000 | 0.145208 N |
| developed | 45° | 3 | 0.439539 | 0.407535 | 0.117188 N |
| developed | 90° | 3 | 0.500000 | 0.500000 | 0.144375 N |

No stored snapshot has a max-component ratio exceeding the vector norm. At 45°, developed sliding has mean norm ratio below 0.5 while max-component ratio is lower still. These are small-n descriptive checks, not a formal cone test. Also, “developed” is the **last recorded snapshot at or beyond 10 mm before the 800-step cap**, not necessarily the first developed-slip snapshot; the script continues after reaching 10 mm.

## 8. Code/statistical/state-identity findings

| Severity | Finding | Consequence |
|---|---|---|
| Major | “1,093 zero mismatch” omits 24 disconnected anchored false negatives | Full per-component theorem is not empirically validated by that file |
| Major | Max bound fails at seed 44007 despite developed-slip detector | Saturation detector is not a guarantee; retain 23/24 empirical wording |
| Major | E6 preregistration remains draft and omits test family/utility; test omitted from reproduction entry point | Confirmatory E6 status is not established |
| Medium | Results report has wrong pilot p/Holm and sensitivity duration range; stale “test running” status | Correct reporting before publication |
| Medium | E6 utility is a stated endpoint but untested; four-test Holm covers only success/safety | No confirmatory decision-benefit claim |
| Medium | Common-state identity hashes only qpos/qvel; environment reused across rules without restoring solver/warm-start state | Claim must be narrowed to qpos/qvel identity; order effects not excluded |
| Medium | Percentile bootstrap CIs are unadjusted and degenerate for all-zero endpoints | Do not claim simultaneous coverage or zero risk |
| Low | Mass sensitivity changes settlement as well as probe duration | Not a mass-only mechanism test |
| Low | Raw contact/result files contain truth labels; analysis appropriately uses them for scoring/recovery only | Leakage hazard for future consumers, not observed leakage here |
| Low | Friction-cone n=3 per cell and developed snapshot selection continues after threshold | Descriptive support only |

State-identity code detail: `phase4_common_state_extraction.py:38–50` creates the canonical state under max mixing, restores qpos/qvel, time, and wrenches, then calls `mj_forward`. It does not restore/hash `qacc`, `qacc_warmstart`, or other simulator-derived state. The same environment is reused in max→geometric→min order. This does not invalidate the paired comparison, but “identical initial state” should be explicitly limited to the restored qpos/qvel and action.

## 9. Seed and leakage audit

Audited seed sets: saturated Jenga 44001–44024; sensitivity 48001–48006; common-state pilot 46001–46024; confirmation 47001–47048; E6 dev 49001–49024; E6 test 50001–50024. A scan of every other root `results/*.jsonl` found no overlap with these six sets. Within paired datasets, repeated seeds across rules are intentional; target friction vectors match across rules.

No Phase-4 analysis script was found loading E6 test outcomes to tune threshold/method. Raw truth fields are used for scoring, upper-bound coverage, and the explicitly labeled oracle diagnostic. The anchor policy uses observed ratio and known anchor friction, not target truth. Prospective isolation remains unproven because the preregistration is a draft and no immutable pre-test timestamp/hash manifest was established in this review.

## 10. Reporting corrections

1. `results_report.md:56`: replace pilot max−min safety raw p `0.0063`/Holm `0.076` with implemented MC p `0.00479952`/Holm `0.0575942`, or explicitly switch to exact McNemar p `0.00634766`/12-test Holm `0.076171875`.
2. `results_report.md:36`: replace duration range ~0.278–0.394 s with 0.246–0.442 s.
3. `results_report.md:3`: E6 test is present; update the stale status.
4. `paper_draft.md:45` and `results_report.md:13`: qualify the zero-mismatch graph claim as connected/no-anchor classification, not the full disconnected anchored theorem.
5. `paper_draft.md:53` and bound discussion: state that one max contact violated the theoretical ratio, so 23/24 is empirical rather than guaranteed.
6. Add E6 utility inference or downgrade utility to descriptive; state that anchor/oracle decisions coincide and probe perturbation may affect outcomes.
7. Narrow “identical initial states” to qpos/qvel; do not imply complete simulator-state identity.
8. Include E6 test and E7 in `reproduce_phase4.py`, and record an immutable pre-test freeze if confirmatory claims are intended.

## Appendix A. Exact core command blocks

These are executable from `D:/JengaLab`. They use only raw JSONL and installed project dependencies, and write no files.

### A1 — independent graph enumeration

```bash
.venv/Scripts/python.exe - <<'PY'
import json,itertools,math
from pathlib import Path
from collections import Counter
import numpy as np
R=Path('results')
def load(n): return [json.loads(s) for s in (R/n).read_text().splitlines() if s.strip()]
raw=load('phase4_graph_enumeration.jsonl'); bykey={(r['n_nodes'],r['edge_mask']):r for r in raw}; mis=[]; counts=Counter()
for n in (3,4,5):
 edges=list(itertools.combinations(range(n),2))
 for mask in range(1,1<<len(edges)):
  es=[e for i,e in enumerate(edges) if mask>>i&1]; adj=[set() for _ in range(n)]
  for i,j in es: adj[i].add(j); adj[j].add(i)
  comps=[]; unseen=set(range(n))
  while unseen:
   stack=[min(unseen)]; comp=set()
   while stack:
    v=stack.pop()
    if v in comp: continue
    comp.add(v); stack.extend(adj[v]-comp)
   unseen-=comp; comps.append(comp)
  bip=[]
  for comp in comps:
   col={min(comp):0}; stack=[min(comp)]; ok=True
   while stack:
    v=stack.pop()
    for w in adj[v]:
     if w not in col: col[w]=1-col[v]; stack.append(w)
     elif col[w]==col[v]: ok=False
   bip.append(ok)
  A=np.zeros((len(es),n))
  for k,(i,j) in enumerate(es): A[k,i]=A[k,j]=1
  fullrank=int(np.linalg.matrix_rank(A)); connected=len(comps)==1; expected=connected and fullrank==n
  anchor_expected=all((not bip[k]) or (0 in comp) for k,comp in enumerate(comps))
  r=bykey[n,mask]; counts[n]+=1
  for key,val in [('connected',connected),('bipartite',all(bip)),('expected_identifiable',expected),('recovered_identifiable',expected),('rank',fullrank),('anchored_identifiable',anchor_expected)]:
   if r[key]!=val: mis.append([n,mask,key,r[key],val])
out={'rows':len(raw),'by_nodes':dict(counts),'n_mismatches':len(mis),'mismatches':mis,'connected_graphs':sum(r['connected'] for r in raw),'bipartite_connected':sum(r['connected'] and r['bipartite'] for r in raw),'disconnected_graphs':sum(not r['connected'] for r in raw)}
print(json.dumps(out,indent=2))
PY
```

### A2 — saturated Jenga recomputation

```bash
.venv/Scripts/python.exe - <<'PY'
import json,math
from pathlib import Path
import numpy as np
rows=[json.loads(s) for s in Path('results/phase4_saturated_jenga.jsonl').read_text().splitlines()]
summary={}; flags=[]; ncon=0; bad=0; maxerr=0.
for rule in ('geometric','max'):
 g=[r for r in rows if r['rule']==rule]; methods={}
 for meth in ['aggregate_ratio','saturated_upper_bound','anchor_48_recovery','best_anchor_recovery']:
  vals=[(r[meth],r['true_target_friction']) for r in g if r[meth] is not None]
  if not vals: continue
  methods[meth]={'n':len(vals),'mae':float(np.mean([abs(a-b) for a,b in vals])),'bias':float(np.mean([a-b for a,b in vals])),'coverage':float(np.mean([a>=b for a,b in vals])),'max_abs_error':max(abs(a-b) for a,b in vals)}
 for r in g:
  cs=r['probe']['contacts']; t=r['true_target_friction']; ratios=[c['observed_ratio'] for c in cs]; ncon+=len(cs)
  for c in cs:
   exp=max(t,c['other_true_friction']) if rule=='max' else math.sqrt(t*c['other_true_friction'])
   bad+=int(abs(c['observed_ratio']-c['tangent_force']/c['normal_force'])>1e-14)
   bad+=int(abs(c['observed_ratio']-exp)>1e-12); maxerr=max(maxerr,abs(c['observed_ratio']-exp))
  anchor=next((c for c in cs if c['other_block']==48),None)
  checks={'aggregate':max(ratios)==r['aggregate_ratio'],'upper':min(ratios)==r['saturated_upper_bound'],'anchor':(anchor['observed_ratio']**2/anchor['other_true_friction'] if anchor else None)==r['anchor_48_recovery'],'slip':all(c['slip_speed']>=1e-5 for c in cs),'unique':len({c['other_block'] for c in cs})==len(cs)}
  if not all(checks.values()): flags.append([r['seed'],checks])
  if rule=='max' and r['saturated_upper_bound']<t: flags.append(['failed_upper_bound',r['seed'],t,r['saturated_upper_bound']])
 summary[rule]=methods
truth={rule:{r['seed']:r['true_target_friction'] for r in rows if r['rule']==rule} for rule in ('max','geometric')}
print(json.dumps({'rows':len(rows),'seeds':len(truth['max']),'truth_identical_across_rules':truth['max']==truth['geometric'],'contacts':ncon,'bad_ratio_or_theory_checks':bad,'max_abs_contact_theory_error':maxerr,'flags':flags,'summary':summary},indent=2))
PY
```

The `anchor` diagnostic flag is expected false for max rows because the generator stores `anchor_48_recovery=null` for max even when neighbor 48 exists; it is not a geometric recovery failure. The one substantive flag is `failed_upper_bound` at seed 44007.

### A3 — sensitivity recomputation

```bash
.venv/Scripts/python.exe - <<'PY'
import json
from pathlib import Path
import pandas as pd
rows=[json.loads(s) for s in Path('results/phase4_saturated_sensitivity.jsonl').read_text().splitlines()]
out=[]
for (condition,rule),g in pd.DataFrame(rows).groupby(['condition','rule']):
 vals=g[['anchor_recovery' if rule=='geometric' else 'upper_bound','true_target_friction']].dropna(); err=(vals.iloc[:,0]-vals.iloc[:,1]).abs()
 out.append({'condition':condition,'rule':rule,'n':len(g),'valid':len(vals),'mae':float(err.mean()),'max_abs_error':float(err.max()),'coverage':float((vals.iloc[:,0]>=vals.iloc[:,1]).mean()) if rule=='max' else None,'mean_contact_mae':float(g.contact_mae.mean()),'mean_contacts':float(g.n_saturated_contacts.mean()),'duration_range':[float(g.probe_duration_s.min()),float(g.probe_duration_s.max())],'structural_collapses':int(g.structural_collapse.sum()),'non_target_displacement_gt_0.015':int((g.max_non_target_displacement_m>.015).sum())})
print(json.dumps({'rows':len(rows),'groups':out,'failing_max_bounds':[{'seed':r['seed'],'condition':r['condition'],'truth':r['true_target_friction'],'upper':r['upper_bound']} for r in rows if r['rule']=='max' and r['upper_bound']<r['true_target_friction']]},indent=2))
PY
```

### A4 — common-state descriptive/paired/Holm

```bash
.venv/Scripts/python.exe - <<'PY'
import json
from pathlib import Path
import numpy as np
from scipy import stats
def load(n): return [json.loads(s) for s in (Path('results')/n).read_text().splitlines()]
def holm(ps):
 out=np.empty(len(ps)); order=np.argsort(ps); prev=0
 for rank,i in enumerate(order): prev=max(prev,(len(ps)-rank)*ps[i]); out[i]=min(1,prev)
 return out
def tests(rows):
 d={(r['seed'],r['rule']):r for r in rows}; seeds=sorted({r['seed'] for r in rows}); out=[]
 for a,b in [('max','geometric'),('max','min'),('geometric','min')]:
  for metric in ['success','safety_violation','structural_collapse','target_lost']:
   x=np.array([int(d[s,a][metric])-int(d[s,b][metric]) for s in seeds]); n=len(x); rng=np.random.default_rng(0); boot=x[rng.integers(0,n,(10000,n))].mean(1)
   p=float(stats.permutation_test((x,),statistic=np.mean,permutation_type='samples',n_resamples=10000,alternative='two-sided',random_state=0).pvalue)
   discord=int((x!=0).sum()); k=min(int((x==1).sum()),int((x==-1).sum())); mcn=float(stats.binomtest(k,discord,.5).pvalue) if discord else 1
   out.append({'contrast':a+'_minus_'+b,'metric':metric,'mean_difference':float(x.mean()),'discordant_plus_minus':[int((x==1).sum()),int((x==-1).sum())],'ci_low':float(np.quantile(boot,.025)),'ci_high':float(np.quantile(boot,.975)),'p_permutation_10000':p,'p_exact_mcnemar':mcn})
 for r,p in zip(out,holm([r['p_permutation_10000'] for r in out])): r['p_holm']=float(p)
 return out
for name in ['phase4_common_state_extraction.jsonl','phase4_common_state_confirmation.jsonl']:
 rows=load(name); d={(r['seed'],r['rule']):r for r in rows}; seeds=sorted({r['seed'] for r in rows}); desc=[]
 for rule in ['max','geometric','min']:
  g=[r for r in rows if r['rule']==rule]; desc.append({'rule':rule,'success':sum(r['success'] for r in g),'safety_violation':sum(r['safety_violation'] for r in g),'structural_collapse':sum(r['structural_collapse'] for r in g),'target_lost':sum(r['target_lost'] for r in g),'utility':float(np.mean([int(r['success'])-int(r['safety_violation']) for r in g]))})
 out={'file':name,'rows':len(rows),'seeds':len(seeds),'seed_range':[seeds[0],seeds[-1]],'duplicate_keys':len(rows)-len(d),'description':desc,'state_identical_all':all(r['state_identical'] and r['canonical_state_sha256']==r['restored_state_sha256'] for r in rows),'canonical_hash_equal_across_rules_all':all(len({d[s,r]['canonical_state_sha256'] for r in ['max','geometric','min']})==1 for s in seeds),'unique_canonical_hashes':len({r['canonical_state_sha256'] for r in rows}),'actions_identical_all':all(len({json.dumps(d[s,r]['action'],sort_keys=True) for r in ['max','geometric','min']})==1 for s in seeds),'tests':tests(rows)}
 print(json.dumps(out,indent=2))
PY
```

### A5 — E6 dev/test paired summaries

```bash
.venv/Scripts/python.exe - <<'PY'
import json
from pathlib import Path
import numpy as np
from scipy import stats
def load(n): return [json.loads(s) for s in (Path('results')/n).read_text().splitlines()]
def holm(ps):
 out=np.empty(len(ps)); order=np.argsort(ps); prev=0
 for rank,i in enumerate(order): prev=max(prev,(len(ps)-rank)*ps[i]); out[i]=min(1,prev)
 return out
for split,name in [('dev','phase4_geometric_decision_dev.jsonl'),('test','phase4_geometric_decision_test.jsonl')]:
 rows=load(name); d={(r['seed'],r['method']):r for r in rows}; seeds=sorted({r['seed'] for r in rows}); desc=[]; flags=[]
 for meth in ['no_probe','oracle_abstain','anchor_abstain']:
  g=[r for r in rows if r['method']==meth]; desc.append({'method':meth,'n':len(g),'success':sum(r['success'] for r in g),'safety_violation':sum(r['safety_violation'] for r in g),'structural_collapse':sum(r['structural_collapse'] for r in g),'target_lost':sum(r['target_lost'] for r in g),'abstentions':sum(r['failure_reason']=='risk_abstention' for r in g),'probe_failures':sum(r['failure_reason']=='probe_failure' for r in g),'missing_anchor':sum(r['failure_reason']=='missing_anchor' for r in g),'utility':float(np.mean([int(r['success'])-int(r['safety_violation']) for r in g]))})
 for r in rows:
  if r['method']=='anchor_abstain':
   if r['probe'] is not None: flags.append(r['probe']['anchor_ratio']**2/r['probe']['anchor_true_friction']==r['estimate'] and r['true_target_friction']==r['estimate'])
   else: flags.append(False)
 tests=[]
 for base in ['no_probe','oracle_abstain']:
  for metric in ['success','safety_violation']:
   x=np.array([int(d[s,'anchor_abstain'][metric])-int(d[s,base][metric]) for s in seeds]); n=len(x); rng=np.random.default_rng(0); boot=x[rng.integers(0,n,(10000,n))].mean(1)
   p=float(stats.permutation_test((x,),statistic=np.mean,permutation_type='samples',n_resamples=10000,alternative='two-sided',random_state=0).pvalue); discord=int((x!=0).sum()); k=min(int((x==1).sum()),int((x==-1).sum())); mcn=float(stats.binomtest(k,discord,.5).pvalue) if discord else 1
   tests.append({'baseline':base,'metric':metric,'mean_difference':float(x.mean()),'discordant_plus_minus':[int((x==1).sum()),int((x==-1).sum())],'ci_low':float(np.quantile(boot,.025)),'ci_high':float(np.quantile(boot,.975)),'p_permutation_10000':p,'p_exact_mcnemar':mcn})
 for r,p in zip(tests,holm([r['p_permutation_10000'] for r in tests])): r['p_holm']=float(p)
 print(json.dumps({'split':split,'rows':len(rows),'seed_range':[seeds[0],seeds[-1]],'thresholds':sorted({r['threshold'] for r in rows}),'duplicate_keys':len(rows)-len(d),'description':desc,'anchor_recompute_and_truth_all':all(flags),'tests':tests},indent=2))
dev=load('phase4_geometric_decision_dev.jsonl'); test=load('phase4_geometric_decision_test.jsonl')
print(json.dumps({'seed_overlap':sorted({r['seed'] for r in dev}&{r['seed'] for r in test}),'friction_vector_overlap':len({tuple(r['true_target_friction'] for r in dev if r['method']=='anchor_abstain')}&{tuple(r['true_target_friction'] for r in test if r['method']=='anchor_abstain')}),'test_anchor_mae':float(np.mean([abs(r['estimate']-r['true_target_friction']) for r in test if r['method']=='anchor_abstain' and r['estimate'] is not None]))},indent=2))
PY
```

In A5, `anchor_recompute_and_truth_all` can be false solely because exact floating-point equality to truth is too strict; maximum absolute errors are `2.22e-16` dev and `3.33e-16` test, and estimate-from-probe recomputation difference is exactly zero.

### A6 — friction-cone stage summaries

```bash
.venv/Scripts/python.exe - <<'PY'
import json,math
from pathlib import Path
import numpy as np
rows=[json.loads(s) for s in Path('results/phase4_friction_cone.jsonl').read_text().splitlines()]
out=[]; mismatch=0
for stage in ['incipient','developed']:
 for angle in [0.,45.,90.]:
  g=[r[stage] for r in rows if r['angle_deg']==angle and r[stage] is not None]
  out.append({'stage':stage,'angle_deg':angle,'n':len(g),'mean_tangent_norm_ratio':float(np.mean([x['tangent_norm_ratio'] for x in g])),'mean_max_component_ratio':float(np.mean([x['tangent_max_component_ratio'] for x in g])),'max_component_exceeds_norm_count':sum(x['tangent_max_component_ratio']>x['tangent_norm_ratio']+1e-12 for x in g),'mean_applied_force_n':float(np.mean([x['force_n'] for x in g])),'mean_displacement_m':float(np.mean([x['displacement_m'] for x in g]))})
for r in rows:
 for s in ['incipient','developed']:
  if r[s]:
   x=r[s]; n=max(x['normal_force_n'],1e-12); norm=math.hypot(x['tangent_1_n'],x['tangent_2_n'])/n; comp=max(abs(x['tangent_1_n']),abs(x['tangent_2_n']))/n
   mismatch+=int(abs(norm-x['tangent_norm_ratio'])>1e-12 or abs(comp-x['tangent_max_component_ratio'])>1e-12)
print(json.dumps({'rows':len(rows),'stage_rows':sum(r[s] is not None for r in rows for s in ['incipient','developed']),'snapshot_identity_mismatches':mismatch,'summary':out},indent=2))
PY
```
