# BeeSmart Agent Business API Registration and Authorization Investigation v1.0

**日期：** 2026-12-17  
**源码基线：** wd_agent 18.0.1.0.47，Git HEAD 7fb18e540e5ed47ed1c61116e491512e8b946867  
**配置核查环境：** 本地 Docker Odoo，数据库 odoo18e_llm  
**关联审查：** BeeSmart-Agent-Permission-Mechanism-Audit-Report-v1.0.md

## 1. 调查结论

### 1.1 API 注册、全局 Enabled 与调用者授权是三个不同概念

| 层 | 当前实现 | 是否按用户/Group 分配 |
|---|---|---|
| Trusted registration | 安装的可信 addon 将固定 API 描述符注册进进程内注册表；未注册或 Provider 未安装时不可用 | 否 |
| API Enabled | wd.agent.api.access 以 API Code 保存一个全局 Boolean；默认关闭。Enabled 后该 API 可进入 Agent 工具表 | 否 |
| Caller authorization | Runtime 要求通用 capability agent.use；没有每 API、每用户或每 Group 的调用授权记录/规则 | 否 |
| Business data authorization | 固定 API handler 使用当前用户 ORM 时，Odoo ACL、字段访问和 Record Rules 决定可读/可写数据；如 handler 使用受控 sudo，调用者、操作及数据范围须由 handler 自身负责 | 由 Odoo 原生规则或该具体 API 代码负责 |

**API Enabled 与 API Access Authorization 是否真正独立：**

- 注册可用性与 Enabled 是两个独立前置条件：必须存在受信任注册且 Provider 已安装，并且 API Code 的 Enabled 为真。
- Enabled 同时就是当前唯一的 API 级 Agent 调用开关。当前源码没有第二套按调用者区分的 Business API authorization。因此，“全局 Enabled”和“独立的用户/组级 API Access Authorization”并存的设计并未实现。
- API Enabled 与 Object Access 已分离：Business API 调用不要求其模型上的 Agent Object CRUD grant。这是已批准的授权路径分离，不代表 API 有按用户/Group 授权。
- API Enabled 不替代业务数据授权。当前用户 ORM 的 ACL、字段访问及 Record Rules 仍生效；对受控 sudo 的特定 API，业务授权和数据范围由该 API 负责。

### 1.2 已启用 API 对谁开放

代码中所有当前 Runtime Function 共用 agent.use。工具表只要解析出 agent.use，就把所有已启用且 Provider 已安装的 API 描述符追加到工具表；没有再筛选用户或 Groups。Dispatch 再检查 agent.use，并逐次检查可信注册、API Enabled、adapter 和参数 schema。

因此，**所有具有 agent.use 的 Agent 用户都能看到并尝试调用同一批 Enabled API**。这不代表每次调用都会成功：API handler 的额外检查及当前用户 Odoo 数据权限仍可拒绝操作或过滤结果。

### 1.3 按用户组授权与授权并集

当前不支持按用户组授予不同的 Business API 调用权限，也没有 API grant 的 group union 算法。Business API Access 模型字段仅包含 API Code、Enabled 和从静态描述符计算出的只读元数据；没有 user_id、group_id 或调用者策略字段。

Capability Resolver 对配置的 Odoo Groups 采用并集，决定用户有哪些通用 Agent capabilities。该并集只决定用户是否有 agent.use；它不会把 API Code Enabled 转换为逐 Group grants。因此，多个用户组不会得到不同的 Enabled API 集合。

### 1.4 Function 暴露与 Dispatch

- **暴露：** _tool_definitions() 检查 agent.use，然后无用户条件地遍历 _enabled_descriptors()，追加每个 Enabled API 的 Function。
- **实际 Dispatch：** _execute_tool() 对每次 Function call 重查 agent.use；Business API 名称再交给 _dispatch_function()，后者逐次检查静态注册、API Enabled、adapter 和参数 schema。
- 两处检查对“是否允许使用 Agent”和“API 全局是否已启用”形成一致的门禁；两处都没有每 API 用户组授权检查。
- 一个已启用 API 可见不代表它的业务操作会绕过 Odoo ACL、字段权限或 Record Rules。

## 2. 实际源码证据

### 2.1 静态注册表没有调用者策略字段

文件：BeeSmart Agent/wd_agent/models/business_api_registry.py

模块说明（第 1–5 行）：

    """Small in-process registry for APIs provided by trusted installed addons.

    Database records can enable a registered API, but cannot define its executor,
    schema, caller policy, method, URL, or credentials.
    """

注册接口（第 22–24 行）声明稳定 API Code、适配类型、Provider、参数 schema、副作用和事务边界，以及固定 Model Method/handler/外部范围检查；没有 caller groups/users 或 caller-policy 配置参数：

    def register_business_api(*, api_code, name, description, api_type, provider_module,
                              parameters, effects, transaction_boundary,
                              model=None, method=None, handler=None, external_scope_check=None):

描述符（第 58–72 行）保存固定 Function 名称、API 元数据、Provider、schema、副作用、事务边界、固定 model/method/handler 和可选 external_scope_check；不含 user 或 group 授权字段。

API Code 唯一约束定义在 business_api_access.py 第 50–51 行；注册表拒绝同一 Code 的不一致注册或 Function 名冲突，见 business_api_registry.py 第 73–83 行。

### 2.2 Business API Access 记录只有全局 Enabled

文件：BeeSmart Agent/wd_agent/models/business_api_access.py，模型 WdAgentAPIAccess，第 27–51 行：

    class WdAgentAPIAccess(models.Model):
        _name = "wd.agent.api.access"
        _description = "BeeSmart Agent Business API Access Rights"

        api_code = fields.Selection(
            selection="_selection_registered_api_codes",
            required=True,
            index=True,
            copy=False,
            string="API Code",
        )
        enabled = fields.Boolean(default=False, index=True)
        api_name = fields.Char(compute="_compute_registration_info", string="API Name", readonly=True)
        description = fields.Text(compute="_compute_registration_info", readonly=True)
        api_type = fields.Selection(
            selection=_API_TYPE_LABELS,
            compute="_compute_registration_info",
            string="API Type",
            readonly=True,
        )
        model_name = fields.Char(compute="_compute_registration_info", string="Model", readonly=True)
        method_name = fields.Char(compute="_compute_registration_info", string="Method", readonly=True)

这些持久字段中没有 user_id 或 group_id。_available_registrations() 第 66–73 行只留下 Provider 已安装的静态注册；_enabled_descriptors() 第 118–122 行对所有全局 Enabled Code 返回完整描述符：

    def _enabled_descriptors(self):
        registrations = self._available_registrations()
        enabled_codes = set(self.sudo().search([("enabled", "=", True)]).mapped("api_code"))
        return [registrations[code] for code in sorted(enabled_codes) if code in registrations]

该查询使用 sudo 读取管理员维护的技术配置行；没有按调用者过滤。Runtime 用当前用户的 agent.use gate 控制能否取得工具表。

### 2.3 Function 暴露及实际 Dispatch

文件：BeeSmart Agent/wd_agent/models/agent_runtime.py

工具暴露，WdAgentRuntime._tool_definitions()，第 936–945、1037–1045 行：

    capabilities = self.env["wd.agent.access"]._get_agent_capabilities()
    if "agent.use" not in capabilities:
        return []
    for descriptor in self.env["wd.agent.api.access"]._enabled_descriptors():
        tools.append({
            "type": "function",
            "name": descriptor["function_name"],
            "description": descriptor["description"],
            "parameters": descriptor["parameters"],
            "strict": False,
        })
    return tools

第 942–1032 行构造固定 Runtime 工具集合。这里追加全部 Enabled descriptors，没有按 API Code 做用户/Group 检查。

Dispatch，WdAgentRuntime._execute_tool()，第 1047–1051、1087–1089 行：

    def _execute_tool(self, name, arguments, dataset_ids, uploaded_ids, client, local_results=None, run_key=None):
        self.env["wd.agent.access"]._check_agent_capability("agent.use")

同一方法末尾的 Business API 分支：

        if name.startswith("business_api__"):
            return self.env["wd.agent.api.access"]._dispatch_function(name, arguments)
        raise ValidationError("Unknown Odoo tool.")

进入 _dispatch_function() 后，business_api_access.py 第 195–200、201–225 行再次通过可信 Function registry 查描述符，调用 _check_api_access()，在 Savepoint 内调用固定 Model Method 或 handler。_check_api_access() 第 130–163 行重查注册/Provider、adapter 可用性、全局 Enabled 和参数 schema；没有用户或 Group 授权判断。

### 2.4 Enabled 管理只授予管理员维护权

- BeeSmart Agent/wd_agent/security/ir.model.access.csv 第 31 行：wd.agent.api.access 的完整 CRUD 配给 base.group_system。
- BeeSmart Agent/wd_agent/views/business_api_access_views.xml 第 3–8 行：配置 Action 限定 base.group_system；第 32–40 行的表单编辑 API Code/Enabled，元数据只读；第 47–52 行菜单也限定系统管理员。
- 因而这里的系统组授权是**谁能维护全局 API 开关**，不是**谁能调用某个 API**。

## 3. 本地非生产配置及运行态证据

2026-12-17 对 Docker Odoo 数据库 odoo18e_llm 执行只读 Odoo Shell 查询。查询 API Access 字段、行、Enabled descriptors，以及 UID 7 的 capability 和 _tool_definitions()；没有调用 API handler，没有写入或修改记录。

| 查询项 | 实际结果 |
|---|---|
| wd.agent.api.access 可用字段 | api_code, api_name, api_type, create_date, create_uid, description, display_name, enabled, id, method_name, model_name, write_date, write_uid |
| 当前 API Access 配置行 | ID 109；API Code partner.lookup_address；Enabled = True |
| Provider 筛选后的 Enabled descriptor | partner.lookup_address → Function business_api__partner_lookup_address → Provider wd_agent_api_test |
| UID 7 的 Capability | agent.use, analytics.view_self, budget.submit |
| UID 7 的 Business API 工具表 | 包含 business_api__partner_lookup_address |

该行由本地非生产测试 addon wd_agent_api_test 提供，不代表正式产品注册了此业务 API，也不构成真实 API 调用证据。运行态只证明：在本地当前 Enabled 状态下，一个普通 agent.use 用户会收到该 Function 定义。

## 4. 注册、授权与数据权限责任边界

| 环节 | 负责组件 | 实际校验 | 不负责的事项 |
|---|---|---|---|
| API 身份与执行定义 | 已安装可信 Provider 中的 register_business_api() | API Code、固定类型/Model Method/handler、schema、副作用、事务边界、Provider | 不为用户/组分配调用权 |
| Agent API 专用入口开放 | wd.agent.api.access.enabled | 全局 API Code enable/disable；每次暴露和 Dispatch 会重查 | 不区分调用者，不授予/撤销 Odoo 模型数据权限 |
| Agent 使用入口 | agent.use Capability Resolver | 用户通过有效 Odoo group 取得通用 Agent 使用能力；暴露与 Dispatch 都检查 | 不细分到每个 API Code |
| Business API 调用者与业务操作范围 | 固定具体 API handler | handler 按契约限制调用者、操作、副作用及返回数据；HTTP Stub 可有固定 external_scope_check | 核心 registry/database row 不提供通用用户组策略 |
| 业务数据权限 | 当前用户 ORM；若具体 handler 契约批准 controlled sudo，则由 handler 实施补充调用者授权/范围 | ORM ACL、字段访问、Record Rules、公司与业务约束；handler 特定检查 | API Enabled 不扩大普通 Odoo 用户权限 |
| API 配置管理 | Odoo base.group_system | 可在原生 UI/ORM 管理全局 API Enabled | 不代表运行时调用者身份 |

仓库中的 test-only wd_agent_api_test/models/res_partner.py 第 7–13 行在专用 api_lookup_address() 入口重查 API Enabled；第 15–38 行用当前 self.env 的 ORM 查询 partner 和 country。它是测试 Provider 示例，不是实际生产 API。相应测试：

- test_business_api_access.py 第 128–145 行验证 Enabled API 暴露、关闭后从工具表消失且 Dispatch 拒绝。
- 第 175–183 行验证 Business API 不要求 Agent Object CRUD grant。
- 第 185–198 行验证 handler ORM ACL 拒绝映射为 business_api_record_access_denied。
- 第 200–223 行验证适用 Partner Record Rule 将搜索结果过滤为空，而不是假造拒绝错误。
- 第 225 行起验证 Country 关联读取受 Country Record Rule 影响。

普通 Odoo 路径与 Agent 专用入口的分离，也由 IP-CC-04 TV-BUSINESS-API-ACCESS-01 的 authorization-path-separation-report.md 记录：API Disabled 拒绝对应 Business API dispatch，但不改变普通用户已有业务方法路径。此处引用既有自动化/验收证据，不代表本轮重新运行。

## 5. 对六项问题的直接回答

| 问题 | 源码核查结论 |
|---|---|
| API Enabled 与 API Access Authorization 是否真正独立？ | 注册/Provider 有无与 Enabled 是不同门槛；但没有独立的每用户/每组 API caller authorization。Enabled 是当前唯一 API 级 Agent 开关。它与 Object Access 独立，与业务数据访问权限也分离。 |
| 已启用 API 是否对所有 agent.use 用户开放？ | 是。所有 Enabled descriptor 无用户过滤地加入工具表；任何 agent.use 用户都可获得同一 API Function。handler/当前用户 ORM 仍可拒绝调用或数据。 |
| 是否支持按用户组授权不同 API？ | 否。模型、API UI、静态描述符、曝光和 Dispatch 都没有 API Code → Group 授权配置。具体固定 handler 可有自己的业务检查，但不构成通用配置能力。 |
| 多组 API 授权是否取并集？ | 不适用：不存在逐 Group API grants。通用 capability 自身仍按 _get_agent_capabilities() 并集；只要最终有 agent.use，就可访问全部 Enabled API。 |
| Function 暴露和 Dispatch 是否分别检查？ | 有检查，但不是逐 API 用户授权：暴露检查 agent.use 并读取全部 Enabled descriptors；Dispatch 再检查 agent.use、注册/Provider、Enabled、adapter、schema。 |
| 注册、启用、授权、业务数据权责如何划分？ | 注册绑定可信执行定义；Enabled 全局开放 Agent 专用 API 入口；agent.use 控制 Agent 总入口；具体 API 自身承担 caller/scope/controlled-sudo 责任，ORM/Record Rules 负责当前用户数据访问；管理员组只负责维护 Enabled。 |

## 6. 与已批准基线的关系

2026-12-17 用户批准将 Capability Resolver、Agent Object Access、Odoo 原生权限和 Workspace 资源所有权确立为正式权限架构基线，并明确不重开 CC-01/CC-02、不重构权限机制。

Business API 当前“全局 Enabled + 通用 agent.use + API 自身业务授权/范围”与 2026-12-12 批准的授权路径分离机制一致：Business API 不依赖对应模型 Agent CRUD grant；API 自身负责调用者授权、操作范围和返回数据范围，特别是任何受控 sudo。历史 SRS v1.2 中要求逐 API 声明 Object permission bindings 的部分，已被后续批准的路径分离决定替代；历史契约保留作历史记录，不用它覆盖当前源码和批准变更。

本调查未提出增加 per-user/per-group API grant。当前全局开关的边界是一项已知、符合现有产品基线的能力限制；若业务未来需要不同群体调用不同 API，应另行提交产品决策和 CC，而不是在本次审查中推入运行时改造。

## 7. 后续治理清单（按用户批准）

| 项 | 处置 | 后续边界 |
|---|---|---|
| 权限机制正式基线 | 已确立 | Capability Resolver、Object Access、Odoo 原生 ACL/字段/Record Rules、Workspace owner/run/TTL 是正式基线 |
| CC-01、CC-02 | 保持 CLOSED | 不重开，不重构现有权限机制 |
| AUD-01：区分 Odoo ACL、字段和 Record Rule 拒绝原因 | 纳入后续日志及错误反馈治理 | 保留原生 ORM 权威，不自建 Rule 解析器 |
| AUD-02：受限字段被 fields_get() 隐藏后误报无效字段 | 纳入后续日志及错误反馈治理 | 分类准确，同时避免泄露不可访问字段的敏感元数据 |
| AUD-03：标量字段拒绝上下文缺少字段路径 | 纳入后续日志及错误反馈治理 | 在已有错误上下文中补足字段及源路径，不改权限策略 |
| AUD-04：旧英文 Runtime 注释与当前接线状态不符 | 纳入中文代码注释治理 | 以后按既定代码治理工作修正；本次不改源码 |
| AUD-05：所有 Runtime Function 共用 agent.use | 保持现状 | 当前单一 Agent 使用 capability 符合基线，不单独细分 |
| AUD-06：Dataset 关联投影只支持 Many2one 展开 | 保持现状 | 不扩大 fan-out 投影功能，不新增权限/查询框架 |
| Business API 用户/Group 级差异授权 | 当前不支持，维持全局开关基线 | 不增 API 授权模型；具体 API 的 caller/scope/controlled-sudo 责任在 API 验收中按注册契约审查 |

## 8. 调查范围与未做事项

- 依据当前源码、管理员 API Access 表单/ACL、冻结 SRS/既有授权路径分离证据，以及本地 odoo18e_llm 的只读运行态查询。
- 查询发现测试 Provider wd_agent_api_test 的 partner.lookup_address 在本地数据库启用；没有调用它，也没有修改该行。
- 未连接生产环境；不推断生产 API 注册、Enabled 状态或用户组配置。
- 未调用真实模型、未执行新的 LLM/浏览器验收，未重跑 IP-CC-02 或 IP-CC-04 测试。
- 未修改产品源码、Access 记录、ACL、Record Rules、用户组、Mapping、Skill、Prompt、Runtime 或模型路由。

## 9. 证据索引

| 证据 | 路径和位置 |
|---|---|
| 静态可信 API Registry | BeeSmart Agent/wd_agent/models/business_api_registry.py，第 1–5、22–24、58–83、95–99 行 |
| API Access 模型及 Enabled 检查 | BeeSmart Agent/wd_agent/models/business_api_access.py，第 27–51、66–77、118–163、195–247 行 |
| Function 暴露和 Runtime dispatch | BeeSmart Agent/wd_agent/models/agent_runtime.py，第 936–945、1037–1045、1047–1051、1087–1089 行 |
| 管理员配置 ACL/UI | BeeSmart Agent/wd_agent/security/ir.model.access.csv 第 31 行；BeeSmart Agent/wd_agent/views/business_api_access_views.xml 第 3–8、25–52 行 |
| 当前用户数据访问实例 | BeeSmart Agent/wd_agent_api_test/models/res_partner.py，第 7–38 行 |
| 自动化授权语义用例 | BeeSmart Agent/wd_agent_api_test/tests/test_business_api_access.py，第 128–145、175–223、225 行起 |
| 已验收路径分离证据 | BeeSmart Agent/docs/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-BUSINESS-API-ACCESS-01/authorization-path-separation-report.md |
| 历史注册/授权契约 | BeeSmart Agent/docs/SRS-Agent-Access-Control-v1.2.md；后续路径分离证据用于解释批准的架构变更 |
