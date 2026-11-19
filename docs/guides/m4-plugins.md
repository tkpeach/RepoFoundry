# M4 项目插件检查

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
uv run repofoundry plugins inspect-project --project PATH
```

命令返回 `inspected_not_applied` 状态和项目插件摘要。它只检查 [入口契约](../design/m4-plugins.md#统一入口契约)，跨插件依赖交给组合解析。检查过程不会执行脚本或创建事件库。

默认目录缺失时返回空列表。指定的目录不可用、入口缺失、重复名称或入口违反契约时，命令报错且无部分列表。

## 查看 Work 能力来源

```shell
uv run repofoundry plugins resolve-work --project PATH
```

命令显示 Work CLI 选用的框架插件、匹配原因和依赖排序后的完整组合。现有 Manifest 声明 `work` 和 `checkpoint` 即可匹配内置提供者。默认发现范围内的项目插件参与组合，其能力声明用于组织指导和检查依赖。命令只解析组合，不创建事件库。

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

规则需要有效的 `verification_status` 和非空 `text`。不支持的扩展点或无效规则会报告入口路径。
