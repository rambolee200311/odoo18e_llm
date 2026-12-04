# RCA-003 — 查询条件完整性

**关联缺陷：** DEF-M4-003  
**状态：** 已确认（Agent 条件遗漏；并发现 Retriever 契约存在静默忽略参数风险）

## TV-01 Thread 796

用户要求限定项目、2026 年 10 月、已确认出库订单及指定字段。最早的宽泛调用 `call_tAStWczvxW0qGMn7DYb1lwyg` 查询标准 `stock.picking`，带日期 / 状态 / 出库类型相关条件，但没有项目 Domain；Retriever 成功返回 395 条。后续转向 `sale.order` 和自定义项目字段的尝试结果为 0。首个可确认错误是 Agent 在实际搜索参数中遗漏项目条件，不是 Retriever 把正确 Domain 执行错了。

## 本轮诊断复现 Thread 826

为了定位“搜索项目名称”的行为，Agent 对 `project.project` 连续发送 `query="M4TV-20261117-7F2A Hoymiles Europe"`、不带 Domain 的搜索。结果分别为总数 25 / 返回 20，以及总数 25 / 返回 25。Provider 随后采用 ID 29，最终却在猜测的 `stock.picking` 上查询并得到 0。

## Retriever 契约证据

- 公共 Schema 对所有 operation 暴露同一个可选 `query` 字符串，但没有限定它只用于 `discover`：`office_engine/office_engine_m3/models/llm_tool.py:135-194`。
- 分发器把 `query` 传给 `discover`，却没有传给 `search`：`:264-275`。
- `_retriever_search()` 只以 `domain` 构造 ORM 查询，未对 `query` 加过滤，也未在 `search` 收到 query 时拒绝请求：`:338-382`。

因此在 Thread 826 中 `query` 参数被接受但忽略，成功响应看起来像有效搜索，形成静默未过滤风险。TV-01 的缺项目 Domain 是 Agent 规划遗漏；Thread 826 的未过滤项目搜索同时暴露工具 Schema / dispatch 契约歧义。两者必须分别归因。

## 结论与范围

用户筛选条件可能在 Agent 构造 Domain 时遗漏；目前成功的 ORM 结果显示 Retriever 会按其实际收到的 Domain 查询。另有已确认的工具接口缺口：`search` operation 允许不适用的 `query` 并静默忽略。建议后续 TV 验证 Schema 对 operation 参数的分区和“不支持参数明确报错”策略；本次不改代码或原始 TV 标准。
