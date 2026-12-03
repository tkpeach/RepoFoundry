# RepoFoundry 接入模板库 (Starter Templates)

本目录为希望接入 RepoFoundry 的新老项目提供了一站式、开箱即用的配置模板、插件脚手架、团队沟通模板与主流 AI Agent 规则定义。

---

## 模板概览

| 分类 | 模板文件 | 适用场景 |
| :--- | :--- | :--- |
| **Manifest 配置** | [`manifests/minimal-manual.yaml`](manifests/minimal-manual.yaml) | 个人项目、原型研究、脚本开发（人工审查验证） |
| | [`manifests/automated-ci.yaml`](manifests/automated-ci.yaml) | 现代工程项目（带单测/CI流水线自动化验证） |
| | [`manifests/delivery-profile.yaml`](manifests/delivery-profile.yaml) | 团队敏捷交付，严格验收与交接证据要求 |
| | [`manifests/learning-topic.yaml`](manifests/learning-topic.yaml) | 学习专题、算法攻关与深度概念探索 |
| | [`manifests/multi-profile.yaml`](manifests/multi-profile.yaml) | 组合工作模式（交付 + 学习）与自定义插件目录 |
| **项目插件脚手架** | [`plugins/PLUGIN.md`](plugins/PLUGIN.md) | 编写接入项目私有插件的规范模板，含前置元数据与扩展点注解 |
| **团队协作与沟通** | [`collaboration/work-definition.md`](collaboration/work-definition.md) | 任务立项与验收标准卡片（对齐人类与 Agent 目标） |
| | [`collaboration/handoff-brief.md`](collaboration/handoff-brief.md) | 跨人员/跨会话交接简报（包含复验指引与未解决事项） |
| | [`collaboration/retro-review.md`](collaboration/retro-review.md) | 技术复盘与经验沉淀模板（基于离线复盘报告提炼） |
| **AI Agent 提示词** | [`agents/AGENTS.md`](agents/AGENTS.md) | 面向各种通用 Agent 的全套工作准则与触发时机 |
| | [`agents/cursorrules.md`](agents/cursorrules.md) | 适用于 Cursor 的 `.cursorrules` / rules 配置 |
| | [`agents/claude.md`](agents/claude.md) | 适用于 Claude Code 的 `CLAUDE.md` 配置 |
| | [`agents/copilot-instructions.md`](agents/copilot-instructions.md) | 适用于 GitHub Copilot 的 instructions 配置 |
| **CI 自动化流水线** | [`ci/delivery-gate.yml`](ci/delivery-gate.yml) | GitHub Actions 工作流模板，通过 `verify-closed` 强制 PR 验收门禁 |

---

## 快速使用方法

### 1. 快速接入新项目
在接入项目根目录运行：
```bash
# 1. 确保 Git 初始化
git init

# 2. 复制选定的配置模板到 .foundation/project.yaml
mkdir -p .foundation
cp path/to/RepoFoundry/examples/templates/manifests/automated-ci.yaml .foundation/project.yaml

# 3. 校验配置
repofoundry doctor .
```

### 2. 配置团队 Agent
将 `examples/templates/agents/` 下对应的模板内容复制到项目根目录（如 `AGENTS.md` 或 `.cursorrules`），AI Agent 即可自动感知并在工作中遵循 RepoFoundry 最佳实践。
