---
name: delivery-test-integrity
description: Protect test suite fidelity, prevent test deletion or assertion weakening.
contract_version: "1"
requires: [delivery-guidance]
provides: [delivery-test-integrity-guidance]
contributes:
  work.checkpoint.annotate:
    - verification_status: failed
      text: 验证未通过：请记录真实失败日志与复现命令，严禁通过删改现有测试用例或弱化断言来规避失败。
    - verification_status: blocked
      text: 交付受阻：请在未解决事项中明确阻塞源头（外部依赖、未发布库或权限），并给出解阻推进路径。
---

# 测试保真度与防篡改守则 (delivery-test-integrity)

在 Agent 辅助开发中，模型常有“修改测试代码以迎合错误实现”的作弊倾向。本插件确立测试保真度硬性原则：

## 测试行为守则

1. **测试用例单调递增原则**：
   - 为新功能编写新测试；为 bug 编写最小复现测试。
   - 严禁删除既有用例或注释掉核心断言（`assert`）。
2. **区分生产代码与测试代码改动**：
   - 记录 Checkpoint 时核对改动文件清单。
   - 若必须重构原有测试代码（例如原有接口契约已正式废弃），必须在 Checkpoint 和理由中显式声明：“重构测试用例的原因及经确认的兼容性说明”。
3. **真实机器事实存证**：
   - 优先通过 `work run-check` 或保存包含退出码（exit code）的测试运行日志，拒绝“伪造测试全过”声明。
