<p align="center">
  <img src="docs/final/figures/readme_tower.png" width="300" alt="JengaLab: target block 51, anchor block 48, and probe direction">
</p>

<h1 align="center">JengaLab</h1>

<p align="center">
  一个基于 MuJoCo 的 Jenga 摩擦探测与测量有效性研究项目。<br>
  我们研究：<b>力—位移探测到底辨识什么，以及这种辨识何时能用于安全决策。</b>
</p>

<p align="center">
  <a href="docs/final/paper.pdf">
    <img src="https://img.shields.io/badge/Read%20the%20Paper-PDF-2563eb?style=for-the-badge" alt="Read the paper PDF">
  </a>
</p>

> 本仓库为 Private。所有结果均来自 MuJoCo 仿真，不等同于真实世界物理验证或安全保证。

---

## 项目做什么

JengaLab 使用 54 块 Jenga 积木研究接触丰富仿真中的摩擦测量问题，主要包括：

- **摩擦混合语义**：`max`、`geometric`、`min` 会改变力比探测的潜变量含义。
- **图结构与可辨识性**：什么时候能唯一恢复单块摩擦，什么时候只能得到可行界。
- **接触状态与摩擦锥**：粘滞/滑动、金字塔锥/椭圆锥决定力比是否可作为摩擦观测量。
- **噪声与漏检**：测量噪声和接触丢失如何影响恢复误差、覆盖率与决策。
- **决策相关性**：精确辨识是否真的能改善抽取安全性。

最终论文把正面结果、负结果和被推翻的假设统一组织为一套“测量有效性审计”，而不是把每个实验阶段简单堆叠。

## 主要结论

- 几何混合下的图可辨识性可由标准无向关联矩阵解释，并在 33,860 个图上验证。
- MuJoCo 默认金字塔锥要求切向 L1 力比，不能直接使用欧氏范数。
- 无噪声接触轨迹中，speed-only 时间最大值可泛化到多个顶层目标和方向。
- 力测量噪声下，`max` 聚合明显上偏；`q95` 能降低误差，但不能无条件保持 95% 覆盖。
- 精确摩擦辨识尚未转化为 Holm 显著的决策收益。

## 目录导览

```text
.
├── jengalab/          # 仿真、Benchmark、图恢复、接触轨迹与噪声实验
├── scripts/           # 实验、分析、绘图、复现和冻结入口
├── tests/             # 自动测试与回归检查
├── configs/           # 物理与实验配置
├── docs/              # 研究文档、审查记录和最终论文
├── results/           # 原始实验数据与统计结果
└── artifacts/         # 小型验证记录
```

## 快速开始

环境：Windows 11、Python 3.13、CPU、MuJoCo 4.1.0。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pytest -q
```

项目依赖应安装在 `.venv` 中，不要写入系统全局 Python。

## 复现最终论文

```powershell
.\.venv\Scripts\python.exe scripts\reproduce_final.py
```

也可以分别运行：

```powershell
.\.venv\Scripts\python.exe scripts\phase3_two_block_mixing.py
.\.venv\Scripts\python.exe scripts\reproduce_phase4.py
.\.venv\Scripts\python.exe scripts\reproduce_phase5.py
.\.venv\Scripts\python.exe scripts\reproduce_phase6.py
```

## 文档入口

- [最终论文 PDF](docs/final/paper.pdf)
- [论文 Markdown 源文件](docs/final/paper.md)
- [成果与数据清单](docs/final/artifact_manifest.md)
- [复现与统计检查](docs/final/reproduction_check.md)
- [独立反方审查](docs/final/adversarial_review.md)
- [Phase-4 结果](docs/phase4/results_report.md)
- [Phase-5 结果](docs/phase5/results_report.md)
- [Phase-6 结果](docs/phase6/results_report.md)

## 研究原则

1. 保留失败实验和负结果，不只报告漂亮结论。
2. 正式测试前冻结规则、指标和独立测试集。
3. 原始数据、随机种子、配置和代码版本可追溯。
4. 明确区分结构可辨识、实际可估计和决策相关性。
5. 不把仿真结果外推为真机安全保证。
