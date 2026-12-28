# 任务契约、环境检查与恢复

[接入步骤](ADOPTION.md) · [治理配置](GOVERNANCE.md) · [验证手册](README.md)

目标是让审批人先看到要交付什么、如何证明，以及哪些操作需要另行确认。以下命令均接在 `python -B .harness/harness.py` 后。本页的 governance.json 与签名示例用于固定工作项。自动模式使用[单独的任务入口](RULES.md)，不执行 apply。旧项目省略 `contract` 和 `environment` 即沿用原行为，历史计划无需改写。

## 从一个判据接入

已有项目先运行 `workspace` 核对当前分支、HEAD、活动工作项和本地跟踪引用。repository 与 worktree 为本机路径对应的摘要，适合区分独立克隆和关联工作树。移动目录会改变标识。工具不联网，不发现其他副本中未提交的计划。

1. 在 harness.json 注册已审查的真实命令。下例假设检查名为 `smoke`，已在 required 和治理配置的 project_checks 中声明。
2. 为 governance.draft.json 添加 `"contract": {"path":"plan.md","approval":true}`。路径相对当前工作项目录，不能被忽略。已有治理配置的项目按受控流程评审策略变更。需要签名时先接入[审批身份](GOVERNANCE.md)。
3. 将以下代码块放进工作项的 plan.md。也可以用独立 JSON 文件，只保留一个权威来源。章节标题和正文自由组织，Markdown 只接受一个独占行的 harness-plan 围栏。模板自身的[真实契约](../work/active/ARCH-005-harness/iterations.md)只作维护示例，复制到业务仓库时排除模板 work 下的工作项。

```harness-plan
{
  "version": 1,
  "revision": 1,
  "objective": "让网络恢复后可以重新加载列表",
  "background": "首次超时后页面无法继续",
  "outcomes": "重试后显示最新列表",
  "scope": "仅列表模块和对应测试",
  "approach": "显式重试并清除旧错误",
  "steps": ["复现首次超时", "实现重试并核对恢复结果"],
  "risks": "重复请求造成重复条目",
  "permissions": "仅本地隔离服务",
  "decisions": "请复核错误提示文案",
  "acceptance": [
    {"id":"A1","expect":"先超时再返回成功，重试后条目只显示一次","checks":["smoke"]}
  ]
}
```

4. 完成草案接入后运行 `plan` 核对契约。`brief` 显示目标、范围、风险和待决策事项。已配置 contract 的项目在 ready 和 gate 复查，单独 verify 仅运行技术检查。`approval:true` 会在这些门禁额外要求 human 签名，目标包含当前计划摘要。它不会禁止编辑器直接写入，也不证明已经在实施前获批。
5. `verify` 后再看 `brief`。implementation-plan 与 implementation 展示方案和步骤，其他阶段展示阶段历史。trace 只引用当前 audit 通过的轮次、检查退出码及日志摘要。证据不可用时显示 rerun 和原因。映射到一个测试组不保证某条断言真的在该组中执行。复核时要找一个应失败的反例，尤其检查最终汇总有无漏项。

## 修订和进度

version 描述格式，revision 描述工作项的计划版本。与 HEAD 内同一路径的已提交契约比较，结构化字段变化必须递增一版，原判据编号和对应检查不可删减。纯排版或外围叙述变化无需递增，但全文摘要会变，旧签名和验证不能沿用。保持历史版本依赖 Git，仅在本地反复编辑未提交草稿不会产生永久版本历史。确需撤销原判据时走独立评审的新契约迁移。

可在 index.md 另加一行人工进度，digest 使用 plan 输出，done 为按顺序完成的前 N 步。缺省时显示 null。摘要校验旧进度并提示失效，声明不会被计入技术通过。

```md
<!-- harness-progress {"digest":"替换为当前计划摘要","done":1,"blocker":"等待测试资源"} -->
```

## 环境和副作用

可在 harness.json 的顶层配置 `"environment":{"variables":["TEST_ENDPOINT"],"tools":["git"],"effects":false}`。执行 `environment` 只列缺失名称，不展示值或工具路径。`effects` 表示需要受控外部副作用，设为 true 时通用执行器拒绝运行，必须另接受控环境核实授权、实际资源和清理结果。不能通过改成 false 来代替授权。未声明时不推断命令安全性。项目命令仍会继承环境并产生原始输出，须预先审查命令与日志，不能让命令打印凭据。检查器没有提供系统级沙箱。

## 首次接入的中断恢复

```mermaid
flowchart TD
    A["核对草案与项目输入"] --> B{"目标文件状态"}
    B -->|缺失| C["预览 pending"]
    B -->|字节一致| D["complete 保持原文件"]
    B -->|冲突| E["停止并保留现场"]
    C --> F["授权后携带 intent 重试"]
    F --> G["写完临时文件再排他创建目标"]
    G --> D
```

`apply` 仍拒绝覆盖。遇到中断，保留同一份已审阅草案，运行 `recover preview`。确认目标后执行 `recover resume --intent <摘要>`。同一动作重跑返回 complete。摘要绑定本机目录、基线、分支、当前阶段、草案、命令配置和可选计划。摘要用于发现变化，不能代替授权。冲突时人工对照，禁止自动覆盖。

发布配置依赖同一文件系统的硬链接能力。不支持硬链接时会失败，原文件保持不动。仅覆盖本工具首次创建 governance.json，不涉及自动修复 Git、数据库、其他项目的归档操作或断电后的全盘恢复。

## 交付对象核对

- `preflight` 检查模拟暂存内容，`gate --staged` 另要求实际暂存范围一致且角色条件满足。
- `candidate --ref <完整提交 SHA>` 要求当前证据有效，在临时索引中对比实际文件与指定本地提交树，包含未跟踪且未忽略的文件。同一棵树可来自不同提交，输出同时保留基线与目标。切换 HEAD 后须重测。
- 合并后在真正的候选树重新验证。远端发布仍由外部流程核对实时引用、授权和历史，remote_verified 固定为 false。相同的本地文件不能证明已经上线。
