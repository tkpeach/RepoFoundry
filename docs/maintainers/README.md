# RepoFoundry 维护入口

- [需求基线](PROJECT_BRIEF.md)记录长期需求和阶段门。
- [架构](ARCHITECTURE.md)说明现行实现及内部扩展点。
- [里程碑](MILESTONE.md)记录阶段状态、验收结论与待验证事项。
- [ADR](adr/)与[设计记录](design/)保留关键取舍和设计过程。
- [M5 接入验证](validation/m5.md)和 [M6 验收](validation/m6.md)保留试点环境、复验步骤与范围。自动化测试留在仓库的 `tests/`。

接入指南和示例以现行命令、契约和可观察行为为准。发布时按[接入与发行边界](adr/0009-distribution-boundary.md)核对 wheel 和源码发行包。
