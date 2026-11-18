# RepoFoundry

面向仓库、独立于 Agent Harness 的 AI 辅助开发基础设施。当前为 M1 最小 Work 闭环，术语和长期需求见 [PROJECT_BRIEF.md](PROJECT_BRIEF.md)，设计见 [ARCHITECTURE.md](ARCHITECTURE.md)，进度见 [docs/MILESTONE.md](docs/MILESTONE.md)。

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
uv run repofoundry work status --project PATH
uv run repofoundry work checkpoint WORK_ID --project PATH --progress "Implementation complete" --verification not-run --scope "Tests not yet run" --evidence "git status: clean" --unresolved "Verification pending"
uv run repofoundry work close WORK_ID --project PATH
uv run repofoundry events export --project PATH > events.jsonl
uv run repofoundry events import events.jsonl --project PATH
```

验证状态只能是 `passed`、`failed`、`not-run`、`blocked` 或 `unknown`；证据引用、进度和范围由调用者提供。`status --all` 包含已关闭工作。导入以文件顺序整批提交，重复导入相同事件不会重复写入。具体边界见 [架构说明](ARCHITECTURE.md)。

完整的输入、输出、事件字段和失败场景见 [M1 观察与交互点](docs/guides/m1-interactions.md)。
