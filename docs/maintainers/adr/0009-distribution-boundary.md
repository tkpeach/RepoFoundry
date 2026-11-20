# ADR 0009 · 接入与发行边界

接入项目使用 CLI、Manifest 和 `PLUGIN.md` 契约，以及 CLI 提供的 Schema 和输出。框架插件指导由安装版本提供，Agent 从解析结果找到入口。Python 模块和报告模板由 CLI 使用，项目侧以命令和配置为接口。

仓库 README、接入指南和示例介绍 RepoFoundry 的定位、项目侧职责和现行能力。安装后也可通过 CLI 帮助和 `codex-entry` 了解其用途。维护区保留长期需求、内部架构、路线图、设计过程和验收记录，仓库开发入口从根目录 `AGENTS.md` 跳转至维护区。

wheel 限定为 `src/repofoundry/` 下的可安装包，保留内置插件和报告资源。源码发行包另含构建配置、接入指南和示例，按 `pyproject.toml` 显式列出的路径打包。维护区和测试随开发仓库保存。
