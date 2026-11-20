# M5 隔离接入验证记录

试点使用两个真实仓库的固定提交副本。Manifest、项目插件、Agent 入口和 wheel 锁只在副本中配置。测试 wheel 的标识为便于区分制品而设置，实验结束后的仓库版本沿用基线。

| 试点 | 固定提交 | 原有验证入口及结果 |
| --- | --- | --- |
| `learning-notes` | `149c6ab6ca768abc81ae631214bc8f3a50a960dc` | `python3 scripts/check_html.py` 通过 119 份 HTML 的结构和本地引用检查。 |
| `llm-pitfall-lab` | `3be5d15a7f5fbaf3f0c4196be13be477ebe6b707` | 使用项目声明的 Python 3.12 执行 `.venv/bin/python tests/checks/check_project.py docs --root .`，文档链接和索引通过。 |

## 实测过程

1. 在两个副本各自配置 Work / Checkpoint 和失败交接备注。安装从 M4 基线 `186fa1e` 构建的 wheel。在隔离输入中引入坏链接，让项目自己的检查器报错。保存证据并写入失败 Checkpoint，确认项目插件追加带来源的备注，关闭门禁拒绝关闭。
2. 在独立 Python 环境中安装 M5 测试 wheel，核对文件名和 SHA-256。复用原 Manifest、项目插件和 SQLite 库，比较升级前后的 JSONL 和 Resume。恢复有效输入后执行原项目检查器，使用实际通过结果写入 Checkpoint。
3. 安装包含替换 Work 提供者的临时 wheel。用 `plugins resolve-work` 及替换实现返回的 Context 标识确认新提供者生效，继续并关闭原 Work。
4. 回滚到 M4，再恢复 M5 测试 wheel。两个项目分别保留各自的五条事件，回滚前后的 JSONL 和 Handoff 一致。
5. 分别测试缺失 wheel、摘要错误、项目插件契约版本不受支持及替换提供者入口缺失。前两项在安装前失败，后两项在写事件前失败。恢复有效制品或配置后，原 Work 可以继续。

实测只覆盖两个项目的上述检查和 RepoFoundry 接入行为。工程项目的原生 C++ 构建、GPU 和模型验收未执行。自动化回归使用临时目录和测试内替换工厂，运行 `uv run --locked pytest tests/m5 -q` 可单独验证切换和回滚。
