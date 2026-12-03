---
name: delivery-spec-criteria
description: Break down requirements into machine-verifiable criteria with explicit boundaries.
contract_version: "1"
requires: [delivery-guidance]
provides: [delivery-spec-criteria-guidance]
---

# 规格解构与验收门禁细化 (delivery-spec-criteria)

在工程交付中，模糊的需求是 Agent 产生逻辑漂移（Drift）与臆想完成的根源。在执行代码改动前，必须将高层需求转化为可复验的验收门禁。

## 门禁设立要求

使用 `repofoundry work criteria <WORK_ID> --text "..." --reason "..."` 时，内容应遵循以下四项清单：

1. **功能完整性 (Happy Path)**：正常入参下的预期行为、输出数据结构及性能/耗时约束。
2. **异常与防御性边界 (Error Boundaries)**：无效入参、网络断开、超时或并发冲突时的预期错误类型与恢复策略。
3. **不可触碰范围 (Non-goals & Invariants)**：明确本次任务**不做**什么，哪些接口与已有设计必须保持向后兼容。
4. **确定性检验入口 (Verifiable Entry)**：写明执行哪条命令进行验收（例如 `pytest tests/test_feature.py`）。

## 变更原则
若在开发中发现原定规格不切实际，须修改门禁并记录充分理由。底座会重置前次验证状态，防止用过期的旧结果蒙混过关。
