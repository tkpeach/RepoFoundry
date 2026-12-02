# Claude Code 规则模板 (CLAUDE.md)

> 将以下内容加入接入项目的 `CLAUDE.md` 中。Claude Code 会自动加载并在执行任务时遵守。

```markdown
# RepoFoundry Workflow Guidelines

This project uses RepoFoundry to track development context, checkpoints, and verification evidence.

## Guidelines for Claude Code:
1. When starting a non-trivial task, check `repofoundry context` to inspect existing work.
2. For new tasks, open an item: `repofoundry work open "<TITLE>"`.
3. Immediately declare verification criteria:
   `repofoundry work criteria <WORK_ID> --text "<CRITERIA>" --reason "<REASON>"`
4. Discover plugins if needed: `repofoundry plugins resolve-work`.
5. After testing or significant implementation, record a checkpoint:
   `repofoundry work checkpoint <WORK_ID> --progress "<PROGRESS>" --verification <passed|failed|blocked> --scope "<SCOPE>" --evidence "<TEST_OUTPUT_OR_LOG>" --capture-git`
6. Always be truthful: if tests fail, record `failed`. Do not mask verification failures.
7. Before ending session or asking for user review:
   `repofoundry report handoff --work <WORK_ID> --output handoff.html --history`
8. Only close work when verification passes and you provide a concrete reason:
   `repofoundry work close <WORK_ID> --reason "<REASON>"`
```
