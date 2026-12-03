# CLI 命令与工作流速查表 (Cheatsheet)

本速查表为接入项目的工程师与 AI Agent 提供最完整、高频的命令用法与场景指南。所有命令支持 `--help` 查看原生参数帮助。

---

## 常用工作流一览 (Workflow Quick Cards)

### 场景 1：日常开工至交接（经典循环）
```bash
# 1. 检查是否存在未完成工作
repofoundry context

# 2. 开工立项
repofoundry work open "修复登录超时 Bug"
# -> 得到 WORK_ID

# 3. 确立验收标准
repofoundry work criteria WORK_ID --text "在断网重连下能够正常提示并自动重试，单测通过" --reason "定义修复验收门禁"

# 4. 实现并打卡存证
repofoundry work checkpoint WORK_ID \
  --progress "完成断网拦截器实现，补充异常用例" \
  --verification passed \
  --scope "拦截器单测与集成测试" \
  --evidence "pytest tests/test_login.py" \
  --capture-git

# 5. 生成离线交接报告（交接给同事或备查）
repofoundry report handoff --work WORK_ID --output handoff.html --history

# 6. 验收通过后关闭
repofoundry work close WORK_ID --reason "功能验证通过，PR #102 已审查合并"
```

### 场景 2：跨会话接手与恢复
```bash
# 1. 查询当前未关闭的任务清单
repofoundry work status

# 2. 恢复指定任务的上下文与进度
repofoundry work resume WORK_ID --history
```

### 场景 3：测试失败时的如实记录
```bash
# 测试失败绝不造假，如实存证以便后续突破
repofoundry work checkpoint WORK_ID \
  --progress "完成了核心逻辑，但在边界用例 test_timeout 上触发了断言失败" \
  --verification failed \
  --scope "核心逻辑全量测试" \
  --evidence "AssertionError: expected 5000ms but got 12000ms" \
  --unresolved "需要排查连接池在 macOS 上的超时触发机制"
```

---

## 核心命令分类字典 (Command Reference)

### 1. 配置与诊断 (Diagnostics & Config)

| 命令 | 常用示例 | 作用说明 |
| :--- | :--- | :--- |
| `doctor` | `repofoundry doctor .` | 检查接入项目的 `.foundation/project.yaml` 格式、能力声明与协议版本 |
| `schema` | `repofoundry schema project`<br>`repofoundry schema work`<br>`repofoundry schema event` | 导出系统内置的 JSON Schema，供 IDE 或外部工具进行校验 |
| `codex-entry` | `repofoundry codex-entry` | 打印建议放入项目 `AGENTS.md` 的基础引导说明（纯文本输出，不修改文件） |

### 2. 工作生命周期 (Work Lifecycle)

| 命令 | 常用参数与示例 | 作用与注意事项 |
| :--- | :--- | :--- |
| `work open` | `repofoundry work open "功能名称"` | 开启一项新任务，返回 `WORK_ID` (UUID) |
| `work criteria` | `repofoundry work criteria WORK_ID --text "标准说明" --reason "设定理由"` | 为工作项设置或更新验收门禁。**门禁变更会重置验证状态为 unknown** |
| `work run-check` | `repofoundry work run-check WORK_ID`<br>`[-c "pytest tests/"]`<br>`[-p "完成修复"]` | **自动执行项目验证命令**，自动捕获退出码、耗时与控制台输出，打卡为机器客观事实（`kind: fact`）检查点 |
| `work checkpoint` | `repofoundry work checkpoint WORK_ID`<br>`--progress "已完成X"`<br>`--verification passed`<br>`--scope "单测覆盖"`<br>`--evidence "日志或命令"`<br>`[--unresolved "待办"]`<br>`[--capture-git]`<br>`[--kind fact]` | 追加进度检查点。<br>`--verification` 枚举值：`passed`、`failed`、`blocked`、`not-run`、`unknown`。<br>`--evidence` 必填（或加 `--capture-git`） |
| `work evidence` | `repofoundry work evidence WORK_ID --text "关键决策" --kind human-judgment` | 记录补充事实或决策。`--kind` 可选：`fact`、`human-judgment`（默认）、`agent-inference` |
| `work status` | `repofoundry work status`<br>`repofoundry work status --all` | 查看当前未关闭的工作列表。加 `--all` 包含历史已关闭工作 |
| `work close` | `repofoundry work close WORK_ID --reason "关闭理由"` | 严格门禁：**当前必须存在针对现行 criteria 的 passed 检查点，且提供非空理由**，否则拒绝关闭 |
| `work verify-closed` | `repofoundry work verify-closed [WORK_ID]`<br>`[--require-fact]` | **CI 流水线守门员**：校验特定 Work 或全仓所有任务是否均已合法通过验收并关闭（未关闭或未通过则非零退出） |

### 3. 上下文与跨会话恢复 (Context & Handoff)

| 命令 | 常用示例 | 作用说明 |
| :--- | :--- | :--- |
| `context` | `repofoundry context`<br>`repofoundry context --for-agent`<br>`repofoundry context --history` | 查看全局未完成工作和最近检查点。加 `--for-agent` 输出紧凑高信噪比视图（省 85% Token）；加 `--history` 返回历史事件 |
| `work resume` | `repofoundry work resume WORK_ID`<br>`repofoundry work resume WORK_ID --for-agent` | 恢复指定任务的状态。加 `--for-agent` 输出适合作为 Agent 提示词前置上下文的紧凑卡片 |
| `work handoff` | `repofoundry work handoff WORK_ID [--history]` | 输出交接专用的结构化 JSON 数据 |

### 4. 离线报告生成 (Offline Reports)

所有报告均为**自包含离线 HTML**，无 CDN 依赖，内置自适应深浅色及打印样式。

| 命令 | 常用示例 | 作用说明 |
| :--- | :--- | :--- |
| `report handoff` | `repofoundry report handoff --work WORK_ID --output handoff.html --history --embed-json` | 生成最完整的任务交接报告，内嵌验证状态、Git 证据与 JSON 快照 |
| `report pr-body` | `repofoundry report pr-body --work WORK_ID`<br>`[--output pr.md]` | **生成面向 GitHub/GitLab PR 的 Markdown 审阅简报**，内嵌任务目标、验收门禁、机器客观证据与本地复验指引 |
| `report timeline` | `repofoundry report timeline --output timeline.html [--work WORK_ID]` | 生成事件推进的完整时间线 |
| `report review` | `repofoundry report review --output review.html [--work WORK_ID]` | 生成技术复盘报告，汇集历史失败、关键决策与未解决事项 |

### 5. 历史查询与事件管理 (History & Events)

| 命令 | 常用示例 | 作用说明 |
| :--- | :--- | :--- |
| `history` | `repofoundry history`<br>`repofoundry history --work WORK_ID`<br>`repofoundry history --type CheckpointRecorded`<br>`repofoundry history --offset 50`<br>`repofoundry history --event EVENT_ID` | 只读查询事件。支持按任务、类型、断言分类筛选与分页查询。支持直接读取单条大事件 |
| `events export` | `repofoundry events export > events.jsonl` | 按追加顺序将所有事件导出为标准 JSONL |
| `events import` | `repofoundry events import events.jsonl` | 将 JSONL 导入到当前项目的事件库中（带事务保护与门禁校验） |

### 6. 插件与 Profiles (Plugins & Profiles)

| 命令 | 常用示例 | 作用说明 |
| :--- | :--- | :--- |
| `plugins resolve-work` | `repofoundry plugins resolve-work` | 解析当前生效的框架与项目插件，输出依赖排序与各插件入口路径 |
| `plugins inspect-project`| `repofoundry plugins inspect-project` | 检查项目私有插件目录下的 `PLUGIN.md` 合规性 |
| `plugins prepare` | `repofoundry plugins prepare <NAME> --output review/PLUGIN.md` | 导出项目插件候选以供维护者审查 |

---

## 常见错误与排查技巧 (Troubleshooting)

### Q1：运行 `work close` 报错拒绝关闭？
- **原因**：RepoFoundry 拥有严格的质量闭环门禁。只有在**当前有效的验收条件**下记录过 `--verification passed` 的检查点，且提供了非空的 `--reason` 时才允许关闭。
- **解决办法**：
  1. 运行 `repofoundry work resume WORK_ID` 查看当前 criteria。
  2. 运行测试，通过后执行 `repofoundry work checkpoint WORK_ID --progress "..." --verification passed --scope "..." --evidence "..."`。
  3. 再次运行 `work close WORK_ID --reason "..."` 即可成功关闭。

### Q2：`--capture-git` 执行失败？
- **原因**：接入项目未初始化 Git 仓库，或者当前目录不在 Git 工作树中。
- **解决办法**：在项目根目录执行 `git init`，并进行首次提交后重试。

### Q3：报告或历史命令提示预算超限？
- **原因**：单次历史事件数量超过 50 条或内容超过约 32 KiB 预算。
- **解决办法**：
  - 报告命令：添加 `--work WORK_ID` 参数限定单个工作项的范围。
  - 历史查询：使用 `--offset <next_offset>` 进行逐批分页查阅。
