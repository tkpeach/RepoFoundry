# 架构说明

术语定义、长期需求和路线图以 [PROJECT_BRIEF.md](PROJECT_BRIEF.md) 为准；当前状态见 [docs/MILESTONE.md](docs/MILESTONE.md)。

## 结构与数据边界

RepoFoundry 采用 CLI-first：优先通过 CLI 提供可脚本化的能力，并通过接入项目的文件提供 Agent 可发现的使用入口。核心能力应与 CLI 表现层分离；其他接口按实际需求引入。底座按接入项目根目录解析 `.foundation/project.yaml`，未来由接入项目注册和能力注册定位能力，经能力管线处理内部扩展点。接入项目保有自己的源码、工具和数据；事件记录与 Git 和验证工具各自的事实来源独立。Manifest 路径相对接入项目根目录；接入项目根目录由 `.foundation/project.yaml` 的父目录的父目录确定。M0 示例仅展示契约，不是已完成接入的完整项目。

`src/repofoundry/models.py` 是 M0 草案，分别表达 Project Manifest、Work Record 和 Development Event；事件 payload 暂未按类型细化。`cli.py` 包含只读诊断和 JSON Schema 导出。`examples/` 展示两类验证声明；`tests/` 覆盖入口和失败场景；`docs/adr/` 记录取舍。M0 不提供存储、事件重放、Work 生命周期、插件运行时或报告生成。

Manifest 的 `capabilities` 是声明，不证明 RepoFoundry 或接入项目已经实现能力。doctor 验证格式及 Work/Checkpoint 声明，不运行验证命令、不检查 Agent 入口或事件存储可用性。它不保证最低接入契约已实际履行。Work 和 Event 模型只是审查草案，尚不保证 Checkpoint 持久化、完整性、幂等性或事件语义；后续阶段须先确定这些约束。Schema 可通过 `repofoundry schema project|work|event` 导出。

## 依赖

Typer 提供 CLI；Pydantic 提供验证与 Schema；PyYAML 用于读取 YAML；pytest 用于测试；hatchling 用于构建。它们引入升级和兼容性维护成本，版本限定在主要版本内，由 uv lock 固定解析。sqlite3 是标准库，待 M1 使用；Jinja2 在实际报告实现时再引入，以避免提前维护未使用依赖。
