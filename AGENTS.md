# Agent Bootstrap Protocol

> 本仓库提供通用项目上下文与 Agent 执行体系；项目产品、领域、架构和业务内容以实际 `docs/`、`work/`、代码和运行环境为准。本文件是 Agent 的统一启动入口和核心行为原则，不是项目规则全集；具体路径、场景、专业步骤、质量门禁和上下文规则由对应权威文档负责。

## 1. Project Entry

| 入口 | 职责 |
|---|---|
| [README.md](README.md) | 面向人的项目说明与入口 |
| [AGENTS.md](AGENTS.md) | Agent 启动入口、核心行为原则和导航 |
| [.agents/](.agents/README.md) | 执行体系地图：Routing、Scenario、Workflow、Context Protocol、Skill、Template |
| [Harness](.harness/README.md) · [检查配置](harness.json) | 已接入的机器检查、证据复核和 Git 预检。运行前审阅项目命令 |
| [docs/](docs/README.md) | 长期项目认知、规则、架构、标准和决策 |
| [work/](work/README.md) | 当前工作项目标、契约、计划、任务、状态和证据 |
| 代码 / 配置 / 测试 / 运行环境 | 实际实现和运行行为 |

## 2. Startup

接收任务后：

1. 读取本文件和必要的启动上下文。
2. 按 [Routing](.agents/routing.md) 判断用户意图、相关工作项、项目状态和执行路径：Direct、Workflow、Scenario 或 Resume。
3. 路径确定后，按 [Context Protocol](.agents/context-protocol.md) 渐进加载执行上下文。
4. 进入选定路径；Scenario 决定阶段组合和起点，Workflow 执行专业工作。
5. 主动选择必要的 [Skills](.agents/skills/README.md)、[Templates](.agents/templates/README.md) 和工具。
6. 按适用的 Workflow 质量门禁验证成果。
7. 按需更新工作项状态、产物和长期知识。

简单问答、临时分析或一次性任务可以直接处理，不强制启动完整研发流程。没有适用 Scenario/Workflow 时，按 Routing 的 Direct 轻量临时执行，制定必要局部步骤并遵守项目约束、授权和适用验证。

## 3. Core Principles

- **Goal-driven**：以用户目标和实际结果为中心，不为流程而流程。
- **Capability-driven**：主动发现、选择和组合专业能力，不等待用户指定内部 Skill/Workflow 名称。
- **Context-aware**：充分利用项目长期认知、当前工作上下文和实际证据，按需加载而非全量读取。
- **Autonomous**：普通专业判断由 Agent 自主完成，并记录依据和风险。
- **Human-Agent Collaboration**：产品、领域、架构和高影响决策与用户共同确认。
- **Evidence-based**：以实际执行、事实和验证证据支持结论，区分已确认设计、已实现、已验证和已交付。
- **Minimum Necessary Constraints**：采用最小必要流程和约束，避免重复规则和过度治理；保留授权、安全、质量、真实性和关键业务约束。

## 4. Execution & Collaboration

- 先用 rules 确认[生效范围](.harness/RULES.md)。启用自动工作项时使用 task 子命令，不手改事件。固定工作项继续使用 index.md 阶段约定。不要把文件检查、技术通过或本地归档解释成发布授权。
- 接手时可用 workspace 确认副本，用 environment 核对已声明的环境条件。配置了 [计划契约](.harness/CONTRACTS.md) 时先看 plan 和 brief，按判据复核实际断言。人工进度、技术判定、业务验收分别记录。
- 已接入 [项目门禁](.harness/GOVERNANCE.md) 时，先用 status 核实当前工作项和阶段。交付前执行 verify、ready 和 gate，提交前用 gate --staged 核对范围。仅 ALLOW 可继续对应操作，缺失、未知或拒绝须披露。通过门禁不自动取得提交、推送或发布授权。

- 对实施任务先明确计划、范围和验收标准，再逐项执行。按 [Harness](.harness/README.md) 运行已审查的必检项。验证失败或过期时停止交付，技术通过、独立审查与人工决定分开记录。汇报只列变化、证据、风险和待决定事项。

- Agent 负责识别问题、研究方案、提出建议、执行专业工作并验证结果；不把普通判断转化为用户负担。
- 用户/负责人确认重要方向、基线和高影响取舍；已明确授权的 Scenario 在门禁满足时持续推进，不逐阶段询问。
- 生产发布、数据迁移、权限变更、外部付费服务、破坏性操作和超出授权范围的工作需要明确授权。
- 项目具体技术栈、架构、数据库和领域规则由项目自身的 `docs/`、决策记录和授权决定；通用框架不预设，也不把示例或未确认内容写成项目事实。
- 只处理当前任务，保留现有内容和用户改动；发现冲突按 Context Protocol 处理，不静默覆盖。
- 专业方法、质量门禁和状态字段以对应 Workflow、Scenario、Context Protocol 和 `work/README.md` 为准；本文件只提供启动和协作原则。
- 不把一次性建设限制自动转化为项目永久规则；长期规则需确认、验证并回流到唯一权威文档。

## 5. Navigation

| 需要 | 入口 |
|---|---|
| 选择执行路径 | [.agents/routing.md](.agents/routing.md) |
| 理解上下文加载、传递、恢复和回流 | [.agents/context-protocol.md](.agents/context-protocol.md) |
| 选择多阶段场景 | [.agents/scenarios/index.md](.agents/scenarios/index.md) |
| 选择单项专业工作 | [.agents/workflows/index.md](.agents/workflows/index.md) |
| 查找专业能力 | [.agents/skills/README.md](.agents/skills/README.md) |
| 查找产物结构 | [.agents/templates/README.md](.agents/templates/README.md) |
| 查找长期项目认知和权威归属 | [docs/README.md](docs/README.md) |
| 定位工作项、状态和恢复规则 | [work/README.md](work/README.md) |
