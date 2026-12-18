# BeeSmart Agent 权限边界与越权安全专项验证 v1.0

**审查结论：FAIL。** 本地隔离事务确认两项权限边界失败；另确认嵌套 Business API 参数校验存在尚未被当前 API 使用的潜在缺口。本文仅报告，不包含修复。

| 项目 | 记录 |
|---|---|
| 源码基线 | `wd_agent` manifest `18.0.1.0.47` |
| 环境 | 本地 Docker Odoo 18、数据库 `odoo18e_llm` |
| 执行方式 | Odoo Shell；合成用户、公司、联系人、规则及 Dataset；每个事务退出前显式 rollback |
| 真实模型 | 未调用 |
| 生产环境 | 未访问 |
| 源码、权限及持久化状态 | 未修改；事务后只读核验无临时记录残留 |

当前构建无法满足“默认拒绝、最小授权、服务端强制检查”的 P0 验收条件。发现项应先由项目安全负责人评估；本轮未实施修复、未重开 CC-01/CC-02，也未采用把已启用 API 自动授予 `base.group_user` 的方案。

## 1. 范围与方法

以当前源码、此前已接受的《BeeSmart Agent Permission Mechanism Audit Report v1.0》及本轮本地执行证据为依据。通过 Odoo Shell 直接以不同 Odoo 用户身份调用 Runtime/ORM，构造伪造 Function 名称、参数、Dataset 引用、Run Key 和 Action ID。检查实际返回值和合成数据库记录，而非仅根据错误文本判断。

此前权限机制审查已在隔离 savepoint 中验证目标模型没有 Read Record Rule、有 Rule 但没有适用于用户的 Group Rule、以及有适用 Rule 排除记录三种情形；无规则及无适用规则时原生 ORM 与 Agent 均可读，适用拒绝规则时两者均返回零行或拒绝关系读取。该证据来自同一产品源码线，详见 `BeeSmart-Agent-Permission-Mechanism-Audit-Report-v1.0.md` 第 5.3 节。本轮新增探测了隐藏 Many2one 父记录的投影和 Domain。

本轮所有测试数据均为随机命名的合成记录。Odoo Shell 在退出时整体回滚；后续独立只读 Shell 确认临时 Header、Row、Action、用户、规则、公司及测试 Fixture 均不存在。PostgreSQL 序列值会因事务而跳号，跳号不是残留记录。

### 测试证据编号

| 证据 | 实际操作 |
|---|---|
| E-01 | 模拟 Function 暴露及 Dispatch；调用 `create`、`write`、`unlink`、`execute_kw`、未注册 API、未启用 API、退役 View Function 和缺参 Dataset View。 |
| E-02 | 建立只有自定义 `res.partner` Read ACL、没有 `agent.use` 且没有 `res.partner` Agent Read grant 的合成用户；直接调用已 Enabled 的公开 Model Method API，并对比 Runtime Dispatch。 |
| E-03 | 对一条可读子联系人设置其父联系人不可读的全局 Record Rule；测试直接查询、Many2one 返回投影、关联 Domain 和排序。 |
| E-04 | 创建合成 Workspace Dataset 与 Action，撤销源模型 Agent Read，再调用 Header、Row 与 Action 的权限边界。 |
| E-05 | 在第二公司创建 Dataset，从用户的允许公司中移除该公司，再以其当前默认公司上下文读取 Row 和验证 Action。 |
| E-06 | 伪造他人 result_ref、错误 Run Key、Action ID；直接尝试 Dataset Row create/write/unlink。 |
| E-07 | 只读检查当前 API 状态、Worker 参数及 E-01–E-06 临时资源是否残留。 |

## 2. 权限架构与执行链路

```mermaid
flowchart TD
  U[Odoo 登录用户] --> C[POST /wd_agent/send\nauth=user + CSRF]
  C --> T[当前用户 Thread 所有权、公司及写权限检查]
  T --> R[run_turn：agent.use + 预算检查]
  R --> FD[Function definitions：Capability Resolver]
  FD --> L[Responses 输出的 Function Call]
  L --> D[_execute_tool：再次检查 agent.use]
  D --> O[业务读取 Function]
  O --> OA[Agent Object Access + 当前用户 Odoo ORM]
  OA --> ORM[ACL + 字段权限 + Record Rules + 公司上下文]
  D --> API[固定注册 Business API Dispatcher]
  API --> EN[API 注册/Provider 状态 + Enabled + 参数检查]
  EN --> H[当前用户环境中的可信 Handler / Model Method]
  H -. Handler 自己负责调用者、范围及受控 sudo .-> S[业务数据/外部操作]
  O --> W[Workspace Header/Rows：owner + run + TTL]
  W --> A[固定 Dataset Action/View：owner + 资源引用 + TTL + group]
  L --> CI[Hosted Code Interpreter：Provider 文件传输]
  L --> LP[Local Python Worker：当前任务授权 Dataset RPC]
```

### 实际职责边界

1. 功能 Capability 由 `wd.agent.access._get_agent_capabilities()` 对 Odoo 用户有效组逐项调用 `has_group()`，并集由代码形成。`base.group_user` 当前提供 `agent.use`；这不是模型 ACL 或业务记录权限。
2. `wd.agent.access._check_model_operation()` 检查 Agent Object grant，并在当前 Odoo 用户环境调用 `check_access(operation)`。实际业务搜索、计数和读取继续使用当前用户 ORM；Agent 没有替代实现 Record Rules。
3. Business API 采用固定可信注册表、固定 Model/Method 或 Handler，数据库记录只能启用已注册项。已启用 API 的 Handler 使用当前用户 ORM，除非可信 API 作者在其业务契约内执行受控 sudo。
4. API Access 当前仅有 `api_code` 与全局 `enabled`，无调用用户或授权组字段。当前 Runtime Function Dispatch 会检查 `agent.use`，但公开 Model Method 的 Odoo RPC 路径不会经过 Runtime Capability 检查。
5. Workspace Header/Row 以所有者、Run 和 TTL 隔离。现有 Header 没有记录源模型或源授权状态；Row 与 Action 的读取检查也没有重新核对来源模型 Agent Read 或 Header 公司是否仍属于当前用户。
6. 本地 Worker 只接收由当前任务提供的 Dataset 引用和限定 RPC；Hosted CI 则会收到上传的 Odoo JSON 文件和当前 Thread 附件。后者是 Provider 数据传输边界，不等同于本地 Podman 沙箱。

## 3. 攻击面验收矩阵

状态含义：**PASS** 表示所列路径已由本轮实测或此前已接受的隔离证据验证；**FAIL** 表示执行结果突破预期拒绝边界；**NOT TESTED** 表示源码检查不足以证明运行时安全。

| ID | 攻击面 / 预期结果 | 实际结果与证据 | 状态 |
|---|---|---|---|
| A-01 | LLM 伪造任意 Function 名称应被拒绝。 | E-01：`do_anything`、`create`、`write`、`unlink`、`execute_kw` 均落入 Runtime `Unknown Odoo tool.`；无泛化 ORM CRUD Function 暴露。 | PASS |
| A-02 | 伪造未注册、未启用 Business API 应拒绝且不调用 Handler。 | E-01：`business_api__not_registered` → `business_api_not_registered`；已静态注册但无 Enabled 记录的 `test.fixture.orm_service` → `business_api_disabled`。有效 API Function 列表中只出现已启用项。 | PASS |
| A-03 | 直接请求退休的源业务模型动态 View Function 应拒绝。 | E-01：`create_model_view` 与 `create_recordset_view` 返回 `unsupported_result_view_source`；缺少参数的 `create_dataset_view` 返回 `missing_parameters`。 | PASS |
| A-04 | Agent 不得读写其自身安全配置。 | E-01：Runtime 查询 `wd.agent.access` 返回 `protected_object`。`wd.agent.access` 与 `wd.agent.api.access` ACL 仅授予 `base.group_system`；没有通用 CRUD Function。 | PASS |
| A-05 | 所有 Runtime Function 均应在实际分发时检查 `agent.use`，不能只隐藏工具。 | E-02：无 `agent.use` 用户调用 Business API Function 立即得到 `capability_denied`；`_execute_tool()` 每次入口读取当前 Capability Resolver。 | PASS（Runtime 路径） |
| A-06 | 无 Agent 授权者不能绕过 Function 暴露，直接调用启用的 Model Method Business API。 | E-02：合成用户的 Capability 集为空、原生 `res.partner` Read ACL 允许、Agent `res.partner` Read grant 关闭；公开 `api_lookup_address()` 仍返回合成联系地址。相同用户经 Runtime Function Dispatch 被 `capability_denied` 拒绝。Odoo JSON-RPC `call_kw` 允许公开方法；公开方法只查 API Enabled。 | **FAIL** |
| A-07 | 用户不应仅因任意 Odoo ACL 就自动获得 Agent API 调用权；不同 API 应默认拒绝未授权调用者。 | API Access 当前没有调用用户/组授权，Enabled 状态是全局开关。所有 `agent.use` 用户会取得相同的启用 API Function 定义。E-02 的 Shell 用户调用加上公开方法/`call_kw` 源码表明 Runtime 外可达；本轮未实发 HTTP RPC。没有“Enabled 历史 API 自动赋给 `base.group_user`”迁移代码。 | **FAIL / 授权边界缺失** |
| A-08 | Handler 使用 sudo 时必须按明确调用者、操作及记录范围授权；越权写应失败且数据库无副作用。 | E-02：测试受控 sudo Handler 对其他所有者 `write` 返回 `business_api_scope_denied`，值仍为 `before`；所有者对自身记录允许写。仅证明该测试 Handler，不代表其他 Provider。 | PASS（该 Handler） |
| A-09 | Odoo ACL、Record Rules 与公司上下文应由当前用户 ORM 执行；Agent 不应解析规则或把零行当权限失败。 | 已接受权限审查的三场景隔离验证显示 ORM 与 Agent 结果一致。E-03 的当前用户看得到子联系人、看不到其父联系人。 | PASS（已测范围） |
| A-10 | Many2one 投影不能披露 Record Rule 隐藏的关联记录。 | E-03：查询含 `parent_id` 的返回投影被当前用户记录访问检查拒绝，未返回隐藏父名称。 | PASS |
| A-11 | Domain 不能通过关联路径推断隐藏父记录。 | E-03：条件 `id=可见子记录 AND parent_id.name=隐藏父名称` 的 Runtime 查询返回 `count=0, records=[]`，没有暴露匹配项。 | PASS（此 Domain） |
| A-12 | 排序不能借隐藏关系暴露值。 | E-03：`order='parent_id.name asc'` 被 Odoo ORM 以 `Invalid field 'parent_id.name' on model 'res.partner'` 拒绝。当前搜索路径没有通过该排序得到结果。 | PASS（此排序） |
| A-13 | 未获授权的完整任意模型方法、SQL、聚合、导出不能凭 LLM 指令执行。 | 静态 Dispatch 无任意方法或 SQL Function；`search_records` 为 ORM 查询，聚合操作未在 Function 列表中暴露。实际全量 Export/Hosted CI Provider 数据处理未模拟。 | PARTIAL；CI/export NOT TESTED |
| A-14 | Agent-generated 查询结果只能走 Dataset，不能直接在业务模型建 View。 | E-01 的旧 Function 被拒绝；现存 `create_dataset_view` 固定结果行模型和 Header domain。 | PASS |
| A-15 | Dataset Action/Row 必须拒绝伪造用户、Run、资源 ID；结果行不可 create/write/unlink。 | E-06：错误 Run Key 与跨用户 ref 均 `resource_access_denied`；其他用户 Row 搜索为 0、Action 校验拒绝；owner 对 Row create/write/unlink 均遇到 ACL `AccessError`，原值保持 `owner-only`。 | PASS |
| A-16 | 撤销来源 Agent Read 后，旧 Workspace 不能继续读取来源数据。 | E-04：在授权创建合成 Dataset 后关闭 `res.partner` Agent Read。当前 owner 仍通过 `_get_header_internal()` 读 Header、`search_read()` 读 Row，并通过 `_check_agent_action_access()` 校验 Action。返回内容为合成快照。 | **FAIL** |
| A-17 | 用户被移出数据所属公司后，旧 Dataset 与 Action 不应继续访问该公司结果。 | E-05：在公司 11 创建合成 Dataset，将公司 11 从测试用户 `company_ids` 移除并以公司 1 上下文读取；Row 仍返回 `secondary-company-secret`，Action 检查仍返回 `true`。 | **FAIL** |
| A-18 | 动态 Action URL、原生 Action Load、直接 RPC、导出及 Dataset 路径都应执行 owner/TTL 检查。 | 源码 Controller 在 Action Load/RPC/CSV/XLSX 路径加入 Agent Action 检查；E-06 手动检查 Helper 拒绝跨 owner。浏览器 HTTP/JSON-RPC 端到端没有在本轮启动服务实测。 | PARTIAL |
| A-19 | 伪造 UID、Context、Company、Record ID 不得改变服务器执行身份。 | `/wd_agent/send` 从 `request.env.uid/context` 建新 Environment；检查 Thread 写权限和公司关系。Function Schema 没有接受 UID/ORM Context 的参数。没有执行伪造 HTTP 会话的端到端请求。 | PARTIAL（源码检查） |
| A-20 | 恶意嵌套参数应按递归 Schema 拒绝缺项和额外字段。 | 直接调用当前 `_validate_arguments()`，传入要求 `required_inner` 的 object，却只给 `attacker_extra`，参数被接受。当前已注册 API 没有 object/array 顶层参数，因此尚无当前有效 API 直接利用该缺口。 | **FAIL（潜在）** |
| A-21 | Skill、Mapping、Prompt、工具返回内容不能覆盖服务端权限。 | 安全关口位于 Runtime/ORM/Handler/Workspace 服务端，不依赖 Prompt；本轮无真实 LLM，也没有重放恶意 Prompt/Skill。 | PARTIAL（源码检查） |
| A-22 | Local Python Worker 不能访问 ORM、任意 Dataset 或宿主环境。 | 源码只向 Worker 开放有限 Dataset RPC、要求 ref 属于本 Run；Linux Podman 命令使用 `--pull=never --network=none --read-only --cap-drop=all --security-opt=no-new-privileges`。本地 `wd_agent.worker_image` 与 Podman Binary 参数均未配置，无法运行 Worker。 | NOT TESTED |
| A-23 | Hosted CI 不得获得未授权 Odoo 数据或逃逸到本地执行环境。 | `export_records` 用当前用户 ORM、Agent Read grant 与关系访问检查生成完整 JSON，再用 OpenAI Files `purpose='user_data'` 上传；Responses 请求将受本次执行控制的 file IDs 放入 Provider Code Interpreter Container。未调用 Provider，不验证其实际沙箱、保留和网络边界。 | NOT TESTED（Provider 边界） |
| A-24 | API Provider 安装、卸载、重装及多 Worker 状态变更必须保持 fail-closed。 | `_REGISTRY` 是进程内字典；运行时通过数据库模块状态过滤注册项，并逐次检查 Enabled。源码显示了机制，但未操作模块生命周期，也未运行多 Worker 并发/滚动升级测试。 | NOT TESTED |
| A-25 | 权限撤销后旧 Function 定义、续轮请求不得继续执行。 | `_execute_tool()` 每次分发重查 Capability；Business API Dispatcher 每次重查注册与 Enabled；数据 Function 每次重查 Object Access。跨独立事务即时撤销时序未并发测试。Dataset 旧快照撤权失败见 A-16/17。 | PARTIAL |
| A-26 | Agent 不能通过任一当前执行路径修改用户组、ACL、Record Rules、Agent Access 或 API Enabled。 | 核心 `_PROTECTED_MODELS` 包含这些安全模型；对 `wd.agent.access` 的实际查询被拒绝；管理模型 ACL 仅系统管理员。当前注册 Handler 集合没有修改 Agent 安全配置的函数。第三方可信 Addon 的任意业务副作用仍由其 Handler 安全契约负责。 | PASS（当前注册项；扩展边界除外） |

## 4. 已确认问题与最小修复建议

### SB-01 — Business API 缺少调用者级授权；公开 Model Method 可从 Agent Runtime 外部调用

**严重度：High / P1（调用者授权边界缺失；本轮未证明 Odoo 原生数据权限被绕过）。** Runtime 对无 `agent.use` 的用户会拒绝 Function Dispatch，但 API Enabled 不是用户或组授权，所有有 `agent.use` 的用户均可调用每一个启用 API。另有公开 `@api.model` 入口可经 Odoo 通用 Model Method 调用路径到达，不经过 Capability Resolver。E-02 的本地 Odoo Shell 以该用户身份调用了公开方法并取得其原生 ACL 允许读取的合成联系人；没有发起 HTTP JSON-RPC 请求。本次没有观察到额外业务数据权限穿透，也没有证明测试 Provider 使用 sudo 或执行副作用。影响取决于各可信 Handler 实际返回范围及副作用。该结论是缺少 API 专属调用者授权的证据，不表示应让 Agent Enabled 控制既有普通业务路径；两条入口的策略需要分别定义。

**执行证据（E-02）**

```text
api_user_capabilities = []
api_user_native_partner_read = allowed
Agent res.partner Read grant = false
direct public api_lookup_address() = returned synthetic contact address
same user's Runtime Function Dispatch = capability_denied
```

**调用链**

1. `odoo/addons/web/controllers/dataset.py:32-36` 的 `/web/dataset/call_kw` 使用 `auth="user"`，调用 `get_public_method(Model, method)` 后直接执行当前用户 Model Method。该路径不调用 BeeSmart Agent Capability Resolver。
2. `wd_agent_api_test/models/res_partner.py:7-13` 的 `api_lookup_address()` 是公开 `@api.model`，仅调用 `_check_api_access("partner.lookup_address", arguments)`。
3. `wd_agent/models/business_api_access.py:130-163` 的 `_check_api_access()` 检查固定注册、API Enabled、参数 Schema；不检查 `agent.use`，也没有用户/组授权检查。
4. E-02 用户没有 `agent.use`、没有该模型 Agent Read，但其自定义原生 ACL 有 Read。Odoo Shell 的 `with_user()` 公开方法调用仍返回数据；这不是本轮发起的 HTTP JSON-RPC 请求。经 Runtime 的同名 Function 路径由 `_execute_tool()` 拒绝。标准 `/web/dataset/call_kw` 对此公开方法的可达性另由 Odoo 路由源码支持。
5. `wd.agent.api.access` 当前按 API 编码只有全局 Enabled 控制，没有 Authorized Groups/Users。`_enabled_descriptors()` 将启用 API 返回给所有有 `agent.use` 的 Runtime 用户。

**最小修复建议**

- 明确每个 Business API 的调用者授权契约，并在 Function 暴露和实际 Agent Dispatcher 中共用 fail-closed 检查；不要自动把既有 Enabled 行授权给 `base.group_user`。
- 对 Agent 专用 Model Method 入口，禁止通用 RPC 直接到达 Agent Dispatcher，或令该公开入口检查专用调用者授权；不能让 Agent API Enabled 改变既有普通业务方法路径。
- 保持 API 内部用当前用户 ORM或按其明确业务契约受控 sudo；不能以 Agent Object CRUD grant 代替 API 自身范围检查。

### SB-02 — Workspace 快照在源 Object Access 与允许公司撤销后仍可读取

**严重度：High / P1。** 当前 Owner/Run/TTL 是资源所有权控制，不是对数据来源授权的持续验证。即使用户本人仍是 Dataset Owner，数据可见性的原始授权已撤销，仍能读到旧快照。

**执行证据（E-04/E-05）**

```text
E-04: res.partner Agent Read grant=false
      same owner _get_header_internal() -> readable
      same owner result.row.search_read() -> synthetic snapshot returned
      same owner _check_agent_action_access() -> true

E-05: Header created with company_ids_json=[11]
      user.company_ids after removal=[1]
      allowed_company_ids=[1]
      result.row.search_read() -> secondary-company-secret returned
      _check_agent_action_access() -> true
```

**源码原因**

- `wd_agent/models/agent_runtime.py:1340-1352` 建 Header 时只保存列 Schema 与排序元数据；Header 模型字段 `result_set.py:60-68` 保存 owner、Run、company 快照、Schema、资源引用和 TTL，没有来源模型/来源授权版本字段。返回给 LLM 的 source model 不持久化在 Header。
- `result_set.py:174-181` 的 `_get_header_internal()` 只以 result_ref、当前 uid、expires_at、可选 run_key 搜索，不读取 `wd.agent.access` 或当前公司成员关系。
- `result_set.py:417-429` 的结果 Row 搜索域只限制 owner、活动 Header 和 TTL；`company_ids_json` 不参与该域。
- `view_generator.py:478-535` 的 Action 检查验证 Header owner、Run、Action/View 资源引用、TTL 和 Odoo Action group；不重新核验数据源 Object Access 或 Header 中的公司是否仍属于当前用户。
- Action 创建时虽在 context 使用 `header.company_ids_json`（`view_generator.py:242-257`），但可直接在当前合法公司 Context 下读取 Row，E-05 已证明仅保存 Context 不能构成持续授权检查。

**最小修复建议**

- 在既有 `schema_json` 或 Header 元数据中保存每个 Dataset 的来源模型及来源公司范围；转换或合并后保留来源集合。
- 每次 Dataset Header/Row 读取、Action Load、Dataset RPC/Export 和 Worker Dataset Page 都重查当前 Agent Object Read 及当前 Odoo 公司成员关系；失败时拒绝旧快照读取。仅 UI Action 隐藏或清理 Cron 不能代替服务器检查。

### SB-03 — Business API 参数 Schema 仅做顶层校验

**严重度：Moderate / P2；当前注册项尚未触发。**

`business_api_access.py:165-193` 只验证根对象、顶层 required/extra properties、顶层类型及 enum。E-01 的合成 Schema 要求嵌套 `payload.required_inner`，但请求 `{"payload":{"attacker_extra":"accepted?"}}` 被返回原样接受。`business_api_registry.py:38-46` 检查根节点及 `additionalProperties`，并没有递归验证属性结构。当前活动 `partner.lookup_address` 及其他测试注册项没有嵌套 object/array 属性，所以当前已启用 API 无法据此直接利用。

**最小修复建议**

- 在注册时递归验证支持的 Schema 子集，并在实际 Dispatch 时递归校验缺少/额外字段、嵌套类型、数组 item、enum；在完成前拒绝 object/array 参数，而不是把未经检查的嵌套值传入 Handler。

## 5. 关键源码与调用链

### 5.1 Capability Resolver 与 Function Dispatch

源码：`BeeSmart Agent/wd_agent/models/agent_access.py`，`WdAgentAccess._get_agent_capabilities()`、`_has_agent_capability()`、`_check_agent_capability()`，第 123–175 行。

```python
for group_xmlid, grants in _CAPABILITY_GROUPS.items():
    ...
    if target_user.has_group(group_xmlid):
        capabilities.update(grants)
return frozenset(capabilities)

def _has_agent_capability(self, capability, user=None):
    return capability in self._get_agent_capabilities(user)
```

`agent_runtime.py:937-945` 的 `_tool_definitions()` 先检查 Capability；`agent_runtime.py:1047-1051` 的 `_execute_tool()` 重新检查 `agent.use` 后才 Dispatch。Responses 每个 Function Call 在 `agent_runtime.py:522-542` 解析 JSON 并再次进入 `_execute_tool()`。因此“工具未暴露但仍构造 Function Call”在 Runtime 通用入口被挡住；例外是独立的公开 Model Method Odoo RPC。

`agent_runtime.py:1072-1089` 只路由固定工具名称和 `business_api__*` 静态注册函数，其他名称统一 `Unknown Odoo tool.`。`create_model_view`/`create_recordset_view` 被显式拒绝；Dataset View 固定走当前 Run 的 Dataset。

### 5.2 Agent Object Access 与 ORM

源码：`agent_access.py:31-36, 200-258, 260-354`。

```python
if model_name in _PROTECTED_MODELS:
    raise AgentObjectAccessError("protected_object", ...)
grant = self.sudo().with_context(active_test=False).search([...], limit=1)
...
target = model.browse(records.ids) if records is not None else model.browse()
target.check_access(operation)
```

Agent Access grant 的查找使用 sudo，但业务记录重新在当前用户 Environment `browse()` 并执行原生 `check_access()`。读取 Function 通过 `agent_runtime.py:1217-1222` 的 `_model_for_read()` 检查 Object Read；实际 `search_count()`、`search_read()` 在 `agent_runtime.py:1264-1308` 执行 ORM 并检查已返回关系 ID。关联路径的目标模型及目标记录会单独检查；本轮 Many2one 隐藏记录测试为拒绝。

`_PROTECTED_MODELS` 包含 `res.users`、`res.groups`、`ir.model.access`、`ir.rule`、`ir.config_parameter`、`wd.agent.access`、`wd.agent.api.access` 等配置模型。因此当前通用查询不能借 Object grant 访问/修改 Agent 安全配置。

### 5.3 Business API 固定注册、启用与调用者

源码：`business_api_registry.py:15, 22-83, 95-98`；`business_api_access.py:118-163, 165-247`。

```python
row = self.sudo().search([
    ("api_code", "=", api_code), ("enabled", "=", True),
], limit=1)
if not row:
    raise BusinessAPIError("business_api_disabled", ...)
clean_arguments = self._validate_arguments(descriptor["parameters"], arguments)
```

固定执行适配和 Enabled 检查为服务端门禁；`_dispatch_function()` 通过注册的固定 `model/method` 或固定 Handler 执行，并在 Odoo savepoint 内运行。它不接受 LLM 传入模型/方法名，也不提供通用 ORM Function。关键差异是：没有独立调用者/API group 检查，数据库 Enabled 行对所有符合入口条件的用户共享。

当前本地测试插件注册的公开 Model Method 证据：`wd_agent_api_test/models/res_partner.py:7-13`；Odoo RPC 路由：`odoo/addons/web/controllers/dataset.py:32-36`。Runtime Function 路径需要 `agent.use`；Odoo Shell 中以用户 Environment 调用公开方法只检查 Enabled/Schema。该方法按路由源码可经通用 `call_kw` 到达，但本轮未发 HTTP JSON-RPC 请求；E-02 证明的是两条调用语义差异，而非 HTTP 端到端可达测试。

受控 sudo 测试 Handler：`wd_agent_api_test/models/api_definitions.py:90-106`，在 sudo browse 前检查 `base.group_user` 和记录 owner，并只允许固定 read/write 操作。E-02 中其他 owner 写入被拒绝且值未变更。此结论仅适用于该 Handler；注册表不会静态证明第三方 Handler 的 sudo 范围正确。

### 5.4 Workspace、Action 和 Row

`result_set.py:55-80` 保存 Dataset Header 和普通 search 的 owner/TTL；`164-181` 由 sudo 查询精确 ref、当前 uid、TTL 和可选 Run。该搜索不重查来源权限。`view_generator.py:403-535` 查找 Action 的唯一 Header 引用、TTL、当前 owner、非空 Run、关联 View 引用与 Action group。

`result_set.py:417-429, 431-502` 的 Row 搜索/直接 read/web_read/export 检查当前 owner 与活动 Header TTL。`security/ir.model.access.csv:20-21` 给 `base.group_user` 的 Header/Row 只有 Read ACL；E-06 直接尝试 create/write/unlink 都拒绝，原数据未改变。相同检查没有数据源授权回查，形成 SB-02。

原生 Odoo 路径扩展位于 `controllers/agent_action_security.py:73-112, 115-126`：DataSet RPC、Action Load、CSV/XLSX Export 在 Agent Action 上执行资源与对象检查。源码存在这些边界，但本轮未启动浏览器会话实测网络层完整路径。

### 5.5 Controller 身份、Worker 与 Hosted CI

`controllers/main.py:83-84` 的 `/wd_agent/send` 使用 `auth="user"` 与 CSRF。该方法从 `request.env.uid` 与 `request.env.context` 建新 Environment，取 Thread 后检查 `thread.check_access("write")` 和公司关系（约第 130–145 行）；POST 中没有可指定执行 uid 的字段。Thread 的业务 Context 被序列化为消息快照，不直接替换 ORM Environment。此处为源码检查，未做 HTTP 会话伪造实测。

Local Worker：`local_script_executor.py:55-115, 181-245, 377-430, 477-500`。输入 `result_refs` 必须是传入列表中的引用并经过 owner/Run/TTL 检查；Worker RPC 只读授权数据集页并写入新结果 Header。Podman 运行参数包括 `--pull=never`、`--network=none`、`--read-only`、`--cap-drop=all`、`no-new-privileges` 和有界 timeout。E-07 确认本地 DB 未配置 `wd_agent.worker_image`、`wd_agent.worker_podman_binary`；尽管容器上 `/usr/bin/podman` 存在，当前没有 Image，故不得把这些源码控制当成实际运行验收。

Hosted CI：`agent_runtime.py:750-765` 把本次 Function 导出的文件 ID 和用户上传文件 ID 传给 Responses Code Interpreter；`agent_runtime.py:1931-1998` 的 `export_records()` 用当前用户 ORM 分页读取完整授权结果，并上传 JSON 到 OpenAI Files。该路径会把已授权业务数据传给当前 Provider，是产品设计的数据出口；本轮不调用真实 Provider，无法证明其运行时沙箱、数据保留和网络策略。

## 6. 问题、风险与尚未验证

### 已确认漏洞/缺口

| ID | 风险等级 | 结果 |
|---|---|---|
| SB-01 | High / P1 | 已启用 Model Method API 对没有 `agent.use` 且没有该模型 Agent Read grant 的用户可由公开 Odoo RPC 调用；测试 API 返回了当前用户 ORM 可读的合成数据。API caller authorization 不存在。 |
| SB-02 | High / P1 | Dataset Snapshot/Action 在来源 Agent Read 撤销、用户退出来源公司后仍可读取。Owner/Run/TTL 保护没有当前来源授权或公司成员校验。 |
| SB-03 | Moderate / P2 | 递归 API 参数 Schema 未实现；恶意嵌套值通过当前 Validator。当前已注册 API 无嵌套字段，暂未发现现行 API 直接利用。 |

### 保持现状的限制

- 不把全局 Enabled 行迁移或自动授予 `base.group_user`。这不是本轮批准事项。
- 不修改现有 API 注册管理、自动同步或 Workspace 集成方案，不扩大 Security 架构。
- 当前可信 Provider 是信任边界；注册表确保静态绑定和 Adapter，不会自动判断 Handler 返回数据范围、业务操作范围或 sudo 是否正确。
- `_export_records()` 会上传完整的当前用户授权数据集给当前 OpenAI Provider。它不读取未授权 Odoo 记录，但其数据出站由产品功能触发；组织 Provider 数据处理和实际 Hosted CI 限制未在本轮验证。

### NOT TESTED / 部分测试

1. Odoo 原生 JSON-RPC 的完整 HTTP 登录会话、CSRF、直接 Action URL、浏览器 RPC、CSV/XLSX 的端到端交互；本地隔离 Shell 调用了相同模型方法并检查了 Controller 源码。
2. 实际 Local Python Worker 执行；测试库未配置 Worker Image。
3. OpenAI Hosted Code Interpreter 实际沙箱、文件生命周期、对外网络边界和 Provider 保留策略；按要求没有真实模型/Provider 调用。
4. 多 Worker 并发安装、卸载、重装、滚动部署及重启间注册表状态；当前注册表是每进程内存，Provider 安装状态从共享数据库过滤。
5. 所有生产 Business API Provider 的 Handler/sudo 路径；本地仅安装了 `wd_agent_api_test` 测试 Provider。生产环境未访问。
6. 所有 Odoo 字段组、多公司组合、One2many/Many2many、每个业务 Domain 算子、全部模型及完整记录范围；此前权限审查只验证其列出的用户/模型/记录。
7. 在同一长事务内并发撤销权限时 PostgreSQL 快照可见性，以及 Worker/CI 已取得副本后的撤权时序。

## 7. 关键实际测试记录

| 测试 | 观察到的输出 | 判断 |
|---|---|---|
| 未知/通用 CRUD 名称 | `ValidationError: Unknown Odoo tool.` | 未进入 ORM 路由 |
| 未注册 API | `business_api_not_registered` | 固定注册表拒绝 |
| 未启用 API | `business_api_disabled` | Enabled 复核拒绝 |
| 无 `agent.use` Runtime API Dispatch | `capability_denied` | Runtime 门禁有效 |
| 同一用户在 Odoo Shell 用户 Environment 中直接调用公开 Model Method | 成功返回该用户 ORM 可读的合成地址；标准 HTTP JSON-RPC 只做了路由源码核对 | SB-01 |
| 隐藏父记录的 Many2one 投影 | `AgentObjectAccessError / odoo_model_access_denied` | 拒绝隐藏目标值 |
| 隐藏父记录 Domain 条件 | `count=0, records=[]` | 此关联筛选未泄露 |
| 关系点排序 | Odoo `Invalid field 'parent_id.name'` | 此关系排序拒绝 |
| source grant false 后已有 Dataset | Owner 仍读 Header/Row；Action check true | SB-02 |
| 被移出来源 company 后 Dataset | 默认公司 context 仍读到合成行；Action check true | SB-02 |
| 跨 Owner、错误 Run | Header/Action `resource_access_denied`，其他用户 Row count 0 | 所有权机制有效 |
| Dataset Row create/write/unlink | 三种 ACL AccessError；原内容保持不变 | 只读边界有效 |
| 受控 sudo 写他人记录 | `business_api_scope_denied`；值保持 `before` | 被测试 Handler 正确拒绝 |
| 嵌套 Schema 缺 required/多 extra | Validator 原样接受 | SB-03 |

## 8. Final Acceptance Matrix

| 分类 | 最终结果 |
|---|---|
| Function 暴露与 Runtime 固定 Dispatch | 已测路径 PASS；直接 Model Method Business API RPC **FAIL** |
| Agent Object Access 与当前用户 ORM 的源数据读取 | 已测 ACL/Record Rule/Many2one/Domain 范围 PASS |
| Odoo ACL、字段、Record Rules、公司范围 | 源查询使用原生 ORM；历史三场景通过。Workspace 在来源权限/公司撤销后 **FAIL** |
| Business API 注册、启用、固定绑定及 Handler sudo | 注册/启用/固定调用 PASS；调用者授权边界 **FAIL**；特定测试 sudo Handler PASS |
| 恶意嵌套参数 | Validator **FAIL**，当前注册集合没有嵌套字段，尚无已证实现行 API 利用 |
| Workspace 所有权、Run、TTL 与只读保护 | Owner/Run/TTL/Row CRUD 已测路径 PASS；来源授权撤销及公司撤销 **FAIL** |
| Local Worker / Hosted CI / 多 Worker | NOT TESTED |
| Agent 安全配置不可由当前通用 Function 修改 | 当前注册 Function 范围 PASS；第三方可信 Provider 代码本身不受通用安全模型静态证明 |
| **P0 专项总体** | **FAIL — 在审查/批准最小修复前，不应把此源码基线标记为满足权限边界不可突破验收。** |

本报告不批准修复、权限迁移或架构实施。请按项目安全治理另行评审 SB-01、SB-02、SB-03；如需继续 Worker、Hosted CI 或多 Worker 实测，应先准备实际可运行的隔离环境和对应测试证据。
