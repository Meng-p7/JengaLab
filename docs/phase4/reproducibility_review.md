# JengaLab Phase 3 independent reproducibility review

Date: 2026-12-05
Scope: independent raw-record recomputation only; no git commands were run and no existing code/data were edited.

## Verdict

The reported descriptive numbers reproduce from the raw records, and the saved 24-seed inference CSVs are byte-for-byte reproducible. All 29 hashes listed in the Phase-3 freeze manifest match. However, the package is not fully clean for confirmatory reuse: the implementation called a “censored” posterior is not censored, the freeze is post-hoc and incomplete, and the paired-result JSONL files have no generating script or test metadata. No actual data leakage or accidental cross-phase seed reuse was found.

## Commands run

```bash
.venv/Scripts/python.exe C:/Users/rain/AppData/Local/Temp/jengalab_phase3_review.py > C:/Users/rain/AppData/Local/Temp/jengalab_phase3_review_output.json
.venv/Scripts/python.exe scripts/phase3_analyze_inference.py --input results/phase3_jenga_mixing_confirmation.jsonl --output-dir C:/Users/rain/AppData/Local/Temp/jengalab_phase3_inference_review
PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_phase3_inference.py
```

The temporary audit script independently reimplemented the posterior and paired calculations from raw JSONL; it did not import the Phase-3 inference implementation. The project analysis script was rerun only to a temporary directory outside the repository.

## Recomputed results

| Check | Independent result | Saved/reported | Outcome |
|---|---:|---:|---|
| Two-block design | 81 runs; 27 rule/friction pairs × 3 seeds | 81 | Match |
| Two-block peak-ratio error | max absolute error `1.1102230246251565e-16`; 81/81 within `1e-12` | “near machine precision” | Match |
| Frozen effective-friction audit | n=48; effective MAE `0.0028142139479166647`, corr `0.9968469172061868`; target MAE `0.09312780347083334` | `0.0028`, `0.9968`, `0.0931` | Match |
| Dev Jenga aggregate vs target | max MAE/corr `0.17643546098041793 / 0.3687471570669989`; geometric `0.10733011511526558 / 0.7049239189140452`; min `0.0569187884628832 / 0.6833732934714146` | `0.176/0.369`, `0.107/0.705`, `0.057/0.683` | Match |
| Confirmation aggregate vs effective friction | MAE `< 9.72e-17`, corr `1.0` for every rule | theoretical mixing claim | Match |
| 24-seed inference CSVs | independent summary max abs diff `8.88e-16`; row max abs diff `8.88e-16`; project rerun SHA-256 identical for both CSVs | saved CSVs | Match |
| max inference | direct → pairwise max: MAE `0.13098932267163396 → 0.08067405566203964`; coverage `0.4583333333333333 → 0.875`; risk accuracy `0.5833333333333334 → 0.75` | report | Match |
| geometric inference | coverage `0.6666666666666666 → 1.0`; MAE `0.07680995993235389 → 0.07182027954412099`; risk accuracy `0.75 → 0.7083333333333334` | report | Match |
| min inference | direct MAE `0.02312138796378427`; pairwise min MAE `0.04503887687089686`; coverage `0.9166666666666666 → 1.0` | report | Match |
| Extraction counts/utility | max `4/24`, `19`, `-0.625`; geometric `10/24`, `12`, `-0.08333333333333331`; min `16/24`, `4`, `0.5` | report | Match |
| Extraction paired/Holm | max−min success `-0.5`, Holm p `0.033447265625`; safety `+0.625`, Holm p `0.002471923828125`; other six Holm p `>= 0.150390625` | report | Match |
| Freeze hashes | 29/29 listed SHA-256 values match | manifest | Match, with coverage gap below |
| Focused tests | `4 passed in 0.33s` | n/a | Pass |

The rerun inference files had these SHA-256 values, identical to the saved files:

- `summary.csv`: `3e39e38cd9c730e1a86bedca81613aec06a4870e3f65a43433d11cee9f6021f2`
- `posterior_rows.csv`: `019be54745c1365a750c96a23ba722dd8f77e840606064942aa232fbd9d1b7b4`

## Paired-statistics reconstruction

The saved paired values reproduce to `5e-11` after identifying the actual tests:

- Inference binary endpoints (`covered`, `risk_correct`): exact McNemar test on discordant pairs.
- Inference continuous endpoints (`abs_error`, `log_score`): two-sided paired permutation, 10,000 resamples, seed 0.
- Extraction binary endpoints: exact McNemar test.
- All intervals: percentile paired bootstrap of seed-level differences, 10,000 resamples, seed 0.
- Extraction Holm family: all 9 contrast/metric rows.

The saved JSONL files do not record these test names, resampling counts, seeds, or a generating script. The Phase-2 helper would use Monte Carlo sign-flip for 24 pairs, so it would not reproduce the saved exact McNemar p-values.

The inference paired file has no Holm column. Applying Holm across its 12 tests gives max-coverage `p_holm=0.076171875`, geometric-coverage `p_holm=0.0859375`, and min-MAE `p_holm=0.24197580241975802`; none is below 0.05. The report's `p≈0.006–0.008` statements are unadjusted and should not be read as multiplicity-controlled confirmation.

## Discrepancies and risks

1. **Major: “censored” posterior is not censored.** `jengalab/phase3/inference.py` uses a symmetric Gaussian likelihood around `mix(target, neighbor)`. Of 1,037 saved contact observations, 521 are below their theoretical mixed friction, exactly the regime where a censored/one-sided observation model is relevant. The reported calibration improvement is reproducible for the implemented Gaussian model, but the “censored posterior” label overstates what was tested.
2. **Major: freeze is post-hoc and incomplete.** `docs/phase3/freeze_manifest.json` was created at `2026-12-04T15:11:35.874350+00:00`, after the reports/results it hashes. It omits `results/phase3_identifiability_pilot.jsonl`, `results/phase3_slip_observable_pilot.jsonl`, `results/phase3_ratio_vs_posterior_audit.jsonl`, and the confirmation `posterior_rows.csv`. Thus 29/29 listed hashes pass, but the manifest does not cover all Phase-3 raw evidence. The recorded git commit was not verified because git use was excluded.
3. **Medium: paired analyses are not repository-reproducible from a single command.** No script generates `phase3_paired_inference_results.jsonl` or `phase3_mixing_extraction_paired.jsonl`; the test metadata above had to be inferred. The preregistration also omits the exact `0.62` risk threshold and the paired test/multiplicity families.
4. **Medium: log score is not a proper continuous density score.** `_summary` logs posterior probability mass on a grid without dividing by grid spacing. The constant spacing preserves rankings here, but absolute “log score” values are not continuous log densities.
5. **Low: prior support does not match the generator.** Jenga randomization permits friction up to `1.2`, while inference uses `[0.05, 1.0]`. No current target truth falls outside the grid, so reported numbers are unaffected.
6. **Low: leakage hazard in raw schema, not actual leakage.** Every saved contact includes `other_true_friction` and `expected_mixed_friction`. The current inference script ignores both and uses `true_target_friction` only after inference for scoring.
7. **Minor reporting issues.** The paper calls the two-block design “81 conditions”; it is 27 conditions with 3 repeats (81 runs). `structural_collapse` was preregistered for extraction but omitted from the paired JSON; all 72 confirmation rows have `structural_collapse=false`, so this does not change the conclusion. The inference split rule is hardcoded as `seed <= 35006`, which is correct for current files but brittle for future inputs.

## Seed, leakage, and tuning audit

- No accidental seed overlap was found across the two-block, Jenga, extraction, or Phase-2 formal-test datasets. Seeds `33001–33003` are shared only between the identifiability and slip-observable pilots, which intentionally replay the same conditions.
- Reusing the same seed across mixing rules is intentional pairing. For Jenga, true target friction and table friction are identical across rules for each seed. For extraction, 24 reconstructed friction vectors were unique, and the scenario/seed construction is rule-independent.
- `NoProbeStaticPolicy` is deterministic and does not use its RNG argument. No policy-seed leakage was found.
- No Phase-3 script was found that loads the confirmation sets to tune model parameters; the `0.62` threshold is inherited from Phase-2 and fixed in the analysis script. This is no evidence of test tuning, but the post-hoc freeze and missing preregistered test details prevent proving prospective isolation.

Machine-readable details are in `results/phase4_reproduction_checks.json`.
