# AI Agent 接入与提示词全景指南

RepoFoundry 专为 **AI Native 软件仓库** 设计。它不侵入模型内部，也不是 Agent Harness（如 Codex、Claude Code、Cursor、Windsurf）；而是通过 **CLI-first** 和 **文件入口**，为所有接入该仓库的 AI Agent 提供确定性的开发记忆、验证证据和跨会话交接能力。

本指南帮助项目维护者快速为各类 Agent 配置提示词和行为准则，让 AI 真正成为遵循工程规范的可靠协作者。

---

## 为什么 Agent 需要专属提示词？

默认情况下，通用 Agent 在进入代码库时往往具有以下盲区：
1. **记忆易失**：模型 Context Window 会被大量代码输出冲刷或被会话重置截断，难以记住几天前的调试尝试。
2. **缺乏门禁意识**：Agent 可能在本地测试尚未通过、甚至根本没运行验证的情况下，声称任务已完成并草草结束。
3. **交接信息模糊**：离开当前会话时，没有留下格式化且客观的证据（如实测日志、当前未决问题、Git 状态）。

通过在项目中配置提示词规则，Agent 将学会主动使用 RepoFoundry 维护任务状态，形成**立项 -> 定标 -> 存证 -> 交接 -> 闭环**的严谨习惯。

---

## Agent 行为生命周期矩阵 (Behavior Trigger Matrix)

当接入项目配置了 RepoFoundry 规则后，Agent 在不同阶段应当触发的行为如下：

| 开发阶段 | 场景触发条件 | Agent 应当执行的命令 | 预期产出与行为 |
| :--- | :--- | :--- | :--- |
| **会话启动** | 开始新会话或响应用户综合需求 | `repofoundry context`<br>`repofoundry plugins resolve-work` | 检查是否有遗留未完成的工作；定位生效的框架与项目插件指南并阅读。 |
| **任务开工** | 用户指派非临时性修改或复杂重构 | `repofoundry work open "<TITLE>"` | 创建追踪单元，获取并保留 `WORK_ID`。 |
| **确立门禁** | 开工后立即执行（在编写大量代码前） | `repofoundry work criteria <WORK_ID> --text "..." --reason "..."` | 与用户明确本次任务的验收标准（测试命令、性能指标等）。 |
| **测试通过** | 本地运行测试成功、代码通过 Lint | `repofoundry work checkpoint <WORK_ID> --progress "..." --verification passed --scope "..." --evidence "..." --capture-git` | 固化真实测试输出与 Git 工作树快照。 |
| **测试失败** | 运行测试报错、类型检查不通过 | `repofoundry work checkpoint <WORK_ID> --progress "..." --verification failed --scope "..." --evidence "错误日志" --unresolved "待办"` | **诚实记录失败**。严禁隐瞒或伪造成 passed；为后续调试提供客观证据。 |
| **外部受阻** | 缺少外部依赖、等待团队接口部署 | `repofoundry work checkpoint <WORK_ID> --verification blocked --scope "..." --evidence "..." --unresolved "依赖项"` | 明确记录阻塞方与解锁条件。 |
| **关键决策** | 架构选型、妥协折衷、不可逆决定 | `repofoundry work evidence <WORK_ID> --text "决策内容" --kind human-judgment` | 永久记录决策理由，防止后续会话反复争论或推翻。 |
| **会话交接** | 会话即将结束、上下文预算吃紧、交由人类审查 | `repofoundry report handoff --work <WORK_ID> --output handoff.html --history --embed-json` | 生成精美离线交接报告，在回复中提示人类或接手 Agent。 |
| **任务闭环** | 验收测试全绿，代码已就绪准备合入 | `repofoundry work close <WORK_ID> --reason "..."` | 系统门禁校验：必须有当前 criteria 下的 passed 记录才允许关闭。 |

---

## 主流开发工具配置实战

我们将各类主流 IDE 与 Harness 的配置模版整理于 [`examples/templates/agents/`](../../examples/templates/agents/)。你可以直接复制使用：

### 1. 通用 Agent：`AGENTS.md`
将 [`examples/templates/agents/AGENTS.md`](../../examples/templates/agents/AGENTS.md) 放入项目根目录。大部分现代 AI 编码助手（如 RepoFoundry 内置工具、Aider、Gemini CLI 等）会自动读取此文件。

### 2. Cursor：`.cursorrules` 或 `.cursor/rules/`
在项目根目录创建 `.cursorrules`，或在 `.cursor/rules/repofoundry.mdc` 中添加配置：
```markdown
---
description: RepoFoundry 开发与工作流跟踪规则
globs: *
---
在处理本仓库非琐碎的代码修改前：
1. 运行 `repofoundry context` 发现未完成工作项。
2. 开启新任务时使用 `work open` 并立即使用 `work criteria` 明确验收标准。
3. 运行测试后使用 `work checkpoint` 打卡。测试失败如实记录为 failed，严禁伪造 passed。
4. 结束工作或交接前，运行 `repofoundry report handoff --work <WORK_ID> --output handoff.html --history`。
5. 任务关闭受门禁保护，必须在测试 passed 且有充分理由时才执行 `work close`。
```

### 3. Claude Code：`CLAUDE.md`
在项目根目录创建或追加到 `CLAUDE.md`：
```markdown
# RepoFoundry Guidelines
- Check context at start: `repofoundry context`
- Open tracked work: `repofoundry work open "<TITLE>"`
- Define verification criteria: `repofoundry work criteria <WORK_ID> --text "<CRITERIA>" --reason "<REASON>"`
- Record progress & tests: `repofoundry work checkpoint <WORK_ID> --progress "<P>" --verification <passed|failed> --scope "<S>" --evidence "<E>" --capture-git`
- Before finishing or asking for review: `repofoundry report handoff --work <WORK_ID> --output handoff.html --history`
- Strict close gate: only `work close` when criteria is met with a passed checkpoint.
```

### 4. GitHub Copilot：`.github/copilot-instructions.md`
在接入项目的 `.github/copilot-instructions.md` 中指明生命周期门禁要求，引导 Copilot Chat 在辅助开发时提醒执行 checkpoint 与 criteria 记录。

---

## 学习专题 (Learning Profile) 下的 Agent 导师提示词

当项目启用 `profiles: [learning]` 时，Agent 的职责从“替人写完代码”转变为“启发式引导人类独立思考”。可在 `AGENTS.md` 中增加如下提示词片段：

```markdown
### 学习模式 (Learning Profile) 行为准则
本项目处于学习研究模式：
1. **启发优先，禁止直接剧透**：不要直接给出完整解答或结论；先提供背景机理与可公开线索。
2. **出题与等待机制**：
   - 使用 `learning-checkpoint` 模板生成预测题；
   - 明确作答区域；
   - 在人类未填写并保存答案之前，不调用可验证脚本，也不提前揭示实测结果。
3. **核对与评价**：人类完成独立作答后，运行核对脚本，客观评价并记录知识缺口。
```
详细说明请参阅[学习专题接入](learning-topic.md)。
