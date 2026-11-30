# Noema CI

Noema CI 是一个修复 GitHub Actions 失败的 LLM agent，构建在 Noema 运行时之上。修复必须先通过确定性的安全闸门，agent 只从经过 CI 验证的修复中学习可复用的 skill。Python 实现完整修复流程，TypeScript 和 Java 只做诊断。

项目目前处于设计阶段。

## 文档

| 文件 | 内容 |
|---|---|
| [`SRS.md`](SRS.md) | 软件需求规格说明：范围、功能需求、数据格式、评测指标、里程碑 |
| [`decisions.md`](decisions.md) | 设计决策记录（ADR），每条决策都写明背景、考虑过的方案、理由和代价 |
| [`Research/01-literature-review.md`](Research/01-literature-review.md) | 相关论文与数据集调研 |
| [`Research/02-audit.md`](Research/02-audit.md) | 对调研报告的独立审核 |
