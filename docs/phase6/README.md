# Phase-6 复现指南

## 一键复现

```powershell
.\.venv\Scripts\python.exe scripts\reproduce_phase6.py
```

该入口生成新 confirmatory 轨迹（seeds 62001–62024），运行 12 个力噪声/漏检条件、50 个 replicate、5 个聚合器，重建统计、图表和完整测试。dev 使用已冻结的 Phase-5 轨迹 seeds 61004–61015。

## 分项运行

```powershell
.\.venv\Scripts\python.exe scripts\phase5_contact_generalization.py --start-seed 62001 --count 24 --output results\phase6_contact_traces.jsonl.gz
.\.venv\Scripts\python.exe scripts\phase6_noise_experiment.py --replicates 50 --output-dir results\phase6_noise
.\.venv\Scripts\python.exe scripts\phase6_analyze.py
.\.venv\Scripts\python.exe scripts\phase6_plot_results.py
```

## 冻结与校验

```powershell
.\.venv\Scripts\python.exe scripts\freeze_phase6.py
.\.venv\Scripts\python.exe scripts\verify_phase6.py
```

## 文档

- 预注册：`docs/phase6/preregistration.md`
- 结果：`docs/phase6/results_report.md`
- 论文补充：`docs/phase6/paper_addendum.md`
- 发表准备度：`docs/phase6/publication_readiness.md`
