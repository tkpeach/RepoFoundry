# GitHub Copilot 指令模板 (.github/copilot-instructions.md)

> 将以下内容放置在接入项目的 `.github/copilot-instructions.md` 中。GitHub Copilot 及其 Chat 插件会自动读取此指令集。

```markdown
# Instructions for RepoFoundry Integration

When generating code, tests, or assisting with repository workflows:
- Check existing context with `repofoundry context`.
- Follow the lifecycle: `work open` -> `work criteria` -> `work checkpoint` -> `report handoff` -> `work close`.
- Never bypass the closure gate: `work close` requires an explicit `--reason` and a verified `passed` checkpoint under the current criteria.
- Prefer recording real verification evidence with `--evidence` or `--capture-git`.
```
