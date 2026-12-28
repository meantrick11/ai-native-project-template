# 项目门禁与适配

> [v0.5.3 可选规则与自动工作项](RULES.md)提供独立的 task 命令。启用 rules.json 的 tasks 时，task.json 记录生命周期，index.md 仅作导航，不同时启用 governance.json。下文固定阶段与角色签名约定仅用于原工作流。

[检查手册](README.md) · [接入步骤](ADOPTION.md) · [本仓库配置](../governance.json)

下文命令均接在 `python -B .harness/harness.py` 后。先看 `status` 恢复阶段，再用 `gate` 判断当前变更。只有退出码 0 且 decision 为 ALLOW 才通过该次检查。输出只解释本次输入，禁止把保存的 JSON 当成下一轮通行证。

可选扩展见[计划契约、环境检查与恢复](CONTRACTS.md)。project_checks 至少含一项项目专用检查，另可引用 context 和 harness。计划 approval 为真时与当前阶段角色取并集。未启用时保留原角色策略。

## 决策来源

| 入口 | 输入与用途 |
| --- | --- |
| inspect / adapt | 只读探测常见技术栈、已有配置和工作项，输出草案。不会选择测试命令或执行发现的脚本 |
| apply | 读取已审阅的 governance.draft.json，校验项目检查、路径及工作项后排他创建 governance.json。文件已存在时拒绝，已有项目手工合并差异 |
| status | 读取本工作树、HEAD、index 历史及最新证据。proposed 表示本地新增一步，following 只是候选。rerun 需重新验证 |
| report | 重新审计后输出输入、退出码与内容摘要。长期保存前审阅分支等信息。缺原始输出必须重测 |
| gate | 审计最近证据、检查策略变化、分支与差异，配置治理后还检查阶段产物与角色。可加 --staged 和 --subject。未适配时仅检查技术条件 |
| ready | 固定模式要求治理、检查和工作项，自动模式要求待交付的已封存任务或归档变更。与 gate 是不同签名对象 |
| hooks preview / install / audit / uninstall | 默认预览。仅在明确授权后安装或卸载 |

[决策器](harness_core/gates.py)不读取文件或启动命令。[适配器](harness_core/control.py)采集事实。冲突优先级从高到低为 DENY、BLOCKED、UNKNOWN、REQUIRE_APPROVAL、ALLOW。非法策略、检测失败或未知输入均不放行。机器、独立审查和人工决定按来源分开，缺签名等待授权。配置错误可在采集阶段直接返回 BLOCKED。Direct 问答不触发交付门禁。

## 从模板迁入项目

1. 在独立分支保留目标仓库记录。复制工具，排除模板的 governance.json、work 下的维护记录和缓存。先运行 inspect 和 adapt。将输出中 proposal 对象单独保存为 governance.draft.json。目标已有配置时只核对差异。
2. 审阅 harness.json，将模板自检按需替换为真实命令，至少一个项目检查名加入 project_checks。模板的 workflow_docs 针对本仓库 11 个 Workflow 文档，接入业务时需按实际目录替换。命令名称存在不能证明覆盖充分。检查程序和输入必须接受审查。
3. 在 work/active 下选择一个工作项。按实际任务裁剪 route，stages 中逐项指定非空 files（相对工作项目录）和 roles（human、review 或空数组）。在 index.md 保留唯一一行机器可读阶段路径，例如：

```md
<!-- harness ["implementation"] -->
```

4. 确认后运行 apply。运行 doctor、verify、audit、ready，再制造一次可恢复的失败并确认被拒绝。复原后重验。不得从别的项目继承签名、缓存或验收结果。
5. 在该阶段交付后，下一次变更只追加一项，例如 `["implementation","verification"]`。允许退回较早阶段返工。已提交历史与本轮比较，只允许沿路线前进一步或回退，不允许重写、重复或跳步。校验截至当前阶段的产物存在且非空，当前阶段的角色决定单独核验。行内任务依赖和内容质量需审查。工作项切换、已提交的 Git 或治理策略变更、移除或更改原必检命令都需经独立维护流程复核，普通 gate 不能自行放行。归档和更换配置时一并维护活动工作项，工具不自动移动文件。

项目可添加 git-policy.json，例如 `{"protected":["main","release"],"types":["feat","fix","docs"]}`。默认保护 main 和 master，空 types 接受符合结构的类型。禁止把这个列表当成远端保护。

分组验证使用 `"parser":"groups","groups":["unit","api"]`，命令只输出一个 JSON 对象，各组都提供整数 passed、failed、skipped。必须组名完全匹配、每组至少一个成功、零失败且计数非负。由可信适配脚本读取真实测试结果，工具无法证明脚本自身诚实。

## 签名、权限与恢复

受控审批环境需有 OpenSSH。gate 输出 requests，审查者核对完整目标，使用 [authorization.message](harness_core/authorization.py) 对目标和到期 Unix 秒生成确切字节，使用独立私钥 `ssh-keygen -Y sign -f <key> -n project-harness <request>` 签名。目标绑定 Git 公共目录、分支、HEAD、工作树摘要、操作、阶段路径、角色和工作项。仓库迁移后需重新申请。

信任目录位于 Git common-dir 下的 harness-approval。管理员提供 allowed_signers，分别为 review、human 配置独立公钥。放入对应的 review.sig、review.expires 或 human.sig、human.expires。禁止把私钥放入仓库。门禁只核验，允许对相同输入重复预检。外部执行器可在实际动作前调用 verify(..., consume=True) 排他消费，重复消费失败。本地 CLI 不执行发布，也不消费发布授权。真实审批历史需另存于受控系统，不能依靠本地信任目录跨克隆证明身份。

Hooks 仅增加 pre-commit 和 commit-msg 的暂存门禁。安装在 Git 公共目录，修改本仓库 core.hooksPath，转发安装时已有的可执行 Hooks。相对路径及已有多工作树拒绝安装。卸载恢复原本地配置并保留备份。修改原 Hooks 后复查 audit。分支切换至缺少工具的版本会阻断提交。没有安装推送拦截器，远端需单独配置保护。

同权限操作者可以修改本地脚本、信任目录和 Git 配置。防止绕过需受保护 CI、外部信任根和独立权限。受保护策略变更须走该独立流程。不要给未经审查的命令授予签名或发布权限。
