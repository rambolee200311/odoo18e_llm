# IHR — CC-01 统一权限解析与资源所有权重构

| 项目 | 记录 |
|---|---|
| 基线 | CC-01 v0.2 Frozen |
| 实施日期 | 2026-12-16 |
| 结果 | 按批准范围完成 |
| 环境 | 本地 Docker Odoo；数据库 `odoo18e_llm`；测试用 Odoo 18 / Python 3.11 环境 |
| 禁止项确认 | 未改 Odoo 核心；未执行 CC-02；未调用真实 LLM；未操作生产环境 |

## 实施内容

### 1. 统一 Agent 功能权限

在 `wd.agent.access` 增加 `_get_agent_capabilities(user=None)`，按静态 Odoo 组 XML ID 映射汇总不可变 capability 集合。解析使用 Odoo `res.users.has_group()`，因此遵循直接及隐含组的原生有效成员语义；结果不跨调用缓存。当前映射保留既有权限来源：内部用户组提供 `agent.use`、个人 Analytics 查看及预算提交能力；系统管理员组提供全局 Analytics、Knowledge、Pricing 和预算管理能力。

`_has_agent_capability()` 仅基于 resolver 返回集合判断，`_check_agent_capability()` 仅复用前者。Runtime 的 Function 暴露使用 capability 集合筛选工具；Dispatch 对每次调用重新进行 capability 检查。Runtime、Knowledge Catalog、Analytics、Pricing 与 Budget 门禁统一调用此接口。Odoo 模型 ACL、Record Rules、Agent Object Access 和 Business API 授权没有合并进 capability 集合。

### 2. 分离功能资格、业务访问和资源所有权

Agent 结果资源的所有权以 Header 的 `owner_id`、`run_key`、TTL 与 `resource_refs_json` 的精确 Action/View 登记关系为依据。owner-specific Odoo 组仍用于既有 Action 可见性；组成员不再充当资源所有权证明。遇到 owner 缺失、Run 缺失、引用不一致、伪造 locator 或非 owner 访问时失败关闭；过期资源使用 `stale_resource` 分类。

通过 `agent_action_security.py` 在 Odoo 原生 Action Load 与 Dataset/RPC 边界校验 Agent Action；Result Set/Row 的直接 ORM/RPC 访问仍受 owner 和有效期保护。组成员没有被删除或改写；未迁移历史业务模型 Action/View。历史资源继续保留现有 `groups_id` 隔离，待 CC-02 单独处理。

### 3. 错误分类与日志

正常 capability/owner 拒绝、资源过期、配置不一致和程序异常分开记录。预期拒绝和过期不伪造 traceback；配置异常记录检查层及判断条件；Python 异常走 `logger.exception` 并保留 traceback。Function 结果映射保留 `resource_access_denied`、`stale_resource` 与 `configuration_error`，避免将这些情况折叠为不明确的 `result_unavailable`。

## 主要改动组件

- `wd_agent/models/agent_access.py`：capability resolver 及委托方法。
- `wd_agent/models/agent_runtime.py`：Function 暴露、Dispatch 门禁及安全错误分类。
- `wd_agent/models/{analytics,budget,knowledge_catalog,pricing}.py`：功能权限门禁统一化。
- `wd_agent/models/{view_generator,result_set,local_script_executor,view_generator_utils,runtime_logging}.py`：资源 owner、生命周期、失败分类与脱敏日志。
- `wd_agent/controllers/agent_action_security.py`：作用于 Agent 资源的 Odoo 原生 Action/RPC 检查。
- `wd_agent/tests/`：capability 并集、Function 门禁、Action Load/URL/RPC/Dataset 所有权和日志类别测试。

## 数据与迁移影响

未新增权限模型、Odoo 组、ACL 或权限管理 UI；未改用户、组成员或 implied groups；未执行数据库权限数据迁移。运行测试使用 Odoo 事务测试夹具。未触碰历史直接业务 Action/View 的绑定、组或菜单。

## 当前接口供 CC-02 使用

1. `_get_agent_capabilities(user=None) -> frozenset[str]` 是唯一功能权限解析入口。
2. Agent Object Access 仍是全局模型 grant 与当前用户 Odoo 权限的交集。
3. Workspace 资源所有权以 Header / Run / TTL / 精确资源登记为准，Action、RPC、Dataset 访问路径均有 owner 检查。
4. 历史直接业务模型 Action/View 的隔离仍有效；不得由 CC-02 以外的本次变更提前迁移。

### Runtime Function capability 核对

源码核对确认当前 Runtime 的全部内置 Function、已启用 Business API Function 与 Hosted Code Interpreter 工具均要求同一 `agent.use` capability：`_tool_definitions()` 在构造工具列表时先检查此能力，所有 Responses Function Call 再进入统一 `_execute_tool()` 进行实时检查。Create Skill 任务也检查 `agent.use`。Business API Function 在此之外仍执行可信注册、Enabled 和 API 自身授权；它没有独立的 Runtime capability。

源码与测试文件详见 [ATR](ATR-CC-01.md) 和 [证据索引](README.md)。
