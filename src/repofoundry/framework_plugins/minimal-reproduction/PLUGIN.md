---
name: minimal-reproduction
description: Preserve a small, repeatable case for a significant observed problem.
contract_version: "1"
requires: [verification-evidence-guidance]
---

# 最小复现

遇到值得解释或有回归价值的异常时，在修复或更换环境前保存仍能触发问题的最小输入与原始结果。

1. 记录触发条件、版本、运行入口、预期与实际结果。把结论限定在已观察的范围内。
2. 经项目授权后，将最小样例放入项目指定的复现目录，并在 Work 记录中留下可定位的引用。
3. 修复或厘清原因后，用同一输入复核。写明哪一步已复现、哪一步仍依赖缺失条件，及当前根因判断的依据。

学习专题可从案例提炼机制，工程交接可引用同一案例作为回归输入。
