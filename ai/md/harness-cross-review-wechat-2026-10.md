# 同一批 harness 论文，一半在报 +19pp，另一半证明这 19pp 带不走

2026 年的 agent 研究里，两拨人用同一批基准、同一批模型，得出了互相拆台的结论。

方法层报 +7 到 +19 个百分点（arXiv:2603.28052 等，2026）；批判层把留出集和算力账一算，同一件事只剩 +0.6（arXiv:2607.12227, 2026）。

不是谁做错了实验，是这两拨人在回答两个不同的问题——而多数人只读了前一半。

## 一、先把两边的账摆平

A 方（方法层）的账很漂亮。Meta-Harness 把 harness 当无约束代码，让 coding agent 带着完整执行历史去搜索，Terminal-Bench 2 上把 Opus 4.6 顶到 76.4%，超过手工的 Terminus-KIRA 74.7%；Haiku 4.5 提升 37.6 个点（Lee et al., arXiv:2603.28052, 2026）。

AHE 在同一个基准上 69.7→77.0（arXiv:2604.25850, 2026）。RHO 在 SWE-Bench Pro 上 59→78，且不用 gold 标签（arXiv:2606.05922, 2026）。Harness-R1 44.3→53.6（arXiv:2608.02276, 2026）。

LIFE-HARNESS 在 18 个模型底座 × 7 个环境共 126 个设置里改善了 116 个，平均相对 +88.5%（arXiv:2605.22166, 2026）。HarnessX 平均 +14.5%，最高 +44.0%（arXiv:2606.14249, 2026）。

这些数字并排放在一起，结论像是坐实了：改 harness 就是当下最划算的杠杆。

但同一张表还有一列，多数人跳过了——留出泛化检验。上面这几篇，Meta-Harness 没有、AHE 没有、RHO 没有、Harness-R1 没有。HarnessX 做了 5 个 bench × 3 个模型的横向对照，却同时报了 inverse-scaling。

批判层补的就是这一列。

先说句公道话：方法层里也有做对的。Evo-Bench 把 448 题的评测集全程对优化过程不可见，GPT-5.6-Sol 拿到 46.3（+16.6），仍略低于人工框架的 47.5（arXiv:2608.09096, 2026）；EnvHarness 在 ALFWorld 上做 OOD 检验，61.4→70.4，+9.0（arXiv:2608.19880, 2026）。

这两篇是方法层里少数把留出集做实的，增益也明显比同行的 +19pp 小一个量级。这个反差本身就是一个信号。

“Harness Updating Is Not Harness Benefit” 在 7 个 LLM × 3 个基准上把"自演化"拆成两件事：evolver 能不能产出有用更新，以及 task-solving agent 能不能从更新里受益（Lin et al., arXiv:2605.30621, 2026）。

前一件事几乎是平的。任何基准上，最好与最差的 evolver 只差 ≤3.1pp，没有一个 evolver 在所有 substrate 上通吃；连最小的 Qwen3.5-9B 都和 Claude Opus 4.6 打平（Skills-Bench 上 3.8pp 对 2.3pp）。

后一件事非单调。中端模型吃得最多（SWE 上 Qwen3-235B +19.3pp），强端接近天花板（Opus 4.6 仅 +2.6pp），弱端 headroom 最大反而受益最少（Qwen3-32B +4.4pp）。

机制解释比数字更硬：弱模型不是读不懂 harness，是压根没把 harness 工件载入上下文（Qwen3-32B 载入率 25.1%，强端约 96%）；载入了也跟不住（harness-following rate 0.142，Opus 4.6 是 0.757）。

另一篇更不留情。“Rethinking the Evaluation of Harness Evolution for Agents” 在 Terminal-Bench 2.1 的 89 个任务上按 45/10/34 切分，把 harness 演化、平行采样、序列精炼放进同一个预算里比（Wang et al., arXiv:2607.12227, 2026）。

无 unit test 时：平行采样 68.2→72.3，harness 演化 67.4，连 direct sampling 的 68.2 都没超过；GPT-5.4 上甚至从 75.3 掉到 69.7——只靠 agent 自评指引的迭代修订，会把强模型改坏。

有 unit test 时也一样：pass@1 上平行采样 86.0，演化 75.8。如果修订真能造出更好的 harness，改进就该体现在 pass@1 上；可收益只在"多轨迹里挑"时才出现，说明增益主要来自多试几次。

真正致命的是 disjoint 留出那一栏：平均 +0.6（Opus 4.6 +1.2，GPT-5.4 +0.0）。在优化用的任务上量和在没见过的任务上量，是两个世界。

所以那句判决可以写死了：**大增益多数是"多花了算力"或"在优化集上过拟合"，不是可迁移的能力提升。**

> **本节数据来源：** arXiv:2603.28052、2604.25850、2606.05922、2608.02276、2605.22166、2606.14249、2608.09096、2608.19880、2605.30621、2607.12227（均 2026）

## 二、两句话都对，因为说的不是同一个 harness

第一个反常识：**"harness 是约束瓶颈"和"改 harness 增益平坦"同时成立。**

TMLR 的《Agent Harness Engineering》综述主张 binding-constraint thesis——harness 是真实世界可靠性的约束瓶颈（TMLR 期刊综述，2026，该综述无 arXiv 号）。

一个更直白的例子来自公众号文章《从 Harness 到 Environment》：LangChain 的编码 agent 在 Terminal Bench 2.0 上加自验证循环和循环节检测，模型没换，52.8%→66.5%，+13.7pp（公众号文章，2026，非论文来源）。

这两组数字和"evolver 之间只差 3.1pp"不冲突，因为它们量的不是同一个东西。

约束在 harness 的**结构**：有没有验证循环、状态有没有显式外置、失败能不能回溯。从零到有这一段，值 10–20pp。而 2605.30621 测出的平坦，是 harness 的**优化血统**——有结构之后，用哪个 evolver 去微调、搜多深，边际收益迅速塌陷。

MAST 的干预实验正好从另一侧印证了这条分界：最大的单项提升（+15.6%）来自给 ChatDev 加一层高层目标验证，而不是加更多 agent；拓扑从 DAG 改成有环图，ProgramDev-v0 上 25.0%→40.6%，明显优于只改提示的 34.4%（arXiv:2503.13657, 2025）。

判决：**先补结构，再谈优化。** 多数团队还没走到需要自动演化那一步，却已经在比较不同演化器的 z 值。

> **本节数据来源：** arXiv:2605.30621、2503.13657（2025）；另引 TMLR《Agent Harness Engineering》综述与公众号文章《从 Harness 到 Environment》（非论文来源）

## 三、"谁来改"被高估了

第二个反常识：改进主体是谁，重要性远低于想象。四条路线各有代表作：

| 改进主体 | 代表 | 卖点 | 软肋 |
|---|---|---|---|
| 人 | OpenAI 工程博客（2026-02） | 可靠、可审计 | 原文 difficult to scale |
| 更强外部 agent | Meta-Harness (2603.28052)、AHE (2604.25850) | 上限高 | 依赖昂贵前沿模型，对目标模型不透明 |
| 目标模型自己 | Self-Harness（Zhang et al., arXiv:2606.09498, 2026） | 无外部依赖 | 受自身能力上限约束 |
| RL 训练的 harness 工程师 | Harness-R1 (2608.02276)、EvoHarness-RL (2608.05446) | 可迁移、可协同进化 | 需训练管线 |

路线之争讲得热闹，可 2605.30621 的 ≤3.1pp 已经把天花板画出来了：换谁来改，产出的更新质量差不多。

它给的另一组数字更值得记住——极端配对下，强 agent 仍领先 18.6–35.2pp（arXiv:2605.30621, 2026）。也就是说，演化后性能随 agent 变化的幅度，远大于随 evolver 变化的幅度。能力预算该投给 task-solving agent，不是投给 evolver。

那真正决定收益的是什么？是**任务覆盖度**。Raven 的覆盖度分箱给了目前最干净的一组读数：覆盖度 <0.45 时技能增益 +2.2pp（26 题），0.45–0.75 时 +6.2pp（40 题），≥0.75 时 +25.1pp（17 题），逐任务相关 r=0.31–0.40（arXiv:2609.33439, 2026）。

换句话说，同一个机制在低覆盖任务上接近噪声，在高覆盖任务上才是真收益。问"哪个 agent 来改"不如问"要改的那批任务，你的 substrate 覆盖了多少"。

顺带一个常被忽略的对照：Raven 的池化技能增益只有 +7.5/+1.51/+2.79pp（z=3.2/3.1/4.0，arXiv:2609.33439, 2026），GDPval 这类单轮专业产出基准上单格不显著。同一份技能，在 Raven 和 OpenClaw 两台 harness 上产出差 2–3 倍——差异不在提示词，在"是否强制跑完 execute–verify–fix 闭环"。

> **本节数据来源：** arXiv:2603.28052、2604.25850、2606.09498、2608.02276、2608.05446、2605.30621、2609.33439（均 2026）；OpenAI 工程博客（2026-02）

## 四、控制权之争是假问题

第三个反常识：harness 派和模型原生派吵的那件事，本身问错了。

模型原生派的证据是真的。CLM 把上下文镜像成一个文件，模型用 Bash 任意编辑，改动即时同步回 live context。

结果是这样：BrowseComp-Plus 上 59.4%，相对最强基线（Codex 式总结）+11.4%，prefix-reuse FLOPs −21.5%（arXiv:2609.37725, 2026）。TBLite 73.7% 对 67.0%，只花 91% 的算力；12 小时单仓库任务 44.6 @ 179 PFLOPs，对 42.3 @ 437 PFLOPs，算力降 59%。

元推理那篇走的是另一条路：把控制从执行里拆出来，controller 只做决策、worker 只干活，12 组匹配对照全部提升，各基准平均 +3.6~4.2 分，ProgramBench 上 GPT-5.5 71.5% 对 Codex 58.0%，而且所有 controller 调用与 worker 调用从同一预算里扣（arXiv:2609.38147, 2026）。

但把它们读成"harness 可以退休"就错了。

CLM 的上下文仍然是一个文件，模型仍然在 Bash 里操作，仍然有沙箱边界——那正是 harness 在起作用。

元推理那篇更直接：显式控制是"先垫付、后回本"的投资，Opus 4.8 在 400 调用预算下 56.6% 落后 direct control 的 62.7%，到 1200 才反超（67.2% 对 65.3%，arXiv:2609.38147, 2026）。控制不是免费的，预算边界本身就得有人管。

所以准确的表述是：**机制上移，治理不下移。** 模型接管的是"怎么管上下文、下一步算什么"这类机制；harness 保留的是接口、权限、审计、预算这类治理。

《Externalization in LLM Agents》那篇综述把这层关系讲成一条外化链：Weights → Context → Harness，没有哪一环消失，只是从"人写死"变成"模型内生 + 基础设施兜底"（arXiv:2604.08224, 2026）。

CLM 自己列的安全局限就是最好的注脚：给模型 live context 的写权限，等于开了一个跨轮持久化的注入通道，模型可以把未授权指令塞进自己的压缩摘要里影响后续行为。这种事只能在外层治理，不在模型内部。

判决：别问"harness 还是模型"，问"这个机制放在哪一层，出错时谁兜底"。

> **本节数据来源：** arXiv:2609.37725、2609.38147、2604.08224（均 2026）

## 五、一条能直接抄走的规范：成本记账

如果这篇长文只留一条可执行的东西，就是这个。

2607.12227 那组 67.4 < 72.3 的意义不在数字，在方法：**任何 harness 改进的对比实验，必须在同 token / 同调用预算下做，否则 +19pp 没有决策价值。**

理由是结构性的。harness 演化本质是"反复评测并修订候选 harness"的迭代搜索，它和 test-time scaling 花的是同一笔钱——把额外算力投在评测任务上。不比同预算，就等于把"多花钱"记成"方法更好"。

一个反向证据能说明这条规范有多严：RHI 之所以能在批判层的口径下站住，靠的是把开销压到极低（推理成本 −60%）才扳回来（arXiv:2607.15524, 2026）。在这个框架里，"便宜"本身就是贡献项，不是附注。

配套还有一条：留出集必须是 disjoint 的。2607.12227 用 45/10/34 切分，增益从十几点塌到 +0.6；同一批 harness 在优化任务上和在没见过的任务上，是两个不同的东西。

> **本节数据来源：** arXiv:2607.12227、2607.15524（均 2026）

## 六、该不该改：一张判断表

| 你的处境 | 该做什么 | 不该做什么 |
|---|---|---|
| 还没有验证循环、状态没外置 | 立刻补结构（10–20pp 就在这） | 别上自动演化 |
| 已有基本结构，想再涨 | 做同预算对照：harness 改进 vs 平行采样 | 别只看单次得分 |
| 任务域很窄 | 先量覆盖度；窄域加编排增益接近零 | 别堆 agent 数量 |
| 要跨域组合 | 先算覆盖度再谈组合（<0.45 时只值 +2.2pp） | 别默认"组合一定更好" |
| 前沿强模型 | 预期 +2~3pp，把预算给 test-time | 别指望 harness 补天花板 |
| 中等能力模型 | 甜点区，+19pp 级收益 | 别把预算花在换 evolver 上 |

表里给了"别上自动演化"的建议，但这个边界并不牢——这条线还缺三样东西。

一是缺统一协议下的横向复现。批判层只覆盖了少数方法（AHE 被当作 harness evolution 的实例化基线），没有人把 7 篇方法放进同一个 45/10/34 切分里跑一遍。

二是缺 harness 的"能力账本"：哪些改进可迁移、哪些是任务特化，目前只有零散证据，没有逐条记账。

三是缺负结果。方法层几乎不发"改坏了"的案例，HarnessX 报的 reward hacking、catastrophic forgetting、under-exploration 是少数例外。没有负结果，任何元分析都只能看到幸存者。

## 七、这也是"多智能体编排"热的冷静剂

最后说一句行业含义。

MAST 从 150 余条真实轨迹做扎根理论、再扩到 1642 条标注轨迹（7 个框架 × 4 个模型家族，人工标注 κ=0.88），归纳出 14 种失败模式、三大类：系统设计 44.2%、agent 间不对齐 32.3%、任务验证与终止 23.5%（arXiv:2503.13657, 2025）。

关键在于这些失败的分布不是随机的：7 个开源 MAS 在各自基准上的失败率是 41%–86.7%，而"加一层高层目标验证"能带来 +15.6%——提升来自验证，不来自扩编（arXiv:2503.13657, 2025）。

Raven 把这件经验写成了形式化结论：误差预算按节点与边累加，加 agent 同时降低子任务难度、抬高总误差预算，所以"更多 agent 更好"在形式上是错的（arXiv:2609.33439, 2026）。它自己的理论也明说，组合只证新任务覆盖，不证平均分提升。

于是 harness 这条研究线的结论，恰好也是编排热潮的结论：**收益是覆盖度的函数、是验证闭环的函数，不是 agent 数量或演化轮数的函数。**

回到开头那两拨人。他们没在打架，他们在给同一件事的两端定价：结构值 10–20pp，血统值 0–3pp。分不清这两端的人，会拿着 +19pp 的标题去买单，然后在自己的任务上收到 +0.6。

---

> **本节数据来源：** arXiv:2503.13657（2025）、2609.33439（2026）

## 参考来源

1. Lee et al. Meta-Harness: End-to-End Optimization of Model Harnesses. arXiv:2603.28052, 2026.
2. Agentic Harness Engineering (AHE). arXiv:2604.25850, 2026.
3. Evolving Agents in the Dark: Retrospective Harness Optimization via Self-Preference (RHO). arXiv:2606.05922, 2026.
4. Harness-R1: Learning to Edit Executable Runtime Harness from Failure Trajectories. arXiv:2608.02276, 2026.
5. LIFE-HARNESS: Adapting the Runtime Interface, Not the Model. arXiv:2605.22166, 2026.
6. HarnessX: A Composable, Adaptive, and Evolvable Agent Harness Foundry. arXiv:2606.14249, 2026.
7. EvoHarness-RL: Learning Self-Evolving Runtime Harness for Long-Horizon LLM Agent. arXiv:2608.05446, 2026.
8. Evo-Bench: Can Language Models Improve Agent Harness? arXiv:2608.09096, 2026.
9. EnvHarness: Awakening Static Worlds for Agent Learning. arXiv:2608.19880, 2026.
10. Lin et al. Harness Updating Is Not Harness Benefit: Disentangling Evolution Capabilities in Self-Evolving LLM Agents. arXiv:2605.30621, 2026.
11. Wang et al. Rethinking the Evaluation of Harness Evolution for Agents. arXiv:2607.12227, 2026.
12. RHI: Recursive Harness Self-Improvement. arXiv:2607.15524, 2026.
13. Zhang et al. Self-Harness: Harnesses That Improve Themselves. arXiv:2606.09498, 2026.
14. Raven: The Harness of Harnesses for Composable Agentic Intelligence. arXiv:2609.33439, 2026.
15. Cemri et al. Why Do Multi-Agent LLM Systems Fail? (MAST). arXiv:2503.13657, 2025（NeurIPS 2025 Datasets & Benchmarks）.
16. Context Language Models (CLM). arXiv:2609.37725, 2026.
17. Thinking Before Thinking: Scaling Agentic Inference Through Meta-Reasoning. arXiv:2609.38147, 2026.
18. Externalization in LLM Agents: A Unified Review of Memory, Skills, Protocols and Harness Engineering. arXiv:2604.08224, 2026.
19. TMLR《Agent Harness Engineering》综述, 2026.（TMLR 期刊综述，无 arXiv 号）
20. 公众号文章《从 Harness 到 Environment：Agent 工程三层模型与演进路径》, 2026.（非论文来源）
21. OpenAI 工程博客《Harness engineering: leveraging Codex in an agent-first world》, 2026-02.（官方工程博客，非论文）

<!-- STATUS: DONE -->