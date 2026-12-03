---
name: delivery-review-brief
description: Prepare concise, high-signal handoff and pull request summaries for human review.
contract_version: "1"
requires: [delivery-guidance]
provides: [delivery-review-brief-guidance]
---

# 60 秒审查简报与交接准则 (delivery-review-brief)

当 Agent 完成编码与测试后，人类审阅者面临巨大的 Review 认知负荷。本插件指导 Agent 在生成交接（Handoff）或 PR 描述时，提炼结构化、高信噪比的审查卡片。

## 审查简报结构

生成的简报（如通过 `report pr-body` 或 `report handoff`）应包含以下核心要素：

1. **核心动机 (Why)**：本次改动要解决什么核心问题，技术方案的核心考量是什么。
2. **影响面一览 (Blast Radius)**：修改了哪些核心模块，测试用例新增了多少条。
3. **确定性验证证据 (Hard Evidence)**：真实的测试运行命令、退出码（0/1）及测试通过摘要。
4. **技术妥协与遗留风险 (Trade-offs & Unresolved Risks)**：是否有未完全覆盖的边缘情形，是否有后续待还技术债。
5. **审阅者本地复验指引 (Reviewer Repro)**：给人类审查者一条在本地工作区一键复验该功能的完整命令。
