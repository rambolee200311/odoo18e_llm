# Agent Security 授权路径分离 — 设计变更草案 v1.0

| 属性 | 内容 |
|---|---|
| 状态 | 用户已批准（2026-12-12）；授权实施 |
| 日期 | 2026-12-12 |
| 适用范围 | BeeSmart Agent Object Access、Business API Access 与 CC-04 Security TV |
| 决策来源 | 用户于 2026-12-12 提出的 Agent Security 架构决策变更 |
| 实施状态 | 设计决策已转入 SRS v1.3、TDD v1.2、Plan v1.2 与 CC-04 v1.1；产品实施及验收另见执行报告 |

## 1. 评审事项与建议结论

建议将 Agent Object Access 与 Business API Access 定义为两条独立授权路径：

1. **直接数据访问**：`Agent Object Access(model, operation) AND 当前用户 Odoo ACL/Record Rules`。
2. **Business API 调用**：检查 API 在可信代码注册表中的有效注册，以及对应 `wd.agent.api.access` 记录为 Enabled；不检查该 API 涉及模型的 Agent Object CRUD 授权。
3. **API 内部数据访问**：默认由固定 API 在当前用户 ORM 环境下执行，实际 ORM 操作自然受 Odoo ACL/Record Rules 约束。若 API 契约明确允许受控 `sudo()`，由该 API 负责验证调用者、目标数据范围、公司/租户边界及业务规则。
4. 保留可信代码注册表、固定执行绑定、参数 Schema 校验、API 启用/撤权检查、现有 Odoo Savepoint/事务机制、API 副作用及外部调用契约。继续禁止任意模型方法调用和通用 ORM CRUD。
5. TV-AGENT-ACCESS-CONTROL-01 的 TV01–TV08 已验收关闭，其对象路径证据继续有效；不重跑、不改写。

**关于 Odoo ACL 的边界：** Dispatcher 不再通过 API 声明的模型清单预先运行统一 ACL/Object 授权门禁。API 使用普通当前用户 ORM 时，具体 ORM 查询或写入仍执行 Odoo 原生 ACL/Record Rules；API 使用受控 `sudo()` 时，必须遵守 API 自身已声明的授权契约。不得把“移除 Agent Object 绑定”解释为所有 API 都可以绕过 Odoo 原生规则。

## 2. `Required Object Access Rights` 是否可以移除

**建议完全移除作为授权机制的 `permission_bindings`，并移除 `Required Object Access Rights` UI 字段。** 本次源码检索中，`permission_bindings` 只用于：

- 注册时验证模型与 CRUD operation 列表，并写入静态 descriptor；
- Dispatcher 调用 `wd.agent.access._check_model_operation()`，对每一项执行 Agent Object 检查及当前环境 Odoo ACL 检查；
- 管理表单只读展示 Required Object Access Rights；
- 测试断言绑定值、绑定拒绝及该字段/视图存在。

没有发现该清单被用于选取或调用固定处理器、参数校验、事务/savepoint、实际 ORM 行为，或其他与授权无关的运行职责。因此新模型授权规则下，它不再有运行时授权用途；仅保留为空列表、转成“信息”字段或继续维护为空壳，都会留下误导性的第二授权面。

最小变更为：

- 从 `register_business_api()` 参数及 descriptor 移除 `permission_bindings`；移除其列表/模型/operation 验证和稳定注册比较项。
- 从 `_check_api_access()` 移除 Agent Object 与基于绑定清单的 Odoo ACL 前置循环。
- 从 `wd.agent.api.access` 模型移除 `required_object_access_rights` 计算字段及相关显示常量；从 Form 移除对应分组/字段。
- 从注册 fixtures、单元/集成测试移除绑定声明与绑定拒绝断言；新增无 Agent Object grant 时 API 仍按 API 自身授权路径运行的测试。
- 不新增通用 `target_models`、CRUD 授权表或 replacement binding。每个 API 的业务范围、预期效果和 `sudo()` 理由仍属于可信 API 代码及其契约审查内容；既有 `effects`、描述及固定处理绑定继续承担各自已有职责。

代码定位：`wd_agent/models/business_api_registry.py`；`wd_agent/models/business_api_access.py`；`wd_agent/views/business_api_access_views.xml`；`wd_agent_api_test/models/api_definitions.py`；`wd_agent_api_test/tests/test_business_api_access.py`。当前全仓检索只发现这些 `permission_bindings` 产品/测试引用，另有设计文件和历史验收文档引用，详见 §4。

### 固定执行绑定不是待移除的对象授权绑定

Model Method 的可信 `model`/`method`、ORM Service 的固定 `handler`、HTTP API 的固定 handler 与外部范围检查是**执行绑定**，必须保留。它们限定代码实际能执行什么；不等于 `permission_bindings` 对 Agent Object CRUD 的前置授权。LLM 和数据库记录仍不能指定 method、handler、URL、HTTP method、凭据或任意模型操作。

### API 入口授权检查仍须覆盖直接 RPC

当前测试 API 的公开 Model Method 还会在方法入口调用 `_check_api_access()`，以阻止用户绕过 Agent Function Dispatcher 直接 RPC 调用该方法。变更不得删掉这项 API Enabled/registration 保护。实现时应移除其中的 Object/ACL binding 检查，同时保留适用于该入口的 API 启用检查及必要的参数校验。Dispatcher 和公开方法可能存在重复 API 检查；如实施时合并检查，必须保持直接 RPC 同样不能绕过 API 授权，不新增第二套权限服务。

## 3. 目标调用链

```text
直接查询 Function / Action 数据读取
  → Object Access(model, operation) 检查
  → 当前用户 ORM / Odoo ACL 与 Record Rules
  → 返回数据

Business API Function
  → 注册表项有效且固定 adapter 可用
  → wd.agent.api.access: API Code Enabled（每次实际调用重新读取）
  → 参数 Schema 校验
  → 固定执行绑定 / API 入口
  → API 按已声明业务契约执行
       ├─ 默认：当前用户 ORM；实际 ORM 调用执行 Odoo ACL / Record Rules
       └─ 明确例外：受控 sudo；API 自身验证调用者、数据范围和业务规则
  → 现有 Odoo Savepoint 与错误/日志处理
```

`wd.agent.api.access` 表仍有实际用途：将可信注册 API 的开放状态持久化为默认关闭、可撤权且逐次检查的 API 授权。保留注册有效性检查，防止 stale DB row 或不再安装的 provider 被执行。Function 列表是否暴露仅是模型提示；服务端实际调用仍重新检查 API Enabled 与注册状态。

## 4. 文件与组件影响范围

| 对象 | 当前绑定行为 | 变更建议 |
|---|---|---|
| [Security Policy v1.3 Draft](../archive/ERP-Agent-Security-Policy-v1.3.md) §2、§5–7、§11–12 | 将 API 对象绑定与 Odoo 权限列为附加授权层；`sudo()` 通常表述为禁止绕过当前用户权限 | 修改双路径原则：直接访问取 Object/Odoo 交集；API 只以注册与 API Enabled 作为 Dispatcher 授权状态，并由 API 契约负责业务授权。明确默认当前用户 ORM、契约化 sudo 的责任与边界。仍保持 Draft，评审后再更新其版本状态。 |
| [SRS v1.2 Frozen](../SRS-Agent-Access-Control-v1.2.md) FR-02、FR-04、FR-07、FR-08、FR-09、NFR、AT 与授权矩阵 | API 权利被定义为 API Enabled、Object bindings 与当前用户 Odoo 权限的交集 | 不改写 Frozen v1.2；评审通过后建立 v1.3 需求修订。删掉绑定门禁需求，补充 API 调用/内部授权契约、直接 ORM 的原生规则与受控 sudo 验收。保留 Object 路径需求不变。 |
| [TDD v1.1](TDD-Agent-Access-Control-v1.1.md) §4.3、§5.2、§6.1–6.3 | Registry 需 `permission_bindings`；API Code 检查逐项调用 Object Access；Model Method 事前核对 Agent CRUD/Odoo ACL | 不改写既有基线；后续修订删除绑定 descriptor 和统一授权循环。Dispatcher 只做 API 状态、注册、adapter、参数及固定调用；API handler 用普通 ORM 或契约化 sudo 执行业务授权。 |
| [Implementation Plan v1.1](Implementation-Plan-Agent-Access-Control-v1.1.md) §1–3、§6 | IP-CC-02/03/04、L2/L4 与测试矩阵要求验证 API Object bindings | 后续计划修订删掉 API Object 撤权分支；Object Access 自身仍覆盖直接查询。更新 IP-CC-02/03 的 trace 与 CC-04 TV/L4 依赖。保留现有事务、日志及真实任务验收要求。 |
| API Registry `business_api_registry.py` | 必须传入/校验 `permission_bindings` 并把它列入 descriptor 稳定性比较 | 删除该授权参数与 descriptor 内容；保留 api_code、provider、参数 schema、api_type、固定 model/method 或 handler、effects、transaction boundary 与外部范围函数。 |
| Dispatcher `business_api_access.py` | `_check_api_access()` 先核实注册/Enabled/schema，再循环 Object grants 与 Odoo ACL；调用 handler 于 savepoint 内 | 删除绑定循环与 `AgentObjectAccessError` 依赖。保留注册、启用、adapter、参数校验、savepoint、结构化拒绝与错误/日志处理。让执行时普通 ORM 的 Odoo AccessError 继续成为拒绝，不能把 dispatcher 前置 ACL 错误当作必然检查点。 |
| API Access 管理 UI / model | 展示 `Required Object Access Rights` 计算字段 | 移除字段、compute 和 Form 分组；保留 API Code、Enabled、描述和固定注册信息等当前有效配置/审阅信息。 |
| 测试 API Registry 与测试 | partner、fixture create API 声明 CRUD bindings；测试断言绑定值、Object deny 及 pre-handler ACL deny | 删除绑定 fixture/旧断言；增加独立性、API Enabled 撤权、注册失效/参数拒绝、普通 ORM ACL/Record Rules、sudo API 自身授权范围及 Savepoint 行为测试。测试应区分 API 状态拒绝发生在 handler 前，与 ORM/业务规则拒绝发生在具体操作中。 |
| [IP-CC-02 Frozen v1.0](IP-CC-02-Business-API-Access-Rights-v1.0.md) | 已关闭 CC 的实施契约明确要求 permission bindings | 历史关闭证据仍保留原状；如架构批准，另出变更记录或后续契约版本，不覆盖已通过证据。 |
| [CC-04 Security TV v1.0 Frozen](IP-CC-04-Agent-Access-Control-Final-Integration-and-Security-TV-v1.0.md) §6、§8、§11、§12 | TV 按 partner/country Agent Read grant 验证；L4 把撤销 API binding 列为 API 撤权场景 | v1.0 保持不可改写；评审后建立增补/新版本：TV-AGENT TV01–TV08 仅复用归档通过证据；API TV 用 Object grant 关闭但 API Enabled 的场景证明路径独立；L4 API 分支撤销 API Code Enabled，Object 分支继续只验证直接读取。 |
| CC-04 执行报告/状态 | 还待 TV-BUSINESS-API、PVT/CMR、L4 及历史回归分类 | 新契约通过并授权后再继续剩余验收；API 相关通过标准按新路径定义。TV01–TV08 已归档结果不重跑。 |

## 5. 新验收语义建议

### Business API TV

需要证明的主正向场景：

- 测试 API 有效注册、API Access Enabled、所需 Odoo 用户本身可访问数据，但对应模型的 Agent Object grant 关闭或不存在；API 按固定 handler 成功执行。这证明 Business API 不再继承 Agent Object CRUD 授权。
- 保持 Agent Object grant 关闭，仅撤销 API Enabled；后续 dispatch 被拒绝。重新启用后可按相同 API 契约再次调用。
- 直接 ORM handler 的目标查询/写入仍受当前用户 ACL/Record Rules 约束；验证在实际 ORM 操作处发生拒绝/过滤，不要求绑定清单预先拦截。
- 对一个明确声明受控 `sudo()` 的测试 API，分别验证未授权调用者/超范围目标被 API 自身拒绝、范围内调用可执行；除非已有合适 API fixture 且无真实业务风险，不新增产品能力，只建立最小隔离测试夹具。
- 未注册、provider 不可用、API Disabled、参数不合法、adapter 不可用仍按当前可信边界拒绝；异常仍回滚现有 Odoo savepoint。
- LLM 自主选择 API、Function 暴露、Dispatcher 调用与 handler 的业务授权结果分开报告；直接 RPC 入口不能绕过 API Enabled 检查。

### L4 跨 Worker 撤权

分别验证两条可独立撤权路径：

1. Worker A 允许直接模型查询及已 Enabled 的 Business API。撤销 Object Read 后，Worker B 对直接模型查询拒绝；Business API 仍按 API Enabled 与自身契约决定结果，不得因 Object grant 撤销自动拒绝。若该 API 使用普通 ORM，Odoo ACL/Record Rules 仍决定其具体数据操作。
2. 恢复 Object Read 后撤销 API Enabled；另一个 Worker 对同一旧 Thread 的 API 调用拒绝，直接读取仍按 Object/Odoo 权限判断。
3. 恢复测试前授权状态，记录提交状态与处理 worker。TV01–TV08 原验收无需重跑。

## 6. 历史证据与 CC-04 状态

- TV-AGENT-ACCESS-CONTROL-01 的 TV01–TV08 只证明直接对象访问路径及其既有拒绝语义。新决定不改变这条路径，已归档证据持续有效且不需要复验。
- 既有 Business API Object binding 测试与 IP-CC-02/CC-04 相关证据记录的是旧需求实现；不删除、不伪装为按新规则执行的证据。新设计获批准后，使用新的定向 API 证据补充。
- CC-04 仍保持 OPEN。API TV、跨 Worker API 撤权和调用链验收暂按本草案待审，不按旧绑定标准继续提交；其余真实任务在其安全路径明确后依 CC-04 新版契约继续。
- PVT-02/05/06/07/08 与 My CMR Private Skill 的任务本身不受模型 Object CRUD 绑定定义改变；若某次真实任务实际调用 Business API，其 API 检查按批准后的契约记录。任务及知识内容不作修改。
- 历史回归失败分类保留原始失败和分类事实；若测试断言依赖 `permission_bindings`，归入“旧契约预期需迁移”，不得误报产品回归或抹去历史失败。

## 7. 最小实施顺序（批准之后）

1. 按评审结论修订 Security Policy Draft，并建立 SRS/TDD/Implementation Plan/CC-04 的下一版本或正式变更记录；同步明确 API 级普通 ORM 与受控 sudo 的验收要求。
2. 删除 Registry 的 `permission_bindings` API、descriptor 和验证逻辑；删除 Dispatcher 绑定授权循环、管理 UI 字段及计算逻辑。
3. 更新测试 fixture 和定向测试：无 Agent Object grant 时的 API 成功；API Enabled 撤权；当前 ORM 的 ACL/Record Rules；公开 Model Method 的 API 状态保护；必要的 sudo API 自身授权和范围检查；Savepoint 回滚。
4. 运行授权后的目标模块定向验证与 Business API TV；不重跑 TV01–TV08。跨 worker 只测试两条授权的独立撤权。
5. 更新 CC-04 单项报告与调用链路分析；分别保持 Security、Function 集成、LLM 自主调用、业务验收结论。

不新增授权模型、Dispatcher 层、ORM 拦截器、通用 CRUD、第二权限目录或通用 sudo 开关。

## 8. 架构方法符合性

| 对照 | 结论 | 依据/边界 |
|---|---|---|
| 架构设计思想 V1.2 §2.1、§2.3 | 符合 | Odoo 负责确定性授权/事务；直接 ORM 复用原生授权，不复制出 API 通用授权影子层。 |
| 建设与验证指南 V1.1 §2.3–2.4、§2.6 | 符合 | 仅移除无新架构用途的重复 gate，维持清晰 API Function 契约及渐进式定向验证。 |
| 负向原则 NP-10、NP-14、NP-22、NP-24、NP-26、NP-27、NP-33 | 符合 | 不重复实现 ORM ACL、减少中间层；不把新评审变成 Runtime 门禁；不重复验证已通过 TV；不加通用组件；优先使用原生 ORM/API。 |
| 负向原则 NP-15、NP-16、NP-18、NP-20 | 符合 | API 级业务授权服务保护业务范围，安全责任不替用户做业务判断；处理技术安全边界，不强迫所有任务走 API。 |

方法论文档本身无需修改。本设计不改变 Mapping、Skill、Prompt 或模型策略。

## 9. 评审结论请求

请评审以下三项：

1. 是否批准 Object Access 与 Business API Access 按 §1 独立授权；API Dispatcher 不再要求对应 Agent Object CRUD grant。
2. 是否批准彻底移除 Registry `permission_bindings`、Dispatcher binding loop 及 `Required Object Access Rights` 只读 UI 字段，不保留空清单或无效替代字段。
3. 是否接受 §5 的路径独立性 API TV/L4 新验收语义，以及依次修订 SRS/TDD/Implementation Plan/CC-04 契约后再继续剩余 CC-04 执行。

本文件为设计变更草案，不构成产品代码实施授权或 CC-04 最终验收报告。


## 10. 批准记录

用户于 2026-12-12 批准 §9 三项决策，并明确补充：Business API 自身负责调用者授权、操作范围、返回数据范围（包括受控 sudo 的读取与写入）；Agent API Enabled 只控制 Agent API 调用及其专用入口，不得影响普通 Odoo 用户原有业务路径。批准后按最小实施方案执行。
