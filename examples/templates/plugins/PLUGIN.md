---
# [必填] 插件名称，在项目插件及引入的框架插件中必须唯一
name: custom-workflow
# [必填] 插件的一句话说明，供插件解析和审查使用
description: 接入项目自定义开发工作流与检查点指引模板
# [必填] 契约版本，当前固定为 "1"
contract_version: "1"
# [可选] 依赖的前置能力列表，若需要扩展检查点建议依赖 checkpoint
requires:
  - checkpoint
# [可选] 对外声明提供的能力列表（不能与已有的框架内置能力冲突）
provides:
  - project-standards
# [可选] 扩展点规则定义。当前支持为不同验证状态的 Checkpoint 自动附加交接备注
contributes:
  work.checkpoint.annotate:
    - verification_status: failed
      text: 发生验证失败：请确保在本次交接报告中附上关键错误日志、复现命令及最小触发样例。
    - verification_status: blocked
      text: 任务遇到外部依赖阻塞：请在未解决事项中明确记录阻塞原因、阻碍方及预期解锁条件。
---

# 项目自定义开发规范与指引

本文件是接入项目的自定义插件入口（位于 `.foundation/plugins/<plugin-name>/PLUGIN.md`）。
当 Agent 运行 `repofoundry plugins resolve-work` 时，会发现并阅读本指引。

## 适用范围与团队约定

1. **验证标准**：在修改核心模块时，除了运行本地测试外，请核对是否符合团队设计规范。
2. **存证要求**：对于复杂的 Bug 修复，务必在 Checkpoint 中引用复现脚本或测试输出文件路径。
3. **未决事项**：如果当前会话未能完成全部工作，必须在 `--unresolved` 中列出清晰的下一步待办。
