# 架构说明

术语定义、长期需求和路线图以 [PROJECT_BRIEF.md](PROJECT_BRIEF.md) 为准；当前状态见 [里程碑](MILESTONE.md)。

## 结构与数据边界

RepoFoundry 采用 CLI-first：优先通过 CLI 提供可脚本化的能力，并通过接入项目的文件提供 Agent 可发现的使用入口。核心能力与 CLI 表现层分离。底座从接入项目根目录读取 `.foundation/project.yaml`，Work 服务由 [M4 能力注册](#插件与能力) 解析。接入项目保有源码、工具和数据，事件记录与 Git 和验证工具各自的事实来源独立。Manifest 中的相对路径以接入项目根目录为基准。接入配置见 [示例](../../examples/README.md)。

`src/repofoundry/models.py` 定义契约；`work.py` 提供不依赖 CLI 的 Work 服务；`store.py` 实现 SQLite 事件存储和重放；`cli.py` 提供命令入口。`examples/` 是配置样本；`tests/` 包含行为和失败场景。`context.py` 重建上下文，`git_evidence.py` 提供可选 Git 状态采集，`history.py` 只读查询事件，`reports.py` 和内置模板生成历史报告；`work_extensions.py` 定义 Work 内部扩展点。

## 事件和 Work

Manifest 的 `event_store` 可为绝对路径或相对接入项目根目录的路径。SQLite 在单个事件库内按事件 ID 去重；同 ID 同内容的重试跳过，不同内容则拒绝。底座不维护接入项目身份；接入项目自行配置和隔离事件库。多个项目指向同一数据库时将共享事件流，底座无法识别或阻止此配置。旧 Manifest 和事件中的 `project_id` 仅为兼容而接受，不用于新事件或过滤；旧库若包含多个不同 `project_id` 的事件，拒绝读取或追加，避免静默合并旧流。

事件以数据库追加序号而非客户端时间排序；`BEGIN IMMEDIATE` 将流验证和批量写入放在同一事务内。重放仅解释数据，不执行命令。事件类型和负载在写入时进行最小语义检查；暂不支持修改或删除事件或并发多机共享。JSONL 以追加顺序导出；导入按文件顺序验证、整批提交或回滚，缺少前置事件或冲突将失败；调用方负责选择正确的事件库。重复导入相同事件是幂等的。

顺序和依赖是不同概念：数据库追加顺序规定重放顺序；验证条件变更使用 `previous_criteria_event_id` 指向前一个条件，带条件的 Checkpoint 使用 `criteria_event_id` 引用当前条件，缺失或过期引用会被拒绝。其他事件目前没有通用依赖图。`occurred_at` 是事件记录者提供的辅助时间，当前契约仍要求可解析的时间值；新事件使用 UTC，导入兼容带或不带时区的现有记录。时间不参与排序或推断依赖，也不能保证时钟准确。

Work 当前只有 open 和 closed 状态；status 默认显示未关闭工作，可从事件重建。Checkpoint 必须包含 open 状态、进度、验证状态及范围、至少一条 Git 状态或其他适用证据引用和未解决事项（可为空）。CLI 在事务提交成功后才报告持久化成功；证据可由调用者提供，或显式使用 `--capture-git` 采集；验证由调用者提供，不自动执行或证明其真实性。事件保留来源与事实/人工判断/Agent 推断的分类；CLI 的手工输入标记为人工判断。SQLite 事务失败不会报告成功，但无法对文件系统硬件故障或用户删除数据作额外保证。

每项 Work 可通过 `work criteria` 记录验证条件和设置或修改理由。每次修改以事件链接先前条件，重置当前验证状态为 `unknown`；后续 Checkpoint 引用当时的条件事件。关闭时在写事务内检查非空关闭理由、当前条件及其 `passed` 验证记录，不满足时说明缺项并拒绝追加关闭事件。手工或自动验证都可用；底座不执行验证或判断文本描述的条件是否真的满足。未解决事项本身不是额外门禁，具体要求应写入该 Work 的验证条件。已存储的旧关闭事件仍可重放；由于旧格式没有关闭理由和验证条件，重新导入包含旧关闭事件的 JSONL 会被门禁拒绝。

Manifest 的 `capabilities` 是声明，不证明能力已经实现；doctor 仍是只读配置诊断，不运行验证命令、不检查 Agent 入口或存储可用性。Schema 可通过 `repofoundry schema project|work|event` 导出。

## 依赖

Typer 提供 CLI；Pydantic 提供验证与 Schema；PyYAML 用于读取 YAML；pytest 用于测试；hatchling 用于构建。Jinja2 用于离线 HTML 模板与自动转义，其依赖 MarkupSafe；需要维护模板安全和依赖升级。版本限定在主要版本内，由 uv lock 固定解析。sqlite3 是标准库，用于保存事件。

## 历史查询和报告

`history` 以只读连接读取现有事件库，可按 Work、事件类型和断言类型筛选，按追加顺序输出 JSON；它不会创建缺失的事件库。`report timeline` 和 `report review` 基于完整事件流或指定 Work 生成独立的离线 HTML，使用打包模板、内嵌 CSS 和 Jinja2 自动转义；报告不覆盖已有文件，也不执行历史命令。时间线和复盘均为历史记录文档，不生成当前状态文档；复盘中的未解决事项是历史检查点的记录，并非实时判断。

报告保留事件 ID、来源与记录者的事实 / 人工判断 / Agent 推断分类；失败、附加记录、验证条件及历史未解决事项链接到原事件。不自动生成技术结论或根因，也不核验证据真实性。报告不是事实来源；历史查询按数量和字节预算分批输出，超长单条事件可按 ID 显式读取；Agent 根据问题判断相关性，底座不进行语义排序。报告超出同一预算时拒绝生成而非静默截断。当前仍读取完整事件库，没有报告内交互筛选或大量事件的数据库性能优化。

## Context 与交接

此处的 Context 指 RepoFoundry 从接入项目的持久化开发记录中生成的项目开发上下文，不是模型的 context window 或 Harness 的会话上下文。Agent 主动调用 CLI 后，输出可作为工具结果进入 Harness 会话上下文；其保留和压缩由 Harness 决定，RepoFoundry 不管理或自动注入模型上下文。两者的管理者、内容、生命周期和使用方式对比见 [跨会话续接与交接](../guides/context-and-handoff.md)。

`context` 使用一次事件读取重建未关闭 Work 和最近 Checkpoint，`work resume` 限定未关闭的指定 Work。交接支持任意已记录的 Work。`report handoff` 生成 HTML，按需用 `--embed-json` 附上 JSON 快照。`work handoff` 独立输出同一结构的 JSON。交接无需写入新事件。最近 Checkpoint 反映记录时的情况，当前工作树和验证结果需另行核对。

默认仅显示历史记录数量，使用 `--history` 可附上历史失败、附加证据和验证条件变更。`context --history` 查询整个事件库，续接和交接的历史限定于指定 Work。历史超出输出预算时，引导调用者用 `history` 分批查询。查询当前仍读取整个事件库。

`work evidence` 用既有 EvidenceAttached 事件记录自由文本及调用者指定的事实、人工判断或 Agent 推断标签；标签是记录者的声明。`--capture-git` 执行固定的只读 Git status 命令，将采集结果作为检查点证据；失败时不写入该检查点。采集发生在提交事件之前，不能证明采集后工作树未变化，也不能证明验证通过。`codex-entry` 只输出可供接入项目维护者自行合并的 Advisory 入口，不修改项目文件。

## 数据和证据的职责

RepoFoundry 是 helper；接入项目自行决定事件库、日志和证据文件的位置与权限。底座不建立中央存储，也不默认复制外部证据。目前 `work evidence --text` 的完整文本和 `--capture-git` 输出会写入事件库，并随 JSONL 导出；底座尚未提供脱敏、加密或权限管理。

Git 状态和验证结果是不同证据，同一 Checkpoint 可同时引用两者，但这本身只是记录者提供的关联，不证明验证是在该 Git 状态下执行。只有明确证据才能支持验证与特定提交或工作树状态的关联，不能仅凭时间推断。证据格式、脱敏、权限及验证工具集成在出现真实需求后再设计。

## 插件与能力

CLI 通过 `framework.resolve_work` 读取 Manifest 和适用的插件入口。入口解析器校验单文件结构及字段，Capability Registry 校验跨插件依赖与冲突。组合成功后，CLI 调用内置提供者绑定的 WorkService 工厂，将已验证的 `work.checkpoint.annotate` 规则转换为 `WorkContribution` 内部回调。入口契约见 [项目插件说明](../guides/plugins.md)，其中也列出组合诊断命令。

- 检查点建议由调用方主动请求，附来源且不自动写入。Context 补充按来源展示。
- Checkpoint 写前回调读取 Work 与候选负载的副本，按注册顺序返回带来源的备注。备注随新事件写入 `checkpoint_annotations`。写前回调失败时报告来源，整条 Checkpoint 不追加。事务内仍校验 Work 状态与验证条件引用。导入保留原有备注，重放仅解释记录。
- 写入新关闭事件时，核心门禁先检查关闭理由、当前验证条件及其通过记录。之后运行已注入的关闭校验。校验若拒绝，关闭事件不落库，批量导入时则整批回滚。校验持有写锁，应快速且避免副作用。
- 打开 Work、修改条件、记录检查点和关闭的观察在提交后按注册顺序执行。某个观察失败后继续执行其余观察，CLI 单独报告失败，进程中断可能遗漏通知。历史重放和幂等重试不执行回调。

## 固定版本与提供者绑定

`WorkProviderBinding` 由 RepoFoundry 发行版本指定框架入口标识和工厂。工厂通过 `WorkServiceFactory` 接收项目根目录、组合后的扩展和已解析的 Manifest。替换版本沿用原注册及持久化路径，项目插件通过 `work` 和 `checkpoint` 能力名建立依赖。入口标识、契约版本或能力声明无效时，在构造服务和接触事件库之前失败。制品固定、替换与回滚的验证见 [ADR 0006](adr/0006-work-provider-binding.md)。

## Profiles 与经验共享

Manifest 的 `profiles` 是可选的工作方式声明。框架按明确的绑定表加载相应插件，再与默认 Work 提供者和项目插件共同解析依赖。省略时使用默认 Work 提供者和已发现的项目插件。候选回流由 `plugins prepare` 输出一个已校验的 `PLUGIN.md`，进入框架前由维护者审查并登记匹配关系。

维护者审查候选的适用范围、依赖、项目专有信息与授权。脚本及其他资源逐项审查。通过审查的入口纳入 `src/repofoundry/framework_plugins/`，并在 `PROFILE_PLUGINS` 登记适用 Profile。

Learning Profile 将学习方法和检查点模板随包提供。项目用文件保存学习状态，Work 引用待答题路径。Agent 根据指导和项目记录执行等待、揭示证据和继续任务的流程。见 [ADR 0010](adr/0010-learning-methods.md)。

`experience export` 读源项目事件库，把人工整理的总结及所选事件的标识和分类写入独立 JSON。报告从该 JSON 离线渲染，与源或目标项目的事件存储分离。字段、边界和示例见 [Profiles 与经验共享](../guides/profiles-and-sharing.md)，设计取舍见 [ADR 0007](adr/0007-profiles-and-sharing.md)。
