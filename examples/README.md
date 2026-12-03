# 接入项目示例与模板

本目录提供用于接入 RepoFoundry 的实战示例、开箱即用模板和配置参考。

- [`templates/`](templates/README.md)：**接入模板库**，提供开箱即用的 Manifest 预设（极简、CI、学习、交付）、项目插件脚手架、团队沟通交接简报以及主流 Agent（Cursor、Claude Code、Copilot、通用 AGENTS.md）的提示词配置。
- `cpp/` 与 `python/`：演示 RepoFoundry 接入契约的基础示例目录。C++ 示例展示人工验证，Python 示例演示如何声明自动化验证命令。`repofoundry doctor` 检查 Manifest。
- [`learning-topic/`](learning-topic/)：可复制的学习专题示例，包含 Learning Profile 配置、交互式练习与笔记索引。接入步骤见[学习专题接入](../docs/guides/learning-topic.md)。
- [`engineering-delivery/`](engineering-delivery/)：**工程交付模式 (Delivery Profile) 完整标杆示例**，包含红绿 TDD 测试驱动、自动客观事实存证 (`work run-check`)、防作弊门禁与 PR 审阅简报生成。
- [`plugin/`](plugin/PLUGIN.md)：项目自定义插件示例，演示如何配置扩展点（如验证失败时自动追加交接说明）。
