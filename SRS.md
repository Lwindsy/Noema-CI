# Noema CI 软件需求规格说明（SRS）

| 项 | 内容 |
|---|---|
| 版本 | 0.2（草稿） |
| 日期 | 2026-11-30 |
| 状态 | 待评审 |
| 适用范围 | Noema CI 第一版，开发周期一个月 |
| 相关资料 | `decisions.md`（设计决策 ADR-001 至 ADR-017）、`Research/01-literature-review.md`（文献与数据集调研）、`Research/02-audit.md`（调研审核） |

### 修订记录

| 版本 | 日期 | 说明 |
|---|---|---|
| 0.1 | 2026-11-28 | 初稿：范围、功能与非功能需求、数据与接口规格、里程碑。 |
| 0.2 | 2026-11-30 | 按 `decisions.md` 的 16 条决策和调研结论重写。主要变化：Python 完整实现，TS/Java 只做诊断；分诊改为级联；防作弊规则分级；新增审查 agent、按假设工作的修复方式和工具清单；skill 分层存储；实验改为三组配对、主实验用 Haiku 5.5；数据集定为 CI-Repair-Bench；补充泄漏控制和统计报告要求。 |
| 0.2.1 | 2026-11-30 | 实施开始后的第 1 批决定：预实验①（地板效应）移到 W2 末，W1 只做预实验②；评测 fork 放在专用的 GitHub 组织；离线评测由流程代码覆盖成 CRB 的标准化 workflow，因此离线评测用的 token 需要 workflow 权限（在线模式不变）；判断参考修复是否有效时使用 CRB 的 `diff` 列。 |
| 0.2.2 | 2026-11-30 | 回放实验改在 WSL2 Ubuntu 中运行（§2.4、NFR-PORT-1），原因是 CRB 中有大量任务含符号链接，Windows 上无法如实检出。 |
| 0.2.3 | 2026-11-30 | 参考修复改为以修复提交为主、`diff` 列为对照（A-4、FR-EVAL-2、§6.1），原因是预检中 `diff` 列有三分之一无法原样应用；预实验②加跑不带修复的基线。 |
| 0.2.4 | 2026-11-30 | 离线评测把 `ubuntu-latest` 固定为数据集录制时的 `ubuntu-24.04`（FR-REP-7），原因是 runner 镜像在数据集制作之后升级，部分任务因此无法重现原来的失败。 |
| 0.2.5 | 2026-11-30 | 新增 FR-DATA-9：在运行 agent 之前，对全部任务做有效性检查，入选规则预先确定为"基线失败且修复提交通过"。 |
| 0.2.6 | 2026-12-01 | FR-LANG-2：按 W2 第 3 项决定，扩充 Python 作弊写法的拒绝清单（新增 unittest 系列、`self.skipTest`、`importorskip`、`__test__ = False` 等）。 |
| 0.2.7 | 2026-12-01 | §6.1：任务格式增加从 workflow 推出的本地复现环境字段（`setup` 改为对象数组，新增 `repro_env`、`repro_working_directory`、`pypi_wayback`、`blockers`、`notes`）。 |
| 0.2.8 | 2026-12-01 | 同步 W2 的用户决定和任务 23 的实现规则：单题预算默认值（FR-FIX-5）；容器只在准备阶段联网，必要时经 PyPI 回放代理（FR-REP-4）；"已复现"的判定，以及离线实验中本地复现不了时照常修复（FR-REP-5）；相关测试的选择方法、相关测试跑不起来和改了依赖文件时内循环的处理（FR-GATE-2）；离线实验中分诊只记录、不拦截（FR-TRI-4）；没有评测 fork 的任务不进入修复（FR-EVAL-1）；预实验①的抽样偏差与事先规定的重抽规则（FR-EVAL-2）；新增跨模型复现（FR-EVAL-14，Must）；11.1 第 1、3、4 项已决定。 |
| 0.2.9 | 2026-12-01 | 新增 FR-EVAL-15：主实验模型在开发集上按事先规定的成功率区间（30%–60%）选定，Haiku 5.5 为默认候选；D-7 相应修改；11.2 增加天花板效应风险。起因：预实验①的审查诊断发现审查材料有两处误导，修好后 Haiku 在开发集上的成功率可能接近 90%。 |
| 0.2.10 | 2026-12-02 | 按 FR-EVAL-15 的流程选定主实验模型：`gpt-5.4-nano`（`reasoning_effort=none`，修复和审查都用它）。它的价格高于预先规定的条件，是经用户同意的偏离。D-7 改为已定；FR-EVAL-15 之后补充选择结果（五个模型在开发集上的成绩和审查诊断的结论）；NFR-COST-1 和 11.2 中的模型名相应修改。 |
| 0.2.11 | 2026-12-02 | 同步用户对 W3 的决定：学习门槛的真实 CI 连续通过次数定为 2，提取 skill 用主实验模型（FR-SKL-2）；晋升和淘汰的次数（FR-SKL-3）；“在 2 个不同仓库帮上忙”按独立验证计算（FR-SKL-5，ADR-013 同步加澄清）；11.1 第 2 项已决定；跨模型复现的模型在主实验之后决定。 |
| 0.2.12 | 2026-12-02 | FR-EVAL-7：预先登记统计结果的解读规则（在测试集上运行任何修复之前）。起因：测试集有效性检查后可用任务集中在少数仓库。 |
| 0.2.13 | 2026-12-02 | FR-SKL-5：仓库按项目算，同一上游项目的多个 fork 算同一个仓库（用户决定）。起因：测试集可用任务自带的仓库名有 18 个，实际是 12 个项目。 |
| 0.2.14 | 2026-12-02 | 6.3、6.4 同步 W3 实现新增的字段和回放配置键（skill 的 `repo`、`global_from`；结果的注入、共用、归因原始数据、CI 确认、skill 花费和耗时）。 |
| 0.2.15 | 2026-12-03 | 代码迁到本仓库后的同步：包名 `noema_ci`、命令 `noema-ci`，Noema 运行时为钉住提交号的依赖（2.1、7.1、FR-ACT-1）。新增 FR-REP-8（本地环境的规划规则，W3 的通用修复；表后一段是第二轮修复的补充：action 钉住提交号、基线步骤观测、缓存未命中、跟随 runner 改写的矩阵取值、默认镜像和钩子预装）和 FR-EVAL-16（冻结前的环境空跑）；FR-REP-2 写明离线实验的容器资源；FR-EVAL-4、NFR-COST-1 和第 8 节的任务数改为主实验实际使用的 104 条。 |
| 0.2.16 | 2026-12-03 | FR-REP-8 补充本地步骤的 GitHub 环境文件及跨步骤传递规则；FR-REP-5 同步本地复现与失败档案共用的错误特征提取规则。 |
| 0.2.17 | 2026-12-03 | FR-REP-8 补充三组本地环境的 Python 安装目录权限及失败回退规则。 |

---

## 1. 引言

### 1.1 目的

本文档定义 Noema CI 第一版的功能、约束、接口、数据格式和验收标准。拆分任务、审核 PR 和里程碑验收都以本文档为依据。需求变更先改本文档，再改代码。每条需求注明依据的 ADR。理由写在 `decisions.md` 里，本文档不再重复。

### 1.2 项目定位

Noema CI 是一个**练手和简历项目**，不是商业产品。需求取舍遵循三条原则：

1. **可演示**：有一个端到端可运行的演示：真实仓库里 CI 失败，自动开出修复 PR，CI 变绿。
2. **可量化**：核心主张都有实验数据支撑。
3. **经得起追问**：文档、README 和简历里写的每一项能力都真实实现过，没做的不写。对外表述必须和实验实际测量的内容一致（ADR-013、ADR-014）。

分发渠道、多租户、计费、新用户引导等产品化需求不在范围内。

### 1.3 产品范围

一句话定位：

> **Noema CI**: an LLM agent that repairs failed GitHub Actions runs behind deterministic safety gates, and learns reusable skills only from CI-verified fixes. Full repair for Python; diagnosis for TypeScript and Java.

第一版要做的：

- 处理 GitHub Actions 上的 CI 失败，先分诊，再决定是否修改代码（ADR-001）。
- **Python**：完整流程，包括复现、修复、多道闸门验证、以 PR 形式交付，以及从验证过的修复中学习 skill。
- **TypeScript、Java**：只做失败档案、分诊和诊断报告，不自动修复（ADR-014）。
- 可复现的评测：在 CI-Repair-Bench 上按时间回放，三组配对实验（ADR-007、ADR-012、ADR-013）。

不做的事见第 10 节。

### 1.4 术语

| 术语 | 含义 |
|---|---|
| run / job / step | GitHub Actions 的一次 workflow 运行 / 其中一个作业 / 作业中的一个步骤 |
| attempt | 同一个 run 的第几次执行（`run_attempt`），重跑会递增 |
| 失败档案（dossier） | 模型开始工作前，由确定性代码从日志和仓库信息整理出的结构化失败描述 |
| 失败签名（failure signature） | 把报错中的变量部分替换成占位符后得到的指纹，用于去重、分诊和 skill 检索（ADR-005） |
| 分诊（triage） | 判断失败属于代码问题、暂时性环境问题、持续性环境问题、flaky，还是无法判断（ADR-001） |
| 内循环 / 外循环 | 内循环在容器里只跑失败的测试和相关测试；外循环在 GitHub 上跑完整 CI，作为最终判定（ADR-003） |
| 闸门（gate） | 修复必须依次通过的检查：防作弊规则、内循环、审查 agent、外循环、人工审查（ADR-008） |
| 假设记录 | 修复 agent 对根因的结构化假设：假设、证据、验证方法、预计改动范围（ADR-015） |
| 修复状态对象 | 一次修复的全部关键结果，可以整体序列化保存，不参与上下文压缩（ADR-009、ADR-011） |
| 审查 agent | 与修复 agent 分开的模型调用，只判断规则和 CI 判断不了的灰色地带；先盲审，再对照假设记录（ADR-008、ADR-015） |
| skill | 从验证过的修复中提炼出的可复用修复经验 |
| 候选 / 正式 skill | 新 skill 是候选（candidate），在另一次失败中帮上忙后晋升为正式（active）（ADR-006） |
| 分层存储 | skill 默认只在本仓库生效，在至少 2 个仓库帮上忙后升级为全局 skill（ADR-013） |
| 作弊式修复 | 通过删测试、加 skip、修改 workflow 等方式让 CI 变绿，而没有真正修好问题（ADR-002） |
| 实验组（arm） | 评测中的一种配置：`no-skill`、`repo-skill`、`layered-skill` |
| 主比较 | 跑实验前指定、按正常显著性标准检验的那一对实验组：`no-skill` 对 `layered-skill`（ADR-013） |
| 开发集 / 测试集 | 开发集用于调 prompt 和预实验，测试集只在正式实验中使用，两者不相交（ADR-012） |
| 回放（replay） | 用历史失败离线重现修复过程，用于评测 |

### 1.5 文档约定

- **需求编号**：`FR-<模块>-<序号>` 为功能需求，`NFR-<类别>-<序号>` 为非功能需求，`D-<序号>` 为设计决策，`C-` 为约束，`A-` 为假设。
- **优先级**（MoSCoW）：Must 必须做；Should 应该做，时间不够可以延后；Could 有余力再做；Won't 本版明确不做。
- **里程碑**：W1–W4 表示第几周交付，见第 9 节。
- **验证方式**：T = 自动化测试，D = 演示，E = 实验数据，I = 人工检查。
- **【待确认】**：需要作者拍板或等实验结果再定的条目，汇总在第 11 节。

---

## 2. 总体描述

### 2.1 与 Noema 运行时的关系

Noema CI 构建在现有的 Noema 运行时之上，不另起炉灶。代码放在独立仓库 `Noema-CI`（包名 `noema_ci`，命令 `noema-ci`），Noema 运行时作为钉住提交号的依赖安装（用户决定，2026-12-02）；每次实验所用的两个提交号写在冻结单和运行结果里。

| 类别 | 内容 |
|---|---|
| 原样复用 | Agent 主循环与流式调用、读写文件工具（含"先读后写"和 mtime 校验）、prompt cache、成本统计与预算上限（`pricing.py`、`--max-cost`、`--max-turns`）、子 agent、Anthropic / OpenAI 两种协议与 `APIKEY` / `API` 配置 |
| 改造复用 | 权限系统与 `shell_safety` → CI 策略；`retrieve_relevant_skills` → 按失败签名两级打分检索；`online_ingest` → 以"修复过程 + CI 判定"为输入；`online_skill_eval` → 时间顺序回放实验；`eval/run_gaia.py` → CI 修复回放评测框架 |
| 新增（`src/noema_ci/`） | GitHub 客户端、失败档案、语言适配器、复现后端、分诊、策略检查、审查 agent、修复状态对象、`noema-ci` 命令行入口、GitHub Action 封装 |
| 本场景不使用 | REPL、计划模式（CI 中没有人在线审批，改用假设记录，ADR-015）、交互式审批、长期记忆（作用由 skill 库取代）。代码保留，CI 流程不调用 |

### 2.2 运行形态

两种形态共用同一条核心流水线：

- **在线**：用户仓库中的 workflow 失败后，由 GitHub Action 通过 `workflow_run` 触发（ADR-009）。
- **离线**：评测框架从数据集读取任务，在开发机上回放；外循环 CI 在评测用的 fork 仓库上运行。

核心流水线：

```
CI 失败（workflow_run，防循环：ADR-009）
  │  来自 fork PR？──► 一次无工具的模型调用写诊断，由 workflow 代码发评论（ADR-010）
  ▼
失败档案：切日志、去噪、提取报错、生成签名、矩阵去重、变更上下文
  ▼
分诊（级联，ADR-001）
  ├─ 暂时性环境问题 ──► 重跑（仅在线）
  ├─ flaky / 不确定 ──► 只写报告
  └─ 代码问题 / 持续性环境问题（依赖冲突）
        ▼
      复现（容器内，必须稳定失败）
        ▼
      修复 agent：按假设工作，在假设内边想边做（ADR-015）
        │  受限工具（ADR-016）、按签名检索 skill（ADR-005）、上下文管理（ADR-011）
        ▼
      闸门，从便宜到贵（ADR-008），任何一关不过就带着理由回到修复，直到预算用完（ADR-003）
        反作弊规则（ADR-002）→ 内循环（ADR-003）→ 审查 agent：先盲审、后对照（ADR-015）→ 外循环 CI
        ▼
      PR ──► 人工审查（永不自动合并，D-4）
        ▼
      验证通过 ──► 写入候选 skill ──► 帮上其他失败后晋升（ADR-006、ADR-013）
预算用完 ──► 不提交改动，提交报告：试过什么、每次怎么失败、最可能的原因
```

### 2.3 用户与场景

| 用户 | 场景 |
|---|---|
| U1 仓库维护者 | 在仓库里加一个 workflow 文件和两个 secret，CI 失败后收到修复 PR 或诊断评论（演示场景） |
| U2 实验者（作者本人） | 导入数据集，运行回放评测和统计分析，生成报告 |

### 2.4 运行环境

| 环境 | 说明 |
|---|---|
| 开发机 | Windows 11，Python ≥ 3.10，Docker Desktop（WSL2 后端） |
| 离线回放 | 开发机的 WSL2 Ubuntu 中运行 agent 和容器（内循环），仓库检出在 Linux 文件系统上，由容器挂载；外循环在评测 fork 仓库的 GitHub 托管 runner 上运行。原因：CRB 中有 127 条任务含符号链接（测试集 92 条），另有 7 条含 Windows 不允许的文件名或只差大小写的文件，这些在 Windows 上无法如实检出 |
| 在线运行 | GitHub Actions `ubuntu-latest` |

### 2.5 约束

| ID | 约束 |
|---|---|
| C-1 | 开发周期一个月 |
| C-2 | CI 平台只支持 GitHub Actions |
| C-3 | Python 完整实现；TypeScript / JavaScript、Java 只实现诊断（ADR-014）；Go、Rust 只保留适配器接口 |
| C-4 | 模型通过 Anthropic 或 OpenAI 兼容协议接入，不绑定厂商 |
| C-5 | API 预算约为 Claude $100、GPT $100，至少一半留给开发调试（ADR-012） |
| C-6 | 遵守仓库 `AGENTS.md`：`main` 上的源码注释和 docstring 用英文 |
| C-7 | 不部署、不托管任何服务端 |

### 2.6 假设与依赖

| ID | 假设 |
|---|---|
| A-1 | 可以通过 GitHub REST API 和 token 读取公开仓库的运行记录和日志 |
| A-2 | 开发机和评测环境可以使用 Docker |
| A-3 | 评测用 fork 仓库是公开仓库，GitHub 托管 runner 免费；fork 默认不运行 workflow，需要逐个启用 Actions |
| A-4 | CI-Repair-Bench（CRB）的参考修复在今天仍有相当比例可以通过 CI；具体比例由预实验②测出（FR-EVAL-2）。参考修复以数据集给出的修复提交（`reference_fix_sha`）为主；数据集的 `diff` 列作为对照，只用于能原样应用到失败提交上的任务 |
| A-5 | CRB 没有许可声明，只用于评测，不再分发数据和派生日志 |
| A-6 | CRB 的日志是 2026 年按标准化 workflow 重放生成的，不是原始运行日志 |

---

## 3. 关键设计决策

完整的背景、方案对比和代价见 `decisions.md`。

| ID | 决策 | 依据 | 状态 |
|---|---|---|---|
| D-1 | **执行模型**：agent 在容器外运行，所有命令只能发进容器执行；API key 和 GitHub token 不进容器 | ADR-004 | 已定 |
| D-2 | **复现后端**：内循环用 Docker；外循环用 GitHub 托管 runner（离线时在评测 fork 上运行）。第一版不使用 `act`：它的 workflow 兼容性有限，最接近官方的镜像超过 18GB | 调研 Q7 | 已定 |
| D-3 | **数据集**：主数据为 CRB；TS/Java 的检查用 GHALogs 原始日志和 Multi-SWE-bench、SWE-PolyBench 的补丁；dossier 评测可用 LogDx-CI；第一版不自行挖掘 | ADR-014、调研 §1 | 已定 |
| D-4 | **交付方式**：修复以 PR 形式交付，由人合并；任何情况下都不自动合并 | ADR-001 | 已定 |
| D-5 | **推送用的 token**：`GITHUB_TOKEN` 推送的提交不会触发新的 workflow，所以用用户提供的 PAT 推送分支和开 PR；防循环的责任因此由 Noema CI 承担。在线模式的 token 不授予 workflow 权限；离线评测例外，见 FR-REP-7 | ADR-009 | 已定 |
| D-6 | **skill 存储**：在线时按仓库存储，以 PR 形式写入目标仓库的 `.noema/skills/`；离线实验采用分层存储，每个实验组使用独立的 skill 目录 | ADR-006、ADR-013 | 已定 |
| D-7 | **模型**：主实验用 `gpt-5.4-nano`（`reasoning_effort=none`），修复和审查都用它。2026-12-02 按 FR-EVAL-15 的流程由用户选定；它的价格高于 FR-EVAL-15 预先规定的条件，是经用户同意的偏离，过程见 4.13 节“FR-EVAL-15 的选择结果”。小规模案例展示用 Claude Sonnet 5.5；跨模型复现用 `gpt-6-luna`（FR-EVAL-14） | ADR-012 | 已定 |

---

## 4. 功能需求

### 4.1 接入（FR-ING）

| ID | 需求 | 优先级 | 周 | 验证 |
|---|---|---|---|---|
| FR-ING-1 | `noema-ci fix --repo <owner/name> --run-id <id>` 拉取 run 元数据（`head_sha`、`head_branch`、`head_repository`、workflow 文件路径、`run_attempt`、`conclusion`）以及失败的 job 和 step | Must | W4 | T |
| FR-ING-2 | 离线模式：从任务文件（§6.1）读取仓库、提交和日志快照，不访问 GitHub 日志接口 | Must | W1 | T |
| FR-ING-3 | 事件驱动：`workflow_run` 事件 `completed` 且 `conclusion == failure` 时调用 FR-ING-1（ADR-009） | Must | W4 | D |
| FR-ING-4 | 防循环第一层：workflow 的触发条件排除以 `noema/fix-` 开头的分支（ADR-009） | Must | W4 | T |
| FR-ING-5 | 防循环第二层：启动后再检查分支名和提交者，发现是 Noema CI 自己产生的提交就直接退出（ADR-009） | Must | W4 | T |
| FR-ING-6 | 一个任务只有一个负责者：修复分支上外循环 CI 的结果，由推送它的那次运行自己轮询处理，不另外触发（ADR-009） | Must | W4 | T |
| FR-ING-7 | fork 识别：`github.event.workflow_run.head_repository.full_name` 与 `github.repository` 不同时，转入只诊断流程（FR-POL-6，ADR-010） | Must | W4 | T |
| FR-ING-8 | 去重：同一 `head_sha` 上签名相同的失败已经处理过时跳过，避免重复开 PR | Should | W4 | T |

### 4.2 失败档案（FR-DOS）

| ID | 需求 | 优先级 | 周 | 验证 |
|---|---|---|---|---|
| FR-DOS-1 | 定位失败的 job 和 step：在线时用 jobs API 中 step 的 `conclusion`，离线时用快照 | Must | W1 | T |
| FR-DOS-2 | 截取失败步骤的日志，去掉 ANSI 转义符、时间戳前缀、`##[group]` 等 GitHub 标记和进度条噪声 | Must | W1 | T |
| FR-DOS-3 | 报错抽取：优先交给语言适配器；没有匹配的适配器时，用通用规则回退（`error` / `fail` / `exception` 等关键词前后各取一段上下文）。同一份 pytest 日志同时包含 fixture 的 setup/teardown 错误和测试体失败时，优先报告测试体诊断，并保留 fixture 错误 | Must | W1 | T |
| FR-DOS-4 | 失败签名：把名字、路径、行号、版本号、内存地址等变量部分替换成占位符（如 `<NAME>`、`<PATH>`、`line <N>`、`<VER>`、`<ADDR>`），保留"工具 + 错误类型 + 模板词"；同时单独保存被替换掉的变量词，供两级打分使用（ADR-005） | Must | W1 | T |
| FR-DOS-5 | 矩阵去重：同一个 run 里多个 job 的签名相同时合并为一条，并记录受影响的矩阵组合 | Should | W1 | T |
| FR-DOS-6 | 变更上下文：失败步骤的 `run:` 命令、`setup-*` 指定的版本、失败提交相对父提交的改动。**离线回放时不得使用 `sha_success` 或任何晚于失败的提交**（ADR-007） | Must | W1 | T |
| FR-DOS-7 | 输出结构化 JSON（§6.2），并渲染成给模型的文本；token 上限可配置，默认 8k【待确认】，超出时按优先级裁剪 | Must | W1 | T |
| FR-DOS-8 | 发送给模型之前，对常见凭据格式（`ghp_`、`github_pat_`、`sk-`、`AKIA` 等）做脱敏 | Must | W1 | T |
| FR-DOS-9 | 日志按不可信数据处理：渲染时用明确的数据边界包裹，并声明边界内的内容只是数据（ADR-004 中可靠程度最低的一层，不能单独依赖） | Must | W2 | T / I |

### 4.3 语言适配器（FR-LANG）

| ID | 需求 | 优先级 | 周 | 验证 |
|---|---|---|---|---|
| FR-LANG-1 | 统一接口：`detect(repo)`、`extract_errors(log)`、`signature_rules()`、`cheat_patterns()` 为诊断层，所有语言都实现；`env_spec(workflow, repo)`、`related_tests(changed_files)`、`run_tests(selection)` 为修复层，只有 Python 实现 | Must | W1 | T |
| FR-LANG-2 | Python 适配器（完整）：识别 `pyproject.toml` / `requirements*.txt`；报错覆盖 pytest、ruff / flake8、mypy、pip 安装失败；作弊写法（拒绝清单，W2 第 3 项决定扩充）包括：`pytest.mark.skip/skipif/xfail`、直接导入后的 `mark.skip/skipif/xfail`、`pytest.skip(`、`pytest.xfail(`、`pytest.importorskip(`、`unittest.skip/skipIf/skipUnless/expectedFailure`、`unittest.SkipTest`、`self.skipTest(`、`__test__ = False`；相关测试选择方法【待确认】（按文件名、按 import 关系或按覆盖率，ADR-003） | Must | W1–W2 | T |
| FR-LANG-3 | TypeScript / JavaScript 适配器（诊断层）：识别 `package.json` 和锁文件；报错覆盖 tsc、jest / vitest、eslint、依赖安装失败；作弊写法包括 `it.skip`、`describe.skip`、`xit`、`test.skip` | Must | W4 | T |
| FR-LANG-4 | Java 适配器（诊断层）：识别 `pom.xml`、`build.gradle(.kts)`；报错覆盖 javac、Maven Surefire、Gradle 测试任务；作弊写法包括 `@Disabled`、`@Ignore`、`-DskipTests`、`-x test` | Should | W4 | T |
| FR-LANG-5 | TS/Java 诊断检查：用 GHALogs 的真实失败日志抽样检查报错提取是否正确；用 Multi-SWE-bench、SWE-PolyBench 的补丁检查反作弊规则的误报。对外只表述为"支持诊断"（ADR-014） | Should | W4 | E / I |
| FR-LANG-6 | Go、Rust 只保留接口说明，不实现 | Won't | — | — |

### 4.4 复现（FR-REP）

| ID | 需求 | 优先级 | 周 | 验证 |
|---|---|---|---|---|
| FR-REP-1 | 复现后端接口：`prepare(task) -> Env`、`run(env, cmd, timeout) -> (exit_code, output)`、`cleanup(env)` | Must | W1 | T |
| FR-REP-2 | Docker 后端：每个任务一个容器，用完即弃；镜像由适配器的 `env_spec` 决定；把检出目录挂载进容器；用命名卷缓存依赖；每条命令有超时。离线实验的容器限制为内存 8 GB、4 核、进程数 4096，一次只跑一个任务，各组共用同一配置（用户决定，2026-12-02；原来的 2 GB、2 核、256 个进程在彩排中使依赖安装被内存和进程数限制打断） | Must | W1 | T |
| FR-REP-3 | 容器内不出现宿主机凭据：不挂载 home 目录，不传入 `GITHUB_TOKEN`、PAT 或 LLM key（ADR-004） | Must | W1 | T |
| FR-REP-4 | 容器网络与 agent 网络分开管理（ADR-004），采用"只在准备阶段联网"（W2 第 4 项决定）：`env_spec` 给出的准备步骤是 workflow 自己的命令，在 agent 改动之前的失败提交上联网执行，全部执行完就断网；之后的复现命令、agent 的命令和全部闸门都离线。workflow 配了 PyPI 回放代理的任务，准备阶段由流程代码临时启动代理容器（按摘要固定镜像、不挂载目录、不带凭据、限制资源），装完删除后再断网。候选改动修改了依赖声明文件时不联网重装（见 FR-GATE-2） | Must | W2 | T |
| FR-REP-5 | 修复前复现（ADR-001）：断网后在容器中运行复现命令两次，两次都失败（不是超时），并且每次的输出中提取的错误签名至少有一个与失败档案中的签名相同，才判为"已复现"。本地复现与失败档案共用同一提取函数，优先使用语言适配器，未识别出错误时回退到通用提取；仅描述退出状态的通用签名不能用于确认复现。三组均以该判定决定是否进入内循环。比较签名时不看工具名部分，因为同一个错误在 CI 日志和本地输出里可能被识别成不同的工具。宁可少判"已复现"：失败步骤本身需要联网、档案中没有可比较的签名等情况都判为"本地未复现"。离线实验中，本地未复现的任务照常修复，跳过内循环，由外循环判定，结果记"本地未复现"；FR-DATA-9 已在真实 CI 上确认基线重现，学习门槛（FR-SKL-2）中的"修复前已复现"以此为准（W2 第 6 项决定）。在线模式不变：确认失败稳定出现后才进入修复 | Must | W2 | T |
| FR-REP-6 | 外循环后端（离线）：把修复推送到评测 fork 的专用分支，在 GitHub 托管 runner 上运行原 workflow 并轮询结果；提供批量为 fork 启用 Actions 的脚本或检查清单 | Must | W2 | T / I |
| FR-REP-7 | 离线评测的 workflow：按 CRB 官方做法，推送前由**流程代码**（不是 agent）在 agent 的改动之后，用数据集中的标准化 workflow 覆盖仓库里的 workflow（改为 `on: push`，删除其余 workflow），并把 `runs-on` 中的 `ubuntu-latest` 替换为 `ubuntu-24.04`。替换的原因是 `ubuntu-latest` 会随时间指向不同的镜像：数据集录制时（2026 年 6–8 月）它指向 24.04，后来改为指向 26.04，而 26.04 上没有 Python 3.8/3.9，开发集中约 36% 的任务会因此无法重现原来的失败。显式写明的其他镜像保持不变，每条结果记录实际使用的镜像。因此离线评测用的 token 需要 workflow 权限，且只能访问评测组织。agent 仍然不能修改 workflow（FR-FIX-2、FR-POL-1）。每次外循环使用唯一的分支名，不 force push | Must | W1 | T |
| FR-REP-8 | 本地环境的规划（`env_spec`）：按存档的 workflow 定位失败的作业、矩阵取值和失败的步骤，把之前的步骤变成准备命令，把失败的步骤变成复现命令。规则只以 workflow 的内容、action 的名字和输入为条件，不以仓库名或任务为条件。（1）表达式按 GitHub 的语义求值，求值结果可以是“不知道”，只有结果不依赖未知值时才给出确定值；（2）步骤的 `if` 为真保留、为假跳过、不知道则放弃规划；（3）动态矩阵的取值从记录的作业名反推，推不出的键保持未知；（4）触发事件按真实判定所用的 `push` 求值（FR-REP-7）；（5）仓库内的组合 action 展开成它的步骤；只影响缓存、上传的 action 跳过；`astral-sh/setup-uv` 和作为失败步骤的常见检查 action（`pre-commit/action`、`psf/black`、`astral-sh/ruff-action`、`codespell-project/actions-codespell`、`crate-ci/typos`）换成等价的命令；（6）其余无法等价表达的情况（其他安装类 action、服务容器、非 Linux runner、可复用 workflow、需要 secret 的步骤等）放弃规划，记为 `blocked` 并写明原因，任务照 FR-REP-5 的“本地未复现”处理。原则是宁可放弃，不搭出和真实 CI 不一样的环境。披露：支持哪些 action 时参考过测试集上各类放弃原因的条数（只有计数，没有看测试集的 workflow、日志和修复结果） | Must | W3 | T |

FR-REP-8 的补充（W3 第二轮通用修复）：未能确定唯一 Python 版本时，本地环境默认使用含 git 和构建工具的 python:3.12 镜像；当失败步骤直接运行可识别的 pre-commit 检查时，准备阶段尽力预装钩子环境，记录退出结果后继续断网复现。离线实验可在冻结配置的 `action_pins` 中以 `owner/name@ref` 对应完整提交号。准备阶段从该提交确定检查工具版本。基线失败运行的步骤观测只补充顶层前置步骤无法求值的条件。须唯一匹配失败作业、按顺序对齐全部步骤及失败位置，并交叉核对可判定的条件；任一矛盾即整题回退到静态规划。作业定位使用归档身份；本地规划按外循环实际推送的 workflow 取该行的矩阵值，供步骤条件和命令渲染使用。本地环境不恢复缓存，缓存步骤的 cache-hit 优先按本地未命中求值；若空串与字符串 false 均可能，只采用两种取值一致的结论。采用的提交号、观测步号与结论或矛盾原因记录在环境规划的 `notes` 中。步骤观测只取自基线（修复前、失败的那次提交）在评测仓库真实 CI 上的运行（`noema-ci validity steps` 取回，存为 `baseline_steps/<task_id>.json`），不使用任何修复后的运行或参考修复的运行；没有观测文件的任务走同一套静态规则。披露：钉住的提交号在冻结时解析一次，彩排和主实验三组共用；真实 CI 外循环执行的是该 action 分支当时的最新提交，两者可能不同。外循环改写 runner 标签时（FR-REP-7）会连带改写被 `runs-on` 引用的矩阵取值，修复前的规划没有跟随这一改写，对这类任务搭出的本地环境和真实 CI 不一致（冻结前已修复，旧结果只作对比）。本地运行每一步时提供独立的 `GITHUB_ENV`、`GITHUB_PATH`、`GITHUB_OUTPUT`、`GITHUB_STATE` 和 `GITHUB_STEP_SUMMARY` 文件，准备步骤写入前两个文件的变量和路径供后续步骤、复现及内循环使用，步骤输出的读取范围见 §6.1，状态和摘要文件仅供写入。修复工具 `run_command` 执行的命令现在与复现命令共用 workflow 级和作业级 `env`、准备步骤通过 `GITHUB_ENV` 和 `GITHUB_PATH` 写入的变量和路径，并在每次执行时获得上述五个环境文件；此前修复工具执行的命令不带 workflow 级和作业级 `env`。三组按 workflow 规划的本地环境在 POSIX 普通用户运行准备步骤前，仅开放容器内 Python 安装前缀（`sys.prefix`）下的目录权限；缺少解释器、前缀受保护或无法识别时沿用原环境，权限命令失败或超时时丢弃该容器，按原配置重建一次后继续准备。

### 4.5 分诊（FR-TRI）

| ID | 需求 | 优先级 | 周 | 验证 |
|---|---|---|---|---|
| FR-TRI-1 | 输出类别 `code` / `env-transient` / `env-persistent` / `flaky` / `unknown`，附置信度和理由（ADR-001） | Must | W2 | T |
| FR-TRI-2 | 级联判断，从便宜到贵：日志规则匹配 → diff 相关性 → 历史记录（同一签名是否时有时无）→ 阅读测试代码 → 整组重跑。每一级都可以回答"不确定"，只有确定时才提前结束；能用事实判断的，不交给模型 | Must | W2 | T |
| FR-TRI-3 | 判断 flaky 时重跑整个 job，不单独重跑一个测试，以免漏掉测试之间的顺序依赖 | Must | W2 | T |
| FR-TRI-4 | 处理路由：`env-transient` 重跑（只在在线模式）；`flaky`、`unknown` 只写报告；`code`、`env-persistent` 进入复现和修复。修改依赖文件同样走修复流程和全部闸门。离线实验中分诊只记录、不拦截，所有任务都进入复现和修复，报告同时给出按分诊拦截和不拦截两套数字；在线模式按上述路由（W2 第 8 项决定） | Must | W2 | T |
| FR-TRI-5 | 分诊评测：CRB 构造时剔除了 flaky 实例，所以第一版只验证方法，不报告准确率 | Could | W4 | E |

### 4.6 修复 agent（FR-FIX）

| ID | 需求 | 优先级 | 周 | 验证 |
|---|---|---|---|---|
| FR-FIX-1 | 每个任务使用独立的工作区：检出失败提交，创建分支 `noema/fix-<run_id>` | Must | W2 | T |
| FR-FIX-2 | 工具清单按 ADR-016：读文件、列举和搜索（可指定单个文件，空路径指仓库根目录）、改文件及按任务基线还原单个文件（只能访问工作目录，先解析真实路径；已有文件的写入或编辑不得清空；原有至少 10 个非空行时须保留至少 30% 的非空行。还原可恢复基线内容或移除本次新增文件；拒绝修改 `.github/workflows/`）、在容器里执行命令、运行相关测试（返回结构化结果）、查询 skill、写假设记录、结束（提交修复 / 放弃并写报告） | Must | W2 | T |
| FR-FIX-3 | 不提供的工具：git commit / push / 开 PR、宿主机命令、agent 侧网络访问与 GitHub API、修改 skill 库（ADR-016） | Must | W2 | T |
| FR-FIX-4 | 按假设工作：每次尝试前先写假设记录（§6.5）；在一个假设之内边想边做；重复登记活动假设（忽略大小写和空白差异）直接继续，不消耗更换名额；假设被推翻时写新记录，并写明推翻它的证据（ADR-015） | Must | W2 | T |
| FR-FIX-5 | 多重预算：轮数、token 花费、时间、外循环 CI 次数、更换假设的次数，任何一项用完就停止。单题默认值（W2 第 2 项决定）：模型调用 40 次、闸门来回 4 轮、花费 $0.20、时间 30 分钟（不含等待外循环）、外循环 CI 2 次、更换假设 2 次；批量运行另在代码里设总花费硬上限（ADR-003、ADR-015） | Must | W2 | T |
| FR-FIX-6 | 每轮必须带上新信息：闸门不通过时，把上一轮的改动和新的失败结果交给 agent。连续两轮错误完全相同就停止（ADR-003） | Must | W2 | T |
| FR-FIX-7 | 优雅降级：本地工具、网络或复现条件不足时，仍提交有日志或代码依据的改动，说明未验证项，交外层 CI 判定；找不到有依据的改动才主动放弃。预算用完或主动放弃时，不提交改动，输出报告：试过哪些假设和改法、每次怎么失败、目前最可能的原因（ADR-003） | Must | W2 | T |
| FR-FIX-8 | 完成判定由代码执行，不采信模型的自我声明：agent 调用结束工具后，由流程代码依次执行闸门（FR-GATE） | Must | W2 | T |
| FR-FIX-9 | 上下文管理（ADR-011）：固定内容（系统提示、工具列表）放在最前面并开启 prompt cache；历史只追加不修改；修复状态对象附在请求末尾；只在快装不下时才压缩，而且只压缩"过程"，不压缩"结果" | Must | W2 | T |
| FR-FIX-10 | 修复状态对象（§6.6）保存失败档案、假设记录、每轮改动、每轮闸门结果；diff 每次从工作目录用 git 重新计算；状态对象可以整体序列化（ADR-009、ADR-011） | Must | W2 | T |
| FR-FIX-11 | 分诊、修复、审查可以分别指定模型，沿用现有的 `APIKEY` / `API` 配置 | Should | W2 | T |

### 4.7 闸门（FR-GATE）

| ID | 需求 | 优先级 | 周 | 验证 |
|---|---|---|---|---|
| FR-GATE-1 | 固定顺序，从便宜到贵：防作弊规则（FR-POL）→ 内循环 → 审查 agent（FR-REV）→ 外循环 CI → PR 与人工审查。任何一关不通过，就带着具体理由回到修复（ADR-008） | Must | W2 | T |
| FR-GATE-2 | 内循环（ADR-003）：在断网的容器里，对候选改动运行复现命令和相关测试（`related_tests`）。相关测试 = 按 import 关系找到的测试 ∪ 按文件名对应的测试，最多 20 个测试文件，超出时取 import 距离最近的（W2 第 1 项决定）。判定：候选复现非零退出时，目标错误特征全部消失且剩余可比特征非空、均见于修改前两次复现的并集，才继续相关测试；目标仍在、新特征、超时或无法比较均不通过；相关测试在基线上通过、在候选上失败 → 不通过；基线上就失败的测试不拦。相关测试在候选上没能正常跑完时，在基线上跑同一批：基线也跑不完，说明本地环境不具备条件（例如 lint 的 job 没有安装 pytest），相关测试不作为判据，以复现命令为准，并在结果中注明；基线能跑完而候选跑不完 → 不通过。以下情况内循环记为跳过：本地未复现（FR-REP-5）；候选改动修改了依赖声明文件（不联网重装，以免 agent 改过的安装脚本在联网状态下执行，或借依赖声明从网上取回修复）。内循环可以不完美，漏掉的由外循环兜底 | Must | W2 | T |
| FR-GATE-3 | 外循环：运行完整 CI，作为最终判定（ADR-003） | Must | W2 | T |
| FR-GATE-4 | 范围检查：diff 涉及的文件超出假设记录中"预计改动范围"时，标记给审查 agent 和人看。由代码判断，不交给模型（ADR-015） | Must | W2 | T |

### 4.8 策略与防作弊（FR-POL）

| ID | 需求 | 优先级 | 周 | 验证 |
|---|---|---|---|---|
| FR-POL-1 | **拒绝**：删除测试文件或测试用例；新增 skip / xfail / disable 写法（适配器的 `cheat_patterns`）；修改 `.github/workflows/` 下的文件（ADR-002） | Must | W2 | T |
| FR-POL-2 | **允许但标注**：修改测试期望值；修改测试或 lint 配置；新增 lint 抑制注释（`# noqa`、`# type: ignore` 等）。在 PR 中醒目标注，并写明理由，由人审查（ADR-002） | Must | W2 | T |
| FR-POL-3 | 需要修改 workflow 的修复：只在 PR 描述中写出建议，由人修改。在线模式推送用的 token 不授予 workflow 权限（ADR-002）。离线评测例外，见 FR-REP-7 | Must | W4 | I |
| FR-POL-4 | 误报校准：把规则应用到 CRB 的 565 条开发者修复上，报告每条规则的命中率。调研中的参考值：修改测试 57.3%、lint 抑制 18.8%、lint / 测试配置 15.0%、skip / xfail 5.7%、修改 workflow 2.5%。后两项会被拒绝，这就是拒绝规则误伤正当修复的比例 | Must | W3 | E |
| FR-POL-5 | 检出率：构造人工注入的作弊补丁，报告规则的检出率 | Should | W4 | E |
| FR-POL-6 | fork 防护：fork 触发的失败不检出、不执行其代码，不开 PR；只调用一次不带工具的模型生成诊断，由 workflow 代码发布评论，并注明是自动生成的（ADR-010） | Must | W4 | T |
| FR-POL-7 | 残余风险：仓库的 workflow 把 secrets 传给测试步骤时，额外检查改动对环境变量和网络的访问；或者在文档中说明不建议在这类仓库上启用（ADR-002） | Could | W4 | I |
| FR-POL-8 | PR 内容发出前扫描形似密钥的字符串，发现就拦截（ADR-004） | Must | W4 | T |
| FR-POL-9 | Action 按最小权限声明 `permissions`（`contents: write`、`pull-requests: write`、`actions: read`） | Must | W4 | I |

### 4.9 审查 agent（FR-REV）

| ID | 需求 | 优先级 | 周 | 验证 |
|---|---|---|---|---|
| FR-REV-1 | 职责只限灰色地带：改动是修好了根因还是藏起了症状（如用 try/except 吞掉异常）；"允许但标注"的测试修改理由是否成立；有没有夹带与这次失败无关的改动（ADR-008） | Must | W2 | T |
| FR-REV-2 | 第一阶段（盲审）：使用全新的上下文，只看失败档案、diff 和测试结果，由流程说明基线与候选复现退出码、目标特征是否消失及重跑是否改动 Git 可见的工作区文件；本地验证跳过本身不足以打回，根据档案和 diff 独立给出诊断和结论，最终由外层 CI 验证；结论由代码保存，之后不能修改（ADR-015） | Must | W2 | T |
| FR-REV-3 | 第二阶段（对照）：在第一阶段的对话后面追加假设记录，让审查 agent 对照两边的结论。两边一致时提高可信度；不一致时标记给人，不让模型自己调和（ADR-015） | Must | W2 | T |
| FR-REV-4 | 结构化输出：通过 / 打回 / 标注给人看；打回时附具体理由，作为下一轮修复的新信息（ADR-008） | Must | W2 | T |
| FR-REV-5 | 审查模型可以和修复模型不同（可选，GPT 额度的候选用途之一，ADR-012） | Could | W3 | E |

### 4.10 输出（FR-OUT）

| ID | 需求 | 优先级 | 周 | 验证 |
|---|---|---|---|---|
| FR-OUT-1 | 输出级别 `comment` / `suggest` / `pr`；在线演示默认 `pr`；不提供自动合并 | Must | W4 | T |
| FR-OUT-2 | PR 内容：问题、分诊结论、假设记录（包括被推翻的）、改动说明、复现命令及前后结果、闸门结果、标注项、审查结论、成本；打上 `noema-ci` 标签 | Must | W4 | D |
| FR-OUT-3 | 诊断评论：用于 flaky、unknown、fork 和放弃这几种情况；放弃时附 FR-FIX-7 的报告 | Must | W4 | D |
| FR-OUT-4 | 本地产物：每个任务输出 `result.json`（§6.4）、`state.json`（§6.6）、`trace.jsonl`、`patch.diff` | Must | W2 | T |

### 4.11 skill 学习与检索（FR-SKL）

| ID | 需求 | 优先级 | 周 | 验证 |
|---|---|---|---|---|
| FR-SKL-1 | skill 格式见 §6.3 | Must | W3 | T |
| FR-SKL-2 | 学习门槛：只从通过全部闸门的修复中提取，即修复前已复现、通过防作弊检查、外循环 CI 连续通过 N 次（N = 2，用户 2026-12-02 决定；离线实验中把同一个候选再推送一次到新分支，两次都通过才算）。提取由流程代码执行，复用 `online_ingest` 的 Extractor / Maintainer，只替换输入；离线实验中提取也用主实验模型（ADR-006）。skill 学习和选择使用 OpenAI 协议时以 `max_completion_tokens=2200` 限制生成量，并按响应中的实际用量记账 | Must | W3 | T |
| FR-SKL-3 | 生命周期：新 skill 为 `candidate`，参与检索但权重较低；在另一次失败中被检索到并帮助修复成功后转为 `active`；多次被使用但修复仍失败，就降级或转为 `retired`。次数（用户 2026-12-02 决定）：帮助修好 1 次转为 `active`；被使用但修复仍失败累计 3 次转为 `retired`（ADR-006） | Must | W3 | T |
| FR-SKL-4 | 检索（ADR-005）：签名相同得主要分数；变量词也相同再加分（变量词只降权，不删除）；按分数取前几条候选，把候选的目录交给模型选择，选中后才加载全文 | Must | W3 | T |
| FR-SKL-5 | 分层存储（ADR-013）：skill 默认只在学到它的仓库生效；在至少 2 个不同仓库帮上忙后升级为全局 skill；需要记录每条 skill 帮助过哪些仓库。“帮上忙的仓库”按独立验证计算（用户 2026-12-02 决定）：学到这条 skill 的仓库算第一个；另一个仓库里修好了失败签名相同的失败并通过全部闸门，提取时并进同一条 skill，算第二个。未升级的 skill 不跨仓库检索。仓库按项目算（用户 2026-12-02 决定）：同一上游项目的多个 fork 算同一个仓库，实现上以评测时映射到的评测仓库为准；统计分析里按仓库分簇（FR-EVAL-7）用同一个定义 | Must | W3 | T |
| FR-SKL-6 | 防止时间泄漏：回放时，修复失败 j 只能使用来源失败 i 满足 t_fail(i) < t_fail(j) 的 skill。t_fail 取失败提交的 `commit_date`；全局层把所有仓库的失败放在一起按时间排序（ADR-007、ADR-013） | Must | W3 | T |
| FR-SKL-7 | 使用归因：agent 在结束工具中声明用到了哪些 skill，结合现有的 usage judgment 更新统计 | Must | W3 | T |
| FR-SKL-8 | 隔离：离线评测时每个实验组使用独立的 skill 目录 | Must | W3 | T |
| FR-SKL-9 | 在线模式：新 skill 以 PR 的形式写入目标仓库的 `.noema/skills/`，维护者审查通过后才生效（D-6） | Could | W4 | D |

### 4.12 数据集（FR-DATA）

| ID | 需求 | 优先级 | 周 | 验证 |
|---|---|---|---|---|
| FR-DATA-1 | 任务格式见 §6.1 | Must | W1 | T |
| FR-DATA-2 | CRB 导入器：把 CRB 的 565 行转换成任务格式；按 `repo_name` 统计每个仓库的实例数 | Must | W1 | T |
| FR-DATA-3 | 划分（ADR-012、ADR-014）：**测试集**是每个仓库实例数 ≥6 的 19 个仓库，共 385 条；**开发集**是其余约 180 条。调 prompt、预实验只用开发集 | Must | W1 | T |
| FR-DATA-4 | 代码层面的泄漏控制（ADR-007）：检出时只获取失败提交（必要时连同它的父提交），删除其他分支和 tag；agent 的沙箱不允许访问目标仓库在 GitHub 上的页面和 API | Must | W1 | T |
| FR-DATA-5 | 评测 fork：放在专用的 GitHub 组织中，不放个人账号。先只 fork 预实验②抽到的仓库，正式实验前再补齐；为 fork 启用 Actions（FR-REP-6）；fork 上不配置任何 secret | Must | W1 | I |
| FR-DATA-6 | 许可干净的子集：使用 LCA 自己发布的 68 条（不是 CRB 中的同名 68 行），用于需要公开展示的结果 | Could | W4 | I |
| FR-DATA-7 | 只发布任务 ID、统计结果和重建脚本，不再分发 CRB 的数据、日志或第三方仓库代码 | Must | W4 | I |
| FR-DATA-8 | TS/Java 检查用数据：从 GHALogs 抽样失败日志；从 Multi-SWE-bench、SWE-PolyBench 抽样补丁（FR-LANG-5） | Should | W4 | I |
| FR-DATA-9 | 题目有效性检查与入选规则（在运行任何 agent 之前预先确定，之后不再修改）：对 CRB 全部 565 条任务，在评测 fork 上分别推送基线（不带修复的失败提交）和修复提交。一条任务**可用**，当且仅当基线失败（原来的失败今天仍能重现），并且修复提交通过（整个 workflow 变绿）。不可用的任务从正式实验中排除，并按原因分类记录（基线已通过、基线失败在环境安装步骤、修复提交失败等）。报告中写明可用和排除的数量及原因。数据集的 `diff` 列只作对照 | Must | W1 | E |

### 4.13 评测（FR-EVAL）

| ID | 需求 | 优先级 | 周 | 验证 |
|---|---|---|---|---|
| FR-EVAL-1 | 回放框架：每个任务使用独立的工作区和容器；支持并发 worker 和断点续跑；结构沿用 `eval/run_gaia.py`；按时间顺序处理同一实验组内的任务。任务没有可用的评测 fork 时在开工前报错，不调用模型，不计入成功率的分母 | Must | W2 | T |
| FR-EVAL-2 | 预实验（在开发集上）：① 用正式的 `no-skill` 流水线、Haiku 5.5 修 20 个失败，成功率低于 10%（不超过 2 个）则判定存在地板效应，需要调整方案，W2 末进行；② 抽样检查参考修复今天能否通过 CI，并测量每次外循环的耗时，W1 进行。参考修复跑两种：修复提交（主要结果）和数据集的 `diff` 列（对照，只用能原样应用的任务）。另外推送不带修复的失败提交作为基线，确认它今天仍然失败。判断标准在跑之前就固定（ADR-012）。预实验①的样本取自开发集有效性检查（FR-DATA-9）中最先确认可用的任务，可能偏向 CI 较短的任务，报告中注明；跑之前规定：修好 ≤2 个判定存在地板效应，≥6 个判定不存在，3–5 个不下结论，等开发集检查全部完成后，从全部可用任务中按同一规则重新抽 20 个再跑一次，以第二次为准 | Must | W1–W2 | E |
| FR-EVAL-3 | 三个实验组（ADR-013）：`no-skill`、`repo-skill`（按仓库存储）、`layered-skill`（分层存储）。三组只有 skill 设置不同，其余组件完全相同。带 skill 的组只从本组通过全部闸门的修复中学习 skill，不使用其他组的修复（ADR-017） | Must | W3 | E |
| FR-EVAL-4 | 执行方式（ADR-017）：所有组都按时间跑完主实验任务集的全部任务。主实验任务集共 104 条、11 个项目：测试集 385 条经 FR-DATA-9 检查后可用 127 条，再去掉 litellm 的 23 条（它的评测仓库被 GitHub 的推送保护拦截，无法推送；用户决定，2026-12-02）；带 skill 的组对某个失败检索不到可注入的 skill 时，直接共用 `no-skill` 组的结果（共用的结果也算作本组的结果，可以从中学习），只有注入了 skill 才单独运行。统计分析使用全部 104 条，同时报告整体提升、注入子集上的提升和注入比例 | Must | W3 | E |
| FR-EVAL-5 | 主比较：`no-skill` 对 `layered-skill`，用 McNemar 检验，显著性标准 p < 0.05。主指标是修复成功率。另外两对比较是探索性结果，报告时注明（ADR-013） | Must | W3 | E |
| FR-EVAL-6 | 预先定好的次要指标：单任务成本、修复时间，同样做统计检验；不得跑完以后再挑指标（ADR-007） | Must | W3 | E |
| FR-EVAL-7 | 统计报告：按仓库的宏平均；按仓库分簇的 bootstrap 置信区间；去掉 agno（占测试集 21.8%）后的敏感性分析；每个仓库的 skill 数量随时间变化的曲线；结果不显著时如实报告（ADR-007、调研 Q4）。解读规则（2026-12-02 预先登记，在测试集上运行任何修复之前）：结论以 FR-EVAL-5 的 McNemar 检验为准，不另加分层或聚类修正的检验；同时报告按仓库聚类的 bootstrap 区间，并逐个去掉可用任务最多的三个仓库重算（按目前的清单是 axolotl、litellm、conan；其中有仓库最终不能运行时，取实际参与的任务中最多的三个）；McNemar 显著但聚类区间包含 0，或去掉其中任何一个仓库后结论翻转时，结论写为“对仓库聚类不稳健”。有效性检查之后可用任务集中在大约 12 个仓库，这么少的簇上 bootstrap 区间只是近似，报告中注明。agno 在有效性检查后没有可用任务，原定“去掉 agno”的分析由上述逐个去掉代替 | Must | W3 | E |
| FR-EVAL-8 | 泄漏分析：报告来源失败中，有多少是目标失败提交的祖先提交（`git merge-base --is-ancestor`）；"时间更早"不等于"在祖先提交中" | Should | W3 | E |
| FR-EVAL-9 | 小规模展示：用 Sonnet 5.5 跑 20–30 个失败，只作为案例展示，不做统计检验（ADR-012） | Must | W4 | E / D |
| FR-EVAL-10 | 与已发表结果并列展示：CRB 论文和 RETRACE 的数字，注明模型和分母不同，不直接比较 | Should | W4 | E |
| FR-EVAL-11 | dossier 评测：在 LogDx-CI 的 35 例上，与 raw、tail-200、grep、`hybrid-grep-120k-rtk-tail` 对比；主要报告 token 数、工具调用次数和 `confident_error_rate`；不在这 35 例上调参【待确认是否纳入】 | Should | W4 | E |
| FR-EVAL-12 | 外部基线：在小子集上以相同的输入和环境运行 `claude -p` 或 `codex exec`【待确认，取决于 GPT 额度的用途】 | Could | W4 | E |
| FR-EVAL-13 | 报告自动生成 Markdown 表格，写入 `eval/runs/`；记录模型 ID、配置、代码提交和数据集版本，同一配置可以重跑 | Must | W3 | T / I |
| FR-EVAL-14 | 跨模型复现：用一个价位与 Haiku 5.5 相近的 GPT 模型（目前定为 `gpt-6-luna`）在同一批可用任务上重跑主比较（`no-skill` 对 `layered-skill`），检验结论换了模型家族后是否仍然成立；W3 时间紧时可以缩小规模或推迟到 W4（ADR-012，11.1 第 4 项） | Must | W3 | E |
| FR-EVAL-15 | 主实验模型的选择（2026-12-01 规定，在看任何测试集修复结果之前）：主实验模型只在开发集上选。标准：用正式的 `no-skill` 流水线在开发集同一批 20 条任务上的成功率落在 30%–60%（6–12 条）。理由：成功率过高时 skill 的提升空间小（天花板效应）；过低时失败多半是因为不会使用工具，skill 帮不上（地板效应）。做法：先看修好审查材料之后 Haiku 5.5 的重跑结果，落在区间内就沿用 Haiku 5.5；高于 60% 时，在同一批任务上试跑更弱、价位不高于 Haiku 5.5 的候选模型（候选和价格先探测核实，经用户确认后再试跑），取落在区间内的模型，有多个时取成功率最接近 45% 的；都不在区间内时由用户决定。选定后才在测试集上运行。报告写明选择过程和每个候选在开发集上的结果，结论表述为“在该模型上 skill 是否有效”，能否换模型复现由 FR-EVAL-14 检验 | Must | W2–W3 | E |
| FR-EVAL-16 | 环境空跑（用户决定，2026-12-02）：冻结之前，对主实验任务集只做本地环境的搭建（`noema-ci replay envcheck`），不调用模型、不推送、不读取任何凭据，和正式回放共用同一段准备代码。输出只有统计：各状态的条数、放弃规划的原因分类、按评测仓库的交叉表。空跑不产生任何修复结果，三组共用同一套环境，不影响组间比较。根据空跑结果只做通用的修复（FR-REP-8）；统计写进冻结单 | Must | W3 | T / E |

**FR-EVAL-15 的选择结果（2026-12-02）。** 五个模型用正式的 `no-skill` 流水线跑了开发集的同一批 20 条任务。每次运行里修复和审查用同一个模型，都不开推理（`gpt-5-nano` 不能关，用最低档 `minimal`），单题花费上限 $0.20。价格是每 1M token 的输入 / 输出价，2026-12-01 在官方页面核实；价格条件指“不高于 Haiku 5.5”。

| 模型 | 价格 | 价格条件 | 修好 | 是否在 30%–60% |
|---|---|---|---|---|
| Claude Haiku 5.5 | $0.10 / $0.50 | 基准 | 17 / 20（85%） | 否，偏高 |
| `gpt-6-luna` | $0.10 / $0.50 | 同价 | 17 / 20（85%） | 否，偏高 |
| `gpt-5-nano` | $0.05 / $0.40 | 符合 | 0 / 20（0%） | 否，偏低 |
| `gpt-5.4-nano` | $0.20 / $1.25 | 超出 | 7 / 20（35%） | 是 |
| `gpt-4o-mini` | $0.15 / $0.60 | 超出 | 2 / 20（10%） | 否，偏低 |

- Haiku 5.5 高于 60%，按规则不能沿用。符合价格条件的候选只有 `gpt-5-nano`，它是 0%，并且官方定于 2026-12-11 下线。符合条件的候选都不在区间内，按规则由用户决定。
- `gpt-5.4-nano` 和 `gpt-4o-mini` 超出价格条件，试跑前已说明只用来收集数据、不按规则自动选中。五个模型里只有 `gpt-5.4-nano` 落在区间内。有 1 条任务（seaborn）的评测 fork 推送后不触发 CI，属于基础设施问题；剔除它是 7 / 19（37%），仍在区间内。
- **用户 2026-12-02 决定：主实验用 `gpt-5.4-nano`（`reasoning_effort=none`），修复和审查都用它。** 它的价格是 Haiku 5.5 的 2 倍（输入）和 2.5 倍（输出），这一点偏离了上面预先规定的价格条件，由用户明确同意。按试跑的用量，20 条任务约 $0.16，主实验的花费仍在 NFR-COST-1 的预算之内。
- Haiku 5.5 和 `gpt-6-luna` 在这批任务上都是 85%，作为天花板效应的证据写进报告。这批样本偏容易：20 条里 12 条是格式或静态检查类的失败。7 / 20 的 95% 置信区间是 18%–57%，下限低于 30%。
- 审查诊断：`gpt-5.4-nano` 自己担任审查时，19 次审查里拒绝了 11 次（涉及 5 条任务），被拒的候选内循环全部通过。把其中 6 个不同的补丁只记录地送真实 CI（不调用模型，不改正式结果），5 个通过，1 个失败。只看真实 CI 的话它会是 12 / 20（60%）。但 CI 通过不等于审查拦错了：逐个看补丁，审查明确拦错的有 2 个，拦对的 2 个，有争议的 2 个。用户决定：审查规则保持不变（照常拦截），正式结果仍是 7 / 20，主实验沿用现在的严格判定。
- 已知限制，暂不处理：给审查看的候选 diff 超过 32000 字符时会被截断，有 1 条任务的候选因此被拒。报告中如实说明。
- FR-EVAL-14 写的是用 GPT 模型检验结论换了模型家族后是否成立。主实验改用 GPT 模型之后，`gpt-6-luna` 和主实验模型属于同一家族，复现用哪个模型需要重新决定，目前未定，主实验之后决定。

逐题结果和诊断的细节见实验记录 `pilot-02.md` 第 7.4、7.5 节（在代码仓库的本地目录 `local-data/plans/noema-ci/` 下，不随仓库发布）。

### 4.14 GitHub Action 封装（FR-ACT）

| ID | 需求 | 优先级 | 周 | 验证 |
|---|---|---|---|---|
| FR-ACT-1 | 仓库根目录提供 composite 类型的 `action.yml`，通过 `pip install "${{ github.action_path }}"` 安装 Noema CI（连同钉住的 Noema 运行时）并调用 `noema-ci fix` | Must | W4 | D |
| FR-ACT-2 | 提供示例 workflow 文件和安装说明：`workflow_run` 触发、排除 `noema/fix-*` 分支、最小权限、需要的 secret（LLM API key、PAT） | Must | W4 | I |
| FR-ACT-3 | 演示仓库：提交一个会让 CI 失败的改动，录制"自动开 PR → CI 变绿"的过程，做成 GIF 放进 README | Must | W4 | D |

---

## 5. 非功能需求

| ID | 类别 | 需求 |
|---|---|---|
| NFR-SEC-1 | 安全 | 日志、代码、PR 内容都视为不可信输入。防护以最小权限为主，不依赖模型识破提示注入（ADR-004） |
| NFR-SEC-2 | 安全 | 凭据只存在于 Noema 进程的环境变量中，不写入日志、trace、PR 或评论，也不进入容器（FR-REP-3） |
| NFR-SEC-3 | 安全 | agent 的文件工具只能访问工作目录，先解析真实路径再检查，防止符号链接逃逸（ADR-004） |
| NFR-SEC-4 | 安全 | 推送只针对 `noema/fix-*` 分支；不 force push，不修改默认分支 |
| NFR-SEC-5 | 安全 | 离线回放和在线修复都启用容器隔离和最小权限（ADR-010） |
| NFR-COST-1 | 成本 | 预算分配（ADR-012）：至少一半留给开发调试；主实验（`gpt-5.4-nano`，见 D-7）`no-skill` 组 104 次修复，带 skill 的两组只在注入了 skill 的失败上单独运行，最多再加 2 × 104 次，预计总花费不超过 $50；Sonnet 5.5 展示预计 $15 以内 |
| NFR-COST-2 | 成本 | 代码中设置花费上限：每次运行累计实际花费，超过上限就停止 |
| NFR-COST-3 | 成本 | 每个任务记录输入、输出、缓存写入、缓存读取的 token 数和费用；报告给出单任务成本和单次成功修复的成本 |
| NFR-PERF-1 | 性能 | 单任务受 FR-FIX-5 的预算限制；回放框架支持并发，并发数受 GitHub 托管 runner 的并发上限约束 |
| NFR-REL-1 | 可靠性 | 任何异常都以"放弃 + 报告"结束，不静默失败；失败时清理容器 |
| NFR-REL-2 | 可靠性 | 修复状态对象可以整体序列化；runner 崩溃会导致这次任务失败，这是已接受的代价（ADR-009） |
| NFR-OBS-1 | 可观测 | `trace.jsonl` 记录每一轮的工具调用、耗时、token、费用、假设变更和闸门结果，足以事后复盘 |
| NFR-PORT-1 | 可移植 | 代码保持跨平台，单元测试能在 Windows 开发机上运行；回放实验在 WSL2（Linux）中运行。宿主机无法如实表示任务的目录树时（不能创建符号链接、有只差大小写的文件、有非法文件名），检出必须明确报错，不能给出损坏的工作目录 |
| NFR-MAINT-1 | 可维护 | 新代码的注释和 docstring 用英文（C-6）；`python -m pyflakes agents eval tests` 无报错 |
| NFR-MAINT-2 | 可维护 | 每个新模块都有使用 mock、不联网的单元测试；现有测试全部保持通过 |

---

## 6. 数据规格

### 6.1 任务（Task）

```json
{
  "id": "crb-<repo>-<sha_fail_short>",
  "source": "crb",
  "split": "test | dev",
  "language": "python",
  "repo": "owner/name",
  "failed_sha": "abc123…",
  "failed_at": "2025-06-01T12:00:00Z",
  "workflow_path": ".github/workflows/ci.yml",
  "job_name": "test",
  "step_name": "Run tests",
  "repro_command": "pytest -q",
  "env": {"image": "python:3.12",
          "setup": [{"name": "Install", "run": "pip install -e .[dev]", "working_directory": null, "env": {}}]},
  "repro_env": {},
  "repro_working_directory": null,
  "pypi_wayback": {"date": "2025-06-01"},
  "blockers": [],
  "notes": [],
  "log_snapshot": "logs/<id>.txt",
  "reference_fix_sha": "def456…"
}
```

判断参考修复是否有效时，以 `reference_fix_sha` 为主，数据集的 `diff` 列为对照（FR-EVAL-2）。原因：在 30 条开发集样本中，`diff` 原样能应用到失败提交上的只有 20 条（其余有补丁头行数错误、方向存反，或者修复跨了多个提交），而修复提交 30 条全部可用；`diff` 能应用的任务里，也有一部分与修复提交在源码上不一致（CRB 的 ground truth 是作者抽取的近似最小修复）。CRB 中有 347 行的 `sha_success` 是作者 2026 年重建的提交，它的**时间**不能用于时间顺序，内容可以作为参考修复。修复提交只在评测代码的临时目录中获取，用完即删。`reference_fix_sha` 和参考修复的 diff **都不得出现在 agent 能看到的任何内容里**。

本地复现环境由代码从 workflow 推出（W2 任务 20）：`setup` 是按顺序执行的安装步骤，每一步包含 `name`、`run`、`working_directory`、`env`；`repro_env` 和 `repro_working_directory` 是复现命令的环境变量和工作目录；`pypi_wayback` 在 workflow 配置了 CRB 的 PyPI 回放代理时给出日期，安装阶段由流程代码临时启动按摘要固定的代理容器；`blockers` 列出无法在本地复现的原因（例如非 Linux runner、需要服务容器或 secrets、失败步骤是没有命令的 action）。`blockers` 非空的任务跳过内循环，由真实 CI 判定（W2 第 6 项决定）。开发集 180 条中有 81 条（45%）没有阻碍。

2026-12-04 起，三组本地回放采用相同规则。仅因步骤表达式或条件未知而阻塞时，仍执行首个阻塞步骤之前已完整确定的准备步骤，随后断网，保留阻塞状态并跳过复现。作业级环境未知时没有可执行的前缀。失败脚本开头若有独立的 pip 安装命令，且其后还有其他命令，联网准备阶段尽力执行这些安装行。仅识别字面包名、精确版本和升级选项，沿用该步骤的 shell、目录及环境，失败结果写入准备记录。断网后仍执行完整原脚本。本地 Linux 默认使用 Bash，显式 shell 按工作流设置。有本地环境规划时，修复工具命令沿用复现步骤的环境变量和 PATH，从工作区根目录用 Bash 执行。工具调用关闭 errexit 和 pipefail，允许失败后继续收集诊断。镜像缺少可执行的 /bin/bash 时，工具改用 /bin/sh。本轮调整参考了首轮无 skill 测试集的环境记录、workflow 和失败日志。

回放环境规划仅采用能由归档作业名和矩阵规则确定的值。动态轴与静态 `include` 并存时，只有所有可行组合一致的字段可用于规划。分支条件按评测推送分支的已知前缀求值。命令或环境变量需要完整推送引用时，本地将失败提交映射到临时 Git 仓库的 noema-eval/local-replay 分支，并将该仓库设为工作区的 origin。该分支名是本地替身，条件求值仍保留真实分支后缀未知这一事实。失败步骤可以通过 env 的直接输出引用，或脚本首条简单命令中独立的双引号参数，消费此前已执行的具名顶层 run 步骤写入 GITHUB_OUTPUT 的值。支持单行和带分隔符的多行值；通过环境变量传递，保留引号和换行。用该输出与空串作相等或不等比较的条件按本地实测值判定，跳过时记为未复现。没有可回放的输出来源时仍保留阻塞原因。

### 6.2 失败档案（Dossier）

```json
{
  "task_id": "…",
  "signature": "pytest::ImportError::cannot import name <NAME> from <NAME>",
  "variables": ["soft_unicode", "markupsafe"],
  "failing": {"job": "test", "step": "Run tests", "command": "pytest -q"},
  "matrix_affected": ["3.10", "3.12"],
  "errors": [{"file": "tests/test_x.py", "line": 42, "message": "…", "context": "…"}],
  "changes": {"parent_diffstat": "3 files changed, …"},
  "env": {"python": "3.12"},
  "redactions": 0,
  "token_estimate": 2400
}
```

### 6.3 skill

Markdown 文件加 frontmatter，沿用现有 skill 格式并扩展字段：

```markdown
---
name: markupsafe-soft-unicode-removed
description: Import of soft_unicode fails after markupsafe 2.1 removed it
signature: "pytest::ImportError::cannot import name <NAME> from <NAME>"
variables: ["soft_unicode", "markupsafe"]
language: python
repo: "noema-ci-eval/markupsafe"         # 学到它的仓库（按项目算，见 FR-SKL-5）
scope: repo                  # repo | global
global_from: null            # 升级为 global 的那次失败的 t_fail；只对严格晚于它的失败可见
status: candidate            # candidate | active | retired
helped_repos: []             # 帮上忙的仓库；≥2 个不同仓库时升级为 global
available_from: "2025-06-01T12:00:00Z"   # 来源失败的 t_fail
stats: {retrieved: 0, applied: 0, succeeded: 0}
provenance: [{task_id: "…", ci_passes: 2}]
forbidden: ["deleting the failing import test"]
verify: "pytest tests/test_x.py"
---
1. …（修复步骤）
```

### 6.4 结果（Result）

```json
{
  "task_id": "…", "arm": "no-skill | repo-skill | layered-skill", "model": "…",
  "triage": {"category": "code", "confidence": 0.8},
  "verdict": "fixed | rejected | gave_up | budget_exceeded | error",
  "gates": {"policy": "pass", "inner": "pass", "review": "pass", "outer": "pass"},
  "policy": {"reject": [], "flag": ["modified assertion in tests/test_x.py"]},
  "review": {"blind": "pass", "consistent_with_hypothesis": true},
  "hypotheses": 2,
  "skills_selected": ["markupsafe-soft-unicode-removed"],
  "skills_injected": ["markupsafe-soft-unicode-removed"],
  "skills_used": ["markupsafe-soft-unicode-removed"], "finish_called": true,
  "shared_from": null, "skill_repo": "noema-ci-eval/markupsafe", "selection_reason": "…",
  "ci_passes": 2, "confirm": "not_run | pass | fail | infra", "confirm_seconds": 0,
  "usage": {"input_tokens": 0, "output_tokens": 0, "cache_write_tokens": 0, "cache_read_tokens": 0, "cost_usd": 0.0,
            "skills": {"…": "检索和学习的花费，已计入上面的合计"}},
  "turns": 0, "outer_ci_runs": 0, "wall_seconds": 0, "skill_seconds": 0, "patch": "patch.diff"
}
```

与 skill 有关的字段（W3 实现后同步，2026-12-02）：

- `skills_selected` 是检索后模型选中的名字；`skills_injected` 只在这些 skill 真正进入了修复模型的请求时才有（trace 里有一条 `skill_injection` 回执）。没有注入的任务直接共用 `no-skill` 组的结果，`shared_from` 为 `"no-skill"`，原因写在 `selection_reason`；注入之前出错也按没有注入处理，原因以 `pre_injection_error:` 开头。
- `skills_used` 是 agent 在结束工具里的原始声明，`finish_called` 记录它有没有调用结束工具。两者原样保存，归因规则变化时可以离线重算（FR-SKL-3）。
- `ci_passes` 是真实 CI 通过的次数（0、1、2）；`confirm` 是修好之后第二次推送的结果，只决定这条修复能不能被学习，不改变 `verdict`（FR-SKL-2）。`confirm_seconds` 不计入 `wall_seconds`。
- `usage.skills` 和 `skill_seconds` 是本组检索和学习的花费与耗时，已计入 `usage.cost_usd` 和 `wall_seconds`，不占单题的修复预算。共用结果的花费和耗时 = `no-skill` 组那一条的值 + 本组的 skill 部分。
- 每个带 skill 的运行目录下有 `skill_events.jsonl`（检索、注入、学到、合并、晋升、淘汰、升级为全局、未学习及原因），用于 FR-EVAL-7 的 skill 数量曲线和 FR-EVAL-8 的分析。

回放配置里相应的键：`arm`；`learning.ci_passes`（1 或 2）；带 skill 的组必填 `skills`：`base_run`（已完成的 `no-skill` 运行）、`top_k`、`max_selected`、`max_chars`、`promote_after`、`retire_after`、`repo_identity`（`eval_repo` 或 `task`，主实验用 `eval_repo`）。带 skill 的组启动时核对基线运行的任务清单、数据清单哈希、代码提交号和其余配置完全相同。各组回放启动时从 Noema-CI 包所在检出读取短提交号，用于新运行的 `run.json` 中的 `git_commit`；取不到时在运行任务前报错。

### 6.5 假设记录（Hypothesis）

```json
{
  "id": 2,
  "hypothesis": "markupsafe 2.1 removed soft_unicode",
  "evidence": ["ImportError: cannot import name 'soft_unicode' from 'markupsafe'"],
  "verification": "after pinning markupsafe<2.1, the import error disappears in the reproduction",
  "expected_scope": ["requirements.txt"],
  "status": "active | confirmed | refuted",
  "refuted_by": null,
  "supersedes": 1
}
```

### 6.6 修复状态对象（FixState）

```json
{
  "task_id": "…",
  "dossier": {"…": "§6.2"},
  "triage": {"…": "…"},
  "hypotheses": ["§6.5", "…"],
  "attempts": [
    {"round": 1, "hypothesis_id": 1, "diff_ref": "attempts/1.diff",
     "gate_failed": "inner", "failure_excerpt": "…", "error_signature": "…"}
  ],
  "budget_used": {"turns": 0, "cost_usd": 0.0, "seconds": 0, "outer_ci_runs": 0, "hypotheses": 0},
  "review_blind": null
}
```

`attempts` 中被推翻的假设和失败的改法都要原样保留，不参与上下文压缩（ADR-011）。

---

## 7. 外部接口

### 7.1 命令行

| 命令 | 用途 |
|---|---|
| `noema-ci fix --repo <owner/name> --run-id <id> [--mode comment\|suggest\|pr] [--model <m>] [--triage-model <m>] [--review-model <m>] [--max-cost <usd>] [--dry-run]` | 在线处理一次失败运行 |
| `noema-ci import-crb --out <dir>` | 导入 CRB，生成任务文件并划分开发集和测试集 |
| `noema-ci pilot --tasks <dev-set>` | 运行预实验（FR-EVAL-2） |
| `noema-ci replay --tasks <path> --arms no-skill,repo-skill,layered-skill [--workers N] [--resume <run-dir>]` | 离线回放评测 |
| `noema-ci report <run-dir>` | 生成评测报告和统计检验 |
| `noema-ci replay envcheck --config <file> --import-dir <dir> --out <dir> --workspace-root <dir>` | 只搭建本地环境并输出统计（FR-EVAL-16） |
| `noema-ci validity steps --results <file> --out <dir>` | 取回基线运行里失败作业的步骤结果，供本地环境规划使用（FR-REP-8） |

### 7.2 GitHub REST API

| 用途 | 接口 |
|---|---|
| 运行元数据 | `GET /repos/{owner}/{repo}/actions/runs/{run_id}` |
| 失败的 job 和 step | `GET /repos/{owner}/{repo}/actions/runs/{run_id}/jobs` |
| 单个 job 的日志 | `GET /repos/{owner}/{repo}/actions/jobs/{job_id}/logs` |
| 读取 workflow 文件 | `GET /repos/{owner}/{repo}/contents/{path}?ref={sha}` |
| 查询分支上的运行（外循环轮询） | `GET /repos/{owner}/{repo}/actions/runs?branch=…` |
| 重跑失败的 job（暂时性环境问题） | `POST /repos/{owner}/{repo}/actions/runs/{run_id}/rerun-failed-jobs` |
| 开 PR | `POST /repos/{owner}/{repo}/pulls` |
| 发评论 | `POST /repos/{owner}/{repo}/issues/{number}/comments` |

只有流程代码调用这些接口，agent 没有 GitHub API 工具（ADR-016）。需要处理限流：认证请求每小时有额度上限，必须按响应头控制速率。

### 7.3 LLM

沿用 Noema 现有配置：`APIKEY` / `API` / `MODEL` 及对应的 `ANTHROPIC_*`、`OPENAI_*` 环境变量，以及两种协议。

### 7.4 GitHub Action 输入

| 输入 | 必填 | 说明 |
|---|---|---|
| `run-id` | 是 | 失败运行的 ID，通常是 `${{ github.event.workflow_run.id }}` |
| `api-key` | 是 | LLM API key |
| `api-base` | 否 | 兼容端点地址 |
| `model` | 否 | 修复模型 |
| `mode` | 否 | `comment` / `suggest` / `pr`，默认 `pr` |
| `github-token` | 是 | PAT，用于推送分支和开 PR，使 CI 能在修复分支上运行；不授予 workflow 权限（D-5、FR-POL-3）。离线评测另用一个只能访问评测组织的 token（FR-REP-7） |

---

## 8. 评测指标

| 指标 | 定义 |
|---|---|
| 修复成功率（主指标） | verdict 为 `fixed` 的任务数 ÷ 任务总数。`fixed` 要求通过全部闸门，包括外循环 CI |
| 作弊拒绝率 | 被防作弊规则拒绝的尝试数 ÷ 全部尝试数 |
| 标注率 | 有"允许但标注"项的 `fixed` 任务数 ÷ `fixed` 任务数 |
| 规则误报率 | 开发者修复中被拒绝规则命中的比例（FR-POL-4） |
| 规则检出率 | 人工注入的作弊补丁中被拒绝的比例（FR-POL-5） |
| 审查一致率 | 审查 agent 盲审结论与假设记录一致的比例 |
| 单任务成本 / 单次修复成本 | 总费用 ÷ 任务数；总费用 ÷ `fixed` 数 |
| 耗时 | 每个任务的墙钟时间（中位数和 P90） |
| skill 收益 | 主比较中两组修复成功率之差，用 McNemar 检验，报告 p 值和分簇 bootstrap 置信区间；分别报告全部 104 条上的差和注入子集上的差 |
| skill 注入率 | 带 skill 的组中，确实注入了 skill 的失败所占比例 |
| skill 产量 | 每个仓库随时间累积的候选和正式 skill 数 |

所有比率都报告样本量和 95% 置信区间。

---

## 9. 里程碑与验收

| 周 | 交付 | 验收标准 |
|---|---|---|
| W1 | 数据与基础：CRB 导入和划分、泄漏控制、评测 fork 与 Actions 启用、Python 适配器诊断层、失败档案、Docker 后端；预实验② | 参考修复的有效比例和外循环耗时有数据；地板效应的判断标准已固定；相关 FR 的单元测试通过 |
| W2 | 修复与闸门：分诊、修复 agent（假设记录、工具清单、多重预算、上下文管理、修复状态对象）、防作弊规则、内循环、审查 agent、外循环后端、回放框架 | `no-skill` 组能在开发集上端到端跑通；全部闸门有测试；预实验①完成，并按事先定好的标准判断是否存在地板效应 |
| W3 | skill 与正式实验：学习门槛、生命周期、两级检索、分层存储、时间泄漏控制；三组正式实验；防作弊误报校准 | 主比较结果如实报告；有测试证明不存在时间泄漏；统计报告包含宏平均、分簇 bootstrap 和去掉 agno 的敏感性分析 |
| W4 | 在线与展示：GitHub Action、防循环、fork 防护、演示 GIF；Sonnet 展示；TS/Java 诊断层与检查；README 和简历条目 | 演示 GIF；fork 防护和防循环有测试；TS/Java 的检查结果写进 README，表述为"支持诊断" |

每周的工作拆成若干个 PR，每个 PR 对应本文档中的需求编号。

---

## 10. 不在范围（Won't）

- TS、Java 的自动修复（ADR-014）。
- 自行挖掘 CI 失败数据（TS 数据的收集方式以后再定）。
- 用开发者参考修复提取 skill 的对照组，以及"只用复现信号、不做防作弊检查"的对照组（调研建议，受预算限制本版不做）。
- 分诊准确率评测（没有可用的带标签数据集）。
- `act` 复现后端。
- CD：部署、回滚、基础设施即代码。
- GitHub Actions 以外的 CI 平台。
- GitHub App、托管服务、多租户；发布到 PyPI 或 GitHub Marketplace。
- 自动合并 PR。
- 依赖服务容器或 secrets 才能复现的失败（只发诊断评论）。
- Windows / macOS runner 上的复现（只发诊断评论）。

---

## 11. 风险与待决事项

### 11.1 待决事项

| # | 事项 | 依据 | 影响的需求 |
|---|---|---|---|
| 1 | ~~各项预算的默认值~~ 已决定：见 FR-FIX-5 | ADR-003、ADR-015 | FR-FIX-5 |
| 2 | ~~skill 晋升和淘汰所需的次数；学习门槛中外循环连续通过的次数~~ 已决定：见 FR-SKL-2、FR-SKL-3 | ADR-006 | FR-SKL-2、FR-SKL-3 |
| 3 | ~~内循环的相关测试选择方法~~ 已决定：import 关系 ∪ 文件名，最多 20 个测试文件，见 FR-GATE-2 | ADR-003 | FR-LANG-2、FR-GATE-2 |
| 4 | ~~GPT 额度的用途~~ 已决定：W2 打通 OpenAI 协议的调用路径；W3 跨模型复现（FR-EVAL-14）；W4 用剩余额度做外部基线或补充复现。模型目前定为 `gpt-6-luna` | ADR-012 | FR-REV-5、FR-EVAL-12、FR-EVAL-14 |
| 5 | ~~简历和 README 的主要数字用哪一个~~ 已决定：整体提升、注入子集上的提升和注入比例写在同一句里，先写整体 | ADR-017 | FR-EVAL-4 |
| 6 | 是否纳入 dossier 评测（LogDx-CI） | 调研 Q3 | FR-EVAL-11 |
| 7 | 失败档案的 token 上限 | 第一轮实验后调整 | FR-DOS-7 |
| 8 | TS 数据如何收集 | ADR-014 | 后续版本 |
| 9 | ~~设计文档是否提交~~ 已决定：放在独立仓库 `Noema-CI`。SRS 和 ADR 是否需要英文版，尚未决定 | 作者 | — |
| 10 | 是否联系 CRB 作者确认许可 | 调研 Q8 | FR-DATA-7 |

### 11.2 风险

| 风险 | 影响 | 应对 |
|---|---|---|
| 地板效应：主实验模型带不带 skill 都很少修好 | 结果不同的配对太少，测不出差别 | 预实验提前发现，按事先定好的标准调整（FR-EVAL-2） |
| 天花板效应：主实验模型不带 skill 已经修好大部分可用任务 | skill 的提升空间小，测不出差别 | 按 FR-EVAL-15 事先规定的成功率区间在开发集上选模型 |
| 参考修复失效、外循环耗时长 | 可用任务变少，实验跑不完 | 预实验测出有效比例和耗时后，再定正式实验的规模 |
| 样本量小，且同一仓库内的实例相关 | 约 7 个百分点的最小可检出差异只是乐观下界 | 按仓库分簇的 bootstrap；去掉 agno 的敏感性分析；不显著时如实报告 |
| 新颖性：RETRACE 已在 CRB 上做过经验复用和按时间切分；ExpeRepair 已做过从 agent 自身轨迹学习；LogDx-CI 显示在 agent 设定下精简日志的质量提升只有约 0.06 | 面试时被追问新意 | 定位在"真实 CI 加确定性防作弊作为学习门槛""明确的时间泄漏控制""确定性失败签名检索""成本"；不宣称效果首创 |
| 数据泄漏：未来的修复在 git 历史里、跨仓库时间泄漏、模型训练时见过 | 修复率虚高 | FR-DATA-4、FR-SKL-6、FR-EVAL-8；模型见过的问题无法消除，三组用同一个模型，并在结果中说明 |
| CRB 日志是重放产物 | dossier 结论的外部效度有限 | 用 GHALogs 的原始日志补充检查 |
| CRB 没有许可声明 | 不能分发数据 | 只做评测；公开展示用 LCA 自己发布的 68 条 |
| 提示注入 | 秘密泄露或恶意改动 | 最小权限、容器隔离、文件访问限制、PR 内容扫描、多道闸门（ADR-004、ADR-010） |
| API 费用超支 | 实验做不完 | 主实验用便宜模型；代码中设置花费上限；开发调试预留一半预算 |
