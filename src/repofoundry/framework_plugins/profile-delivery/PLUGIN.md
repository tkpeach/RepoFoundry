---
name: profile-delivery
description: Hand off engineering work with explicit verification and evidence.
contract_version: "1"
requires: [checkpoint]
provides: [delivery-guidance]
---

# Delivery Profile (工程交付模式)

面向高质量生产代码与团队工程交付的开发指导。核心原则是：**客观事实为凭、验收标准在先、拒绝口头汇报、严禁弱化测试**。

## 核心交付准则

1. **立项与门禁在先 (Spec First)**：
   - 任务开启后，先通过 `work criteria` 建立严谨的验收门禁。
   - 门禁须清晰定义：功能成功路径、边界与异常处理、不可触碰的系统边界（Non-goals）。
   - 任何门禁修改都必须记录明确理由，修改后先前的验证状态自动重置。

2. **红绿驱动与真实存证 (Red-Green & Machine Fact)**：
   - 先编写或复现能够触发目标问题的测试用例，记录 `failed` 状态 Checkpoint 并捕获真实错误输出。
   - 实现业务代码直至测试通过。优先使用 `repofoundry work run-check` 自动运行测试并采集退出码与控制台日志，杜绝 Agent 手工编造通过日志。
   - 严禁为了让测试变绿而擅自删改既有用例或降低断言要求。

3. **变更影响面受控 (Blast Radius Assessment)**：
   - 时刻关注代码改动范围。利用 `--capture-git` 或差异分析，区分生产代码与测试代码的变动清单。
   - 若引入新依赖、涉及破坏性接口变更或修改敏感配置文件，必须在 Checkpoint 中明确说明理由。

4. **速审简报与安全验收 (Review Brief & Gate Closure)**：
   - 在准备合并前，使用 `report pr-body` 或 `report handoff` 生成高信噪比审阅简报（包含任务背景、改动影响、客观测试证据、妥协与残留风险）。
   - 关闭 Work 必须提供充分理由，且当前验收条件处于 `passed` 状态并拥有客观机器事实或可验证证据支撑。
