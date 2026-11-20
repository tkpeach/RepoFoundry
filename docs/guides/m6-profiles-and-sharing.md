# M6 Profiles、插件回流与经验共享

## 选择 Profiles

在接入项目的 `.foundation/project.yaml` 中添加所需的工作方式，例如：

```yaml
profiles: [learning, delivery]
```

| Profile | 框架能力 | 指导重点 |
| --- | --- | --- |
| `learning` | `learning-guidance` | 材料、实际观察、可复用结论及待查问题 |
| `delivery` | `delivery-guidance` | 验证条件、证据、交接及未解决风险 |
| `experimental` | `experimental-guidance` | 假设、对照条件、负结果及结论适用范围 |

可同时选用，也可省略。省略时沿用原有框架匹配和 CLI 输出。项目插件可在 `requires` 中依赖表中的能力。运行以下命令查看匹配的 Profile、依赖顺序和各插件的入口路径。Agent 按需阅读相关 `PLUGIN.md` 正文。

```shell
repofoundry plugins resolve-work --project PATH
```

未知或重复 Profile、选中入口缺失、插件依赖缺失或冲突均会报错。Work 仍走原有记录和关闭校验。

希望直接试用 Learning Profile 时，可使用 [学习专题示例和接入步骤](learning-topic-trial.md)。

## 准备插件回流

准备一个项目自己控制的评审目录，再导出已发现项目插件的入口。目标文件必须尚不存在，父目录需已存在。

```shell
mkdir -p review/review-practice
repofoundry plugins prepare review-practice --project PATH --output review/review-practice/PLUGIN.md
```

生成的是原始入口副本。发布前由框架维护者审查适用范围、依赖、项目专有信息和授权，把通过审查的入口纳入 `src/repofoundry/framework_plugins/`，在框架版本的 `PROFILE_PLUGINS` 中登记匹配关系。脚本和其他资源需逐项审查。接入项目切换到包含该插件的框架版本后，通过 Profile 发现它。如果原项目仍有同名本地插件，组合会明确报冲突，由项目决定如何迁移。

## 共享跨项目经验

撰写者整理可共享的总结、适用范围和待验证事项，并选择支撑总结的源事件 ID。导出前按来源项目的数据规则审查撰写内容。

```shell
repofoundry experience export --project PATH --source "Source Project" \
  --title "Reproducible review" --summary "Keep a small failing input with each handoff." \
  --kind human-judgment --unresolved "Verify on another platform." \
  --event EVENT_ID --output review-experience.json
```

`--event` 可重复。JSON 按来源库追加顺序列出所选事件的标识、Work 标识、事件类型及断言类型，可用 `repofoundry schema experience` 查看格式。JSON 只包含撰写内容与所选引用，源事件负载、证据文件和事件库仍由源项目保存。接收方可把 JSON 放到自己选定的目录，并从任意位置生成响应式离线 HTML。

```shell
repofoundry report experience review-experience.json --output review-experience.html
```

输出文件不会被覆盖。源事件不存在时导出失败，输入契约不兼容时报告生成失败。接收方如需核对出处，可在获准访问源项目时运行 `repofoundry history --project PATH --event EVENT_ID`。共享文件是参考资料，目标 Work 与 Context 从目标项目自己的事件库重建。
