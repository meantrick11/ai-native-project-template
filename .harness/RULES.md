# v0.5.3 通用规则与自动工作项

[接入指南](ADOPTION.md) · [治理与签名](GOVERNANCE.md) · [任务契约](CONTRACTS.md) · [工作项约定](../work/README.md)

目标是让使用者知道什么会被检查、在哪一步会被拦住、如何复验。示例命令前缀为 `python -B .harness/harness.py`。本页适用于 v0.5.3。可跟随[完整示例](NEW-PROJECT.md)接入。

## 选择治理方式

| 配置 | 适合的工作方式 | 状态依据 |
| --- | --- | --- |
| 仅 harness.json | 原有项目已管理任务，只接入技术验证 | 现有项目记录 |
| governance.json | 已有阶段路线、产物和独立角色签名 | 工作项 index.md 中的阶段历史 |
| rules.json 的 tasks | 本地单工作项、独立任务分支、集成后归档 | task.json 事件及本地 Git 历史 |

rules.json 的文件规则与质量映射可独立叠加。tasks 与固定 governance.json 互斥。自动模式没有继承固定工作项的签名门禁，需要强制身份认证的项目继续使用原模式和外部审批。模板仓库保留固定模式，复制到新项目时按需选一条路径，排除模板工作项、策略与缓存。

## 文件和质量规则

在仓库根放置 rules.json。下面是示例，检查名称必须存在于目标仓库 harness.json 的 required 与 checks。项目实际没有这些工具时先调整配置，工具不会自动安装。

```json
{
  "version": 1,
  "scope": "changed",
  "quality": {"lint": "style", "typecheck": "types", "test": "unit"},
  "tasks": {"base": "trunk", "checks": ["style", "types", "unit"]}
}
```

- 没有 rules.json 时兼容旧配置。存在时 scope 默认 changed，包含未忽略的新文件、已暂存和相对 HEAD 变化的工作区内容。all 扫描当前全部纳入范围的文件。提交前仍须用 gate --staged 检查真实索引。
- `text` 和 `forbid` 可分别替换[默认模式](harness_core/ruleset.py)。前者匹配文本路径，检查 UTF-8、无 BOM、LF、空字符、冲突标记与疑似私钥头。后者匹配路径或其分段，拦截环境文件、私钥和常见依赖产物。忽略文件不参与交付扫描。规则不覆盖所有可能的凭据，不能替代专业检查。
- quality 仅给固定必检命令标明用途。Lint、类型、单测都通过原 runner 执行。先审阅 argv 和解析器。退出码检查不能证明跑过特定用例。命名语义、设计合理性、异常处理是否正确仍交给审查者。
- `rules` 展示扫描问题、实际验证轮次、质量映射、Git 策略与 Hooks 状态。VERIFIED 来自当前输入的复核，RERUN 表示缺少有效证据。NOT_CONFIGURED 与 NOT_INSTALLED 不得当作通过。命令返回成功也不代表获准交付，仍看 ready 和 gate。
- 在 Windows 合并模板的 [.gitattributes](../.gitattributes) 规则，保留目标仓库其他约定。确保工作项元数据、.harness 下的 Python 脚本与 Markdown 手册检出为 LF。只复制工具到空项目时，这些文件也会进入首次扫描。请勿为通过校验全局更改 Git 换行选项。

Git 可另配 `git-policy.json`，例如 `{"protected":["trunk"],"types":["feat","fix","chore"],"branch_pattern":"(feat|fix|archive)/.+"}`。正则匹配整个分支，记得覆盖归档分支。未提供时保护 main、master，检查提交标题基本结构。自动模式中工作项 ID 必须是分支独立路径段，标题带 `[ID]`。只有传入 --subject 或启用 commit-msg Hook 才能检查实际标题。

## 自动工作项演练

前提是已在干净、有提交的本地项目评审配置，保留本地集成分支，示例为 trunk。一个工作项在本模式中对应一个可独立交付的任务。复杂项目可继续使用原 Workflow 拆分子任务。

```mermaid
flowchart TD
  A["create 生成任务分支与草案"] --> B["submit 校验契约"]
  B --> C["start 记录批准"]
  C --> D["实施、验证与复核"]
  D --> E["review 固定送审内容"]
  E --> F["verify 核对送审版本"]
  F -->|用户验收| G["accept 封存材料"]
  E -->|驳回| H["reject 与 retry"]
  H --> D
  G --> I["重新验证并提交任务分支"]
  I --> J["授权集成并验证本地基线"]
  J --> K["archive 在独立分支移动"]
  K --> L["复验后提交并集成归档"]
  L --> M["task recover 从历史恢复回执"]
```

1. `task create R7 --goal "恢复列表查询" --branch feat/R7`。需要依赖时追加 `--depends R5 R6`。只认已成功归档、在本地基线上可核实的任务。目录 `work/active/R7/` 包含 index.md、plan.json 和 task.json。
2. 填写计划，保留检查映射。运行 `plan` 和 `task submit R7 --reason "提请审查"`。等待负责人批准，使用 `task start R7 --reason "<含 R7 的真实批准原话>"`。原因入库，不写凭据。CLI 只能记录声明，操作者负责核实来源。
3. 实施中用 `task show R7` 查状态，`brief` 查契约和技术证据。`block` 后 `resume` 回到原位置。`fail` 或 `reject` 后可 `retry`。范围变化走 `revise`、递增 revision、重新提交与批准。所有迁移写明 --reason。`cancel` 保留任务记录，禁止夹带业务改动，取消任务不能满足后续依赖。
4. `task review R7 --reason "提交复核"`，再运行 `verify`，查看 `brief` 与真实输出。仅在用户验收后执行 `task accept R7 --reason "<含 R7 的真实验收原话>"`。验收记录含报告摘要和材料清单，原始输出仍留本机。重新 verify，使新写入的记录也纳入验证。
5. `ready` 通过后逐路径暂存，运行 `gate --staged --subject "feat: [R7] 恢复列表查询"`。仅按真实授权提交、集成。提交和合并由外部 Git 流程完成。切回已包含该提交的本地 trunk，重新 verify。
6. `task archive R7 --branch archive/R7` 创建独立归档分支并移动材料。移动后重新检查链接、verify、按范围暂存并运行 `gate --staged --subject "chore: [R7] 归档查询任务"`。授权后提交归档并集成回 trunk。若移动前中断，在同一干净归档分支重新验证后重试。目标已存在时不得覆盖。
7. 在已集成归档的本地基线执行 `task recover R7`。它核对 Git 历史、材料与归档提交，按需生成 `.cache/harness/receipts/R7.json`。重复执行结果一致，损坏回执保留待查。需要完整历史和对应的本地基线分支。新克隆无法还原未上传的原始日志。

## 控制边界

自动模式在当前工作树串行执行，不提供跨克隆领取锁。分支和基线均为本地事实，不自动 fetch、推送、合并、删除或改写历史。远端发布需单独核实。移动与集成是两步，目录位置和正式回执分开判断。禁止把 MOVED 或 ACCEPTED 当作已发布。系统信任本地脚本，具有相同写权限的操作者仍可篡改材料和检查程序。
