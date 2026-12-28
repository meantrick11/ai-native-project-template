# AI-Native Project Template

**一套可随项目演进的 Agent 研发 Harness。** 让接手任务的 Agent 找到项目依据、按计划工作，用可复跑的检查支持验收，并把下一次接手需要的信息留在仓库里。

[快速开始](#快速开始) · [项目接入指南](.harness/ADOPTION.md) · [检查命令与证据](.harness/README.md) · [工作流索引](.agents/workflows/index.md) · [实战案例](.harness/CASES.md) · [计划契约与恢复](.harness/CONTRACTS.md)

> **[v0.5.3 发布说明](https://github.com/meantrick11/ai-native-project-template/releases/tag/v0.5.3)** · 新项目建议固定使用 [v0.5.3 标签](https://github.com/meantrick11/ai-native-project-template/tree/v0.5.3)，按 [PocketList 示例](.harness/NEW-PROJECT.md) 跑通首次交付。跟进后续变更请查看 `master`。

## v0.5.3 使用入口

第一次使用可跟随 [PocketList 新项目示例](.harness/NEW-PROJECT.md)，用一个 Python 标准库项目体验计划、失败反例、真实验证和验收。

| 场景 | 应继承的配置 | 交付检查 |
| --- | --- | --- |
| 项目已有任务管理 | harness.json，按需启用 rules.json 文件规则 | verify、audit、preflight。未配置治理时 gate 仅检查技术条件 |
| 固定工作项和阶段角色 | 另配 governance.json，状态保存在 index.md | 按阶段核对产物及签名后 ready、gate |
| 一个工作项对应一个任务分支 | rules.json 启用 tasks，不复制 governance.json | task 命令维护 task.json，验收封存后复验并运行 ready、gate |


先运行 `python -B .harness/harness.py rules` 查看启用的文件检查、质量命令和 Hooks 状态。详见[通用规则与自动工作项](.harness/RULES.md)。本仓库启用文件规则并沿用原治理工作项。新项目可选自动工作项模式，支持任务分支、审批记录、返工、验收封存、集成后归档及回执恢复。两个工作流互斥。

## 工作原理

想了解设计取舍与后续建设方向，请读[项目级 Harness 架构愿景](docs/architecture/project-harness.md)。六张图展示上下文、编排、执行控制、验证、交付与经验回流，并区分已有能力和规划。

模板自身也使用这套工具。入口和可复用模块的边界见[检查手册](.harness/README.md)，[复制适配测试](.harness/test_modules.py)展示如何换用项目自己的命令。模板维护工作项位于 `work/active/`，接入时只继承管理约定和目录结构。

假设你交给 Agent 一个缺陷。它先定位已有工作项和复现条件，按维护场景选择必要步骤，把修复与回归用例放在同一任务里。验证工具执行仓库声明的检查。审查者结合实际差异和证据判断修复质量，项目负责人决定是否接受与交付。

```mermaid
flowchart TD
    U["用户提出目标与授权范围"] --> A["AGENTS.md · 启动与路由"]
    A --> R{"需要哪条路径？"}
    R -->|直接问答| Q["回答问题"]
    R -->|继续工作| I["按治理模式恢复状态"]
    R -->|多阶段| S["Scenario 组合阶段"]
    R -->|单阶段| W["Workflow 规定产物与门禁"]
    S --> W
    I --> W
    C["Context Protocol<br/>按需加载 docs、work 与代码"] -.-> W
    M["Skills 与 Templates<br/>专业方法与产物结构"] -.-> W
    W --> T["实施任务 · 计划、变更、测试"]
    T --> V["Harness 执行必检项"]
    P["harness.json<br/>命令、目录、超时、解析规则"] --> V
    V -->|失败或证据过期| T
    V -->|技术通过| J["按风险审查并确认授权"]
    J --> D["按需交付与归档"]
    D --> K["长期规则回到 docs<br/>任务记录留在 work"]
```

图中展开了涉及代码变更的路径。调研、设计、问答可以在各自的交付点结束。5 个 [Scenario](.agents/scenarios/index.md) 组合 11 个 [Workflow](.agents/workflows/index.md)，项目可以按现有基础选择起点，无需逐一走完。

| 要判断的问题 | 依据 | 由谁判断 |
| --- | --- | --- |
| 已配置的测试真的运行并通过了吗？ | 进程退出码、框架摘要、输入与日志摘要 | 本地 Harness |
| 用例覆盖了实际问题吗？设计与改动合理吗？ | 需求、验收条件、代码差异与复现过程 | 审查者 |
| 是否满足业务需求？允许提交、推送或发布吗？ | 验收结果和明确授权 | 用户或项目负责人 |

## 快速开始

使用 Git 和 Python 3.11+。默认检查只依赖标准库。在仓库根目录先审阅 [检查配置](harness.json)、[执行器](.harness/harness.py) 及其调用的脚本，确认允许在本机执行。命令拥有当前用户的权限。

```sh
python -B .harness/harness.py doctor
python -B .harness/harness.py verify
python -B .harness/harness.py summary
```

默认三项为工作项引用检查 `context`、工具回归 `harness` 和工作流文档检查 `workflow_docs`。模板自检无法证明业务可用。新项目按[接入指南](.harness/ADOPTION.md)选择模式并注册自己的测试。自动任务未验收时 ready 应拒绝放行。交付前用 `gate --staged` 核对暂存内容和当前阶段。

| 你现在想做什么 | 从这里开始 |
| --- | --- |
| 新建项目 | [全新项目](.harness/ADOPTION.md#3-全新项目) · 建立自己的 README，保留规则和入口 |
| 为已有项目补上检查 | [已有项目](.harness/ADOPTION.md#4-已有项目) · 合并配置，保留原有代码、历史和 CI |
| 让 Agent 协助接入 | [接入提示词](.harness/ADOPTION.md#9-交给-agent-执行) |
| 调整测试命令或交付检查 | [机器检查手册](.harness/README.md) · [Git 规范](docs/standards/git.md) |

## 一次验证如何成为证据

```mermaid
flowchart TD
    A["完成本轮代码、测试和文档"] --> B["verify · 记录工作树与 HEAD"]
    B --> C["逐项运行命令，捕获输出、耗时与退出码"]
    C --> D{"必检通过且输入未变？"}
    D -->|否| F["保留失败轮次，定位问题"]
    F --> A
    D -->|是| E["保存原始输出、规范化日志和清单"]
    E --> H["audit · 复核最近一轮"]
    H -->|过期或不一致| F
    H -->|一致| G["preflight · 临时索引检查候选变更"]
    G -->|未通过| F
    G -->|通过| J["人工核对交付范围和授权"]
```

例如，测试通过后新增了一个未跟踪的配置文件。即使常规 Git 差异没有列出它，`audit` 也会发现验证输入已改变。核对文件后重新运行 `verify`。交付前在开发分支执行 `preflight`，暂存后可用 `--staged` 检查实际提交范围。

原始日志仅保存在本机，长期证据应先审阅、脱敏，再纳入工作项并重新验证。仅显式 task 操作改变自动任务状态。工具不会代签验收或推送代码。需要强制执行时，项目还需部署独立的受保护 CI 和分支规则。

## 仓库地图

| 入口 | 负责什么 |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Agent 启动、协作原则、授权边界 |
| [.agents/](.agents/README.md) | [路由](.agents/routing.md)、[上下文协议](.agents/context-protocol.md)、场景、工作流、技能和产物模板 |
| [harness.json](harness.json) · [.harness/](.harness/README.md) | 项目检查策略、执行器、证据复核与回归测试 |
| [docs/](docs/README.md) | 长期知识、架构决策与[工程标准](docs/standards/README.md) |
| [work/](work/README.md) | 工作项状态、计划、任务、验证和归档。固定模式读 index.md，自动模式读 task.json 与 Git 历史 |
| `.cache/harness/` | 本机验证轮次，默认不进入 Git，不能作为跨设备唯一证据 |

## 参与模板建设

遇到真实失败时，先在应用项目中复现。能跨项目复现并由程序可靠判断的问题，补充[回归用例](.harness/test_harness.py)后再提炼进工具。技术栈、审批次序、部署权限和业务验收标准由项目决定。设计判断保留在相应 Workflow。

[案例记录](.harness/CASES.md)解释了为什么要分离原始输出和交付证据、为什么预检要覆盖新文件。跨项目接入效果、跨会话恢复质量和真实业务全流程仍需持续验证。版本历史见 Git 标签与提交记录。

## License & Credits

- 本模板采用 [MIT License](LICENSE)。
- 第三方 Skills 保留各自许可与来源；使用前请核对 [.agents/skills/SOURCES.md](.agents/skills/SOURCES.md)。其中 `interactive-graph-visualization`、`review-mermaid-relations`、`review-sequence-diagram` 为项目自有资产，采用 MIT License。
- 工程标准参考 Conventional Commits 1.0.0、Semantic Versioning 2.0.0、GitHub Flow、GitFlow、Google Engineering Practices、12-Factor App、OWASP ASVS 和 Keep a Changelog 等公开资料；正文为项目自有表述，不复制外部标准全文，具体来源见 [docs/standards/git.md](docs/standards/git.md) 与相关标准文档。
