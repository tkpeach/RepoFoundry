---
name: delivery-blast-radius
description: Assess change blast radius, API boundaries, and architectural impact.
contract_version: "1"
requires: [delivery-guidance]
provides: [delivery-blast-radius-guidance]
---

# 变更影响面与架构边界控制 (delivery-blast-radius)

为了防止 Agent 在长时间开发中产生范围漂移（Scope Creep）与无意识的大面积重构，接入项目应在 Checkpoint 与交接时核实影响面。

## 影响面核查清单

1. **依赖隔离**：是否新增了第三方依赖库或升级了关键依赖？
   - 若有，必须在 Checkpoint 中说明该依赖的必要性、开源协议与维护成本。
2. **跨模块接口**：改动是否涉及模块对外暴露的公共 API、数据结构或数据库 Schema？
   - 保持向后兼容，若有非兼容变更须在未解决风险中显式标出。
3. **受保护资产保护**：
   - 严禁触碰未授权的目录（例如 `.env`、线上部署流水线、核心密钥配置文件）。
4. **代码改动与任务目标高度一致**：
   - 避免附带“顺手重构”无关文件，保持单次 Work 的原子性。
