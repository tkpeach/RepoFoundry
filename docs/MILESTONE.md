# 当前里程碑：M0

M0 范围为 RepoFoundry 自身的初始化、架构与 ADR、契约草案、两个示例和只读配置诊断。M1 尚未开始；后续阶段须经用户审查并决定。

## M0 Checkpoint

已建立 Python/uv CLI 脚手架、Project / Work / Event Pydantic 草案与 Schema 导出、示例 Manifest、doctor 和测试。契约及 ADR 待用户审查。检查时 RepoFoundry 所在目录没有 Git 仓库，无法记录提交或 Git 状态证据；工作树文件是当前交付物。验证结果以本次实际执行结果为准。

未决：事件类型的强类型 payload 和演化、时间及幂等冲突语义、Project ID 注册与冲突、跨接入项目的存储路径、自动验证描述符约束、Work 状态机和持久化确认方式，以及接入项目插件信任与兼容策略。M1 设计应先审查这些与最小闭环直接相关的问题。

2026-11-18 验证：`uv sync` 成功；`uv run --locked pytest -q` 为 3 passed（0.83 秒），覆盖帮助、三种 Schema、两个示例及缺失文件、损坏 YAML、无效协议和缺少能力声明；实际 CLI `--help` 与两个示例的 `doctor` 均成功。首次受限网络同步失败，允许访问依赖源后重试成功。此次使用 Python 3.11.16；其他受支持版本尚未验证。该检查点为 RepoFoundry 文档中的阶段记录，不是尚未实现的 Work Checkpoint。
