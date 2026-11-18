# 当前里程碑：M1

M1 已实现最小 Work 闭环、SQLite 事件存储与状态重建，待用户审查；M2 尚未开始。

## M1 Checkpoint（2026-11-18）

- 进度与状态：实现 open、status、checkpoint、close、事件 JSONL 导入导出，以及事务写入、事件 ID 幂等与重放。尚未提交，等待审查。
- 证据：基线 Git 提交 `5f3d27b`；当前工作树包含 M1 实现、测试与文档修改。验证通过 `uv run --locked pytest -q`，7 passed（0.16 秒），覆盖 CLI 闭环、重放、重复与冲突、事务回滚、非法验证状态、JSONL 往返、非法 JSON 和并发重试；Work 和 events 帮助命令运行成功。测试使用 Python 3.11，其他 Python 版本未验证。
- 范围与限制：Checkpoint 的 Git 或其他证据由用户提供，不自动检查；CLI 手工输入标记为人工判断。事件按追加顺序重放，不运行命令。M1 没有 Context、resume、handoff、插件或报告。JSONL 批量导入是单事务，内存使用随文件大小增长。
- 未解决事项：项目 ID 的跨仓库唯一性和共享数据库冲突、事件 Schema 版本迁移与负载强类型、时区约束、备份及多机共享策略。用户需审查 M1 契约与这些取舍后决定是否进入 M2。
- 此阶段检查点是文档记录，已写入工作树；不是接入项目的 Work Checkpoint。验证状态以工具实际结果为准。


## M0 Checkpoint

已建立 Python/uv CLI 脚手架、Project / Work / Event Pydantic 草案与 Schema 导出、示例 Manifest、doctor 和测试。契约及 ADR 待用户审查。检查时 RepoFoundry 所在目录没有 Git 仓库，无法记录提交或 Git 状态证据；工作树文件是当前交付物。验证结果以本次实际执行结果为准。

未决：事件类型的强类型 payload 和演化、时间及幂等冲突语义、Project ID 注册与冲突、跨接入项目的存储路径、自动验证描述符约束、Work 状态机和持久化确认方式，以及接入项目插件信任与兼容策略。M1 设计应先审查这些与最小闭环直接相关的问题。

2026-11-18 验证：`uv sync` 成功；`uv run --locked pytest -q` 为 3 passed（0.83 秒），覆盖帮助、三种 Schema、两个示例及缺失文件、损坏 YAML、无效协议和缺少能力声明；实际 CLI `--help` 与两个示例的 `doctor` 均成功。首次受限网络同步失败，允许访问依赖源后重试成功。此次使用 Python 3.11.16；其他受支持版本尚未验证。该检查点为 RepoFoundry 文档中的阶段记录，不是尚未实现的 Work Checkpoint。
