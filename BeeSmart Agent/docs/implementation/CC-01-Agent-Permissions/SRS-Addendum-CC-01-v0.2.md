# SRS Addendum — CC-01 统一权限解析与资源所有权

| 状态 | 实施完成；L1/L2 通过 |
|---|---|
| 基线 | CC-01 v0.2 Frozen |
| 适用范围 | BeeSmart Agent SRS v1.0 中的 Security Management、Data Access 和 Runtime 功能资格需求 |

本增补细化现有 SRS，不引入新的用户角色、权限组或业务功能。

## 产品需求补充

1. **Agent 功能资格**由 `_get_agent_capabilities(user=None)` 读取 Odoo 用户所有有效直接及隐含组的授权并集。菜单或工具可见性只负责呈现；Runtime Dispatch 必须按当前 Odoo 用户重新检查功能资格。
2. **业务数据访问**继续遵守既有契约：Agent Object grant 与当前用户 Odoo ACL、Record Rules、字段和公司范围共同约束直接数据访问。功能 capability 不授予模型访问权；Odoo 管理员身份不绕过关闭的 Agent Object grant。Business API 仍采用独立的可信注册、Enabled 状态和 API 自身授权契约。
3. **临时结果私有性**由结果 Header 的 owner、Run、有效期及精确登记的 Action/View/Dataset 关系确定。Odoo 权限组成员关系不等于结果资源所有权；把非 owner 加入相同 UI 组不得读取其结果。
4. **访问路径一致性**必须覆盖 Odoo 原生 Action Load（包括直接 URL 打开时的 Action Load）、Action 和 List 数据 RPC、Dataset Header/Row 访问。伪造 context、Action ID、Header ID 或公司上下文不能扩大访问。
5. **拒绝可诊断性**区分正常权限拒绝、资源过期、配置异常和程序异常。拒绝应安全失败并保留准确类别；不得仅用含糊 `result_unavailable` 隐去过期或授权状态。
6. **CC 间过渡保护**：CC-01 完成后，历史直接业务模型 Action/View 保留既有 owner groups 和隔离。其历史迁移只属于 CC-02，不因新 Dataset owner 机制通过而自动改变。

## 追溯

| SRS 主题 | 技术与验收追溯 |
|---|---|
| Security Management：功能权限并集 | [TDD Addendum](TDD-Addendum-CC-01-v0.2.md) §1；`agent_access.py`、`agent_runtime.py`；`TestWdAgentCapabilities`。 |
| Data Access：Agent grant × Odoo 原生权限 | 既有 SRS FR-DATA/NFR 安全边界；Object Access 4-way 矩阵与 Record Rule L2。 |
| Runtime 资源私有性 | [TDD Addendum](TDD-Addendum-CC-01-v0.2.md) §2–3；Action/RPC/Dataset owner 测试。 |
| CC-02 前置保护 | CC-01 Final Acceptance Report；历史 Action/View 未迁移，须在 CC-02 单独验收。 |

完整执行结果见 [ATR-CC-01](ATR-CC-01.md)。
