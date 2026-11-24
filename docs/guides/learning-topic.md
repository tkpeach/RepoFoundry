# 学习专题接入

在项目 Manifest 中设置 `profiles: [learning]`。RepoFoundry 会从已安装版本发现下列方法。项目在自己的 `AGENTS.md` 指向学习目标、当前任务和笔记索引即可。完整配置见[学习专题示例](../../examples/learning-topic/)。

## 插件与观察点

| 插件 | 适用场景 | 在哪里观察 | 写入或修改 |
| --- | --- | --- | --- |
| `learning-participation` | 根据学习目标选择人和 Agent 的分工。 | 开始任务时，逐项判断哪些工作需要人独立完成。 | 提供 L0/L1/L2、题量与评分参考。 |
| `learning-checkpoint` | 需要独立解释、预测、正确性判断或调试迁移。 | 出题、作答、评价与续接前。 | 从安装包读取模板，项目保存待答题、回答和评价。Work 可引用题目路径。 |
| `verification-evidence` | 需要交接或复验的学习专题。也可和工程插件组合。 | 写入 Checkpoint 前核对实际范围、出处和未决问题。接手时按需读取。 | 记录者填写核心字段，失败时现有扩展点追加带来源的提示。 |
| `learning-synthesis` | 维护专题笔记，结论已足以独立解释。 | 整理前查项目的索引，核对已有章节、证据和适用边界。 | Agent 在授权范围更新笔记和索引。 |
| `minimal-reproduction` | 出现值得分析或作为回归输入的异常。 | 修复前保存最小触发条件，之后按同一输入复验。 | Agent 将样例写到项目约定位置，在 Work 记录留出处。 |
| `baseline-comparison` | 有可运行的基线或独立参考，需要比较。 | 执行前固定条件和判据，执行后核对原始观察、对照差异和结论范围。 | Agent 保存实验过程与结果，在 Checkpoint 引用。 |

笔记格式、存放位置、实验命令和验收判据由接入项目决定。纯阅读或短问题可直接整理笔记，遇到需要复验或交接的任务再建 Work。

## 教学材料与记录

- 从项目入口链接学习目标、当前任务、待答题、教学材料和复验步骤。先提供完整讲解与示例，再呈现独立题。题面给全输入、适用条件与作答格式，独立题的实测输出在作答后核对。
- 学习记录保留待答状态、原答与评估。Work 记录工程进度、验证范围和证据引用，可以同时引用学习检查点以便续接。工程验证通过后，按实际作答和评估更新学习状态。
- 实验输入和脚本纳入 Git，命令注明运行目录和工具版本，生成物写入 Git 忽略的位置。需要随 Git 携带 Work 历史时，可版本化项目选定位置的 JSONL 事件归档，并按[事件导入导出](work-and-events.md#事件交换与可观察字段)恢复到本地事件库。
- `learning-checkpoint` 随包提供作答区的生成提示和 Markdown 模板。Agent 生成学习文档时默认提供可在 VS Code 文本编辑器中填写和保存的区域。项目已有可写 HTML 入口时，Agent 可生成自动增高的作答框，并在实际入口验证写回原文件。学习者使用已有的编辑和保存方式。

## 使用方式

安装 RepoFoundry 后，从包含 `examples/` 的源码目录执行。将 `PATH_TO_NEW_PROJECT` 换成尚未存在的目录。复制后将项目根目录的 `README.md` 更新为真实专题的目标、实验或验证方式及资料入口。

```sh
trial="PATH_TO_NEW_PROJECT"
mkdir "$trial" && cp -R examples/learning-topic/. "$trial/"
git -C "$trial" init
repofoundry doctor "$trial"
repofoundry plugins resolve-work --project "$trial"
```

Agent 从组合结果定位 `profile-learning` 的 `entry`，再按当前任务读取所需的插件。生成学习材料时，在 `learning-checkpoint` 的入口中读取作答区指导，并用旁边的 `checkpoint-template.md`。已经启用 Learning Profile 的项目在使用包含新版指导的安装包后，沿用现有入口即可。

已有项目接入时，保留自己的验证方式、数据位置和笔记索引。旧示例曾把 `verification-evidence`、`learning-synthesis`、`minimal-reproduction` 和 `baseline-comparison` 放在项目里。升级前检查活动插件目录，将已由框架提供的同名入口移出发现范围。项目改写过的指导可改用专有名称，并检查 `provides` 和 `requires` 是否冲突。

选择一个将跨会话的真实问题，使用以下命令。将 `WORK_ID` 换成打开 Work 返回的 ID，将 `SOURCE_REFERENCE` 换成可定位的资料、实验或笔记出处，并按实际情况填写进度、范围和状态。

```sh
repofoundry work open "Explain a learning question" --project "$trial"
repofoundry work criteria WORK_ID \
  --text "Explain the mechanism and cite an accessible source or reproducible example" \
  --reason "Define this topic's review scope" --project "$trial"
repofoundry work checkpoint WORK_ID \
  --progress "Read the source and identified a question for follow-up" \
  --verification not-run --scope "Mechanism and source review" --evidence "SOURCE_REFERENCE" \
  --unresolved "Check the explanation against a concrete example" --project "$trial"
repofoundry work resume WORK_ID --project "$trial"
```

第二次会话用 Resume 接手，验证并合并值得保留的解释。填写 `--verification failed` 时，验证范围与证据插件会追加保留失败输入和未验证部分的提示。成功核对当前条件后可记录通过并关闭。另见[共享经验和导出插件候选](profiles-and-sharing.md)。

## 接手时核对

- 下一会话能否只靠最近 Checkpoint 找到证据和明确的下一步。
- 归并后的笔记能否独立阅读，出处能否定位。

## 跨会话试用独立推理

示例的 `learning/checkpoints/EXAMPLE-01.md` 是一道待答预测题。先让 Agent 展示题目，并在 Work Checkpoint 引用此路径，注明依赖任务正在等待作答。用于核对的可执行结果留到回答后读取。Work 的验证字段按实际工程证据填写。

打开新会话，从项目入口发现学习插件，用 `work resume WORK_ID` 找到待答文件。核对题目仍为 `pending`，依赖任务仍在等待。收到实际答案后再运行核对、保存评价，并按学习结果继续相应任务。显式跳过时记录 `skipped_explicitly`。试用时分别检查工程记录和学习记录。
