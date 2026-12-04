# Phase-4 复现指南

## 1. 自动测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## 2. 一键复现

```powershell
.\.venv\Scripts\python.exe scripts\reproduce_phase4.py
```

该入口依次重建：图枚举、精确可行集、接触轨迹、实际可辨识性、Jenga 噪声、摩擦锥、共同状态抽取、决策实验、统计表和图表。

## 3. 分项运行

```powershell
.\.venv\Scripts\python.exe scripts\phase4_graph_enumeration.py
.\.venv\Scripts\python.exe scripts\phase4_graph_synthetic.py
.\.venv\Scripts\python.exe scripts\phase4_contact_trace_audit.py --start-seed 44001 --count 24 --output results\phase4_contact_trace_audit.jsonl
.\.venv\Scripts\python.exe scripts\phase4_practical_identifiability.py
.\.venv\Scripts\python.exe scripts\phase4_jenga_noise_identifiability.py
.\.venv\Scripts\python.exe scripts\phase4_friction_cone.py
```

## 4. 冻结与校验

```powershell
.\.venv\Scripts\python.exe scripts\freeze_phase4.py
.\.venv\Scripts\python.exe scripts\verify_phase4.py
```

## 5. 重要文档

- 预注册：`docs/phase4/graph_preregistration.md`
- 定理：`docs/phase4/graph_theorem.md`
- 结果：`docs/phase4/results_report.md`
- 论文：`docs/phase4/paper_draft.md`
- 理论审查：`docs/phase4/independent_theory_review.md`
- 复现审查：`docs/phase4/independent_reproducibility_review.md`
- 发表审查：`docs/phase4/publication_review.md`
