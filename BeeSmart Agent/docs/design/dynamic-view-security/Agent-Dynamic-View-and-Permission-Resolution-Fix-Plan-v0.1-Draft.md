# BeeSmart Agent 权限解析与动态 List View 修复方案

| 文档属性 | 内容 |
|---|---|
| 状态 | 评审草案 v0.1 |
| 类型 | 源码审查与目标架构方案 |
| 范围 | Agent 功能权限、业务数据权限、临时资源所有权、动态 List View 路由及历史资源迁移 |
| 本轮边界 | 仅设计；不修改产品代码、数据库权限、生产数据或现有冻结 SRS/TDD |

## 1. 方案结论

采用一套集中的 Agent 功能权限解析入口，并保留四类授权责任的独立判定：

1. **功能权限**：按 Odoo 当前用户的全部有效组授权求并集，包含隐含组；由 Odoo 原生用户组接口解析，不手工枚举 ACL 表。
2. **业务数据访问**：继续要求 Agent Object Access 全局模型授权，并在当前用户 ORM 环境通过 Odoo ACL 和 Record Rules。该全局 Agent grant 仍按现行 Security Policy 执行，不改为按用户组累加。
3. **Business API**：继续走已批准的独立 API 注册与 Enabled 路径，由 API 自身授权调用者、业务范围和返回范围。
4. **Agent 资源所有权**：由结果集所有者、Run、有效期和资源登记引用确认；用户组成员关系只作为 Odoo 界面的粗粒度可见性条件，不代表资源所有权。

所有 Agent 自定义查询结果列表统一先物化为 Local Data Workspace Dataset，再通过固定的临时结果模型生成 List View。移除 Agent 对查询结果直接在源业务模型创建视图的路径。直接操作已有业务界面时复用可信的现有 Odoo Action，不创建新视图或 Action。

本方案不新增权限模型、ACL/Record Rule 引擎、视图管理平台或通用 Action 执行器。

## 2. 源码与设计基线

### 2.1 权限入口现状

| 位置 | 当前行为 | 设计影响 |
|---|---|---|
| wd_agent/models/agent_access.py 的 _check_model_operation | 读取唯一的模型级 Agent grant，再在当前用户环境调用 check_access(operation)。 | 该路径符合现行 Agent 全局 Object grant 与 Odoo 原生权限取交集的契约。不得将该 grant 改成按组权限并集。 |
| Analytics、Pricing、Knowledge Catalog 等模型 | 存在分散的 has_group('base.group_system')、has_group('base.group_user') 判断；模型访问还由 ACL/Record Rules 控制。 | 相同功能边界分布于不同文件，未来容易出现 UI 与服务端判断不一致。功能门禁应统一调用一个权限解析入口。 |
| wd_agent/models/view_generator.py 的 _owner_group | 查找每个用户专属组；若组成员不止 owner，则抛出内部访问异常。 | 将 Odoo 组成员集合当成资源所有权事实，与默认组、隐含组及合法组成员管理不兼容。 |
| wd_agent/models/result_set.py 的 _is_owned_generated_resource、_cleanup_owner_group | 同样要求组成员严格等于 owner，清理时也依赖该条件。 | 所有权校验与清理都绑定到用户组成员，会把正常成员变更变成资源失败，并可能阻止安全清理。 |

Odoo ACL 对所属组授权按原生规则累积；模型 ACL 检查应使用当前用户环境的 check_access_rights/check_access。不要自行读取 ir.model.access 并实现第二份并集算法。Record Rules 也不是简单的权限并集：全局规则共同限制范围，组规则按 Odoo 语义组合，实际记录查询仍由 ORM 执行。

### 2.2 动态视图现状

- agent_runtime.py 当前公开 create_model_view、create_recordset_view、create_dataset_view 三个 Function。
- _create_view_from_tool 在没有 result_ref 时调用 create_view，直接将 ir.ui.view 和 ir.actions.act_window 建在传入的业务模型上。
- create_recordset_view 也会把临时内存 Recordset 的 ID 集合变成业务模型 Action/Domain，并调用同一直接模型视图生成路径。
- search_records 的普通查询分支可以返回样本行；result_mode='local' 未提供 columns 时只保留进程内 Recordset 引用；只有带 columns 的本地查询才持久化 Local Data Workspace Dataset。
- create_result_view 已基于 wd.agent.result.row 创建 List/Search View，并显式绑定 Action 的 view_id 和 search_view_id。这是目标交付路径。
- view_generator.py 的直接模式将动态 Primary View 建在业务模型上。提高 priority 不能独自防止被其他 Action/菜单选择；Odoo 的隐式默认视图按模型、类型和 priority 选 Primary View。
- Odoo 的 ir.actions.act_window 支持显式绑定 View ID；Agent Action 应继续显式绑定自己的结果视图。
- 当前产品 SRS/TDD 仍允许简单查询直接生成业务模型 List View。这与本方案“自定义查询结果只用 Dataset”的新要求冲突，冻结基线需通过本方案评审后的文档修订来更新，不能只改 Prompt。

### 2.3 已有实现状态说明

当前工作树已有将 Agent View priority 提高、并从隐式 default view 选择中排除 Agent 前缀视图的代码尝试。此前定向测试有失败项，因此这只能作为未完成实现状态，不能作为已验收证据。本方案不更改或替代该工作树状态；后续实施应先确认该代码的测试和迁移状态。

## 3. 目标权限解析机制

### 3.1 单一功能权限入口

在现有 Agent Security/Access 代码中增加一个无数据库状态、无缓存的服务端入口，例如：

- _has_agent_capability(capability_code, user=None)：返回该用户是否获得一个 Agent 功能权限；
- _check_agent_capability(capability_code, user=None)：无权时抛出统一、可审计的权限拒绝异常。

该入口维护少量稳定的功能码到现有 Odoo 组 XML ID 的映射。权限结果按“任一有效授权组授予该功能即允许”求并集，使用 Odoo 原生 user.has_group(xmlid) 解析直接与隐含组。未知功能码、缺失的组定义和无效用户一律拒绝。对当前已存在的管理员/内部用户功能门禁，保持原有授权含义，只集中调用位置，不新增组、不扩大授权。

统一入口由 Controller、Runtime Function 暴露/Dispatch、Knowledge、Analytics、Pricing 等服务端功能调用。界面隐藏按钮只改善 UI，不代替服务端检查。权限在每个新的可信服务边界按当前用户重算，不跨请求缓存授权快照。

### 3.2 Odoo 原生权限与 Agent 功能权限的界线

统一功能解析入口不取代以下现行机制：

| 权限类别 | 检查方式 | 是否按用户组并集 |
|---|---|---|
| Agent 功能门禁 | 集中入口；使用当前用户全部有效 Odoo 组，按功能 grant 求并集。 | 是；通过 Odoo 原生 has_group。 |
| Odoo 模型级 ACL | 当前用户 ORM 的 check_access_rights/check_access。 | 由 Odoo 原生 ACL 计算组权限累积，不手写 ACL 查询。 |
| Odoo 具体记录访问 | 当前用户 ORM 搜索/读取和 Record Rules。 | 不自行将规则都解释成 OR；全局规则与组规则沿用 Odoo 语义。 |
| Agent Object Access | wd.agent.access 中该模型唯一有效 grant 与当前用户 Odoo 权限取交集。 | 否；继续按冻结 Security Policy 使用模型级全局 grant。 |
| Business API | 可信注册、API Enabled、固定绑定和 API 自身的调用者/数据范围校验。 | 不参与 Object grant 并集；保持独立授权路径。 |
| 临时 Dataset/Action 资源 | Header.owner、Run、有效期、资源登记及后端当前用户校验。 | 否；组成员不是资源 owner。 |

对源业务模型不得使用 sudo 完成用户权限检查。目录类技术读取如确需 sudo，仍只限既有受控用途，不能作为业务数据授权的替代。

### 3.3 数据权限与功能权限检查顺序

业务查询或物化数据时：

1. 检查当前用户是否有使用相应 Agent 功能的资格。
2. 对查询模型和明确访问的关系模型调用现有 Agent Object Access 检查。
3. 在当前用户 ORM 环境执行查询，让 Odoo 原生 ACL、Record Rules、字段权限及公司上下文生效。
4. 将实际获准的结果物化进该用户、该 Run 所属的 Dataset。
5. 后续 Worker 和 List View 仅引用该 Dataset；不得回到源模型重建视图查询。

“功能可用”不能推导出“有权读取模型”；“Agent Object grant 已启用”也不能推导出当前用户有 Odoo 数据权限。

## 4. 资源所有权与每用户专属组

### 4.1 所有权权威字段

临时数据、动态 Action 和 View 的 owner 以以下服务端数据为准：

- Result Header 的 owner_id、run_key、到期时间与公司范围；
- Header 的 resource_refs_json 中登记的精确 Action/View model 与 ID；
- 当前登录用户与 Header owner 的一致性；
- 对 Dataset 行的现有 Record Rule 和后端读取检查。

名称前缀和 groups_id 只用于资源识别/界面可见性，不能单独证明所有权。对 Action 的读取或打开，无论用户是否属于显示组，都必须在服务端验证 Header owner、有效期和资源登记。直接读取 wd.agent.result.row 仍由现有 owner Record Rules 限制。

### 4.2 _owner_group() 建议

建议保留 owner-specific 组作为 Odoo Action/View 的**粗粒度界面过滤**，但撤销“组里只能有 owner 一人”的不变量：

- 其他成员因模板、隐含组或正常用户组管理加入该组，不再导致创建失败。
- 创建时只确保 owner 在显示组中；不清空或移除其他成员。
- 即使其他组成员看见 Action 元数据或尝试访问 Action，后端仍按 Header.owner、有效期、登记引用及 Dataset Record Rules 拒绝非 owner 的实际访问。
- _is_owned_generated_resource 根据 Header 与精确资源登记判定资源归属，不检查 group.users == [owner]。
- 清理资源以 Header/Resource References 和是否仍有引用为依据。不得删除非 Agent 创建的组，不得删除组成员；对仍被任意 Action/View 使用的组保留。

因此，本方案不把每用户专属组当作数据隔离机制，也不立即删除现有组。只有在确认 Odoo UI 可见性和后端 owner 检查已覆盖全部调用路径后，未来才可另行评估取消该显示组。当前最小改造保留组以避免扩大变更面。

## 5. 动态 List View 目标链路

### 5.1 自定义查询结果

目标调用链固定为：

search_records(result_mode='local', columns=...) → Local Data Workspace Dataset → create_dataset_view(result_ref=...) → wd.agent.result.row List/Search View → 显式绑定的 Agent Action

- 单模型查询也要将用户要求展示的字段投影为 Dataset columns；简单查询不再直接在源业务模型建动态视图。
- 多模型、关联投影、计算、过滤或排序继续使用现有 Dataset/transform/Python 能力。
- Dataset 在 Odoo 当前用户的授权结果上生成；不把完整数据集发送给 LLM。
- 结果视图的 res_model 固定为 wd.agent.result.row，domain 由服务端绑定到已验证 Header；LLM 不得传入替代模型、任意 domain 或任意 source record IDs。
- 每个 Agent Action 显式设置 view_id、search_view_id 和对应 Dataset Header context。禁止依赖 Odoo 隐式 default view 选择。

### 5.2 Function 与 Runtime 强制约束

Prompt 只用于指导模型，不是安全边界。服务端 Function 列表和 Dispatcher 必须共同约束：

- 从 Agent 可调用 Function 定义中移除面向用户的 create_model_view 与 create_recordset_view。它们不再作为查询结果交付工具。
- create_dataset_view 是唯一的自定义查询结果 List View Function，只接受一个持久 Dataset result_ref；服务端验证 owner、Run、期限、Schema、可见字段和可排序字段。
- 对旧客户端或模型提交的 legacy Function 名称，Dispatcher 明确拒绝并返回稳定的 unsupported_result_view_source/view_source_required 错误；绝不回退调用业务模型 create_view。
- 将 _INSTRUCTIONS 改为所有查询列表均先产生 Dataset，再调用 create_dataset_view；系统提示词明确简单单模型查询也遵循此路径。
- 去除 _create_view_from_tool 中按是否传 result_ref 分流到源业务 create_view 的可调用分支。业务模型的 view generator 不再暴露给 Runtime 查询 Function。

如确需用户进入原有业务界面，沿用 Odoo 已有 Action 和视图，不新建或修改业务 View/Action。只允许使用当前可信页面上下文已提供的 Action 引用；不能让 LLM 提交任意 Action ID、任意域或执行任意 Action。当前若没有可复用的可信 Action 上下文，应沿 Odoo 原生菜单导航处理，不通过创建查询 List View 代替。

### 5.3 视图优先级与默认视图隔离

- Agent 自定义结果只落在 wd.agent.result.row，从模型分离层面避免修改源业务模型的默认视图集合。
- 保留 Agent View 较大的 priority，并在 Odoo 隐式 default view 选择中排除 Agent 生成视图，作为纵深隔离。
- Agent Action 必须显式绑定自身 View ID。原有业务 Action、View、菜单和权限记录不改。
- 历史及新生成的 Agent View 均不得因较小 priority 成为任何原有业务菜单的默认 View。

## 6. 动态视图失败分类

AgentInternalAccessError 等确定的权限拒绝不得被通用异常分支转换为 result_unavailable。建议错误映射为：

- 功能授权拒绝：稳定的 feature_access_denied。
- Agent Object grant 拒绝：现有 object_agent_denied 类别。
- Odoo ACL/Record Rule 拒绝：现有 odoo_model_access_denied 类别。
- Dataset owner/Run/TTL 不匹配：明确的 result_access_denied 或 result_unavailable，对调用方隐藏其他用户是否存在该数据集。
- 不支持源模型 View：unsupported_result_view_source。
- 程序错误：安全的 view_creation_failed，服务端 ERROR 日志保留 traceback。

内部日志应保留 Thread/Task/Response/Function Call/user/function、模型或资源、操作、检查层、实际判断条件和异常 traceback，敏感凭据及不必要业务数据须脱敏。权限拒绝日志说明具体条件；API Key、密码、Token 凭据不得记录。

## 7. 历史资源安全迁移方案

迁移必须先只读盘点，后针对可确定为 Agent 生成的资源修改；不得按业务模型批量删除或改写普通用户资源。

### 阶段 A：盘点与备份

1. 使用 Header 的 resource_refs_json 精确列出 Agent 生成的 Action/View。
2. 对每个资源记录 owner、Run、Dataset/source model、Action 的 res_model/domain/view_id/search_view_id/context、View 的 mode/priority/groups/active。
3. 单独标记：
   - 结果模型为 wd.agent.result.row 的 Workspace 视图；
   - 直接建在业务模型的旧 Agent 动态视图；
   - 无 Header 登记、无法确认来源或被非 Agent Action 引用的资源。
4. 导出拟变更资源的 JSON/SQL 快照并验证可还原。不能确认来源的资源不自动迁移。

### 阶段 B：关闭旧创建路径

升级 Runtime Function definitions、Dispatcher 和系统提示词，使旧直接创建 Function 在服务端拒绝。此后只允许 Workspace Dataset 路径创建新的结果列表。

### 阶段 C：处理历史业务模型视图

- 对精确登记且确认由 Agent 创建的旧业务模型 Primary View，保留可还原快照，并设置较大 priority、确保不进入隐式 default view 选择。
- 对其唯一对应的 Agent Action，按可逆迁移方案移除指向业务 View 的绑定并使其不再返回旧查询结果；保留审计快照。若数据结构不支持安全归档，不删除 Action/View，列为需人工确认项。
- 不修改任何非 Agent View、Action、菜单、模型 ACL 或 Record Rules。
- 历史 wd.agent.result.row 视图和有效 Workspace 资源可保留；到期清理沿现有 Header/Resource References 机制处理。
- 不因迁移而删除用户组或改动用户组成员。

### 阶段 D：处理专属组

- 保留现存 owner-specific 组及全部成员。
- 停止把组成员唯一性作为创建、所有权确认或清理条件。
- 用 Header owner 与资源引用验证历史资源。
- 只有确认某组由 Agent 创建且没有任何 Action/View 引用时，才可按现有安全清理流程删除；若组含其他用户，迁移不得删除该组或移除成员。

### 阶段 E：回滚

迁移包应支持根据阶段 A 的快照还原被修改的 Agent View/Action 属性。数据库回滚必须由管理员按既定备份流程执行。回滚不应覆盖之后新增的普通业务 View/Action，也不得恢复或删除用户组成员。

## 8. SRS/TDD 修订范围建议

本轮不覆盖冻结文件；评审通过后再以增补或新版本修订以下内容。

### SRS 需要调整

1. **Security Management / 用户角色**：定义 Agent 功能权限取有效 Odoo 组功能授权并集；明确它与全局 Agent Object grant、Odoo ACL/Record Rules、API Enabled、资源所有权互相独立。
2. **Data Access / 动态结果交付**：所有 Agent 自定义查询结果 List 均经 Workspace Dataset；不再允许业务模型 Primary View 分支。
3. **私有资源隔离**：Header owner、Run、期限与精确资源引用为所有权依据；权限组成员只影响 Odoo UI 粗粒度显示。
4. **用户业务界面**：请求打开既有业务界面时复用既有 Action，不生成新的业务 View/Action。
5. **错误语义**：明确权限拒绝、资源失效、功能不支持和程序错误的区别。

### TDD 需要调整

1. 定义统一功能权限解析方法、capability 映射、失败关闭与重算边界。
2. 保留 wd.agent.access._check_model_operation 的 Agent 全局 Object grant + Odoo 原生权限交集。
3. 定义 Agent/API/资源所有权各自检查位置和数据契约，不建设统一 ACL/Record Rule 引擎。
4. 修改 Function Schema、Runtime dispatch、_INSTRUCTIONS 与 View Generator 责任：仅 Dataset 可生成自定义结果 View。
5. 将 owner group 从身份权威改为 UI 过滤条件；列出 Header/Resource Ref/Record Rules 的后端所有权检查。
6. 补充 Odoo default view 排除规则、Action 显式 View ID 绑定、错误类别和历史迁移步骤。
7. 保留已冻结 Business API 路径分离契约及四份核心治理文件，不通过本修订改变其安全要求。

## 9. 验收矩阵建议

| 编号 | 验证点 | 通过条件 |
|---|---|---|
| P-01 | 功能权限组并集 | 用户分别通过直接组、隐含组及多个不同授权组获得对应功能；缺失授权、未知 capability 被拒绝。 |
| P-02 | 原生 ACL 并集 | 多组的 Odoo ACL 由 Odoo 原生检查正常累积；Agent 不直接读取 ACL 表或复制计算。 |
| P-03 | Record Rules | 全局规则与组规则继续由 Odoo 解释；即使 ACL 组并集允许，未被记录规则允许的记录仍不可读。 |
| P-04 | Object Access 分离 | Odoo ACL 允许但 Agent grant 关闭时拒绝；Agent grant 开启但 Odoo ACL/Record Rule 拒绝时也拒绝。 |
| P-05 | Business API 分离 | API 使用现有独立注册/Enabled/自有授权；不因 Object grant 变化而改变，普通 Odoo 调用路径不受 API Enabled 影响。 |
| P-06 | 专属组成员变化 | owner 组出现其他合法成员后可创建；owner 可读；非 owner 即使属于组也不能读取 Dataset 或打开有效结果 Action。 |
| P-07 | 所有权判定 | 伪造名称、错误 Header、无登记资源、错误 owner、过期 Run 均拒绝；组名/组成员不能替代 owner 字段。 |
| P-08 | Dataset 强制路由 | 简单单模型、多模型、关联投影和计算列表都先生成 Dataset；只有 wd.agent.result.row View/Action。 |
| P-09 | 旧 Function 拒绝 | 直接 create_model_view/create_recordset_view 请求被服务端拒绝，无业务 View/Action 创建副作用。 |
| P-10 | 业务默认视图 | 多个 Agent Dataset View 与旧 Agent View 存在时，原有业务菜单仍打开原有业务 View；Agent Action 均使用显式绑定。 |
| P-11 | 历史迁移 | 仅修改精确登记的 Agent 资源；普通 View/Action/菜单/权限和所有组成员保持不变；迁移快照可恢复。 |
| P-12 | 拒绝诊断 | 权限错误对用户分类清楚；ERROR 日志记录具体检查层与拒绝条件，不泄露凭据或完整业务数据。 |

本轮只提出验收条件，不执行测试，也不将验收矩阵转成新的 Runtime 门禁。

## 10. 评审时需确认的基线变化

1. 将 Agent 功能权限的多组授权并集写入 SRS/TDD；这只适用于功能门禁，不改变 wd.agent.access 的全局模型 grant 语义。
2. 将自定义查询 List View 从“按任务可直接选业务模型或 Workspace”改为“统一 Dataset 结果模型”。这会取代当前 SRS/TDD 对简单查询直接业务模型 View 的描述。
3. 保留每用户组作为 UI 可见性过滤，但不再作为资源唯一所有者证明；成员变更不得撤销 owner 数据隔离。
4. 认可历史直接业务模型 View/Action 的可逆停用/中和迁移范围。无法确认来源的遗留资源只报告，不自动修改。

---

## 源码和设计依据

- BeeSmart Agent/wd_agent/models/agent_access.py：_check_model_operation，唯一 Agent Object grant 与当前用户 ORM 检查。
- BeeSmart Agent/wd_agent/models/agent_runtime.py：_INSTRUCTIONS、三个 View Function 定义、_execute_tool、_create_view_from_tool、_search_records_local、_materialize_projection。
- BeeSmart Agent/wd_agent/models/view_generator.py：create_view、create_result_view、_owner_group、_resolve_agent_action。
- BeeSmart Agent/wd_agent/models/result_set.py：Header owner、资源登记、_is_owned_generated_resource、_cleanup_owner_group。
- BeeSmart Agent/wd_agent/models/analytics.py、pricing.py、knowledge_catalog.py：分散的当前用户组门禁。
- BeeSmart Agent/docs/SRS-Agent-Access-Control-v1.3.md、BeeSmart Agent/docs/design/TDD-Agent-Access-Control-v1.2.md、BeeSmart Agent/docs/design/ERP-Agent-Security-Policy-v1.4.md：当前冻结的授权路径与责任边界。
- BeeSmart Agent/docs/design/bee-smart-agent-v1.0-consolidation/BeeSmart-Agent-SRS-v1.0.md、BeeSmart Agent/docs/design/bee-smart-agent-v1.0-consolidation/BeeSmart-Agent-TDD-v1.0.md：产品层当前功能与直接视图基线。
- Odoo 18 odoo/addons/base/models/ir_ui_view.py：priority,name,id 排序与 default_view 隐式选择。
- Odoo 18 odoo/addons/base/models/ir_actions.py：Window Action 的 view_id、search_view_id 与 views 计算机制。
- Odoo 18 odoo/addons/base/models/res_users.py、ir_rule.py：组/隐含组及 Record Rules 的原生语义。
