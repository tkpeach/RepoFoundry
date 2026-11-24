# RepoFoundry

RepoFoundry 是独立于 Agent Harness 的仓库开发辅助工具。它通过项目配置和 CLI 帮助人和 Agent 保存开发记录、跨会话接手工作，以及按需组合插件指导。项目可以沿用现有 Agent、验证工具和目录约定。

## RepoFoundry 在项目中做什么

- **保留可追溯的开发上下文。** 用 Work 和 Checkpoint 记录进度、验证范围、证据和未解决事项。后续会话可查询已保存的记录，交接时可生成离线报告。适合需要跨会话、复验或交接的工作，临时阅读和简单操作可直接进行。
- **按项目需要组合指导。** 学习、工程交付和原型探索可选用相应的框架插件，也可加入项目自己的流程和约定。Agent 从项目的 `AGENTS.md` 和 CLI 发现指导，按任务读取相关插件。项目的 Agent Harness 负责模型调用和会话管理。
- **保留项目对验证和数据的控制。** 项目决定如何运行验证、存放记录与证据，以及是否导出共享。源码现状以 Git 和工作树为准，验证结果以项目实际使用的工具为准。关闭一项 Work 时，RepoFoundry 检查是否已记录关闭理由和针对当前验证条件的通过结果。

## 接入

1. 接入项目须纳入 Git 管理。新项目在项目根目录运行 `git init`，已有 Git 项目沿用现有仓库。
2. 在接入项目根目录创建 `README.md`，写明项目用途、如何开始、如何运行或验证，以及主要资料入口。已有 README 时补充缺项。
3. 安装项目选定版本的 RepoFoundry wheel，例如 `python -m pip install PATH_TO_WHEEL`。使用项目环境中的 `repofoundry` 命令。
4. 在接入项目根目录创建 `.foundation/project.yaml`。使用下面的最小配置并按项目实际情况设置验证方式和事件库路径。

   ```yaml
   protocol_version: "0.1"
   event_store: .foundation/events.sqlite3
   capabilities: [work, checkpoint]
   verification:
     kind: manual
     description: Review the result and record the verification scope.
   recording_policy: advisory
   ```

5. 在接入项目根目录运行以下命令。维护者可按需将建议内容合入该项目自己的 `AGENTS.md`。

   ```sh
   repofoundry doctor .
   repofoundry plugins resolve-work --project .
   repofoundry codex-entry
   ```

`doctor` 检查 Manifest。插件解析显示生效的组合和各入口文件的路径。Agent 可按任务读取对应 `PLUGIN.md` 的正文，用 `repofoundry context` 查找未完成工作。Work 和其他项目命令默认使用当前目录，也可通过 `--project PATH` 指定接入项目。

## 接入项目使用的接口

| 接口 | 用途 |
| --- | --- |
| `repofoundry` CLI | 检查配置、记录与查询工作、生成报告和明确导出数据。子命令用 `--help` 查参数。 |
| `.foundation/project.yaml` | 声明工作能力、验证方式、事件库，以及可选 Profiles 和项目插件目录。 |
| `PLUGIN.md` | 项目维护自己的插件入口。框架插件指导由所安装的版本提供，路径通过 `plugins resolve-work` 发现。 |
| Schema 与输出 | 用 `schema project\|work\|event\|experience` 获取 JSON Schema。按命令使用 JSON、JSONL 或离线 HTML。 |
| `codex-entry` 输出 | 可合入项目自己 `AGENTS.md` 的建议，项目可补充自己的目录、验证和知识组织约定。 |

wheel 提供 CLI、内置插件指导和报告模板。以下指南和示例随项目源码提供，接入项目按需参考。

- [Work、Manifest 与事件交换](docs/guides/work-and-events.md)
- [跨会话续接与交接](docs/guides/context-and-handoff.md)
- [历史查询与离线报告](docs/guides/history-and-reports.md)
- [项目插件与入口契约](docs/guides/plugins.md)
- [Profiles、插件候选与经验共享](docs/guides/profiles-and-sharing.md)
- [接入示例](examples/README.md)和[学习专题接入](docs/guides/learning-topic.md)
