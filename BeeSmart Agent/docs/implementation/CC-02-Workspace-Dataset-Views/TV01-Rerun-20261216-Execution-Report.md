# TV01 — 用户请求重跑执行报告（2026-12-16）

## 执行信息

- 环境：本地非生产 Docker Odoo，`odoo18e_llm` / `127.0.0.1:8070`。
- 模块：`wd_agent 18.0.1.0.45`。
- 用户：`tv-private-skill-a`，UID 1344，普通用户，非 `base.group_system`。
- Knowledge Mode：Auto；实际路由模型：`gpt-6-luna`。
- Thread / Message / Run：41501 / 1729 / `3ed6c3528de7436cb82b33252734ab5b`。
- Manifest SHA256：`79082f859402300620f614e3118af76ccef7020020792b657e9f4556687c5342`。
- 任务状态：Run completed；真实输出部分交付。此次结果独立于旧 Thread 41498 / Action 1489，旧记录保留。

任务原文：

> 请列出项目名称包含 Hoymiles、订单日期为 2026 年 9 月的出库订单，生成可打开的列表视图，包含订单号、订单日期、Reference、关联出库单号和出库日期。

## 交付核验

- 创建 Dataset Action **1491**、List View **4051**、Search View **4052**，目标模型固定为 `wd.agent.result.row`，普通测试用户在浏览器打开 `/odoo/action-1491`。
- Dataset Header **1248** 属于 UID 1344，`row_count=248`；只读 ORM 核验结果表实际有 248 行。Action domain 精确绑定该 Header。
- 实际显示列：订单号（`billno`）、订单日期（`date`）、Reference（`reference`）、出库日期（订单字段 `o_date`）。**关联出库单号未交付**；`o_date` 不是关联 Picking 的实际完成日期。
- 另一项对 `stock.picking` 的完整本地查询形成 Header 1250，但实际物化为 0 行，未能补充关联列。列表页面未显示新增、编辑或删除入口。
- 真实 UI 截图：[Thread 回答](evidence/cc02-tv01-rerun-20261216-thread.png)、[Action 1491 列表](evidence/cc02-tv01-rerun-20261216-action-1491.png)。

**TV01 重跑仍为部分交付。** 用户 A 的普通 Odoo 直接字段读取预检通过，但这次 Runtime 的关系投影函数两次在 `odoo_source_field_read` 层报 `business_data_access_denied`，异常类型 `AgentObjectAccessError`，模型 `world.depot.outbound.order`；单独投影 `picking_Out` 也被拒绝。拒绝事件未具体给出字段名。未修改 Odoo ACL、Agent Read 授权、源码或 Mapping；本次不再重试。

## Responses 与内部费用

Responses 均为 completed，返回模型均为 `gpt-6-luna`，Usage 与本地价格快照完整。费用是本地逐 Response 价格快照，不是 Provider 发票核对。Hosted CI 0 次调用、0 个会话。

| # | Response ID | Input | Cached | Output | 响应耗时 | Function calls / 耗时 | 内部 USD |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | `resp_058e9925f8bcb6bc006b22750c6a1c8193b6a4990cb17b00d7` | 8,506 | 0 | 137 | 5,708 ms | 1 / 7 ms | 0.001131675 |
| 2 | `resp_058e9925f8bcb6bc006b227511f6408193b2179dd3b842d57c` | 8,928 | 8,503 | 119 | 5,992 ms | 1 / 12 ms | 0.000197580 |
| 3 | `resp_058e9925f8bcb6bc006b22751788408193b472cc77253d3f2a` | 9,245 | 8,925 | 607 | 7,989 ms | 1 / 83 ms | 0.000432675 |
| 4 | `resp_058e9925f8bcb6bc006b22751f9e648193b97a94f650926bf8` | 9,896 | 9,242 | 391 | 6,340 ms | 1 / 39 ms | 0.000369595 |
| 5 | `resp_058e9925f8bcb6bc006b22752615648193a988362ce3063d18` | 10,331 | 9,893 | 271 | 5,518 ms | 1 / 96 ms | 0.000289105 |
| 6 | `resp_058e9925f8bcb6bc006b22752bb22081938e18c9cf9087bae2` | 10,849 | 10,328 | 195 | 4,611 ms | 1 / 22 ms | 0.000265830 |
| 7 | `resp_058e9925f8bcb6bc006b2275307b0081938c804bbaab791a42` | 11,088 | 10,846 | 424 | 6,128 ms | 1 / 11 ms | 0.000350635 |
| 8 | `resp_058e9925f8bcb6bc006b227536b7748193a3172bca363c776a` | 11,724 | 11,085 | 597 | 7,766 ms | 1 / 33 ms | 0.000489150 |
| 9 | `resp_058e9925f8bcb6bc006b22753e96b881939f914597213b690f` | 12,466 | 11,721 | 304 | 5,802 ms | 0 / 0 ms | 0.000362260 |
| **合计** | — | **93,033** | **80,543** | **3,045** | **Run 58,858 ms** | **8 / 303 ms** | **0.003888505** |

## Function 调用链

| # | Function Call ID | Function / 请求摘要 | 实际结果 |
|---:|---|---|---|
| 1 | `call_MgsE9gOwN5X6A4DKBN8JJAoy` | `describe_model(world.depot.outbound.order)`，检查订单、项目和 picking 字段 | completed |
| 2 | `call_BPFBd5DMOLvwsLqMnGev1za4` | `describe_model(stock.picking)`，检查 `name`、`date_done`、`outbound_order_id` | completed |
| 3 | `call_LRxHoNggEcLbcI8GafYaNGQq` | `search_records(world.depot.outbound.order, result_mode=local)`，关系投影含 `picking_Out` | failed：`business_data_access_denied` / `odoo_source_field_read` / `AgentObjectAccessError`，83 ms |
| 4 | `call_3wmnRTarbeLPpHdGWrfwwBKJ` | 再次请求订单本地投影，含 `picking_Out` | 同类拒绝，39 ms |
| 5 | `call_BJrkt29pE8f5b1KsN6cglxCY` | `search_records(world.depot.outbound.order, result_mode=local)`，移除 `picking_Out`，物化 `billno/date/reference/o_date` | completed；248 行，95 ms |
| 6 | `call_EqjUcU5dSo8EsC513bUJS0Yh` | 单独投影订单字段 `picking_Out` | 同类拒绝，22 ms |
| 7 | `call_tvBLDye0tgCzjuGwIVFKEYdK` | `search_records(stock.picking, result_mode=local)`，用 `outbound_order_id` 查询 | completed；Header 1250 物化 0 行，11 ms |
| 8 | `call_CUeZCPekyVc26UcNXNZKnj7T` | `create_dataset_view`，从 Header 1248 生成只读 List View | completed；Action 1491，33 ms |

调用顺序：两次模型字段探查 → 关系投影遭拒 → 降级为订单字段物化 → 单独 picking 关系读取仍遭拒且 stock.picking 查询为空 → 从 248 行完整订单 Dataset 创建视图 → 模型给出部分交付说明。拒绝投影没有作为部分数据集交付。

## 验收结论

- Dataset-only 路由、完整 248 行物化、只读列表及 UI 打开：本次通过。
- 关联出库单号列：本次未通过，和旧 TV01 一样仍受 Runtime 源字段读取拒绝影响。
- HVR TV01：**PARTIAL**。记录实际输出与调用链，不把订单字段 `o_date` 记成 Picking 完成日期。
