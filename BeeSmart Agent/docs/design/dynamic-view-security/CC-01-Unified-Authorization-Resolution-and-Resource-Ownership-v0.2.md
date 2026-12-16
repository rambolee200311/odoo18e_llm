# CC-01 — Unified Authorization Resolution & Resource Ownership

## 1. 文档状态

| 属性 | 内容 |
|---|---|
| 状态 | Frozen v0.2 — Approved Implementation Baseline |
| CC 状态 | CLOSED — L1/L2 通过，2026-12-16 |
| 替代关系 | 本版为当前实施基线；v0.1 Draft 保留为历史版本，不覆盖 |
| 目标 | 集中 Agent 功能权限解析，并将 Agent 临时资源所有权与 Odoo 组成员关系分离 |
| 依赖 | 无；是 CC-02 的强制前置条件 |
| 验收层级 | L1 自动化、L2 组件集成 |
| 禁止事项 | 不改产品范围或生产数据；不实施 CC-02；不执行真实模型任务或完整 HVR |

## 2. 目的和架构决策

### AD-01：单一有效功能权限集合

新增 _get_agent_capabilities(user=None)，作为 Agent 有效功能权限的唯一解析入口。它返回用户全部有效 Agent capability 的并集，包含通过 Odoo 隐含组关系获得的授权。

_has_agent_capability(capability, user=None) 必须通过 _get_agent_capabilities(user) 判断成员资格；_check_agent_capability(capability, user=None) 必须复用 _has_agent_capability，不能独立读取组、ACL 或重新解析授权。

### AD-02：所有功能门禁复用统一解析

Function 定义暴露、Runtime Dispatch、Controller 及其他 Agent 功能门禁统一使用该机制：

- Function 暴露阶段读取 _get_agent_capabilities(user)，只暴露该用户具备 capability 的 Function。
- Runtime Dispatch 阶段对被调用 Function 调用 _check_agent_capability，不能依赖之前的工具列表或模型记忆。
- Knowledge、Analytics、Pricing 等其他 Agent 功能门禁通过 _check_agent_capability 检查。
- 所有调用以当前请求/事务的 Odoo user 为准，不使用模型参数指定用户，不跨请求缓存 capability 集合。
- 不直接在上述调用点散落 has_group，也不在 _has_agent_capability/_check_agent_capability 中实现第二套解析。

工具或页面只隐藏 Function/按钮不构成服务端授权；最终 Dispatch 和模型操作仍要执行其自身权限检查。

### AD-03：四类授权职责分离

- Agent 功能资格：_get_agent_capabilities 解析的 capability 集合。
- 业务模型访问：Agent Object Access 全局 grant AND 当前用户 Odoo ACL/Record Rules。
- Business API：可信注册、API Enabled、固定执行绑定与 API 自身业务授权。
- 临时结果所有权：Header owner、Run、TTL、资源登记引用和现有结果 Record Rules。

Odoo ACL 组授权并集继续由 Odoo 原生权限 API 计算。Agent Object Access 保持全局模型级唯一 grant，不随用户组并集扩大。Record Rules 保持 Odoo 原生语义。

### AD-04：组成员不等于资源所有者

owner-specific group 只承担 Action/View 的粗粒度 UI 可见性职责。组成员集合不是 Header/Action/View/Dataset owner。组成员因模板、隐含组或合法管理操作变化时，不得错误授予数据访问，也不应把新 Dataset 资源的所有权判断依赖于组成员唯一性。

### AD-05：新 owner 校验通过前保持旧隔离

在替代的资源 owner 检查完成 L1/L2 并覆盖 Odoo 原生 Action 加载、直接 URL、RPC 和 Dataset 访问前：

- 不移除或放宽现有 Agent Action/View 的 groups_id 限制。
- 不清空、删除或修改 owner group 成员。
- 不移除现有直接业务模型 Action/View 的 owner 隔离逻辑。
- 如旧资源 owner 或登记关系无法验证，按拒绝访问处理，不从名称推测 owner。
- 新的 owner 校验验证通过后，允许新建 Workspace Dataset 资源改用 Header owner 作为权威所有权依据；CC-02 迁移前，历史直接业务模型 Action/View 继续保留原隔离设置。

## 3. 范围

### 包含

- 盘点 wd_agent 所有 Agent capability 检查、Function 暴露/Dispatch、Odoo ACL 检查、Object Access、Business API Access、Private Skill/Thread/Usage 所有权及动态资源检查位置。
- 新增 _get_agent_capabilities(user=None)，并将 _has_agent_capability/_check_agent_capability 改为复用它。
- 将现有 Agent 功能门禁统一迁移到 capability 机制，不新增 Odoo 权限组或权限数据模型。
- 保持现有 Odoo ACL、Record Rules、Agent Object Access 和 Business API 授权路径。
- 以 Header.owner_id、run_key、有效期及 resource_refs_json 校验 Action/View/Dataset 所有权。
- 覆盖普通 Odoo Action 加载、直接 URL、RPC 和 Dataset 访问的 owner 隔离。
- 调整 owner group 的创建、校验和清理；不要求新 Workspace 资源的组成员只有 owner；不删除组成员。
- 区分拒绝、过期、配置异常和程序异常日志。

### 不包含

- CC-02 的 Dataset 强制 List View 路由、Function 移除、历史业务 View/Action 迁移。
- 增加权限配置表、Agent 专属用户组、每用户 Object grant 或新的权限管理 UI。
- 改动普通 Odoo 用户组成员、ACL、Record Rules、Business API 自有授权契约。
- 全浏览器 HVR、真实模型调用、生产环境验证。
- 任意 Odoo 权限记录或用户数据迁移。

## 4. 统一 capability 契约

### 4.1 _get_agent_capabilities

签名：

_get_agent_capabilities(user=None) → frozenset[str]

要求：

1. user 为空时使用当前 env.user；指定 user 必须是单一有效 res.users 记录，且不得来自模型/Function 参数。
2. 维护受信任的静态组到 capability 映射。解析器通过 Odoo 原生 user.has_group(group_xmlid) 判定有效组；该 API 负责包含隐含组的有效成员语义。
3. 将用户所有有效组对应的 capability 集合做并集，并返回不可变集合。
4. 未知/移除的组 XML ID、无效用户或 capability 映射配置异常不得授予权限；配置异常要记录并失败关闭。
5. 不手工读取 ir.model.access 并累加权限，不解释或复制 Record Rules，不读取模型提交的任意 group ID。
6. 不持久化结果，不跨请求、任务或 Run 缓存。

### 4.2 _has_agent_capability 与 _check_agent_capability

- _has_agent_capability 仅从 _get_agent_capabilities(user) 返回集合中判断 capability 是否存在。
- _check_agent_capability 仅调用 _has_agent_capability；允许时返回成功，拒绝时抛出已有安全异常类别并携带 capability、用户、检查层和拒绝原因。
- 两者不得各自遍历 Odoo 组、直接调用 has_group 或读取 ACL。
- Function 暴露可直接取得一次 capabilities 集合做筛选；Dispatch 对每次调用重新执行 _check_agent_capability。

### 4.3 Odoo 权限与授权范围

| 权限类别 | 检查方式 | 组权限并集语义 |
|---|---|---|
| Agent 功能 capability | _get_agent_capabilities 的静态组→capability 并集 | Odoo 有效组中任一 grant 组授予 capability 即允许 |
| Odoo 模型 ACL | 当前用户 ORM 的 check_access_rights/check_access | 由 Odoo 原生计算 |
| Odoo 具体记录 | 当前用户 ORM 查询和 Record Rules | 由 Odoo 原生全局规则/组规则语义计算 |
| Agent Object Access | 唯一全局模型 grant AND 当前用户 Odoo 权限 | 不按 Agent 或 Odoo 组累加 grant |
| Business API | 可信注册 + API Enabled + API 自身授权 | 与 Object Access 独立 |
| Dataset/Action/View owner | Header owner、Run、TTL、精确资源引用和 Record Rules | 不由组成员关系定义 |

统一 capability 机制不替代其他任何一行的授权判断。

## 5. 资源 owner 与多访问路径契约

### 5.1 owner 权威数据

Action/View/Dataset owner 校验至少使用：

- Header.owner_id 与当前 env.uid 一致；
- Run key 与 Header 关联且有效；
- Header 未过期；
- Action/View 的 model 与 ID 精确登记在 Header.resource_refs_json；
- Action context/header identity 与被访问资源一致；
- Dataset Row 在当前用户环境仍受 owner Record Rules 限制。

资源名称、组名、groups_id 成员都不能代替 Header owner 或资源登记。任何未登记、owner 不匹配、伪造 context 或过期资源必须拒绝。

### 5.2 必须覆盖的独立访问路径

owner 集成测试不得仅调用 Agent Action Resolver。至少验证：

| 访问路径 | 通过标准 |
|---|---|
| Odoo 原生 Action 加载 | 通过实际 Odoo Web Action Load/RPC 读取 ir.actions.act_window 时，owner 可加载；非 owner 即使属于 groups_id 中的组也被后端 owner 校验拒绝，不能获得可用的资源绑定。 |
| 直接 URL | owner 打开 /odoo/action-<id> 能访问自己的结果；非 owner 使用同一 URL、伪造 context 或改 header 引用均被拒绝，不能借默认视图或 Action 加载绕过。 |
| 原生 RPC | 覆盖 Action 读取及 List View 数据 RPC（如 web_read/web_search_read/search_read）；非 owner 不能通过传 action id、domain、context 或 Header ID 绕过。 |
| Dataset 直接访问 | 非 owner 直接对 wd.agent.result.set/row 发起 read/search_read/export 等可用访问均被 Record Rules/服务端 owner 检查拒绝；owner 可读取其有效数据。 |
| 无 Action 直接请求 | 不带 Agent Action context 的直接 Dataset 请求也不能访问其他 owner 数据；Action URL 不能作为唯一保护点。 |

测试用户至少包括资源 owner 和有意加入同一 owner-specific UI group 的非 owner。测试需检查 Odoo 原生 Action/数据访问路径实际调用了 owner enforcement；若某条路径没有服务端钩子，必须在现有 Agent 资源读取边界补齐最小校验后才能通过。

### 5.3 owner group 和清理

- 保留 owner group 的 groups_id 用途，不把其组成员集作为 owner。
- 新 Workspace 资源不再因为 group 中存在其他用户而拒绝创建；但前提是 5.2 中全部替代 owner 路径已通过。
- 在 5.2 测试通过前，不放宽旧访问保护，也不改变现有 groups_id 配置。
- _is_owned_generated_resource 基于 Header 与 resource_refs_json 的精确关联；不以 group.users == [owner] 证明所有权。
- 清理只处理经 Header 精确登记、无其他资源引用且 owner 关系可验证的 Agent 资源。不得删除其他用户、移除组成员或删除仍有 Action/View 引用的组。

## 6. CC-01 至 CC-02 的历史资源过渡保护

此机制仅确保两个 CC 间旧历史资源继续安全；不实施 CC-02 的迁移功能。

1. CC-01 不修改任何历史直接业务模型 Action/View 的 groups_id、domain、view binding、active 或 group membership。
2. 现有直接业务模型 Action/View 保留部署前的 owner 显示组约束。新增 owner enforcement 在普通 Odoo Action Load、直接 URL、数据 RPC 和底层 Dataset/资源入口逐层检查。
3. 新 Dataset owner 检查的全路径 L1/L2 测试全部通过前，不删除原 owner group 限制或旧 owner 校验。
4. 若历史 Header 缺少 owner/resource_refs，或组已混入其他用户且旧资源无法证明 owner，访问必须失败关闭；不通过调整成员恢复访问。
5. 全路径测试通过后，只允许新建 Workspace Dataset 资源依赖 Header owner + Record Rules；历史直接业务模型 Action/View 仍保持旧 groups_id/隔离设置直至 CC-02。
6. CC-01 不停用、删除、中和、改优先级或重新绑定历史业务模型 View/Action。历史迁移只在 CC-02 的批准契约中执行。
7. CC-02 启动前应确认上述过渡约束仍有效；CC-02 迁移单独备份、识别和转换已确认的 Agent 历史资源。

## 7. 日志等级与事件契约

延续现行要求：凡权限拒绝、业务错误或程序异常导致 Function 执行失败，均使用 Odoo logger ERROR 级别。按事件类型区分等级与 traceback：

| 事件 | 日志级别 | traceback |
|---|---|---|
| Function 执行中的正常权限拒绝（capability/Object/ORM/owner） | ERROR；记录正常拒绝事件及具体判定条件，不把预期拒绝伪装成程序崩溃 | 不调用 logger.exception；保留安全错误类型与触发条件 |
| 非 Function 的正常 UI capability 不足或用户访问无权 | WARNING 或 INFO；只记录必要身份/功能码与拒绝类别 | 无 |
| 资源正常过期/TTL 到期 | INFO；作为生命周期事件，不记作配置故障 | 无 |
| 当前 Run 引用了已过期资源并导致 Function 失败 | ERROR；事件类别为 stale_resource/function_failed，不泄露资源数据 | 除非出现 Python 异常，否则无 |
| capability 映射、组 XML ID、Header/resource_refs 或安全配置不一致 | ERROR；标记 configuration_error 并记录字段/检查条件 | 有实际 Python 异常时保留完整 traceback |
| 未预期程序异常 | ERROR，必须使用 logger.exception 保存原始异常和完整 traceback | 必须有 |

日志至少关联 Thread、Task、Response、Function Call、用户、Function 名称和失败检查层；按现有脱敏机制去掉 API Key、密码、Token 凭据和不必要业务字段。正常权限拒绝与配置异常/程序异常不得共用含糊的 result_unavailable 日志类型。

## 8. 组件范围

| 组件 | CC-01 责任 |
|---|---|
| agent_access.py | 提供唯一 _get_agent_capabilities 集合解析；让 has/check 复用；保留 Object grant 与当前用户 Odoo 权限交集。 |
| agent_runtime.py | Function Exposure 读取能力集；Runtime Dispatch 按每个 Function capability 再检查。 |
| controllers | 对 Agent 入口与实际 Action/资源访问执行当前用户检查，覆盖直接 URL。 |
| knowledge_catalog.py、analytics.py、pricing.py 及其他模块 | 所有 Agent 功能组门禁迁移到统一 capability 接口；保留 Odoo ACL。 |
| business_api_access.py / Dispatcher | API 注册和 Enabled 路径保持独立，不转入 Object/capability 的错误并集逻辑。 |
| view_generator.py | owner-specific group 不作为 owner；Action 加载/资源解析使用 Header 与资源登记。 |
| result_set.py | Dataset Header/Row、资源登记与 cleanup 按 owner/Run/TTL 校验。 |
| Odoo 原生 Action 与 RPC 接入点 | 验证 action load、直接 URL、web/read RPC 与 Dataset model 数据查询实际进入 owner enforcement。不得只测 Agent resolver。 |
| tests | 新增全访问路径 owner 隔离 L1/L2、权限并集和日志类别测试。 |

## 9. 迁移范围

- 不新增数据库权限模型、capability 配置模型、Agent 专用用户组或字段。
- 不新增/删除/更改用户或组成员、不改 implied_ids、不写入新的 ACL/Record Rule。
- 保留唯一模型级 Agent Object grant 和现有 API Access 记录。
- CC-01 不迁移、停用、删除或中和历史直接业务模型 Action/View。
- Header 缺少精确资源登记的旧资源不从名称、当前组成员或模型 ID 推断 owner；拒绝访问并列入 CC-02 盘点。
- Header/资源清理仅按精确登记且无外部引用执行，不触碰非 Agent 资源。
- 历史用户组污染不在 CC-01 修复；不得移除“额外成员”。

## 10. 验收标准

### L1 自动化

- _get_agent_capabilities 返回直接组、隐含组和多个 grant 组对应 capability 的完整并集；返回不可变集合。
- _has_agent_capability 只做集合包含判断；_check_agent_capability 只复用 has 方法；测试可通过调用跟踪证明两者不含独立组解析。
- 变更一个用户的有效组后，下次调用得到最新集合；没有缓存残留。
- Function 定义根据 capabilities 过滤；直接 Dispatch 被撤权的 Function 时重新拒绝。
- 所有 Agent capability 门禁通过统一接口；静态扫描/调用点清单没有遗漏或新增权限扩张。
- Odoo ACL 多组授权仍交给原生检查；Record Rules 不被 capability 并集绕过。
- Object grant 关闭/缺失时拒绝；管理员或功能组授权不绕过。API Enabled 与 Object grant 仍互相独立。
- owner group 存在非 owner 时，新 Workspace owner 判定在替代机制测试通过后仍安全；不会删除成员。
- 日志级别按第 7 节区分；Function 权限拒绝为 ERROR 但无伪造 traceback；程序异常为 logger.exception。

### L2 组件集成

对 owner 与共享 owner-specific group 的非 owner 分别验证：

1. Odoo 原生 Action Load；
2. 直接 /odoo/action-<id> URL；
3. Action 加载及 List View 数据 RPC；
4. Dataset Header/Row 直接 ORM/RPC 访问。

所有非 owner 路径拒绝并无记录数据泄露；owner 路径成功。增加伪造 Header、Action ID、context、domain、过期 TTL、缺失 resource_refs、另一 Run key 及公司范围组合。必须验证拒绝发生在实际 Odoo 原生路径，而非只测 Agent Action Resolver。

其他集成标准：

- 分别穿过 Runtime、Controller、Knowledge、Analytics、Pricing 的服务端入口，验证统一 capability 方法被调用。
- Function 暴露和 Dispatch 在组变化后按当前权限执行。
- 历史直接业务模型 Action/View 的 groups_id 与资源绑定在 CC-01 前后保持一致；过渡保护未解除。
- 正常拒绝、过期、配置异常、程序异常日志字段/等级/脱敏符合第 7 节。
- Business API Enable、Object revoke 和普通业务路径测试维持当前隔离契约。

### 通过条件

- 所有定向 L1/L2 用例通过；失败、修复和重跑记录保留。
- Action Load、URL、RPC、Dataset 四类 owner 隔离测试全部通过。
- 替代机制通过前原 owner group 和历史直接业务视图隔离未移除；通过后历史资源保护仍保留到 CC-02。
- 没有新权限表/组/ACL 引擎，无普通用户权限扩张。
- 不调用真实模型、不做完整浏览器 HVR，不实施 CC-02。

## 11. 依赖和交付

CC-02 依赖 CC-01 的以下已验收接口和证据：

- _get_agent_capabilities 是唯一 capability 集合解析器；has/check 复用关系由测试覆盖。
- Function Exposure、Runtime Dispatch 与其他 Agent 功能门禁统一调用。
- Agent Object Access 保持现行全局 grant AND Odoo 原生权限。
- Header/Run/TTL/resource_refs owner 校验覆盖 Odoo Action 加载、直接 URL、RPC 和 Dataset 访问。
- CC-01 与 CC-02 间的旧直接业务模型 Action/View 过渡隔离仍有效。

交付独立 IHR、ATR、L1/L2 证据和 CC-01 最终验收报告。CC-01 关闭不代表 CC-02 的动态视图或真实业务验收通过。
