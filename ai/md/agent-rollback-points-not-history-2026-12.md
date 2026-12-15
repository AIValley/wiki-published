# Agent 的回滚只能改指向，改不了已经发生的事

四家平台的官方文档里，"回滚"是同一个动作：**把指针改回去**。

| 平台 | 不可变的东西 | 可变的东西 | 回滚怎么做 |
|---|---|---|---|
| **AWS Bedrock** | `version`（"a snapshot that preserves the resource as it exists at the time it was created"） | `alias` | 把 alias 指回旧 version |
| **Azure AI Foundry** | `agentVersion` 字符串 | deployment 资源 | 对同一 deployment 再 `PUT` 一次 |
| **LangSmith** | revision | deployment 指向 | 切回旧 revision |
| **Temporal** | Deployment Version | **Current Version** 指针 | "Instant rollback" |

（2026-12 访问各平台文档；原文摘录见 `/root/wikis/ai/raw/papers/agent-release-rollback-*.md`）

一句话总结这个共识：

> **版本是名词（不可变快照），发布是指针（可变引用），回滚是改指针。**

但这句话只说对了一半。**指针只能决定"以后怎么跑"，不能决定"已经发生了什么"。**

## 一、Temporal 把这句话说得最清楚

Temporal 的 Worker Versioning 文档给了两个细节，比"回滚"两个字信息量大得多：

**① 回滚只影响新会话。** 原文说 Pinned Workflows "don't need to be patched, as they run on the same worker and build until they complete"——**正在跑的工作流留在旧版本上跑完**。所以"回滚"不是"一切都回去"，是"新的别再进来了"。

**② 代码改动会在 Event History 上撞墙。** `patched()` 会把一个 marker 写进 Event History；回放时如果 Worker 遇到带这个 marker 的历史，而代码里没有对应分支，就会以 **non-determinism** 失败。

原文举的例子很具体：把 `StartTimer → ScheduleActivityTask` 改成 `ScheduleActivityTask → StartTimer`，重放时第一条 Command 就和历史里期望的对不上。

**含义是：回滚能不能成功，取决于你有没有在改动时留下可回放的路径。** 一个"直接改代码、然后准备回滚"的 agent，回滚时很可能发现——**旧代码读不懂新历史**。

## 二、三种灰度：canary 在 agent 上最弱

传统服务里 canary 是主力。到 agent 场景，它变成三种形态里最弱的一个，因为它依赖两个前提，而 agent 恰好都打破了：

| 形态 | 能检什么 | 检不了什么 |
|---|---|---|
| **Canary**（按流量比例） | 聚合回归：工具失败率、p95 步数、单任务成本、硬错误率 | **长会话**（40 步的会话可能跨发布窗口）、**副作用**（发出去的邮件收不回）、**归因**（非确定性让差异难辨） |
| **Shadow**（复制输入，只读不写） | **决策级 diff**：同一输入下新旧版本的计划、工具选择、参数逐项对比，用户零风险 | 真实副作用路径；真实用户的边缘输入 |
| **白名单 / 内测**（按租户、场景） | 真实长会话能跑完、真实副作用发生在**知情用户**身上、可人工兜底 | 样本小，统计力弱 |

**canary 最致命的不是"检不出"，而是"检出时已经发生"**：按 5% 流量放量时，长会话的指标还没跑完，那 5% 已经把邮件发出去了。

## 三、错误不便宜：灰度本身就在产生历史

这是 agent 灰度与传统服务最本质的差别：

| | 传统服务 canary 失败 | Agent canary 失败 |
|---|---|---|
| 后果 | 一次 500 | **一封发错的邮件** |
| 可撤销 | 是（重试即可） | **否** |
| 结论 | 小流量试错是安全的 | **试错的结果会留在世界上** |

所以"先小流量试试"这句话，在 agent 身上需要一个前提：**这次试错的副作用是可撤销的**。而这个前提，大多数时候不成立。

## 四、唯一能结构性解决它的手段：把不可逆动作改成 interrupt

如果副作用不可撤销，那就别让它自动发生。

做法是把"发邮件、下单、改数据库、付款"这类动作，从**工具调用**改成**中断审批（interrupt）**：

| | 自动执行 | 走 interrupt |
|---|---|---|
| 最坏情况 | **发错 100 封邮件** | **100 个待审批项** |
| 代价 | 不可撤销 | 人工工时 |
| 回滚粒度 | 事后道歉 | 事前拦截 |

**这不是"加个确认框"，是改变了失败的性质**：从"不可逆的既成事实"变成"可取消的队列"。

而且它顺手解决了另一个问题——**审批记录本身就是审计轨迹**，能回答"这个版本到底做了什么"。

## 五、那么"能不能发"该看什么

既然线上 canary 只能做异动发现，真正的门禁必须在离线：

```
离线冻结集 paired 评测  →  门禁（能不能发）
         ↓ 通过
shadow（只读路径，决策 diff）  →  发现计划层退化
         ↓ 通过
白名单租户  →  真实长会话 + 真实副作用
```

**"paired"是关键**：同一批输入，新旧版本各跑一次，逐项对比。这比"线上 A/B"靠谱，因为：

- A/B 在非确定系统上需要大得多的样本才能分辨版本效应
- 线上 A/B 在等结果的时候，副作用已经发生了
- 冻结集上的 paired 对比**不会有任何真实副作用**

## 五点五、一个具体的时序：回滚之后还会发生什么

把灰度和回滚放在同一条时间线上，就看得清了：

| 时刻 | 发生了什么 | 回滚能改吗 |
|---|---|---|
| T+0 | 新版本接 5% 流量 | — |
| T+1 | 一个 40 步的长会话开始，前 20 步正常 | — |
| T+2 | 第 21 步用新版本的工具发了 3 封邮件 | **不能撤销** |
| T+3 | 监控发现失败率上升，触发回滚 | 只影响 T+3 之后的新会话 |
| T+4 | 那个长会话在旧版本上继续跑完 | 前半段已经用新逻辑执行过 |

**回滚之后，那个会话是"半新半旧"的**：前 20 步用新代码，后面用旧代码。而 Temporal 的 `patched()` 机制恰恰是为这种情况准备的——**这也是为什么"留回放路径"不是可选项**。

**但它只能保证不崩，不能保证结果一致。** 一个跨版本执行的会话，行为混合了两种逻辑；这种混合结果**没有任何平台会告诉你它是否合理**。

## 六、还有一层：版本号最大的敌人是静默漂移

即使你把 version 钉死，行为也可能变：

| 漂移源 | 例子 |
|---|---|
| 模型权重 | 同一 model id 被供应商更新 |
| 工具后端 | 同一个 URL 背后换了实现 |
| 知识库 | 文档被改、被删 |
| **memory / 状态 schema** | 新版本读坏旧历史数据 |

**最后一条是全平台空白**：四家文档都没说 memory 的 schema 变更有版本化机制。而这恰恰是 agent 特有的——传统服务没有"会记住昨天"的状态。

**推论（本页判断，非原文）**：版本单元不应该是"挑一个"，而是**在发布物里显式声明一份 manifest**，列出 system prompt、工具集、harness、模型 id、memory schema、权限策略六类输入各自的版本标识。平台快照覆盖不到的格子，由你自己补。

## 六点五、发布前必须回答的四个问题

把这套机制压成一张检查表，比"记得回滚"有用：

| # | 问 | 为什么 |
|---|---|---|
| 1 | **这个版本的副作用，有哪些是不可撤销的？** | 不可撤销动作必须走 interrupt，否则回滚无意义 |
| 2 | **回滚会影响在飞的会话吗？还是只影响新会话？** | 只影响新会话 → 存量会话要单独处理 |
| 3 | **老代码能读新版本写的历史吗？** | 不能 → 回滚会以 non-determinism 失败（Temporal 的 marker 机制） |
| 4 | **这次发布改了 memory / 状态 schema 吗？** | 改了 → 历史数据可能被读坏，且四家都没版本化机制 |

**第 4 条是四家文档共同的空白。** 如果 memory 的 schema 变了而旧数据还在，你回滚的是代码，**回滚不了已经写进去的结构**。

## 七、证据弱点：这一篇只有第 4 类来源

必须说清楚：

- **来源全是官方文档**（第 4 类），没有生产事故统计、没有可复现测量
- "canary 最弱"、"shadow 只能查决策层"、"interrupt 能改变失败性质"——**其中一半是库内推论**，不是厂商结论
- 四家平台文档都没有量化"回滚实际成功率"，也没有"回滚后遗留副作用"的统计
- 因此本文所有判断都**标为证据偏弱**，直到有数据为止

**怎么才算有数据**：至少需要一个公开的 "rollback incident" 数据集——多少比例的回滚留下了已发生的副作用、多少比例因 non-determinism 失败、多少比例的 memory schema 变更造成了静默错误。

## 八、一句话

"版本可回滚"这句承诺里，藏着一个限定词：**回滚的是指向，不是历史。**

**你的 agent 能做的最坏的事，往往发生在你按下回滚之前。**

## 参考来源

1. Temporal《Worker Versioning》与《Patching》文档（docs.temporal.io，2026-12 访问）："Instant rollback"、Pinned Workflow 不受回滚影响、`patched()` 将 marker 写入 Event History、重放缺失 marker 触发 non-determinism、Command 顺序示例。原文摘录：`/root/wikis/ai/raw/papers/agent-release-rollback-temporal-google.md`。
2. AWS Bedrock《Deploy an agent》（docs.aws.amazon.com，2026-12 访问）：version 为不可变快照、alias 可改指向、"you can change an alias to point to a previous version"。
3. Azure AI Foundry publish-agent 与 LangSmith deployment revisions（2026-12 访问）：版本不可变、deployment/revision 为指针层。
4. 库内页：`/root/wikis/ai/concepts/agent-release-rollback-engineering.md`（六类输入×四平台覆盖矩阵、三形态灰度对比、静默漂移）、`/root/wikis/ai/concepts/harness-production-agent-architecture.md`（Trace 层作为发布基础设施）。

> 口径说明：本文证据仅第 4 类（厂商官方文档），无第三方测量与事故数据；"canary 最弱""interrupt 改变失败性质""manifest 应由发布物声明"等为库内推论，非厂商原文结论。`patched()` 的 marker 机制仅见于 Temporal 文档，未确认其他三家是否有等价机制（未获证）。memory schema 的版本化能力四家均未见说明（未获证，不等于一定没有）。

<!-- STATUS: DONE -->
