# 团队协作与沟通最佳实践 (Team Collaboration & Communication)

RepoFoundry 不仅是一个 CLI 工具，更是**连接团队成员（架构师、日常开发者、代码审查者、AI Agent）的工程沟通基础设施**。

本指南从“易于接入项目的所有人使用、易于沟通”的角度，介绍如何将 RepoFoundry 融入日常团队开发，消除信息不对称与交接损耗。

---

## 团队多角色使用指南 (Role-based Workflows)

一个健康的工程项目中存在多种角色，每个人在不同场景下各取所需：

```text
┌─────────────────┐       ┌──────────────────┐       ┌─────────────────┐
│   技术主管/架构师  │       │    日常业务开发    │       │   评审员/QA测试   │
│  - 制定验收基准   │       │  - 记录真实进度   │       │  - 核查实测证据  │
│  - 统一插件与规范 │       │  - 跨会话一键恢复 │       │  - 审查离线报告  │
└────────┬────────┘       └────────┬─────────┘       └────────┬────────┘
         │                         │                          │
         └─────────────────┐       │       ┌──────────────────┘
                           ▼       ▼       ▼
                     ┌───────────────────────────┐
                     │    RepoFoundry 事实基础库   │
                     │  (SQLite / JSONL / HTML)  │
                     └─────────────▲─────────────┘
                                   │
                     ┌─────────────┴─────────────┐
                     │          AI Agent         │
                     │   - 遵循门禁与行为树       │
                     │   - 自动生成交接凭证       │
                     └───────────────────────────┘
```

### 1. 架构师与技术主管 (Architects & Tech Leads)
- **职责**：把控技术方向、防范架构腐化。
- **最佳实践**：
  - 在 `.foundation/project.yaml` 中固化团队规范（如 `verification.kind: automated` 与测试命令）。
  - 在 `.foundation/plugins/` 下编写团队私有规范插件（参考[插件模板](../../examples/templates/plugins/PLUGIN.md)），在测试失败时自动提醒开发者和 Agent 附上复现脚本。
  - 使用 `repofoundry report review --output review.html` 定期复盘项目里程碑中的技术负债与失败集中点。

### 2. 日常业务开发者 (Developers)
- **职责**：高效推进功能交付、修复缺陷。
- **最佳实践**：
  - **告别上下文遗忘**：每次接手任务前，先运行 `repofoundry work resume WORK_ID` 快速恢复前情提要。
  - **杜绝口头同步**：在与同事讨论前，先打一个 `work checkpoint`，写清进度与未解决事项。
  - **下班/换班零负担**：下班前生成 `handoff.html`，发送给交接同事，不必再写冗长的聊天记录。

### 3. 代码审查员与测试 (Reviewers & QA)
- **职责**：守卫代码质量、验证边界。
- **最佳实践**：
  - **证据导向审查（Evidence-based Review）**：审查 PR 时，先阅读作者提交的 `handoff.html` 离线交接报告。重点查看：
    1. 验证条件（Criteria）是否严格覆盖了需求？
    2. 检查点里的 `--evidence` 是不是真实命令的输出？
    3. `--unresolved` 里是否还有遗留隐患未清理？
  - **复现验证**：根据报告里注明的测试命令直接本地复跑。

### 4. AI Agent（AI 辅助开发）
- **职责**：自动编写代码、生成测试用例。
- **最佳实践**：
  - 严格遵守接入项目配置的提示词规则（参见 [AI Agent 接入全景指南](agent-integration.md)）。
  - 遇到阻塞如实标记 `blocked`，测试未过如实标记 `failed`，通过证据链与人类建立确定性信任。

---

## 三大核心协作场景与沟通模板

### 场景一：跨人员 / 跨班次交接 (Shift Handoff)

传统口头交接容易遗漏关键边界。推荐使用标准化交接流：

1. **发起方**：
   ```bash
   # 1. 记录最后一次打卡
   repofoundry work checkpoint WORK_ID \
     --progress "已完成核心逻辑，但第 3 个边缘用例仍有超时" \
     --verification failed \
     --scope "并发压力测试" \
     --evidence "timeout after 5000ms" \
     --unresolved "需要在 Linux 环境验证 epoll 调度" \
     --capture-git

   # 2. 导出自包含 HTML 报告
   repofoundry report handoff --work WORK_ID --output handoff.html --history --embed-json
   ```
2. **沟通话术**（可配合 [交接简报模板](../../examples/templates/collaboration/handoff-brief.md)）：
   > “Hi @team，我已更新任务 `WORK_ID`。目前核心逻辑已就绪，但发现并发超时 Bug。已生成 `handoff.html` 报告，内含失败日志与未决事项。接手人可运行 `repofoundry work resume WORK_ID` 接着调试。”

3. **接手方**：
   打开浏览器查看 `handoff.html`，在终端运行 `repofoundry work resume WORK_ID`，无缝切入。

---

### 场景二：PR / MR 评审与质量门禁联动 (PR Review Gate)

在 Pull Request 描述中附带 RepoFoundry 的验收事实：
1. **开发者**在 PR 描述中粘贴：
   - 任务 WORK_ID
   - 验收标准（Criteria）及为什么满足
   - 最终通过的测试命令与 `--evidence`
2. **审查者**通过 `repofoundry work status --all` 或查看交接 HTML 核实：
   - 是否已经满足当前 Criteria
   - 是否通过了全量回归测试
3. 审查通过后合入代码，并运行 `work close WORK_ID --reason "PR #102 approved and merged"`。

---

### 场景三：里程碑复盘与经验沉淀 (Milestone Retrospective)

在版本发布或 Sprint 结束后，组织技术复盘：

1. **生成复盘报告**：
   ```bash
   repofoundry report review --output sprint-review.html
   ```
2. **团队讨论（对照 [复盘模板](../../examples/templates/collaboration/retro-review.md)）**：
   - 分析所有标记为 `failed` 的检查点，探讨为什么这几个地方容易踩坑。
   - 检查历史中记录的 `human-judgment` 决策，评估当时的折衷现在是否有效。
3. **跨项目共享经验**：
   如果有通用的防坑指南，使用 `repofoundry experience export` 导出为标准 JSON，并沉淀到团队知识库。
