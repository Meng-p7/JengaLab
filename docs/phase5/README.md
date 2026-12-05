# Phase-5 复现指南

## 一键复现

```powershell
.\.venv\Scripts\python.exe scripts\reproduce_phase5.py
```

该入口重建 36 次 pilot、288 次与 pilot 不重叠的确认性探测、压缩原始轨迹、配对统计、图表和完整测试。

## 分项运行

```powershell
.\.venv\Scripts\python.exe scripts\phase5_contact_generalization.py --start-seed 61004 --count 24 --output results\phase5_contact_generalization.jsonl.gz
.\.venv\Scripts\python.exe scripts\phase5_analyze.py
.\.venv\Scripts\python.exe scripts\phase5_plot_results.py
```

## 冻结与校验

```powershell
.\.venv\Scripts\python.exe scripts\freeze_phase5.py
.\.venv\Scripts\python.exe scripts\verify_phase5.py
```

## 文档

- 预注册：`docs/phase5/preregistration.md`
- 结果：`docs/phase5/results_report.md`
- 论文补充：`docs/phase5/paper_addendum.md`
- 发表准备度：`docs/phase5/publication_readiness.md`
