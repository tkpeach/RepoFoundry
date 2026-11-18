# 架构说明

术语定义、长期需求和路线图以 [PROJECT_BRIEF.md](PROJECT_BRIEF.md) 为准；当前状态见 [docs/MILESTONE.md](docs/MILESTONE.md)。

## 结构与数据边界

RepoFoundry 采用 CLI-first：优先通过 CLI 提供可脚本化的能力，并通过接入项目的文件提供 Agent 可发现的使用入口。核心能力应与 CLI 表现层分离；其他接口按实际需求引入。底座按接入项目根目录解析 `.foundation/project.yaml`，未来由接入项目注册和能力注册定位能力，经能力管线处理内部扩展点。接入项目保有自己的源码、工具和数据；事件记录与 Git 和验证工具各自的事实来源独立。Manifest 路径相对接入项目根目录；接入项目根目录由 `.foundation/project.yaml` 的父目录的父目录确定。M0 示例仅展示契约，不是已完成接入的完整项目。

`src/repofoundry/models.py` 定义契约；`work.py` 提供不依赖 CLI 的 Work 服务；`store.py` 实现 SQLite 事件存储和重放；`cli.py` 提供命令入口。`examples/` 是配置样本；`tests/` 包含行为和失败场景。M1 不实现插件运行时、Context、Handoff 或报告生成。

## M1 事件和 Work 设计

Manifest 的 `event_store` 可为绝对路径或相对接入项目根目录的路径。SQLite 按事件 ID 全局去重，项目 ID 划分事件流；同 ID 同内容的重试跳过，不同内容则拒绝。数据库没有项目注册表，因此不同接入项目必须自行保证项目 ID 的唯一性；共享同一路径且 ID 相同时会共享事件流。各接入项目应自行管理存储路径和备份。

事件以数据库追加序号而非客户端时间排序；`BEGIN IMMEDIATE` 将流验证和批量写入放在同一事务内。重放仅解释数据，不执行命令。事件类型和负载在写入时进行最小语义检查；暂不支持修改或删除事件、迁移旧版本、并发多机共享或跨项目批量导入。JSONL 以追加顺序导出；导入按文件顺序验证、整批提交或回滚，项目 ID 必须匹配，缺少前置事件或冲突将失败。重复导入相同事件是幂等的。

Work 当前只有 open 和 closed 状态；status 默认显示未关闭工作，可从事件重建。Checkpoint 必须包含 open 状态、进度、验证状态及范围、至少一条 Git 状态或其他适用证据引用和未解决事项（可为空）。CLI 在事务提交成功后才报告持久化成功；证据和验证由调用者提供，不自动执行或证明其真实性。事件保留来源与事实/人工判断/Agent 推断的分类；CLI 的手工输入标记为人工判断。SQLite 事务失败不会报告成功，但无法对文件系统硬件故障或用户删除数据作额外保证。

Manifest 的 `capabilities` 是声明，不证明能力已经实现；doctor 仍是只读配置诊断，不运行验证命令、不检查 Agent 入口或存储可用性。Schema 可通过 `repofoundry schema project|work|event` 导出。契约、事件负载和兼容策略仍待审查；M2 再完善上下文、恢复与交接。

## 依赖

Typer 提供 CLI；Pydantic 提供验证与 Schema；PyYAML 用于读取 YAML；pytest 用于测试；hatchling 用于构建。它们引入升级和兼容性维护成本，版本限定在主要版本内，由 uv lock 固定解析。sqlite3 是标准库，M1 使用它保存事件；Jinja2 在实际报告实现时再引入，以避免提前维护未使用依赖。
