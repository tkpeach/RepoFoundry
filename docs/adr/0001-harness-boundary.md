# ADR 0001：Harness 边界

状态：M0 提议，待审查。

RepoFoundry 通过接入项目的文件和 CLI 协作，不实现 Agent Loop、模型调用或 Session 管理，也不侵入具体 Harness。Guidance、Execution、Delegation 分离指导、确定性操作和接入项目能力调用。代价是不能保证 Agent 遵循指导；可选 CI 或接入项目的脚本可在合适场景实施门禁。
