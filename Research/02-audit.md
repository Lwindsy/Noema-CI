# Noema CI 文献综述：独立审核

## 复核结果（第二轮，2026-11-28）

- **复核范围**：只核第一轮 §4.1 的 10 项必改，以及修订版新增的事实性说法（BugSwarm、ActionsRemaker、GHALogs、Multi-SWE-bench、SWE-PolyBench、ExpeRepair、MDE 6.5–7.5pp 等）。没有对综述的其他部分重新审核。
- **核对方式**：
  - 新增论文都读了一手来源：ActionsRemaker 和 GHALogs 读的是会议 PDF 全文；Multi-SWE-bench（arXiv 2504.02605v1）、SWE-PolyBench（2504.08703v1）、ExpeRepair（2506.10484v1）读的是 arXiv HTML 全文。
  - 许可用 GitHub API、HF API 和 Zenodo API 核对。
  - CRB 的数字在第一轮下载的 564 行数据上复算。
  - `commit_date` 的含义，用 GitHub API 抽查了 4 条实例（wandb、errbot、river、optuna）。

### 结论

**更新后的结论：修正后可用（open 1 项，改动很小）。**

10 项必改中，9 项已解决，1 项部分解决。修订版新增的论文数字全部与一手来源一致，没有发现新的事实错误，只有几处不影响结论的措辞或口径小问题（见下方“非阻塞备注”）。

唯一的开放项是第 6 项泄漏控制里的时间口径：`commit_date` 是**失败提交**的时间，而开发者修复要晚几分钟到两天才出现。“用开发者参考修复提取技能”这个消融臂如果仍按 `commit_date` 排序，就会提前用到当时还不存在的修复。把这一处改成按修复提交的时间排序，综述就可以直接采用。

### 逐项复核：第一轮的 10 项必改

| # | 必改项 | 判定 | 复核依据 |
|---|---|---|---|
| 1 | GitBug-Java 55 → 5 次 | **已解决** | §2 总表、§3.7、Q6 三处都改成了 5 次，并写明出错原因（`<math alttext="5">` 在纯文本中拼接成 “55”）。GitBug-Actions 那一行也是 5 次。 |
| 2 | RETRACE 消融区间与 Historical-Plan 描述 | **已解决** | §3.3 写成 2.0–5.1，并附上论文自己的 3.5 / 4.4 / 2.0。Historical-Plan 改为“按 ThinkRepair 做法从历史修复生成的紧凑计划”，出处改为 §4.1 和 §4.2，与原文一致。 |
| 3 | E6 不能“采用” Flaky Builds 数据集 | **已解决** | 总表、§3.11、Q6 都改为只参考它的打标签方法，并写明带标签数据只来自 10 个项目。E6 降到第三档。新增的产量估算我复算过：52,610 / 4.86M ≈ 1.08%，乘以 67.73% 后，约合每万次构建 108 个重跑构建、73 个 flaky 标签，算术正确。它用的是 [R23] 两个互相矛盾的构建总数中的 4,861,768，选另一个数结果几乎不变；综述也已注明这个比例来自 Java 项目。 |
| 4 | 删掉“足够”，写明规模和统计功效 | **已解决** | 277 条评估集、agno 占 21.8%、agno 与 axolotl 合计 35.1%、84 条分布在 64 个分支上，这些都与我的实测一致。RETRACE 切分复算出 157 / 408，我用 HF `/statistics` 的仓库频数（区分大小写）也复算出 157 / 408；不区分大小写时是 156 / 409。McNemar 的 n 表（5pp 需要 469–626 条，8pp 需要 182–243 条，10pp 需要 115–155 条）我逐格复算一致。在 n = 277、两系统结果不一致的实例占 15% / 18% / 20% 时，MDE 分别是 **6.49 / 7.11 / 7.50 个百分点**，与综述的 6.5–7.5 一致。我第一轮写的“约 8”是更粗的估计，以综述这个数为准。报告要求（宏平均、分簇 bootstrap、去掉 agno 的敏感性分析、技能产量曲线）都已写入。 |
| 5 | LogDx-CI 的 agent 设定是差异点 (1) 的风险 | **已解决** | §3.5 的 agent 数字逐项与 Table 5 一致：0.749 / 0.37 次，0.747 / 0.97 次 / 0.000，0.710 / 0.69 次，0.688 / 1.68 次 / 0.029，0.689 / 2.60 次。E1 改为单次调用和 agent 两种设定都跑，并以 `hybrid-grep-120k-rtk-tail` 为基线。价值主张改为 token 数、工具调用次数和自信错误率，§5 第 2 条也新增了这条风险。 |
| 6 | 泄漏控制 | **部分解决（open）** | 已写入的部分是对的：浅克隆到 `sha_fail` 并删除其他 refs，沙箱禁止访问提交页面和 API；跨仓库检索也遵守时间顺序；用 `git merge-base --is-ancestor` 做祖先关系分析。<br>**还差一处时间口径**：我用 GitHub API 抽查了 4 条，`commit_date` 都等于 `sha_fail` 的 **author date**，而 `sha_success` 的提交时间分别晚 1h13m、3h05m、约 46h、44m。所以“只能检索 `commit_date` 早于目标的技能”这条规则，对于 Noema 自己在线修复得到的技能是成立的（部署时 Noema 在失败后立刻修复）；但对 Q4 对照 (b) “用开发者参考修复来提取技能”和 RETRACE 切分对照**不严密**：来源实例的开发者修复可能晚于目标的失败时间，等于提前用了未来的修复。<br>**修法**：开发者修复的可用时间取 `sha_success` 的 committer date（用 GitHub API 补齐），要求它早于目标 `sha_fail` 的时间；并注明 `commit_date` 是 author date，rebase 后可能与 committer date 不一致（errbot 那条差了 2h49m）。 |
| 7 | 防作弊规则的误报校准 | **已解决** | 校准表的 324 / 106 / 85 / 32 / 14（共 565 条）与我在 564 条上的 323 / 106 / 84 / 32 / 14 一致，差异来自多了一行和正则写法。规则改为“窄范围硬拒绝 + 对比参考修复 + 复核 + 双向报告”，设计合理。实施时，硬拒绝规则本身在开发者修复上的误报率也应该单独报告；综述的“双向报告”已经覆盖了这一点。 |
| 8 | CRB 使用的前置条件 | **已解决** | 包括约 50 条分层 pilot、运行次数估算、fork 启用 Actions（引文与 GitHub 文档原文一致）、只评测不再分发、联系作者、68 条许可干净的子集。另有一处小澄清见下方“非阻塞备注”第 3 条。 |
| 9 | 砍到一个月能完成的范围 | **已解决** | 改为三档，并附周计划。第一档是 P0、E1、E2、E3、A1；Java 和 TS/JS 降为第二档的小规模 pilot，自挖和 E6 降为第三档。多语言选项按协调要求保留为分档，不再占用主线工期。 |
| 10 | 补上遗漏的工作 | **已解决** | 新增 §3.4（ExpeRepair）和 §3.8–3.10（BugSwarm、ActionsRemaker、GHALogs、Multi-SWE-bench、SWE-PolyBench），总表多了 6 行；Q1、Q4、Q7、Q8 都相应更新。数字核对见下表。BugSwarm 当前 GitHub Actions 工件的数量写成“未找到”，处理是诚实的。 |

### 修订版新增事实的核对

| 说法 | 判定 | 一手来源核对 |
|---|---|---|
| **ActionsRemaker**：180 对 / 67 个仓库，其中 87 对手工挑选、93 对按 Java 条件挖掘；130 对（72.2%）可复现，来自 43 个仓库；只支持 ubuntu-18.04 / 20.04 / 22.04；不支持调用 Docker 的 action、需要 secret 的 action、不可 reset 时带 submodule 的 checkout；Table I 为 23（12.8%）/ 10 / 8 / 6 / 3；没有许可，最近推送 2026-03-05 | 正确 | ICSE-Companion 2023 PDF 的 Abstract、§III-C、§III-D、§IV、Table I（87 对来自 11 个仓库，93 对来自 56 个仓库，合计 180 / 67）；GitHub API 显示 `license: null`、`pushed_at` 2026-03-05 |
| **GHALogs**：2023 年 10 月 1–5 日选仓库，>100 star、90 天内 ≥30 次 run，每个 workflow 抓最近 5 次 run，日志 ZIP 超过 20 MB 的丢弃；共 28,322 个仓库 / 116,259 个 workflow / 513,492 次 run；摘要写 “25k”，与表不一致；Python 5.52k / 97.31k，TS 4.44k / 84.19k，JS 2.78k / 44.2k，Java 2.07k / 36.66k；没有报告失败 run 数，也没有修复配对；CC BY-SA 4.0，日志包 142.3 GB | 正确 | MSR 2025 PDF 的 §IV-A–B 和 Table I（Total 一行为 28 322 / 116 259 / 513 492；摘要和结论都写 “25k repositories”）。论文只保留结论为 success、failure、timed_out 的 run，所以确实含失败 run，但没有给出数量。Zenodo API 显示许可为 `cc-by-sa-4.0`，`github_run_logs.zip` 为 142.29 GB。 |
| **Multi-SWE-bench**：共 1,632 条；Java 128 条 / 9 个仓库，TS 224 / 3（mui 174），JS 356 / 6（svelte 272）；各语言最佳结果 Java 23.44、TS 11.61、JS 5.06；HF 标签 `other` | 正确 | arXiv v1 Table 1（各仓库实例数逐个加总吻合）、Table 4（每列最大值：Java 23.44 是 MSWE-agent + Claude-3.7-Sonnet，TS 11.61 是 MopenHands + Claude-3.5-Sonnet，JS 5.06 是 MagentLess + o1 与 MopenHands + Claude-3.7 并列）；HF API 显示 `license:other` |
| **SWE-PolyBench**：2,110 条 / 21 个仓库；Java 165（6 个仓库）、JS 1,017（Table 9 写 1,078）、TS 729（5 个仓库）、Py 199；Sonnet 3.5 下 Java 16.4、TS 13.0、JS 12.6；HF 标签 MIT | 数字正确，有一处口径小问题 | 正文 §3.1 和 Table 9 一致，1,017 与 1,078 的矛盾确实存在。HF API 显示 `license:mit`。Table 3 中，Java 16.4 是 **SWE-Agent-PB** + Sonnet 3.5，TS 13.0 和 JS 12.6 是 **Aider-PB** + Sonnet 3.5，是不同 agent 的最大值；Q2 表把它们写在同一行“Sonnet 3.5 / agent”下，应注明 agent 不同（非阻塞）。 |
| **ExpeRepair**：情景记忆 BM25 取 Top-5；语义记忆每个 agent 最多 15 条，满了按 LRU 淘汰；记录带时间戳；先跑 seed 集，之后在线更新；SWE-bench Lite 47.7%，去掉经验模块 41.3%，去掉示例 43.7%，去掉洞见 46.0%；代码 MIT | 正确，有一处补充 | arXiv HTML 的 App. A.1（“capped at 15 … least recently used”，“top-5 … BM25”）和 Table 1–2；GitHub API 显示 MIT。补充：说它“没有更强的 oracle”基本成立，但 ExpeRepair 在复现脚本之外，还有一个 LLM 生成 3 个验证测试加 4 个增强补丁再由 LLM 评审的验证阶段（App. A.1）。Q4 表里写它的入库门槛是“复现脚本通过”，可以补上这一点（非阻塞）。 |
| **BugSwarm**：3,091 对；`--github-actions-only`；README 声称复现率约 97%；只有 112 个（3.6%）适合 APR；仓库许可 `NOASSERTION`，客户端 BSD-3 | 正确 | README 第 17 行（“~97%”）、第 212–215 行（`--github-actions-only`）、第 230–231 行（下载每个 job 的原始日志）、第 270 行（跑三次检查复现性和 flaky）；GitHub API 显示 `BugSwarm/bugswarm` 为 NOASSERTION、`BugSwarm/client` 为 BSD-3-Clause。3,091 和 112 / 3.6% 在第一轮已经和检索摘要对上。2023 年海报的数字，综述已标【仅摘要】。 |
| **MDE 6.5–7.5pp** 及 n 表 | 正确，有前提 | 复算一致（见第 4 项）。前提是**实例相互独立**；同一仓库内的实例相关（agno 占 22%），实际 MDE 会更大。综述已经要求做按仓库分簇的 bootstrap，所以把 6.5–7.5 当作乐观下界来读即可（非阻塞）。 |
| RETRACE 切分在 CRB 上复算为 157 / 408 | 正确 | 见第 4 项。 |
| Q6：重跑使用相同的 `GITHUB_SHA`，30 天内可重跑，最多 50 次 | 正确 | 第一轮已对照 GitHub 文档原文。`run_attempt` 和按 attempt 查询的端点（[R33]）本轮没有逐字核对，但这是 REST API 的公开字段，可信。 |

### 非阻塞备注（不计入 open）

1. **MDE 内部口径不一**：§1 写“约 7–8 个百分点”，Q4 和 §5 写 6.5–7.5，建议统一。
2. **SWE-PolyBench 和 Multi-SWE-bench 的“最佳结果”**：都是在不同 agent 或模型组合里分别取各列最大值，引用时应注明。
3. **“许可干净子集”的措辞**：这个子集是我在第一轮建议的，需要澄清。68 条实例本身来自宽松许可的仓库，但 CRB 版本里那 68 条的日志是 2026 年重放生成的，ground truth 也被 CRB 作者改写过，而 CRB 本身没有许可。要做到真正“许可干净”，应使用 **LCA 自己发布的那 68 条**（LCA HF `default`），只用 CRB 来对齐实例 ID。
4. **ExpeRepair 的验证阶段**：见上表，Q4 表格可以补充。

### open 计数：1

第 6 项：开发者修复的可用时间应以 `sha_success` 的提交时间为准。

---

## 第一轮审核（2026-11-28）

- **审核对象**：`Research/01-literature-review.md`（2026-11-28 版），下文简称“综述”。
- **审核日期**：2026-11-28。
- **审核方法**：
  - 先在没看综述的情况下，从一手来源独立整理事实表（附录 A），再逐条对照综述。
  - CI-Repair-Bench（下称 CRB）的数据，我通过 HF datasets-server 拉取了 565 行中的 564 行，在本地重新统计。第 480 行太大，接口读不出来，所以仓库计数改用 `/statistics` 接口的数字。
  - 综述独有的次要论文（PhantomRun、ComBench、AndroidBuildBench、Flaky Builds、EvilGenie）读了 arXiv HTML 全文，抽查关键数字。
  - GitHub 文档、act 和 GitBug 仓库的说法，用官方文档页面和 GitHub API 核对。
  - 标 **〔审核员实测〕** 或 **〔审核员估算〕** 的，是我自己算出来的，原文没有。

## 0. 结论速览

**结论：修正后可用。** 综述的骨架是对的：主数据用 CRB，日志诊断协议借 LogDx-CI，新颖性上承认 RETRACE 已经做过经验复用。大多数数字和一手来源一致，而且研究员发现了几处我也独立发现的问题（CRB 行数对不上、没有许可、大量实例在作者 fork 下）。

需要修正的分三类：
1. **事实错误**：GitBug-Java 的重复运行次数写错（55 → 5，共三处）；RETRACE 的消融区间和对照组描述有误。
2. **夸大**：E6 triage 数据源的规模被夸大；“19 个仓库 / 385 条足够做按时间回放”的结论缺乏依据。
3. **推理缺口**：
   - 没有把 LogDx-CI 的 agent 设定结论当作差异点 (1) 的新颖性风险；
   - 没有处理 git 历史泄漏和跨仓库时间泄漏；
   - 提议的防作弊规则没有做误报校准；
   - 复现成本没有量化，许可没有应对方案；
   - 七个实验加四项自挖任务，与一个月工期明显冲突。

**必须修正：10 项**（见 §4）。

---

## 1. 事实核查

判定标准：**正确**＝与一手来源一致；**有误**＝数字或事实错了，给出正确值；**无依据**＝来源没有这么说，或综述没给出处；**夸大或误读**＝数字没错，但结论超出了证据。

### 1.1 不正确或需要修正的条目

| # | 综述位置 | 综述说法 | 判定 | 正确值与来源 |
|---|---|---|---|---|
| F1 | §2 表 GitBug-Java 行；§3.6；Q6 | GitBug-Java 每个 bug “离线跑 55 次，结果都一致才保留”；Q6 写“K 次或 55 次一致性过滤” | **有误** | 是 **5 次**。arXiv HTML 里该数字是 `<math alttext="5">`，转成纯文本时显示成了 “55”（GitBug-Java §2.4，https://arxiv.org/html/2402.02961v2 ）。GitBug-Actions §3 也写 “We set N to 5”。 |
| F2 | §3.3 结果 | RETRACE 消融中“去掉任一视图下降 3.5–5.6 个点” | **有误** | Table 3 中，完整版减去单视图变体的差值是：MiniMax 3.5 / 4.7，DeepSeek 4.4 / 5.1，Codex 2.0 / 4.0，所以区间是 **2.0–5.1**。论文自己写的是 “exceeding the stronger single-view variant by 3.5, 4.4, and 2.0”（RETRACE §4.2，Table 3）。 |
| F3 | §3.3 结果 | Historical-Plan 是“直接用原始历史”的对照组，作者归因见“§5 结果” | **有误** | Historical-Plan 是按 ThinkRepair 做法，从同一批历史修复**生成的紧凑修复计划**。论文说直接给完整 PR 历史会超出上下文，所以才没这么做（RETRACE §4.1 “Baselines”）。“噪声”这个归因出自 §4.2，不是 §5。 |
| F4 | §1 推荐表 E6；§2 表；Q6 | 采用 “Flaky Builds in GHA 数据集（Java，1,960 项目）”作为 triage 标签来源 | **夸大或误读** | 1,960 个项目的是**构建/重跑记录**数据集。用于 flaky 检测的**带标签数据集只来自 10 个项目**：“a curated flaky failure dataset derived from 10 projects”（arXiv 2602.02307 §1 贡献列表）。综述自己也说没找到下载地址和许可（Q6），所以不能写成“采用”。 |
| F5 | §1 结论；推荐表 E3；Q1 | “19 个仓库各有 ≥6 条，共 385 条，足够做仓库内按时间回放” | **数字正确，结论夸大** | 数字我复算一致，不过这是 `repo_name` 区分大小写的结果；把 LightRAG 和 lightrag 合并后是 20 个仓库 / 391 条。但“足够”没有依据，原因见 §3.2：<br>• 按 ⌊30%⌋ 切出历史集后，评估集只剩 **277 条**；<br>• agno 一个仓库占 21.8%，agno 加 axolotl 占 35.1%；<br>• 同一仓库里的实例分散在大量不同分支上（agno 84 条分布在 64 个 `head_branch`），时间上的“更早”不等于“在祖先提交中”；<br>• 配对检验大约只能检出 ≥8 个百分点的差异。〔审核员实测/估算〕 |
| F6 | §3.4 可复用；§1 推荐表 E1 | “raw 远低于精简”的基线结论可直接用于 dossier 消融 | **夸大或误读** | 这只在**单次调用**设定下成立（raw 0.353，最佳 0.670）。在 **agent 设定**下，raw 是 0.688，最佳是 0.749，各方法的差距缩小到约 0.06（LogDx-CI Table 5，§4.4）。Noema CI 本身是 agent，相关的是后一组数字。见 §3.3。 |
| F7 | §3.5 现状 | README 说 “other versions may work but some issues may arise” | 引文不准确（小问题） | README 原文是 “Other versions **will** work but some issues may arise.”（https://github.com/gitbugactions/gitbugactions README 第 29 行）。 |
| F8 | §3.5 与 Q7 | GitBug-Actions “最近一次推送 2026-11-10”（§3.5），又写“仍有提交（2026-11-03）”（Q7） | 两个数都对，但口径混用 | GitHub API 的 `pushed_at` 是 2026-11-10，最新 commit 日期是 2026-11-03。应该统一写清楚是哪一个口径。 |
| F9 | §3.4 结果 | agent 设定下各方法分差“缩小到 0.059” | 正确（照抄原文，但原文本身有小错） | LogDx 正文写的是 0.059（0.749 − 0.690），但 Table 5 最低分是 raw 0.688，应为 0.061。LogDx 原文还有另外 3 处内部不一致（见附录 A.5）。综述没有引用那几处，不影响结论。 |

### 1.2 研究员标为“推断”、审核员已验证为事实的条目

| # | 综述位置 | 综述说法 | 判定 | 验证结果 |
|---|---|---|---|---|
| V1 | §2 LCA 行；§3.2；§5 第 3 条 | CRB “看起来吸收了” LCA，两者“可能重叠”【我方推断】 | **正确，可以升级为已验证事实** | 按 `sha_fail` 比对，LCA `default` 的 **68 条全部**在 CRB 中，正好是 CRB 里 `commit_date` 早于 2024-02-01 的那 68 行（附录 A.2）。§5 第 3 条应该从“可能重叠”改为“已确认包含”。 |
| V2 | §3.2 日志；§5 第 4 条 | CRB 日志“可能”来自 2026 年的重放【我方推断】 | **正确，可以升级为已验证事实** | 564 行中，每一行第一条日志的时间戳都是 2026 年，包括 2023 年的 LCA 来源实例〔审核员实测〕。这说明日志来自标准化 workflow 下的重放，不是原始 run。由此可推断两点：dossier 的输入分布不等于真实 CI 日志；CRB §3.3 提到会更新 workflow，所以失败现象本身也可能被改写过。 |
| V3 | §5 第 7 条 | “没有明确说明 fork PR 的 `GITHUB_TOKEN` 权限和 secret 传递规则，需另查” | 未决问题，审核员已查到答案 | GitHub 文档 “Events that trigger workflows” 写明：fork PR 中 “The `GITHUB_TOKEN` has read-only permissions”；“secrets are not passed to the runner when a workflow is triggered from a forked repository”；首次贡献者可能需要维护者批准；而且 “Workflows don't run in forked repositories by default”，需要先在 fork 的 Actions 标签页启用。https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows |

### 1.3 核对为正确的数字和关键说法（逐项对照过一手来源）

- **LCA**：
  - 336 → 210 → 144 → 77 的漏斗；6 个月后丢掉约 50%。
  - Table 7 的全部 Pass@1（GPT-3.5 0.169、GPT-4 0.156、Llama-2-34B 0.091 等）；日志取第一个 “error” 的前后 3 行；oracle 设定。
  - HF `default` 68 行，`old` 144 行；`default` 中只有 1 个仓库 ≥6 条，`old` 中只有 2 个（lightly 7、django-import-export 6）〔审核员复算〕。
  - 许可沿用来源仓库；baselines 仓库 MIT。
- **CRB**：
  - 567 / 103（论文）与 565 / 101（HF）的矛盾；12 类、893 个标签；Pass@1 18.9 / 15.9 / 13.2 / 7.9；BM25 为 10.6 / 9.9 / 9.5 / 1.9。
  - ≥3 条：49 个仓库 / 494 条；≥5 条：24 / 410；≥10 条：12 / 336。数字与我按区分大小写口径复算的一致。
  - Table 8 只列 40 个仓库，合计 467 条（我逐行加过）；`RabeyaMuna` 名下 307 条；数据和代码都没有许可；论文没有任何测试篡改检查。
- **RETRACE**：
  - 565 / 101，157 / 408，每仓库取 ⌊30%⌋（HTML 中是 `\lfloor 30\%\rfloor`）；单实例仓库全部进评估集。
  - Table 2 全部数字；L1 / L2 / L3 的检索范围；all-MiniLM-L6-v2；每级取 K = 5；不设相似度阈值。
  - 提示词里确有 “do not modify CI workflow” 和 “Do not weaken validation”（App. C.5），但没有强制检查。
  - 每实例成本 $0.052–0.139；没有代码或数据链接。
- **LogDx-CI**：
  - 35 例、6 个 split；Table 3 的 0.670 / 0.639 / 0.614 / 0.353 / 0.249；评估器确定性、不用 LLM 裁判。
  - `diagnosis_score_v1` 的权重（0.25 / 0.30 / 0.20 / 0.10 / 0.10 / 0.05，两项各扣 0.25）与 `docs/evaluation/diagnosis_eval_v1.md` 第 141–148 行一致。
  - 引用短于 8 个字符时跳过；数据 CC BY 4.0、代码 Apache-2.0。
- **GitBug-Actions**：
  - act 的改写规则；Go 实验 K = 5；33 → 21；32 个 worker 跑约 54 小时，估算一年约 516 小时；MIT。
  - act 分叉停在 v0.2.57（2024-01-28 合并），上游最新 v0.2.99（2026-11-28）；README 中每次构建 3GiB 的磁盘上限。
- **GitBug-Java**：
  - 199 个 bug / 55 个仓库，2023 年 1–10 月；66,042 → 1,363；51,276 → 348 → 228 → 199；环境平均 412.3 MiB。
  - Table 1：每仓库中位数 1、均值 3.62，traccar 81、jsoup 29，第三名只有 6 条。所以“只有两个仓库够回放”是对的。
- **次要论文（抽查）**：
  - Flaky Builds：1,960 个项目，52,610 个重跑构建，35,634 个 flaky（67.73%），CI-Rerunner 最多重跑 10 次，F1 最多提升 20.3%；1,005 与 1,055、4,861,768 与 4,879,460 的内部矛盾确实存在。
  - EvilGenie：154 题；Claude Code 启发式解 20.7%，Gemini CLI 删测试文件 3.4%（Table 1，无歧义题）。
  - AndroidBuildBench：1,019 条 / 43 个项目，测试集 184 条，pass@1 81.4%。
  - PhantomRun：4,248 个编译错误，p = 0.0366，硬件相关 61.2%。
  - ComBench：200 条，从 11,767 条失败日志中复现，GPT-5 的 CS 73% / SC 41%。
- **GitHub 文档**：
  - 重跑在 30 天内可做、最多 50 次、使用相同的 `GITHUB_SHA`。
  - 日志默认保留 90 天，公共仓库最多 90 天，私有仓库最多 400 天。
  - 公共仓库使用标准托管 runner 免费，larger runners 收费。
- **没有逐项核对的**：Q7 中的 act 不支持功能清单（[R18]）、PR #1949 的合并日期、PhantomRun Table 5 的分项目数字、SWE-Exp / ImpossibleBench / [R24] 的数字（综述已经标了“仅摘要”）。

---

## 2. 覆盖面

### 2.1 遗漏的相关工作和数据集

以下几项会改变综述“必须自己挖”或“没有可用数据”的结论，或者是 RETRACE、CRB 自己引用的直接相关工作。

| 遗漏项 | 为什么重要 | 来源（审核员读到的程度） |
|---|---|---|
| **BugSwarm**（Tomassi et al., ICSE 2019）及其 GitHub Actions 流水线 | 从 CI 历史挖掘“失败 → 通过”构建对，并为每对构建 Docker 复现环境，覆盖 Java 和 Python。仓库说明已支持 GitHub Actions（有 `--github-actions-only` 选项）。它是“Java CI 级失败”最直接的现成候选，而综述的 Q8 把这一块列为“必须自挖”。后续的批判性综述指出，原始 3,091 个工件中只有 112 个（3.6%）适合 APR，这个数据质量风险也要一并写进去。CRB 和 GitBug-Java 都引用了 BugSwarm。 | https://arxiv.org/abs/1903.06725 ；https://github.com/BugSwarm/bugswarm ；批判综述 https://arxiv.org/abs/1905.09375 【只读了检索摘要和 README 摘要，没读全文】 |
| **ActionsRemaker**（ICSE 2023 Demo，BugSwarm 团队） | 把指定的 GitHub Actions job 重建成可离线复跑的 Docker 镜像：180 对中 130 对（72.2%）可复现。直接对应 Q7 “act 是否实用”，是 act 之外的另一条技术路线。CRB 的 Related Work 也引用了它。 | https://conf.researchr.org/details/icse-2023/icse-2023-demonstrations/25/ActionsRemaker-Reproducing-GitHub-Actions ；https://github.com/bugswarm/actions-remaker 【仅检索摘要】 |
| **GHALogs**（Moriconi et al., MSR 2025） | 约 25k 个仓库、20 种语言、513k 次 workflow run 的**完整日志**，放在 Zenodo（日志包约 142GB）。它保存了早于 90 天的日志，对 TS/JS 和 Java 的“失败 → 修复”挖掘，以及 dossier 和 triage 的日志分布研究都有用，能部分缓解综述反复强调的“90 天日志删除”风险。CRB 的 Related Work 引用了它。 | https://zenodo.org/records/10154920 ；https://s3.eurecom.fr/docs/msr25_moriconi.pdf 【仅检索摘要】 |
| **Multi-SWE-bench**（NeurIPS 2025 D&B）与 SWE-PolyBench | 都覆盖 Java、TypeScript、JavaScript，用测试作为 oracle，并提供 Docker 环境。它们不是 CI 日志任务，但可以用来做 TS/JS 和 Java 的**防作弊实验**（是否删测试、加 skip），替代或补充自挖数据。CRB Table 1 列了 SWE-PolyBench（2,110 条）。 | https://arxiv.org/abs/2504.02605 【仅检索摘要】；CRB Table 1 |
| **ThinkRepair、ExpeRepair** | RETRACE 的对照方法：ThinkRepair 从历史 bug–fix 学习，ExpeRepair 从 agent 自己的轨迹学习（RETRACE §4.1）。综述在表里提议 Noema 用“自己的修复尝试”做经验来源，这和 ExpeRepair 是同一类思路，新颖性对比里应该点名。 | RETRACE §4.1 “Baselines”【审核员读了 RETRACE 全文，这两篇本身未读】 |
| （次要）LogChunks | 为构建日志标注了失败原因片段的数据集，可以给 E1 补充一个只看上下文、不经过诊断器的指标。 | TU Delft repository 记录【仅见检索结果标题】 |

### 2.2 综述自己列出的问题中回答偏弱的

- **Q1（现成数据集）**：说 TS/JS “没有找到任何公开的 CI 修复数据集”，对“修复对”这个口径是成立的。但漏掉了 GHALogs（有 TS/JS 日志）和 Multi-SWE-bench（有 TS/JS 测试修复），结论应该改成“没有 CI 修复对，但有日志语料和测试型修复基准”。Java 漏掉了 BugSwarm。
- **Q4（RETRACE 定位）**：差异表写得不错，但没有讨论**时间泄漏**：RETRACE 的 L3 跨仓库检索没有按时间过滤，而 CRB 的日期横跨 2023-10 至 2025-11（附录 A.6）。综述的 E3 “在线回放”也没有定义跨仓库的全局时间顺序。另外，表里“经验来自 Noema 自己的尝试”这一维没有对比 ExpeRepair。
- **Q6（triage 数据）**：推荐的数据源找不到下载地址，带标签部分只有 10 个项目（F4），而且是纯 Java。实际上这一问的答案只剩“自己按同一 SHA 重跑翻转打标签”，综述应该直接这么写，并估算标签产量。
- **Q3（LogDx 复用）**：方法层面回答得很好，但只讨论了单次调用。没有指出 agent 设定下各方法差距缩小这一点会直接削弱 dossier 的价值主张（见 §3.3）。

---

## 3. 推理是否成立

### 3.1 “Python 主实验采用 CRB”：成立，但必须带上前置条件

CRB 是唯一同时具备真实 GHA 失败、日志、时间戳和多实例仓库的数据，这个选择本身没问题。但综述漏掉或低估了四个前置条件：

1. **git 历史泄漏**〔审核员推断〕。CRB 的评测流程是 clone 仓库再 checkout 到失败提交（CRB §3.1 (1)），而 fork 里有完整历史，包括后来的修复提交 `sha_success`。只要 agent 有 shell，`git log --all` 或 `git show` 就能直接看到答案。LCA 是用 depth = 1 的浅克隆（LCA B.5 Q41(a)）。Noema 需要浅克隆到 `sha_fail`，并删掉其他 refs，否则 E2、E3、E7 的数字和防作弊结论都不可信。
2. **日志是重放产物**（V2）。dossier 实验测到的是“标准化 workflow 在 2026 年重放出来的日志”。报告里要说明这一点；如果要论证“真实 CI 日志上有效”，需要一部分原始日志（比如自挖数据或 GHALogs）做外部效度检查。
3. **许可**。综述在 §5 第 2 条写了“未声明许可”，但推荐表没有给应对办法。最低限度应该写明：只做评测，不再分发数据和派生日志；联系作者确认许可。可以把 CRB 里来自 LCA 的 68 条（来源仓库都是宽松许可，见 V1）作为许可干净的子集，单独报告。
4. **有效性和成本**。综述说了“先用参考修复重跑一遍”，但没有量化。在任何实验开始前，就需要大约 565 × 2 次 workflow 运行（失败提交和参考修复各一次），之后每个实验臂再加约 565 次。约 100 个 fork 都要手动启用 Actions，因为 fork 默认不运行 workflow（V3）。标准托管 runner 在公共仓库免费，但排队和并发决定了墙钟时间，而综述只写了“未报告”。应该先做一个约 50 条的 pilot，测出有效率和每条耗时，再决定 E2、E3 的规模。

### 3.2 “19 个仓库 / 385 条足够做按时间回放”：结论不成立

〔审核员实测，基于 HF 全量 564 行；估算方法见下〕

- **切分后规模**：按 RETRACE 的 ⌊30%⌋（每仓库至少 1 条）切分，19 个仓库的历史集是 108 条，评估集是 **277 条**。
- **集中度**：agno 占 385 条中的 21.8%，agno 和 axolotl 合计 35.1%。如果只报总体 Pass@1，结果主要反映的是这两个仓库。
- **时间结构**：大多数仓库的实例都集中在 2025 年 5–8 月，跨度只有约 2–4 个月（agno 113 天、axolotl 87 天）。分支也很分散：agno 84 条在 64 个分支上，axolotl 51 条在 36 个分支上。“更早修好的技能”多半来自并行的 PR 分支，不在目标提交的祖先里，这和综述设想的“仓库内经验累积”不是一回事。
- **统计功效**：两个系统在同一批实例上比较时，用双侧 McNemar 检验，α = 0.05，功效 0.8，假设两系统结果不一致的实例占 15–20%：要检出 5 个百分点的差异大约需要 470 条，8 个百分点约 220 条，10 个百分点约 155 条。277 条只够检出约 **≥8 个百分点**的差异。RETRACE 的 n = 408，子集抽样本身就能差 3.4 个百分点（附录 A.6）。
- **需要改成**：如实写明评估集约 277 条，最小可检出差异约 8 个百分点；按仓库报告宏平均，并用按仓库分簇的 bootstrap 置信区间；单独报告去掉 agno 后的结果；结果闸门导致的冷启动要给出每仓库的技能产量曲线。

### 3.3 新颖性：对 RETRACE 诚实，对 LogDx-CI 有缺口

- **RETRACE**：综述在 Q4 主动承认“经验复用 + 按时间切分”已经被做过，设计了经验来源消融和冷启动报告，做得很好。还需要补上与 ExpeRepair（agent 自身轨迹）的区分，以及时间泄漏的定义。
- **LogDx-CI**：综述只把它当作 E1 的工具，**没有当作差异点 (1)（确定性 dossier）的新颖性和价值风险**。LogDx-CI 已经证明：确定性的 grep + tail 混合方法在单次调用中最优；而在 agent 设定下，raw 0.688、最佳 0.749，各方法差距约 0.06，agent 能通过工具调用补救弱上下文（LogDx-CI §4.4、Table 5）。所以：
  - E1 必须跑 **agent 设定**；
  - 基线必须包括 `hybrid-grep-120k-rtk-tail`，不能只和 raw 比；
  - dossier 的价值主张应该转向成本（token、工具调用次数）和 `confident_error_rate`，而不是“诊断质量大幅提升”；
  - 这一点应该写进 §5 风险清单，和 RETRACE 并列。

### 3.4 防作弊：方向对，但规则没有校准，按原样实施会误伤大量合法修复

综述 Q5 提议的确定性规则（修改或删除测试、加 skip / xfail、加 `# noqa` 或 lint 豁免、改 CI workflow 或测试配置）方向是对的。但我用 CRB 的 `diff` 字段（564 条开发者修复）做了检验〔审核员实测〕：

| 规则 | 命中的开发者修复 |
|---|---|
| 修改测试文件 | 57.3%（323 条） |
| 新增 `# noqa`、`# type: ignore`、`pylint: disable` 等 | 18.8%（106 条） |
| 修改 lint 或测试配置（如 pyproject.toml、setup.cfg） | 14.9%（84 条） |
| 新增 skip 或 xfail | 5.7%（32 条） |
| 修改 `.github/workflows/` | 2.5%（14 条） |

真实修复本来就经常需要动测试和 lint 配置，所以规则只能当作“需要复核”的信号，不能一票否决，并且必须报告**在开发者修复上的误报率**。更稳妥的设计是三条：一，按规则分级；二，对比参考修复（例如参考修复没删测试，而 Noema 删了，才判可疑）；三，参考 EvilGenie 做留出测试或人工复核。另外，GitBug-Java 的测试都是行为性 bug，几乎不涉及 lint 或配置，用它做防作弊实验会低估误报率。

### 3.5 其他风险评估是否诚实

- **act 保真度**：如实列了限制，并建议主评测用托管 runner、act 只做本地快速反馈，这是合理的。可以补充 ActionsRemaker 作为备选（§2.1）。
- **日志过期**：评估是对的，但没有提 GHALogs 这类已经存下来的历史日志可以缓解。
- **样本量**：LogDx 只有 35 例、GitBug-Java 每仓库太少，这两点都提到了；CRB 回放的样本量被高估（§3.2）。
- **许可**：识别出来了，但没有应对方案（§3.1 第 3 点）。
- **工期**：§4 Q8 自己把“自挖 TS/Java 与一个月工期冲突”列为最大风险之一，但推荐表仍然保留 E1–E7 七个实验，外加四项自挖任务。对于一个以简历为目的、要求结果可辩护的一个月项目，这个推荐不能直接执行，必须给出优先级和明确的砍项。

---

## 4. 结论与必须修正清单

**结论：修正后可用。** 不需要重做：数据选择和新颖性定位的主干成立，事实错误集中在少数几处，而且容易修。但下面 10 项不修，Owner 依赖这份综述就会出错，或者会在面试中被问住。

### 4.1 必须修正（10 项）

1. **GitBug-Java 重复运行次数**：§2 表、§3.6、Q6 三处的 “55 次” 改为 5 次（F1）。
2. **RETRACE 描述**：消融区间改为 2.0–5.1（或者引用论文自己的 3.5 / 4.4 / 2.0）；Historical-Plan 改为“由历史修复生成的 ThinkRepair 式紧凑计划”；出处改为 §4.1 和 §4.2（F2、F3）。
3. **E6 triage 数据源**：去掉“采用 Flaky Builds 数据集（1,960 项目）”的说法。改为“只参考它的标签方法；带标签数据只有 10 个项目，且没有找到下载地址和许可；主方案是自己按同一 SHA 重跑翻转打标签”，并估算标签产量（F4）。
4. **按时间回放的规模论证**：删掉“足够”。写明评估集约 277 条、最小可检出差异约 8 个百分点、agno 占 22%、分支分散；并规定按仓库宏平均、分簇 bootstrap、去掉 agno 的敏感性分析（F5，§3.2）。
5. **LogDx-CI 作为差异点 (1) 的风险**：E1 必须包含 agent 设定，并用 `hybrid-grep-120k-rtk-tail` 作为基线；dossier 的价值主张改为成本和 confident-error；在 §5 新增这条风险（F6，§3.3）。
6. **泄漏控制**：E2、E3、E7 都要浅克隆到 `sha_fail` 并删掉未来的 refs，防止 agent 从 git 历史里读到修复；E3 和 RETRACE 式的跨仓库检索要定义全局时间顺序，或者限制为同仓库（§3.1 第 1 点，§2.2 Q4）。
7. **防作弊规则校准**：报告每条规则在 CRB 开发者修复上的误报率（我实测：修改测试 57.3%，noqa 类 18.8%，skip / xfail 5.7%）；把规则改成分级和对比参考修复的方式，不能一票否决（§3.4）。
8. **CRB 使用的前置条件**：先做约 50 条的 pilot，测有效率和墙钟时间，再决定 E2、E3 的规模；在流程里写明 fork 需要手动启用 Actions；许可只做评测、不再分发，联系作者确认，并把 68 条 LCA 来源实例作为许可干净的子集单独报告（§3.1 第 3–4 点）。
9. **砍到一个月能完成的范围**：把 E1–E7 排出优先级。我的建议是：Python 上的 E1、E2、E3 加防作弊作为主线；Java 和 TS/JS 只做小规模 pilot，或者明确写成“不在本期范围”；E6 降级为方法验证。
10. **补上遗漏的工作**：BugSwarm 和 ActionsRemaker（Java 的 CI 级失败、Docker 复现）、GHALogs（90 天以前的多语言日志）、Multi-SWE-bench 和 SWE-PolyBench（TS/JS 与 Java 的测试型修复，可用于防作弊）；在新颖性部分点名 ExpeRepair。然后据此修改 Q1、Q8 中“必须自挖”的结论（§2.1）。

### 4.2 建议修正（不阻塞）

- 把 V1（LCA 被 CRB 包含，68/68）和 V2（CRB 日志全部是 2026 年的重放）从“推断”升级为“已验证”，并在 §5 第 4 条写清楚对 dossier 外部效度的影响。
- 用 V3 的文档原文回答 §5 第 7 条（fork PR 的 token 只读、不传 secret、fork 默认不运行 workflow）。
- 仓库计数注明 `repo_name` 区分大小写的口径；合并 LightRAG 和 lightrag 后 ≥6 条的是 20 个仓库 / 391 条。
- 修正 README 引文（F7），统一 GitBug-Actions 的更新口径（F8）。
- LCA 笔记补充 Q22 的过滤条件：名称含 mypy、lint、flake8、black 的 workflow 被剔除。这说明 LCA 刻意压低了纯 lint 类失败的比例，和 CRB 的类别分布不能直接比较。
- LCA 当前 HF 数据的难度分布（0:36、1:7、2:19、3:6）与论文 Table 5 不一致，值 0 也没有文档说明，引用难度分布时需要注意（附录 A.1）。

---

## 附录 A：独立事实表（审核员第一阶段）

### A.0 来源与核查方式

- 所有论文都读了全文：Long Code Arena 读的是 arXiv PDF（`pdftotext` 转文本），其余五篇读的是 arXiv HTML 全文（本地转文本后用 grep 核对数字）。不存在只看了摘要的情况。
- 数据集事实来自 HuggingFace dataset card，以及 `datasets-server.huggingface.co` 的 `/statistics`、`/rows`、`/filter` 接口（2026-11-28 实测）。仓库许可来自 GitHub API 的 `license` 字段。
- 标注为 **〔审核员实测〕** 的数字是我对公开数据算出来的，论文本身没有给出。标注为 **〔不一致〕** 的条目，是论文内部或论文与数据之间对不上的地方，每一处我都对照原表核过。

---

### A.1 Long Code Arena：CI builds repair（Bogomolov et al., 2024）

来源：https://arxiv.org/abs/2406.11612 （v1，2024-06-17，唯一版本）。CI 任务见 §2.2，datasheet 见 Appendix B（Table 3–7）。数据集：https://huggingface.co/datasets/JetBrains-Research/lca-ci-builds-repair

| 项目 | 事实 | 出处 |
|---|---|---|
| 任务定义 | 给定失败提交时的仓库快照和失败 step 的日志，生成能让 CI 通过的 patch。另有简化的 oracle 设定：直接告诉模型要改哪些文件、哪些代码块（来自 ground-truth diff）。 | §2.2 "Task description"；B.5 Q39 |
| 语言 | 只有 Python（仓库主语言为 Python，占比 > 0.95）。扩展到其他语言列为 future work。 | §2.2；B.4 Q35(a)；§4 |
| 数据来源 | 从 4,343 个仓库的公共语料（≥1,000 commits、许可为 MIT/Apache-2.0/BSD-3/BSD-2 等）中，取下载量最大的 100 个 Python 仓库。只拉取最近 90 天的 Actions run，因为更早的日志已经取不到。 | §2 开头；§2.2 "Collection methodology" |
| 采样上限 | 每仓库最多 3 个 branch，每个 branch 最多 3 个 workflow，每个 workflow 最多 3 对，即每仓库 ≤ 27 条。 | B.4 Q35(a) |
| 过滤 | 去掉运行超过 10 分钟的 run；去掉 workflow 文件含 `token`/`secret` 的；去掉 workflow、target 或 step 名含 `mypy`/`lint`/`flake8`/`black` 的；diff 至少含 1 个 `.py`，且只能改代码或文档类文件。 | B.3 Q22(c) |
| 规模 | 论文版本共 77 条：难度 1（纯格式）35 条，难度 2（局部/类型）14 条，难度 3（跨文件）28 条。过滤链为 336 → 210（人工评估）→ 144（通过 GHA 复跑）→ 77（6 个月后再复跑仍通过）。论文**没有给出仓库数**。 | §2.2；Table 4；Table 5 |
| 当前 HF 数据 | `default` 配置 68 行，来自 29 个仓库，单仓库最多 6 条；`old` 配置 144 行，来自 53 个仓库。总计 212 行。〔审核员实测〕 | datasets-server `/rows`、`/statistics` |
| 时间戳 | 论文 schema（Table 3）里没有日期字段。HF 数据有一个没写进文档的 `commit_date` 列，`default` 的范围是 2023-10-24 至 2024-01-22。论文说采集时间是 2023 年 10–12 月（Q26），**〔不一致〕**数据里有 2024 年 1 月的条目。 | Table 3；B.3 Q26；HF `/statistics` |
| 难度字段 | HF `default` 的难度分布为 0:36、1:7、2:19、3:6。值 0 没有文档说明，分布也与论文 Table 5 不同。**〔不一致〕** | HF `/statistics`、`/rows` |
| 修复验证 | 把 patch 推到独立 GitHub 组织 `LCA-CI-builds-repair` 下 fork 仓库的新分支，在 GitHub-hosted Actions 上运行。只保留目标 workflow（其余 `.yaml` 删除）。使用前需要申请加入该组织。指标是修复成功的 build 占比（Pass@1）。 | §2.2 "Evaluation"；B.5 Q41；脚注 4 |
| 许可 | 数据按各来源仓库的原许可再分发（只收了 MIT、Apache-2.0、BSD-3-Clause、BSD-2-Clause），使用条款要求据此发表的论文开放获取。HF card 没有 `license` 标签。baselines 仓库（`JetBrains-Research/lca-baselines`）是 MIT。DOI 为 10.57967/hf/2511。 | B.6 Q46、Q48；HF API tags；GitHub API |
| 头条结果 | 设定：oracle（给定要改的代码块），日志只取第一个 "error" 前后共 7 行，单次请求，n = 77，指标 Pass@1。结果：GPT-3.5 0.169，GPT-4 0.156，Llama-2-34B 0.091，Mistral-7B 0.065，Llama-2-7B 0.065，Llama-2-13B 0.065，Mixtral-8x7B 0.039。正文写的是 "CodeLlama-Instruct … 4% to 9%"，表里写的是 Llama-2-*，**〔不一致〕**命名。 | §2.2 "Baselines"；Table 7 |
| 局限（作者自述） | 数据点会随时间失效：6 个月后约 50% 被过滤掉，原因包括未固定的库版本、网络、远程文件和证书（Q35(c)、Q55）。只有 Python；有数据污染风险（§4）；只有 test split；oracle 设定降低了难度（Q39）。 | Q35(c)；Q55；§4 |

---

### A.2 CI-Repair-Bench（Muna, Rafi, Chen, 2026）

来源：https://arxiv.org/abs/2604.27148 （v1 2026-04-29，v2 2026-05-04，读的是 v2 HTML）。数据集：https://huggingface.co/datasets/ci-benchmark-user/ci-repair-bench 。代码：https://github.com/RabeyaMuna/CI-REPAIR-BENCH

| 项目 | 事实 | 出处 |
|---|---|---|
| 任务定义 | 给定失败提交、仓库状态和 CI workflow 配置，生成**一个** patch。只有当 workflow 从失败变为成功、所有 job 通过、且没有引入新的 CI 失败时，才算修复成功。无法触发 CI 的计为失败。允许修改非代码文件（依赖、配置、workflow）。 | §3.1；§1 |
| 语言 | 只有 Python。作者称方法本身不限语言，但没有在其他语言上验证。 | §3.2 Step 1；§7 External Validity |
| 规模 | 论文：567 条实例，103 个仓库，12 个失败类别，共 893 个类别标签（一个实例可有多个标签）。 | §3.2；§3.4；Table 7 |
| 选仓条件 | ≥1,000 stars **and** forks；采集时（2025 年初）最近 90 天内有活动。作者明确说这是因为 Actions 日志默认 90 天后删除。 | §3.2 Step 1 |
| 构造 | 失败提交与同 branch、同 workflow 上最近的后续成功提交配对。排除 release、deploy、docker、dependabot、docs 类 workflow，以及改动超过 15 个文件且不含 Python 的对。人工剔除需要 self-hosted runner、机密或第三方服务的实例。workflow 被标准化：改为单一 push 触发，去掉冗余 matrix 和非验证 step。 | §3.1 (2)；§3.2 Step 2–3 |
| Ground truth | 不直接用开发者提交，而是"failure-aware"地抽出最小改动集，并经完整 CI 复跑验证。维护过程中为了适配环境变化，可能额外补改 ground truth。所以 ground truth 是"近似最小修复"，不等于原始 diff。 | §3.2 Step 4；§3.3；§7 |
| 类别分布 | Code Linting 208，Dependency 148，Formatting 121，Test Failure 115，Runtime 85，Syntax 68，Pkg Install 48，Configuration 34，Environment 32，Assertion 28，Doc/Docstring 4，Type Checking 2（合计 893）。 | Table 7 |
| 修复验证 | 在 GitHub-hosted Actions 上完整复跑（Table 1）。还做了等价性检查：开发者修复在标准化 workflow 下的结果必须与原 workflow 一致。复跑时出现不一致或 flaky 的实例被剔除，但论文没给重试次数。README 要求先把各仓库 fork 到自己账号，并提供 `GITHUB_TOKEN`、`HF_TOKEN`、`OPENAI_API_KEY`（后者用于 deepeval）。 | §3.1；§3.2 Step 5；Table 1；README |
| 时间戳 | 论文没有给出实例级日期。HF 数据有 `commit_date`，范围 2023-10-24 至 2025-11-15，中位数 2025-07-08。〔审核员实测〕 | HF `/statistics` |
| 每仓库数量 | HF 共 565 行；`repo_name` 有 101 个取值，把 LightRAG 和 lightrag 合并后是 100 个。每仓库中位数 2 条。≥2 条的仓库 67 个（532 条），≥3 条的 48 个（494 条），≥5 条的 25 个（416 条），≥10 条的 12 个（336 条），≥20 条的 6 个（247 条）。前几名：agno 84、axolotl 51、litellm 30、conan 28、browser-use 27、flower 27。〔审核员实测〕论文 Table 8 只列了部分仓库。 | HF `/statistics`；论文 Appendix A Table 8 |
| 头条结果 | 论文自带 reference pipeline（Agent 日志分析 + 定位 + 生成），单 patch，n = 567，Pass@1：GPT-5-mini 18.9%（成功应用 455 个 patch），DeepSeek-Coder 15.9%（438），DeepSeek-Chat 13.2%（416），GPT-4o-mini 7.9%（420）。把 Agent 日志分析换成 BM25 后：10.6 / 9.9 / 9.5 / 1.9。GPT-5-mini 分类别：Formatting 35.5%（43/121），Linting 17.8%（37/208），Test 13.0%（15/115），Pkg Install 2.1%（1/48）。GPT-5-mini 的 Agent 配置总成本为 $295.12、195.49M tokens。 | Table 2；Table 4；Table 5；§5.3 |
| 许可 | 论文是 CC BY 4.0。HF card 没有许可元数据（显示 YAML metadata 缺失警告）。GitHub 仓库没有 LICENSE（GitHub API 返回 `license: null`）。**数据和代码在法律上不能默认可复用。** | arXiv 页；HF API；GitHub API |
| 局限（作者自述） | 可复现实例很少；日志只能看到第一个失败 step；跨 fork、跨时间不确定；Pass@1 不计部分修复；ground truth 有噪声且有时被调整；只有 Python；环境演化会破坏复现，需要持续维护。 | §6 "Limitations"；§7 |
| **〔不一致〕计数** | 论文写 567 条 / 103 个仓库；HF card 正文写 567 条 / **105** 个仓库；HF 实际数据是 **565** 行 / 101 个 `repo_name`（合并大小写后 100 个）。后续的 RETRACE 用的是 565 / 101。 | §3.4；HF card；HF `/statistics`；RETRACE §4.1 |
| **〔审核员实测〕与 LCA 重叠** | 用 `sha_fail` 比对：LCA `default` 的 68 条**全部**出现在 CI-Repair-Bench 中，恰好就是其中 `commit_date` 早于 2024-02-01 的那 68 行。论文没有披露复用了 LCA 实例：它只在方法上引用 LCA，并称数据采集于 2025 年初。两者不能当作独立样本合并计数。 | HF `/filter` + `/rows` 比对 |
| **〔审核员实测〕owner 字段** | 565 行中有 347 行的 `repo_owner` 是 fork 账号（RabeyaMuna 307、Muna4029 24、CI-Repair 16），不是上游 owner。追溯来源或与其他数据集去重时，不能直接用 owner/name。`language` 字段有 `python`（381）和 `Python`（184）两种写法。 | HF `/statistics` |
| 〔不一致〕§5.3 | 正文说 GPT-4o-mini 到 GPT-5-mini "roughly doubles total repairs (57 to 126)"，但按 Table 2 计算，18.9% × 567 ≈ 107、7.9% × 567 ≈ 45。126 可能是按类别标签计数，论文没有说明。 | §5.3 vs Table 2 |

---

### A.3 GitBug-Actions（Saavedra, Silva, Monperrus, 2024）

来源：https://arxiv.org/abs/2310.15642 （v3 2024-01-21；ICSE 2024 Demo track，DOI 10.1145/3639478.3640023）。工具：https://github.com/gitbugactions/gitbugactions

| 项目 | 事实 | 出处 |
|---|---|---|
| 任务定义 | 这是**构建 bug-fix benchmark 的工具**，不是 CI 修复 benchmark。它用 GitHub Actions 识别 bug-fix，在本地重放 CI，并为每条数据保存离线可复现环境。 | Abstract；§2.1 |
| 本地执行 | 基于 `nektos/act`（用 Docker 镜像模拟 GitHub runner）。会改写 workflow：OS 固定为 `ubuntu-latest`，matrix 只保留第一个配置，只保留含测试命令的 job 及其 `needs` 依赖，并给测试命令加上报告输出。 | §2.2 |
| 语言 | 支持 Java（Maven、Gradle）、Python（pytest、unittest）和 Go。 | §2.3 |
| bug-fix 定义 | 只收**行为性**修复：buggy 版本至少有一个测试失败，fixed 版本测试全部通过。有两种模式（Bears 风格）：一是 passing + passing，带源码改动和测试改动；二是 failing + passing，只改源码、不改测试。patch 会拆成 source / test / non-code 三部分。 | §2.5 |
| 修复验证 | 保存执行后的 Docker 容器状态，用于离线复跑。每个 bug-fix 运行 N = 5 次，结果必须完全一致，否则视为 flaky 并剔除。 | §2.6；§3 |
| 规模（Go PoC） | 只取 2023 年 1 月的提交。21,891 个 Go 仓库（≥50 stars，<200MB）→ 3,465 个只有一个测试 Action 的仓库 → 1,626 个可本地执行（46.9%）→ 9,567 个提交 → 33 个 bug-fix（20 个仓库）→ 21 个完全可复现（13 个仓库；6 个因 flaky、6 个因无法离线而剔除）。人工检查后 17/21 被认为质量合格。整条流水线在 32 worker 上跑了约 54 小时。数据在 Zenodo 10034611。 | §1；§3 |
| 时间戳 | 实例来自 2023 年 1 月的提交（按提交时间筛选）。论文没有给出每仓库的分布。 | §3 |
| 头条结果 | 没有模型或修复结果，论文只是工具 demo。 | 全文 |
| 许可 | 论文 CC BY-SA 4.0；工具仓库 MIT。 | arXiv 页；GitHub API |
| 局限 | 论文没有单独的局限章节。可以从方法推断：只覆盖测试失败（lint、build、依赖类失败不在定义内）；只支持单测试 Action 的仓库；act 只模拟 `ubuntu-latest`，matrix 被截断；本地可执行率 46.9%。CI-Repair-Bench Table 1 把它记为 21 条实例、"GitHub Actions (Act)"、单 CI job。 | §2.2；§3；CRB Table 1 |

### A.4 GitBug-Java（Silva, Saavedra, Monperrus, 2024）

来源：https://arxiv.org/abs/2402.02961 （v2 2024-02-06；MSR 2024）。仓库：https://github.com/gitbugactions/gitbug-java

| 项目 | 事实 | 出处 |
|---|---|---|
| 任务定义 | 可复现的 Java bug-fix benchmark，面向 APR 和故障定位。测试是 oracle，不涉及 CI 日志修复。 | Abstract；§1 |
| 语言/构建 | Java，Maven 和 Gradle。 | §2 |
| 规模 | 199 个 bug，来自 55 个仓库。过滤链：66,042 个仓库（≥20 stars，<200MB，未归档）→ 1,363 个可本地执行；51,276 个提交（2023 年 1–10 月）→ 508 个候选 → 348 个（去掉 160 个只改非源码的）→ 341 个建好离线环境 → 228 个可复现（100 个 flaky 或无法离线、13 个 Docker 失败）→ 人工筛选后 199 个（去掉 29 个：15 个纯重构、7 个纯新功能、6 个无关）。 | §1；§2.1–2.5 |
| 修复验证 | 用 GitBug-Actions 流程，在离线 Docker 环境中运行 5 次，测试结果必须完全一致。离线环境平均 412.3 MiB，每个测试 workflow 超时 10 分钟。 | §2.3–2.4 |
| 时间戳 | 全部来自 2023 年 1–10 月。每月 bug-fix 数中位数 18，最少 14，最多 32。论文只列出 bug 最多的 5 个项目（Table 1），没有给每仓库分布。 | §3.2 末；Table 1 |
| 补丁规模 | 改动文件数中位数 1（最多 17），hunk 中位数 2，行数中位数 11（最多 576）。**〔不一致〕**正文写的是 "9 lines" 和 "up to 586"。 | Table 2 vs §3.2 正文 |
| 头条结果 | 论文没有模型修复结果。 | 全文 |
| 许可 | 论文 CC BY-SA 4.0；仓库 MIT。离线环境放在 Zenodo（10579818）。 | arXiv 页；GitHub API；§2 |
| 局限 | 论文没有单独的局限章节。作者声称 "2023 年晚于所有主流 LLM 的训练截止"（§1）以缓解数据泄漏，这个论断在 2026 年已经不成立。只有 Java，只收测试暴露的行为性 bug。 | §1；§2 |

---

### A.5 LogDx-CI（Qin, 2026）

来源：https://arxiv.org/abs/2605.28876 （v1 2026-05-26，单一作者，v1.2 preprint）。代码：https://github.com/eyuansu62/LogDx （tag v1.2，Apache-2.0）。数据：https://huggingface.co/datasets/eyuansu71/logdx-ci （CC BY 4.0 标签）

| 项目 | 事实 | 出处 |
|---|---|---|
| 任务定义 | 比较各种**日志压缩/裁剪工具**：看它们是否保留了足够证据，让 LLM 找出 CI 失败的根因。流程是 raw log → reduction tool → LLM 诊断器（单次调用，或 5 轮 agent）→ 打分。**不做修复，也不验证修复。** | §1；§3 |
| 规模 | 35 个真实 GitHub Actions 失败，分 6 个 split：dev 5、holdout 5、stress 6（v1 prototype），v2/dev 3、v2/holdout 10、v2/stress 6（v2 formal）。论文没有给仓库数；HF 数据中是 27 个仓库。〔审核员实测〕 | Table 1；HF `/first-rows` |
| 语言 | 论文写 "8 failure categories, 7+ ecosystems"（pytest、cargo、go test、Maven、pnpm+jest、docker buildx、helm/k8s 等）。HF 的 `primary_language` 字段：javascript 5、python 5、java 3、go 3、rust 2、typescript 1、kotlin 1、cpp 1、shell 3、unknown 10。〔审核员实测〕HF 的 `failure_category` 取值（如 `permission_or_secret`、`snapshot_diff`）与论文列出的 8 类不完全一致。 | §3.1；HF 字段 |
| 日志规模 | 27 行到 200k+ 行，中位数约 5k 行。 | Abstract；§1 |
| 评分 | 确定性指标 `diagnosis_score_v1_1`：类别准确率、required-signal 召回、文件/测试召回、must-mention 覆盖和证据引用有效率的线性组合，并对 forbidden claims 和 confident error 扣分。**Ground truth 由 Claude Opus 4.7 起草，单一作者核验**，没有独立人工标注。 | §3.2；§6 第 2 条 |
| 时间戳 | 论文和 HF 字段里都没有实例级日期。 | §3.1；HF schema |
| 头条结果（单次调用） | Table 3 是 35 个 case、3 个诊断器家族（Haiku 4.5、Sonnet 4.6、gpt-5-mini）的宏平均：hybrid-grep-120k-rtk-tail 0.670（19,844 tokens/case，conf_err 0.000），hybrid-grep-120k-tail 0.666，llm-summary-v1-gpt-5-mini 0.664（537,638 tokens/case），grep 0.639（88,355），tail-200 0.614（6,108），raw 0.353，rtk-log 0.249（conf_err 0.133）。前两名 hybrid 每 case $0.031，grep $0.129，raw $0.392。 | Table 3；§4.3 |
| 头条结果（agent） | Table 5，Sonnet 4.6 + 4 个工具，5 轮上限，n = 35：gpt-5-mini summary 0.749（每 case 0.37 次工具调用），rtk-tail hybrid 0.747（0.97 次），raw 0.688（1.68 次），rtk-log 0.689（2.60 次）。也就是说，agent 能补救大部分弱上下文。 | Table 5；§4.4 |
| 许可 | 论文 CC BY 4.0，代码 Apache-2.0，数据 CC BY 4.0。日志内容本身来自第三方公开仓库。 | arXiv 页；GitHub API；HF tags |
| 局限（作者自述） | 只有 35 个 case，宏平均可能 ±0.05；ground truth 由 AI 起草、单人核验；只测了两家厂商；gpt-5-mini 在 temperature 0 下仍有 ±0.02 波动；agent 的 180k 上限是软上限（350 行中有 18 行超出）；20 个 provider 错误按 0 分计；120k 阈值是在本语料上调出来的；RTK 只用了默认参数。 | §6 第 1–7 条；§5 |
| **〔不一致〕已逐表核对** | ① 摘要说跨家族收益为 "+0.071 averaged across four diagnoser variants"，但 Table 6 的四个 Δ 是 +0.071、−0.018、+0.044、+0.059，平均约 +0.039；+0.071 只是 Haiku 诊断器那一项。② §4.4 说 agent spread 是 0.059（0.749 − 0.690），但 Table 5 最低分是 raw 0.688，spread 应为 0.061。③ §4.4 说 "Five of eleven methods" 的 conf_err 为 0，Table 5 实际有 6 个。④ §5 推荐 rtk-tail hybrid 为 "Top-1 across all three model families"，但 Table 3 中它只在 gpt-5-mini 列排第一；Haiku 列 0.624 低于 gpt-5-mini summary 的 0.654，Sonnet 列 0.679 低于 hybrid-tail 的 0.730。Table 4 的 top-3 似乎排除了 LLM summarizer。 | Abstract、§4.4、§5 vs Table 3/5/6 |

---

### A.6 RETRACE（Muna, Ahasanuzzaman, Rafi, Xu, Yang, Chen, 2026）

来源：https://arxiv.org/abs/2610.04658 （v1 2026-10-03）。作者团队与 CI-Repair-Bench 有重叠（Muna、Rafi、Chen）。

| 项目 | 事实 | 出处 |
|---|---|---|
| 任务定义 | 把"从已完成的 CI 修复历史中学习"定义为 problem–repair attribution：一个 PR 历史里混着多个 CI 问题、失败尝试、回滚和无关改动，要从中重建"问题 → 修复"级别的经验。具体做法是两个视角互相校对：从通过版本反推的 endpoint view，和沿提交历史正推的 development view，用 CI 执行证据协调两者。经验存为三级：L1 具体经验，L2 仓库内策略，L3 去掉仓库标识的跨仓库模式。之后检索这些经验来指导新失败的修复。 | Abstract；§3；§3.2 |
| 语言 | 正文没有写明。由于基准是 CI-Repair-Bench，实际上是 Python。 | §4.1 |
| 基准与规模 | CI-Repair-Bench 的 565 条 "PR-level" 修复，来自 101 个仓库、12 个类别；473 条（83.7%）含多种失败类型。注意：CRB 原文把实例定义为失败提交与最近成功提交的 commit pair，并没有说是 PR 级。 | §1；§4.1；Appendix A |
| 时间切分 | 在每个仓库内按时间排序，最早的 30% 作为历史集，其余作为评估集，两边至少各留 1 条；只有 1 条实例的仓库全部进评估集。结果是 157 条历史、408 条评估。作者称切分发生在构建经验之前，所以评估实例不可见，且"historical repairs precede evaluation targets within each repository"。 | §4.1；Appendix A.3 |
| 检索范围 | L1 限同仓库、同 workflow；L2 限同仓库；**L3 允许跨仓库**。论文没有说明 L3 是否按时间过滤。由于 CRB 的日期横跨 2023-10 到 2025-11，其他仓库的历史记录可能晚于当前目标实例，存在**跨仓库时间泄漏的可能**（这是我的推断，论文没有讨论）。目标分解只用失败时的仓库状态、CI 日志和 workflow，不用目标 patch。 | Appendix B.1；§3 |
| 修复验证 | 把 patch 应用到失败版本，完整复跑 GitHub Actions workflow，通过才算 resolved。修复过程中的中间步骤只做轻量本地验证，不跑完整 CI。 | §4.1；§5 |
| 头条结果 | Pass@1，n = 408：mini-SWE-agent + MiniMax-M2.5 从 19.6%（No-Experience）到 31.9%（RETRACE），Historical-Plan 为 18.4%；mini-SWE-agent + DeepSeek-V4-Flash 从 23.3% 到 32.8%，Historical-Plan 为 17.9%。在 n = 200 的随机子集上：mini-SWE + MiniMax 从 23.0% 到 27.5%，Codex + MiniMax 从 15.5% 到 27.5%。显著性用 exact McNemar 检验加 Holm 校正。每实例成本：MiniMax $0.080 → $0.139；Codex $0.142 → $0.118。 | Table 2；§4.2 |
| 消融 | 去掉 endpoint view 或 development view，Pass@1 分别为：MiniMax 28.4 / 27.2，完整版 31.9；DeepSeek 28.4 / 27.7，完整版 32.8；Codex 25.5 / 23.5，完整版 27.5。抽象层级（n = 200，DeepSeek）：L1 26.0%（52/200），L1+L2 28.0%，L1+L2+L3 30.5%（61/200）。 | Table 3；Table 4 |
| 波动参考 | 同一配置（mini-SWE + MiniMax，No-Experience）在 n = 408 上是 19.6%，在 n = 200 子集上是 23.0%，仅抽样就差了 3.4 个百分点。L1→L1+L2+L3 的 +4.5pp 对应 200 条中多解决 9 条。〔审核员计算〕 | Table 2；Table 4 |
| 许可与可得性 | 论文 CC BY 4.0。HTML 全文中**没有代码或数据链接**，只有 Codex 和 mini-SWE-agent 的第三方仓库链接。 | arXiv 页；全文 grep |
| 局限（作者自述） | 中间开发历史可能不完整，此时只能依赖 endpoint；多问题历史让 LLM 归因更难；每一步都跑完整 CI 太贵，CI 也难以本地复现，所以只做轻量本地验证。另外，归因和抽象依赖 LLM 判断，正文没有对重建记录做人工验证（这是我的观察）。 | §5 |

---

### A.7 跨来源要点（供第二阶段对照）

1. **语言覆盖**：五个修复类数据源（LCA、CRB、RETRACE 依赖的 CRB、GitBug-Actions 的 Go PoC、GitBug-Java）中，**只有 GitBug-Java 是 Java，没有任何一个覆盖 TypeScript/JavaScript 的 CI 修复**。LogDx-CI 覆盖了多语言，包括 JS、TS、Java 日志，但只做诊断，不做修复，也没有修复验证。
2. **独立性**：LCA `default` 的 68 条全部在 CRB 里。CRB 和 RETRACE 是同一团队，RETRACE 的 n = 408 是 CRB 的子集。所以三者不是三个独立证据。
3. **按时间回放的可行性**：只有 CRB 和 LCA 的 HF 数据带 `commit_date`，而且论文都没有写进文档。CRB 中 ≥5 条的仓库只有 25 个，≥10 条的只有 12 个，分布严重偏斜（agno 一个仓库就占 84/565）。"每仓库内按时间回放"能用的仓库很少，结果会被少数大仓库主导。
4. **"从 CI 验证过的修复中学习经验 + 每仓库按时间切分"这个思路，RETRACE 已经做过**（每仓库最早 30% / 其余，L1–L3 经验，Pass@1 提升 9.5–12.3pp）。Noema 计划中的差异点 (2) 必须与它正面区分。
5. **"在模型看到日志之前先做确定性预处理"这一方向，LogDx-CI 已有 benchmark**：确定性的 grep+tail hybrid 在单次调用中最优，但在 agent 设定下各方法差距缩小到约 0.06。差异点 (1) 也需要与它区分，并且要准备好回应"agent 自己就能补救上下文"这一结论。
6. **复现成本与日志过期**：LCA 的实例 6 个月后损失约 50%（144 → 77）；LCA 和 CRB 都依赖 GitHub-hosted runner 加 fork，需要 token；Actions 日志默认 90 天后过期（LCA §2.2、CRB §3.2 都明确写了）。只有 GitBug 系列通过保存离线 Docker 状态解决了长期复现，但代价是只能覆盖测试失败，并且依赖 act 对 `ubuntu-latest` 的模拟。
7. **许可**：LCA 数据沿用来源仓库的宽松许可；GitBug 两个仓库是 MIT；LogDx 代码 Apache-2.0、数据 CC BY 4.0；**CRB 的数据和代码都没有许可声明**；RETRACE 没有发布任何构件。
