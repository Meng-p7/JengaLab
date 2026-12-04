# JengaBench Phase-2 复现指南

## 1. 环境

继续使用仓库根目录 `.venv`：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
```

## 2. 自动测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## 3. 微探测可行性

```powershell
.\.venv\Scripts\python.exe scripts\phase2_microprobe_feasibility.py
```

## 4. Dev 实验

```powershell
.\.venv\Scripts\python.exe scripts\run_phase2.py `
  --split dev --count 12 --replicate 1 --workers 4 `
  --algorithms no_probe_static random_probe_static active_probe_static active_probe_risk_aware oracle_risk_aware `
  --output results/phase2_dev_repro.jsonl `
  --max-actions 4 --max-extract-seconds 8 `
  --safety-displacement 0.015 --probe-target-displacement 0.010
```

## 5. 分析

```powershell
.\.venv\Scripts\python.exe scripts\analyze_phase2.py `
  --input results/phase2_dev_repro.jsonl --output-dir results/phase2_dev_repro_analysis `
  --group-by algorithm --group-by tier --baseline no_probe_static `
  --metrics success safety_violation structural_collapse wall_time
```

## 6. 冻结校验

```powershell
.\.venv\Scripts\python.exe scripts\freeze_phase2.py
```

正式 test/OOD 已按冻结规则执行一次。复现实验应使用新输出目录，不应覆盖或混入正式结果。

## 7. 重要文件

- 预注册：`docs/phase2/preregistration_v2.md`
- 冻结清单：`docs/phase2/benchmark_freeze_v2.json`
- 正式 test：`docs/phase2/formal_test_report.md`
- OOD：`docs/phase2/ood_report.md`
- 论文工作稿：`docs/phase2/paper_draft.md`
- 原始结果：`results/phase2_*.jsonl`
