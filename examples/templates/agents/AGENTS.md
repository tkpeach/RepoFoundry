# AI Agent 工作准则模板 (AGENTS.md)

> 本模板可直接复制或合入接入项目的 `AGENTS.md` 或项目根目录说明中。它指导接入项目的所有 AI Agent（包括 Codex、Claude Code、Cursor、Windsurf、Gemini CLI 等）规范地使用 RepoFoundry。

---

## RepoFoundry 接入项目开发准则

本项目已接入 **RepoFoundry** 基础设施，用于持久化追踪任务上下文、记录验证证据、跨会话交接以及获取最佳实践插件指导。

作为本项目的 AI 开发者，你应当遵守以下协作准则：

### 1. 会话启动：检查上下文 (Session Start)

开始新会话或响应用户综合性任务时，首先检查是否有未完成的存续工作：

```bash
# 检查当前项目未完成的开发工作与最近检查点
repofoundry context

# 查看生效的插件指导并按需阅读 entry 路径指向的指引
repofoundry plugins resolve-work
```

如果存在与当前任务对应的 `WORK_ID`，可恢复该工作的详细历史：
```bash
repofoundry work resume WORK_ID --history
```

### 2. 任务立项与验收标准 (Task Planning & Criteria)

对于非临时性、跨步骤或需要复验的工程任务，开工前必须创建工作项并明确验收标准：

```bash
# 1. 打开工作项并获取 WORK_ID
repofoundry work open "简明准确的任务标题"

# 2. 声明本次工作的专属验收条件（不可或缺，关闭任务时需核对）
repofoundry work criteria WORK_ID \
  --text "具体可验证的标准，例如：核心逻辑通过单元测试且构建无错误" \
  --reason "设定本次任务的交付质量门禁"
```

### 3. 开发推进与证据存证 (Checkpoints & Verification)

在完成关键修改、执行本地测试或遇到严重阻碍时，应记录检查点。**事实第一，切勿隐瞒失败**：

```bash
# 测试通过时记录：
repofoundry work checkpoint WORK_ID \
  --progress "已完成核心实现并通过本地测试" \
  --verification passed \
  --scope "针对修改模块运行单元测试与集成测试" \
  --evidence "pytest tests/test_feature.py (4 passed)" \
  --unresolved "待补充边缘异常测试" \
  --capture-git

# 测试失败或遇到阻碍时如实记录：
repofoundry work checkpoint WORK_ID \
  --progress "完成代码编写，但遇到类型检查失败" \
  --verification failed \
  --scope "运行类型检查与核心测试" \
  --evidence "mypy 报错：Line 45 Incompatible type" \
  --unresolved "需要重构类型定义或与团队确认接口约定"
```

- `--verification` 状态枚举：`passed`（通过）、`failed`（失败）、`blocked`（阻塞）、`not-run`（未运行）、`unknown`（未知）。
- `--evidence` 必须提供真实凭据（如测试命令及结果摘要、日志文件路径等）。可结合 `--capture-git` 采集工作树状态。

### 4. 关键决策存证 (Key Decisions)

遇到技术选型、重大妥协或外部约束时，使用 `work evidence` 附加事实记录：

```bash
repofoundry work evidence WORK_ID \
  --text "架构决策：由于第三方库性能瓶颈，采用内存缓存方案替代直连查询" \
  --kind human-judgment
```

### 5. 跨会话与团队交接 (Handoff)

在结束当前会话、交出控制权或请求人类复查前，生成一份离线交接报告：

```bash
# 生成离线 HTML 交接报告（内嵌完整状态与历史）
repofoundry report handoff --work WORK_ID --output handoff.html --history --embed-json
```

并在会话总结中告知人类或接手方：当前 `WORK_ID`、已完成内容、实测状态以及 `handoff.html` 报告路径。

### 6. 任务关闭门禁 (Task Closure Gate)

任务彻底完成后才能关闭。**RepoFoundry 严格校验关闭门禁**：必须存在针对当前验证条件的 `passed` 检查点记录，以及清晰的关闭理由。

```bash
repofoundry work close WORK_ID --reason "所有功能实现完毕，验证测试全量通过，文档已更新"
```
