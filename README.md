# RepoFoundry

面向仓库、独立于 Agent Harness 的 AI 辅助开发基础设施。当前为 M6 Profiles 与经验共享阶段，术语和长期需求见 [PROJECT_BRIEF.md](PROJECT_BRIEF.md)，设计见 [ARCHITECTURE.md](ARCHITECTURE.md)，进度见 [docs/MILESTONE.md](docs/MILESTONE.md)。

## 目录与归属

本仓库开发和发布 RepoFoundry；接入项目是使用该底座的独立软件项目。以下内容的归属不同：

| 路径 | 用途 |
| --- | --- |
| `pyproject.toml`、`uv.lock` | RepoFoundry 自身的 Python 包、开发依赖和锁定版本；不要求接入项目使用 uv。 |
| `src/repofoundry/` | RepoFoundry 自身的实现，包含供接入项目使用的 CLI 和契约。 |
| `tests/` | RepoFoundry 自身的测试；不是接入项目的测试套件。 |
| `README.md`、`PROJECT_BRIEF.md`、`ARCHITECTURE.md`、`docs/` | RepoFoundry 自身的使用说明、需求、架构和阶段记录。 |
| `AGENTS.md` | 在本仓库中开发 RepoFoundry 的 Agent 入口；不自动成为接入项目的入口。 |
| `examples/` | 模拟接入项目的示例配置，不是本仓库自身的接入配置；详见 [示例说明](examples/README.md)。 |
| `.gitignore`、`.venv/`、`.pytest_cache/` | 本仓库的忽略规则和本地开发生成物；后两者不属于接入契约。 |

接入项目未来在**自己的根目录**提供 `.foundation/project.yaml` 及 Agent 可发现的简短入口。示例中的 `.foundation/` 仅用于展示这一约定；本仓库当前没有声明自身为接入项目。无需把本仓库的目录结构或开发依赖复制到接入项目中。

需要 Python 3.9+ 和 uv：

```sh
uv sync
uv run repofoundry --help
uv run repofoundry doctor examples/python
uv run repofoundry schema event > event.schema.json
uv run pytest
```

doctor 默认检查当前目录，也可接收接入项目根目录或 Manifest 文件。它仅检查配置声明，不执行接入项目的命令或验证能力真实存在。示例为契约样本；运行 Work 写入命令会在示例目录创建事件存储。

## M1 Work 使用示例

以下命令中的 `PATH` 是接入项目根目录，其 Manifest 需声明 `work`、`checkpoint` 和事件存储位置。请先替换示例中的 ID 和证据；这些命令会写入该接入项目声明的 SQLite 文件。

```sh
uv run repofoundry work open "Fix issue" --project PATH
uv run repofoundry work criteria WORK_ID --project PATH --text "Review changes" --reason "Initial verification criteria"
uv run repofoundry work status --project PATH
uv run repofoundry work checkpoint WORK_ID --project PATH --progress "Review complete" --verification passed --scope "Manual review" --evidence "review record: passed"
uv run repofoundry work close WORK_ID --project PATH --reason "Review completed"
uv run repofoundry events export --project PATH > events.jsonl
uv run repofoundry events import events.jsonl --project PATH
```

验证状态只能是 `passed`、`failed`、`not-run`、`blocked` 或 `unknown`；证据引用、进度和范围由调用者提供。关闭必须提供理由，并有针对当前 Work 验证条件的通过记录；条件变更需提供理由并重新验证。`status --all` 包含已关闭工作。导入以文件顺序整批提交，重复导入相同事件不会重复写入；旧格式关闭事件的导入限制见 [架构说明](ARCHITECTURE.md)。

完整的输入、输出、事件字段和失败场景见 [M1 观察与交互点](docs/guides/m1-interactions.md)。

## M2 跨会话使用

接入项目维护者可运行 `repofoundry codex-entry` 查看建议的简短 `AGENTS.md` 内容，并自行合并到接入项目的 Agent 入口；命令不会写入或覆盖文件。这是 Advisory 指导，不强制控制 Agent。

```sh
uv run repofoundry context --project PATH
uv run repofoundry context --history --project PATH
uv run repofoundry work evidence WORK_ID --project PATH --text "Decision: keep SQLite" --kind human-judgment
uv run repofoundry work resume WORK_ID --project PATH
uv run repofoundry work handoff WORK_ID --project PATH
```

`context` 默认展示未关闭 Work 的最近记录及历史记录数量；使用 `--history` 显示历史失败和附加证据。这里指项目开发上下文，而非模型或 Harness 的会话上下文。Agent 主动读取后，输出可作为工具结果进入当前会话。`resume` 恢复指定未关闭 Work 的记录；`work handoff` 输出指定 Work（包括已关闭项）的 JSON 交接证据，两者也可使用 `--history` 查看该 Work 的历史。记录不自动证明当前工作树或验证状态。检查点可增加 `--capture-git` 采集 Git 状态作为证据；也可继续使用 `--evidence` 提供其他证据。详见 [M2 观察与交互点](docs/guides/m2-interactions.md)。

## M3 历史查询和报告

```sh
uv run repofoundry history --project PATH --work WORK_ID --type CheckpointRecorded
uv run repofoundry report timeline --project PATH --output timeline.html
uv run repofoundry report review --project PATH --work WORK_ID --output review.html
uv run repofoundry report handoff --project PATH --work WORK_ID --output handoff.html
```

查询和报告只读已有事件库，离线 HTML 报告不会覆盖已有文件。时间线和复盘展示历史记录。交接报告展示 Work 状态和最近 Checkpoint，可用 `--history` 展示历史事件。JSON 证据可通过 `work handoff` 独立读取，或用 `report handoff --embed-json` 附入报告。输入、筛选及限制见 [M3 使用说明](docs/guides/m3-interactions.md)。

## M4 插件

当前 CLI 支持项目插件入口的只读检查和内置 Work / Checkpoint 提供者解析。用法见 [插件检查](docs/guides/m4-plugins.md)，插件设计见 [ADR 0005](docs/adr/0005-plugin-runtime.md)。

## M5 接入与升级

[M5 验收记录](docs/MILESTONE.md#m5真实项目接入兼容升级与替换) 记录两个真实项目在隔离副本中的接入、兼容升级与 Work 提供者替换验证。

## M6 Profiles 与经验共享

[M6 使用说明](docs/guides/m6-profiles-and-sharing.md) 说明如何选择 Profiles、准备项目插件回流候选，以及交换带事件出处的经验总结。
