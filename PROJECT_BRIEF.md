# RepoFoundry 项目需求基线

本文件是长期需求的唯一基线；具体设计见 ARCHITECTURE.md，阶段进展见 docs/MILESTONE.md。需求变更应更新本文件并记录必要的决策。

## 术语

- **RepoFoundry（底座）**：本仓库及其开发、发布的软件。
- **接入项目**：使用或计划使用 RepoFoundry 能力的软件项目及其仓库，不限于应用项目。它拥有自己的源码、工具和数据。接入项目可以独立于本仓库；未来若 RepoFoundry 用自身能力管理自身，也可以同时是接入项目。
- **项目根目录、项目 Manifest 和项目插件**：除非另有说明，均指接入项目的对应概念。

## 定位与边界

RepoFoundry 是独立于 Agent Harness、面向软件仓库的插件式 AI Native 开发基础设施。AI Native 指仓库为 AI 辅助开发优化，并不要求仓库自身具有 AI 产品功能。它不是 Coding Agent 或 Agent Harness：不实现 Agent Loop、模型调用或 Agent Session 管理，不侵入 Codex、Claude Code、DeepSeek Harness 内部，也不大幅改变这些工具的使用方式。Agent 通过接入项目的文件、简短 AGENTS.md 和 CLI 使用底座；底座只管理自身能力和内部扩展点。

底座的角色是 helper：协助接入项目记录、查询和组织开发信息，提供确定性操作与指导；接入项目负责自己的源码、工具、数据和决策。底座提供的信息和操作不代替项目及其验证工具的事实来源。

轻量配置使接入项目获得可插拔、可组合的能力，支持接入项目专属插件及学习、工程交付、原型探索等组合。兼容升级后，已接入项目应尽量无需修改目录、源码或配置即可受益。接入项目的开发事件、失败经验、技术决策与验证证据应跨会话积累，成熟的接入项目能力和经验可跨接入项目复用。接入项目拥有自己的源码、目录、工具和数据；不强制布局，不复制整套底座。

## 核心能力与接入

采用接入项目本地配置、Capability Registry、Development Events 和 Capability Pipelines。接入项目拥有并定位自己的数据；RepoFoundry 按指定位置处理数据，不维护接入项目身份或中央项目注册表。Guidance 输出指导而不代替 Agent 工作；Execution 执行确定性操作；Delegation 通过薄接口描述或调用接入项目注册的构建、测试等能力。接入项目以 `.foundation/project.yaml` 声明能力、验证入口、记录策略与插件配置。最低契约包括可解析的接入项目根目录、Agent 可发现的简短入口、事件存储位置或命名空间、Work / Checkpoint 能力、自动/人工/明确不可用的 Verification Descriptor、协议版本与启用能力。验证描述符须提供说明；自动验证不强制提供本地命令，可描述 CI 等其他入口。自动化测试不是接入前提。

支持 Advisory 模式；正式交付的接入项目可选择 CI 或其自身脚本作为完成门禁。AGENTS.md 是指导，不保证强制控制 Agent。

## Work、事件与上下文

受跟踪工作最终支持 open、status、checkpoint、resume、close、handoff；这是开发记录流程，不是 Agent Loop，临时阅读和简单操作无需建立 Work。Checkpoint 至少包含 Work ID、进度与状态、Git 状态或其他适用证据引用、验证状态与范围、未解决事项以及成功持久化确认。验证状态严格区分 passed、failed、not-run、blocked、unknown。底座只对自己的开发记录状态负责；源码以 Git/工作树为准，测试结果以验证工具为准。

每项 Work 应单独记录验证条件；接入项目的 Manifest 提供验证入口描述。设置或修改条件须记录理由，修改后以前的验证结果不再满足新条件。关闭 Work 必须记录明确理由，并有针对当前验证条件的通过记录；否则提示缺项并拒绝写入关闭事件。验证结果和证据由记录者提供，底座不因此声称已独立核验。

事件包括 WorkOpened、CheckpointRecorded、WorkStatusChanged、EvidenceAttached、VerificationCriteriaSet。事件追加保存，包含事件 ID、Work ID、Schema 版本、时间、来源、关联标识和 Payload；支持幂等写入、状态投影重建、中断后识别未完成工作以及 JSONL 导入导出。区分原始事实、人工判断与 Agent 推断；重放不得重新执行历史命令。

事件追加顺序用于重放；直接依赖应通过事件引用明确表达，不能仅凭时间先后推断。事件时间用于辅助理解和审计，不决定重放顺序或依赖；导入须保留事件顺序并校验已支持的前置关系，不因时区缺失而引入额外门禁。

RepoFoundry Context（项目开发上下文）聚焦源码难以直接恢复的信息：未完成工作与上次 Checkpoint、历史失败及证据、技术决策与约束、构建和验证注意事项。它是从项目记录中提供给 Agent 或人的信息，不是模型的 context window，也不是 Harness 管理的会话上下文。Agent 可通过 CLI 读取，其输出随后如何进入或保留在会话上下文中由 Harness 管理；RepoFoundry 不自动注入或控制模型上下文。不做泛用 RAG，不堆砌 README 和源码。

历史查询输出须保持可读和可核实：结果较少时可直接返回；结果较多时，RepoFoundry 提供有界的分批读取、结果范围与未展示数量，并引导 Agent 结合当前问题判断相关性和选择记录。语义理解、相关性判断及结论由 Agent 完成，底座不调用模型或替 Agent 排定语义优先级。不得静默截断或将部分结果表述为完整历史；须保留查看完整原始事件及其关联记录的途径。时间线仍按事件追加顺序呈现。具体阈值、交互方式及报告范围控制在设计和验证中确定。

当前工作记录与历史失败、决策和证据应区分：在数据库中逻辑分开，保留事件和证据之间的关联；如以文档形式持久化，则分别存放于不同文档。历史记录不自动代表项目现状或当前仍有效的约束；源码以 Git/工作树为准，验证结果以验证工具为准。默认 Context 聚焦未完成工作及最近 Checkpoint，历史按需查询，并提示未显示的历史记录。

接入项目负责决定事件库、日志和证据文件的位置、访问权限及备份；底座不建立中央存储，也不默认复制外部证据。记录可包含证据引用或必要的简短说明，并保留来源与判断类型。Git 和验证是独立证据，可由同一 Checkpoint 关联：Git 证据描述采集时的仓库状态，验证证据记录状态、范围及可选结果引用；仅有明确证据时才能声称某次验证对应某个提交或工作树状态，不得仅凭时间接近推断。

## 扩展与报告

插件以 requires / provides / contributes 表示依赖、能力和内部扩展点。候选点为 work.context、work.checkpoint.enrich、work.close.validate、memory.project、context.sources / select / enrich / render；它们是底座内部处理点，不是 Agent Loop Hook。先实现真实功能再抽取稳定接口，第一版不提前实现完整插件框架。

经验总结、开发时间线、技术复盘和交接报告生成响应式、手机和桌面可用的离线静态 HTML，不依赖 CDN；正文宽度和行距合理，长文目录、标题、代码和表格清晰，支持浅色、深色与打印。明确区分事实、推断、结论与未解决问题，关键结论关联原始证据，并安全转义不可信内容。HTML 是可再生产物，不是原始事实来源。

## 技术与工程原则

Python、uv、Typer、Pydantic 和 JSON Schema、YAML、标准库 sqlite3、JSONL、pytest、Jinja2 + CSS。插件初期使用明确的 Python Protocol / Registry，真实需要多实现 Hook 时再评估 pluggy。CLI-first，不需要后台服务、Web 应用、前端框架、ORM、复杂调度器或 Cordis。新增依赖须说明必要性和维护成本。

有已知正常版本时，以行为链路为基线，而非只比较代码形式。新增兜底逻辑不得替代或绕过已有主路径，除非目标明确要求改变主路径。

## 路线图与阶段门

- M0：初始化、架构说明、ADR、核心契约草案、两个示例。
- M1：最小 Work 闭环、SQLite 事件存储及状态重建。
- M2：接入项目的 Codex 入口、跨会话 Context、Checkpoint 和 Handoff。
- M3：HTML 时间线、技术复盘与开发历史查询。
- M4：抽取插件系统、Capability Registry 和固定内部扩展点。
- M5：两个真实接入项目的接入、兼容升级与插件替换验证。
- M6：Learning / Delivery / Experimental Profiles、接入项目插件回流和跨接入项目经验共享。

每阶段完成设计、实现、测试、失败场景验证及 Checkpoint，用户审查后决定是否进入下一阶段。Codex 负责脚手架、实现、测试、文档、机械重构，运行必要测试并说明依赖、接口、目录及架构风险；用户决定重要架构取舍，审查 Project / Work / Event / Plugin Contract 和阶段 Checkpoint。
