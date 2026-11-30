# Engineering Standards

> 状态：模板基线 v0.1（2026-11-30），项目可适配。技术栈无关的通用工程要求；具体语言、框架、数据库、测试工具和覆盖率阈值由项目补充。规范定义“要求”，不重复 Skill 的专业方法。

## 1. 适用范围与项目适配

- 适用于代码、测试、配置、脚本和必要的工程文档变更。
- 项目可在本文件增加技术栈适配、工具链和质量阈值，但不得删除授权、安全、真实性和质量底线。
- 与现有规范冲突时，以 `docs/standards/README.md` 索引的适用规范为准；例外记录在工作项或决策记录。

## 2. 代码质量

- 变更应聚焦当前目标，不混入无关重写、格式化或重构。
- 代码应可读、可维护；避免死代码、无依据的抽象和重复实现。
- 错误处理应放在系统边界和可恢复位置；不静默吞掉失败。
- 公共接口、数据契约和兼容性变化应明确说明。
- 不得提交密钥、令牌、私钥、真实凭据或敏感配置。
- 代码审查按风险执行：代码变更应完成适用的自审；复杂、高风险或跨模块变更应进行必要的独立审查。审查方法见 [code-review-and-quality](../../.agents/skills/code-review-and-quality/SKILL.md)。

## 3. 测试

- 行为变更必须包含相应测试，或在 Task/Verification 中说明无法测试的原因、风险和替代验证。
- 测试层级应与变更风险匹配：单元、组件、局部集成、契约、E2E 等按适用性选择。
- 缺陷修复应优先补充复现用例和回归用例。
- 测试命令、结果、未覆盖范围和必要证据应记录在 Task Execution Record 或 Verification Record。
- 覆盖率阈值、测试框架和测试数据策略由项目决定；不设通用固定阈值。
- 测试设计方法见 [test-driven-development](../../.agents/skills/test-driven-development/SKILL.md)、[e2e-testing-patterns](../../.agents/skills/e2e-testing-patterns/SKILL.md) 和 [webapp-testing](../../.agents/skills/webapp-testing/SKILL.md)。

## 4. 安全与隐私

- 在信任边界验证输入；不信任外部数据、用户输入和第三方响应。
- 遵循最小权限；认证、授权和敏感操作应有明确边界。
- 密钥、令牌和敏感配置不得进入版本库；使用项目约定的安全注入方式。
- 评估依赖的许可证和安全风险；高风险或敏感变更应按项目规则取得授权。
- 安全测试方法见 [sast-configuration](../../.agents/skills/sast-configuration/SKILL.md)、[stride-analysis-patterns](../../.agents/skills/stride-analysis-patterns/SKILL.md) 和 [threat-mitigation-mapping](../../.agents/skills/threat-mitigation-mapping/SKILL.md)。

## 5. 依赖与构建

- 新增依赖必须有明确用途；优先复用现有能力。
- 依赖锁定、版本策略、缓存和制品管理按项目实际工具执行。
- 检查依赖的许可证、维护状态和安全风险；不引入来源不明的二进制或脚本。
- 构建应可复现；构建、测试和静态检查命令从项目工程配置读取。
- 不在本规范中绑定包管理器、构建工具或特定版本。

## 6. 兼容性与变更

- 公共 API、事件、数据格式和配置变更应评估向后兼容性。
- 破坏性变更必须明确迁移路径、弃用窗口和回滚方式。
- 数据迁移应具备备份、验证和回滚方案；高风险迁移按项目规则授权。
- 具体接口、数据模型和迁移设计由 Technical Design 负责。

## 7. 文档一致性

- 代码、配置、接口或行为变化时，更新受影响的 README、标准、决策和接口文档。
- 文档应说明实际状态：已确认、未实现、部分实现、已验证、已交付分别表达。
- 同一规则只在权威位置维护，其他文档引用，不复制正文。
- 文档写作与结构方法见 [technical-writing](../../.agents/skills/technical-writing/SKILL.md) 和 [writing-design-docs](../../.agents/skills/writing-design-docs/SKILL.md)。

## 8. 质量门禁与证据

- Workflow 负责阶段质量门禁；本标准提供工程要求和检查依据。
- 适用的工程标准应在 Required Context 中加载，在 Quality Gate 中检查。
- 测试、审查、构建、安全扫描和手工验证的证据应关联代码版本、环境、配置和命令。
- 无法满足标准时，记录例外、风险、owner 和后续处理，不静默降低质量。
