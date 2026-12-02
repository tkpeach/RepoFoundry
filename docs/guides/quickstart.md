# 3 分钟快速上手指南 (Quick Start)

欢迎使用 RepoFoundry！本指南面向**接入项目的所有人**（人类工程师、技术主管以及 AI Agent），以最短路径带领你在 3 分钟内完成接入，并体验完整的工作流闭环。

---

## 核心工作流一览

RepoFoundry 将开发任务组织为一个**可追溯、防遗忘、防造假**的闭环：

```text
 ┌──────────────┐      ┌─────────────────┐      ┌──────────────────┐
 │  work open   │ ───> │  work criteria  │ ───> │ work checkpoint  │
 │  立项开启工作 │      │ 明确验收门禁条件 │      │ 验证存证与进度打卡│
 └──────────────┘      └─────────────────┘      └────────┬─────────┘
                                                         │ (循环迭代)
                                                         ▼
 ┌──────────────┐      ┌─────────────────┐      ┌──────────────────┐
 │  work close  │ <─── │  report handoff │ <─── │   work resume    │
 │  安全验收关闭 │      │ 生成离线交接报告 │      │ 跨会话一键恢复环境│
 └──────────────┘      └─────────────────┘      └──────────────────┘
```

---

## 第一步：接入与初始化（耗时 1 分钟）

### 1. 确保项目受 Git 管理
RepoFoundry 要求接入项目纳入 Git 版本控制：
```bash
# 如果是全新项目：
git init
```

### 2. 安装 RepoFoundry
使用项目 Python 环境安装 wheel 包：
```bash
python -m pip install repofoundry  # 或 pip install /path/to/wheel
```

### 3. 创建最小配置文件
在项目根目录创建 `.foundation/project.yaml`（或直接使用[模板库](../../examples/templates/manifests/)）：

```yaml
protocol_version: "0.1"
event_store: .foundation/events.sqlite3
capabilities: [work, checkpoint]
verification:
  kind: manual
  description: 人工审查运行结果、代码变更与关键日志
recording_policy: advisory
```

> 💡 **提示**：如果有自动化测试套件（如 pytest、npm test、cargo test），可将 `kind: manual` 改为 `kind: automated` 并配置 `command`。

### 4. 运行诊断检查
```bash
repofoundry doctor .
```
若输出 `Manifest valid`，说明接入配置已生效！

---

## 第二步：开启你的第一个追踪任务（耗时 1 分钟）

### 1. 立项开工 (work open)
```bash
repofoundry work open "重构数据解析模块并补充单元测试"
```
**输出示例**：
```text
Work opened and persisted: 3f8a42b1-5e91-4c12-8921-9a7c39b1a001
```
请复制返回的 `WORK_ID`（UUID），后续操作都基于此 ID。

### 2. 设立验收标准 (work criteria)
明确的验收条件是防止任务烂尾、防止 Agent 随意关闭任务的关键：
```bash
repofoundry work criteria 3f8a42b1-5e91-4c12-8921-9a7c39b1a001 \
  --text "所有测试用例通过，且对异常输入有明确的报错提示" \
  --reason "确立本次重构的验收交付门禁"
```

---

## 第三步：开发推进与验证存证（耗时 1 分钟）

### 1. 记录检查点 (work checkpoint)
编写代码并运行测试后，记录一个检查点：

```bash
repofoundry work checkpoint 3f8a42b1-5e91-4c12-8921-9a7c39b1a001 \
  --progress "已完成解析函数实现并通过基准测试" \
  --verification passed \
  --scope "核心解析函数与用例测试" \
  --evidence "pytest tests/test_parser.py 全部通过 (3 passed)" \
  --capture-git
```

- `--verification`：可选 `passed`（通过）、`failed`（失败）、`blocked`（受阻）、`not-run`（未运行）、`unknown`（未知）。
- `--capture-git`：自动抓取当前 Git 工作树状态作为客观证据。
- **实事求是**：如果测试报错，请记录 `--verification failed`，并将错误日志作为证据，系统会自动引导下一步交接。

### 2. 遇到关键技术决策时附加证据 (work evidence)
```bash
repofoundry work evidence 3f8a42b1-5e91-4c12-8921-9a7c39b1a001 \
  --text "架构决策：由于第三方解析器内存占用过高，采用自建流式解析" \
  --kind human-judgment
```

---

## 第四步：会话恢复、交接与关闭

### 1. 跨会话/换人接手时恢复上下文 (work resume)
第二天上班、换一台机器或由新的 AI Agent 接手时，只需一行命令恢复所有记忆：
```bash
repofoundry work resume 3f8a42b1-5e91-4c12-8921-9a7c39b1a001
```

### 2. 导出精美的离线 HTML 交接报告 (report handoff)
在提交 PR、团队周会或请同事协助排查时，一键生成无外网依赖、排版美观的交接网页：
```bash
repofoundry report handoff \
  --work 3f8a42b1-5e91-4c12-8921-9a7c39b1a001 \
  --output handoff.html \
  --history \
  --embed-json
```
在浏览器中打开 `handoff.html`，即可看到清晰的状态指示、Git 变更记录、测试证据和未决事项。

### 3. 验收通过后安全关闭 (work close)
当满足设定的验收标准且有 `passed` 记录后，执行关闭：
```bash
repofoundry work close 3f8a42b1-5e91-4c12-8921-9a7c39b1a001 \
  --reason "重构完成，测试全绿，代码已合入主分支"
```
> ⚠️ **注意**：如果当前尚未记录针对该条件的 `passed` 检查点，RepoFoundry 门禁会严格拒绝关闭，杜绝“未测先关”！

---

## 接下来推荐阅读

- 查阅常用命令与参数：[CLI 命令与工作流速查表](cheatsheet.md)
- 配置你的 Cursor / Claude Code / Copilot：[AI Agent 接入与提示词全景指南](agent-integration.md)
- 团队沟通与交接标准：[团队协作与沟通最佳实践](team-collaboration.md)
- 直接使用模板：[开箱即用模板库指引](templates.md)
