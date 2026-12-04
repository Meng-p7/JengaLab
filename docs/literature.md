# Jenga 机器人安全稳健抽取：文献数据库

- 调研日期：2026-12-04
- 范围：Jenga 机器人/积木抽取、刚体接触与摩擦、结构稳定与倒塌、物理推理/规划/强化学习、自主 AI 科学家与实验设计。
- 证据分级：**P** = 同行评议论文；**D** = 官方文档；**R** = 预印本（未经同行评议，单独标注）；**T** = 三级/产品资料（仅作参数线索，不当成测量事实）。
- 核验方式：题名、作者、年份、卷期页码/文章号与 DOI 以 Crossref 登记为准；题名、作者与摘要另与 OpenAlex 或论文原文交叉核对。所有 BibTeX 键名见 `references.bib`；可证伪假设见 `research_hypotheses.md`。
- 使用边界：本项目没有提供真实积木、夹爪、力传感器或摩擦实测数据。下文不把通用材料摩擦值或仿真默认值写成“标准 Jenga 实测值”。

## 1. 结论先行

1. **真实机器人完成 Jenga 抽取已被多次验证，不再是空白问题。** 2009 年的三阶段规划、2019 年的视觉—触觉分层学习、2025 年的人在环强化学习均包含真实机器人实验。
2. **接触模型和仿真器已有成熟工具，但工具的正确性不等于具体积木的可识别性。** MuJoCo 官方明确说明：正则化软接触即便在摩擦锥内也不保证精确零速度黏着；增大 `impratio` 或启用 NoSlip 可减小慢滑，但仍不保证严格零滑移。
3. **“几何上可移除”与“动力学上安全抽取”必须分开。** 选块预测、短时动力学预测、闭环力/速度控制、安全停止，是不同模块；现有工作没有为不确定接触拓扑、未知摩擦和外部扰动提供通用安全保证。
4. **最有价值的研究缺口是安全约束下的在线实验设计**：用低风险试探更新参数/接触状态，在信息增益、抽取成功与倒塌风险之间做可验证的权衡。
5. **标准 Jenga 的公开物理参数证据薄弱。** 官方只较容易确认 54 块硬木积木及玩法；常见名义尺寸为 75 × 25 × 15 mm，但本次未找到能独立确认所有批次尺寸、单块质量和木—木摩擦系数的官方测量表。参数必须实测或系统辨识。

## 2. Jenga 机器人与积木抽取

### J1 — See, feel, act: Hierarchical learning for complex manipulation skills with multisensory fusion
- **元数据**：Nima Fazeli, Miquel Oller, Jiajun Wu, Zheng Wu, Joshua B. Tenenbaum, Alberto Rodriguez；2019；*Science Robotics* 4(26), eaav3123；DOI: [10.1126/scirobotics.aav3123](https://doi.org/10.1126/scirobotics.aav3123)。**P**
- **已核验核心主张**：用时间分层贝叶斯模型表示行为原型和带噪声积木状态；机器人通过短探索阶段学习力域与视觉域的概率模型，并在游戏中推断状态、调整动作和策略；在真实 Jenga 系统上评估。
- **直接价值**：把触觉/力信号用于在线推断接触状态，而不是只依赖视觉几何。
- **局限**：真实实验不等于给出不确定摩擦、外部冲击或形式化安全证书；“约 300 次练习”来自二手报道，本数据库不把它当作同行评议摘要中的定量结论。

### J2 — Robot Jenga: Autonomous and strategic block extraction
- **元数据**：Jiuguang Wang, Philip Rogers, Lonnie Parker, Douglas Brooks, Mike Stilman；2009；*IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS)*；DOI: [10.1109/IROS.2009.5354303](https://doi.org/10.1109/IROS.2009.5354303)。**P**
- **已核验核心主张**：真实机器人系统结合视觉跟踪、规划与控制；三阶段规划器考虑选块、抽取顺序及基于物理仿真的可移除性，并在 5 自由度机械臂上实验。
- **直接价值**：最早直接覆盖“选块 + 顺序 + 抽取”的端到端思路。
- **局限**：摘要未报告跨积木批次、摩擦辨识、扰动注入或统计置信区间；不能据此推断现代安全控制能力。

### J3 — Precise and dexterous robotic manipulation via human-in-the-loop reinforcement learning
- **元数据**：Jianlan Luo, Charles Xu, Jeffrey Wu, Sergey Levine；2025；*Science Robotics* 10(105), eads5033；DOI: [10.1126/scirobotics.ads5033](https://doi.org/10.1126/scirobotics.ads5033)。**P**
- **已核验核心主张**：融合示范、人工纠正、样本高效 RL 与系统设计；论文正文明确包含“whip out a Jenga block”。论文报告多数任务在 1–2.5 小时真实训练内达到接近 100% 成功率，并报告相对基线平均成功率约 2 倍、周期时间约 1.8 倍。
- **直接价值**：说明接触丰富操作可以真实机在线学习，且人工纠正是降低探索风险的重要机制。
- **局限**：近完美成功率依赖任务分布、人工安全干预与训练设置；Jenga 片段不能外推为任意高塔、未知摩擦和扰动下的普遍安全保证。

### J4 — Strategic Jenga Play via Graph Based Dynamics Modeling
- **元数据**：Kavya Pramod Puthuveetil, Xinyi Zhang, Kazuto Yokoyama, Tetsuya Narita；2025；arXiv:2505.09377v1；稳定链接：[arXiv](https://arxiv.org/abs/2505.09377)。**R，非同行评议**
- **已核验核心主张**：用接触图预测移除候选块是否导致卡住或倒塌；学习全塔动力学并用于采样式 MPC 抽取。模拟中选块分类准确率 74%，随机选块抽取的无倒塌成功率 65%，朴素基线 54%；场景为 Isaac Lab 中 54 块、初始 18 层、Franka 机械臂。
- **直接价值**：明确把结构图与短时全塔动力学结合，并同时约束机械臂位移和其他积木位移。
- **局限**：仅为仿真、预印本；摩擦是手动调参以匹配某真实塔“47% 块可移动”的统计，不是接触级参数测量；未报告真实机安全停止实验。

## 3. 刚体接触、摩擦与 MuJoCo

### C1 — MuJoCo: A physics engine for model-based control
- **元数据**：Emanuel Todorov, Tom Erez, Yuval Tassa；2012；IROS，pp. 5026–5033；DOI: [10.1109/IROS.2012.6386109](https://doi.org/10.1109/IROS.2012.6386109)。**P**
- **已核验核心主张**：提出面向基于模型控制的 MuJoCo 物理引擎；论文及官方文档支持其用于接触丰富的铰接系统仿真。
- **直接价值**：与仓库 `requirements.txt` 的 MuJoCo 4.1.0 技术栈直接相关。
- **局限**：引擎能力不是模型校准证据；木块质量、尺寸、摩擦、接触软度和求解器设置都会改变结果。

### C2 — Rigid-Body Dynamics with Friction and Impact
- **元数据**：David E. Stewart；2000；*SIAM Review* 42(1), pp. 3–39；DOI: [10.1137/S0036144599360110](https://doi.org/10.1137/S0036144599360110)。**P**
- **已核验核心主张**：综述单边接触刚体动力学中的 Coulomb 摩擦、不连续性、Painlevé 悖论及测度微分包含/互补问题等数学处理。
- **直接价值**：说明摩擦接触不是简单 `F ≤ μN` 后即可无条件求解；stick–slip 切换与非唯一解会破坏规划器假设。
- **局限**：是理论与综述，不提供 Jenga 参数或控制器安全证明。

### C3 — Stability of the three-dimensional Coulomb friction law
- **元数据**：Hanbum Cho, J. R. Barber；1999；*Proceedings of the Royal Society A* 455(1983), pp. 839–861；DOI: [10.1098/rspa.1999.0337](https://doi.org/10.1098/rspa.1999.0337)。**P**
- **已核验核心主张**：在三维弹性支撑—Coulomb 摩擦模型中识别临界摩擦系数；超过后准静态解可非唯一，动态响应依赖初始条件，并可出现 stick–slip、极限环和横向偏转。
- **直接价值**：为“未知摩擦与微小初始偏移可能放大”的稳健性研究提供力学依据。
- **局限**：结论针对特定简化模型，不是 Jenga 塔失稳的定量预测。

### C4 — Normal contact performance of mortise and tenon joint: theoretical analysis and numerical simulation
- **元数据**：Qifang Xie, Baozhuang Zhang, Lipeng Zhang, Tiantian Guo, Yajie Wu；2021；*Journal of Wood Science* 67, article 31；DOI: [10.1186/s10086-021-01963-x](https://doi.org/10.1186/s10086-021-01963-x)。**P**
- **已核验核心主张**：提出木接触面的法向弹塑性接触模型，以 Coulomb 摩擦描述切向滑移；用微观形貌扫描和不同法向压力下的剪切试验验证，并显示相较“硬接触”模型更符合实际受力与滞回行为。
- **直接价值**：直接支持“木材接触刚度、表面状态与法向载荷不可忽略”，不能只调一个标量摩擦系数。
- **局限**：榫卯接触和循环荷载不等同于 Jenga 短时抽取；不可移植其数值作为 Jenga 参数。

### C5 — MuJoCo 4.1.0 official documentation: Modeling / solver parameters and slow slippage
- **元数据**：MuJoCo developers；版本 4.1.0 文档源；稳定链接：[官方 GitHub 4.1.0 `doc/modeling.rst`](https://github.com/google-deepmind/mujoco/blob/4.1.0/doc/modeling.rst)；[官方文档入口](https://mujoco.readthedocs.io/)。**D**
- **已核验核心主张**：`solref` 控制参考加速度的刚度/阻尼，`solimp` 控制约束阻抗；接触最多可有 5 个摩擦系数（两个切向、一个扭转、两个滚动），geom 只有 3 个；`condim` 决定启用维度，摩擦可按 `max`/`geometric`/`min` 混合。官方“Slow slippage”明确：正则化软接触即使所需切向力严格位于摩擦锥内也不保证精确零速度黏着；椭圆锥配合较大 `impratio` 或 NoSlip 可减小慢滑，但都不保证严格零滑移。
- **直接价值**：这是判断“仿真成功是否可信”的首要文档；应记录时间步、积分器、锥类型、`condim`、`solref`、`solimp`、`impratio`、`friction`、`solmix`/`fricmix` 和 NoSlip 设置。
- **局限**：当前在线文档可能随版本变化；复现实验应锁定 4.1.0 源码/文档，而非只引用 `stable`。

## 4. 结构稳定、接触力链与倒塌

### S1 — The Stone Skeleton
- **元数据**：Jacques Heyman；1995；Cambridge University Press；DOI: [10.1017/CBO9781107050310](https://doi.org/10.1017/CBO9781107050310)。**P，学术专著**
- **已核验核心主张**：以科学的、较少复杂数学的方式介绍砌体结构分析，并讨论桥墩、塔、拱顶和穹顶等结构。
- **直接价值**：提供“接触/推力路径 + 几何稳定”而非只靠材料强度的结构分析视角。
- **局限**：经典砌体极限分析对张开、滑移、无拉接触与理想化作假设；Jenga 的动态冲击、摩擦不确定性和逐块抽取仍需接触动力学。

### S2 — A discrete numerical model for granular assemblies
- **元数据**：P. A. Cundall, O. D. L. Strack；1979；*Géotechnique* 29(1), pp. 47–65；DOI: [10.1680/geot.1979.29.1.47](https://doi.org/10.1680/geot.1979.29.1.47)。**P**
- **已核验核心主张**：提出逐接触、逐粒子显式更新的离散元/离散单元方法，并以光弹性试验的力矢量图对照验证。
- **直接价值**：支持把 Jenga 视为相互耦合的离散刚体集合，用接触网络解释局部抽取如何改变全局力链。
- **局限**：原始对象是圆盘/球体颗粒，不能直接证明矩形木块塔的失稳阈值或仿真器接触求解精度。

## 5. 物理推理、任务与运动规划

### P1 — Integrated Task and Motion Planning
- **元数据**：Caelan Reed Garrett, Rohan Chitnis, Rachel Holladay, Beomjoon Kim, Tom Silver, Leslie Pack Kaelbling, Tomás Lozano-Pérez；2021；*Annual Review of Control, Robotics, and Autonomous Systems* 4, pp. 265–293；DOI: [10.1146/annurev-control-091420-084139](https://doi.org/10.1146/annurev-control-091420-084139)。**P**
- **已核验核心主张**：综述同时包含离散任务规划、离散—连续数学规划和连续运动规划的 TAMP，并按连续子问题策略与离散/连续搜索整合方式分类。
- **直接价值**：Jenga 需要联合决定“抽哪块、按什么顺序、机械臂如何无碰撞到达”，不是单纯低层控制。
- **局限**：综述不提供接触不确定性的安全约束；规划器可几何可行但物理上不可行。

### P2 — Learning to Simulate Complex Physics with Graph Networks
- **元数据**：Álvaro Sánchez-González, Jonathan Godwin, Tobias Pfaff, Rex Ying, Jure Leskovec, Peter Battaglia；2020；*International Conference on Machine Learning (ICML)*，PMLR pp. 8459–8468；稳定链接：[PMLR](https://proceedings.mlr.press/v119/sanchez-gonzalez20a.html)。**P**
- **已核验核心主张**：Graph Network-based Simulator 用粒子节点和消息传递学习流体、刚体和可变形物体相互作用；可从单步预测泛化到不同初始条件、长时程和更多粒子。
- **直接价值**：为学习式全塔动力学提供通用方法基线；长时程误差累积与噪声训练是其关键经验。
- **局限**：并非接触约束求解器，不能自动保证无穿透、摩擦锥或守恒性；与真实 Jenga 校准数据结合仍是开放问题。

### P3 — Human-level concept learning through probabilistic program induction
- **元数据**：Brenden M. Lake, Ruslan Salakhutdinov, Joshua B. Tenenbaum；2015；*Science* 350(6266), pp. 1332–1338；DOI: [10.1126/science.aab3050](https://doi.org/10.1126/science.aab3050)。**P**
- **已核验核心主张**：以概率程序归纳实现从少量示例学习人类水平概念，并讨论组合性、学习与推理。
- **直接价值**：为“少量实验形成结构化物理假设”提供认知科学/机器学习的代表性依据。
- **局限**：不是机器人接触动力学或安全控制论文；概念学习能力不能直接等同于真实物理可泛化性。

## 6. 强化学习、仿真到真实与安全恢复

### R1 — Human-level control through deep reinforcement learning
- **元数据**：Volodymyr Mnih, Koray Kavukcuoglu, David Silver, Andrei A. Rusu, Joel Veness, Marc G. Bellemare, Alex Graves, Martin Riedmiller, Andreas K. Fidjeland, Georg Ostrovski, Stig Petersen, Charles Beattie, Amir Sadik, Ioannis Antonoglou, Helen King, Dharshan Kumaran, Daan Wierstra, Shane Legg, Demis Hassabis；2015；*Nature* 518(7540), pp. 529–533；DOI: [10.1038/nature14236](https://doi.org/10.1038/nature14236)。**P**
- **已核验核心主张**：用深度网络与 Q-learning 直接从高维感知学习 Atari 游戏控制，达到当时人类水平表现。
- **直接价值**：RL 可学习难以手工编码策略的奠基性证据。
- **局限**：离散游戏动作、可重置环境与 Jenga 的连续接触、不可逆倒塌完全不同；不能直接外推安全性和样本效率。

### R2 — Soft Actor-Critic: Off-Policy Maximum Entropy Deep Reinforcement Learning with a Stochastic Actor
- **元数据**：Tuomas Haarnoja, Aurick Zhou, Pieter Abbeel, Sergey Levine；2018；*International Conference on Machine Learning (ICML)*，PMLR pp. 1861–1870；稳定链接：[PMLR](https://proceedings.mlr.press/v80/haarnoja18b.html)。**P**
- **已核验核心主张**：提出最大熵框架下的 off-policy actor-critic，兼顾奖励与熵，在连续控制基准上取得稳定表现和较好种子一致性。
- **直接价值**：可作为低层连续抽取动作的学习算法候选。
- **局限**：算法本身没有“塔不得倒”的安全约束；探索仍可能产生灾难性动作。

### R3 — Domain Randomization for Transferring Deep Neural Networks from Simulation to the Real World
- **元数据**：Josh Tobin, Rachel Fong, Alex Ray, Jonas Schneider, Wojciech Zaremba, Pieter Abbeel；2017；IROS，pp. 23–30；DOI: [10.1109/IROS.2017.8202133](https://doi.org/10.1109/IROS.2017.8202133)。**P**
- **已核验核心主张**：通过随机化视觉外观和动力学条件训练仿真策略，以提升真实机器人任务表现。
- **直接价值**：支持对质量、尺寸、摩擦和接触参数做分布化训练。
- **局限**：域随机化不是安全保证；若真实接触模式落在训练分布外，性能仍可能骤降。

### R4 — Sim-to-Real Transfer of Robotic Control with Dynamics Randomization
- **元数据**：Xue Bin Peng, Marcin Andrychowicz, Wojciech Zaremba, Pieter Abbeel；2018；*IEEE International Conference on Robotics and Automation (ICRA)*，pp. 3803–3810；DOI: [10.1109/ICRA.2018.8460528](https://doi.org/10.1109/ICRA.2018.8460528)。**P**
- **已核验核心主张**：用动力学随机化训练策略并实现仿真到真实的四足运动迁移。
- **直接价值**：参数随机化的直接先例。
- **局限**：足式运动允许跌倒/恢复，Jenga 倒塌不可逆；需要比“提高平均成功率”更严格的风险指标。

### R5 — Recovery RL: Safe Reinforcement Learning with Learned Recovery Zones
- **元数据**：Brijen Thananjeyan, Ashwin Balakrishna, Suraj Nair, Michael Luo, Krishnan Srinivasan, Minho Hwang, Joseph E. Gonzalez, Julian Ibarz, Chelsea Finn, Ken Goldberg；2021；*IEEE Robotics and Automation Letters* 6(3), pp. 4915–4922；DOI: [10.1109/LRA.2021.3070252](https://doi.org/10.1109/LRA.2021.3070252)。**P**
- **已核验核心主张**：从离线数据学习违规区域，分离任务策略与恢复策略，使代理在可能违反约束时进入安全恢复区；在仿真接触操作和真实机器人上验证。
- **直接价值**：把安全恢复作为独立模块，而非只靠奖励惩罚。
- **局限**：恢复区依赖状态表示和约束定义；对 Jenga 需要把接触滑移、塔体倾斜和异常力信号纳入可检测状态。

## 7. 自主 AI 科学家与实验设计

### A1 — Functional genomic hypothesis generation and experimentation by a robot scientist
- **元数据**：Ross D. King, Kenneth E. Whelan, Ffion Mair Jones, Philip G. K. Reiser, Christopher H. Bryant, Stephen H. Muggleton, Douglas B. Kell, Stephen G. Oliver；2004；*Nature* 427(6971), pp. 247–252；DOI: [10.1038/nature02236](https://doi.org/10.1038/nature02236)。**P**
- **已核验核心主张**：机器人科学家生成功能基因组假设并执行实验，形成假设—实验—知识的闭环。
- **直接价值**：自主实验设计的奠基性实证。
- **局限**：领域知识充分、实验平台成熟；不是连续接触机器人的安全在线探索。

### A2 — The Automation of Science
- **元数据**：Ross D. King, Jem J. Rowland, Stephen G. Oliver, Michael Young, Wayne Aubrey, E. Byrne, Maria Liakata, Magdalena Markham, Pınar Pir, Larisa Soldatova, Andrew Sparkes, Kenneth E. Whelan, Amanda J. Clare；2009；*Science* 324(5923), pp. 85–89；DOI: [10.1126/science.1165620](https://doi.org/10.1126/science.1165620)。**P**
- **已核验核心主张**：报告 Robot Scientist Adam 自主生成并实验检验酵母功能基因组假设，人工实验确认结论；用逻辑语言记录可复现研究单元。
- **直接价值**：强调实验记录、可复现性与机器贡献的形式化，而非只追求自动运行。
- **局限**：不涉及高风险物理动作的安全约束。

### A3 — Distilling Free-Form Natural Laws from Experimental Data
- **元数据**：Michael Schmidt, Hod Lipson；2009；*Science* 324(5923), pp. 81–85；DOI: [10.1126/science.1165893](https://doi.org/10.1126/science.1165893)。**P**
- **已核验核心主张**：从实验数据自动发现自由形式的自然定律/方程，展示符号回归式规律提取。
- **直接价值**：可用于从力—位移轨迹辨识有效摩擦/接触参数。
- **局限**：数据需足够 informative 且噪声可控；物理崩塌过程中的分布外泛化未解决。

### A4 — Taking the Human Out of the Loop: A Review of Bayesian Optimization
- **元数据**：Bobak Shahriari, Kevin Swersky, Ziyu Wang, Ryan P. Adams, Nando de Freitas；2016；*Proceedings of the IEEE* 104(1), pp. 148–175；DOI: [10.1109/JPROC.2015.2494218](https://doi.org/10.1109/JPROC.2015.2494218)。**P**
- **已核验核心主张**：综述贝叶斯优化的理论、算法与昂贵黑箱函数应用。
- **直接价值**：为低试验预算下选择参数辨识/控制校准实验提供方法基础。
- **局限**：标准 BO 优化平均目标，不自动处理“一次试错就毁塔”的安全约束；必须加入安全过滤或约束 BO。

### A5 — Autonomous chemical research with large language models
- **元数据**：Daniil A. Boiko, Robert MacKnight, Ben Kline, Gabe Gomes；2023；*Nature* 624(7992), pp. 570–578；DOI: [10.1038/s41586-023-06792-0](https://doi.org/10.1038/s41586-023-06792-0)。**P**
- **已核验核心主张**：Coscientist 将 GPT-4 与检索、代码执行和实验自动化工具结合，自主设计、规划和执行复杂实验，并完成六类任务，包括钯催化交叉偶联反应优化。
- **直接价值**：工具调用 + 实验闭环的现代代表性系统。
- **局限**：LLM 可能生成错误计划；论文不提供 Jenga 式不可逆物理动作的安全证书。

### A6 — An autonomous laboratory for the accelerated synthesis of inorganic materials
- **元数据**：Nathan J. Szymanski, Bernardus Rendy, Yuxing Fei, Rishi E. Kumar, Tanjin He, David Milsted, Matthew J. McDermott, Max C. Gallant, Ekin D. Cubuk, Amil Merchant, Haegyeom Kim, Anubhav Jain, Christopher J. Bartel, Kristin Aslaug Persson, Yan Zeng, Gerbrand Ceder；2023；*Nature* 624(7990), pp. 86–91；DOI: [10.1038/s41586-023-06734-w](https://doi.org/10.1038/s41586-023-06734-w)。**P**
- **已核验核心主张**：A-Lab 结合计算、文献历史数据、机器学习、主动学习和机器人，在 17 天内从 58 个目标中实现 41 种新化合物；失败实验也用于改进筛选与合成设计。
- **直接价值**：证明“失败结果也进入学习闭环”能产生实际收益。
- **局限**：材料合成的可接受失败成本与 Jenga 单次倒塌不同，需定义独立的风险预算。

### A7 — Self-driving laboratory for accelerated discovery of thin-film materials
- **元数据**：Benjamin P. MacLeod, Fraser G. L. Parlane, Thomas D. Morrissey, Florian Häse, Loïc M. Roch, Kevan E. Dettelbach, Raphaell Moreira, Lars P. E. Yunker, Michael B. Rooney, Joseph R. Deeth, Veronica Lai, G. J. Ng, Henry Situ, Ray H. Zhang, Michael S. Elliott, Ted H. Haley, David Dvořák, Alán Aspuru-Guzik, Jason E. Hein, Curtis P. Berlinguette；2020；*Science Advances* 6(20), eaaz8867；DOI: [10.1126/sciadv.aaz8867](https://doi.org/10.1126/sciadv.aaz8867)。**P**
- **已核验核心主张**：模块化机器人平台由基于模型的优化驱动，自主调整薄膜组成与工艺条件，优化光学/电子性质。
- **直接价值**：小规模、闭环、模型驱动实验的清晰案例。
- **局限**：优化目标成熟、状态较易测量；Jenga 的接触状态和风险更隐蔽。

## 8. 标准 Jenga 物理参数：证据与不确定性

### 8.1 可直接确认

| 项目 | 证据 | 结论 | 不确定性 |
|---|---|---|---|
| 块数 | Jenga 官方 About 页与 Hasbro 经典版说明 | 经典版 54 块硬木积木 | 不同版本/衍生尺寸不同 |
| 初始结构 | 官方玩法说明；J4 论文实验设置 | 每层 3 块、交错 90°，初始 18 层 | 真实塔可能有摆放误差和缺层 |
| 长宽高比例 | Jenga 官方玩法与公开规则整理 | 长:宽:厚 = 3:1:0.5 | 比例不是批次公差 |
| 表面 | Jenga 官方 About / Hasbro |  specially finished hard wood（ specially finished：官方使用的描述） | 木材树种、涂层、磨损、湿度未统一公开 |

- 官方产品资料：[Jenga About](https://www.jenga.com/about.php)（Jenga，n.d.，**T/D 产品页**）；[Hasbro Classic Jenga instructions](https://instructions.hasbro.com/fr-fr/instruction/classic-jenga)（Hasbro，n.d.，**D 产品说明**）。
- 常见名义尺寸：**75 × 25 × 15 mm**。本次仅在 [Wikipedia: Jenga](https://en.wikipedia.org/wiki/Jenga) 的规则条目中核到该数值；该条目追溯到 Hasbro 2008 Vintage Game Collection 包装内盖营销文字，并非可公开复核的计量报告。因此定为 **T 级线索**，不是标准公差。
- 单块质量：**未找到可信的官方或同行评议 Jenga 实测值。** 若仅用名义尺寸和假设木材密度 500–800 kg/m³ 作数量级估算，则 `m = ρ × 0.075 × 0.025 × 0.015` 约为 **14.1–22.5 g/块**。这是模型先验范围，不是实测；不得用于精确力阈值。
- 木—木摩擦：**未找到针对经典 Jenga 批次/涂层的可靠 μ_s、μ_k 测量表。** 通用“木—木”摩擦表会因树种、纹理方向、涂层、法向压力、速度和磨损而变，不能直接填入 MJCF 后宣称已校准。C3、C4 和 C5 支持将摩擦视为状态相关、方向相关且数值敏感的参数。
- 可移动比例：J4 引用 Fazeli 等的经验值为随机初始塔约 **47%** 的块可移动；本次没有在 Fazeli 2019 摘要中复核到该数字，故仅作为 **R 级二手统计**，不写成标准物理常数。
- 推荐最小实测集：每块长/宽/厚与质量；木块—木块和夹爪—木块在正/反纹理、多档法向力下的静/动摩擦；夹爪接触刚度/阻尼；桌面摩擦；塔体初始位姿误差；力传感器零偏与噪声。至少报告均值、标准差、样本量和批次。

## 9. 已解决问题与开放缺口

### 9.1 已解决或已有强证据

| 问题 | 证据 | 可以成立的结论 |
|---|---|---|
| 真机能否抽 Jenga？ | J1、J2、J3 | 能，且已有规划、多感官学习和 RL 三类路线 |
| 是否需要视觉与力/触觉融合？ | J1 | 在复杂接触操作中，力信号有助于状态推断与在线纠偏 |
| 是否需要同时选块与规划抽取？ | J2、J4 | 端到端成功率依赖结构选择和执行控制，不能只优化一层 |
| 是否能从数据学习物理动力学？ | P2、J4 | 在特定分布内可以；但泛化、守恒和长时程误差仍是问题 |
| 接触摩擦是否能用成熟框架建模？ | C1、C2、C5 | 有成熟数值框架；非唯一性、stick–slip 与正则化慢滑必须考虑 |
| 是否能做仿真到真实迁移？ | R3、R4 | 随机化有效，但不是安全保证 |
| 自主实验闭环是否可行？ | A1、A2、A5、A6、A7 | 在化学/材料/基因组等成熟实验平台已实证 |

### 9.2 开放缺口

1. **参数缺口**：经典 Jenga 缺少公开、可复核的批次级尺寸/质量/摩擦/接触刚度数据集。
2. **可辨识性缺口**：从单次力—位移轨迹难以分离摩擦、法向接触刚度、夹爪顺从性和塔体受力；需要主动探测但探测本身有风险。
3. **安全定义缺口**：“没倒”是结果指标，不是在线安全约束。缺少对允许接触滑移、塔体角速度、夹爪力/力矩和停止距离的统一实时安全度量。
4. **接触拓扑泛化缺口**：训练分布外的空洞、偏置、缺块和局部卡死会改变接触图，现有模型可能静默失效。
5. **动力学保证缺口**：短时滚动成功不等于长时间稳定；一次短仿真不能覆盖未知 μ、外部冲击和求解器误差。
6. **真实机扰动基准缺口**：缺少公开的、跨积木批次和跨机器人、注入桌面振动/侧向扰动/参数失配的标准测试协议。
7. **实验设计缺口**：标准 BO 降低平均试验成本，但未解决灾难性不可逆试验；需要“安全过滤 + 信息增益 + 恢复策略”的联合设计。
8. **统计可复现性缺口**：少数论文报告接近 100% 成功率，但任务分布、人工干预和评估轮数不总能支持跨论文比较；应报告置信区间、失败分类和试验预算。

## 10. 对 JengaLab 的建议研究路线

1. **先测量，再学习**：建立小规模 Jenga 参数/扰动数据集，区分块间摩擦、夹爪摩擦、质量/尺寸误差和接触软度。
2. **双层控制**：慢层做安全选块、短时风险预测和在线参数更新；快层做力/速度混合控制与急停/回退。
3. **把失败分类**：至少区分 `stuck`（抽不动）、`slip`（夹持/接触滑移）、`partial collapse`（局部失稳）、`global collapse`、`perception error` 和 `planner timeout`。
4. **安全约束实验设计**：只在预定义的低风险区域做试探，用信息增益选择下一次探测，并始终保留恢复动作。
5. **评估不要只报成功率**：同时报告无倒塌成功率、每成功块试验数、倒塌率、最坏单次位移/力、扰动恢复率、人工干预次数和 95% 置信区间。
6. **具体假设**：见 `research_hypotheses.md` 的 H1–H4；均为待检验假设，不是文献已证明结论。

## 11. 文献编号与 BibTeX 键名对照

| 编号 | BibTeX 键名 | 类型 |
|---|---|---|
| J1 | `fazeli2019see` | P |
| J2 | `wang2009robot` | P |
| J3 | `luo2025precise` | P |
| J4 | `puthuveetil2025strategic` | R |
| C1 | `todorov2012mujoco` | P |
| C2 | `stewart2000rigid` | P |
| C3 | `cho1999stability` | P |
| C4 | `xie2021normal` | P |
| C5 | `mujoco410docs` | D |
| S1 | `heyman1995stone` | P，专著 |
| S2 | `cundall1979discrete` | P |
| P1 | `garrett2021integrated` | P |
| P2 | `sanchezgonzalez2020learning` | P |
| P3 | `lake2015human` | P |
| R1 | `mnih2015human` | P |
| R2 | `haarnoja2018soft` | P |
| R3 | `tobin2017domain` | P |
| R4 | `peng2018sim` | P |
| R5 | `thananjeyan2021recovery` | P |
| A1 | `king2004functional` | P |
| A2 | `king2009automation` | P |
| A3 | `schmidt2009distilling` | P |
| A4 | `shahriari2016taking` | P |
| A5 | `boiko2023autonomous` | P |
| A6 | `szymanski2023autonomous` | P |
| A7 | `macleod2020self` | P |
| 参数 | `jengaabout`, `hasbroclassic`, `jengawikipedia` | D/T |
