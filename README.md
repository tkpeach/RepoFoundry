# RepoFoundry

> **面向软件仓库的轻量级、插件式 AI Native 辅助开发基础设施**  
> 独立于 Agent Harness，帮助团队与 AI Agent 建立可追溯的开发记忆、确定性的验证门禁与零损耗的跨会话交接。

---

## RepoFoundry 在项目中做什么

现代 AI 辅助开发中，模型经常面临上下文窗口丢失、测试未跑先谎报完成、换人/换会话难以接手等痛点。RepoFoundry 通过轻量级项目配置与 CLI 接口，为仓库提供确定性事实层：

- **保留可追溯的开发上下文**：用 Work 和 Checkpoint 记录进度、验证范围、真实测试证据和未解决事项。后续会话随时恢复，交接时一键生成精美自包含的离线 HTML 报告。
- **确立严格的质量验收门禁**：设立任务专属验收条件（Criteria）。只有记录了当前条件下的 `passed` 验证事实并提供明确理由，才允许关闭任务，杜绝“未测先结”。
- **按需组合插件与团队规范**：学习（Learning）、工程交付（Delivery）和原型探索可选用相应框架插件，也可无缝载入项目私有工作流与注解规则。
- **数据与事实完全归属项目**：以 Git 工作树和接入项目实际使用的测试工具为唯一事实来源，SQLite 事件存储与证据文件完全由项目本地掌控。

---

## 核心开发生命周期

RepoFoundry 将任务组织为一个严密、自闭环的质量追踪链条：

```text
 ┌──────────────┐      ┌─────────────────┐      ┌──────────────────┐
 │  work open   │ ───> │  work criteria  │ ───> │ work checkpoint  │
 │  立项开启工作 │      │ 明确验收门禁条件 │      │ 验证存证与进度打卡│
 └──────────────┘      └─────────────────┘      └────────┬─────────┘
                                                         │ (循环推进)
                                                         ▼
 ┌──────────────┐      ┌─────────────────┐      ┌──────────────────┐
 │  work close  │ <─── │  report handoff │ <─── │   work resume    │
 │  安全验收关闭 │      │ 导出离线交接报告 │      │ 跨会话一键恢复环境│
 └──────────────┘      └─────────────────┘      └──────────────────┘
```

---

## 角色化接入导航 (Role-based Navigation)

为了让接入项目的所有人（人类与 Agent）都能轻松上手与顺畅沟通，请按你的角色查看对应指引：

| 你的角色 | 关注重点 | 推荐入口 |
| :--- | :--- | :--- |
| **🚀 新手工程师 / 开发者** | 3分钟内将现有项目接入，掌握开工、打卡与交接 | [3分钟快速上手指南](docs/guides/quickstart.md) · [命令速查表](docs/guides/cheatsheet.md) |
| **📐 架构师 / 技术主管** | 统一团队工程规范、设计验证门禁、审查技术复盘 | [团队协作最佳实践](docs/guides/team-collaboration.md) · [开箱即用模板库](docs/guides/templates.md) |
| **🤖 AI Agent (Claude/Cursor/Copilot)** | 遵循上下文发现、门禁执行与交接生成准则 | [AI Agent 接入与提示词全景指南](docs/guides/agent-integration.md) |
| **🔍 代码审查者 / QA 测试** | 依据离线报告核查客观测试证据，避免口头承诺 | [历史查询与离线报告](docs/guides/history-and-reports.md) · [交接简报模板](examples/templates/collaboration/handoff-brief.md) |
| **📚 学习攻关 / 算法探索者** | 使用 Learning Profile 进行刻意练习与启发式推理 | [学习专题接入指南](docs/guides/learning-topic.md) · [学习专题示例](examples/learning-topic/) |

---

## 3 分钟极速接入

1. **纳管 Git**：接入项目须纳入 Git 版本控制。全新项目运行 `git init`，已有项目沿用现有仓库。
2. **准备 README**：在接入项目根目录创建或补充 `README.md`，写明项目用途、开始方式、运行验证命令与主要资料入口。
3. **安装依赖**：安装 RepoFoundry wheel 包（如 `python -m pip install repofoundry` 或指定 wheel 路径）。
4. **添加配置**：在项目根目录创建 `.foundation/project.yaml`（可直接使用 [自动化测试模板](examples/templates/manifests/automated-ci.yaml) 或 [极简人工验证模板](examples/templates/manifests/minimal-manual.yaml)）：

   ```yaml
   protocol_version: "0.1"
   event_store: .foundation/events.sqlite3
   capabilities: [work, checkpoint]
   verification:
     kind: automated
     description: 运行自动化测试套件确保所有用例通过
     command: pytest
   recording_policy: advisory
   ```

5. **校验与发现**：在接入项目根目录下执行以下命令验证环境：

   ```sh
   repofoundry doctor .
   repofoundry plugins resolve-work --project .
   repofoundry codex-entry
   ```

`doctor` 诊断配置合法性；`plugins resolve-work` 解析生效的框架与项目插件；`codex-entry` 输出供项目 `AGENTS.md` 采纳的指引。

---

## 开箱即用资源与模板体系

我们在 [`examples/templates/`](examples/templates/README.md) 准备了丰富的开箱即用资源，帮助团队和项目开箱即用：

- **Manifest 配置预设**：[极简人工验证](examples/templates/manifests/minimal-manual.yaml) · [标准自动化CI](examples/templates/manifests/automated-ci.yaml) · [严格工程交付](examples/templates/manifests/delivery-profile.yaml) · [学习专题配置](examples/templates/manifests/learning-topic.yaml)
- **项目插件脚手架**：[PLUGIN.md 规范脚手架](examples/templates/plugins/PLUGIN.md)（含元数据与 Checkpoint 自动化注解扩展点）
- **团队协作与沟通模板**：[任务立项卡](examples/templates/collaboration/work-definition.md) · [跨会话交接简报](examples/templates/collaboration/handoff-brief.md) · [技术复盘模板](examples/templates/collaboration/retro-review.md)
- **主流 AI Agent 规则**：[通用 AGENTS.md](examples/templates/agents/AGENTS.md) · [Cursor 规则](examples/templates/agents/cursorrules.md) · [Claude Code 准则](examples/templates/agents/claude.md) · [Copilot 指令](examples/templates/agents/copilot-instructions.md)

---

## 常用接口一览

| 接口 | 核心用途 |
| :--- | :--- |
| **`repofoundry` CLI** | 检查配置、立项开工、打卡存证、恢复上下文、生成离线报告与事件导入导出。使用 `--help` 查参数。 |
| **`.foundation/project.yaml`** | 声明基础工作能力、验证方式（automated/manual）、事件存储路径，以及可选 Profiles 和项目插件目录。 |
| **`PLUGIN.md`** | 项目私有插件入口或框架内置插件规范。通过 `plugins resolve-work` 发现生效的入口文件路径。 |
| **Schema 与标准输出** | 使用 `repofoundry schema project\|work\|event\|experience` 获取 JSON Schema。支持输出 JSON、JSONL 或离线 HTML。 |
| **离线 HTML 报告** | 内置现代化无外部 CDN 依赖样式的离线网页：`report handoff`（交接）、`report timeline`（时间线）、`report review`（复盘）。 |

---

## 完整文档与指南索引

### 🚀 新手上路与协作实战
- [3 分钟快速上手指南](docs/guides/quickstart.md) —— 从 0 到 1 的极简入门闭环
- [CLI 命令与工作流速查表](docs/guides/cheatsheet.md) —— 高频场景卡片与排障指南
- [团队协作与多角色沟通最佳实践](docs/guides/team-collaboration.md) —— 消除异步沟通损耗与审查凭据
- [AI Agent 接入与提示词全景指南](docs/guides/agent-integration.md) —— Cursor/Claude/Copilot 配置与行为树
- [开箱即用模板库指引](docs/guides/templates.md) —— 模板选型与字段详解

### 📖 机制深入与进阶指南
- [Work、Manifest 与事件交换](docs/guides/work-and-events.md) —— 核心事件流、参数规范与 JSONL 导入导出
- [跨会话续接与交接](docs/guides/context-and-handoff.md) —— Context 重建机制与模型上下文的边界
- [历史查询与离线报告](docs/guides/history-and-reports.md) —— SQLite 只读查询、分页预算与离线报告结构
- [项目插件与入口契约](docs/guides/plugins.md) —— 自定义插件、依赖解析与 Checkpoint 注解
- [Profiles、插件候选与经验共享](docs/guides/profiles-and-sharing.md) —— Profile 扩展与跨项目经验沉淀
- [学习专题接入指南](docs/guides/learning-topic.md) —— 独立推理、题目模板与教学材料组织
- [接入示例总览](examples/README.md) —— C++、Python、学习专题与插件示例
