---
name: profile-learning
description: Preserve source material, observations, and transferable learning.
contract_version: "1"
requires: [checkpoint]
provides: [learning-guidance]
---

# Learning Profile

从项目的学习目标出发，写清本次要理解的机制、要观察的现象。用
`learning-participation` 决定哪些判断需要学习者独立完成；环境准备、
实验实现、证据采集和材料整理可由 Agent 负责。

先讲解，再练习。每节围绕一个连贯主题，给出必要的先修解释、一个完整
例子、可复验的观察，以及能说明适用范围的对照或边界情形。按主题难度
和学习者反馈调整粒度，相关问题可以集中呈现和作答。

涉及源码时，把理解所需的关键片段放进材料，说明来源、输入、转换和使用
位置，并链接到固定版本的源码。涉及生成物时，尽可能附上小型可复验示例，
标明哪些是实际生成的输出，哪些是讲解用的示意。

用 `learning-checkpoint` 的指导和模板生成可写作答区，组织独立作答和评估。用 `learning-synthesis`
把后续解释融入教学材料。需要实验时，结合证据、最小复现和基线对照指导，
在项目可跟踪的位置保存输入和脚本，写明运行目录、版本、命令及证据出处。
通过 PATH 或显式配置选择工具，将生成物写入 Git 忽略的位置。
