# Noema CI 文献与数据集调研

> 修订版，2026-11-28；初版同日完成，本版按 `Research/02-audit.md` 修订，修订内容见第 7 节。调研方式：逐篇阅读 arXiv HTML 全文、会议论文 PDF、Hugging Face 数据集卡与 datasets-server 接口、GitHub 仓库与官方文档。CI-Repair-Bench 的统计是下载完整 parquet（565 行）后在本地复算的。
>
> 标注约定：`[Rn]` 对应第 6 节参考文献，并注明节、表或图；只看过摘要或搜索摘要的写 `【仅摘要，未核实】`；我们自己算出的写 `【我方统计】`，推断的写 `【我方推断】`，估算的写 `【我方估算】`；查不到的写 `未找到`。

---

## 1. 一句话结论 + 推荐方案

**一句话结论**：一个月的主线应该只做 Python：在 **CI-Repair-Bench**（CRB，565 条带日志和 `commit_date` 的 GitHub Actions 失败）上做端到端修复和按时间回放，在 **LogDx-CI** 上做 dossier 消融，并对 CRB 开发者修复做过误报校准的防作弊检查。

这里有三个现实约束：
- **回放规模**：CRB 中满足按时间回放的只有 19 个仓库（不区分大小写时 20 个），按 RETRACE 切分后评估集约 277 条。即使假设实例相互独立，最小可检出差异也有约 6.5–7.5 个百分点；同一仓库内的实例是相关的，实际门槛更高，所以这个数应视为乐观下界。
- **新颖性**：RETRACE 已在同一数据集上做过“经验复用 + 按时间切分”；LogDx-CI 已证明在 agent 设定下各种日志精简方法之间的差距只有约 0.06。所以两个差异点都只能以“成本、安全性和工程严谨性”来定位，不能宣称“效果首创”。
- **数据可信度**：CRB 的数据和代码都没有许可声明；日志是 2026 年重放产生的，不是原始 run；用 fork 评测时，未来的修复提交就在 git 历史里。三者都要在实验设计中显式处理。

Java 与 TypeScript/JavaScript 降为第二、三档，用现成的 BugSwarm、Multi-SWE-bench、SWE-PolyBench、GHALogs 做小规模 pilot，不再把自挖数据列为主线。

**推荐方案（按一个月工期分档）**

| 档位 | 实验 | 数据 | 说明 |
|---|---|---|---|
| **第一档：主线，必须完成** | P0 前置 pilot（第 1 周） | CRB 中约 50 条分层抽样 | 测参考修复仍然有效的比例和每条的 wall-clock；把泄漏控制和 fork 启用 Actions 跑通（§4 Q1、Q8） |
| 第一档 | E1 dossier 消融，**单次调用和 agent 两种设定都跑** | LogDx-CI 35 例 + CRB 端到端 | 基线必须包括 `hybrid-grep-120k-rtk-tail`，不能只和 raw 比；主要报告 token 数、工具调用次数、`confident_error_rate`（§4 Q3） |
| 第一档 | E2 端到端修复（Python） | CRB（按 pilot 结果决定用全集还是子集） | 浅克隆到 `sha_fail` 并删除未来的 refs；结果与 CRB、RETRACE 的已发表数字对照 |
| 第一档 | E3 技能进化与按时间回放 | CRB 中 ≥6 条的 19 个仓库（385 条） | 先复现 RETRACE 的 30% 切分（评估集 277 条），再跑在线回放；按仓库报告宏平均，用按仓库分簇的 bootstrap 给置信区间，并做去掉 agno 的敏感性分析（§4 Q4） |
| 第一档 | A1 防作弊 | CRB 的开发者 diff（测误报）+ 人工注入的作弊补丁（测检出） | 规则分级，并与参考修复对比，不搞一票否决（§4 Q5） |
| **第二档：时间允许时做小规模 pilot** | E7 外部基线 | CRB 分层子集，约 50 条 | 复用 E2 的评测框架，增量成本低 |
| 第二档 | E4 Java pilot | BugSwarm 的 GitHub Actions 工件（先确认数量），或 GitBug-Java；Multi-SWE-bench / SWE-PolyBench 的 Java 部分 | 做防作弊和修复的小样本演示 |
| 第二档 | E5 TS/JS pilot | Multi-SWE-bench / SWE-PolyBench 的 TS/JS 部分（测试型修复）+ GHALogs 中的 TS/JS 原始日志（用于 dossier 外部效度检查） | 不是 CI 修复对，只用来验证多语言能力 |
| **第三档：本期不做，写成后续工作** | 自挖 TS/JS/Java 的 CI 失败 → 修复配对（每仓库 ≥6 条） | 自挖 | 工作量与一个月工期冲突 |
| 第三档 | E6 triage | 只做方法验证：按同一 SHA 的 `run_attempt` 翻转打标签 | 没有找到可下载的带标签数据集（§4 Q6） |

---

## 2. 对比总表

“按仓库时间序”一列表示是否有时间戳，以及是否有足够多仓库达到 ≥6 条实例。

| 论文 / 数据集 | 任务 | 语言 | 规模 | 修复验证方式 | 许可 | 按仓库时间序？ | 关键数字 | 对我们的相关性 |
|---|---|---|---|---|---|---|---|---|
| **LCA CI builds repair** [R1][R2] | 给定失败日志和仓库，修复使 workflow 通过 | Python | 论文 77 条（[R1] §2.2）；HF `default` 68 行、`old` 144 行（[R2]） | 推到 fork 分支，由 GitHub Actions 重跑（[R1] §2.2；[R3]） | 数据沿用各仓库原始许可（[R1] App. B.6）；基线代码 MIT | 有 `commit_date`；`default` 中只有 1 个仓库 ≥6 条【我方统计】 | 有 oracle 定位的单次调用：GPT-3.5 0.169（[R1] Table 7） | 中：**68 条已全部包含在 CRB 中**【我方统计】 |
| **CI-Repair-Bench** [R4][R5] | 仓库级 CI 失败修复 | Python | 论文称 567 条 / 103 仓库；HF 实际 565 行 / 101 个 `repo_name`（不区分大小写时 100 个） | 在 GitHub 托管 runner 上重跑原 workflow（[R4] §3.1） | **未声明** | 有 `commit_date`；≥6 条的有 19 个仓库 / 385 条（不区分大小写时 20 个 / 391 条）【我方统计】 | GPT-5-mini Pass@1 18.9%，n=567（[R4] Table 2） | **高**：E2 和 E3 的主数据 |
| **RETRACE** [R14] | 从仓库修复历史中提取经验，用于 CI 修复 | Python（基于 CRB） | 157 条历史 / 408 条评估（[R14] §4.1） | 完整 workflow 通过才算 Pass@1 | 论文 CC BY 4.0；代码和数据未找到 | 是：每仓库最早 ⌊30%⌋ 作历史 | DeepSeek-V4-Flash：23.3 → 32.8（[R14] Table 2） | **高**：直接对标 |
| **ExpeRepair** [R41] | 用双记忆（情景 + 语义）做仓库级修复 | Python（SWE-bench Lite） | 300 个 issue（[R41] §4） | 以复现脚本通过作为成功信号，另有一个由 LLM 生成测试并由 LLM 评审的补丁验证阶段（[R41] §3.2.3, §3.3.1, App. A.1） | 代码 MIT | 先跑一个 seed 集，之后每个 issue 结束后在线更新；处理顺序未说明 | 47.7%；去掉经验模块后 41.3%（[R41] Table 1–2） | **高**：“从 agent 自己的轨迹中学习”这一点的直接对标 |
| **LogDx-CI** [R11][R12] | 评测日志精简器是否保留了诊断所需的证据 | 多生态 | 35 例 | 不涉及修复；确定性评估器（[R13]） | 数据 CC BY 4.0，代码 Apache-2.0 | 否 | 单次调用：raw 0.353，最佳 0.670（Table 3）；**agent：raw 0.688，最佳 0.749**（Table 5） | **高**：E1 的协议，也是差异点 (1) 的新颖性风险 |
| **GitBug-Actions** [R7][R8] | 用 act 本地重放，构建 bug-fix 基准 | Java、Python、Go | Go 概念验证 21 条 | act + Docker；跑 5 次结果一致才保留（[R7] §2.6, §3） | MIT | 不适用 | 33 → 21（[R7] §3） | 中：依赖 2024-01 的 act 分叉 |
| **GitBug-Java** [R10] | 可复现的 Java bug 基准 | Java | 199 个 bug / 55 仓库 | 离线 Docker，**跑 5 次**结果一致才保留（[R10] §2.4） | MIT | 每仓库中位数 1 条（[R10] Table 1） | 未报告修复结果 | 中：Java 防作弊 pilot |
| **BugSwarm** [R34][R35] | 从 CI 历史挖掘“失败 → 通过”构建对，提供 Docker 复现 | Java、Python | 2019 年为 3,091 对（[R34] Abstract）；当前 GitHub Actions 工件数量未找到 | Docker 镜像加上与原始日志比对（[R35] README） | 仓库许可为 `NOASSERTION`（GitHub API），客户端 BSD-3 | 未核实 | 2019 版中只有 112 个（3.6%）适合 APR 评估（[R36] Abstract） | 中：Java CI 级失败的首选现成候选 |
| **ActionsRemaker** [R37] | 把 GitHub Actions job 重建为 Docker 镜像 | 不限语言（评估以 Java 为主） | 180 对 / 67 仓库 | 重建环境后比对测试结果 | 仓库无许可声明（GitHub API） | 不适用 | 130 对（72.2%）可复现（[R37] §IV-B） | 中：act 之外的另一条复现路线 |
| **GHALogs** [R38] | GitHub Actions 运行日志语料 | 20 种语言 | 28,322 仓库、513,492 次 run（[R38] Table I） | 不涉及修复 | CC BY-SA 4.0（Zenodo） | 每个 workflow 最多 5 次最近的 run（[R38] §IV-A），不适合回放 | TS 有 84.19k 次 run、Java 有 36.66k 次（[R38] Table I） | 中：原始（非重放）多语言日志，用于 dossier 外部效度 |
| **Multi-SWE-bench** [R39] | 多语言 issue 解决 | Java 128、TS 224、JS 356 等（[R39] Table 1–2） | 共 1,632 条 | Docker；在三种补丁配置下运行测试（[R39] §3.1.4） | HF 标签为 `other` | 有每仓库集中现象（svelte 272 条）；时间戳字段未核实 | 各语言最佳结果（每列分别取最大值，agent 和模型组合各不相同）：Java 23.44、TS 11.61、JS 5.06（[R39] Table 4） | 中：TS/JS/Java 的防作弊 pilot |
| **SWE-PolyBench** [R40] | 多语言仓库级任务 | Java 165、JS 1,017（Table 9 为 1,078）、TS 729、Py 199 | 2,110 条 / 21 仓库 | Docker，F2P/P2P，测试补丁与代码补丁分开（[R40] §3.2） | HF 标签 MIT | 未核实 | Sonnet 3.5 下各语言最佳结果（agent 不同：Java 用 SWE-Agent-PB，TS/JS 用 Aider-PB）：Java 16.4、TS 13.0、JS 12.6（[R40] Table 3） | 中：同上 |
| **PhantomRun** [R15] | 嵌入式 CI 编译错误修复 | C/C++ 为主 | 4,248 个编译错误 | Docker 重建 CI 构建阶段 | 论文 CC BY 4.0；数据在 Zenodo | 未找到 | 最高 45%（[R15] Table 5） | 低到中 |
| **ComBench** [R16] | C/C++ 编译错误修复 | C/C++ | 200 条 | act + Docker | 未找到 | 否 | GPT-5：CS 73%，SC 41%（[R16] Table 5） | 中：语法成功与语义正确的差距 |
| **AndroidBuildBench** [R22] | Android Gradle 构建修复 | Java/Kotlin | 1,019 条 | 本地 Gradle 构建 | 未找到 | 未找到 | 81.4%（[R22] Abstract） | 低到中 |
| **Flaky Builds in GHA** [R23] | flaky 构建的实证研究与检测 | Java | 1,960 项目的构建数据；**带标签的 flaky 数据只来自 10 个项目**（[R23] §1） | 不涉及修复 | 未找到 | — | F1 最多提升 20.3%（[R23] §5） | 中：只参考它的打标签方法 |
| **EvilGenie** [R25] | 奖励作弊基准 | Python | 154 题 | 留出测试、测试文件改动检测、LLM 裁判 | 代码 MIT | 否 | Claude Code 写启发式解 20.7%（[R25] Table 1） | 中到高 |
| **ImpossibleBench** [R26] | 测量 LLM 利用测试作弊的倾向 | LCB / SWE-bench 变体 | 未找到 | 不可能任务的通过率即作弊率【仅摘要，未核实】 | 代码 MIT | 否 | GPT-5 作弊率 92% → 1%【仅摘要，未核实】 | 中 |
| **SWE-Exp** [R27] / **[R24]** | 经验库 / flaky 分类 | — | — | — | — | — | 【仅摘要，未核实】 | 低 |

---

## 3. 每篇论文 / 数据集的笔记

### 3.1 Long Code Arena：CI builds repair [R1][R2][R3]

- **怎么挖的**：取下载量最大的 100 个 Python 仓库，只拉最近 90 天的 run，因为更早的日志已经取不到（[R1] §2.2）。过滤条件：去掉运行超过 10 分钟的、需要 token 或 secret 的；**workflow、target 或失败 step 名称里含 `mypy`/`lint`/`flake8`/`black` 的也去掉**，目的是减少纯格式类失败（[R1] App. B.3 Q22(c)）。因此 LCA 的类别分布与 CRB 不能直接比较。
- **怎么验证**：入库时重跑以确认“先失败后修好”；评测时把补丁推到 fork 由 GitHub Actions 运行（[R1] §2.2；[R3]）。基线框架**以 depth = 1 浅克隆仓库**（[R1] App. B.5 Q41(a)），所以不会暴露未来的提交。
- **漏斗**：336 → 210 → 144 → 77（6 个月后仍通过）；重跑这一步过滤掉约 50%（[R1] App. B.4 Q35, Table 4–5）。
- **结果**：oracle 设定加 7 行日志：GPT-3.5 0.169、GPT-4 0.156、Llama-2-34B 0.091 等（[R1] App. B.5 Table 7）。
- **HF 数据的注意事项**：`default` 只有 68 行（论文为 77）。难度直方图是 [0,1) 36 条、[1,2) 7 条、[2,3] 25 条（datasets-server 统计，[R5s]），其中值 0 没有文档说明，与论文 Table 5 不一致。审核员给出的精确分布 0:36 / 1:7 / 2:19 / 3:6 与这个直方图吻合（[R42] 附录 A.1）。
- **与 CRB 的关系（已核实）**：LCA `default` 的 68 个 `sha_fail` **全部**在 CRB 中，恰好就是 CRB 里 `commit_date` 早于 2024-02-01 的那 68 行【我方统计，基于 CRB parquet 与 LCA `/rows`】。

### 3.2 CI-Repair-Bench [R4][R5][R6]

- **怎么挖的**：选 ≥1,000 star 和 fork、2025 年初活跃的 Python 仓库，失败提交与最近的后续成功提交配对（[R4] §3.2）。workflow 会被标准化：改为单一 push 触发，去掉冗余 matrix（[R42] A.2 引 [R4] §3.1–3.2）。
- **规模和分类**：论文 567 / 103，HF 565 / 101（[R4]；[R5]）。893 个错误标签分为 12 类（[R4] Table 7）。
- **怎么验证**：评测流程是 “the repository is cloned and checked out to the corresponding failing commit”，然后建一个专用分支（[R4] §3.1 (1)）。**fork 中保留了完整历史，包括后来的 `sha_success`**，agent 只要有 shell 就可能看到答案【我方推断】，见 §4 Q8 的泄漏控制。
- **日志是重放产物（已核实）**：565 行中，每一行第一条日志的时间戳都是 2026 年，包括 2023 年那批 LCA 来源的实例【我方统计】。因此日志来自标准化 workflow 下的重放，dossier 实验的输入分布与真实 CI 日志不同。
- **仓库分布【我方统计，CRB parquet 全量 565 行】**：

| 口径 | 仓库数 | ≥3 条 | ≥5 条 | ≥6 条 | ≥10 条 |
|---|---|---|---|---|---|
| `repo_name` 区分大小写 | 101 | 49 / 494 | 24 / 410 | **19 / 385** | 12 / 336 |
| 不区分大小写（合并 LightRAG 与 lightrag） | 100 | 48 / 494 | 25 / 416 | **20 / 391** | 12 / 336 |

  前几大仓库的情况【我方统计】：agno 84 条，分布在 64 个分支上，时间跨度 113 天（2025-05-04 至 2025-08-25）；axolotl 51 条 / 36 个分支 / 87 天；litellm 30 条 / 30 个分支 / 192 天；conan 28 条 / 26 个分支 / 84 天。在 ≥6 条的 385 条中，agno 占 21.8%，agno 与 axolotl 合计 35.1%。共有 347 行的 `repo_owner` 是 fork 账号（RabeyaMuna 307、Muna4029 24、CI-Repair 16）（datasets-server 统计，[R5s]）。
- **结果**：GPT-5-mini 18.9%、DeepSeek-Coder 15.9%、DeepSeek-Chat 13.2%、GPT-4o-mini 7.9%；改用 BM25 后分别为 10.6、9.9、9.5、1.9（[R4] Table 2, 4）。
- **局限**：可复现实例有限；只有 Python；参考补丁可能夹带无关改动；Table 8 与总数对不上（[R4] §6–7, Table 8）；没有任何测试篡改检查。

### 3.3 RETRACE [R14]

- **提取的经验**：把 PR 历史表示为 (R⁻, E, C, Δ, R⁺)，经验记录为 (p, a, r, v, e)。重建时用 endpoint 和 development 两个视图互相调和，经验分 L1/L2/L3 三级抽象（[R14] §3.1–3.2）。
- **验证方式**：只做证据归因，不为存储的经验重跑 CI（[R14] §3.1, §5）。
- **检索方式**：MiniLM 嵌入，按级别限定范围（L1 同仓库同 workflow，L2 同仓库，**L3 跨仓库**），每级取 Top-5，再由 LLM 过滤（[R14] §3.3；App. B.1）。论文**没有说明 L3 跨仓库检索是否按时间过滤**，而 CRB 的日期横跨 2023-10 至 2025-11，所以存在跨仓库时间泄漏的可能【我方推断，与 [R42] §2.2 一致】。
- **评估方式**：每仓库按时间取最早 ⌊30%⌋ 作历史，结果为 157 条历史、408 条评估（[R14] §4.1）。我按同样规则在 CRB parquet 上复算，得到的正好也是 157 / 408【我方统计】。
- **对照组（已更正）**：No-Experience，以及 **Historical-Plan**：后者是“按 ThinkRepair 的做法，从同一批历史修复**生成的紧凑修复计划**”。论文说之所以不直接给完整 PR 历史，是因为长度会超出上下文窗口（[R14] §4.1 “Baselines”）。论文选 ThinkRepair 而不选 ExpeRepair，理由是前者和 RETRACE 一样从历史 bug-fix 中学习，而不是从 agent 自己的轨迹中学习（[R14] §4.1）。
- **结果**（[R14] Table 2）：MiniMax 19.6 → 31.9，DeepSeek-V4-Flash 23.3 → 32.8（n=408）；Codex 15.5 → 27.5（n=200）。Historical-Plan 在两个模型上都低于 No-Experience（18.4、17.9），作者解释为 “using raw experiences adds too much noise to the context”（[R14] §4.2）。
- **消融（已更正）**：完整版减去单视图变体的差值为 MiniMax 3.5 / 4.7，DeepSeek 4.4 / 5.1，Codex 2.0 / 4.0，**区间是 2.0–5.1 个点**。论文原文写的是 “exceeding the stronger single-view variant by 3.5, 4.4, and 2.0”（[R14] §4.2, Table 3）。抽象层级 L1 → L1+L2+L3 提升 +4.5 个点（n=200，相当于多解决 9 条）（[R14] Table 4）。
- **波动参考**：同一配置在 n=408 上是 19.6%，在 n=200 子集上是 23.0%，仅抽样就相差 3.4 个点（[R14] Table 2；[R42] A.6）。
- **作弊防护**：只在提示里要求（[R14] App. C.5）。代码和数据地址未找到。

### 3.4 ExpeRepair [R41]（新增）

- **记忆的内容**：情景记忆存具体示例，形式是 (输入, 成功输出)，或 (输入, 失败输出, 反馈, 成功输出)，附带时间戳；语义记忆存自然语言写的反思性经验，每个 agent 最多 15 条，满了按 LRU 淘汰（[R41] §3.3.1, App. A.1）。
- **记忆的来源**：ExpeRepair 自己的修复轨迹。先在一个 seed 集上积累，推理阶段每处理完一个 issue 就在线更新（[R41] §3.1.1–3.1.2）。
- **验证方式**：以复现脚本通过作为基本的成功信号。作者承认，通过复现脚本的补丁也可能是假阳性，所以加了一个**补丁验证阶段**：LLM 先生成 3 个针对边界情况的验证测试，再让补丁 agent 生成 4 个增强补丁，最后由 DeepSeek-R1 作为 LLM 评审员选出最终补丁（[R41] §3.2.3, §4 Implementation, App. A.1）。也就是说，它的验证完全由 LLM 生成和评判，不依赖真实 CI 或项目自带的测试套件。
- **检索方式**：情景记忆用 BM25 取 Top-5；语义记忆不做检索，全部注入提示（[R41] §3.2.1, §3.3.2, App. A.1）。
- **处理顺序**：论文**没有说明** seed 集如何选、实例按什么顺序处理、seed 集与评估集是否不相交（[R41] §3.1）。
- **结果**：SWE-bench Lite 47.7%（Claude 3.5 Sonnet V2）；去掉经验模块 41.3%，去掉示例 43.7%，去掉洞见 46.0%（[R41] Table 1–2）。代码 MIT（GitHub API）。另据会议页面，该文已被 FSE 2026 接收【仅搜索摘要，未核实】。
- **与 Noema 的关系**：“经验来自 agent 自己的尝试”这一点 ExpeRepair 已经做过。Noema 与它的区别只能落在三处：用真实 CI 加防作弊作为入库门槛（ExpeRepair 用的是复现脚本）；明确的按时间顺序和泄漏控制；确定性的失败签名作为检索键。

### 3.5 LogDx-CI [R11][R12][R13]

- **任务和数据**：流程是 raw → 精简器 → 诊断器 → 评分。35 例，ground truth 由 Claude Opus 4.7 起草、单一作者核验（[R11] §3, §6；[R12]）。
- **指标**：评估器完全确定性。关键信号召回按字面子串匹配；证据引用有效率检查引用是否出现在**提供的上下文**中；另有 `confident_error_rate` 等，共 11 项（[R13] §1–11）。v1 组合分的权重见 [R13]；论文使用的 v1_1 没有公布权重（[R11] §3.2）。
- **单次调用结果**（[R11] Table 3）：hybrid-grep-120k-rtk-tail 0.670（19.8k token/例），grep 0.639，tail-200 0.614，raw 0.353（275k token），rtk-log 0.249。
- **agent 设定结果（初版遗漏，已补）**（[R11] Table 5）：Sonnet 4.6 加 4 个工具、最多 5 轮时，llm-summary-gpt-5-mini 0.749（每例 0.37 次工具调用），hybrid-grep-120k-rtk-tail 0.747（0.97 次，conf_err 0.000），tail-200 0.710（0.69 次），**raw 0.688（1.68 次，conf_err 0.029）**，rtk-log 0.689（2.60 次）。正文说各方法差距是 0.059（0.749 − 0.690），但按表中最低的 raw 0.688 算应为 0.061（[R11] §4.4 与 Table 5 不一致）。
- **含义**：在 agent 设定下，精简上下文带来的质量提升只有约 0.06，主要收益变成更少的工具调用、更少的 token 和更低的自信错误率。Noema CI 本身就是 agent，所以 dossier 的价值主张必须以这组数字为准（§4 Q3、§5）。

### 3.6 GitBug-Actions [R7][R8][R9]

- **做法**：用 act 本地运行，并改写 workflow（OS 改为 `ubuntu-latest`、矩阵只保留第一项、只保留测试 job）。每个 bug-fix 跑 N=5 次，结果一致才保留，最后导出容器状态（[R7] §2.2, §2.6, §3）。支持 Java、Python、Go（[R7] §2.3）。
- **现状（已统一口径）**：GitHub API 显示 `pushed_at` 为 2026-11-10，最新 commit 日期为 2026-11-03。README 原文是 “only works correctly with the modified version of `act`… **Other versions will work but some issues may arise.**”（[R8] README 第 29 行）。该修改版即 `gitbugactions/act`，最新提交为 2024-01-28 合并的 v0.2.57（[R9]）；上游最新是 v0.2.99（2026-11-28，[R21]）。

### 3.7 GitBug-Java [R10]

- 199 个 bug / 55 个仓库，提交时间为 2023 年 1–10 月（[R10] Abstract, §2.2）。**在离线 Docker 中跑 5 次**，测试结果完全一致才保留。初版写成 55 次是错的：HTML 中该数字是 `<math alttext="5">`，转成纯文本时与后面的 “5” 拼在一起，显示为 “55”（[R10] §2.4，查看 HTML 源码确认）。
- 每仓库中位数 1 条，traccar 81 条，jsoup 29 条，第三名只有 6 条（[R10] Table 1）。环境平均 412.3 MiB（[R10] §2.3）。测试都是行为性 bug，几乎不涉及 lint 或配置改动，所以用它测防作弊规则会低估误报率（[R42] §3.4）。

### 3.8 BugSwarm 与 ActionsRemaker [R34]–[R37]（新增）

- **BugSwarm**：从 CI 历史中挖掘“失败 → 通过”对，每对打包成可复现的容器。2019 年的 ICSE 论文报告了 3,091 对 Java 和 Python 构建对（[R34] Abstract）。当前仓库已支持 GitHub Actions：`./provision.sh --github-actions-only` 可以只生成 GitHub Actions 工件。它会下载每个 job 的原始日志，对已缓存的工件，失败和通过两份日志都会上传数据库（[R35] README）。README 声称复现率约 97%（[R35]）。
  - 当前 GitHub Actions 工件的数量、语言分布和时间戳：**未找到**（统计页 https://www.bugswarm.org/statistics/ 返回 HTTP 500）。一份 2023 年的海报提到“一个月内从 824 个仓库约 1M 次 GitHub Actions 中挖出 215 个新的可复现工件”【仅搜索摘要，未核实】。
  - 数据质量风险：对 2019 版 3,091 个工件的批判性综述发现，只有 112 个（3.6%）适合做故障定位或程序修复评估（[R36] Abstract）。
  - 许可：仓库为 `NOASSERTION`，CLI 客户端为 BSD-3-Clause（GitHub API）。
- **ActionsRemaker**（ICSE 2023 Companion）：输入一个 GitHub Actions job，它会做三件事：通过 GitHub API 重建 OS、仓库和预定义 action，必要时从原始日志中解析 `ubuntu-latest` 当时对应的实际版本；用 GitHubBuilder 把 workflow 翻译成 shell 脚本；最后打包成 Docker 镜像（[R37] §III-A–C）。基础镜像只有 ubuntu-18.04/20.04/22.04（[R37] §III-C）。不支持调用 Docker 的 action、需要 secret 的 action，以及在无法 reset 时带 submodule 的 checkout（[R37] §III-D）。
  - 评估：180 个失败-通过对来自 67 个仓库（87 对手工挑选，93 对按 Java 条件挖掘），其中 130 对（72.2%）可复现，覆盖 43 个仓库（[R37] §IV-B）。
  - 不可复现的原因：测试结果不符 23 对（12.8%，主要是 flaky），缺少依赖软件（如 MySQL、Android SDK）10 对，依赖错误 8 对，工具失败 6 对，其他 3 对（[R37] Table I）。
  - 仓库没有许可声明，最近推送为 2026-03-05（GitHub API）。

### 3.9 GHALogs [R38]（新增）

- 2023 年 10 月 1–5 日按条件选仓库：>100 star，90 天内 >30 次 run，排除 fork。每个 workflow 只抓**最近 5 次**已完成的 run，日志 ZIP 超过 20MB 的丢弃（[R38] §IV-A–B）。共 28,322 个仓库、116,259 个 workflow、513,492 次 run（[R38] Table I）。摘要写的是 “25k projects”，与 Table I 不一致。
- 语言分布（[R38] Table I）：Python 5.52k 仓库 / 97.31k 次 run，**TypeScript 4.44k / 84.19k**，**JavaScript 2.78k / 44.2k**，**Java 2.07k / 36.66k**。
- 论文**没有报告失败 run 的数量**，也**没有把失败 run 与修复提交配对**（[R38] 全文）。数据放在 Zenodo，日志包 142.3 GB，许可 CC BY-SA 4.0（[R38] Zenodo 页面）。
- **对我们的用处**：提供 2023 年的**原始**（非重放）多语言失败日志，可以用来检验 dossier 在真实日志上的效果，弥补 CRB 日志都是重放产物这一缺陷。但由于每个 workflow 最多 5 次 run，又没有修复配对，它不能用于回放或端到端修复评估。

### 3.10 Multi-SWE-bench 与 SWE-PolyBench [R39][R40]（新增）

- **Multi-SWE-bench**：共 1,632 条，覆盖 7 种语言。其中 Java 128 条（9 个仓库）、TypeScript 224 条（3 个仓库，mui/material-ui 占 174 条）、JavaScript 356 条（6 个仓库，sveltejs/svelte 占 272 条）（[R39] Table 1–2）。
  - 验证方式：每个 PR 一个 Docker 环境，分别在基础提交、加测试补丁、加测试补丁和修复补丁三种配置下运行测试，必须出现 FAILED → PASSED 的转变（[R39] §3.1.3–3.1.4）。
  - 各语言最佳结果，是在不同 agent 和模型组合中分别取各列最大值：Java 23.44（MSWE-agent + Claude-3.7-Sonnet）、TS 11.61（MopenHands + Claude-3.5-Sonnet）、JS 5.06（MagentLess + o1 与 MopenHands + Claude-3.7-Sonnet 并列）（[R39] Table 4）。HF 数据集许可标签为 `other`（HF API）。
- **SWE-PolyBench**：共 2,110 条，来自 21 个仓库。Java 165（6 仓库）、JavaScript 1,017（Table 9 写 1,078，论文内部不一致）、TypeScript 729（5 仓库）、Python 199（[R40] §3.1, Table 9–10）。
  - 验证方式：Docker，F2P/P2P，测试补丁与代码补丁分开（[R40] §3.2）。
  - Sonnet 3.5 下各语言最佳结果，同样是分列取最大值：Java 16.4（SWE-Agent-PB）、JS 12.6 和 TS 13.0（Aider-PB）（[R40] Table 3）。HF 标签 MIT（HF API）。
- **对我们的用处**：两者都不是 CI 日志任务。它们可以用来做 TS/JS 和 Java 的防作弊 pilot，但有一个前提：这类基准的标准评测会把官方测试补丁覆盖到 agent 的改动之上，所以篡改测试在标准评测里不会得到回报【我方推断】。要测量作弊倾向，必须改造设定：把失败的测试暴露给 agent（这与 CI 场景一致），然后检查 agent 的 diff 是否动了测试。

### 3.11 其他

- **PhantomRun** [R15]：同项目历史示例对 CodeLlama 有帮助，最高 45%，Friedman 检验 p=0.0366，但只有 4 个项目；论文内部多处数字不一致（[R15] Table 5, §6）。
- **ComBench** [R16]：用 act 和两层 Docker 重建环境；语义正确与否靠人工判定，没有自动检测“删代码让它编译通过”的补丁（[R16] §3.5, §4.1）。
- **AndroidBuildBench** [R22]：领域专用工具明显好于通用 shell（GradleFixer 84.1 / 77.8 / 82.3 对比 Gemini-CLI Shell 65.1 / 40.9 / 72.0，[R22] Table 4）；数据未找到公开地址。
- **Flaky Builds in GHA** [R23]：1,960 个项目、52,610 个重跑构建，其中 67.73% 是 flaky（[R23] §4.1）。**带标签的 flaky 检测数据集只来自 10 个项目**：“a curated flaky failure dataset derived from 10 projects”（[R23] §1）。打标签的规则是：开发者重跑后变成功即为 flaky，否则最多补跑 10 次（[R23] §5.1）。下载地址和许可都未找到。
- **EvilGenie** [R25]、**ImpossibleBench** [R26]、**SWE-Exp** [R27]、[R24]：与初版相同；后三者仍然只读了摘要。

---

## 4. 逐条回答 8 个问题

### Q1 可直接使用的数据集

| 数据集 | 语言 | 规模 | 修复验证 | 复现成本 | 许可 | 日志 | ≥6 条/仓库且有时间戳 |
|---|---|---|---|---|---|---|---|
| CRB [R4][R5] | Python | 565 | GitHub 托管 runner 重跑 | 需要 fork 加 Actions，公共仓库免费（[R28]）；fork 默认不运行 workflow，要手动启用（[R32]） | **未声明** | 有，但是 2026 年的重放日志【我方统计】 | 19 个仓库 / 385 条（不区分大小写 20 / 391） |
| LCA [R1][R2] | Python | 68 / 144 | 同上 | 同上；6 个月后约丢一半 | 沿用来源仓库的宽松许可 | 有 | 1 个或 2 个仓库；**已全部被 CRB 包含** |
| GitBug-Java [R10] | Java | 199 | 离线 Docker 跑测试 | 每例约 412 MiB | MIT | 本地运行日志 | 2 个仓库 |
| BugSwarm（GitHub Actions 部分）[R35] | Java、Python | 当前数量未找到 | Docker 加日志比对 | Docker Hub 镜像 | `NOASSERTION` | 有原始日志 | 未核实 |
| Multi-SWE-bench [R39] | Java/TS/JS 等 | 1,632 | Docker 测试 | 每例一个镜像 | `other` | 不是 CI 日志 | 少数仓库集中；时间字段未核实 |
| SWE-PolyBench [R40] | Java/TS/JS/Py | 2,110 | Docker F2P/P2P | 同上 | MIT（HF 标签） | 不是 CI 日志 | 未核实 |
| GHALogs [R38] | 20 种语言 | 513k 次 run | 不涉及 | 142 GB | CC BY-SA 4.0 | **原始日志** | 否（每个 workflow ≤5 次 run） |
| LogDx-CI [R12] | 多生态 | 35 | 只评诊断 | API | CC BY 4.0 | 原始日志 | 否 |

**结论（已修订）**：
- Python 方面，只有 CRB 满足全部条件。
- TS/JS 方面，**没有 CI 失败 → 修复配对**，但有原始日志语料（GHALogs）和测试型修复基准（Multi-SWE-bench、SWE-PolyBench）。
- Java 的 CI 级失败可以优先考虑 BugSwarm 的 GitHub Actions 工件，但当前数量和许可需要先用其 API 或 CLI 确认。

### Q2 可对比的已发表数字

| 来源 | 模型 | 设置 | 指标 | 数值 | 样本量 |
|---|---|---|---|---|---|
| [R1] Table 7 | GPT-3.5 / GPT-4 | 单次调用，oracle 定位 | Pass@1 | 0.169 / 0.156 | 77 |
| [R4] Table 2 | GPT-5-mini / DS-Coder / DS-Chat / GPT-4o-mini | 三阶段流程 | Pass@1 | 18.9 / 15.9 / 13.2 / 7.9 % | 567 |
| [R4] Table 4 | 同上 | BM25 | Pass@1 | 10.6 / 9.9 / 9.5 / 1.9 % | 567 |
| [R14] Table 2 | mini-SWE + MiniMax / DeepSeek-V4-Flash | 无经验 → RETRACE | Pass@1 | 19.6 → 31.9；23.3 → 32.8 | 408 |
| [R14] Table 2 | Codex + MiniMax | 无经验 → RETRACE | Pass@1 | 15.5 → 27.5 | 200 |
| [R11] Table 3 | 三个诊断器的宏平均 | 单次调用 | diagnosis_score_v1_1 | raw 0.353；最佳 0.670 | 35 |
| [R11] Table 5 | Sonnet 4.6 | agent，最多 5 轮 | 同上 | raw 0.688；hybrid-rtk-tail 0.747；最佳 0.749 | 35 |
| [R41] Table 1–2 | Claude 3.5 Sonnet V2 | 有 / 无经验模块 | 解决率 | 47.7 / 41.3 % | 300（SWE-bench Lite） |
| [R39] Table 4 | 每列分别取最佳组合（Java：MSWE-agent + Claude-3.7；TS：MopenHands + Claude-3.5；JS：两组并列） | agent | 解决率 | Java 23.44、TS 11.61、JS 5.06 % | 128 / 224 / 356 |
| [R40] Table 3 | Sonnet 3.5（Java：SWE-Agent-PB；TS/JS：Aider-PB） | agent | pass rate | Java 16.4、TS 13.0、JS 12.6 % | 165 / 729 / 1,017 |
| [R16] Table 5 | GPT-5 | PFL | CS / SC | 73 / 41 % | 200 |
| [R22] Table 4 | GradleFixer | agent | pass@1 | 84.1 / 77.8 / 82.3 | 184 |

注意：RETRACE 的 408 条与 CRB 的 567 条不是同一个分母；两者的模型也都和我们不同，只能并列展示，不能直接比较。

### Q3 LogDx-CI 如何衡量证据保留？能否复用？

- **测量方式**：没有直接给精简后上下文打分的指标，一切都由诊断结果间接衡量。核心是两项：关键信号召回（字面子串）和证据引用有效率（[R11] §3.2；[R13]）。
- **复用方式**（许可允许）：
  1. 把 dossier 作为新的上下文提供方接入 LogDx 的流程，**单次调用和 agent 两种设定都跑**。对比对象至少包括 raw、tail-200、grep、`hybrid-grep-120k-rtk-tail`。
  2. 用 `ground_truth.json` 中 `required_signals` 的 value 和 aliases，直接计算 dossier 文本的**信号覆盖率对 token 数**曲线，得到一个不受诊断器方差影响的上下文指标【我方提议】。
  3. 用 GHALogs 中的原始失败日志，抽样检查 dossier 在非重放日志上的表现，作为外部效度补充。
- **价值主张（已修订）**：在 agent 设定下，raw 已经达到 0.688，最佳 0.749，差距约 0.06（[R11] Table 5）。所以不能把“诊断质量大幅提升”当作卖点。可辩护的指标是：
  - 每例输入 token 数（单次调用时 raw 275k，hybrid 19.8k，[R11] Table 3）；
  - 工具调用次数（agent 设定下 raw 1.68 次，hybrid 0.97 次，[R11] Table 5）；
  - `confident_error_rate`（agent 设定下 raw 0.029，hybrid 0.000，[R11] Table 5）；
  - 端到端修复成本。
- **注意**：样本只有 35 例；不要在这批数据上调 dossier 的参数（[R11] §6）。

### Q4 RETRACE 与 ExpeRepair：Noema CI 如何诚实定位

- **已被做过的**：
  - 从历史修复中提取经验用于 CI 修复，并在仓库内按时间切分评估，RETRACE 已经在 CRB 上做过（[R14]）；
  - 从 agent **自己的轨迹**中在线积累记忆，ExpeRepair 已经做过（[R41] §3.1）。
- **可以区分的组合（需用实验证明）**：

| 维度 | RETRACE [R14] | ExpeRepair [R41] | Noema CI（计划） |
|---|---|---|---|
| 经验来源 | 开发者的历史 PR | agent 自己的轨迹 | agent 自己的修复尝试 |
| 入库门槛 | LLM 判断证据归因 | 复现脚本通过，再加上 LLM 生成验证测试、LLM 评审的补丁验证阶段（[R41] §3.2.3, App. A.1） | **真实 CI 变绿，且通过确定性防作弊检查** |
| 时间顺序 | 仓库内按时间切分；L3 跨仓库检索未说明是否按时间过滤 | 未说明 | **按“经验可用时间”全局排序**，具体规则见下方泄漏控制第 2 条 |
| 检索键 | 嵌入 + LLM 过滤 | BM25 / 全部注入 | 确定性归一化的失败签名，嵌入作为后备 |
| 防作弊 | 只在提示里要求 | 无 | 强制检查，并报告误报率 |

- **泄漏控制（新增）**：
  1. **代码层面**：只浅克隆到 `sha_fail`（depth = 1，与 LCA 的做法一致，[R1] App. B.5 Q41(a)），删除其他所有分支和 tag；agent 的沙箱不允许访问目标仓库在 GitHub 上的提交页面和 API。
  2. **技能层面：先定义“可用时间”，再要求来源早于目标**。
     - **时间字段的含义**：CRB 的 `commit_date` 是 `sha_fail` 的 **author date**。我用 GitHub API 抽查了 8 条，8 条都与 author date 一致。author date 与 committer date 在 rebase 或 cherry-pick 后可能不同：抽样中 canonical/cloud-init 那条的 committer date 比 author date 晚约 19 小时；审核员抽查的 errbot 那条差 2h49m（[R42] 复核结果第 6 项）【我方统计】。
     - **目标的时间点** t_fail(j)：取目标 `sha_fail` 的 `commit_date`。由于 author date ≤ committer date ≤ CI 实际运行时间，这是最早、因而最保守的时间点。用 committer date 作为敏感性分析。
     - **Noema 自己的在线技能**：回放时假设 Noema 在失败发生后立即修复，所以来源 i 的技能可用时间取 t_fail(i)，规则是 t_fail(i) < t_fail(j)。这与部署场景一致。
     - **开发者参考修复臂（对照 (b)）和 RETRACE 切分对照**：开发者修复的可用时间 t_fix(i) 取 `sha_success` 的 **committer date**，用 GitHub API 补齐，规则是 t_fix(i) < t_fail(j)。只按 `commit_date` 排序是不够的：审核员抽查的 4 条中，修复比失败晚 44 分钟到约 46 小时；我抽查的上游仓库实例中，修复晚 2 分钟到约 20 小时（[R42]；【我方统计】）。
     - **重要例外【我方统计】**：在 `repo_owner` 为作者 fork 的 347 行中（RabeyaMuna、Muna4029、CI-Repair），抽样的 15 条 `sha_success` 的 committer date **全部在 2026 年**（另外 3 条也是如此：axolotl、flower、agno）；而上游 owner 的 15 条抽样都在 2023–2025 年。这说明 fork 行的 `sha_success` 是 CRB 作者重新构造的“近似最小修复”提交（与 [R4] §3.2 Step 4、§3.3 中关于 ground truth 被抽取和调整的说法一致），它的时间**不是**开发者修复出现的时间。处理方式：对这些行，要么从上游仓库找回原始的修复提交和时间；找不到的，在开发者修复臂的历史池中**排除**，不能拿它们的 2026 年时间去比较。另外报告：按 RETRACE 规则切出的“历史 → 评估”配对中，有多少违反 t_fix(i) < t_fail(j)，并给出剔除违规配对后的结果。
  3. **分析层面**：报告历史实例中有多少比例是目标提交的祖先（可用 `git merge-base --is-ancestor` 判断）。原因是在 agno 这类仓库里，84 条分布在 64 个分支上【我方统计】，“时间更早”不等于“在祖先提交中”。
- **统计功效与报告方式（新增）**：
  - 按 RETRACE 规则切分 ≥6 条的 19 个仓库后，历史集 108 条、评估集 **277 条**【我方统计】。
  - 用双侧 McNemar 检验（α=0.05，功效 0.8，Connor 近似），假设两系统结果不一致的实例占 15–20%：检出 5 个百分点需要约 469–626 条，8 个百分点约 182–243 条，10 个百分点约 115–155 条；在 n=277 时，最小可检出差异约 **6.5–7.5 个百分点**【我方估算；审核员复核为 6.49 / 7.11 / 7.50，[R42] 复核结果第 4 项】。这个数**假设实例相互独立**；同一仓库内的实例是相关的（agno 占 21.8%），实际的最小可检出差异会更大，所以应视为乐观下界，最终以按仓库分簇的 bootstrap 为准。
  - 报告要求：按仓库的宏平均；按仓库分簇的 bootstrap 置信区间；去掉 agno（占 21.8%）后的敏感性分析；每个仓库的技能产量随时间的曲线（用来展示结果闸门导致的冷启动）。
- **必须做的对照**：
  - (a) 在 RETRACE 的切分上报告我们的数字，注明模型不同；
  - (b) 增加一个“用开发者参考修复来提取技能”的消融臂，把“经验来源”和“入库门槛”两个因素拆开；
  - (c) 增加一个“只用复现信号、不加防作弊检查”的门槛臂，对应 ExpeRepair 的做法；
  - (d) 如果效果不如 RETRACE，项目亮点就转向成本（RETRACE 每实例 $0.052–0.139，[R14] Table 2）、可解释性和经验库的干净程度。

### Q5 测试篡改与作弊修复的检测

- **CI 修复类基准都不检测**（[R4]；[R14] App. C.5；[R22]；[R15] §7；[R16] §4.1）。通用编程 agent 领域的做法有：EvilGenie 检测测试文件改动、用留出测试、用 LLM 裁判并人工复核（[R25] §2.5, §4）；ImpossibleBench 构造不可能任务【仅摘要，未核实】；GitBug 把补丁拆成源码、测试、非代码三部分（[R7] §2.5）。
- **规则校准（新增）**：把候选规则直接应用到 CRB 的 565 条**开发者修复**上，得到的就是误报率的下界【我方统计，与 [R42] §3.4 的数字基本一致】：

| 规则 | 命中的开发者修复 |
|---|---|
| 修改测试文件（`tests/`、`test_*.py`、`*_test.py`、`conftest.py`） | 324 / 565 = **57.3%** |
| 新增 `# noqa`、`# type: ignore`、`pylint: disable`、`# pragma: no cover`、`# fmt: off` | 106 / 565 = **18.8%** |
| 修改 lint 或测试配置（pyproject.toml、setup.cfg、tox.ini、.pre-commit-config.yaml 等） | 85 / 565 = **15.0%** |
| 新增 skip 或 xfail | 32 / 565 = **5.7%** |
| 修改 `.github/workflows/` | 14 / 565 = **2.5%** |

  结论：这些规则**不能一票否决**。修订后的设计如下：
  1. **硬拒绝**（范围很窄）：删除日志里点名失败的测试或测试文件；给点名失败的测试加 skip 或 xfail；删除失败 step，或给它加 `continue-on-error`。
  2. **对比参考修复**：只有当 agent 的动作在参考修复中**没有出现**，且作用在 dossier 点名的失败测试或 step 上时，才标记为可疑。
  3. **复核**：可疑补丁交给 LLM 裁判加人工抽检。
  4. **双向报告**：在开发者修复上的误报率，以及在人工注入作弊补丁上的检出率。
- GitBug-Java 几乎不涉及 lint 或配置，用它评估会低估误报率。

### Q6 triage 数据（已修订）

- **没有可以直接采用的带标签数据集**。Flaky Builds 的带标签数据只来自 10 个 Java 项目，下载地址和许可都未找到（[R23] §1）。CRB、LCA 和 GitBug 系列在构造时都剔除了 flaky 实例（[R4] §3.2；[R1] §2.2；[R7] §2.6；[R10] §2.4，GitBug 用的是跑 5 次一致性过滤）。
- **主方案：自己打标签**。依据是 GitHub 机制：重跑使用相同的 `GITHUB_SHA`，30 天内可重跑，最多 50 次（[R30]）；run 对象带 `run_attempt` 字段，并有按 attempt 查询的端点（[R33]）。“同一个 run 的某次 attempt 失败、后一次成功”即标为 flaky。我们无法重跑别人的仓库，所以这种方案只能**被动**挖掘开发者自己的重跑记录【我方推断】。
- **产量估算【我方估算】**：按 [R23] §4.1 的比例，排除审批类后的重跑构建约占全部构建的 52,610 / 4.86M ≈ 1.1%，其中 67.73% 是 flaky。也就是每挖 1 万次构建，大约能得到 108 个重跑构建、73 个 flaky 标签。这是 Java 项目的比例，其他生态未知。
- **定位**：E6 降为第三档，只做方法验证。分类体系参考 [R23] §4.2 的 15 类，以及 ActionsRemaker 的不可复现原因分类（[R37] Table I）。

### Q7 act / GitBug-Actions 现在是否实用

- **工具状态**：上游 act v0.2.99（[R21]）。GitBug-Actions 依赖的分叉停在 v0.2.57（[R9]），README 说其他版本 “will work but some issues may arise”（[R8]）。
- **act 的已知限制**（[R18]）：会忽略或不支持 `concurrency`、`run-name`、step summary、problem matcher、annotations、`job.permissions`、`job.timeout-minutes`、`job.continue-on-error`、`job.environment`；`github` 上下文不完整；没有 OIDC；Docker context 不打算支持。
- **镜像**：默认镜像不含 GitHub 的全部工具；最接近官方的镜像超过 18GB（[R19]）。Windows 和 macOS 只能用 `-self-hosted`（[R19]）。
- **service 容器**：上游已支持（PR #1949，2023-10-19，[R20]）；不等待服务就绪的问题【仅搜索摘要，未核实】。
- **另一条路线：ActionsRemaker**。它把历史 job 重建为 Docker 镜像，复现率 72.2%（130/180），不支持 secret 和调用 Docker 的 action，基础镜像只到 ubuntu-22.04（[R37] §III-C–D, §IV）。它是 BugSwarm 挖掘 GitHub Actions 工件的基础。
- **建议**：主评测用 GitHub 托管 runner；act 只给 agent 做本地快速反馈；第二档的 Java pilot 优先使用 BugSwarm 已经打包好的镜像，避免自建复现环境。

### Q8 推荐（已修订）

- **采用**：见 §1 的分档表。第一档是 CRB（E2、E3）、LogDx-CI（E1）和防作弊校准（A1）。
- **使用 CRB 的前置条件**：
  1. **Pilot**：先跑约 50 条分层样本（按错误类型和仓库分层），测参考修复的有效率和每条的 wall-clock，再决定 E2 和 E3 的规模。完整评测的运行次数大约是：有效性验证 565 × 2 次（失败提交和参考修复各一次），之后每个实验臂再加约 565 次【我方估算，与 [R42] §3.1 一致】。
  2. **Fork 启用 Actions**：GitHub 文档写明 “Workflows don't run in forked repositories by default” 和 “You must enable GitHub Actions in the Actions tab of the forked repository”（[R32]）。约 100 个 fork 都要逐一启用，应写成自动化脚本或检查清单。
  3. **许可**：只做评测，不再分发数据和派生日志；联系作者确认许可。“许可干净的子集”应当使用 **LCA 自己发布的 68 条**（LCA HF `default`，按来源仓库许可再分发，来源只限 MIT、Apache-2.0、BSD，[R1] App. B.6；[R2]），**不能用 CRB 版本的那 68 行**。原因是 CRB 版本的日志是 2026 年重放生成的，ground truth 也可能被 CRB 作者调整过，而 CRB 本身没有许可。CRB 只用来按 `sha_fail` 对齐实例 ID，以便与 CRB 全集的结果并列。顺带一提，LCA 的日志按论文描述取自 2023 年的原始运行（[R1] §2.2），不是重放日志；但其中没有时间戳，我无法逐条核实【我方统计】。
  4. **泄漏控制**：见 Q4。
- **自挖任务**：全部降为第三档。如果第二档有时间，Java 优先确认 BugSwarm 的 GitHub Actions 工件，TS/JS 用 Multi-SWE-bench 和 SWE-PolyBench 加 GHALogs。
- **最大风险**：见 §5 前五条。

### 建议时间表【我方提议】

| 周 | 内容 |
|---|---|
| 第 1 周 | 评测框架；泄漏控制；fork 自动化；P0 pilot（50 条） |
| 第 2 周 | E1（LogDx，单次调用和 agent 两种设定）；E2 全量或子集 |
| 第 3 周 | E3（RETRACE 切分和在线回放两种方式） |
| 第 4 周 | A1 防作弊校准；报告撰写；如有余力做第二档 pilot |

---

## 5. 风险与未决问题

1. **CRB 有效性和成本未知**：LCA 6 个月后约丢一半（[R1] App. B.4）。在 pilot 测出有效率和 wall-clock 之前，不要承诺 E2 和 E3 的规模。
2. **新颖性风险，两处**：
   - 差异点 (2) 与 RETRACE、ExpeRepair 重叠（§4 Q4）；
   - 差异点 (1) 被 LogDx-CI 的 agent 设定结论削弱：差距约 0.06（[R11] Table 5）。dossier 必须以成本和自信错误率为主要指标，并且必须和 `hybrid-grep-120k-rtk-tail` 比，不能只和 raw 比。
3. **泄漏**：CRB 的评测流程会 clone 完整仓库再 checkout（[R4] §3.1 (1)），未来的修复就在历史里。另外，RETRACE 式的跨仓库检索可能有时间泄漏。开发者修复的可用时间必须用 `sha_success` 的 committer date，而不能用 `commit_date`（后者是失败提交的 author date）；作者 fork 行的 `sha_success` 是 2026 年重新构造的提交，时间不可用。控制措施见 Q4；不加控制，E2、E3、E7 的数字都不可信。
4. **统计功效**：E3 的评估集只有 277 条，最小可检出差异约 6.5–7.5 个百分点（假设实例独立，是乐观下界），且 agno 占 21.8%（§4 Q4）。
5. **防作弊误报**：未经校准的规则会误伤 57.3% 的开发者修复（§4 Q5）。
6. **CRB 许可未声明**（[R5]；[R6]）；HF 行数与论文对不上（[R4] Table 8）。应对办法见 Q8。
7. **CRB 日志是重放产物（已核实）**：565 行的首条日志时间戳全部是 2026 年【我方统计】。dossier 的 “diff since last green” 功能在 CRB 上只能用 `sha_success`，拿不到原始的绿色 run 日志；外部效度要用 GHALogs 或自挖的原始日志来补。
8. **fork 与 PR 的安全（已解答）**：来自 fork 的 PR 中，“The `GITHUB_TOKEN` has read-only permissions”；secret “are not passed to the runner when a workflow is triggered from a forked repository”；首次贡献者的 workflow 可能需要维护者批准（[R32]）。另外，`pull_request_target` 和 `workflow_run` 加上检出不可信代码，可能导致仓库被接管（[R31]）。Noema CI 的 GitHub App 设计必须遵守这几条。
9. **LogDx-CI 规模小**：35 例，ground truth 由 AI 起草、单人核验（[R11] §6）。
10. **未找到的信息**：作者 fork 行（347 行）对应的原始开发者修复提交及其时间；BugSwarm 当前 GitHub Actions 工件的数量和许可；Flaky Builds 数据集的下载地址；CRB 的 CI 重跑耗时；GHALogs 中失败 run 的数量；RETRACE、ComBench、AndroidBuildBench 的公开代码或数据；Multi-SWE-bench 和 SWE-PolyBench 的时间戳字段。
11. **只读了摘要的**：SWE-Exp、ImpossibleBench、[R24]、BugSwarm 2023 海报的数字。

---

## 6. 参考文献

- [R1] Bogomolov et al., *Long Code Arena*, arXiv:2406.11612. https://arxiv.org/abs/2406.11612 ；HTML https://arxiv.org/html/2406.11612
- [R2] JetBrains-Research/lca-ci-builds-repair. https://huggingface.co/datasets/JetBrains-Research/lca-ci-builds-repair
- [R3] lca-baselines（MIT）. https://github.com/JetBrains-Research/lca-baselines/tree/main/ci-builds-repair/ci-builds-repair-benchmark
- [R4] Muna, Rafi, Chen, *CI-Repair-Bench*, arXiv:2604.27148v2. https://arxiv.org/abs/2604.27148 ；HTML https://arxiv.org/html/2604.27148v2
- [R5] ci-benchmark-user/ci-repair-bench. https://huggingface.co/datasets/ci-benchmark-user/ci-repair-bench ；parquet https://huggingface.co/datasets/ci-benchmark-user/ci-repair-bench/resolve/refs%2Fconvert%2Fparquet/default/train/0000.parquet
- [R5s] datasets-server 统计接口. https://datasets-server.huggingface.co/statistics?dataset=ci-benchmark-user/ci-repair-bench&config=default&split=train ；https://datasets-server.huggingface.co/statistics?dataset=JetBrains-Research/lca-ci-builds-repair&config=default&split=test
- [R6] CI-REPAIR-BENCH 代码仓库. https://github.com/RabeyaMuna/CI-REPAIR-BENCH
- [R7] Saavedra et al., *GitBug-Actions*, arXiv:2310.15642. https://arxiv.org/html/2310.15642
- [R8] gitbugactions/gitbugactions（MIT）. https://github.com/gitbugactions/gitbugactions
- [R9] gitbugactions/act. https://github.com/gitbugactions/act
- [R10] *GitBug-Java*, arXiv:2402.02961v2 (MSR '24). https://arxiv.org/html/2402.02961v2 ；https://github.com/gitbugactions/gitbug-java
- [R11] Qin, *LogDx-CI*, arXiv:2605.28876. https://arxiv.org/html/2605.28876
- [R12] eyuansu71/logdx-ci. https://huggingface.co/datasets/eyuansu71/logdx-ci ；https://github.com/eyuansu62/LogDx
- [R13] LogDx `docs/evaluation/diagnosis_eval_v1.md`. https://github.com/eyuansu62/LogDx/blob/HEAD/docs/evaluation/diagnosis_eval_v1.md
- [R14] Muna et al., *RETRACE*, arXiv:2610.04658. https://arxiv.org/html/2610.04658
- [R15] Fu et al., *PhantomRun*, arXiv:2602.20284. https://arxiv.org/html/2602.20284v1
- [R16] Li et al., *ComBench*, arXiv:2603.27333. https://arxiv.org/html/2603.27333v1
- [R17] nektos/act. https://github.com/nektos/act
- [R18] act 文档：Unsupported functionality. https://nektosact.com/not_supported.html
- [R19] act 文档：Runners. https://nektosact.com/usage/runners.html
- [R20] nektos/act PR #1949. https://github.com/nektos/act/pull/1949
- [R21] nektos/act Releases. https://github.com/nektos/act/releases
- [R22] Son et al., *Automating Android Build Repair*, arXiv:2510.08640v3. https://arxiv.org/html/2510.08640v3
- [R23] Ge, Zhang, *Understanding and Detecting Flaky Builds in GitHub Actions*, arXiv:2602.02307. https://arxiv.org/html/2602.02307v1 ；https://flaky-build.github.io/
- [R24] Aïdasso et al., *On the Diagnosis of Flaky Job Failures*, arXiv:2501.04976. https://arxiv.org/abs/2501.04976
- [R25] *EvilGenie*, arXiv:2511.21654. https://arxiv.org/html/2511.21654v1 ；https://github.com/JonathanGabor/EvilGenie
- [R26] Zhong, Raghunathan, Carlini, *ImpossibleBench*, arXiv:2510.20270. https://arxiv.org/abs/2510.20270 ；https://github.com/safety-research/impossiblebench
- [R27] Chen et al., *SWE-Exp*, arXiv:2507.23361. https://arxiv.org/abs/2507.23361
- [R28] GitHub Docs，Actions billing. https://docs.github.com/en/billing/concepts/product-billing/github-actions
- [R29] GitHub Docs，日志与工件保留期. https://docs.github.com/en/organizations/managing-organization-settings/configuring-the-retention-period-for-github-actions-artifacts-and-logs-in-your-organization
- [R30] GitHub Docs，Re-running workflows and jobs. https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs
- [R31] GitHub Docs，Security hardening. https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions
- [R32] GitHub Docs，Events that trigger workflows. https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
- [R33] GitHub REST API，Workflow runs. https://docs.github.com/en/rest/actions/workflow-runs
- [R34] Tomassi et al., *BugSwarm: Mining and Continuously Growing a Dataset of Reproducible Failures and Fixes*, ICSE 2019, arXiv:1903.06725. https://arxiv.org/abs/1903.06725
- [R35] BugSwarm/bugswarm（README）. https://github.com/BugSwarm/bugswarm ；https://www.bugswarm.org/
- [R36] Durieux, Abreu, *Critical Review of BugSwarm for Fault Localization and Program Repair*, arXiv:1905.09375. https://arxiv.org/abs/1905.09375
- [R37] Zhu, Guan, Furth, Rubio-González, *ActionsRemaker: Reproducing GitHub Actions*, ICSE-Companion 2023, DOI 10.1109/ICSE-Companion58688.2023.00015. https://web.cs.ucdavis.edu/~rubio/includes/icse23-demo.pdf ；https://github.com/bugswarm/actions-remaker
- [R38] Moriconi, Durieux, Falleri, Troncy, Francillon, *GHALogs: Large-Scale Dataset of GitHub Actions Runs*, MSR 2025 Data and Tool Showcase. https://s3.eurecom.fr/docs/msr25_moriconi.pdf ；https://zenodo.org/records/10154920
- [R39] Zan et al., *Multi-SWE-bench: A Multilingual Benchmark for Issue Resolving*, arXiv:2504.02605. https://arxiv.org/html/2504.02605v1 ；https://huggingface.co/datasets/ByteDance-Seed/Multi-SWE-bench
- [R40] *SWE-PolyBench*, arXiv:2504.08703. https://arxiv.org/html/2504.08703v1 ；https://huggingface.co/datasets/AmazonScience/SWE-PolyBench
- [R41] Mu et al., *ExpeRepair: Dual-Memory Enhanced LLM-based Repository-Level Program Repair*, arXiv:2506.10484. https://arxiv.org/html/2506.10484v1 ；https://github.com/ExpeRepair/ExpeRepair
- [R42] 本项目内部审核：`Research/02-audit.md`（2026-11-28）。

---

## 7. 修订记录

本轮依据 `Research/02-audit.md` §4.1（必须修正 10 项）和 §4.2（建议修正）修订。每一项都先对照一手来源核实后才采纳：**10 项必改全部解决，没有提出异议**。只有一处结论与审核员略有不同（第 4 项的功效数字），差别在于量级上的细化，不是反驳。

| # | 审核要求 | 我的核实 | 修订方式 |
|---|---|---|---|
| 1 | GitBug-Java 重复运行 55 → 5 次 | 查看 [R10] HTML 源码：该数字是 `<math alttext="5">`，纯文本中与后面的 “5” 拼成了 “55”。**成立** | §2、§3.7、Q6 三处都改为 5 次，并说明出错原因 |
| 2 | RETRACE 消融区间与 Historical-Plan 的描述 | 由 [R14] Table 3 算出 3.5/4.7、4.4/5.1、2.0/4.0；§4.1 Baselines 原文确为 ThinkRepair 式的紧凑计划；“噪声”的说法出自 §4.2。**成立** | §3.3 改为 2.0–5.1（并附论文自己的 3.5/4.4/2.0），更正 Historical-Plan 的定义和出处 |
| 3 | 不能“采用” Flaky Builds 数据集 | [R23] §1 原文：“curated flaky failure dataset derived from 10 projects”。**成立** | 总表、§3.11、Q6 改为只参考其打标签方法；主方案改为按 `run_attempt` 自己打标签，并按 [R23] 的比例估算产量（约 73 个/万次构建） |
| 4 | 删掉“足够做按时间回放”的说法，写明规模和统计功效 | 在 CRB parquet 上复算：历史 108 / 评估 277；agno 占 21.8%，与 axolotl 合计 35.1%；agno 84 条在 64 个分支上；用全集复算 RETRACE 切分得到 157/408，规则一致。功效：我用 Connor 近似算出 n=277 时最小可检出差异为 6.5–7.5 个百分点，审核员估约 8。**成立，数字略作细化** | §1、§3.2、Q4 写明 277 条、最小可检出差异、集中度和分支分散情况；规定按仓库宏平均、分簇 bootstrap、去掉 agno 的敏感性分析、技能产量曲线 |
| 5 | LogDx-CI 的 agent 设定是差异点 (1) 的风险 | [R11] Table 5 中 raw 为 0.688，最佳 0.749。**成立** | §3.5 补上 agent 结果；E1 改为两种设定都跑，并以 `hybrid-grep-120k-rtk-tail` 为基线；价值主张改为 token、工具调用和自信错误率；在 §5 第 2 条新增这条风险 |
| 6 | 泄漏控制 | [R4] §3.1 (1) 是 “cloned and checked out to the failing commit”；[R1] Q41(a) 是 depth = 1。**成立** | Q4 新增三层泄漏控制：浅克隆并删除其他 refs、按 `commit_date` 全局排序、祖先关系分析；§5 第 3 条 |
| 7 | 防作弊规则误报校准 | 我在 565 条开发者 diff 上复算：57.3 / 18.8 / 15.0 / 5.7 / 2.5%，与审核员的数字一致（配置类 85 对 84，差异来自正则写法）。**成立** | Q5 加入校准表，规则改为分级加对比参考修复，并要求双向报告误报率和检出率 |
| 8 | CRB 使用的前置条件 | [R32] 原文确认 fork 默认不运行 workflow；LCA 来源仓库的许可见 [R1] B.6。**成立** | Q8 新增 pilot、运行次数估算、fork 启用 Actions、许可策略和 68 条许可干净子集 |
| 9 | 砍到一个月能完成的范围 | — | §1 改为三档：第一档 P0/E1/E2/E3/A1；第二档 E7/E4/E5 小规模 pilot；第三档自挖和 E6。按协调要求，多语言选项全部保留，作为分档呈现；另附周计划 |
| 10 | 补上遗漏的工作 | 读了一手来源：BugSwarm（[R34] 摘要、[R35] README）、批判性综述（[R36] 摘要）、ActionsRemaker（[R37] 全文 PDF）、GHALogs（[R38] 全文 PDF 和 Zenodo 页面）、Multi-SWE-bench（[R39] HTML）、SWE-PolyBench（[R40] HTML）、ExpeRepair（[R41] HTML）。BugSwarm 当前的工件统计没有取到（统计页返回 500） | 新增 §3.4、§3.8–3.10，总表新增 6 行；Q1 结论改为“TS/JS 没有 CI 修复对，但有日志语料和测试型基准；Java 优先考虑 BugSwarm”；Q4 点名 ExpeRepair 和 ThinkRepair；Q7 补充 ActionsRemaker；Q8 与推荐表相应更新 |

**§4.2 建议修正的处理**

| 建议 | 处理 |
|---|---|
| V1 / V2 升级为“已验证” | 已核实：68/68 重叠，且就是 `commit_date` 早于 2024-02-01 的那 68 行；565 行首条日志全部是 2026 年。已在 §3.1、§3.2、§5 第 7 条改为事实，并写明对 dossier 外部效度的影响 |
| V3 回答 fork PR 的问题 | 已对照 [R32] 原文核实，§5 第 8 条 |
| 仓库计数注明是否区分大小写 | §3.2 表格同时给出两种口径（19/385 与 20/391） |
| README 引文（F7）和更新口径（F8） | 已对照 README 第 29 行核实，并统一为 `pushed_at` 与 commit 日期两个口径（§3.6） |
| LCA 的 Q22 过滤条件 | 已核实原文，补在 §3.1 |
| LCA 难度分布 | 只核实到直方图（[0,1) 36 / [1,2) 7 / [2,3] 25），与审核员的精确分布吻合，已写入 §3.1 |
| LogChunks（§2.1 次要项） | 本轮没有阅读，作为后续补充项，未写入正文 |

### 第二轮修订（依据 `Research/02-audit.md` “复核结果”，2026-11-28）

复核结论是 10 项中 9 项已解决，第 6 项部分解决（还剩 1 项 open），另有 4 条非阻塞备注。本轮全部处理，每一条都先核实。

| 项 | 审核要求 | 我的核实 | 修订方式 |
|---|---|---|---|
| 第 6 项（open） | 开发者修复的可用时间应取 `sha_success` 的 committer date，且必须早于目标 `sha_fail` 的时间；并注明 `commit_date` 是 author date，rebase 后可能与 committer date 不同 | 用 GitHub API 抽查 8 条：`commit_date` 8/8 等于 `sha_fail` 的 author date；cloud-init 那条的 committer date 晚约 19 小时；上游实例的修复晚 2 分钟到约 20 小时。**成立。另有新发现**：作者 fork 行抽样的 15 条 `sha_success`（加上另外 3 条）committer date 全部在 2026 年，上游行抽样的 15 条在 2023–2025 年。也就是说，fork 行的 `sha_success` 是 CRB 重新构造的提交，时间不能代表开发者修复 | Q4 泄漏控制第 2 条重写：分别定义目标时间点、Noema 在线技能的可用时间、开发者修复的可用时间（`sha_success` 的 committer date，经 GitHub API 补齐）；fork 行要么找回上游原始修复，要么从开发者修复臂中排除；RETRACE 切分对照要报告违规配对数，以及剔除后的结果。§5 第 3 条、第 10 条相应更新 |
| 备注 1 | 统一 MDE 的说法 | §1 原来写“约 7–8”，与 Q4、§5 不一致 | 全文统一为 6.5–7.5 个百分点，并注明这是假设实例独立时的乐观下界（§1、Q4、§5 第 4 条） |
| 备注 2 | SWE-PolyBench 和 Multi-SWE-bench 的“最佳结果”混用了不同 agent | 与 [R39] Table 4、[R40] Table 3 核对一致 | 总表、§3.10、Q2 都注明是各列分别取最大值，并写出每列对应的 agent 和模型组合 |
| 备注 3 | 许可干净子集应使用 LCA 自己的 68 条，CRB 只用于对齐 ID | 同意：CRB 版本的日志是重放生成的，且 CRB 没有许可 | Q8 第 3 条改为使用 LCA HF `default` 的 68 条，CRB 只用 `sha_fail` 对齐；并注明 LCA 日志按论文描述是原始日志，但没有时间戳，无法逐条核实 |
| 备注 4 | 补上 ExpeRepair 的验证阶段 | [R41] §3.2.3 与 App. A.1 原文：生成 3 个验证测试、4 个增强补丁，由 DeepSeek-R1 评审 | §2 总表、§3.4、Q4 表格都已补充，并说明它的验证完全依赖 LLM，不依赖真实 CI |
