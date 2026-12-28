# 将 Harness 接入项目

> [v0.5.3 可选规则与自动工作项](RULES.md)提供独立的 task 命令。启用 rules.json 的 tasks 时，task.json 记录生命周期，index.md 仅作导航，不同时启用 governance.json。下文固定阶段与角色签名约定仅用于原工作流。

[模板首页](../README.md) · [机器检查手册](README.md) · [交给 Agent 执行](#9-交给-agent-执行)

## 接入步骤

目标仓库先用 workspace 定位，必要时配置[计划、环境与恢复](CONTRACTS.md)。已存在计划材料的项目可先沿用旧配置，待准备好 v1 契约后再启用。

先排除模板自己的 governance.json、rules.json 和维护记录，选择目标项目所需路径。

- 只接入验证时，替换 harness.json 的命令，验证正常通过、故意失败和证据失效。ready 需要治理配置。
- 使用固定阶段时，按[治理配置迁移](GOVERNANCE.md)执行 inspect、adapt、审阅草案、apply，再验证产物缺失会阻断 ready。
- 使用自动任务时，按[新项目实操](NEW-PROJECT.md)配置 rules.json 的 tasks。跳过 apply，验收前 ready 应阻断，验收后复验再检查。

按本指南接入时选取 `v0.5.3` 标签并记录提交 SHA。默认分支 `master` 会继续演进，升级前请核对版本差异。

本模板提供可继承的研发体系。按项目现状选择获取方式和适配路径；适配只负责接入，不替代后续产品、领域、架构或工程工作。

### 1. 获取模板

复制时完整保留 `.harness/harness_core/` 与入口脚本。排除源仓库的 `.cache/`、工作项和归档内容，保留 `work/README.md` 及 active、archive 目录结构。若整仓生成新项目，先识别并排除模板维护记录，保留目标项目已有记录。不要继承其他项目的验收结果或授权。

可先参考 [复制适配测试](test_modules.py)。它在临时 Git 仓库中更换检查命令和工作目录，验证五个入口，再改写日志确认审计拒绝。实际接入还要执行目标项目的真实检查并验证一个应失败的场景，记录未覆盖的部分。

| 方式 | 适用 | 操作 |
|---|---|---|
| GitHub 模板仓库 | 新项目 | 仓库已启用模板功能时，点击 “Use this template” → “Create a new repository”；或使用 `gh repo create <project> --template <owner>/<template-repo> --private` |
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

- 先检查所选版本是否包含所需能力。记录实际 Tag 或 commit，未发布的本地修改另行说明。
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
3. **初始化项目状态。** 保留 docs 导航与标准，业务知识按需建立。work 不预填示例工作项；有初始材料时按实际放入对应位置，不编造产品、架构或实现事实。
4. **继承规范层。** `AGENTS.md`、`.agents/`、`docs/standards/` 和 `work/` 管理规则默认继承；不因暂时未使用就裁剪 Skill、Workflow 或 Template。
5. **处理项目资产。** License、Git 默认分支、远端和忽略规则按项目决定；保留第三方许可和版权声明。
6. **验证。** 完成下方[机器检查接入](#机器检查接入)。 项目 README 不再是模板说明；docs/work 没有模板统计、示例或验证声明；相对链接有效。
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
9. **验证。** 完成下方[机器检查接入](#机器检查接入)。 联合检查 `git status`、已暂存和未暂存差异及未跟踪文件，确认只有预期变更；已有文件未被覆盖；无重复权威；链接有效；未跟踪文件和历史未被改写。
10. **交接。** 按实际状态进入 `feature-development`、`maintenance` 或 `architecture-evolution`；不强制工程初始化。

### 5. 文件级适配策略

| 文件/目录 | 处理方式 |
|---|---|
| `.harness/`、`harness.json` | 完整接入时合并脚本和必检策略。按实际目录适配上下文检查，确保 `.cache/` 已忽略 |
| `AGENTS.md` | 继承；已有项目规则合并保留 |
| `.agents/README.md` | 继承；记录模板来源和接入范围 |
| `.agents/routing.md`、`context-protocol.md` | 继承；项目定制可合并 |
| `.agents/scenarios/`、`workflows/` | 默认继承。仅接入部分能力时同步修正不可用的命令与链接 |
| `.agents/skills/` | 继承；已有 Skill 合并，保留许可和来源 |
| `.agents/templates/` | 继承；项目专属模板按需新增 |
| `docs/README.md` | 继承；已有权威文档用链接登记 |
| `docs/standards/` | 继承；项目专属标准合并，冲突按实际规则处理 |
| `docs/` 其他目录 | 全新项目保持空；已有项目保留/映射/链接，不覆盖 |
| `work/` | 继承管理规则。保留已有工作记录，按实际目录适配检查器 |
| `README.md` | 全新项目替换；已有项目保留并按需完善 |
| `LICENSE`、`.gitignore`、Git | 项目决定；已有项目保留，覆盖/删除需授权 |

#### 机器检查接入

完整接入时，先审查 [验证入口](README.md) 和 [检查策略](../harness.json)。只采用文档层时，记录未接入的检查，调整 AGENTS、Workflow 和文档中相关链接与执行要求，不能宣称机器门禁已启用。

1. 核对 Git 仓库根、当前工作树、Python 3.11+、项目入口和 work 布局。模板自检要求两个 work 子目录都存在。项目采用其他结构时先调整检查器和对应测试。
2. 核对配置中的每条命令及其权限，再运行 `python -B .harness/harness.py doctor`。已有 CI 或项目测试可通过适配脚本接入，保留现有门禁。
3. 将实际验收条件映射到项目测试。工程尚未初始化时明确记录覆盖缺口。运行 `python -B .harness/harness.py verify`，用 `summary` 核对结果。修改接入文档或配置后重新验证。
4. 交付前按[预检说明](README.md)核对范围和授权。未授权时不提交、不推送。

### 6. 规范层继承与项目适配

- 默认继承 `AGENTS.md`、`.agents/`、`docs/standards/` 和 `work/` 管理规则。完整接入还包含 `.harness/` 和 `harness.json`。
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
核对 .harness/、harness.json 和缓存忽略规则，先列出将执行的命令与权限。
明确选择治理模式，不混用 governance.json 和 rules.json 的 tasks。接入后运行 doctor、rules、verify 和 summary，明确区分模板自检与业务覆盖。
确认项目 README 无模板声明残留，已有内容未被覆盖。汇报差异、证据和待决定事项。
```

### 10. 适配后的日常使用

下文目录树和阶段产物以固定模式为例。自动模式的最小文件集见[示例](NEW-PROJECT.md)。

适配完成后，正常描述目标即可，由 [Routing](../.agents/routing.md) 选择路径：

- 简单问答/分析 → Direct。
- 单项专业工作 → 对应 Workflow。
- 从模糊想法建立产品/领域/架构基线 → `project-bootstrap`。
- 已有架构、建立工程基础 → `engineering-initialization`。
- 完整 Feature → `feature-development`。
- Bug Fix/Refactoring → `maintenance`。
- 架构演进 → `architecture-evolution`。
- 继续已有工作 → Resume。

以上是可能路径，不是新的路由规则；适配完成不等于获得后续产品研发、工程实施或发布授权。

需要持久工作时在 `work/active/<工作项 ID>/` 保存产物、状态和证据；固定模式使用 `index.md`，自动模式通过 `task show` 和 `task.json` 恢复进度。需要用户确认的基线、重大取舍、生产发布、数据迁移和权限变更仍需明确授权。已确认的长期认知按 [Context Protocol](../.agents/context-protocol.md) 回流 `docs/`；正式关闭前由 Consolidation 校准。

### 11. 持续适配（项目演进中）

- **机器检查**：项目验证命令维护在 `harness.json`，检查器与反例测试放在 `.harness/`。交接和复核方法见[操作手册](README.md)。

- **产品、领域、架构、模块、交互和决策**：写入 `docs/` 对应目录，并在 [docs/README.md](../docs/README.md) 维护知识入口；不要创建第二套知识库。
- **工程标准**：通用基线见 [docs/standards/README.md](../docs/standards/README.md)。技术栈、API、数据库、前端、部署等项目专属规则确认后新增文件，并登记到标准索引。
- **分支模型**：默认按简化协作；需要版本化发布、发布候选冻结或多环境测试部署时，启用 [Git 分支管理规范](../docs/standards/git-branches.md)，并按项目实际补充默认分支、环境和远端协作条件。
- **Workflow / Scenario / Template**：优先使用现有能力；只有实际工作反复需要且通用能力不足时，才做项目专属扩展。修改现有 Workflow/Template 需说明原因并重新验证引用。
- **Skill**：优先复用现有 Skill；新增时保留来源、commit、许可、依赖和使用限制，并登记到 [Skills 来源索引](../.agents/skills/SOURCES.md)。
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

固定模式的典型工作项目录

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
├── evidence/             # 已审阅的持久证据，不含本地原始缓存
└── assets/diagrams/      # 图表、原型
```
