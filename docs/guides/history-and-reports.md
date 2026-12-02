# 历史查询与离线报告

历史查询、时间线和复盘读取接入项目已有的事件库。`PATH` 指接入项目根目录，`WORK_ID` 是已存在的 Work UUID。报告的保存位置与访问权限由接入项目决定。

## 查询开发历史

```sh
repofoundry history --project PATH
repofoundry history --project PATH --work WORK_ID --type CheckpointRecorded --kind human-judgment
```

结果较小时，命令以 JSON 数组按追加顺序输出完整事件；大量结果返回包含 `events`、`total`、`offset`、`returned`、`remaining`、`next_offset` 和指导的 JSON 对象。每批最多 50 条，事件内容按紧凑 JSON 的 UTF-8 字节数计不超过约 32 KiB；这个预算不包含外层格式与缩进。筛选选项可独立使用或组合：

- `--work`：限定单个 Work；不存在或 UUID 无效时返回错误。
- `--type`：`WorkOpened`、`CheckpointRecorded`、`WorkStatusChanged`、`EvidenceAttached` 或 `VerificationCriteriaSet`。
- `--kind`：`fact`、`human-judgment` 或 `agent-inference`，为记录者的分类，不证明真实性。
- `--offset`：从匹配结果的零基位置继续读取；使用返回的 `next_offset`，保持其他筛选条件不变。追加新事件可能改变总数，分页并非固定快照。
- `--event EVENT_ID`：显式完整读取指定事件，可与筛选条件组合，不可与非零 `--offset` 组合。

单条事件超出预算时，批次仅返回其 ID、Work ID、类型及省略提示；用 `--event` 显式获取完整内容。Agent 应结合当前问题逐批检查并判断相关性，核对原始事件及其引用；底座不推断语义优先级，不静默将部分结果当作完整历史。`context`、`work resume`、`work handoff` 和 `report handoff` 的 `--history` 超过相同范围时不输出部分历史，而是提示使用历史查询；当前工作投影不受此限制。

查询使用 SQLite 只读连接；事件库不存在、筛选值或偏移无效时返回非零，不创建事件库。当前仍读取整个事件流并在内存中过滤，输出分页不等于数据库读取优化。

## 历史报告

```sh
repofoundry report timeline --project PATH --output timeline.html
repofoundry report review --project PATH --work WORK_ID --output review.html
```

`timeline` 展示按追加顺序排列的事件；`review` 汇集历史失败、附加记录、验证条件及历史检查点中的未解决事项，并链接原始事件。可选 `--work` 限定某个 Work；省略时使用整个事件库。报告不自动推断根因或形成技术结论，历史事项不代表当前仍未解决。

离线 HTML 报告使用内嵌 CSS，不依赖 CDN，包含浅色、深色和打印样式，并对事件文本进行 HTML 转义。`--output` 必填，已有文件不会被覆盖；父目录必须事先存在。数据可能包含自由文本、Git 路径或其他项目记录，输出后由接入项目管理访问。

### 交互性与易用性设计

RepoFoundry 离线报告采用**零脚本原生交互架构**（Zero-JS），在不引入任何外部或内联 `<script>`、保障绝对安全与沙箱环境兼容的前提下，提供了丰富的交互与易用性支持：

- **⚡ 交互筛选工具条 (Interactive Filtering)**：在时间线与复盘报告顶部，提供分类单选切换胶囊（全部、🔴 仅失败、📎 附加证据、🎯 门禁变更），纯 CSS 即时响应显示或隐藏对应卡片，无需重新生成报告。
- **📋 紧凑视图切换 (Compact View Toggle)**：勾选紧凑模式可瞬间折叠冗长正文与 JSON，以单行高密度的形式呈现全量历史推进，方便快速扫描几十条历史事件。
- **🚀 接手行动看板 (One-Click Resume Hero)**：交接报告顶部突出显示当前 Work 的验证与关闭状态，并生成带一键全选复制（`user-select: all`）的 `repofoundry work resume <WORK_ID>` 恢复命令。
- **🔍 结构化呈现与原始 JSON 双重视图**：事件卡片优先以人类友好的结构化排版展示进度、验证范围、证据引用与未决事项警告框，同时提供 `<details>` 折叠层，方便需要时展开原始 JSON 进行核对。
- **📑 快捷跳转指示片 (Nav Chips)**：带状态计数的快捷跳转导航，一键定位到未解决事项、关键决策或交接快照。

报告明确标识所选 Work 或整个事件库的范围，并包含该范围的全部事件。范围超过 50 条或约 32 KiB 的事件内容预算时拒绝生成，提示使用 `history` 分批检查或用 `--work` 缩小范围；不会产生部分报告。单个 Work 仍超限时，目前不能生成该 Work 的报告，Agent 可分批读取后自行组织复盘，并引用完整事件。

若事件库不存在、工作 ID 不存在、历史流无效或输出路径不可写，命令返回非零。报告在读取与渲染成功后尝试创建文件。另见[跨会话续接与交接](context-and-handoff.md)。
