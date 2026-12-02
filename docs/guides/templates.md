# 开箱即用模板库指引 (Templates Reference)

为了让接入项目能够零门槛、高质量地融入 RepoFoundry 工作流，我们在仓库中提供了四大类开箱即用的预设模板。本指引详细介绍各模板的结构、选型依据与复制即用的方法。

所有模板源码均位于 [`examples/templates/`](../../examples/templates/)。

---

## 一、项目 Manifest 配置模板 (`manifests/`)

接入项目的根目录需要一个 `.foundation/project.yaml` 声明基础能力与验证方式。

### 1. 极简人工验证配置 [`minimal-manual.yaml`](../../examples/templates/manifests/minimal-manual.yaml)
**适用场景**：原型验证、独立探索、无自动化单测的临时项目、文档编写等。
```yaml
protocol_version: "0.1"
event_store: .foundation/events.sqlite3
capabilities: [work, checkpoint]
verification:
  kind: manual
  description: 人工审查运行结果、代码变更与关键日志，并在 Checkpoint 中记录验证范围与观察事实
recording_policy: advisory
```

### 2. 标准自动化测试配置 [`automated-ci.yaml`](../../examples/templates/manifests/automated-ci.yaml)
**适用场景**：拥有自动化单元测试套件（pytest、jest、vitest、cargo test、go test 等）的常规工程项目。
```yaml
protocol_version: "0.1"
event_store: .foundation/events.sqlite3
capabilities: [work, checkpoint]
verification:
  kind: automated
  description: 运行自动化测试套件确保所有用例通过且无回归
  command: python -m pytest   # 根据项目修改，如 npm test 或 cargo test
recording_policy: advisory
```

### 3. 严格工程交付配置 [`delivery-profile.yaml`](../../examples/templates/manifests/delivery-profile.yaml)
**适用场景**：团队协作严密、对验收标准与交接存证有高要求的交付项目。启用框架内置的 `delivery` Profile。
```yaml
protocol_version: "0.1"
event_store: .foundation/events.sqlite3
capabilities: [work, checkpoint]
profiles: [delivery]
verification:
  kind: automated
  description: 运行全量测试套件、Lint 校验与构建检查
  command: npm test
recording_policy: advisory
```

### 4. 学习与探索配置 [`learning-topic.yaml`](../../examples/templates/manifests/learning-topic.yaml)
**适用场景**：技术难点攻关、概念探究、算法刷题或专题知识学习。启用框架内置的 `learning` Profile。
```yaml
protocol_version: "0.1"
event_store: .foundation/events.sqlite3
capabilities: [work, checkpoint]
profiles: [learning]
verification:
  kind: manual
  description: 对照学习目标、测试样例与独立解题记录，复验技术机理并核实笔记索引
recording_policy: advisory
```

---

## 二、项目插件脚手架模板 (`plugins/`)

项目可以在 `.foundation/plugins/<plugin-name>/PLUGIN.md` 中维护自己的私有扩展。

### 插件脚手架 [`plugins/PLUGIN.md`](../../examples/templates/plugins/PLUGIN.md)
包含规范的前置 YAML 元数据（契约版本、依赖、能力声明）与 Checkpoint 自动化注解扩展点：

```markdown
---
name: custom-workflow
description: 接入项目自定义开发工作流与检查点指引模板
contract_version: "1"
requires:
  - checkpoint
provides:
  - project-standards
contributes:
  work.checkpoint.annotate:
    - verification_status: failed
      text: 发生验证失败：请确保在本次交接报告中附上关键错误日志、复现命令及最小触发样例。
    - verification_status: blocked
      text: 任务遇到外部依赖阻塞：请在未解决事项中明确记录阻塞原因、阻碍方及预期解锁条件。
---

# 项目自定义开发规范与指引

本文件是接入项目的自定义插件入口。Agent 执行 `plugins resolve-work` 时会自动读取此处的团队指引。
```

---

## 三、团队协作与沟通模板 (`collaboration/`)

为了在人与人、人与 Agent 之间建立高效、确定的沟通桥梁，推荐在不同节点选用对应模板：

| 模板 | 文件位置 | 核心用途 |
| :--- | :--- | :--- |
| **立项与定标** | [`work-definition.md`](../../examples/templates/collaboration/work-definition.md) | 在任务启动时对齐背景、预期交付物与验收标准（Criteria） |
| **交接简报** | [`handoff-brief.md`](../../examples/templates/collaboration/handoff-brief.md) | 在交接时结构化列示进展、实测证据、未决风险与下一步指引 |
| **技术复盘** | [`retro-review.md`](../../examples/templates/collaboration/retro-review.md) | 在里程碑交付后复盘失败检查点，提炼可跨项目导出的经验 |

---

## 四、AI Agent 规则与提示词模板 (`agents/`)

针对不同的 AI 编码助手与 Harness，开箱即用的提示词配置如下：

- [`agents/AGENTS.md`](../../examples/templates/agents/AGENTS.md)：通用于绝大多数 Agent（Codex、Gemini CLI 等）的完整行为生命周期准则。
- [`agents/cursorrules.md`](../../examples/templates/agents/cursorrules.md)：适用于 Cursor 编辑器的规则配置。
- [`agents/claude.md`](../../examples/templates/agents/claude.md)：适用于 Claude Code 的项目准则。
- [`agents/copilot-instructions.md`](../../examples/templates/agents/copilot-instructions.md)：适用于 GitHub Copilot 的指令。

详细的使用方式和行为触发矩阵请参阅 [AI Agent 接入与提示词全景指南](agent-integration.md)。
