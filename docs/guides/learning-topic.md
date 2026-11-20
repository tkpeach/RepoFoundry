# 学习专题接入

[学习专题示例](../../examples/learning-topic/) 可以复制到新的学习仓库。示例使用 Learning Profile，默认发现两个项目插件。其他两个可选插件放在 `optional-plugins/`，选择后再复制到项目的 `.foundation/plugins/`。

## 插件与观察点

| 插件 | 适用场景 | 在哪里观察 | 写入或修改 |
| --- | --- | --- | --- |
| `verification-evidence` | 需要交接或复验的学习专题。也可和工程插件组合。 | 写入 Checkpoint 前核对实际范围、出处和未决问题。接手时按需读取。 | 记录者填写核心字段，失败时现有扩展点追加带来源的提示。 |
| `learning-synthesis` | 维护专题笔记，结论已足以独立解释。 | 整理前查项目的索引，核对已有章节、证据和适用边界。 | Agent 在授权范围更新笔记和索引。 |
| `minimal-reproduction` | 出现值得分析或作为回归输入的异常。 | 修复前保存最小触发条件，之后按同一输入复验。 | Agent 将样例写到项目约定位置，在 Work 记录留出处。 |
| `baseline-comparison` | 有可运行的基线或独立参考，需要比较。 | 执行前固定条件和判据，执行后核对原始观察、对照差异和结论范围。 | Agent 保存实验过程与结果，在 Checkpoint 引用。 |

笔记格式、存放位置、实验命令和验收判据由接入项目决定。纯阅读或短问题可直接整理笔记，遇到需要复验或交接的任务再建 Work。

## 使用方式

安装 RepoFoundry 后，从包含 `examples/` 的源码目录执行。将 `PATH_TO_NEW_PROJECT` 换成尚未存在的目录。

```sh
trial="PATH_TO_NEW_PROJECT"
mkdir "$trial" && cp -R examples/learning-topic/. "$trial/"
repofoundry doctor "$trial"
repofoundry plugins resolve-work --project "$trial"
```

在已有学习项目接入时，把示例 Manifest 的 Learning Profile 和需要的插件合入现有配置，保留项目自己的验证入口与数据位置，并在项目的 `AGENTS.md` 指定笔记索引。若要试用最小复现，执行下列命令。独立对照同理，目录名用 `baseline-comparison`。

```sh
cp -R "$trial/optional-plugins/minimal-reproduction" "$trial/.foundation/plugins/"
repofoundry plugins resolve-work --project "$trial"
```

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
