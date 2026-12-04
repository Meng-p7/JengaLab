# Experiment result analysis guide

`jengalab/analysis.py` provides reusable statistical summaries and headless plots for
episode-level experiment results. `scripts/analyze_results.py` is the command-line
entry point. The utilities use only NumPy, pandas, SciPy, and Matplotlib and do not
import the simulator.

## Input contract

Supply one JSONL object per line or one CSV row per episode. The required fields are:

| Field | Contract |
| --- | --- |
| `scenario_id` | Non-empty scenario identifier; numeric values are normalized to text. |
| `seed` | Integer-valued seed; normalized to canonical integer text. |
| `algorithm` | Non-empty algorithm identifier. |
| `success` | Boolean; CSV/JSONL values `true`/`false`, `1`/`0`, `yes`/`no` are accepted. |

The combination `(scenario_id, seed, algorithm)` must be unique. A repeated triple is
rejected because silently aggregating it would change the experimental unit and could
bias paired comparisons. Arbitrary additional columns are allowed and preserved by
`validate_results`; they can also be used as grouping columns.

Optional recognized fields are:

- Boolean: `collapse`.
- Nonnegative finite numeric values: `target_extracted`, `target_clearance`,
  `final_target_clearance`, `non_target_max_displacement`, `tower_height_loss`,
  `max_tilt_deg`, `extraction_time`, `sim_time`, and `wall_time`.
- `target_extracted` must be integer-valued when present.
- `failure_reason`: string or missing.

Optional fields may be missing for an episode. Missing metrics are excluded from that
metric's summaries and from paired comparisons only when either side of a pair is
missing. Present invalid values are errors rather than silently dropped data. Units
are not inferred: displacement, height, tilt, and time plots use the recorded units.

## Command-line usage

Run from the repository root with the project virtual environment:

```powershell
.\.venv\Scripts\python.exe -B scripts\analyze_results.py `
  --input results\episodes.jsonl `
  --output-dir results\analysis `
  --baseline static `
  --metric success `
  --metric tower_height_loss `
  --bootstrap 10000 `
  --seed 0
```

CSV input works the same way. `--group-by algorithm` is the default; repeat
`--group-by` to add metadata columns, for example `--group-by algorithm --group-by
metadata_tag`. Without `--baseline`, paired comparisons are omitted. The default
paired metrics are `success` only. Use `--formats png svg` (the default) or one of
those formats, and `--no-plots` to generate tables only.

The command writes:

- `summary.json`: validated episode counts, parameters, grouped summaries, failure
  counts, optional paired comparisons, figure paths, and caveats. Missing/nonfinite
  report values are serialized as JSON `null`, never non-standard `NaN`.
- `grouped_summary.csv`: episode/success/failure counts, success rate and CI, and
  per-metric count, mean, sample standard deviation, quartiles, minimum, and maximum.
- `failure_reason_counts.csv`: reasons among unsuccessful episodes, counts, and the
  denominator used for each fraction. Missing reasons appear as `(missing)` so counts
  reconcile with all failures.
- `paired_comparisons.csv`: present when `--baseline` is supplied.
- `success_rates.png` / `.svg`: grouped success rates with 95% bootstrap CIs by default.
- `outcome_distributions.png` / `.svg`: box plots for displacement and tower height
  loss when those fields contain observations.
- `runtime_scaling.png` / `.svg`: positive `wall_time` versus `sim_time` observations
  on log-log axes, with descriptive per-algorithm linear fits in log space.

Existing files with these output names are overwritten. Choose a new `--output-dir`
when retaining earlier reports.

## Statistical methods and assumptions

### Success-rate confidence intervals

Success rates are episode-level proportions. The CLI computes two-sided percentile
bootstrap intervals by resampling episodes with replacement within each group. The
number of resamples and random seed are recorded in `summary.json`.

These intervals assume independent, representative episodes. They do not account for
clustering by scenario, shared random seeds, nonrandom scenario selection, or repeated
measurements within a scenario. Percentile intervals can be degenerate at 0% or 100%
and are not a substitute for an adequately powered design. A group with fewer than 10
episodes is still summarized, but `success_ci_reliable` is false.

### Paired comparisons

Comparisons join rows on the exact normalized `(scenario_id, seed)` pair and compare
each non-baseline algorithm with the selected baseline. Unshared pairs are excluded;
the reported `n_pairs` is the complete-pair denominator for that metric. The effect is
`candidate - baseline`, so a positive success difference favors the candidate.

- **Binary outcomes** (`success` and `collapse`): two-sided paired sign-flip
  permutation test on the mean difference. Up to 16 complete pairs, the exact
  sign-flip distribution is enumerated. Larger samples use 10,000 Monte Carlo
  permutations. `p_value_type` records which calculation was used.
- **Continuous metrics**: two-sided Wilcoxon signed-rank test with SciPy's automatic
  p-value method and Wilcoxon handling of zero differences. This test assumes the
  paired differences are symmetric. All-zero differences return `p_value = 1`.
- **Effect interval**: two-sided paired percentile bootstrap of the mean difference.
  Entire pairs are resampled together, preserving the within-pair relationship.

Fewer than 10 complete pairs produces `status = "underpowered"`; no pairs produces
`"not_testable"`. For at least 10 pairs, `"nominal_signal"` means only that the
unadjusted exploratory p value is below `--alpha`. It is **not** a confirmatory
significance claim. `"no_nominal_signal"` is not evidence of equivalence.

P values are not adjusted for multiple algorithms, metrics, subgroups, or repeated
looks. Inspect effect sizes, intervals, denominators, and the full analysis plan.
Scenario/seed pairs are assumed independent; if several seeds per scenario or other
clusters are analyzed, use a cluster-aware or hierarchical analysis instead. The
Wilcoxon p value and mean-difference bootstrap interval target different aspects of
the distribution and need not agree in small or skewed samples.

### Failure reasons and runtime plots

Failure-reason fractions use unsuccessful episodes in the selected group as the
denominator; they are descriptive counts, not independent categories for a chi-square
test. Runtime plots exclude zero/negative times because of the log scale. Their fits
are descriptive and do not establish asymptotic complexity or causal runtime effects.

## Python API

```python
from jengalab.analysis import (
    failure_reason_counts,
    grouped_summaries,
    load_results,
    paired_comparisons,
    plot_results,
)

episodes = load_results("results/episodes.jsonl")
summary = grouped_summaries(episodes, group_by=["algorithm"], random_state=0)
failures = failure_reason_counts(episodes)
comparison = paired_comparisons(
    episodes,
    baseline="static",
    metrics=["success", "tower_height_loss"],
    random_state=0,
)
figures = plot_results(episodes, "results/analysis", random_state=0)
```

`validate_results`, `bootstrap_ci`, and `paired_bootstrap_ci` are also public. Input
frames are copied during validation; public analysis functions do not intentionally
mutate caller data. Invalid schemas raise `AnalysisError`.

## Tests

The synthetic tests cover schema errors, JSONL/CSV loading, reproducibility and bounds
of bootstrap intervals, grouped summaries, failure denominators, exact and Monte Carlo
paired permutation paths, Wilcoxon comparisons, missing/unshared pairs, small-sample
labels, figure signatures, and CLI outputs/error handling.

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests/test_analysis.py -q
```
