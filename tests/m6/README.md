# M6 隔离验收记录

使用 Python 3.11 离线构建并安装 RepoFoundry wheel，保持仓库包版本。项目副本、临时打包源码、插件回流样例和共享文件均存于临时目录。原项目工作区由各项目自行管理。

## Profiles 与基线

- 从 M5 提交 `b17d127` 打开 Work，以同一 SQLite 库对比 M6。除安装目录不同导致的入口绝对路径外，插件解析、Context、Work 状态、历史和 JSONL 输出一致。两种原有离线 HTML 报告逐字节相同。
- `learning-notes` 使用 `149c6ab` 的隔离副本和 Learning Profile。原有 `python3 scripts/check_html.py` 通过 119 份 HTML 的检查。
- `llm-pitfall-lab` 使用 `3be5d15` 的隔离副本，组合 Delivery 和 Experimental Profiles。使用项目 Python 3.12 运行 `tests/checks/check_project.py docs --root .`，文档检查通过。验证范围限于项目文档检查和 RepoFoundry 交互。

## 跨项目验证

1. 在学习项目选择已记录的 Checkpoint，撰写一则交接经验并导出到工程项目的临时副本。用 `report experience` 渲染 HTML，检查事件引用、无源证据文件名、源事件不变及接收方未创建事件库。
2. 为学习项目配置一个带备注规则的项目插件，用 `plugins prepare` 生成入口候选。候选与原入口字节一致，旁侧脚本保持在源项目。
3. 在独立测试源码副本审查并登记该候选，构建另一 wheel。工程项目在 Delivery Profile 解析到框架提供的候选，新 Checkpoint 获得该插件的带来源备注。
4. 验证学习项目还保留同名插件时组合失败。移出测试副本的本地入口后，框架版本可用，原事件导出一致。

自动化回归使用 `uv run --locked pytest tests/m6 -q`。

## 学习专题示例

把示例复制到临时项目，确认纯学习组合只包含两个默认项目插件。复制两个可选插件后，解析顺序满足共享证据能力依赖。使用三个浮点数的顺序加法和 `math.fsum` 做实际对照，观察到 `0.0` 和 `1.0`。在失败 Checkpoint 中保留结果出处及来源提示，关闭门禁拒绝直接关闭。通过独立 CLI 进程恢复 Work 后，将可独立阅读的解释并入笔记索引，按重新明确的条件记录通过、关闭并导出带事件引用的经验。示例目录未写入事件库。
