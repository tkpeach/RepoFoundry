# ADR 0005：RepoFoundry 插件定位与边界

M4 最小契约已接受。实现、失败场景及 M3 行为对照见 [M4 阶段验收](../MILESTONE.md#阶段-checkpoint)。长期需求以 [PROJECT_BRIEF.md](../../PROJECT_BRIEF.md#扩展与报告) 为准。

## 设计取舍

- 框架插件和接入项目插件各自维护内容，共用 [版本化入口契约](../design/m4-plugins.md#统一入口契约)。入口契约版本与 RepoFoundry 版本分别管理。
- 首个 Work / Checkpoint 框架插件复用原 WorkService，以 M3 验证行为兼容。现有项目用原 Manifest 即可匹配。
- 插件组合失败时拒绝创建 Work 服务。项目扩展先开放声明式 Checkpoint 备注，提交后观察和关闭校验由底座内部注入。

## 待验证

更多框架插件的来源与匹配规则、指导冲突处理、Work 替换与数据兼容，以及固定版本接入和升级方式，见 [M4 插件设计草案](../design/m4-plugins.md)。项目侧只读检查与组合诊断见 [使用说明](../guides/m4-plugins.md)。
