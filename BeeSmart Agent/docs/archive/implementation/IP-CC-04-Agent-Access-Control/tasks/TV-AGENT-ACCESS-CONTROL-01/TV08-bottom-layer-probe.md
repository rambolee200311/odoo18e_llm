# TV-AGENT-ACCESS-CONTROL-01 — TV08 底层 Function 拒绝探针

**结果：PASS（本地单进程、`world.depot.inbound.order`、底层 Runtime Function 范围）**  
**用户：** 测试用户 A，UID 1344  
**数据库：** 本地 Docker 非生产 `odoo18e_llm`  
**产品版本：** `wd_agent 18.0.1.0.33`

## 前置状态

- `wd.agent.access` 中不存在 `world.depot.inbound.order` 的 Read grant；本轮测试夹具已恢复，相关临时 grant 已删除。
- 对同一用户通过当前 Odoo ORM `search_count([])` 检查入库订单模型访问，Read 成功，返回计数 1675；只记录数量，不输出业务记录。
- 该探针没有通过 sudo 代替用户权限检查。

## 直接调用

在 Odoo Shell 中以 UID 1344 构造 `wd.agent.runtime.with_user(user)`，直接调用：

```python
runtime._search_records({
    "model": "world.depot.inbound.order",
    "domain": [],
    "fields": [],
    "limit": 1,
    "offset": 0,
    "result_mode": "sample",
})
```

结果：

```text
AgentObjectAccessError
error_type=object_agent_denied
Agent Object Access denies read on world.depot.inbound.order.
```

`_search_records` 在其 `_model_for_read` 路径先执行 Agent/Object 与当前用户权限交集检查；Agent grant 缺失时抛出拒绝异常，没有执行订单搜索，也没有向调用者返回业务行。

## 边界

该结果证明对指定模型和底层 Runtime 方法的直接调用不能绕过 Agent Read 授权。它不是 LLM 自主决定的证据，不是浏览器 UI 结果，也不证明其他模型、其他入口或跨 worker 行为。其余范围按 CC-04 TV01–TV08 与 L4 验收矩阵继续执行。
