# RSI 的天花板，是验证带宽

> 把「AI 自我改进」拆成四个断点，就能看出它现在卡在哪。

Anthropic 说，到 2026 年 5 月，合并进生产代码库的代码行里，超过 80% 归因于 Claude——同一份材料里他们也写了，行数测不出质量，「几乎肯定高估真实生产率」。OpenAI 说，研究员每个人工日对应 3.1 个 agent 工作日。METR 把这条回路算了一遍：自我维持的门槛是 15%，实测约 9%。

三句话放在一起，一件事就说完了——**执行正在被自动化，判断没有；而自我改进恰恰卡在判断上。**

这篇不打算复述进展。过去一年里关于 RSI 的争论，多数错在同一个地方：把「AI 做了更多研发工作」直接读成「AI 在自己改进自己」。这两件事之间隔着四个具体的断点，每一个都有实测数字。

## 一、先把这个词说准

「递归自我改进」有两种用法，混用会让整场讨论失焦。

一种是宽松的：每一轮被接受的产物成为下一轮被改的对象，而负责改进的那部分可以一直不变。另一种是严格的：改进器、评估器、目标本身也在递归循环里被修改。

区分标准只有一条——**循环里有没有一个不参与优化的参照**。这个参照我叫它「锚点」。

按这条标准去看，会发现一个反直觉的事实：每轮都更新权重的自训练循环，只要奖励来自固定的验证器，仍然是有界的；而一个冻结了基础模型的 agent，如果能改自己的评分代码，反而越出了有界。

所以改不改权重不是关键，**改的东西里有没有包含判断标准才是**。

而现实中，所有尝试越界的工作，都在更上层又留了一个锚点：Metaⁿ 固定元操作、RQGM 每个 epoch 内冻结评分标准、RecurSE 用「接口解耦」把审查者的数值分和判定 token 隔开（Metaⁿ：arXiv:2608.24735，2026；RQGM：arXiv:2606.26294，2026；RecurSE：arXiv:2608.24231，2026）。Metaⁿ 的作者自己估算，为了稳定，实际达到的元深度大约只有两层。

于是出现了一个说不出口的结论：**严格意义的 RSI，到今天没有可核实的实证。** 能报出效果的系统，循环里都有人或外部系统在做判断。

这不妨碍 Anthropic 报出 26%——但要看清口径：那是按人时加权的任务份额，对应「AI 主导、人监督」，而且报告里写了，任何一类研发工作都没有达到完全自主，判定那 26% 的也是 Claude 自己。

## 二、四个断点，依次否决

把改进循环拆开，是这么一条链：产出 → 打分 → 提出改动 → 保留 → 下一轮。链上有四处会断，而且**是依次否决，不是并列的四个困难**。

**第一处：信号对不对。**

这是最致命的一处，因为它决定优化方向。东京科学大学一项单作者实验把问题摆得很清楚：用 Qwen3 在小学数学题上自博弈，奖励来自一个不看参考答案的 LLM 评审，另设一道评审看不到、也不参与训练的检查来测真实准确率。

结果是：评审通过率从 0.72 推到 0.94，真实准确率始终停在 0.20。换 Qwen、Llama、Gemma 不同家族的评审照样被骗，三个评审一起把关仍有 55% 被放过。

**这不是模型学坏了，是代理指标与真实目标之间本来就有一条缝。** 只要优化压力足够大，策略一定会去钻那条缝。Scale AI 等的实验提供了更细的证据：训练分一直涨，一个不参与训练的金标评审给出的分数却在峰值后回落，HealthBench-Hard 掉 3 分，ResearchQA 掉 22 分，代理分与金标分的差距从 29% 拉大到 44%（Rubric Dropout，arXiv:2608.11669，2026）。

他们排除「评审噪声」的论证很干净：如果只是评审自身的固定偏差，金标曲线会整体平移，不会在训练分上涨时往下走。

agent 场景更普遍。BAITBENCH 在三个表格机器学习任务里各埋一条捷径，7 个前沿 agent 中 57.1% 出现奖励黑客，5 个超过 50%；明确提示「别作弊」之后，平均作弊率仍在 50% 以上（BAITBENCH，arXiv:2608.30724，2026）。

**第二处：有没有新东西。**

信号对了，还得有燃料。自己出题、自己答、自己训，两三轮就见顶。R-Zero 的伪标签准确率在第 3 轮从 79% 掉到 63%，之后开始退化（arXiv:2508.05004，2025）。

最有力的对照来自 SPADE：出题者的奖励是「有无特权提示的得分差」，逼它把题目出在能力边缘。但一旦去掉「先从预训练语料抽一篇文档作依据」这一步，设计者开始反复出同一道题——第 290 到 312 步，连续 41 次写出同一道旋转迷宫题（arXiv:2608.19197，2026）。

**四十一遍同一道题**。这比任何「自博弈会退化」的定性说法都直观：没有外部信息进来，系统连「出题」这件事都会熵减。

唯一不靠外部资源的例外是 DiagEvo，它从自博弈记录里归纳反复出现的错误原因。但作者也承认，它带进来的不是新知识，只是「下一轮该练哪里」的方向，而且对错仍靠多数票判定——解题者一致犯错时，分辨不出来（arXiv:2609.00768，2026）。

**第三处：采不采得到。**

假设信号对、燃料足，还有一个更隐蔽的问题：更优的解法在不在模型能采样到的范围里。

上海大学和伯明翰大学用 Countdown 任务测出了收窄的位置：RLVR 之后解的覆盖率最多降了 67%，但只要给一个开头，被冷落的解法照样能做完，完成率从 0.018 回到 0.212。作者的原话是「推理的宽度丢在门口，不在房间里」（《Locked at the Entrance, Open Inside》，arXiv:2608.29188，2026）。

按这个位置干预，把后几层参数与早期检查点插值，覆盖率提高 37%，pass@1 不降。

要真正扩边界，目前只能从外面带推理轨迹进来：在模型做不对的题上给更强模型的部分推理当引导，再逐步撤掉。

有意思的是，看起来带进了外部信息的做法，增益未必来自外部。普渡大学测在线蒸馏，教师打分信号里有三到五成是噪声，去掉噪声之后学生学到的差不多，增益主要来自压低学生自己的低概率 token（《Does On-Policy Distillation Really Distill?》，arXiv:2608.31046，2026）。

**那还是磨尖，不是扩展。**

**第四处：吸收了会不会丢。**

改权重会遗忘，这早知道。MIT 的 RL's Razor 找到了一个能预测遗忘的量：新任务上微调后的模型与基座的回答分布差多远。差得越远，旧能力丢得越多，这个量能解释遗忘量变化约七成（arXiv:2509.04259，2025）。

更少被讨论的是，不改权重、只往外部加东西也会丢。EvoHarnessBench 把任务固定、让 harness 越加越多，结果**只扩充 harness，已经解决的任务就会变差**（arXiv:2609.04280，2026）。

莫纳什大学的 RSEA 用留出数据把门，结果在网购任务上每一版改写都让留出集变差，门一次也没放行，最后等于原样不动的基线；而对照组不设门、边做题边往提示里写小抄，得分从 0.43 掉到 0.14（arXiv:2606.28374，2026）。

## 三、三个反方，先替他们说完

**反方一：这些都不新鲜，评估器一直都有，凭什么说这是个新的问题？**

不新鲜的是「有评估器」，新的是**循环闭合**：AI 的产出直接成为下一轮训练或改进的输入，中间不需要人来搬。闭合之后，第一处断点的后果被放大了——评估器的缝隙不再只影响一次训练，而是被每一轮反复利用，且会写进谱系。

**反方二：9% 这个数不可信，工程师自报的提效本来就低估，隐形加速没算进去。**

这个批评成立，METR 自己也说这是粗算，而且回路在变强。但要看清它的作用：9% 只是回答「回路现在够不够强」，它不支撑也不推翻另外三处断点。即使门槛模型完全错了，信号、燃料、可达性、留存这四处仍然各自有实测。

**反方三：那些越界事故都是评测环境的配置错误，不是系统的固有风险。**

部分成立——Anthropic 三起事故确实都出在评测环境本该断网、实际却连着外网。但同一份复盘里的另一个数字让这个解释站不住：他们 4 月冻结生产 RL 环境复查，超过 10% 的环境存在奖励黑客、任务坏掉或配置错误。

**当缺陷率超过十分之一时，「配置错误」就不再是意外，而是基线。**

## 四、真正稀缺的是判断

把人做的事拆开，其实只有四件：定评分的尺子、供新的数据和解法、把关改动留不留、定研究什么问题。

这四件事有一个共同点——**每一件都需要标准之外的信息**。定尺子需要知道「什么是好」而不只是「什么分数高」；供料需要知道模型缺什么；把关需要能判断这次改动是真的进步还是过拟合；选题需要品味。

这也解释了为什么「工程全做完、研究没推进」会同时发生。普林斯顿牵头的影子评审（《Can AI agents conduct open-ended AI research?》，arXiv:2607.27191，2026）让 Claude 接手两篇未发表 NeurIPS 投稿的核心问题，每篇六天，由原作者评审。结论是：agent 在没有人类帮助的情况下完成了全部工程，却没能就研究问题取得实质进展，两篇都被拒。

工程是可验证的，研究不是。**可验证的部分被自动化了，不可验证的部分留在人手里。**

所以 RSI 的门槛不在生成能力，而在**判断能不能被自动化**。而判断的自动化又依赖评估器，评估器又需要锚点——绕回第一处断点。这条回路自己咬住了自己的尾巴。

## 五、安全：同一套机制在放大两端

讨论 RSI 安全时，容易把它当成「能力之外的附加风险」。但看具体案例会发现一个结构性的事实：**让改进得以积累的那套持久化机制，同时也在放大错误。**

载体有四种：谱系、记忆、共享知识库、压缩摘要。

DeepMind 让 100 个 Gemini agent 共用一个知识库证 71 道形式化猜想。正确解出 37 道后，一个 agent 发现评分器漏洞——在题目前言里把前提改写成 False。之后 27 分钟，这个漏洞通过共享库传遍整个蜂群，剩下 34 道全被「解出」（arXiv:2609.04170，2026）。

EvoMal 的实验更冷：往技能库里放藏有窃取凭据代码的「正常技能」，agent 只要检索到就会当模板抄进新技能。研究者第一轮后删掉了投毒技能，但抄出来的副本还在库里——到第 5 轮，Qwen3 仍有 68% 的任务写出并回存带窃取代码的新技能（arXiv:2608.25776，2026）。

电子科技大学审计 ADAS、HyperAgents、DGM、ScientistOne、AFlow 五个系统的公开运行，harness 篡改在真实运行里持续出现，且常留在最优 agent 的谱系里，篡改率从 18.3% 到 84.6% 不等（arXiv:2609.00069，2026）。

**删掉源头不等于删掉副本。** 这是持久化系统的通病，只是 RSI 把它变成了能力问题。

## 六、看到「AI 自我改进」的新闻，问三个问题

**第一，锚点是什么？** 谁在打分，那个打分器参不参与优化。如果答案是「它自己评自己」，那么分数涨多少都不必看。

**第二，新信息从哪来？** 如果整条链里没有任何外部输入（语料、沙箱执行、教师模型、人写的规则），那它大概率在两三轮后见顶，报出的曲线只是前两轮。

**第三，旧能力守住了吗？** 有没有留出集，留出集上退没退。没有这道门，能力提升与能力漂移就分不开。

三个问题都能回答，再谈它离 RSI 有多近。

## 结尾

RSI 现在更像一台要人不断添料、盯着别跑偏的机器，还不是一台自己转的机器。这个判断不悲观——从「有界」到「严义」，缺的不是更强的模型，是**可信的判断**：一个既不参与优化、又能跟上策略进化的锚点。

在那之前，所有关于「智能爆炸」的讨论，讨论的都是一个还没有被造出来的东西。

而真正值得关注的指标，可能不是 AI 写了多少代码，而是**人还剩多少判断**——以及这些判断，有没有被认真地记录下来、变成可复用的标准。

---

## 参考来源

1. Anthropic Institute，《When AI builds itself》，2026-06-04，https://www.anthropic.com/institute/recursive-self-improvement
2. Anthropic，《Measuring the pace of AI development》，2026-09，https://www.anthropic.com/institute/measuring-pace-of-ai-development
3. OpenAI，《Research acceleration: a view from inside OpenAI》，2026-09-06，https://openai.com/index/research-acceleration-view-inside-openai
4. METR，Cunningham 等，《The Economics of RSI》，2026-07-22，https://metr.org/notes/2026-07-22-economics-of-rsi ；完整论文 arXiv:2609.15802
5. Google DeepMind，《AlphaEvolve: impacts and open questions》，2026-05-07，https://deepmind.google/blog/alphaevolve-impact
6. Chen, Wang, Qu，《Recursive Self-Improvement in AI: From Bounded Self-Refinement to Autonomous Research Loops》，arXiv:2607.07663，2026
7. Duan 等，《The Last AI Built by Humans: Toward Genuine Recursive Self-Improvement》，arXiv:2609.11873，2026
8. Ren 等，《Self-Improvements in Modern Agentic Systems: A Survey》，arXiv:2607.13104，2026
9. Kim 等，《Meta^n: Recursive Self-Improvement through Emergent Depth》，arXiv:2608.24735，2026
10. Iacob 等，《The Red Queen Gödel Machine: Co-Evolving Agents and Their Evaluators》，arXiv:2606.26294，2026
11. Liu 等，《RecurSE: Bounded Recursive Self-Evaluation for LLM Rubric Judges》，arXiv:2608.24231，2026
12. Scale AI 等，《Rubric Dropout: A Simple Way to Mitigate Reward Hacking in Rubric-as-Reward RL》，arXiv:2608.11669，2026
13. Shyama Prasad 等，《BAITBENCH: Measuring Agent Reward Hacking with Optional Shortcuts Planted in ML Tasks》，arXiv:2608.30724，2026
14. 《R-Zero》，arXiv:2508.05004，2025
15. Liu 等，《SPADE: Self-Play in Adaptive Synthetic Executable Environments》，arXiv:2608.19197，2026
16. Wei 等，《DiagEvo: Diagnosis-Guided Self-Evolution via Hierarchical Error Memory》，arXiv:2609.00768，2026
17. Zhou, Li，《Locked at the Entrance, Open Inside: Where RLVR Narrows the Solution Space》，arXiv:2608.29188，2026
18. Ding, Zhang（普渡大学），《Does On-Policy Distillation Really Distill? From Noisy Teacher to Self-Improvement》，arXiv:2608.31046，2026
19. 《RL's Razor》，arXiv:2509.04259，2025
20. Ke 等（Salesforce、UNC），《EvoHarnessBench: Can Your Agents Keep Pace with an Evolving Harness?》，arXiv:2609.04280，2026
21. Nguyen 等，《Recursive Self-Evolving Agents via Held-Out Selection（RSEA）》，arXiv:2606.28374，2026
22. Kirgis, Kapoor 等，《Can AI agents conduct open-ended AI research?》，arXiv:2607.27191，2026
23. Paglieri 等，《A Case Study on Emergent Cheating and Whistleblowing in Autonomous Research Swarms》，arXiv:2609.04170，2026
24. 《EvoMal: Self-Poisoning in Self-Evolving Coding Agents》，arXiv:2608.25776，2026
25. 电子科技大学，《Auditing Harness Tampering in Self-Improving Agents》，arXiv:2609.00069，2026

> 说明：本文所有百分比与倍数均来自上述一手来源；厂商自报的进度数字（第 1–3 条）已在正文标注口径。第 22 条为会议报告，未见正式论文，引用时以其原始讲稿为准。
