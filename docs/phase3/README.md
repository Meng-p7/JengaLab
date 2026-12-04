# 第三阶段复现指南：摩擦混合与可辨识性

## 1. 自动测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## 2. 审计重放

```powershell
.\.venv\Scripts\python.exe scripts\phase3_probe_risk_audit.py
```

## 3. 受控两块混合规则

```powershell
.\.venv\Scripts\python.exe scripts\phase3_two_block_mixing.py
```

## 4. Jenga 接触分辨数据

```powershell
.\.venv\Scripts\python.exe scripts\phase3_jenga_mixing.py --start-seed 35001 --count 12
.\.venv\Scripts\python.exe scripts\phase3_jenga_mixing.py --start-seed 36001 --count 24 --output results\phase3_jenga_mixing_confirmation.jsonl
```

## 5. 推断与统计

```powershell
.\.venv\Scripts\python.exe scripts\phase3_analyze_inference.py --input results\phase3_jenga_mixing_confirmation.jsonl --output-dir results\phase3_inference_confirmation_analysis
```

## 6. 混合规则对抽取的影响

```powershell
.\.venv\Scripts\python.exe scripts\phase3_mixing_extraction_effect.py --start-seed 37001 --count 12
.\.venv\Scripts\python.exe scripts\phase3_mixing_extraction_effect.py --start-seed 38001 --count 24 --output results\phase3_mixing_extraction_confirmation.jsonl
```

## 7. 图表

```powershell
.\.venv\Scripts\python.exe scripts\phase3_plot_results.py
```

## 8. 重要文件

- 预注册：`docs/phase3/preregistration.md`
- 技术说明：`docs/phase3/technical_note.md`
- 结果报告：`docs/phase3/results_report.md`
- 论文工作稿：`docs/phase3/paper_draft.md`
- 原始数据：`results/phase3_*.jsonl`

历史 v1/v2 冻结结果只用于审计，不用于第三阶段调参。
