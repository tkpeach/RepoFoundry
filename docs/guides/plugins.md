# 项目插件

在接入项目的 `.foundation/plugins/notes/PLUGIN.md` 中放入入口文件，例如

```markdown
---
name: notes
description: Project guidance
contract_version: "1"
requires: [checkpoint]
provides: [learning-notes]
---

Read the project notes before updating the learning log.
```

默认检查项目根目录下 `.foundation/plugins/` 的直接子目录。可在 `.foundation/project.yaml` 中配置其他路径，例如 `project_plugins_dir: tools/plugins`。使用默认值时省略该字段。

```shell
repofoundry plugins inspect-project --project PATH
```

命令返回 `inspected_not_applied` 状态和通过入口契约检查的项目插件摘要。跨插件依赖由组合解析检查。检查过程不会执行脚本或创建事件库。

默认目录缺失时返回空列表。指定的目录不可用、入口缺失、重复名称或入口违反契约时，命令报错且无部分列表。

## 统一入口契约

框架插件和项目插件共用 `PLUGIN.md` 格式。框架入口由所安装的版本提供，项目入口由接入项目维护。

- 文件为 UTF-8。首行用 `---` 开始 YAML 元数据，再以一行从行首开始的 `---` 结束元数据，后面是非空 Markdown 指导。
- `name` 和 `description` 是必填的非空白字符串。当前支持的 `contract_version` 是字符串 `"1"`。元数据的键须为唯一字符串。
- `requires` 和 `provides` 可省略，默认为空列表。列表中的能力名为非空白字符串，在各自列表中唯一。
- 可选的 `contributes` 目前支持 `work.checkpoint.annotate`。其他顶层元数据可保留。

## 查看 Work 能力来源

```shell
repofoundry plugins resolve-work --project PATH
```

命令显示 Work CLI 选用的框架插件、匹配原因和按依赖排序后的组合。声明 `work` 和 `checkpoint` 即可匹配内置提供者。发现范围内的项目插件参与组合。Agent 可从结果中的 `entry` 路径读取指导。解析不会执行脚本或创建事件库。

入口无效、缺少依赖、依赖循环、插件重名或能力有多个提供者时，解析会报错。共用这一解析入口的 Work、Context、事件导入导出、历史和报告命令也会报错。

## 为 Checkpoint 添加交接备注

把下列规则加入项目插件的 `PLUGIN.md` 前置元数据。

```yaml
contributes:
  work.checkpoint.annotate:
    - verification_status: failed
      text: Include the failure log in the next handoff.
```

用 `--verification failed` 写入新 Checkpoint 后，可以通过 `work resume` 或 `work handoff` 查看带插件来源的备注。规则只用于新记录，导入保留旧事件的备注。

规则隐含依赖 `checkpoint`，需要有效的 `verification_status` 和非空白 `text`。多个插件按依赖顺序添加备注，同一插件内按规则顺序。不支持的扩展点或无效规则会报告入口路径。
