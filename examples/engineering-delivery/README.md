# 令牌桶限流器工程交付示例 (Token Bucket Rate Limiter)

本目录是一个使用 RepoFoundry **Delivery Profile（工程交付模式）** 的生产级标准示例项目，演示完整的 AI Native 交付闭环：从需求规格设立、红绿 TDD 测试驱动、运行自动化存证、防作弊门禁拦截，到生成 PR 审阅简报和安全关闭任务。

---

## 项目快速概览

- **核心代码**：`src/limiter.py`（基于时间戳滑动的令牌桶算法实现）
- **测试套件**：`tests/test_limiter.py`（单测与突发流量边界测试）
- **验证入口**：`python3 -m unittest discover -s tests`

---

## 交付工作流操作示范

接入项目在工程交付中，遵循以下标准阶段：

### 1. 检查配置与插件解析
```bash
repofoundry doctor .
repofoundry plugins resolve-work --project .
```
`resolve-work` 将自动匹配加载 `profile-delivery` 及全套交付插件（规格门禁、测试保真防作弊、影响面评估与速审简报）。

### 2. 立项与确立验收门禁 (Spec First)
```bash
repofoundry work open "支持按客户端 IP 区分速率并修复并发透支 Bug"
# 获得返回的 WORK_ID
repofoundry work criteria <WORK_ID> \
  --text "所有单测通过；拒绝负数请求量；并发请求在耗尽令牌时返回 False；严禁删改现有边界用例" \
  --reason "确立限流器防御性边界交付门禁"
```

### 3. 红绿测试驱动与客观事实存证 (Red-Green & Run-Check)
编写触发失败的最小测试后，执行自动存证：
```bash
# 自动运行配置的 unittest 命令，捕获真实退出码与控制台日志，打卡为 fact 证据
repofoundry work run-check <WORK_ID> --progress "复现并发透支问题，测试处于预期失败状态"
```
修复代码后，再次执行存证：
```bash
repofoundry work run-check <WORK_ID> --progress "修复令牌补充逻辑并通过全部回归用例"
```

### 4. 导出 PR 描述与安全验收关闭
```bash
# 生成供 GitHub/GitLab PR 使用的 Markdown 审阅卡片
repofoundry report pr-body --work <WORK_ID>

# 安全关闭（若启用了 delivery profile，底座会校验必须具备真实通过证据）
repofoundry work close <WORK_ID> --reason "所有验收门禁已满足，真实测试通过且无遗留风险"
```
