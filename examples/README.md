# 接入项目示例

`cpp/` 和 `python/` 是用于演示 RepoFoundry 接入契约的示例目录，并非 RepoFoundry 自身的配置，也不是完整的 C++ 或 Python 项目。每个目录中的 `.foundation/project.yaml` 模拟位于接入项目根目录下的 Manifest；其中的事件存储位置和验证方式都只属于该示例。

C++ 示例声明人工验证；Python 示例声明自动验证命令，但这里没有提供可运行的示例测试。`doctor` 只检查 Manifest，不执行命令，也不确认所声明的能力已实现。M1 已提供最小 Work、Checkpoint 和事件存储；对示例运行写入命令会在示例目录生成 SQLite 数据库。接入项目无须复制本仓库的 Python 开发配置或目录结构。

[`learning-topic/`](learning-topic/) 是可复制的学习专题试用示例，包含 Learning Profile、默认学习插件和可选实验插件。接入步骤见 [学习专题试用](../docs/guides/learning-topic-trial.md)。
