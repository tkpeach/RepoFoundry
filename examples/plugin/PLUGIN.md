---
name: sample-project-plugin
description: 接入项目自定义插件示例，演示如何定义团队规范与失败注解
contract_version: "1"
requires:
  - checkpoint
provides:
  - sample-workflow
contributes:
  work.checkpoint.annotate:
    - verification_status: failed
      text: 验证失败时：请在交接中记录复现命令与失败日志摘要。
---

# 团队工作流扩展指引

这是一个示例项目插件。接入项目可通过将类似文件放置于 `.foundation/plugins/<name>/PLUGIN.md` 来为 Agent 提供定制化的工作流引导。
