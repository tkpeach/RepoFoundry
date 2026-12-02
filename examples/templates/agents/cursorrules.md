# Cursor 规则模板 (.cursorrules 或 .cursor/rules/repofoundry.mdc)

> 将以下内容保存为接入项目的 `.cursorrules` 文件，或放置在 `.cursor/rules/repofoundry.mdc` 中。
> Cursor 在执行编辑、终端命令或会话切换时会自动遵守本规范。

```markdown
---
description: RepoFoundry 开发与工作流跟踪规则
globs: *
---

# RepoFoundry 接入开发约束

本仓库接入了 RepoFoundry 跟踪基础设施。处理代码开发、缺陷修复或功能演进时，请遵循以下流程：

1. **会话开始检查**：在终端运行 `repofoundry context` 发现未完成的工作项。
2. **立项与准则**：处理跨步骤任务前，运行 `repofoundry work open "<TITLE>"`，并立即运行 `repofoundry work criteria <WORK_ID> --text "<CRITERIA>" --reason "<REASON>"` 设定验证边界。
3. **关键节点打卡**：
   - 运行测试或完成修改后，运行 `repofoundry work checkpoint <WORK_ID> --progress "<PROGRESS>" --verification <passed|failed|blocked|not-run> --scope "<SCOPE>" --evidence "<EVIDENCE>" --capture-git`。
   - 若测试失败，必须诚实记录为 `failed`，切勿假装通过。
4. **交接产出**：会话结束或请求人类审查时，运行 `repofoundry report handoff --work <WORK_ID> --output handoff.html --history` 并提示人类审查。
5. **严守关闭门禁**：仅在当前标准已通过（有 passed 检查点）且有明确理由时运行 `repofoundry work close <WORK_ID> --reason "<REASON>"`.
```
