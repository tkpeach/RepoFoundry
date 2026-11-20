# M2 观察与交互点

本文补充 [M1 交互说明](m1-interactions.md)，适用于已配置 `.foundation/project.yaml` 的接入项目。`PATH` 是接入项目根目录，`WORK_ID` 是 `work open` 返回的 UUID；`--project PATH` 可省略，默认当前目录。所有自由文本都是记录者的输入，不是自动核实的事实。

这里的 Context 是从持久化事件重建的**项目开发上下文**，并非模型 context window 或 Harness 会话上下文。Agent 主动执行命令后，JSON 输出可作为工具结果进入当前会话；Harness 决定如何保留或压缩该结果。RepoFoundry 不自动注入模型上下文，也不管理 Agent Session。

| 对比项 | RepoFoundry Context | Harness 上下文 |
| --- | --- | --- |
| 管理者 | RepoFoundry，按接入项目读取持久化事件。 | Codex 等 Harness，组织当前 Agent 会话。 |
| 内容 | 跨会话保留的开发记录与证据引用，例如未完成工作、Checkpoint 和历史失败。 | 当前任务涉及的指令、消息、工具结果及 Harness 提供的其他会话信息。 |
| 生命周期 | 事件保存在接入项目配置指定的存储中，可由后续会话读取。 | 由 Harness 管理，可能受会话结束、上下文窗口和压缩影响。 |
| 使用方式 | Agent 或用户主动运行 CLI，读取从事件生成的视图。 | 由 Harness 提供给 Agent；工具调用结果可成为会话内容。 |

两者通过 CLI 工具输出衔接：例如，上一会话记录了测试失败和未解决事项，新会话中的 Agent 运行 `repofoundry context` 后可以读取这些记录，再结合当前代码和验证工具确认现状。RepoFoundry 不控制 Harness 如何处理输出，也不会恢复完整会话。

| 命令或选项 | 输入与作用 | 可观察结果 |
| --- | --- | --- |
| `repofoundry codex-entry` | 无参数；生成建议放进接入项目 `AGENTS.md` 的简短入口。 | 在标准输出显示 Advisory 指导，不创建或覆盖文件；维护者自行合并。 |
| `repofoundry context --project PATH` | 查找未关闭 Work 的最近记录。 | `works` 列出未关闭工作及最近检查点；`history_available` 给出整个事件库的历史失败和附加记录数量。 |
| `repofoundry context --history --project PATH` | 查询事件库中的历史失败和附加记录。 | `history` 包含全部相关历史事件，包括已关闭工作；不自动判断历史决策是否仍有效。 |
| `repofoundry work resume WORK_ID --project PATH` | 查看指定未关闭工作的恢复上下文。 | 返回该工作最近记录和该工作的历史数量；不存在、ID 无效或工作已关闭时返回非零。可加 `--history` 获取该工作历史。 |
| `repofoundry report handoff --project PATH --work WORK_ID --output handoff.html` | 生成离线 HTML 交接报告，支持已关闭工作。 | 展示当前状态和最近 Checkpoint。可用 `--history` 展示历史事件，或用 `--embed-json` 附上 JSON 快照。 |
| `repofoundry work handoff WORK_ID --project PATH` | 单独读取交接证据。 | 向标准输出写入 JSON，可加 `--history`。 |
| `repofoundry work evidence WORK_ID --text "Decision: keep SQLite" --kind human-judgment --project PATH` | 向未关闭工作附加决策、约束、失败说明或其他证据。`--text` 必填；`--kind` 可为 `fact`、`human-judgment`（默认）、`agent-inference`。 | 成功后输出持久化的事件 ID；标签表示记录者的分类，不是系统对真实性的证明。 |
| `work checkpoint ... --capture-git` | 在既有检查点参数之外显式采集 `git status --short --branch`；可与重复的 `--evidence` 一起使用，也可作为唯一证据。 | Git 采集成功后与其余输入一起写入检查点；非 Git 仓库或命令失败时返回非零且不写入检查点。 |

每个 `works` 项包含 `work`、`opened` 和 `last_checkpoint`（可能为 null）；历史事件只在传入 `--history` 后放入独立的 `history` 对象。`history_available` 是所选范围内的历史总数，其中最近检查点如果失败也会计入；`history_included` 表示历史列表是否已输出。事件对象保留 ID、时间、来源、断言类型和原始 payload，证据引用需要调用者自行查看。附加记录不等同于自动识别的技术决策或失败根因。当前仍读取全部事件；历史结果超出预算时不输出部分历史，而是引导使用 `history` 分批查询。当前工作投影仍可能较大。

数据库中当前工作视图和历史经验逻辑分开，仍可通过事件关联追溯；如果以后将这些记录持久化为文档，应分别放在不同文档。当前工作投影是最近的记录，不保证与实时源码或验证工具的结果一致。

检查点成功信息表示数据库提交完成；Git 内容反映采集时刻，提交后工作树可能变化。系统不执行验证命令，也不在重放时执行历史命令；用户应以 Git 和对应验证工具为准。`work resume` 和交接命令均从已保存的记录生成视图。

使用 `--embed-json` 后，在 HTML 中展开「交接证据 JSON」即可查看快照。可用 `repofoundry history --project PATH --event EVENT_ID` 在来源项目查询原始事件。

接入项目自行管理事件库和证据文件的位置与访问权限。`work evidence --text` 的完整内容及采集的 Git 状态会持久化到事件库并随 JSONL 导出；当前没有自动脱敏、加密或权限管理。Git 与验证证据可放在同一 Checkpoint，但除非有明确证据，不能据此认定验证是在该 Git 状态下运行。
