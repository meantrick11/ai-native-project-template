# AI-Native Project Template

一个可复用、技术栈无关、能力驱动的 AI-Native 项目初始化模板。提供 Agent 执行体系、专业研发 Workflow、Scenario 编排、上下文管理、Skills、Templates，以及后续逐步完善的通用工程实践规范。

具体业务、技术栈、架构、特殊项目要求和个人偏好，由实际项目基于本模板进行适配；模板本身不预设具体产品与领域内容。

## 当前能力

| 能力 | 入口 | 状态 |
|---|---|---|
| 启动与协作原则 | [AGENTS.md](AGENTS.md) | 初版 |
| 任务路由 | [.agents/routing.md](.agents/routing.md) | V0.1 冻结，待真实任务验证 |
| 场景编排 | [.agents/scenarios/index.md](.agents/scenarios/index.md) | 5 个 Scenario，V0.1 冻结 |
| 专业 Workflow | [.agents/workflows/index.md](.agents/workflows/index.md) | 11 个 Workflow，可执行，待真实工作验证 |
| 上下文协议 | [.agents/context-protocol.md](.agents/context-protocol.md) | V0.1 冻结，待真实工作验证 |
| 专业能力 | [.agents/skills/README.md](.agents/skills/README.md) | 可复用 Skills 与来源记录 |
| 产物模板 | [.agents/templates/README.md](.agents/templates/README.md) | 项目级产物结构 |
| 长期知识组织 | [docs/README.md](docs/README.md) | 通用目录，待项目填写 |
| 工程规范 | [docs/standards/README.md](docs/standards/README.md) | 通用工程与 Git 基线，项目可适配 |
| 工作项管理 | [work/README.md](work/README.md) | 通用状态、恢复与归档规则 |

## 使用方式

1. 以本模板创建实际项目仓库，保留 `.agents/`、`AGENTS.md` 和目录结构。
2. 在 `docs/` 按需建立产品、领域、架构、标准与决策内容。
3. 用 Routing 判断 Direct/Workflow/Scenario/Resume。
4. 按 Context Protocol 渐进加载上下文，按 Scenario/Workflow 执行。
5. 在 `work/active/<工作项 ID>/` 保存当前工作、状态和证据。
6. 将已确认且长期有效的结果回流到 `docs/`。

## 状态说明

- 本模板的 Workflow、Scenario、Routing 和 Context Protocol 为初版建设成果，尚未经过真实项目全链路验证。
- 工程规范是模板基线，实际项目可按技术栈、团队和发布形态适配；具体工具和阈值不预设在通用模板中。
- 静态文档评审、示例和模拟材料不代表真实项目验证成功。
- 第三方 Skills 保留各自许可与来源记录；使用前请核对 [.agents/skills/SOURCES.md](.agents/skills/SOURCES.md)。
