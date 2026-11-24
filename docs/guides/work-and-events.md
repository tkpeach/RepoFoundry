# Work、Manifest 与事件交换

命令中的 `PATH`、`WORK_ID` 和 `events.jsonl` 需要替换为实际值。自由文本可以使用任何语言。

## 接入项目与配置

接入前确认项目已纳入 Git 管理。独立的新项目在项目根目录运行 `git init`。处于现有 Git 工作树中的项目沿用现有仓库。

`--project PATH` 指向**接入项目的根目录**，省略时为当前工作目录。Work 和 events 命令从该目录的 `.foundation/project.yaml` 读取以下字段：

| 字段 | 示例 | 作用及可观察行为 |
| --- | --- | --- |
| `protocol_version` | `'0.1'` | 当前接受的协议版本；其他值会被配置验证拒绝。 |
| `event_store` | `.foundation/events.sqlite3` | SQLite 路径；相对路径相对于接入项目根目录，也可为绝对路径。Work 和 events 命令会按需创建目录、数据库和表，即使只查询空状态也可能创建数据库。 |
| `capabilities` | `[work, checkpoint]` | Work 服务要求包含这两个声明。 |
| `verification.kind` | `automated`、`manual` 或 `unavailable` | 描述接入项目的验证方式。 |
| `verification.description` | `Run the CI pipeline` | 必填的非空白说明；也可描述 CI 等非本地入口。 |
| `verification.command` | `python -m pytest` | 可选的命令描述，即使为 `automated` 也可省略；底座不执行此命令，也不检查它是否可用。 |
| `recording_policy` | `advisory` | 描述项目的记录策略。Work 关闭条件另由 Work 命令检查。 |
| `project_plugins_dir` | `tools/plugins` | 可选，默认 `.foundation/plugins`。见[项目插件](plugins.md)。 |
| `profiles` | `[learning]` | 可选，选择工作方式。见 [Profiles](profiles-and-sharing.md)。 |

事件流以 `event_store` 指向的文件为范围。需要隔离数据的项目应使用各自的路径，指向同一个数据库的项目会共享事件流。

`repofoundry doctor PATH` 接受接入项目根目录或 Manifest 文件；省略路径时检查当前目录。它输出解析出的根目录和协议版本，检查 Manifest 格式及两个能力声明，但不检查存储可用性、Agent 入口或实际执行验证。失败返回非零退出码。`repofoundry schema project`、`schema work` 和 `schema event` 分别向标准输出打印 JSON Schema；未知名称返回失败。

## Work 输入与结果

| 交互点 | 示例 | 作用 |
| --- | --- | --- |
| `work open TITLE` | `work open "Fix issue"` | 创建一项工作；`Fix issue` 是调用者自定义的工作标题，不是固定命令或枚举。成功后输出 `Work opened and persisted: WORK_ID`；保存该 UUID 供后续操作使用。 |
| `work status` | `work status --project PATH` | 输出当前未关闭工作的 JSON 数组；空数组表示没有未关闭工作。 |
| `work status --all` | `work status --all --project PATH` | 同时显示已关闭工作；状态从持久化事件重建。 |
| `work checkpoint WORK_ID` | 后附必填选项 | 为指定未关闭工作追加检查点；成功输出 `Checkpoint persisted: EVENT_ID`。 |
| `work criteria WORK_ID` | `work criteria WORK_ID --text "Review changes" --reason "Initial criteria"` | 记录或更改 Work 专属验证条件及理由；变更后需重新记录验证结果。 |
| `work close WORK_ID` | `work close WORK_ID --reason "Review complete"` | 有关闭理由、当前验证条件及其通过记录时追加关闭事件；否则显示缺项并拒绝写入。关闭后该工作不再接受检查点或重复关闭。 |

`WORK_ID` 是 open 成功时返回的工作 UUID；`EVENT_ID` 是单条事件的 UUID，两者用途不同。状态 JSON 中的 `work_id`、`title`、`status` 分别标识工作、标题和当前状态；`progress`、`verification_status`、`verification_scope`、`unresolved`、`evidence` 展示最近状态投影。新工作在首次检查点前，验证状态是 `unknown`，其他检查点内容为空。

### Checkpoint 参数

```sh
repofoundry work checkpoint WORK_ID --project PATH --progress "Implementation complete" --verification not-run --scope "Tests not yet run" --evidence "git status: clean" --unresolved "Verification pending"
```

| 参数 | 示例值 | 必需性与作用 |
| --- | --- | --- |
| `--progress` | `Implementation complete` | 必填的非空进度说明，表示调用者认为当前完成到哪里。 |
| `--verification` | `not-run` | 必填，只能为 `passed`、`failed`、`not-run`、`blocked`、`unknown`，分别表示通过、失败、未运行、受阻、未知。 |
| `--scope` | `Tests not yet run` | 必填的非空验证范围说明；应与实际状态一致。 |
| `--evidence` | `test-results.txt` | 可重复提供实际的证据引用或说明，也可用 `--capture-git` 采集 Git 状态作为证据。每个 Checkpoint 至少需要一条证据。 |
| `--unresolved` | `Verification pending` | 可选；可重复该选项记录多项，省略表示当前记录的未解决事项列表为空。 |

每个检查点携带 Work ID 和 `open` 状态。再次检查点会在当前状态投影中替换上次的进度、验证、证据与未解决事项，但历史事件仍保留。CLI 提交后才显示持久化成功；它不会核实自由文本、运行测试或自动采集 Git 状态。通过 CLI 生成的事件来源为 `cli`，断言类型为 `human-judgment`；这些标签不保证内容已由真人核实。

## 事件交换与可观察字段

| 交互点 | 行为 |
| --- | --- |
| `events export --project PATH > events.jsonl` | 按数据库追加顺序将当前接入项目的事件作为 JSONL 写到标准输出；重定向创建或覆盖目标文件。 |
| `events import events.jsonl --project PATH` | 按文件顺序导入当前项目事件，全部成功才提交；输出 `Events persisted: N`，其中 N 是新写入数量。重复导入相同事件可得到 `0`。 |

每行事件含 `event_id`、`work_id`、`schema_version`、`occurred_at`、`source`、可为空的 `correlation_id`、`event_type`、`assertion_kind` 和 `payload`。类型包括 `WorkOpened`、`CheckpointRecorded`、`WorkStatusChanged`、`EvidenceAttached` 和 `VerificationCriteriaSet`。`work evidence` 创建 EvidenceAttached 事件。断言类型为 `fact`、`human-judgment` 或 `agent-inference`。事件保留原始输入，状态查询展示重放后的结果。重放顺序以事件追加顺序为准。

导入不执行事件中记录的命令。同一事件 ID 内容冲突、缺少前置 Work、无效状态、损坏 JSON 等会导致导入失败且整批回滚。事件 ID 相同且内容相同时会跳过。关闭门禁也适用于导入；旧库中的关闭事件可以重放，但旧 JSONL 中不含理由和验证条件的关闭事件目前不能重新导入。文件过大时，当前导入会将事件读入内存。

导入按 JSONL 顺序处理，而不按 `occurred_at` 排序；时间只是记录者提供的辅助信息。验证条件变更引用前一个条件，Checkpoint 引用当前条件；缺失前置事件或引用过期会导致导入失败。当前不建立通用事件依赖图，也不因导入时间缺少时区而额外拒绝。

## 失败和其他边界

`--help` 可用于根命令或各子命令。命令以退出码和错误信息报告失败。另见[跨会话续接与交接](context-and-handoff.md)。
