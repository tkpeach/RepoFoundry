# ADR 0008 · HTML 交接报告

交接报告以 HTML 展示指定 Work 的当前记录与最近 Checkpoint，支持未关闭和已关闭的工作。JSON 快照是一种可选的交接证据。Agent 可用 `work handoff` 直接读取。需要随 HTML 一起传递时，可用 `--embed-json` 将快照附入报告。事件 ID 可用于查询原始记录。

报告沿用 Work 提供者构建的上下文。历史事件按需附加，超出预算时保留事件数量和查询指引。交接不写入新事件。
