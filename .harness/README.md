# 项目级 Harness

[项目首页](../README.md) · [完整接入指南](ADOPTION.md) · [门禁、状态、签名与 Hooks](GOVERNANCE.md) · [经验回流](CASES.md)

用一组可复跑的机器检查支持现有 Workflow。默认固定工作项仍以 `index.md` 为阶段入口。可选[自动任务与规则覆盖](RULES.md)使用 task.json 事件并支持显式创建分支及移动归档。两种模式都不代签、不自动提交或推送。

[新项目实操](NEW-PROJECT.md)演示工作项的创建与交付。[计划与可靠性指南](CONTRACTS.md)说明可选契约、环境检查、配置恢复和候选树比对。命令只对当前项目运行。

## 模块边界

`harness.py` 处理参数、命令分派与退出码。复制整个 `.harness/`，仅复制入口无法运行。当前支持的命令见下表，未来阶段计划不代表已可用功能。

| 模块 | 负责 | 接入时的变化 |
| --- | --- | --- |
| [ruleset](harness_core/ruleset.py) 与 [coverage](harness_core/coverage.py) | 文件规则、质量映射、执行覆盖 | rules.json 可选 |
| [tasks](harness_core/tasks.py)、[状态机](harness_core/task_state.py)、[存储](harness_core/task_store.py)、[归档](harness_core/task_archive.py) | 单工作项迁移、封存与本地 Git 恢复 | 配置基线和必检项 |
| [contracts](harness_core/contracts.py) 与 [control](harness_core/control.py) | 计划适配、判据覆盖、变更检测和阶段摘要 | 在治理配置选择契约 |
| [environment](harness_core/environment.py) | 环境变量与工具存在性检查 | 仅填名称和副作用声明 |
| [workspace](harness_core/workspace.py) 与 [adoption](harness_core/adoption.py) | 本地版本核对与首次配置恢复 | 不自动修改远端 |
| [config](harness_core/config.py) | 校验 v1 配置与工作目录 | 在 harness.json 选择本项目命令 |
| [runner](harness_core/runner.py) | 启动进程，返回退出状态、原始输出和耗时 | 无 Git、任务和证据写入依赖 |
| [results](harness_core/results.py) | 规范化日志，判定 exit 与 unittest | 新解析器在此扩展并同步配置校验 |
| [evidence](harness_core/evidence.py) | 保存和复核指定输入的证据 | 由调用者提供快照，复核复用同一判定逻辑 |
| [repository](harness_core/repository.py) 与 [git_policy](harness_core/git_policy.py) | Git 快照、缓存隔离、索引预检与标题检查 | git-policy.json 可配置分支和类型 |
| [workflow](harness_core/workflow.py) | 编排单轮验证与复核 | 不改变项目 Workflow 或工作项状态 |

## 首次接入

1. 使用 Python 3.11+ 和 Git。在已有项目逐项合并 `.harness/`、[harness.json](../harness.json)、`.gitignore` 的 `.cache/` 规则与 Workflow 引用。不要覆盖已有配置。
2. 先审查配置、脚本和测试。命令以当前用户权限运行，没有沙箱。依赖、联网、写库、发布等权限分别确认。默认配置只运行模板自检与本地临时 Git 仓库测试，无第三方包。
3. 运行下列命令。脚本以自身所在仓库为准。第一次先确认分支与工作树，避免在另一个 worktree 复核错误版本。

```sh
python -B .harness/harness.py doctor
python -B .harness/harness.py verify
python -B .harness/harness.py summary
python -B .harness/harness.py preflight
```

| 入口 | 结果与失败处理 |
| --- | --- |
| rules | 检查规则覆盖、项目文件、已有质量命令、人工边界和 Hooks 状态 |
| task -h | 查看自动模式的创建、状态迁移、封存、归档及恢复命令 |
| workspace / environment | 核对副本和环境。缺失必要条件或声明受控副作用时 environment 返回非零 |
| plan / brief | 固定模式配置 contract 或自动模式完成计划草案后检查并显示摘要。brief 不是放行命令 |
| recover preview / recover resume --intent 摘要 | 核对或恢复已审阅草案的首次配置写入 |
| candidate --ref 完整提交SHA | 复核技术证据和本地提交树，报告不代表远端已核实 |
| doctor | 核对仓库、配置、工作目录、缓存隔离和快照可读性。不会试运行项目命令 |
| verify | 新建一轮并逐项运行。非零退出、超时、无法启动、解析失败、输入漂移均阻断。修复后重新运行 |
| audit | 只复核当前工作树最近一轮的输入、配置、退出码、原始输出和规范化日志。最近一轮失败或中断时禁止回退旧成功 |
| summary | 先 audit，再显示检查名、退出码、耗时与本机位置。汇报时只摘录关键信息 |
| preflight | 先 audit，在临时 Git 索引和对象目录中模拟暂存并运行差异检查，最后再 audit。拒绝游离 HEAD、保护分支和冲突。技术预检不涵盖阶段与签名，另运行 gate |

提交前人工核对目标文件，选择性暂存后运行 `python -B .harness/harness.py preflight --staged --subject "feat(core): 新增检查"`。这会额外检查标题结构和非空暂存差异是否与预检候选相同。若工作区混入其他任务，请先隔离，不要为了通过检查把其他改动一起提交。检查不会修改真实暂存区。标题内容与提交授权仍需人工确认。

## 接入实际项目

在 `checks` 添加命令，同时把名称加入 `required`。两者必须完全匹配。默认的 `context` 只检查模板入口、工作项入口、重复目录名及简单的本地 Markdown 引用，`harness` 只测试门禁自身。它们都无法证明应用可用。

例如项目已有后端 unittest 用例时，可在 `checks` 增加下列条目并加入必检列表。

```json
"backend": {
  "cwd": "backend",
  "argv": ["{python}", "-B", "-m", "unittest", "discover", "-s", "tests"],
  "parser": "unittest",
  "timeout": 180
}
```

- 通过项目自己的 Python 启动时，`{python}` 指向该解释器。工作目录默认为项目根，超时单位为秒，默认 120。使用参数数组，不拼接 Shell 字符串。命令应独立结束并清理自己启动的服务。
- `unittest` 要求退出码零、有效的运行数量和成功摘要，拒绝全跳过。`exit` 仅检查退出码，适合构建或能自行拒绝空测试的程序。其他测试框架需让项目适配脚本检查测试数量、失败和跳过情况，不能从一行 PASS 推断成功。
- 按项目调整入口路径、工作项布局和分支策略。配置、门禁和测试的削弱要单独审查。业务项目至少添加与当前验收标准对应的真实检查，缺失覆盖要单列。
- 技术验证、独立审查、人工决定分别记录。机器只给出已配置项的结果。架构质量、视觉效果、需求接受和发布授权由相应角色决定。

## 证据与交付次序

先完成任务记录和待交付文件，再 verify → audit → preflight。多轮重跑各自保留。只改变暂存状态无需重跑，修改工作项文档、代码、检查策略或切换分支、提交后都需要重跑。提交后的验证针对新的 HEAD。不要把每轮生成的动态编号再写回同一轮验证输入，避免无限失效。可在交接消息中给出本轮编号，在仓库中只维护稳定的复跑入口。

每轮位于 `.cache/harness/<轮次>/`。manifest.json 保存工作树摘要、分支、HEAD、检查参数、退出码、耗时和内容摘要。raw/ 保存合并后的原始输出。成功检查另有 UTF-8、LF 的规范化文本。原始输出可能含敏感信息，不自动上传。基础模式检测不能保证脱敏。需要长期证据时先审阅，再把必要的脱敏副本放入工作项 evidence/，更新引用后重新验证整个候选。不要直接修改封存文件修复 Git 格式问题。

快照覆盖 Git 跟踪及未忽略的未跟踪文件内容，不涵盖环境、依赖缓存、文件权限和外部服务。当前拒绝工作树中的符号链接与子模块。忽略目录必须按项目审查。大型项目应先实测快照成本。缓存清理或重新克隆后只能重跑，本地摘要无法抵抗同时修改工具、策略和证据的操作者。

## 生产使用边界

本地 CLI 可被绕过。需要强制交付门禁时，在受保护的流水线中使用可信的检查器和策略，对目标提交重新运行验证，按提交保存受控证据；保护规则要求检查成功且由独立角色批准。避免让未审查的项目命令接触发布凭据。模板没有自动配置这些远端权限、CI 或 Hooks。

见[经验回流记录](CASES.md)。
