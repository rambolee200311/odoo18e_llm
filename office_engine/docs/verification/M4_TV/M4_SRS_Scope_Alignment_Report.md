# M4 范围决策更新

| 项目 | 内容 |
|---|---|
| 文档状态 | 项目负责人已明确 M4 范围；不构成待批提案 |
| 更新日期 | 2026-11-18 |
| 依据 | Office Agent Standard、M4 TV / RCA 证据、项目负责人本轮明确决策 |
| SRS 文件 | 冻结的 `SRS_office_document_automation_v1.1.0.md` 未在本次修改 |

## 1. M4 要解决的问题

M4 聚焦 TV 已暴露的 Office Agent 自主能力缺口：

1. 意图理解不可靠，用户提出的业务条件可能被遗漏。
2. 业务对象发现不稳定，Agent 不能可靠地从自然语言找到正确的 Odoo 模型和字段。
3. 任务执行不完整，工具调用成功不代表业务结果正确。
4. 错误恢复不足，参数错误后 Agent 不能稳定地自行纠正。
5. 结果交付存在问题，包括公式/聚合验证失败以及失败消息未能显示给用户。

最终验收仍以普通业务员通过自然语言提出任务后，Agent 自主完成任务并交付可验证的正确结果为准；不能用单纯的工具调用或文件生成成功代替。

## 2. 当前范围决策

本轮 M4 不开发：

- 企业级白名单配置审批、策略版本管理或额外字段审批流程。
- 独立审计管理平台、审计审批工作流或其他额外治理机制。
- 预设的后续 M5 治理阶段。

继续保留并复用已有技术安全机制：Odoo ACL、Record Rules、当前已有且必要的字段访问控制、文件完整性校验、Candidate / Accept / Finalize 用户确认机制，以及现有执行日志和诊断能力。不额外增加审批层、治理机制或权限限制。

## 3. SRS 基线处理

此前技术分析记录了冻结 SRS 与 Office Agent Standard 在阶段描述上的差异。该历史差异不改变本轮 M4 范围决策：本 TDD 和后续 M4 工作按项目负责人明确的五项 Agent 能力问题开展。

冻结 SRS 文件作为历史文档保持原样；本次不修订 SRS，也不把其相关表述转化为 M4 新功能、待决审批事项或 TDD 冻结阻断条件。不得据此推演或安排 M5。

## 4. 对 TDD v0.2 的同步要求

- TD-M4-001 记录为已由项目负责人决定，移除 `PROPOSED / PENDING APPROVAL` 状态。
- 删除企业白名单治理、独立审计治理及 M5 规划相关 OPEN、验收项和冻结阻断。
- 保留现有权限、必要字段访问控制、文件完整性和用户确认门禁。
- M4 的技术 OPEN 只围绕 Agent 能力、工具契约、任务正确性、错误恢复、结果验证和消息可见性。

## 5. 依据

- [Office Engine 项目认知](../../context/cognition/OFFICE_ENGINE_PROJECT_COGNITION.md)：Office Agent Standard STD-01～03。
- [M4 TV 阶段关闭记录](M4_TV_Closure_Record_20261118.md)：针对性 TV 结果及历史范围。
- [冻结 SRS v1.1.0](../../requirement/SRS_office_document_automation_v1.1.0.md)：仅作为未修改的历史基线引用。
- [M4 TDD v0.2](../../design/TDD_office_engine_m4_v0.2.md)：已同步当前 M4 范围决策。
