# BeeSmart Agent 权限解析与动态 List View 重构实施计划

| 属性 | 内容 |
|---|---|
| 状态 | Draft v0.1 |
| 依据 | 《BeeSmart Agent 权限解析与动态 List View 修复方案 v0.1 Draft》 |
| CC 划分 | CC-01 统一权限解析与资源所有权；CC-02 Local Data Workspace 与动态 List View |
| 实施边界 | 文档获批后按两个独立 CC 实施；本计划本身不授权代码或数据库变更 |

## 1. 目标与设计约束

完成两项相互依赖的改造：

- 把 Agent 功能权限判断集中到现有服务端权限入口，按用户全部有效 Odoo 组（含隐含组）的功能授权并集判断；不手工实现 Odoo ACL/Record Rules。
- 把 Agent 自定义查询结果统一转换为 Local Data Workspace Dataset，并只在临时结果模型上生成 List View，消除业务模型动态视图对原有 Action/菜单的影响。

必须保持以下安全边界：

1. Agent 功能权限、Agent Object Access、Odoo 原生数据访问、Business API Access、临时资源所有权分别判断。
2. Agent Object Access 继续使用每模型唯一全局授权记录，并与当前用户 Odoo ACL/Record Rules 取交集。
3. Business API 继续使用可信注册、API Enabled、固定执行绑定及 API 自身授权契约。
4. Dataset 所有权由 Header、Run、TTL 和资源登记引用确定；组成员仅作为 Odoo 界面的粗粒度可见性限制。
5. 查询结果不能在源业务模型创建 Agent 动态 Primary View。
6. 不修改四份核心架构治理文件，不变更普通 Odoo 用户现有权限，不新增权限模型或通用 Action 执行器。

## 2. 两个 CC 与依赖

| CC | 目标 | 主要交付 | 验收 |
|---|---|---|---|
| CC-01 — Unified Authorization Resolution & Resource Ownership | 集中 Agent 功能权限解析；分离用户组成员与结果资源 owner。 | 功能权限检查接口、owner 校验/清理调整、历史组与资源只读盘点、定向测试和组件集成报告。 | L1 自动化与 L2 组件集成；不做真实模型任务或完整浏览器 HVR。 |
| CC-02 — Workspace Dataset & Dynamic List View | 查询列表强制通过 Dataset 和临时结果模型，隔离原有业务视图体系。 | Runtime Function/dispatch/prompt 调整、历史 Agent 视图迁移、完整调用链路与 UI 验收。 | L1/L2 + 完整业务链路、真实 Agent 任务及浏览器 UI 验收。 |

依赖关系：

CC-01 接口实现与 L1/L2 通过 → CC-01 关闭 → CC-02 开始 → CC-02 L1/L2 → 真实 Agent 任务与浏览器 HVR → CC-02 关闭

CC-02 不复制或重新实现 CC-01 的权限判断。若 CC-01 未通过，不进入 CC-02 的功能合并或 HVR。

## 3. 共用授权接口及接口契约

### 3.1 Agent 功能权限

在现有 Agent Access/Security 代码中提供无持久化状态、无跨请求缓存的统一入口：

- _has_agent_capability(capability_code, user=None)
- _check_agent_capability(capability_code, user=None)

功能码映射到现有 Odoo 组 XML ID。一个功能可由一个或多个组授予；任一有效组授权即允许。通过 Odoo 原生 user.has_group 解析直接成员和隐含组。未知功能码、失效组引用和无效用户失败关闭。首期只迁移当前已有功能门禁，不新增 Odoo 权限组，不扩大授权范围。

功能权限接口只判断 Agent 功能资格，不代替模型 ACL、Record Rules、Agent Object Access、API Enabled 或资源 owner 检查。

### 3.2 Agent Object Access

保持现有 _check_model_operation(model, operation, records=None, field_name=None) 契约：

1. 查找该模型唯一 Agent Object Access 全局 grant，并检查操作开关。
2. 在真实当前用户环境执行 Odoo 模型/记录访问检查。
3. 实际业务查询由当前用户 ORM 执行。
4. 任一层拒绝均不执行查询。

Odoo ACL 的组授权并集由 Odoo 原生 API 计算。Agent 不读取 ACL 行手工合并。Record Rules 保持 Odoo 对全局规则和组规则的原生组合语义。

### 3.3 结果资源所有权

内部 owner 检查使用现有 Result Header 字段：

- owner_id 与当前用户一致；
- Run key 有效且属于当前任务；
- TTL 未过期；
- 请求的 Action/View model 与 ID 精确出现在 Header.resource_refs_json；
- Dataset 行仍受现有 owner Record Rules 保护。

owner-specific group 只作为 UI 过滤，不再要求其 users 集合严格等于 owner。任何拒绝不得通过移除成员、放宽 Record Rules 或跳过 owner 检查来解决。

## 4. CC-01 实施计划

### 4.1 范围

包括：

- 盘点 wd_agent 中 Agent 功能权限判断、Odoo ACL 检查、Object Access、Business API Access、Private Skill/Thread/Usage 所有权与动态资源组检查位置。
- 集中现有 Agent 功能门禁；统一服务端拒绝类别和调用位置。
- 移除将专属组成员唯一性当作资源 owner 的检查。
- 将 Result Header owner、Run、TTL、精确资源引用用于 Action/View 所有权与清理。
- 保留组作为粗粒度 UI 过滤的现有用途；不创建或删除用户，不移除任何组成员。
- 编写自动化测试及组件集成测试。

### 4.2 涉及组件

- wd_agent/models/agent_access.py：统一功能权限入口；保留 _check_model_operation。
- wd_agent/models/agent_runtime.py：Function 暴露、dispatch 与当前用户资格检查统一调用。
- wd_agent/models/business_api_access.py：保持独立授权路径，不接入 Object grant 并集。
- wd_agent/models/knowledge_catalog.py、analytics.py、pricing.py 及其他已有组判断：迁移现有功能门禁至共同入口；原有 ACL 仍保留。
- wd_agent/models/view_generator.py：owner-specific group 不再充当 owner 事实。
- wd_agent/models/result_set.py：基于 Header/资源登记检查 ownership 与 cleanup。
- 对应 ACL、Record Rules、已有日志异常映射和测试夹具。

### 4.3 CC-01 迁移范围

- 不新增数据库权限模型或字段。
- 保留历史用户组及成员关系，不删除或重写组，不变更组隐含关系。
- Header 缺少精确 resource_refs 的历史 Action/View 不从名称或组成员推断 owner；列为未确认历史资源。
- 保留现有唯一模型级 Object grant 和 Business API 授权记录。
- CC-01 不迁移业务模型上的历史动态视图；该工作属于 CC-02。

### 4.4 CC-01 验收

执行定向自动化和组件集成：

- 功能授权经直接组、隐含组、多个授权组获得并集；未授权与未知 capability 被拒绝。
- 模型 ACL 组权限交由 Odoo 原生检查；Record Rules 的全局/组语义无变化。
- Object grant 与 Odoo ACL/Record Rules 仍为 AND；任一层拒绝均无读取。
- API Enabled、API 自有授权和普通 Odoo 业务调用不受统一功能解析改写影响。
- 非 owner 加入显示组后 owner 资源创建和 owner 访问正常；非 owner 仍不能解析 Action 或读取 Dataset 行。
- 清理逻辑不删除用户、不移除成员、不删除被其他资源引用的组。
- 错误类别保留功能拒绝、Object 拒绝、Odoo 拒绝、API 拒绝、owner 拒绝之间的区分。
- 功能检查在服务端最终执行路径生效，不仅隐藏 UI 控件。
- 不引入新权限表/组/ACL 引擎，无未授权权限扩张。

CC-01 不做真实 LLM 任务、完整浏览器验收或历史业务视图迁移。

## 5. CC-02 实施计划

### 5.1 前置条件

- CC-01 已关闭，功能权限和 owner 检查接口及测试证据可复用。
- 本 CC 的 SRS/TDD 增补已冻结。
- 确认本地非生产 Odoo、目标用户权限、模型配置及测试数据；不得将测试扩展到生产环境。

### 5.2 范围

- 所有 Agent 自定义查询 List View 先产生持久 Local Data Workspace Dataset。
- create_dataset_view 是唯一面向 Agent 的查询结果视图 Function。
- 移除 create_model_view、create_recordset_view 的模型视图创建入口，并在服务端拒绝遗留 Function 名称。
- 调整 Function Schema、Runtime 路由及系统提示词；安全约束以 Dispatcher 为准。
- 结果 View 与 Action 固定使用 wd.agent.result.row；Action 显式绑定 list/search View ID 和受校验 Header。
- 原业务模型 Action/View/菜单不被修改。用户要求进入已有业务界面时只复用可信的现有 Action，不构造新的业务 View/Action。
- 修正错误分类，避免确定的权限拒绝被映射成一般 result_unavailable。
- 对已有 Agent 动态业务模型 View/Action 做精确识别、备份和可逆迁移。

### 5.3 涉及组件与执行链路

- agent_runtime.py：Function definitions、_execute_tool、_create_view_from_tool、_search_records_local、Dataset materialization 和 _INSTRUCTIONS。
- view_generator.py：只为 Dataset 结果生成 List/Search View；显式绑定 Action View IDs；隔离默认视图选择。
- result_set.py：CC-01 owner/Run/TTL/资源登记校验的消费者；不复制 ownership 实现。
- ir_ui_view.py：确保 Agent View 不进入隐式默认选择；保持较大的 priority 作为纵深隔离。
- Runtime UI/Controller：展示 Action 链接，浏览器真实打开并测试。
- 对应自动化、集成和真实执行报告。

目标链路：

search_records(result_mode=local, columns=...) → Local Data Workspace Dataset → create_dataset_view(result_ref=...) → wd.agent.result.row → Action(view_id, search_view_id 显式绑定)

源业务查询仍需 Object grant 与当前用户 Odoo 权限；Dataset 生成后不得由 View 回到源业务模型重新查询。

### 5.4 CC-02 历史资源迁移

1. 升级前只读盘点 Header.resource_refs、Action、View、源模型、priority、active 状态与其他 Action 引用。
2. 仅对精确登记且可证明为 Agent 生成的直接业务模型 View/Action 生成可恢复快照；不按模型或名称模糊删除。
3. 保留 Workspace result.row 视图及有效资源；只修正显式绑定或 priority 等必要 Agent 属性。
4. 精确识别的旧业务模型 Primary View 从隐式默认选择中排除并停用；其专属 Agent Action 中和旧结果域/视图绑定，使旧查询结果不再继续作为业务模型列表交付。保留 Action/View 记录与升级前备份。
5. 对来源不明、被普通业务 Action 引用或无法安全中和的资源不自动修改，列入迁移报告并保留原状。
6. 不触碰业务 View、菜单、业务权限和用户组成员。

迁移验证若发现 Odoo 不支持预定停用/中和操作，停止该条资源迁移并保留记录；不得通过删除不相关业务配置完成。

### 5.5 CC-02 验收

- L1/L2 自动化及组件集成验证 Function 约束、Dataset 归属、Action/View 绑定和默认视图隔离。
- 执行完整的真实 Agent 业务链路：业务查询、Dataset 物化、结果列表生成和实际打开。
- 使用真实浏览器验证列表字段/行、搜索、排序、分页、用户/Run 隔离和下载/链接行为（仅适用已有功能）。
- 在同一模型存在原生业务视图及多个 Agent 结果视图时，业务菜单仍展示其原有视图；每个 Agent Action 打开自己的显式绑定视图。
- 通过已有业务菜单/可信页面上下文验证复用现有 Action；不创建业务模型 View/Action。
- 验证 create_model_view/create_recordset_view 不再出现在模型工具列表，且被直接提交时服务端拒绝、无资源副作用。
- 历史迁移仅触及已确认 Agent 资源，升级前备份/快照可供恢复。
- 每次真实 Agent 任务形成独立报告，记录 Responses、Function Calls、模型路由、Token、耗时、返回资源与错误；保留原始失败。
- 安全验收确认非 owner 不能通过 UI、Action RPC 或结果模型读取 Dataset。
- 将 CC-01 run-03 中尚未解决的 11 项非 CC-01 测试失败/错误纳入 CC-02 最终集成回归，逐项重跑或记录前置条件与当前分类；详见 CC-02 §6.4，历史结果保持原样。

CC-02 真实模型任务和浏览器验收均在本地非生产环境执行；模型策略不变，不因一次失败切换模型或新增执行门禁。

## 6. 发布门与交付物

### CC-01 关闭门

- 定向 L1/L2 全通过；如有未通过项，保存原始日志并修复后重跑受影响用例。
- 接口契约、来源代码、测试和迁移清单一致。
- 不存在权限路径回退或组成员数据改写。
- 提交独立 IHR、ATR、CC-01 Final Acceptance Report。

### CC-02 关闭门

- CC-01 处于 CLOSED。
- Dataset 强制路由、视图隔离和历史迁移通过 L1/L2。
- 完成真实 Agent 任务与真实浏览器 UI 验收；Security、Technical Delivery、Business Acceptance 分开报告。
- 每个真实任务的调用链路分析归档；失败和未验证内容如实保留。
- 提交独立 IHR、ATR、HVR 及 Final Acceptance Report。

## 7. 明确排除

- 新权限模型、角色管理平台、ACL/Record Rule 复制实现或全局 ORM 拦截器。
- Agent Object Access 改为按用户/组授权，或改变当前每模型唯一全局 grant。
- Business API 授权路径、API 实现、模型策略、Mapping、Skill、Prompt 业务知识或普通 Odoo 权限变更。
- 新 View Engine、新 Local Data Workspace 模型、新 Action 执行平台、查询 DSL、结果正确性门禁。
- 生产数据/组成员迁移，生产环境 HVR，或与本 CC 无关的全量测试修复。
