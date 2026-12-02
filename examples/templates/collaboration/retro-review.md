# 技术复盘与经验沉淀模板 (Retrospective & Experience)

> 本模板用于在任务结束或里程碑交付后，由团队或架构师基于客观开发记录进行复盘，识别痛点，提炼可跨项目复用的经验。
> 可配合命令生成的离线复盘报告使用：`repofoundry report review --work WORK_ID --output review.html`

---

## 1. 复盘基本信息

- **复盘范围**：`Work ID [UUID]` 或 `里程碑版本 [vX.Y.Z]`
- **参与人员**：`@architect`, `@developer`, `@reviewer`
- **复盘时间**：`YYYY-MM-DD`
- **关联离线复盘报告**：`./review.html`

## 2. 过程回顾与时间线

> 💡 **提示**：可使用 `repofoundry report timeline --output timeline.html` 查看完整的事件推进链条。

- **任务发起与定标**：起初设定的验收条件是否合理？中途是否发生条件变更？
- **里程碑节点**：核心功能在何时实现？遇到了几次关键性的 Checkpoint？

## 3. 失败与异常深入分析 (Failures & Roadblocks)

> 从 `review.html` 中的「历史失败」小节提取记录为 `failed` 的检查点。

| 失败事件 ID | 当时尝试的方向 | 失败表现与错误日志 | 最终根因与突破方式 |
| :--- | :--- | :--- | :--- |
| `[EVENT_ID]` | 尝试使用全局锁 | 导致高并发下死锁 | 改用细粒度分段锁并增加超时 |
| `[EVENT_ID]` | 依赖旧版本解析库 | 偶发 JSON 畸变 | 升级版本并增加格式断言 |

## 4. 关键技术决策 (Decisions & Evidence)

> 提取通过 `work evidence` 记录的不可撤销决策或关键选型依据。

- **决策 1**：为何没有选择方案 A，而坚持使用方案 B？（附实测性能数据或兼容性考虑）
- **决策 2**：对边界情况做的取舍与妥协。

## 5. 可跨项目复用的经验沉淀 (Experience Export)

如果本次工作得出的结论或规避方案对其他项目或未来团队有重要参考价值，可提炼为跨项目经验：

```bash
# 示例：导出经验条目
repofoundry experience export \
  --source "当前项目/模块名" \
  --title "高并发场景下避免死锁的超时与分段锁规范" \
  --summary "在所有外部 I/O 与并发锁竞争处必须显式指定超时；在提交交接时附带压力测试日志。" \
  --kind human-judgment \
  --unresolved "在极端大包网络抖动下仍需进一步测试。" \
  --event <CHOSEN_EVENT_ID_1> \
  --event <CHOSEN_EVENT_ID_2> \
  --output experience-deadlock-prevention.json
```

- **经验总结**：`[一句话经验]`
- **适用边界**：`[什么场景下适用，什么场景下不适用]`
- **后续待验证事项**：`[在其他系统/语言移植时需要注意什么]`
