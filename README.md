# RepoFoundry

面向仓库、独立于 Agent Harness 的 AI 辅助开发基础设施。当前为 M0 契约与诊断原型，术语和长期需求见 [PROJECT_BRIEF.md](PROJECT_BRIEF.md)，设计见 [ARCHITECTURE.md](ARCHITECTURE.md)，进度见 [docs/MILESTONE.md](docs/MILESTONE.md)。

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

doctor 默认检查当前目录，也可接收接入项目根目录或 Manifest 文件。它仅检查配置声明，不执行接入项目的命令或验证能力真实存在。示例为契约样本，尚未接入 Work 功能。
