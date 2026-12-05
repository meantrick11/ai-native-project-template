# AI-Native Project Template

**A reusable, context-aware, and evolvable foundation for AI-native software development.**

> 把原本需要人反复提供的项目上下文、专业方法、工程要求、产物结构、质量门禁和工作状态，转化为 Agent 可以自主发现和使用的项目资产。

**V0.3.0 — Project Adoption** · 11 Workflows · 5 Scenarios · 57 Skills · 静态与模拟检查通过，尚未经过真实项目端到端验证。

---

## Why AI-Native

传统协作中，很多关键信息只存在于对话、个人记忆或一次性文档里：项目背景要反复解释，专业方法靠临场发挥，工程规范散落在不同地方，阶段产物没有固定结构，质量门禁容易被跳过，跨会话后状态难以恢复。

本模板把这些内容从“每次都要说明的提示词”转化为**项目内可发现、可复用、可验证的资产**：

- Agent 从 `AGENTS.md` 启动，通过 Routing 自主判断该直接回答、执行单个 Workflow、组合 Scenario，还是恢复已有工作。
- Workflow 把上下文、方法、工程标准、模板、产物和质量门禁连接起来，而不是只给一段泛化提示。
- 长期认知进入 `docs/`，当前工作与证据进入 `work/`，执行方法进入 `.agents/`，实际行为以代码和运行环境为准。
- 任务完成后，经过验证的认知回流项目文档，形成可继续演进的闭环。

它不是 Agent runtime，也不是固定技术栈或业务框架。它不替项目决定产品、架构、数据库或领域规则；这些内容由实际项目基于自身约束逐步建立。

## Core Philosophy

1. **Context is a project asset.** 项目背景、决策、约束、术语和工作状态应能被 Agent 按需发现，而不是依赖用户重复说明。
2. **Workflow is the connector.** Workflow 连接 Required Context、Skills、Tools、Standards、Templates、Deliverables 和 Quality Gate。
3. **Progressive loading, single source.** 先加载判断路径所需的最小上下文，再按阶段加载执行上下文；同一规则只在最小有效作用域维护一份。
4. **Contracts and evidence, not chat history.** 需求、SPEC、计划、任务、验证和交付都有明确产物与证据；跨会话恢复不依赖聊天记录。
5. **Minimum necessary constraints.** 保留授权、安全、质量和真实性底线，不为了流程完整而增加重复规则、固定数量或过度治理。
6. **Project adaptation over template dogma.** 通用模板提供方法基线；技术栈、工程标准、模板、Workflow 和 Skill 由实际项目按需适配。

## How It Works

### 1. Startup and routing

Agent 从根目录 `AGENTS.md` 进入，读取启动原则和必要上下文，再由 Routing 在四条路径中选择：

| 路径 | 适用情况 |
|---|---|
| **Direct** | 简单问答、项目解释、临时分析、文档查询；无需持久产物 |
| **Workflow** | 用户明确要求单个专业阶段，或任务只需一个专业阶段 |
| **Scenario** | 目标需要多个 Workflow 协同，或起始阶段取决于项目状态 |
| **Resume** | 继续、恢复或接着已有工作项 |

Routing 只选择路径，不执行专业工作，也不把路由结果等同于执行授权。路径确定后，由 Context Protocol 按选定 Scenario/Workflow 的 Required Context 渐进加载上下文。

### 2. Execution flow

```mermaid
flowchart TD
    U["User request"] --> A["AGENTS.md<br/>startup & principles"]
    A --> R{"Routing"}
    R -->|"Direct"| D["Direct analysis / answer"]
    R -->|"Workflow"| W["Single Workflow"]
    R -->|"Scenario"| S["Scenario<br/>combine Workflows"]
    R -->|"Resume"| RE["Resume from index.md"]
    S --> W
    W --> C["Required Context"]
    C --> P["Professional work<br/>Skills / Tools"]
    P --> G{"Quality Gate"}
    G -->|"pass"| O["Deliverables<br/>index / docs updates"]
    G -->|"fail or gap"| P
```

每个 Workflow 使用统一的六节契约：

1. **Purpose & Deliverables**：解决什么问题、产出什么、写到哪里。
2. **Required Context**：用户输入、项目认知、上游契约、工程规范和实际资产。
3. **Workflow**：专业步骤、裁剪、循环与回退。
4. **Resources**：按需调用的 Skill、Template 和工具。
5. **Quality Gate**：质量检查项、证据要求和不得通过的条件。
6. **Completion & Transition**：产物与状态更新、长期知识回流、下一阶段入口。

### 3. Context flow

```mermaid
flowchart LR
    subgraph Startup["Startup"]
        A["AGENTS.md"] --> R["Routing"] --> CP["Context Protocol"]
    end
    subgraph Assets["Project assets"]
        DOCS["docs/<br/>long-term knowledge"]
        WORK["work/<br/>current work"]
        CODE["code / config / runtime"]
        META[".agents/<br/>methods & templates"]
    end
    CP -->|"progressive load"| DOCS
    CP --> WORK
    CP --> CODE
    CP --> META
    WORK -->|"confirmed & long-lived"| DOCS
```

- `docs/`：已确认且跨工作项有效的产品、领域、架构、模块、标准、交互约定、决策和长期待决问题。
- `work/`：当前目标、需求、SPEC、计划、任务、执行记录、验证/交付证据和未确认材料。
- `.agents/`：Routing、Scenario、Workflow、Context Protocol、Skills 和 Templates。
- 代码 / 配置 / 运行环境：实际实现和真实行为。

### 4. Feedback loop

```mermaid
flowchart LR
    W["Workflow execution"] --> A["Artifacts & evidence<br/>work/"]
    A --> V["Verification / Delivery"]
    V --> I["index.md status"]
    A --> C["Consolidation"]
    C --> D["docs/ + decisions/"]
    D --> N["Next work item"]
    N --> W
```

已确认的长期认知可以在阶段完成时渐进回流，不必等到最后；Consolidation 负责最终校准、遗漏检查、冲突处理和正式关闭前的必要归并。

## Project Structure

```text
.
├── AGENTS.md                  # Agent 启动入口、核心原则和导航
├── README.md                  # 本文件
├── LICENSE                    # MIT
├── .agents/                   # 执行方法：Routing / Scenario / Workflow / Skill / Template
│   ├── routing.md             # Direct / Workflow / Scenario / Resume
│   ├── context-protocol.md    # 上下文发现、加载、传递、恢复、失效和回流
│   ├── scenarios/             # 5 个多阶段场景
│   ├── workflows/             # 11 个专业阶段 Workflow
│   ├── skills/                # 57 个可复用 Skill 与来源/许可记录
│   └── templates/             # 11 个项目级产物模板
├── docs/                      # 长期项目认知（按实际项目建立）
│   ├── product/               # 产品定位、价值、范围、能力/功能架构
│   ├── domain/                # 领域语义、统一语言、规则、边界
│   ├── architecture/          # 系统架构、边界、质量属性、部署运行
│   ├── modules/               # 模块职责、接口约定、依赖规则
│   ├── design/                # 交互与体验设计的长期约定
│   ├── standards/             # 工程、测试、构建、Git、发布等标准
│   ├── discovery/             # 跨工作项长期未决问题与验证计划
│   └── decisions/             # 决策记录与按需 ADR
├── work/                      # 当前工作与证据（按工作项建立）
│   ├── active/                # 进行中的工作项
│   ├── archive/               # 已结束工作项
│   └── backlog.md             # 尚未进入执行的候选工作
└── （实际工程资产）             # 代码、测试、配置、运行环境；由项目建立
```

`.agents/` 与 `docs/`、`work/` 的职责边界：

| 位置 | 保存什么 | 不保存什么 |
|---|---|---|
| `.agents/` | 执行方法、阶段编排、可复用能力、产物结构 | 具体项目事实、工作项结论、原始证据 |
| `docs/` | 已确认、跨工作项有效的长期认知和规则 | 执行中的方案、未确认假设、原始日志 |
| `work/` | 当前目标、契约、计划、任务、证据和状态 | 已稳定的长期规则（应回流 `docs/`） |
| 代码 / 配置 / 环境 | 实际实现和真实行为 | 仅存在于文档中的目标设计 |

## Getting Started

本模板提供可继承的研发体系。按项目现状选择获取方式和适配路径；适配只负责接入，不替代后续产品、领域、架构或工程工作。

### 1. 获取模板

| 方式 | 适用 | 操作 |
|---|---|---|
| GitHub 模板仓库 | 新项目 | 在模板仓库点击 “Use this template” → “Create a new repository”；或使用 `gh repo create <project> --template <owner>/<template-repo> --private` |
| 本地指定版本 | 需要固定模板版本 | 克隆模板并切换到目标 Tag/commit，再把需要的文件复制到项目目录；不要复制 `.git`，除非要保留模板历史 |
| 接入已有 Git 仓库 | 已有项目 | 先建适配分支；从模板导出文件到临时目录；逐项复制/合并缺失内容，不覆盖已有文件；用 `git diff` 审核 |
| 交给 Agent | 需要自动协助 | 使用下方[“交给 Agent 执行”](#9-交给-agent-执行)提示词；Agent 先判断全新项目还是已有项目 |

本地获取示例（Linux/macOS/Git Bash）：

```bash
git clone <template-url> /tmp/ai-native-template
cd /tmp/ai-native-template
git checkout <tag-or-commit>
```

Windows PowerShell 对应命令：

```powershell
git clone <template-url> "$env:TEMP/ai-native-template"
Set-Location "$env:TEMP/ai-native-template"
git checkout <tag-or-commit>
```

注意：

- 优先使用 Git Tag 作为模板版本；没有 Tag 时记录实际 commit。
- 接入已有仓库时，不要直接覆盖已有文件；先建分支，保留未提交修改和未跟踪文件。
- 不同操作系统的复制/删除命令不同；按项目实际环境执行。

接入已有仓库的起步示例：

```bash
git clone <template-url> /tmp/ai-native-template
cd <project-dir>
git switch -c chore/template-adoption
git status --short --branch
# 只复制或合并缺失内容，不要覆盖已有文件
git diff
```

### 2. 判断适配路径

| 现状 | 路径 |
|---|---|
| 空仓库或只有零散材料 | 全新项目（Greenfield） |
| 已有 README、docs、代码、规范或工作记录 | 已有项目（Brownfield） |

项目可以处于中间状态，例如已有初步产品认知但尚无代码。不要仅凭单个文件是否存在机械判断；不确定时先问用户。

### 3. 全新项目

1. **新建项目 README，替换模板 README。** 结构由项目决定；没有特定要求时使用[项目 README 骨架](#项目-readme-骨架)。模板 README 可删除，Git 历史保留。
2. **记录模板来源。** 在 `.agents/README.md` 增加一行：`执行层继承自 ai-native-project-template <tag-or-commit>；项目级增删改记录在 docs/decisions/ 或对应标准中（按需）。` 不要求写入公开 README，不编造版本。
3. **初始化项目状态。** `docs/` 不预填；`work/` 保持无工作项；有初始材料时按实际放入对应位置，不编造产品、架构或实现事实。
4. **继承规范层。** `AGENTS.md`、`.agents/`、`docs/standards/` 和 `work/` 管理规则默认继承；不因暂时未使用就裁剪 Skill、Workflow 或 Template。
5. **处理项目资产。** License、Git 默认分支、远端和忽略规则按项目决定；保留第三方许可和版权声明。
6. **验证。** 项目 README 不再是模板说明；docs/work 没有模板统计、示例或验证声明；相对链接有效。
7. **交接。** 无产品/架构基线 → `project-bootstrap`；已有架构基线、缺工程基础 → `engineering-initialization`。已有产品/领域认知但无有效架构基线时，先补 Architecture Design，不能仅凭尚无代码直接进入 `engineering-initialization`。

### 4. 已有项目

1. **保留现有资产。** README、docs、代码、规范、工作记录、未提交修改和 Git 历史默认保留；适配只新增缺失的模板层。
2. **盘点现状。** 确认现有入口、文档权威、工作记录、skills/standards、已有 `.agents/` 和技术栈。
3. **确认接入范围。** 完整采用执行层，还是只补 `AGENTS.md`、`.agents`、`docs/standards`、`work` 约定；记录未采用项和原因。
4. **合并而非替换。** `AGENTS.md`、`.agents/`、`docs/standards/`、`.gitignore` 冲突时合并；按实际规则处理冲突，不预设任何一方无条件优先。
5. **登记文档入口。** 在 `docs/README.md` 用链接登记现有权威文档；不强制迁移目录，不建立第二套权威知识。
6. **保留工作记录。** 已有 work/spec/plan 等记录原样保留；新工作再按模板 `work/` 约定进入。
7. **不重跑有效工作。** 已有有效的产品定义、领域模型、架构设计或工程初始化直接复用；只补缺口。已有产品/领域认知不代表已有架构基线。
8. **记录来源。** 在 `.agents/README.md` 记录模板来源、接入范围和未采用项。
9. **验证。** `git diff` 只包含新增/合并；已有文件未被覆盖；无重复权威；链接有效；未跟踪文件和历史未被改写。
10. **交接。** 按实际状态进入 `feature-development`、`maintenance` 或 `architecture-evolution`；不强制工程初始化。

### 5. 文件级适配策略

| 文件/目录 | 处理方式 |
|---|---|
| `AGENTS.md` | 继承；已有项目规则合并保留 |
| `.agents/README.md` | 继承；记录模板来源和接入范围 |
| `.agents/routing.md`、`context-protocol.md` | 继承；项目定制可合并 |
| `.agents/scenarios/`、`workflows/` | 继承；不在初始化时裁剪或改写 |
| `.agents/skills/` | 继承；已有 Skill 合并，保留许可和来源 |
| `.agents/templates/` | 继承；项目专属模板按需新增 |
| `docs/README.md` | 继承；已有权威文档用链接登记 |
| `docs/standards/` | 继承；项目专属标准合并，冲突按实际规则处理 |
| `docs/` 其他目录 | 全新项目保持空；已有项目保留/映射/链接，不覆盖 |
| `work/` | 继承管理规则；已有工作记录保留，新工作按模板约定 |
| `README.md` | 全新项目替换；已有项目保留并按需完善 |
| `LICENSE`、`.gitignore`、Git | 项目决定；已有项目保留，覆盖/删除需授权 |

### 6. 规范层继承与项目适配

- `AGENTS.md`、`.agents/`、`docs/standards/` 和 `work/` 管理规则默认继承。
- 不因暂时未使用某项能力就提前裁剪 Skill、Workflow 或 Template。
- 允许基于真实需求、环境约束和实践证据做针对性适配；裁剪、替换或合并时检查受影响的引用、专业能力和执行契约。
- 不要求新增适配差异台账，也不要求所有项目级调整建立 ADR。
- 模板来源集中记录在 `.agents/README.md`；不重复维护来源，不编造版本，不要求维护无实际价值的适配日期或逐项差异记录。
- 模板升级按需比较和合并，不承诺自动同步。

### 7. 项目 README 初始化与维护

模板 README 与项目 README 是两份不同文档：前者介绍模板，后者面向项目使用者。

- 全新项目：新建项目 README，替换模板 README。
- 已有项目：保留现有 README，只按实际需要完善。
- 结构由项目类型、受众、成熟度和用户要求决定；不建立固定章节契约，不新增 README 模板文件。
- 已有信息直接复用；仅在缺少高影响信息时询问用户，不强制填写初始化问卷。

#### 项目 README 骨架

以下只是可裁剪起点，不是固定契约：

```markdown
# <项目名>

<一句话说明：为谁解决什么问题>

## 当前状态
<设计 / 实现 / 验证 / 发布；已验证/未验证>

## 快速开始
<安装、运行、使用或参与方式；没有可省略>

## 项目文档
- 知识地图：docs/README.md
- 当前工作：work/README.md
- Agent 入口：AGENTS.md

## License
<适用时填写>
```

#### 入口职责

| 入口 | 职责 |
|---|---|
| 根 `README.md` | 面向人的项目介绍、使用说明和导航；可以是安装/运行/使用信息的权威来源 |
| `AGENTS.md` | Agent 启动协议 |
| `docs/README.md` | 长期项目知识地图 |
| `work/README.md` | 工作区管理协议 |

详细产品、领域、架构和模块认知按所属职责维护，不要求把 README 中所有内容机械迁移到 `docs/`。

#### 维护时机

当本轮工作影响根 README 所描述的项目定位、能力范围、使用方式、重要里程碑或导航入口时，在产生变化的 Workflow 中更新受影响内容；正式关闭前由 Consolidation 在现有文档校准中核对 README 与实际状态及相关权威知识的一致性。没有相关变化时，不要求重新读取或修改 README，也不要求重复检查全部链接。

如果某条长期认知只存在于 README：先回流 `docs/`，再在 README 保留摘要和链接。README 不复制权威正文。

### 8. 许可与资产安全

- 项目可以选择自己的 License，但必须保留继承模板内容及第三方 Skill 要求的版权和许可声明。
- 替换项目根 `LICENSE` 时，不得丢失已有许可义务。
- 保护已有用户修改、未跟踪文件、工程资产和 Git 历史。
- 覆盖、删除、迁移或其他具有重大影响的操作，按现有授权规则处理。

### 9. 交给 Agent 执行

```text
使用本模板适配「<项目名>」：
先判断全新项目还是已有项目；
全新项目新建 README 替换模板说明；已有项目保留现有 README 和资产；
在 .agents/README.md 记录模板来源和接入范围；
不裁剪 Skill、不重跑已有有效的产品/架构/工程工作；
验证无模板声明残留、无已有内容覆盖。
```

### 10. 适配后的日常使用

适配完成后，正常描述目标即可，由 [Routing](.agents/routing.md) 选择路径：

- 简单问答/分析 → Direct。
- 单项专业工作 → 对应 Workflow。
- 从模糊想法建立产品/领域/架构基线 → `project-bootstrap`。
- 已有架构、建立工程基础 → `engineering-initialization`。
- 完整 Feature → `feature-development`。
- Bug Fix/Refactoring → `maintenance`。
- 架构演进 → `architecture-evolution`。
- 继续已有工作 → Resume。

以上是可能路径，不是新的路由规则；适配完成不等于获得后续产品研发、工程实施或发布授权。

需要持久工作时在 `work/active/<工作项 ID>/` 保存产物、状态和证据；`index.md` 是工作项整体状态的唯一入口。需要用户确认的基线、重大取舍、生产发布、数据迁移和权限变更仍需明确授权。已确认的长期认知按 [Context Protocol](.agents/context-protocol.md) 回流 `docs/`；正式关闭前由 Consolidation 校准。

### 11. 持续适配（项目演进中）

- **产品、领域、架构、模块、交互和决策**：写入 `docs/` 对应目录，并在 [docs/README.md](docs/README.md) 维护知识入口；不要创建第二套知识库。
- **工程标准**：通用基线见 [docs/standards/README.md](docs/standards/README.md)。技术栈、API、数据库、前端、部署等项目专属规则确认后新增文件，并登记到标准索引。
- **分支模型**：默认按简化协作；需要版本化发布、发布候选冻结或多环境测试部署时，启用 [Git 分支管理规范](docs/standards/git-branches.md)，并按项目实际补充默认分支、环境和远端协作条件。
- **Workflow / Scenario / Template**：优先使用现有能力；只有实际工作反复需要且通用能力不足时，才做项目专属扩展。修改现有 Workflow/Template 需说明原因并重新验证引用。
- **Skill**：优先复用现有 Skill；新增时保留来源、commit、许可、依赖和使用限制，并登记到 [Skills 来源索引](.agents/skills/SOURCES.md)。
- **技术栈与架构**：模板不预设。由项目通过 Architecture Design、Technical Design 和决策记录建立。
- **示例和模拟材料**：不得写入 `docs/` 当作项目事实；需要时明确标注“示例/模拟/示意”，并留在工作项或说明文档中。

## Example

以下示例仅用于说明流程，不包含在本模板的 `docs/` 中，也不代表任何真实项目结论。

假设要做一个内部任务管理应用 **TaskFlow**：

| 阶段 | 路径 | 典型产物 | 长期知识回流 |
|---|---|---|---|
| Discovery | Workflow | `work/active/REQ-001-taskflow/discovery.md`：问题、用户、机会、证据、假设 | 已确认的产品方向 → `docs/product/`；长期未决问题 → `docs/discovery/open-questions.md` |
| Product Definition | Workflow | `product-definition.md`：愿景、用户/价值、能力地图、MVP、指标 | 产品定位、能力结构、IA → `docs/product/`；产品取舍 → `docs/decisions/decision-log.md` |
| Domain Design | Workflow（按需） | `domain-design.md`：统一语言、任务/项目/成员、状态、规则、边界 | 已确认领域模型 → `docs/domain/` |
| Architecture Design | Workflow | `architecture.md`：系统结构、技术选型、工程基础、约束 | 架构 → `docs/architecture/`；工程标准 → `docs/standards/`；模块约定 → `docs/modules/` |
| Engineering Initialization | Scenario | 实际仓库、工具链、测试、CI；`verification.md` | 工程基础状态 → `docs/standards/`、`docs/architecture/` |
| Feature | Scenario | `requirement.md` → `spec.md` → `plan.md` → `tasks/` → 代码/测试 → `verification.md` → `delivery.md` | 需求/设计中的长期规则回流；过程材料留在 `work/` |
| Consolidation | Workflow | 更新 `index.md`、`docs/` 和决策记录；处理 backlog；归档工作项 | 只保留当前有效认知和可追溯历史 |

典型工作项目录：

```text
work/active/REQ-001-taskflow/
├── index.md              # Scenario、阶段、门禁、产物、阻塞、下一步、授权
├── discovery.md          # 按需
├── product-definition.md # 按需
├── domain-design.md      # 按需
├── architecture.md       # 按需
├── requirement.md
├── spec.md               # 复杂时可拆为 spec/<module>.md
├── plan.md
├── tasks/<task-id>.md    # 复杂任务按需
├── verification.md
├── delivery.md           # 按需
├── evidence/             # 大日志、截图、报告
└── assets/diagrams/      # 图表、原型
```

## Evolution

- 模板以版本和 Git Tag 演进：整体版本、成熟度、能力统计和验证记录由本 README、Git History 和 Git Tag 管理；单个继承文件不承载模板建设状态。
- 修改已有 Workflow、Scenario、Routing、Context Protocol 或 Standards 时，说明触发原因、影响范围和重新验证结果；不因为一次特殊任务就重写整个研发体系。
- 项目专属能力优先扩展现有层：新标准加入 `docs/standards/` 索引，新模板加入 `.agents/templates/`，新 Skill 记录来源与许可，新 Workflow 只在通用能力不足时建立。
- 真实项目中的反复问题、失败模式和有效做法，经验证后再回流模板；一次性建设限制不自动成为永久规则。
- 模板本身不包含业务代码；实际项目的代码、测试、配置和运行环境独立演进。

## Current Status

> 本节是模板自身的建设记录，仅用于维护模板；项目实例不需要复制或保留。

**V0.3.0 — Project Adoption** 是模板基础建设阶段的收尾版本：在 v0.2.0 集成基线之上，补齐项目接入与适配、Greenfield/Brownfield 路径、项目 README 初始化与维护、可继承文档中立化及上下文复用规则；不是经过真实项目端到端验证的成熟版本。

### v0.3.0 变更摘要

基于 v0.2.0 至 v0.3.0 的实际提交：

- 增加项目接入教程：GitHub 模板、指定版本、已有 Git 仓库和 Agent 执行方式。
- 支持 Greenfield/Brownfield 适配，明确保留、合并、来源记录和后续路径交接。
- 增加项目 README 可裁剪骨架、初始化与维护规则，并接入 Consolidation 现有文档校准。
- 清理继承文档中的模板建设状态，保持项目中立；明确按需加载、上下文复用和未决事项归属。
- 增加可选 Git 分支管理基线（默认不启用）。
- 移除 Workflow 中的建设历史、Skill 筛选记录和过时临时限制，修正 Consolidation 的权威、路由和归属冲突。

| 能力 | 状态 |
|---|---|
| 阶段性版本 | v0.3.0 Project Adoption（模板基础建设收尾版；非真实项目验证成熟版） |
| 项目接入 | Greenfield/Brownfield 适配教程、项目 README 骨架、来源记录和维护规则；未用真实项目验证 |
| 启动与协作原则（`AGENTS.md`） | V0.1 基线 |
| Routing | V0.1 冻结，待真实任务验证 |
| Context Protocol | V0.1 冻结，待真实工作验证 |
| Scenarios | 5 个，V0.1 冻结，待真实工作验证 |
| Workflows | 11 个可执行；结构基线已建立；均待真实工作验证 |
| Skills | 57 个，含来源、许可和依赖记录；部分运行环境未安装 |
| Templates | 11 个项目级产物模板 |
| Docs 知识地图 | 已建立目录职责、Workflow 读写关系、创建时机和状态规则 |
| 工程标准 | 通用工程与 Git 基线 V0.1 冻结；可选分支管理基线已提供（默认不启用）；项目专属标准待实际项目适配 |

**已验证范围（链接检查更新于 2026-12-05；其余为 2026-11-30 结论）**：

- 静态结构：11 个 Workflow 六节结构完整；模板与 Workflow 双向引用完整；Scenario 与 Workflow 引用有效。
- 链接检查：2026-12-05 复查，1025 个相对 Markdown 链接及其锚点全部有效。
- 技能来源：57 个 Skill 均在索引中登记，均保留许可文件或来源说明。
- 模拟走查：从 `AGENTS.md` 出发的典型路径（问答、探索、设计、工程初始化、Feature、小改、修复、重构、架构演进、恢复、标准适配、上游变更、知识归并）所需文件和入口均存在。
- v0.3.0 发布检查：仅验证版本说明、受影响规则、相对链接和引用关系；临时目录文件行为模拟不等于真实项目适配验证。

**尚未验证**：

- 尚未用真实项目完成端到端研发；模拟走查和静态检查不等于真实研发成功。
- v0.3.0 的项目接入教程、Greenfield/Brownfield 适配和 README 维护规则尚未在真实项目中验证。
- 真实 Agent 的上下文发现质量、跨会话恢复效果和专业产物质量仍需实际任务检验。
- PlantUML/Graphviz、Playwright、Semgrep/CodeQL、性能工具、CI/CD 和部署环境等外部运行时未在模板中安装；安装 Skill 不等于工具已就绪或已执行。
- 项目专属标准、模板、Workflow 和 Skill 的实际适配效果待真实项目反馈。

## License & Credits

- 本模板采用 [MIT License](LICENSE)。
- 第三方 Skills 保留各自许可与来源；使用前请核对 [.agents/skills/SOURCES.md](.agents/skills/SOURCES.md)。其中 `interactive-graph-visualization`、`review-mermaid-relations`、`review-sequence-diagram` 为项目自有资产，采用 MIT License。
- 工程标准参考 Conventional Commits 1.0.0、Semantic Versioning 2.0.0、GitHub Flow、GitFlow、Google Engineering Practices、12-Factor App、OWASP ASVS 和 Keep a Changelog 等公开资料；正文为项目自有表述，不复制外部标准全文，具体来源见 [docs/standards/git.md](docs/standards/git.md) 与相关标准文档。
