# Addendum: Multi-Target Generalization and Causal Online Saturation Filters

This addendum extends the Phase-4 measurement-validity study without modifying its frozen artifacts.

## Abstract addendum

The Phase-4 contact result was obtained on one top-layer target, one extraction direction, and one calibrated anchor. We tested whether it generalizes to three top-layer targets, both extraction directions, and geometrically predefined anchors. Across 288 confirmatory probes with seeds disjoint from the pilot and 442,101 contact points, speed-only pyramidal-L1 aggregation reproduced every theoretical neighbor maximum to floating-point precision, recovered all geometric anchors, and covered all max-rule targets. We then evaluated four causal detectors that use only contact forces, normal forces, and slip speed. Contrary to our preregistered hypothesis, rolling stability and plateau filters did not improve the primary endpoint: across 36 Holm-corrected comparisons there were zero significant improvements, eight significant degradations, and 28 inconclusive results. The degradations were caused by contact dropout rather than biased force ratios. Target-level metrics remained unchanged because redundant contacts masked missing neighbors. The results support the empirical generality of speed-only temporal maxima in this simulator configuration, while rejecting conservative online stability filters as a useful improvement.

## 1. Motivation

Phase-4 established a cone-consistent observation rule but left two questions open. First, the evidence came from target 51, direction +1, and anchor 48. Second, the analysis selected contacts by slip speed alone; although the resulting temporal maxima matched theory, slip speed is not a general saturation certificate. Phase-5 therefore preregistered a multi-target generalization study and four causal online filters.

## 2. Methods

We probed top-layer targets 51, 52, and 53 in both long-axis directions under max and geometric mixing. The primary anchor was the block in the same slot one layer below: 48, 49, or 50. After a 36-probe pilot on seeds 61001–61003, we used 24 confirmatory seeds per configuration, 61004–61027, giving 288 probes disjoint from the pilot. All detectors were causal and used only contact-frame forces, normal force, and slip speed:

- `speed`: slip speed at least `1e-5 m/s`.
- `stable5` / `stable10`: rolling coefficient of variation at most 0.01 over the last 5 / 10 sliding samples from the same neighbor.
- `plateau5`: rolling range at most `1e-3` over the last five sliding samples.

The primary endpoint was the absolute error of each neighbor's temporal maximum cone ratio. The comparison set was fixed to speed-selected neighbors. A missed neighbor was counted as a dropout and assigned a conservative error of 1.0. Because neighbors are clustered within probes, the primary paired unit was the seed-level mean neighbor error; a neighbor-level analysis was retained as a secondary sensitivity analysis. We used paired Wilcoxon tests with Holm correction over 36 detector-by-configuration comparisons.

## 3. Results

Speed-only aggregation generalized across all 12 target-direction-rule configurations. The mean neighbor MAE was `8.24e-17`, with a maximum configuration mean of `1.04e-16`. Geometric anchor recovery had a maximum configuration MAE of `1.75e-16`, and max-rule target coverage was 100%. No probe produced a non-target safety violation or structural collapse.

The online filters failed the preregistered improvement hypothesis. There were zero significant improvements, eight significant degradations, and 28 inconclusive comparisons in the primary seed-level analysis. The neighbor-level secondary analysis gave zero improvements, six degradations, and 30 inconclusive results. Dropout rates ranged from 2.7% to 27.5%. All significant degradations occurred for target 52, where rolling filters missed short-lived or heterogeneous contacts. Among contacts that were retained, force-ratio errors remained at machine precision.

At the target level, all detectors still selected the predefined anchor and maintained 100% max coverage. This is not evidence that the filters succeeded: redundant neighbors masked the neighbor-level dropouts that the primary endpoint was designed to detect.

## 4. Discussion

The results refine the Phase-4 claim. Speed-only temporal maxima are empirically sufficient for the tested top-layer probes, but the dataset does not establish a universal saturation theorem. Conservative stability filters are counterproductive because they discard valid short-lived contacts. The discrepancy between neighbor-level and target-level metrics also shows why measurement audits should report selection and dropout rates, not only final target estimates.

The study remains limited to MuJoCo, one tower construction, top-layer targets, long-axis loading, and noiseless simulator contact forces. Future work should test lower layers, lateral loading, elliptic cones, sensor noise, and cross-engine replication.

## 5. Reproducibility

The Phase-5 entry point regenerates the 36-probe pilot, the 288-probe confirmatory dataset, analysis tables, figures, and tests. Oracle values are stored separately from observable detector inputs and are used only for evaluation. Review-time artifacts are preserved under `results/phase5_history/` and are not used as confirmatory evidence.
