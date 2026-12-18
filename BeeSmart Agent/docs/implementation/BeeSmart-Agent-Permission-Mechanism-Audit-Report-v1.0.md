# BeeSmart Agent Permission Mechanism Audit Report v1.0

**审查日期：** 2026-12-17  
**审查对象：** 当前工作区 wd_agent 源码及本地 Docker 数据库 odoo18e_llm  
**源码基线：** 18.0.1.0.47，Git HEAD 7fb18e540e5ed47ed1c61116e491512e8b946867  
**用户：** 本地普通用户 UID 7  
**范围：** CC-01 统一权限解析及资源所有权、CC-02 Local Data Workspace 和 Agent 动态 List View 实现

## 1. 审查结论

1. **Agent 功能权限按用户有效 Odoo Group 并集解析。** _get_agent_capabilities() 是唯一解析入口，使用 Odoo has_group()（包含 implied groups）；_has_agent_capability() 与 _check_agent_capability() 都委托给它。Function 定义暴露与每次 Runtime Dispatch 都检查 agent.use。当前全部 Runtime Function 共用此 capability。
2. **Agent Object Access 与 Odoo 原生权限是交集。** 每个操作先要求 wd.agent.access 中该模型对应操作为 active，再以当前用户环境调用 Odoo check_access(operation)；拿到的记录 ID 会在当前用户环境重新 browse。直接 Runtime 查询使用当前用户 ORM，没有把业务模型查询切换为 sudo。
3. **Record Rule 由 Odoo ORM 执行，Agent 没有自行解析其 domain。** 无适用规则时不构造拒绝；原生 ORM 负责 ACL、字段访问及 Record Rule。零行结果作为 count=0 返回，不会被映射成权限错误。
4. **无规则、无适用规则、有适用拒绝规则三种情形已在本地 savepoint 隔离验证。** 前两种中原生 ORM 与 Agent 都可读；适用规则排除记录时两者都返回零行；显式 check_access 与关联投影也拒绝。临时规则、用户组变化及测试数据均随 savepoint 回滚，随后检查确认没有留下标记。
5. **关联数据权限采用 Agent Object Read 与当前用户 Odoo ORM 的双重检查。** Many2one 投影、关联模型的实际记录、domain 中的关联路径，以及 Odoo 原生 web read/RPC 读出的相关值均受保护。One2many/Many2many 不支持被当作普通投影路径展开；关系读取由当前用户 ORM 执行并核对返回的关联值。
6. **Business API 是独立授权路径。** 检查可信静态注册、API Enabled 和参数 schema，不要求对应模型的 Agent CRUD grant。调用使用当前用户环境；框架没有通用 sudo。若受信任 handler 按明确业务契约使用受控 sudo，调用者授权、操作范围和返回范围由该 API 自身负责。
7. **Workspace 数据集及其 Action/View 有 owner、run、TTL 和精确资源注册检查。** Dataset 行只能读；视图显式绑定固定结果模型、明确 View ID 和结果集 domain。直接业务模型动态 View 已从 Runtime 路径封锁；历史 Agent Action 迁移后保留失效注册状态，阻止回退到源模型默认视图。
8. **Action Load、HTTP RPC、直接 URL/Action 请求路径有 Agent 资源检查。** 普通 Odoo Action 继续由原生行为处理。测试源码覆盖同组内另一个用户访问 Action、URL、RPC 与结果行的拒绝；本轮没有重跑 HTTP 自动化套件。
9. **发现的差异集中在拒绝原因分类与少数诊断上下文，不是已验证数据越权。** 原生 AccessError 在 Object Access 层被统一记为 odoo_check_access / AccessError，日志未稳定区分 ACL、字段组和 Record Rule。受限字段若被 fields_get() 隐去，Runtime 某些路径可能报告 invalid_field_path；标量投影 AccessError 也可能丢失具体字段名。_check_model_operation 的旧 docstring 仍称 Runtime 未接入，与当前调用链不符。

## 2. 方法、环境及限制

### 2.1 源码审查

审查当前工作区 wd_agent 的 Runtime、Capability/Object Access、Business API、Workspace、View、HTTP Controller、ACL/Record Rule 声明及相关测试源。报告中的文件、类、方法和行号均指本报告源码基线；代码变更后应重新定位。

### 2.2 本地只读 ORM 与隔离事务验证

使用 Docker 中 Odoo 18 环境及数据库 odoo18e_llm，以 UID 7 的普通用户通过 Odoo Shell 对比原生 ORM 与 Agent Runtime 内部实现。查询对照直接调用 Runtime 的 _search_records() / projection 方法，不经过 Responses API，也没有真实模型调用。除只读比对外，Record Rule 三场景及关联投影探针在单一 PostgreSQL savepoint 中临时添加测试规则、临时调整测试组并使用测试数据；主动触发哨兵异常以回滚 savepoint。独立检查确认无 audit 标记规则、无 audit 前缀 Dataset、无测试联系人遗留。没有提交测试权限变更。

这不是生产配置证明；结论只适用于源码基线和本地数据库的实际状态。

### 2.3 实际权限状态

| 模型 | Odoo ACL Read | Agent Object Read | 本地活跃 Read Rule | 本用户结果 |
|---|---:|---:|---:|---|
| world.depot.outbound.order | 允许 | 允许 | 3 项配置，其中 2 项适用 | 原生 ORM 与 Agent 可读同一条已验证记录 |
| stock.picking | 允许 | 允许 | 0 | 原生 ORM 与 Agent 可读同一条已验证记录 |
| stock.move | 允许 | 允许 | 0 | 原生 ORM 与 Agent 可读同一条已验证记录 |
| stock.move.line | 允许 | 允许 | 0 | 原生 ORM 与 Agent 可读同一条已验证记录 |
| res.country | 允许 | 允许 | 本地运行态 0 | 用于三种 Record Rule 场景隔离验证 |

空记录集上的 check_access("read") 只验证模型 ACL 层；能否读取具体记录还由实际 ORM 查询和 Record Rule 决定。表中“可读同一条记录”来自同一用户、同一 ID 的原生 ORM 与 Agent Runtime 查询实现对照；本轮没有通过 Responses API 发起真实 Function Calling。

## 3. 当前权限架构与主调用链

    Odoo effective groups ──> _get_agent_capabilities()
                                   ├── Function exposure
                                   ├── Runtime run_turn gate
                                   └── every Function Dispatch gate

    Agent Function
      ├── capability gate: agent.use
      ├── direct data query
      │    ├── Agent Object grant: model × operation
      │    └── current-user ORM: ACL + accessible fields + Record Rules
      ├── related projection/domain
      │    ├── related model Agent Read
      │    └── current-user ORM on related records
      ├── Business API call
      │    └── trusted registration + Enabled + schema + API-owned business checks
      └── result Dataset / List Action
           ├── Header owner + Run + TTL + exact resource references
           ├── Row owner rule + read-only ACL
           └── Action Load / RPC / URL enforcement

1. wd.agent.runtime.run_turn() 检查 agent.use。
2. _tool_definitions() 从同一个 Capability Resolver 得到有效并集，仅在包含 agent.use 时暴露当前工具。
3. _execute_tool() 每次调用都重新检查 agent.use。
4. Data Function 调用 _model_for_read() 和 _check_model_operation()，随后通过当前用户 self.env[model] 搜索。
5. 关联字段、domain 和排序中的关系路径逐段检查目标模型 Agent Read；实际值通过当前用户 ORM 读取或核对。
6. List View 只从 Workspace Dataset 创建；加载 Action 或经 RPC 读取时重新验证资源注册、所有权及 TTL。

## 4. Agent 功能权限

### 4.1 Capability Resolver 实际代码

文件：BeeSmart Agent/wd_agent/models/agent_access.py  
类：WdAgentAccess  
方法：_get_agent_capabilities()，约第 123–161 行。

    @api.model
    def _get_agent_capabilities(self, user=None):
        if user is None:
            user = self.env.user
        if getattr(user, "_name", None) != "res.users" or len(user) != 1 or not user.exists():
            raise AgentCapabilityConfigurationError("invalid_user_record")
        target_user = user.with_user(user)
        capabilities = set()
        for group_xmlid, grants in _CAPABILITY_GROUPS.items():
            group = self.env.ref(group_xmlid, raise_if_not_found=False)
            if not group or group._name != "res.groups" or not grants:
                raise AgentCapabilityConfigurationError("missing_or_invalid_group_capability_mapping")
            if target_user.has_group(group_xmlid):
                capabilities.update(grants)
        return frozenset(capabilities)

    def _has_agent_capability(self, capability, user=None):
        return capability in self._get_agent_capabilities(user)

    def _check_agent_capability(self, capability, user=None):
        if not self._has_agent_capability(capability, user):
            selected_user = user or self.env.user
            _logger.info("WD_AGENT_CAPABILITY_DENIED %s", {
                "capability": capability,
                "user_id": selected_user.id if len(selected_user) == 1 else None,
                "denial_reason": "capability_not_granted",
            })
            raise AgentCapabilityAccessError(capability, selected_user.id if len(selected_user) == 1 else None)
        return True

映射常量位于同文件 _CAPABILITY_GROUPS（约 32–35 行）：内部用户组给 agent.use、analytics.view_self、budget.submit；系统组给 analytics.view_all、knowledge.manage、pricing.manage、budget.manage。解析器对映射组分别调用 Odoo has_group() 并 union grants，不把组解释成互斥角色；返回不可变 frozenset，不缓存解析结果。

实际入口：

- run_turn()：agent_access._check_agent_capability("agent.use")，Runtime 约 255–260 行。
- _tool_definitions()：_get_agent_capabilities()，Runtime 约 936–945 行。
- _execute_tool()：每次 dispatch 再检查 _check_agent_capability("agent.use")，Runtime 约 1047–1051 行。
- 其他管理能力调用 _has_agent_capability() 或 _check_agent_capability()，均委托统一 Resolver。

**结论：** 当前所有 Runtime Function 使用同一 agent.use capability；没有按 Function 单独维护另一份角色判断。工具暴露是可见性控制，Dispatch 是执行门禁。

**文档偏差：** agent_access.py 的 _check_model_operation() docstring（约 181–185 行）称其“not wired into Runtime routes in CC-01”，但 CC-02 Runtime 已调用该方法。

## 5. Agent Object Access 与 Odoo 权限

### 5.1 Agent Object Access 实际代码

文件：BeeSmart Agent/wd_agent/models/agent_access.py  
类：WdAgentAccess  
方法：_check_model_operation()，约 180–258 行。

    grant = self.sudo().with_context(active_test=False).search([
        ("model_id.model", "=", model_name),
    ], limit=1)
    if not grant or not grant.active or not getattr(grant, _OPERATION_FIELDS[operation]):
        reason = "no_agent_grant" if not grant else (
            "agent_grant_inactive" if not grant.active else "operation_not_granted"
        )
        raise AgentObjectAccessError(
            "object_agent_denied",
            f"Agent Object Access denies {operation} on {model_name}.",
            model_name=model_name,
            operation=operation,
            field_name=field_name,
            check_layer="agent_object_access_grant",
            denial_reason=reason,
            permission_condition=(
                f"an active wd.agent.access grant for {model_name} with "
                f"{_OPERATION_FIELDS[operation]}=true is required"
            ),
        )

    model = self.env[model_name]
    if records is None:
        target = model.browse()
    else:
        if getattr(records, "_name", None) != model_name:
            raise ValidationError("Object Access records must match the requested model.")
        target = model.browse(records.ids)
    try:
        target.check_access(operation)
    except AccessError as exc:
        raise AgentObjectAccessError(
            "odoo_model_access_denied",
            f"Current Odoo user access denies {operation} on {model_name}.",
            model_name=model_name,
            operation=operation,
            field_name=field_name,
            check_layer="odoo_check_access",
            denial_reason=type(exc).__name__,
            permission_condition=(
                "the current user's Odoo check_access(operation) call denied the "
                f"{'recordset' if records is not None else 'model'}"
            ),
        ) from exc

Grant 是 Agent 侧按模型和 CRUD 操作维护的总开关。sudo 仅用于读取 wd.agent.access 技术配置。业务目标模型始终来自当前用户 self.env；Recordset 按 ID 在该环境中重新 browse，再调用 Odoo 原生 check_access。管理员身份不能跳过 Agent Object grant。

### 5.2 Odoo 原生检查与 Agent 的关系

本地 Odoo 18 源码位置：

- odoo/models.py：BaseModel.check_access() 约 4407–4422 行；_check_access() 约 4453–4465 行。
- 同文件 check_field_access_rights() 约 3757–3796 行；fields_get() 约 3730–3754 行。
- odoo/addons/base/models/ir_model.py：ir.model.access._get_allowed_models() / check() 约 2085–2120 行。
- odoo/addons/base/models/ir_rule.py：ir.rule._get_rules() / _compute_domain() 约 112–168 行。

原生模型 ACL 对当前用户全部有效组取允许权限并集。字段 groups 限制由原生字段访问检查执行；fields_get() 不返回当前用户不可访问的字段。Record Rule 只选择对当前用户有效组适用的规则：global domains 取 AND，适用的 group domains 取 OR，两组结果再 AND。没有适用规则时 domain 为空，不拒绝访问。实际查询及特定记录检查仍由 ORM 执行。

Agent 没有独立解析 Record Rule domain，也没有要求必须存在显式 Read rule。直接搜索、读取及 Dataset 物化使用当前用户 ORM。Agent Object Access 增加的合理差异是：即使 Odoo 用户本身可读，Agent 仍须有该模型的 Agent Read grant。

### 5.3 Record Rule 三场景实测

测试模型 res.country；每个临时 Rule、组变化和关联探针都运行在 savepoint 内并回滚。

| 场景 | Odoo 原生行为 | Agent 实际行为 | 对照 |
|---|---|---|---|
| 无任何目标 Read Rule | 保留 ACL 和字段检查；Record Rule domain 为空 | 原生 ORM 及 Runtime _search_records 均返回同一可见记录；M2O 投影成功 | 一致 |
| 有规则但没有适用于当前用户的规则 | 非成员组的 group rule 不适用；本场景无 global rule | native count=1；Runtime _search_records count=1；M2O 投影成功 | 一致 |
| 有适用规则排除目标记录 | 搜索受 rule domain 限制为 0；对指定受限记录 check_access 拒绝 | native 与 Runtime _search_records 均 count=0；关联投影拒绝并保留来源上下文 | 一致 |

查询零行不会被当成权限拒绝。以上仅是本地 Odoo 当前代码与隔离验证结论。

### 5.4 权限判断矩阵

| 权限层 | 通过条件 | Agent 检查 | Odoo 原生检查 |
|---|---|---|---|
| 功能 capability | 有效 Odoo Group 联合授予 | _get_agent_capabilities() | has_group() |
| Agent Object CRUD | 模型 grant active 且对应权限位为真 | wd.agent.access | 不负责 |
| 模型 ACL | 任一有效 ACL 允许操作 | 调用当前用户 check_access | ir.model.access |
| 字段访问 | 字段对当前用户可读/可写 | 不重实现；当前用户 fields_get/ORM | field groups 检查 |
| Record Rules | global 全部通过、适用组规则至少匹配一条 | 不解析 | ir.rule 与 ORM domain |
| Business API | API 静态注册、Enabled、参数有效 | API checker | handler 使用当前用户 ORM |

### 5.5 Odoo 原生 ACL、字段和 Record Rule 实际代码

文件：odoo/models.py，类 BaseModel，方法 check_access() 与 _check_access()，约 4407–4465 行：

    def check_access(self, operation: str) -> None:
        if not self.env.su and (result := self._check_access(operation)):
            raise result[1]()

    def _check_access(self, operation: str) -> tuple[Self, Callable] | None:
        Access = self.env["ir.model.access"]
        if not Access.check(self._name, operation, raise_exception=False):
            return self, functools.partial(Access._make_access_error, self._name, operation)
        if any(self._ids):
            Rule = self.env["ir.rule"]
            domain = Rule._compute_domain(self._name, operation)
            if domain and (forbidden := self - self.sudo().filtered_domain(domain)):
                return forbidden, functools.partial(Rule._make_access_error, operation, forbidden)
        return None

显式使用 sudo 的 filtered_domain 在这里仅计算并比较 Odoo 生成的允许范围，拒绝集合仍会导致 AccessError；普通业务 search/read 的访问环境没有因此切换。

文件：odoo/addons/base/models/ir_model.py，模型 ir.model.access，方法 _get_allowed_models() / check()，约 2085–2120 行：_get_allowed_models() 按当前用户的有效 group IDs 选择 active 且操作位为真的 ACL，接受 group_id 为空或 group_id 属于该并集的 ACL；check() 以模型是否在结果集合内返回允许状态。

文件：odoo/addons/base/models/ir_rule.py，模型 ir.rule，方法 _get_rules() / _compute_domain()，约 112–168 行：

    if not rules:
        return expression.AND(global_domains) if global_domains else []
    eval_context = self._eval_context()
    user_groups = self.env.user.groups_id
    group_domains = []
    for rule in rules.sudo():
        dom = safe_eval(rule.domain_force, eval_context) if rule.domain_force else []
        dom = expression.normalize_domain(dom)
        if not rule.groups:
            global_domains.append(dom)
        elif rule.groups & user_groups:
            group_domains.append(dom)
    if not group_domains:
        return expression.AND(global_domains)
    return expression.AND(global_domains + [expression.OR(group_domains)])

global 规则相互 AND；对有效组适用的 group rules 相互 OR；两者合并 AND。无适用规则时是空 domain（或父模型继承所需的 global domain），不是拒绝。

字段访问代码在 odoo/models.py 的 fields_get() / check_field_access_rights()，约 3730–3796 行。fields_get() 仅返回 field.is_accessible(env) 的字段；显式请求受限字段时原生 check_field_access_rights 会记录并抛出拒绝。

## 6. 关联数据与查询路径

### 6.1 源码实现

- Agent grant 及 ORM 对照入口：agent_access.py 的 _check_model_operation()，约 180–258 行。
- 显式投影和筛选路径检查：agent_access.py 的 _check_model_paths() / _check_domain_paths()，约 319–354 行。
- web_read specification 关系校验：同文件 _check_web_read_spec_models() / _check_web_read_relations()，约 357–429 行。
- 搜索及样本结果：agent_runtime.py 的 _search_records()，约 1264–1309 行。先检查根模型、字段关系路径、domain、排序；再通过当前用户模型 search_count/search_read；最后检查实际返回的关联值。
- 完整 Dataset 物化：_materialize_projection()，约 1328–1429 行，使用当前用户 search 分页读取；失败用 savepoint 避免留下半成品。
- 关系路径解析：_resolve_projection_path()，约 1499–1567 行。只支持 Many2one 投影逐段展开；遇到 One2many/Many2many fan-out 时返回 unsupported_relation_fanout。
- 实际值投影：_read_projection_value()，约 1569–1608 行。通过当前用户 ORM 读取 M2O 目标，并以 Agent Object Read 检查目标记录。
- Odoo 原生 RPC 路径：view_generator.py 的 _check_agent_rpc_request() / _check_agent_rpc_result()，约 537–596 行；web_read、web_search_read、web_read_group 在原生调用前后验证根模型和返回关系值。

### 6.2 查询路径结果

| 路径 | Agent 检查 | 实际数据访问者 | 结果 |
|---|---|---|---|
| 单模型直接查询 | 根模型 Agent Read；Odoo check_access 与查询 | 当前 Odoo 用户 | 原生 ORM 与 Agent 对照一致 |
| Many2one 正向投影 | 源模型及每个目标模型 Agent Read；目标 ID 经当前用户 ORM 验证 | 当前 Odoo 用户 | 已对 res.partner.country_id 和出库/库存相关路径验证 |
| One2many / Many2many | relation helper 检查目标模型和返回关联 ID；Dataset 投影路径拒绝 fan-out | 当前用户原生 ORM；目标值再检查 | Dataset 投影不是通用 fan-out，不能据此声称支持完整嵌套集合 |
| 外键反向查询 | domain 路径解析目标模型；查询仍走当前用户 ORM | 当前 Odoo 用户 | stock.move.picking_id、stock.move.line.picking_id / move_id 同 ID 范围对照一致 |
| 多模型 / Dataset | 每个来源查询分别检查模型 grant 和 ORM；转换读取带 owner/run 校验的 Dataset | 当前用户查询；内部 Workspace 技术写入用受限 sudo | 结果行由 owner 和 TTL 保护 |
| 关联字段 domain | _check_domain_paths 逐段检查目标模型 Agent Read；ORM 负责字段、ACL、Record Rule | 当前 Odoo 用户 | stock 关联 domain native/Agent 可见记录数相同 |

### 6.3 实例模型与字段关系

本地模型元数据确认：

| 模型 | 字段 | 类型及目标 | 审查说明 |
|---|---|---|---|
| world.depot.outbound.order | picking_Out | Many2one → stock.picking | 关系字段本身不能替代目标模型 grant/ORM 可见性 |
| stock.picking | outbound_order_id | Many2one → world.depot.outbound.order | 可反向按订单 ID 查询 |
| stock.picking | move_ids / move_line_ids | One2many → stock.move / stock.move.line | 作为结果 fan-out 不属于 Dataset 投影支持的路径 |
| stock.move | picking_id | Many2one → stock.picking | 反向关系 domain 可由当前 ORM 检查 |
| stock.move | move_line_ids | One2many → stock.move.line | fan-out 需专门查询/转换，不能当普通 M2O 投影 |
| stock.move | outbound_order_product_id | Integer，不是 relation | 不能直接当 Many2one 解引用 |
| stock.move.line | picking_id | Many2one → stock.picking | 反向关系查询路径 |
| stock.move.line | move_id | Many2one → stock.move | 反向关系查询路径 |

本轮在本地 UID 7 上对 world.depot.outbound.order、stock.picking、stock.move、stock.move.line 分别进行原生 ORM 与 Agent 的相同记录 ID 查询，并比较关联读取；已验证记录的返回范围相同。其余数据库、用户和所有潜在业务域未穷尽验证。

## 7. Business API 独立授权

文件：BeeSmart Agent/wd_agent/models/business_api_registry.py 与 business_api_access.py。

- Registry 是静态可信注册表；数据库配置只可启用/禁用已注册项，不能登记任意执行器、ORM 方法、URL 或调用策略。
- _check_api_access()（business_api_access.py 约 130–163 行）验证注册项、安装 Provider、Enabled 和参数 schema。
- _dispatch_function()（约 195–247 行）在 savepoint 中用当前用户 env 调固定 handler。模型方法入口同样从 self.env 取得；核心没有通用 sudo 开关。
- Business API 不要求相应模型 Agent Object CRUD grant，因这是独立功能授权路径。业务读取权限仍由当前 ORM ACL、字段访问及 Record Rules 决定，除非固定 API 实现依据明确契约使用受控 sudo。
- 使用受控 sudo 的 API 必须自行授权调用者、限定操作和返回数据范围。测试 Provider 的示例明确检查用户组及记录所有者后才 sudo；它是测试代码，不是默认生产 API 授权器。

此处的 sudo 与 Runtime 读写业务数据不同。审查到的核心 sudo 用于 Agent 技术配置、模型目录、Provider 参数、Workspace 内部行/Action/View/组和静态 API 配置等，不在直接业务 search/read 链路上使用。

## 8. Workspace 资源与动态视图

### 8.1 Dataset 所有权、Run、TTL

文件：BeeSmart Agent/wd_agent/models/result_set.py。

- Header 字段定义约 54–71 行：result_ref、owner_id、run_key、company、schema、row_count、resource_refs_json、创建/过期时间。
- Header 普通搜索域约 74–80 行限制 owner 和未过期。
- _check_direct_header_access() 约 82–119 行检查所有者及 TTL。
- _create_internal() 约 133–161 行只允许内部构建，绑定当前用户和默认 TTL。
- _get_header_internal() 约 163–221 行校验非空 result_ref、owner、TTL、可选 run_key。
- Row 搜索域约 411–429 行将 owner 和有效 Header 作为约束；直接读取检查约 431–490 行。
- security/ir.model.access.csv 约 20–21 行授予结果行只读 ACL；security/wd_agent_rules.xml 约 105–109 行声明 Owner Rule。

在内部 Workspace 处理时存在 sudo，用于创建受控技术记录和访问已验证资源。调用端仍在 Header/Row 方法内校验 owner、run、TTL 和资源注册；这与用 sudo 读取业务源模型不同。

### 8.2 Dataset List View

文件：BeeSmart Agent/wd_agent/models/view_generator.py。

- _migrate_legacy_direct_actions() 约 43–158 行：过期身份可确认的旧源模型 Action，禁用排他的注册 View，保留 Action/注册 tombstone；不清除 Action 的模型、View 或 domain 使其落回源模型默认视图。身份无法确认的对象不执行破坏性迁移，但 Agent 前缀 Action 因无 Header 精确注册会 fail closed。
- create_result_view() 约 160–255 行：验证 Header；固定模型为 wd.agent.result.row；List arch 设 create=false、edit=false、delete=false；priority=9999；Action 显式绑定 view_id/search_view_id，固定结果集 domain，并把 View/Action ID 登记进 Header。
- _resolve_agent_action() 约 289–400 行和 _check_agent_action_access() 约 402–535 行：校验 Action 模型、Header owner、TTL、run_key、精确注册引用、View 绑定及 group visibility。
- _owner_group() 约 599–613 行创建每用户 UI 组。组只用于 Odoo 原生 Action 可见性，不当作资源所有权证明；Header.owner_id 才是 owner 检查依据。已有组若缺 owner 成员会拒绝，不会擅自改组。
- agent_runtime.py 的 _execute_tool() 约 1052–1057 行拒绝直接源模型的 create_model_view 和 create_recordset_view，要求先物化完整 Dataset 再调用 create_dataset_view。

### 8.3 Action Load、URL、RPC 和 Dataset 访问

文件：BeeSmart Agent/wd_agent/controllers/agent_action_security.py。

- _check_action_ids() 约 19–27 行对每个 Action 调 _check_agent_action_access()。
- AgentAwareAction.load() 约 100–112 行在 Odoo sudo Action Load 前检查，加载后再次检查，防止失效历史 Action 在原生默认视图解析过程中暴露源模型列表。
- AgentAwareDataSet.call_kw() 约 73–97 行在 Action read/search 的输入/输出、Agent 来源 RPC 的请求/结果阶段调用检查。
- Action 相关 CSV/XLSX 导出在 57–70、115–126 行执行 Agent 源数据及关系字段检查。
- Agent Dataset Row RPC 不套用源模型 Agent Object 检查，因为它受专用只读 ACL、Owner Record Rule 和 Row owner/TTL 方法约束；源业务模型请求在前后两侧都检查。
- 直接 URL 不依赖左侧菜单隐藏。Action ID 经 load 和 RPC 请求都会解析到精确 Header，并验证当前用户 owner；错误用户拿不到该资源。

相关自动化测试源码（本轮检查源码，未重新运行 HTTP 自动化套件）：

- test_security_integration.py 约 387–522 行：专属组被加入第二用户后，Action owner 仍以 Header owner 判断；覆盖 Action Load、直接 URL、RPC 和 Row。
- test_security_integration.py 约 280–322 行：历史源模型 Action 的保护和原生回退阻断。
- test_cc02_migration.py 约 38–92 行：历史 Action 迁移身份及幂等行为。

## 9. Business 查询错误、权限上下文和日志

### 9.1 拒绝分类

| 实际情形 | 当前错误/层 | 说明 |
|---|---|---|
| 无 Agent capability | AgentCapabilityAccessError / agent_capability | 条件明确为 capability_not_granted |
| 缺 Agent 模型操作 grant | AgentObjectAccessError / agent_object_access_grant | 区分 no_agent_grant、inactive、operation_not_granted |
| Odoo check_access 拒绝 | AgentObjectAccessError / odoo_check_access | 保留原始 AccessError 为 cause，但 denial_reason 仅是 AccessError 类名 |
| 关联模型/字段读拒绝 | AgentObjectAccessError 或包装 SafeToolExecutionError | M2O 分支保留源模型、源字段、目标模型和拒绝层 |
| 查询结果为零 | 正常成功，count=0 | 不转换成 AccessError |
| Dataset owner 不匹配 | AgentInternalAccessError / resource_owner_denied | WARNING；通用外部提示 |
| Dataset TTL 过期 | AgentInternalAccessError / stale_resource | INFO；标记 resource_expired |
| Header/Action 注册异常 | AgentInternalAccessError / configuration_error | ERROR |
| 非预期 Python 异常 | 原始异常 | Runtime logger.exception，保存 traceback |

### 9.2 关联错误上下文

agent_runtime.py 的 _read_projection_value()（约 1569–1608 行）捕获 AgentObjectAccessError 时补入 source model、source field、target model，并保持原拒绝层。实际三场景关联拒绝日志上下文为：

    check_layer: odoo_check_access
    model: res.country
    field: country_id
    source_model: res.partner
    source_field: country_id.name
    target_model: res.country

### 9.3 仍存在的诊断差异

1. _check_model_operation() 捕获所有 Odoo AccessError 时统一填 denial_reason=AccessError 和 check_layer=odoo_check_access。上层可依靠 cause traceback 继续诊断，但预期权限拒绝路径的日志不写 traceback，所以运维日志本身无法稳定区分 ACL、Record Rule 或某些字段访问错误。
2. _search_records() 对 search_count/search_read 的 AccessError 设置通用 check_layer=odoo_model_search_and_read；field 字段写入请求字段列表（最多 30 项），并不总是失败字段。
3. _materialize_projection() 中标量字段读取失败可能以 field=None 和 odoo_source_field_read 返回；精确字段诊断不如 M2O 路径。
4. Odoo fields_get() 会隐藏字段组不可访问的字段。Runtime 若只见字段缺失，部分路径报 invalid_field_path，可能将“字段存在但当前用户不可访问”表现成“字段路径无效”。这是 fail closed，但原因分类不准确。
5. capability 缺失在显式 checker 中记 INFO；当作为 Function 执行失败时 Runtime 另记 ERROR。任务入口 capability 拒绝发生在 Function 前，不会生成 Function failure 记录。

### 9.4 日志脱敏

文件 runtime_logging.py：

- secret key、token、联系方式及敏感业务值脱敏规则约 10–16、60–76、100–179 行。
- Function 失败 ERROR 级别日志约 204–228 行。包含 Run/Task/Thread/Message/Response/Function Call/User/Function 标识及受限参数摘要。
- 已识别权限拒绝以 ERROR 记录，不产生完整 traceback；非预期程序异常调用 logger.exception。
- Dataset owner 拒绝 WARNING，TTL 过期 INFO，资源注册/配置错误 ERROR。

日志机制复用了 Odoo logger，无新增日志模型。参数以名称、字段、domain shape 和数量等诊断信息为主，避免正文和凭证泄露。

## 10. 设计与实现差异、问题和最小建议

| ID | 观察 | 影响 | 最小建议 |
|---|---|---|---|
| AUD-01 | Odoo AccessError 在 Agent Object 检查处折叠成通用 denial_reason=AccessError | 日志无法仅凭该事件辨明 ACL、Record Rule 或字段拒绝 | 在既有异常上下文中保存可审计的阶段标识；不要自行重写规则解析器。必要时分阶段调用/封装原生 API，保留原异常链 |
| AUD-02 | fields_get 隐藏字段后，部分 Runtime 分支报告 invalid_field_path | 用户/管理员误以为字段名无效，而不是权限拒绝 | 只对确实存在但被 Odoo field access 隐藏的字段采用权限拒绝分类；避免额外泄露不可读字段的敏感描述 |
| AUD-03 | 标量投影 AccessError 上下文可能没有具体字段名 | 故障定位需从整个 projection 再调查 | 在捕获点附加正在读取的标量字段名及 source path，沿用已有 SafeToolExecutionError |
| AUD-04 | _check_model_operation() docstring 声称 Runtime 未接线 | 源码说明与 CC-02 当前架构相反 | 更新注释，无运行时行为变化 |
| AUD-05 | 全部当前 Runtime Function 的 capability 都是 agent.use | 无差异：符合当前单一 Agent 使用功能边界；不是漏做 per-Function mapping | 暂不改变；新增不同功能权限时才通过统一 Resolver 映射与 checker 显式声明 |
| AUD-06 | Dataset 的 M2O projection 支持有限；O2M/M2M fan-out 明确拒绝 | 不支持把集合关系直接摊为一个字段路径 | 当前为接口能力限制，不是权限绕过；按现有 Function 契约提示使用单独查询及 Dataset 合并 |

本轮未发现“无 Record Rule 即拒绝”“无适用 Group Rule 即拒绝”“必须显式 Read Rule 才可读”“零条查询结果视为权限拒绝”或通过直接业务 sudo 绕过 Odoo 规则的实现。

## 附录 A. 关键授权代码补充

以下均为当前源码中的实际代码摘录，行号以文首 Git 基线为准。

### Runtime 工具暴露与 Dispatch

文件：BeeSmart Agent/wd_agent/models/agent_runtime.py，WdAgentRuntime._tool_definitions()，约 936–945 行：

    def _tool_definitions(self, *, include_ci):
        capabilities = self.env["wd.agent.access"]._get_agent_capabilities()
        if "agent.use" not in capabilities:
            return []
        tools = [
            {
                "type": "function", "name": "discover_models",
                "description": "Find readable Odoo models using a business-language search phrase.",
                "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"], "additionalProperties": False},
                "strict": True,
            },
        ]

此后代码继续追加其他固定 Function 定义；此段展示完整授权门控及第一个实际 Function。

同文件 WdAgentRuntime._execute_tool()，约 1047–1057 行：

    def _execute_tool(self, name, arguments, dataset_ids, uploaded_ids, client, local_results=None, run_key=None):
        # Exposure is advisory; every Function Dispatch performs its own live check.
        self.env["wd.agent.access"]._check_agent_capability("agent.use")
        local_results = local_results if local_results is not None else {}
        if name in {"create_model_view", "create_recordset_view"}:
            raise SafeToolExecutionError(
                "unsupported_result_view_source",
                "Agent-generated query List Views require a complete Local Data Workspace Dataset. Create one with search_records(result_mode='local', columns=...), then use create_dataset_view.",
                {"function": name, "required_function": "create_dataset_view"},
            )

### Business API 检查及调用

文件：BeeSmart Agent/wd_agent/models/business_api_access.py，WdAgentBusinessAPIAccess._check_api_access()，约 129–163 行：

    row = self.sudo().search([("api_code", "=", api_code), ("enabled", "=", True)], limit=1)
    if not row:
        raise BusinessAPIError(
            "business_api_disabled",
            "This Business API is disabled or has no enabled access record.",
            {"api_code": api_code},
            {
                "check_layer": "business_api_enabled_registry",
                "model": descriptor.get("model"),
                "field": None,
                "operation": "invoke",
                "denial_reason": "no_enabled_access_record_for_registered_api",
                "condition": "wd.agent.api.access must contain this api_code with enabled=true",
            },
        )
    clean_arguments = self._validate_arguments(descriptor["parameters"], arguments)
    return descriptor, clean_arguments

固定 Model Method、ORM Service 或 HTTP Stub 的类型与 handler 来自静态注册表；数据库行只控制 enabled。调用摘录，_dispatch_function()，约 195–247 行：

    descriptor, clean_arguments = self._check_api_access(descriptor["api_code"], arguments)
    try:
        with self.env.cr.savepoint():
            api_type = descriptor["api_type"]
            if api_type == "model_method":
                result = getattr(self.env[descriptor["model"]], descriptor["method"])(**clean_arguments)
            elif api_type in {"orm_service", "http_stub"}:
                if api_type == "http_stub" and not descriptor["external_scope_check"](self.env, clean_arguments):
                    raise BusinessAPIError(
                        "business_api_external_scope_denied",
                        "The fixed external operation is not authorized.",
                        {"api_code": descriptor["api_code"]},
                        {
                            "check_layer": "business_api_external_scope_check",
                            "model": descriptor.get("model"),
                            "field": None,
                            "operation": "invoke",
                            "denial_reason": "registered_external_scope_check_returned_false",
                            "condition": "the trusted API's fixed external_scope_check returned false",
                        },
                    )
                result = descriptor["handler"](self.env, clean_arguments)
            else:
                raise BusinessAPIError("business_api_invalid_adapter", "The registered Business API adapter is invalid.")
            json.dumps(result, ensure_ascii=False)
            return result

上面仅省略周边 adapter 分支和错误处理，没有省略权限执行环境：传入的是当前 self.env，而不是 sudo env。API access row 的 sudo 是配置读取。

### Dataset Header 的 owner、Run 和 TTL

文件：BeeSmart Agent/wd_agent/models/result_set.py，WdAgentResultSet._get_header_internal()，约 163–221 行：

    domain = [
        ("result_ref", "=", result_ref),
        ("owner_id", "=", self.env.uid),
        ("expires_at", ">", fields.Datetime.now()),
    ]
    if run_key is not None:
        domain.append(("run_key", "=", run_key))
    header = self.sudo().search(domain, limit=1)

查无 Header 后还会区分当前 owner/run 的已过期资源与不匹配引用，分别给出 resource_expired 或 owner-scope denial。Row 的搜索域，WdAgentResultRow._search()，约 423–429 行：

    if not self.env.su:
        domain = expression.AND([domain or [], [
            ("owner_id", "=", self.env.uid),
            ("result_set_id", "in", self._active_header_ids_for_user() or [0]),
        ]])
    return super()._search(domain, offset=offset, limit=limit, order=order)

### Dataset View 显式绑定

文件：BeeSmart Agent/wd_agent/models/view_generator.py，WdAgentViewGenerator.create_result_view()，约 208–250 行：

    owner_id = self.env.uid
    title = name.strip()[:120]
    list_arch = build_result_list_arch(columns, native_order, displayed_keys=selected_keys)
    search_arch = build_result_search_arch(columns)
    resources = self.env["ir.ui.view"].with_user(owner_id).sudo()
    actions = self.env["ir.actions.act_window"].with_user(owner_id).sudo()
    row_model_name = "wd.agent.result.row"
    with self.env.cr.savepoint():
        owner_group = self._owner_group(owner_id)
        list_view = resources.create({
            "name": f"{_VIEW_PREFIX} {owner_id} {title}",
            "model": row_model_name,
            "type": "list",
            "mode": "primary",
            "arch_db": list_arch,
            "priority": 9999,
            "groups_id": [(6, 0, [owner_group.id])],
        })
        search_view = resources.create({
            "name": f"{_VIEW_PREFIX} {owner_id} {title} Search",
            "model": row_model_name,
            "type": "search",
            "mode": "primary",
            "arch_db": search_arch,
            "priority": 9999,
            "groups_id": [(6, 0, [owner_group.id])],
        })
        action = actions.create({
            "name": f"{_ACTION_PREFIX} {owner_id} {title}",
            "res_model": row_model_name,
            "view_mode": "list",
            "view_id": list_view.id,
            "search_view_id": search_view.id,
            "domain": repr([("result_set_id", "=", header.id)]),
            "context": repr({
                "allowed_company_ids": header.company_ids_json or [],
                _ACTION_CONTEXT_HEADER_KEY: header.id,
            }),
            "target": "current",
            "mobile_view_mode": "list",
            "limit": _DEFAULT_LIMIT,
            "groups_id": [(6, 0, [owner_group.id])],
        })

List arch 的 create/edit/delete=false 由 view_generator_utils.py 的 build_result_list_arch() 生成。Action 上下文记录 Header ID；Action ID 与 View ID 也写入 Header resource_refs_json。

### Action Load 与 RPC

文件：BeeSmart Agent/wd_agent/controllers/agent_action_security.py，AgentAwareAction.load()，约 100–112 行：

    def load(self, action_id, context=None):
        _check_action_ids(action_id)
        result = super().load(action_id, context=context)
        if isinstance(result, dict) and result.get("type") == "ir.actions.act_window":
            _check_action_ids(result.get("id"))
        return result

同文件 AgentAwareDataSet.call_kw()，约 73–97 行：

    if model in _ACTION_MODELS and method in {"read", "web_read"} and positional:
        _check_action_ids(positional[0])
    context = call_kwargs.get("context") if isinstance(call_kwargs.get("context"), dict) else {}
    action = _resolve_agent_action(model, context)
    if action and method in _AGENT_READ_METHODS and not action["is_dataset"]:
        request.env["wd.agent.view.generator"]._check_agent_rpc_request(
            model, method, args, call_kwargs,
        )
    result = super().call_kw(model, method, args, kwargs, path=path)
    if model in _ACTION_MODELS and method in {"search", "search_read", "web_search_read", "web_read"}:
        _check_action_ids(_action_ids_from_result(result))
    if action and method in _AGENT_READ_METHODS:
        request.env["wd.agent.view.generator"]._check_agent_rpc_result(
            model, method, args, call_kwargs, result,
        )

RPC 输入以当前 request.env 解析 Agent Action；命中 Agent 源模型 Action 后先检查请求，执行原生 call_kw，再检查结果。普通 Action 保持 Odoo 原生行为。直接 URL 通过 Odoo Action Load 到达同一 _check_action_ids()，不是仅靠界面隐藏。

AgentAwareDataSet.call_kw() 的关键片段是：RPC 输入以当前 request.env 解析 Agent Action；命中 Agent 源模型 Action 后先检查请求，执行原生 call_kw，再检查结果。这使相关模型的访问仍由原生 ORM 完成，Agent 检查围绕原生路径执行。

### Function 异常上下文和日志

文件：BeeSmart Agent/wd_agent/models/agent_runtime.py，WdAgentRuntime.run_turn() 的 Function catch，约 560–608 行：

    except Exception as exc:
        tool_status = "failed"
        output = {"error": self._tool_error(exc, tool_name=name)}
        permission_check = self._function_permission_diagnostics(exc, name, arguments)
        failure_event = {
            "event": "function_call_failed",
            "run_id": run_id,
            "thread_id": thread_id,
            "response_id": response_id,
            "function_call_id": call_id,
            "user_id": self.env.uid,
            "function_name": name,
            "permission_check": permission_check,
        }
        expected_failure = (
            isinstance(exc, (AccessError, ValidationError, UserError))
            or bool(getattr(exc, "error_type", None))
            or isinstance(getattr(exc, "permission_context", None), dict)
        )
        log_function_failure(_logger, exc, failure_event, include_traceback=not expected_failure)

文件 runtime_logging.py，log_function_failure()，约 204–228 行：所有 Function failure 写 ERROR；意外异常用 logger.exception，预期权限/验证错误用 logger.error，内容经过 sanitize_for_log。Runtime 的 _function_permission_diagnostics() 位于约 2521–2577 行。

logger 分流的实际代码：

    if include_traceback:
        safe_exc = _safe_exception_for_traceback(exc)
        logger.exception(
            "WD_AGENT_FUNCTION_FAILED %s",
            rendered,
            exc_info=(type(safe_exc), safe_exc, exc.__traceback__),
        )
    else:
        logger.error("WD_AGENT_FUNCTION_FAILED %s", rendered)
    flush_logger_handlers(logger)

## 11. 未验证事项与边界

- 未连接生产环境；报告不代表生产 ACL、Record Rules、Agent Object grant、Group membership 或数据状态。
- 未穷举所有 Odoo 模型、所有字段组、所有用户组组合、公司规则及规则优先/组合边界。
- 未重新执行全套 L1/L2、浏览器 HTTP 或真实业务任务；复用测试源码作为静态证据，并实际执行本报告所述本地 ORM/隔离事务探针。
- 未运行真实 LLM。
- 本地 stock 记录样本和规则状态仅代表 odoo18e_llm 当时状态；业务记录范围可能变化。
- 受控 sudo 的每一个具体扩展 API 实现都需单独审查其调用者权限、写操作范围和返回数据范围；本报告只确认核心框架没有通用 sudo，也检查了仓库中的测试 Provider 示例。
- Odoo 上游实现基于本机 checkout；其他 Odoo 18 commit 或发行补丁可能不同。

## 12. 关键源码索引

| 内容 | 文件与方法 |
|---|---|
| Capability 映射及 Resolver | wd_agent/models/agent_access.py，_CAPABILITY_GROUPS、WdAgentAccess._get_agent_capabilities / _has_agent_capability / _check_agent_capability |
| Object Access + Odoo ORM | wd_agent/models/agent_access.py，_check_model_operation、_check_relation_values、_check_model_paths、_check_domain_paths |
| Function exposure / dispatch | wd_agent/models/agent_runtime.py，run_turn、_tool_definitions、_execute_tool |
| 查询、完整物化、projection | wd_agent/models/agent_runtime.py，_model_for_read、_search_records、_materialize_projection、_resolve_projection_path、_read_projection_value |
| Business API | wd_agent/models/business_api_access.py，_check_api_access、_dispatch_function；business_api_registry.py 静态注册 |
| Dataset Owner/Run/TTL | wd_agent/models/result_set.py，Header 检查和 Row 检查方法 |
| Dataset View/Action | wd_agent/models/view_generator.py，迁移、create_result_view、_resolve_agent_action、_check_agent_action_access、_owner_group |
| HTTP Action/RPC/Export | wd_agent/controllers/agent_action_security.py，AgentAwareDataSet、AgentAwareAction、CSV/XLSX export |
| ACL / owner rule | wd_agent/security/ir.model.access.csv、wd_agent/security/wd_agent_rules.xml |
| Error classification and logging | wd_agent/models/view_generator_utils.py、runtime_logging.py、agent_runtime.py |
| Related access test sources | wd_agent/tests/test_agent_capabilities.py、test_agent_access.py、test_result_projection.py、test_security_integration.py、test_cc02_migration.py |

## 13. 总体判断

**本次核查的功能授权、Agent Object Access 与 Odoo 原生 ORM 权限组合，以及 Dataset 所有权边界在已测试路径中符合预期。** 核心调用链没有把 Odoo Record Rule 换成 Agent 自行解析，也没有以空规则集或零结果拒绝合法访问。最值得后续评估的是拒绝原因分类与字段上下文完整度；这些是诊断质量问题，不能据此推断已发生权限绕过。

本报告只记录源码审查及本地只读/回滚式验证结果。本轮没有修改产品源码、ACL、Record Rules、Agent Object Access、组、Mapping、Skill、Prompt 或模型路由；没有访问生产环境或调用真实 LLM。

