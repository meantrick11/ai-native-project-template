# Workflow 组织与编排规范

Workflow 是项目运行的阶段主线。根目录 [AGENTS.md](../../AGENTS.md) 负责入口路由，[状态索引](index.md)标明可用性。当前 [Discovery V0.1](discovery/WORKFLOW.md)（冻结）、[Product Definition V0.1](product-definition/WORKFLOW.md)（冻结）、[Domain Design V0.1](domain-design/WORKFLOW.md)（冻结）、[Architecture Design V0.1](architecture-design/WORKFLOW.md)（冻结）、[Requirement Definition V0.4](requirement/WORKFLOW.md)、[Technical Design V0.1](technical-design/WORKFLOW.md)、[Implementation Planning V0.1](implementation-plan/WORKFLOW.md)（冻结）、[Implementation V0.1](implementation/WORKFLOW.md)、[Verification V0.1](verification/WORKFLOW.md)（冻结）、[Delivery V0.1](delivery/WORKFLOW.md) 与 [Consolidation V0.1](consolidation/WORKFLOW.md)（冻结）可执行，均待真实工作验证；其他预设阶段待建设。

Scenario 组合多个 Workflow，见 [场景索引](../scenarios/index.md)；本索引不规定固定串行顺序。

## 一份 Workflow 应明确

| 项目 | 要回答的问题 |
|---|---|
| Purpose | 本阶段解决什么问题？ |
| Trigger | 什么事件触发？ |
| Entry Criteria | 进入前必须具备哪些输入或状态？ |
| Required Context | 需要读取哪些项目文档和工作项信息？ |
| Constraints | 阶段内有哪些边界与禁止越过的决定？ |
| Procedure | 按什么步骤执行，步骤何时算完成？ |
| Skills & Tools | 调用哪些可用能力和工具？ |
| Templates | 哪些产物使用何种结构契约？ |
| Deliverables | 本阶段交付什么、写到哪里？ |
| Verification | 如何检查质量和证据？ |
| Exit Criteria | 什么条件允许退出本阶段？ |
| Context Updates | 哪些工作项、项目文档或过程方法需要更新？ |
| Transition | 下一阶段如何接收；不满足条件时退回哪里？ |

Workflow 应引用 [Skill](../skills/README.md) 和 [Template](../templates/README.md)，并在引用前确认它们真实存在且适用。具体需求、执行计划与证据保存在 [`work/`](../../work/README.md)，项目长期规则保存在 [`docs/`](../../docs/README.md)。

## 阶段衔接

预设目录描述可能的阶段，并非固定串行流程。当前 Discovery 有 V0.1（冻结）、Product Definition 有 V0.1（冻结）、Domain Design 有 V0.1（冻结）、Architecture Design 有 V0.1（冻结）、需求定义有 V0.4、技术设计有 V0.1、实施计划有 V0.1（冻结）、实现有 V0.1、验证有 V0.1（冻结）、交付有 V0.1、知识归并/归档有 V0.1，状态为可执行、待真实工作验证；阶段内允许回退和迭代。Discovery 将模糊想法/问题/机会转化为有依据的项目认知；Product Definition 将已确认认知转化为目标用户、价值、范围、能力形态和成功指标；Domain Design 将产品认知转化为领域概念、统一语言、对象/关系、规则、生命周期和边界；Architecture Design 将产品/领域/需求转化为系统架构、工程基础设计和架构约束；后续阶段根据 Scenario 选择需求、技术设计或其他 Workflow。

新增或启用 Workflow 时，先提供实际流程文件与可检查的退出条件，再更新[索引](index.md)及根目录路由引用。当前建设 Discovery V0.1（冻结）、Product Definition V0.1（冻结）、Domain Design V0.1（冻结）、Architecture Design V0.1（冻结）、Requirement Definition V0.4、Technical Design V0.1、Implementation Planning V0.1（冻结）、Implementation V0.1、Verification V0.1（冻结）、Delivery V0.1 与 Consolidation V0.1；其他阶段不在本轮范围，不提前生成空流程。
