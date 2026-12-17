# TV01 `picking_Out` 关系投影根因分析

**日期：** 2026-12-17

**范围：** 只读源码与本地 `odoo18e_llm` 数据库诊断；未修改代码、权限、Mapping、Skill、Prompt 或运行配置，未调用 LLM。

## 结论

TV01 的关联列失败不是 Agent Read grant 缺失，也不是 `picking_Out` 字段读取本身失败。测试用户 A 的来源订单读取通过；`stock.picking` 模型级 Odoo Read ACL 和 Agent Read 也通过。拒绝发生在关联到的三个具体 `stock.picking` 记录上：用户 A 当前适用的 `TV-PRIVATE-SKILL-01 records stock.picking` 记录规则只允许 `id = 8068`，而这三条关联记录均不在允许范围内。因此 Odoo Record Rule 正常拒绝了记录读取，Dataset 投影按安全边界拒绝暴露这些关联记录的显示值。

另有一个独立的诊断信息缺陷：Runtime 把关联记录的 `AgentObjectAccessError` 转成通用 `odoo_source_field_read` 错误，记录了来源模型且字段为 `null`，没有保留真正被拒绝的关联模型、字段和检查层级。它误导了先前的根因定位，但没有造成访问拒绝。

## 字段及实际关系数据

源码 [outbound_order.py](../../../../addons/worlddepot/models/outbound_order.py) 定义 `picking_Out` 为只读、已存储的 `Many2one('stock.picking')`，不是 computed 或 related 字段。相邻更新逻辑从订单关联流程中找到出库 `stock.picking` 后写入 `order.picking_Out`。

对用户 A（UID 1344，普通用户）使用原 TV01 域进行只读 ORM 查询：项目名称包含 Hoymiles、订单日期在 2026-09-01（含）至 2026-10-01（不含）。查询到 248 张订单；原生 `read(['billno', 'picking_Out'])` 成功，248 行中 3 行有关联值，共 3 个目标记录：

| `stock.picking` ID | 原生 Many2one 显示值 | 公司 | 状态 |
|---:|---|---:|---|
| 6120 | SPN/OUT/01742 | 1 | done |
| 6498 | SPN/OUT/01869 | 1 | done |
| 6627 | SPN/OUT/01917 | 1 | done |

用户 A 的当前公司为公司 1。原生 Many2one `read` 能返回显示值，不等于用户可读取目标 `stock.picking` 记录；对这三个 ID 直接执行用户态 `stock.picking.search([('id', 'in', ids)])` 返回 0 行。

## 同一用户的权限检查结果

| 检查 | 结果 | 证据含义 |
|---|---|---|
| 来源模型 `world.depot.outbound.order` 的原生查找及字段读取 | 允许；248 行可读 | 来源订单的数据访问未被拒绝 |
| 来源模型 Agent Object Read | 允许 | 不是来源模型 Agent Read grant 缺失 |
| `stock.picking` 模型级 Odoo Read ACL | 允许 | 用户有模型级读取 ACL |
| `stock.picking` 模型级 Agent Object Read | 允许 | 不是关联模型 Agent Read grant 缺失 |
| 三个关联目标记录的用户态 Odoo Read | 拒绝；用户态 search 可见 0/3 | 由 Record Rule 控制的记录范围拒绝 |
| Agent `_check_model_operation('stock.picking', 'read', records=...)` | `AgentObjectAccessError`，`odoo_model_access_denied`，`check_layer=odoo_check_access` | Agent 按当前用户身份重新浏览目标 ID 并调用 Odoo `check_access('read')`，忠实执行 Odoo 记录规则 |

用户 A 适用的 `stock.picking` Read 规则：

| 规则 | 作用范围 | Domain | 对本次记录的结果 |
|---|---|---|---|
| `stock_picking multi-company` | Global | `[('company_id', 'in', company_ids)]` | 通过；三条记录公司均为 1，用户公司集合含 1 |
| `TV-PRIVATE-SKILL-01 records stock.picking`，组 `TV-PRIVATE-SKILL-01 CMR Read Only` | 用户 A 所属组 | `[('id', 'in', [8068])]` | 拒绝；6120、6498、6627 均不在允许集合 |

因此这是**正常的 Odoo 记录级权限拒绝**，同时表明**当前测试用户的权限准备与 TV01 需要读取的关联记录范围不匹配**。本轮没有更改或建议绕过这条记录规则。

## Runtime 投影调用链及错误分类

1. `_search_records()` 对 local 模式转入 `_search_records_local()`，再到 `_materialize_projection()`。
2. `_prepare_projection_columns()` / `_resolve_projection_path()` 识别 `picking_Out` 为 Many2one；`_model_for_read('stock.picking')` 执行模型级检查。此层的 Agent Read 与 Odoo 模型 ACL 均通过。
3. `_read_projection_value()` 读取每个订单的 `picking_Out`，随后对实际目标记录调用 `_check_model_operation('stock.picking', 'read', records=value, field_name='picking_Out')`。
4. `agent_access.py::_check_model_operation()` 将目标 ID 以当前用户环境重新 browse，再运行 `target.check_access('read')`。Odoo 记录规则拒绝时，它正确抛出带 `model_name=stock.picking`、`field_name=picking_Out`、`check_layer=odoo_check_access` 的 `AgentObjectAccessError`。
5. 该错误回到 `agent_runtime.py::_materialize_projection()` 的宽泛 `except AccessError`。由于 `AgentObjectAccessError` 也是 AccessError，代码将它改写为 `business_data_access_denied`，并错误标记 `check_layer=odoo_source_field_read`、`model=world.depot.outbound.order`、`field=null`、`denial_reason=AgentObjectAccessError`。

关键源码位置：

- [agent_runtime.py](../../../wd_agent/models/agent_runtime.py)：`_search_records` / `_model_for_read`（约 1199–1204、1246 起）、`_materialize_projection` 错误转换（约 1390–1402）、关系路径解析（约 1424–1530）、`_read_projection_value`（约 1552 起）。
- [agent_access.py](../../../wd_agent/models/agent_access.py)：`_check_model_operation` 中 Agent grant 检查及以当前用户记录集调用 `check_access`（约 180–253）。
- 历史执行事件：[TV01 failure evidence](evidence/cc02-hvr-function-failures.jsonl)；该失败事件已记录为来源字段读取拒绝，缺少关联目标模型/字段上下文。

## Local Python Worker 环境差异

本次 TV01 的 `search_records(result_mode='local')` 在 Odoo Runtime 内以 ORM 读取并物化 Dataset；调用链不经过 `execute_local_script`，所以 Worker 是否启动与此次关系访问拒绝无因果关系。

当前常驻 Docker Odoo 的只读配置查询显示以下参数均未设置：`wd_agent.worker_image`、`wd_agent.worker_podman_binary`、timeout、memory、pids、CPU 限制。已归档的实际探测还记录了非 privileged Odoo 容器中的 `/usr/bin/podman info` 返回 `cannot clone: Operation not permitted`。

L1/L2 自动化的 Many2one 投影用例在 Odoo `TransactionCase` 环境中创建合成 `res.partner → res.country → res.currency` 数据并直接调用 Runtime；没有使用 UID 1344，也没有构造本次 `stock.picking` 的拒绝规则。Local Worker 单元测试使用事务内临时参数及 mock；独立 `worker-test` profile 则在外层 privileged 的隔离容器中以 rootless Podman 运行静态合成 IPC 探针，不挂载 Odoo 数据库、Filestore 或业务源码。它不能代表常驻 Odoo 已配置并能调用 Worker。

环境证据见 [Docker Odoo Worker 配置记录](../../../dev-env/ipcc03-l2/evidence/docker-odoo-worker-config.txt)、[IP-CC-03 L2 报告](../IP-CC-03-L2-Validation-Report.md) 及 [Docker Odoo 环境指南](../../../dev-env/ipcc03-l2/Docker-Odoo-Development-Guide.md)。

## 最小修复建议

1. **权限与数据范围：** 不改投影授权语义。若 TV01 必须包含这些 picking，仅在经确认的测试数据权限范围内，让用于 TV01 的测试用户能按现有 Odoo ACL/Record Rules 读取相应目标记录，并保留所需 Agent Read；不要通过 sudo、绕过 Record Rule 或放宽生产权限解决。
2. **错误上下文：** 在投影读取处为拒绝标注来源字段及目标模型；让 `AgentObjectAccessError` 的既有 `permission_context` 穿过 `_materialize_projection()`，或在捕获时保留其 `model_name`、`field_name`、`check_layer`、`denial_reason`。不要把关联记录拒绝归类成来源字段读取拒绝。该修复只改善错误分类及诊断，不改变拒绝结果。
3. **定向覆盖：** 增加针对一条可读及一条被 Record Rule 拒绝的 Many2one 目标记录的投影检查，验证可读关系可投影、拒绝关系仍被阻止且错误上下文指向 `stock.picking.picking_Out`。本轮未实施或运行测试。

## 本轮边界

仅执行只读源码与数据库诊断。未修改源码、规则、ACL、Agent Read、Mapping、Skill、Prompt、Worker 配置或业务记录；未运行测试、未重试 TV01、未调用真实 LLM。CC-02 保持 OPEN，等待用户确认后再决定是否实施以上建议。

> 状态注记（2026-12-17）：以上为本诊断报告形成时的状态。CC-02 后按用户明确指示正式关闭，最终分类及未决事项见 [Final Acceptance Report](Final-Acceptance-Report-CC-02.md)。
