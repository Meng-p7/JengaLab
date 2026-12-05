# Addendum: Measurement Noise, Contact Dropout, and Robust Temporal Aggregation

This addendum extends the measurement-validity study to perturbed force observations.

## Abstract addendum

Exact recovery in noiseless simulator contact traces does not establish robustness to measurement error. We applied independent mean-one lognormal noise to tangential and normal force components and randomly dropped contact time points, then compared five temporal aggregators on a fixed neighbor reference set. In 288 confirmatory probes, 12 noise/dropout conditions, and 50 replicates per condition, the maximum aggregator showed substantial upward bias under force noise. The full 48-comparison table contained 36 significant improvements and 12 significant degradations; nine improvements were zero-noise floating-point effects, leaving 27 improvements under nonzero force noise. The 95th percentile, top-three mean, and top-five median reduced neighbor error in all nine noisy conditions, while a causal five-sample stability filter significantly degraded performance in every condition. The improvement was not unconditional: q95 maintained approximately 94%–95% maximum-rule target coverage and did not uniformly meet the preregistered 95% criterion once dropout was added; top-k aggregators had lower coverage, and the stability filter collapsed under moderate noise. The results establish a bias–coverage tradeoff rather than a universally robust upper bound.

## 1. Design

The development set used Phase-5 traces from seeds 61004–61015. The confirmatory set used new simulation seeds 62001–62024, giving 288 probes disjoint from development. Force components received independent lognormal multipliers with CV 0%, 1%, 5%, or 10%. Contact time points were independently dropped with probability 0%, 5%, or 10%. Each of the 12 conditions used 50 replicates.

The aggregators were maximum, top-three mean, top-five median, q95, and the maximum after causal five-sample stability selection. The reference set was fixed to noiseless speed-selected neighbors. Missing neighbors received a conservative error of 1.0 and were also reported as dropouts.

## 2. Results

Across 48 Holm-corrected confirmatory comparisons, the full table contained 36 improvements and 12 degradations. Nine improvements were zero-noise numerical effects; q95, top-three mean, and top-five median improved all nine nonzero-noise conditions, while stable5-max degraded all 12. At 10% force noise without dropout, mean neighbor error was 0.215 for max, 0.079 for q95, 0.185 for top-three mean, 0.162 for top-five median, and 0.987 for stable5-max.

For geometric anchor recovery at the same noise level, MAE was 0.532 for max, 0.158 for q95, 0.449 for top-three mean, and 0.386 for top-five median. Stable5-max selected the anchor in only about 1.7% of geometric trials, so its conditional MAE is not comparable and is not used as target-level evidence. Maximum-rule coverage was 0.954 for max, 0.952 for q95, 0.914 for top-three mean, 0.871 for top-five median, and 0.024 for stable5-max. Mean excess was 0.180 for max, 0.079 for q95, 0.152 for top-three mean, 0.130 for top-five median, and approximately zero for stable5-max because most targets were missed.

Under nonzero force noise, adding dropout left q95 coverage in approximately the 94.4%–95.0% range. It therefore did not uniformly satisfy the preregistered 95% coverage requirement. The correct interpretation is a useful bias–coverage tradeoff, not a guaranteed or universally robust upper bound.

## 3. Implications

The maximum aggregator is vulnerable to upward force-noise bias. Robust order statistics can reduce error and excess, but the reduction is paid for in coverage. Stability filtering is not a viable noise-robustness mechanism because it discards too many valid contacts. Future sensor-facing estimators should report coverage and excess alongside MAE, and should be calibrated on measured force-noise distributions rather than synthetic lognormal noise alone.
