---
name: verification-evidence
description: Record what was checked, which evidence supports each claim, and what remains open.
contract_version: "1"
requires: [checkpoint]
provides: [verification-evidence-guidance]
contributes:
  work.checkpoint.annotate:
    - verification_status: failed
      text: Keep a reference to the failing input and outcome, and state what still needs checking.
---

# 验证范围与证据

开始受跟踪的专题之前，约定本轮需要回答的问题及检查条件。可以用可定位的原文、人工核对或实验数据建立证据，写清其适用范围。

记录 Checkpoint 前核对四项内容：

1. 写下实际完成的操作与范围，区分阅读、推导、最小实验和目标环境实测。
2. 为关键观察保留可定位的出处，例如文档小节、样例输入或结果文件。记录现象和解释假设时注明各自的性质。
3. 按本轮验证条件填写通过、失败、未运行、受阻或未知。实验反例可以是有效结果，验证状态依据约定的检查条件填写。
4. 在未解决事项中留下接手者能够继续的一个动作或问题。

接手时先读最近 Checkpoint，再按需查看证据和历史。失败提醒随显式写入的 Checkpoint 保存。
