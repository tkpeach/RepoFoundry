---
name: learning-checkpoint
description: Pause dependent work for a learner's independent answer and record the assessment.
contract_version: "1"
requires: [learning-participation-guidance, verification-evidence-guidance]
provides: [learning-checkpoint-guidance]
---

# 独立推理检查点

在项目约定的位置用同目录下的 [检查点模板](checkpoint-template.md) 建立记录。每题围绕一个学习目标，从机制解释（C1）、盲预测（C2）、正确性判断（C3）和调试或迁移（C4）中选合适的类型。

1. **出题。** 保存 `pending` 记录，写明依赖该题的任务。讲解示例和热身与独立题分开，完整输入紧挨对应题目。数值题给定数值，符号题说明哪些量保持为符号，源码题给出阅读入口。写明适用条件以及要交什么，必要时给答案骨架或用不同输入演示格式。若构造输入本身是学习目标，在题面写明「自行构造输入」，给出起点、允许改动的范围、应检验的条件和交付物。独立题的实测输出和会直接提示答案的材料单独保存，待答期间从题面、Work 证据、历史备注和交接里省略。
2. **等待。** 暂停依赖该题的工作，保留已完成的工程成果。在项目的恢复入口保留待答题路径。若有 Work，也可在最近 Checkpoint 引用该路径和当前阻塞。新会话按路径读取学习记录，再判断哪些任务可以继续。需要独立作答时，等学习者主动回答。
3. **评估。** 先保留学习者的原答，再读取用于核对的材料。逐项说明哪些正确、哪些需要修正、哪些仍缺证据，并引用源码、实验或其他可查证材料。已有作答可直接评估，未答题或未答子项显式标记；仍待作答的题保留 `pending`。可参考 `learning-participation` 的尺度。达到目标时记录 `passed`，需要修正时记录 `needs_review`，提供提示并用新案例复测。
4. **继续。** 通过或学习者明确允许跳过后继续依赖任务。跳过记录为 `skipped_explicitly`，学习结果按跳过统计。工程验证结果从工程证据记录，学习结果从实际作答及评价记录。

检查点文件是学习状态的来源。出题、等待、材料揭示和评价由 Agent 与学习者执行，RepoFoundry Work 保存工程记录与交接引用。

项目可在一份学习文档中放多道相关题，将题面、输入、作答格式和对应作答区放在一起。作答可用要点、短文、代码、伪代码或分步推导，按题目的交付要求选择。
