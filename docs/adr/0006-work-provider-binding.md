# ADR 0006：固定版本与 Work 提供者替换

M5 实现与复验完成，等待用户审查。长期要求见 [PROJECT_BRIEF.md](../../PROJECT_BRIEF.md)。

## 取舍

- 接入项目固定使用的 RepoFoundry 版本。兼容升级复用项目 Manifest、插件和事件库。
- RepoFoundry 发行代码通过 `WorkProviderBinding` 绑定一个框架插件标识和受信任的服务工厂。CLI 读取绑定对应的统一 `PLUGIN.md`，校验标识、契约和 `work` / `checkpoint` 能力，再走原有注册表和 Work 扩展链路。项目插件按能力名依赖提供者，框架文件名和工厂由固定版本决定。
- 工厂接收项目根目录、已解析的 Manifest 和已组合的 Work 扩展。替换保留当前服务操作、关闭门禁、事件模型和存储位置。绑定或入口无效时解析失败，事件库保留原状。
- 仓库的默认提供者为 `work-checkpoint`。

试点和验证过程见 [M5 测试记录](../../tests/m5/README.md)。
