# AI Agent 工程交付行为准则 (Engineering Delivery Rules)

本仓库开启了 `profiles: [delivery]`。AI Agent 参与开发必须严格遵循以下原则：

## 1. 发现与对齐规范
- 在执行具体操作前，运行 `repofoundry plugins resolve-work --project .` 阅读生效的 Delivery 插件指导。

## 2. 纪律与操作要求
- **门禁先行**：开启 Work 后第一步必须使用 `repofoundry work criteria <WORK_ID>` 记录验收门禁与非预期边界。
- **真实验证**：代码改动后，优先使用 `repofoundry work run-check <WORK_ID>` 执行客观验证。禁止伪造或口头声称测试通过。
- **保护既有测试**：严禁删除现有测试用例或注释断言来规避测试失败。
- **PR 简报**：在准备提交人类审查前，运行 `repofoundry report pr-body --work <WORK_ID>` 输出清晰的审查要点。
