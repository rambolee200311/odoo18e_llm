<!-- Skill bundle metadata
Source path: docs/context/cognition/Odoo_Engineering_Guidelines.md
Source version/status: Odoo 版本无关; Frozen
Synced: 2026-11-23
-->

# Odoo Engineering Guidelines
## Odoo 开发工程准则
## Status: Frozen
## Version Policy: Odoo 版本无关

本文件定义 Odoo 开发的默认工程行动准则。

这些准则属于 SHOULD / SHOULD NOT。

Agent 应默认遵守，但在具体项目存在明确、合理的工程原因时允许偏离。

偏离时必须：

1. 有明确技术理由；
2. 不违反任何 Odoo Engineering Rule；
3. 不改变 SRS / DDD / TDD 已冻结语义；
4. 重大偏离记录在适当的 TDD / Coding Contract / IHR 中。

---

## 1. Odoo Native First

优先使用 Odoo 原生能力解决问题。

默认优先顺序：

Odoo 原生能力
→ 简单 Model / View / Python
→ Odoo 官方扩展机制
→ 必要的成熟第三方组件
→ 自研额外技术

标准 Odoo 能够合理解决的问题，不增加额外技术层。

---

## 2. Simple Models

Model 应保持简单、直接、符合 Odoo ORM 习惯。

优先使用：

- 标准 Field；
- Many2one / One2many / Many2many；
- Related；
- Compute；
- Constraint；
- 标准 ORM Method；
- 清晰的 Business Action。

避免无必要增加：

- Repository；
- DAO；
- DTO；
- Mapper；
- Entity Wrapper；
- Generic Engine；
- 自建 ORM；
- 额外 Persistence Layer。

> **不要在 Odoo Framework 上再造一个 Framework。**

---

## 3. Simple Views

View 应优先使用 Odoo 标准能力：

- Form；
- List；
- Search；
- Kanban；
- Wizard；
- Domain；
- Context；
- Modifier；
- Standard Widget；
- View Inheritance。

标准 XML View 可以合理解决的问题，不开发自定义 Owl / JavaScript / Widget。

避免：

- 复杂 XPath；
- 多层脆弱继承；
- 复制整个官方 View；
- 大量动态 UI 逻辑；
- 将核心业务正确性建立在 UI 隐藏逻辑上。

---

## 4. Explicit Business Logic

核心业务规则应清楚地存在于 Model / Business Action 中。

避免：

- 隐式副作用；
- Compute 中执行复杂业务动作；
- Context 中隐藏关键业务事实；
- View 中实现核心业务规则；
- 通过技术技巧隐藏实际执行路径。

> **Simple Models, Simple Views, Explicit Business Logic.**

---

## 5. Robust Before Clever

优先选择：

- 清晰；
- 可预测；
- 易测试；
- 易排错；
- 易升级；
- 易维护；

的代码。

避免为了技术技巧使用：

- Meta-programming；
- Monkey Patch；
- Runtime Method Replacement；
- 复杂 Decorator；
- 过度 Generic；
- 难以理解的动态代码。

> **健壮优先于聪明。**

---

## 6. Avoid Premature Abstraction

不要为了消除少量重复代码过早建立通用框架。

少量、清晰、容易理解的重复代码，可以优于错误的抽象。

只有多个场景已经形成稳定、真实的共同模式时，再进行抽象。

> **可以拆方法，不要轻易造框架。**

---

## 7. Minimize Additional Technology

能够通过 Odoo 原生能力稳定完成的，不应无必要引入：

- Redis；
- Kafka；
- RabbitMQ；
- Celery；
- 独立 Worker；
- 微服务；
- Elasticsearch；
- 独立缓存层；
- Event Bus；
- CQRS；
- Event Sourcing；
- 自建前端框架；
- 大型第三方技术依赖。

额外技术必须解决真实存在的问题。

> **技术复杂度必须由问题驱动，而不是由 Agent 的技术偏好驱动。**

---

## 8. Real Odoo Behavior First

设计、编码和测试应尽可能遵循真实 Odoo Runtime 行为。

优先：

- ORM；
- 正式 Business Action；
- 真实用户权限；
- 真实 Module Dependency；
- 真实 Odoo Runtime；
- 真实 Upgrade Path。

Mock、Shortcut 和辅助脚本可以用于开发，但不能替代对关键真实行为的验证。

---

# Agent Default Decision Rule

当存在多个可行方案时，默认选择：

**Odoo Native
→ Simple
→ Explicit
→ Robust
→ Testable
→ Maintainable**

而不是：

**More Layers
→ More Frameworks
→ More Infrastructure
→ More Cleverness**

最终原则：

> **Use the simplest Odoo-native solution that robustly satisfies the requirement.**
>
> **在能够稳健满足需求的前提下，优先采用最简单的 Odoo 原生方案。**

---

## 附录 A：原生 HTTP 入口兼容性与分层验收教训

**记录日期：** 2026-11-23  
**案例来源：** Office Engine CC-M4-05；故障分析见 `office_engine/docs/implementation/evidence/CC-M4-05/AI_Service_Connection_Fault_Analysis_20261123.md`

本附录记录 Odoo 原生 Discuss EventSource 路由兼容性缺陷及其工程要求。它补充 §8“Real Odoo Behavior First”，不改变 Odoo ACL、Record Rules、消息确认或既有验收职责。

### A.1 案例事实与根因

- CC-M4-03 的提交 `2719bceb` 在继承 Odoo 原生 Discuss Controller 时，为 `/llm/thread/generate` 显式设置 `methods=["POST"]`。
- 上游 Discuss 前端通过 `EventSource` 对该入口发起 HTTP `GET`。覆盖路由后，Odoo 活动路由仅接受 `OPTIONS` 和 `POST`，真实 UI 无法发送 AI 消息，并显示 `Lost connection to AI service`。
- 当时自动化回归通过，但没有在 Odoo 运行时验证该入口的 HTTP 方法契约；真实 UI HVR 才暴露了问题。
- 根因是 Controller 覆盖破坏了原生入口的 HTTP 路由契约，自动化测试遗漏真实 HTTP 协议层验证。提交记录没有说明有意将入口改为 POST；因此按缺陷处理，不把方法限制视为批准过的接口变更。

### A.2 原生入口扩展规则

继承、覆盖或包装 Odoo 及第三方框架的原生 Controller、路由或其他外部入口时，应保留原有对外兼容契约。至少核对并保持与本次扩展相关的：

- 路径及 HTTP 方法；
- 认证、CSRF 与访问控制语义；
- 请求和响应类型、关键响应头及错误行为；
- 调用时序、事务边界和客户端可观察行为。

若需求确实要求改变契约，必须先说明影响范围、现有调用方、兼容或迁移策略，并在实现和验收材料中记录；不得因重写装饰器或复制路由声明而意外收窄或扩大原生行为。

### A.3 协议级验证要求

修改原生 HTTP 入口时，应增加覆盖 Odoo 实际路由注册和请求分发的协议级自动化或集成测试。测试须通过运行时路由/HTTP 客户端验证原有方法及必要的请求、响应行为；如果增加、删除或改变方法，也须验证变更后的实际行为。

只调用 Controller 内部 Python 方法、只检查装饰器源码，或只验证上层业务方法，不足以证明 HTTP 契约正确。真实 UI HVR 可补充端到端证据，但不能替代可重复的协议级回归测试。

### A.4 分层验收与缺陷回归

- 中间 CC 以自动化和组件集成测试为主，针对各自变更边界验证真实运行时行为。
- 最终集成 CC 应执行真实 UI HVR，检查用户实际经历的端到端流程。
- HVR 发现缺陷后，应在适当的自动化层补充可重复的回归测试；修复后重新执行受影响的 HVR 场景。
- 自动化通过不能替代最终 UI 验收；HVR 尚未复验时应标记为未完成或受阻，不得报告为 PASS。

### A.5 本案例修复及验证状态

- **最小修复：** 从 M3 Controller 的路由覆盖中移除显式 `methods=["POST"]`，让 Odoo 保留原生 EventSource `GET` 契约；没有修改上游 Controller 或公开路由接口。
- **自动化回归：** 新增基于 Odoo 活动路由表的 GET 匹配测试，并运行既有 SSE 事务缓冲测试；定向模块升级/测试结果为 **2/2 PASS**。修复后运行时路由可匹配 GET，POST 也仍可匹配。这组测试证明了运行时路由注册和方法匹配，但没有通过 HTTP 客户端完整执行请求分发并核验 SSE 响应；完整协议集成验证仍待补充。
- **真实 UI 证据：** 修复前真实 Odoo UI 可复现发送失败，这是本缺陷的发现证据。修复后重启使原浏览器会话失效，标签页进入登录页；尚未取得重新登录后的 AI 消息发送结果。因此修复后 UI HVR **BLOCKED / 待复验**，不宣称完整 HVR PASS。
- **证据边界：** 修复前 EventSource GET 的具体 HTTP 响应码没有被捕获，记录为 UNKNOWN；路由表方法不匹配已由运行时证据确认。

详细执行记录、代码位置及日志路径见上述 CC-M4-05 故障分析报告。
