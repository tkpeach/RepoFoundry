# 接入项目示例

`cpp/` 和 `python/` 是用于演示 RepoFoundry 接入契约的示例目录，并非 RepoFoundry 自身的配置，也不是完整的 C++ 或 Python 项目。每个目录中的 `.foundation/project.yaml` 模拟位于接入项目根目录下的 Manifest；其中的事件存储位置和验证方式都只属于该示例。

C++ 示例声明人工验证，Python 示例演示如何声明自动验证入口。`doctor` 检查 Manifest。对示例运行 Work 写入命令会在示例目录生成 SQLite 数据库。

[`learning-topic/`](learning-topic/) 是可复制的学习专题示例，包含 Learning Profile 配置、练习和笔记索引。学习插件由安装版本提供。接入步骤见[学习专题接入](../docs/guides/learning-topic.md)。
