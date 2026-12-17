# TV01 — 普通权限用户重跑执行报告（2026-12-17）

## 执行信息

- 环境：本地非生产 Docker Odoo，数据库 `odoo18e_llm`，端口 8070。
- 模块：`wd_agent 18.0.1.0.46`。
- 用户：`CC-02 Business Read HVR`，UID 1629；普通业务用户，非系统管理员，未加入 TV-PRIVATE-SKILL-01 专项限制组。
- Knowledge Mode：Auto；请求与 Usage Ledger 均记录实际模型 `gpt-6-luna`。
- Thread / Message / Run：41503 / 1733 / `e98db834467b460da284a7726ce4665c`。
- Knowledge Manifest：`fb8c2f53b976f7e95bc2784fb3a3a4e74f26e7a9c6192d2f2d2609b3861b3318`；解析完整，引用 `mapping.outbound_order` v1、`mapping.project` v1、`skill.outbound_order` v1、`skill.project` v1。
- 任务状态：Run completed；完整 Dataset、只读 List Action 和浏览器交付均成功。此为新 Run，未改写 12-16 的历史失败。

任务原文：

> 请列出项目名称包含 Hoymiles、订单日期为 2026 年 9 月的出库订单，生成可打开的列表视图，包含订单号、订单日期、Reference、关联出库单号和出库日期。

## 交付核验

- 新建 Action **1492**、List View **4053**、Search View **4054**；Action 固定使用 `wd.agent.result.row` 并绑定自己的 View/Search View。
- Dataset Header **1255** 属于 UID 1629，`row_count=248`；独立 ORM 只读计数亦为 248 行。浏览器打开 `http://localhost:8070/odoo/action-1492`，显示 1–80 / 248。
- UI 列为订单号、订单日期、Reference、关联出库单号、出库日期。Schema 来源依次为 `billno`、`date`、`reference`、`picking_Out.name`、`o_date`。Many2one `picking_Out.name` 本次投影及物化成功；页面可见关联单号示例 `SPN/OUT/01742`。
- `o_date` 是出库订单上的字段；本报告不将其等同于关联 `stock.picking.date_done`。字段业务口径仍由用户确认。
- UI 没有新建、编辑、删除业务记录入口；结果模型和 Dataset 写保护同时由既有 L1/L2 证据覆盖。

## Responses、Usage 与费用

全部 Response 为 completed，Provider 返回模型为 `gpt-6-luna`。金额是本地逐 Response 价格快照，不是 Provider 账单核对。Hosted CI 未启用（0 次调用、0 会话）。

| # | Response ID | Input | Cached | Output | 响应耗时 ms | Function calls |
|---:|---|---:|---:|---:|---:|---:|
| 1 | `resp_08814bce57b72145006b23395873e48196af4d6b013ae95e5a` | 8,506 | 0 | 224 | 6,816 | 1 |
| 2 | `resp_08814bce57b72145006b23395e2cf88196ac79e036dada91e4` | 8,943 | 8,503 | 418 | 6,479 | 1 |
| 3 | `resp_08814bce57b72145006b233964daec819692e5b3cb6f59c4fe` | 9,656 | 8,940 | 114 | 5,061 | 1 |
| 4 | `resp_08814bce57b72145006b23396b1e188196bec42e8f6de3dbe7` | 9,918 | 9,653 | 70 | 5,728 | 0 |
| **合计** | — | **37,023** | **27,096** | **826** | **24,084** | **3** |

- Runtime：27.619 s；Function Ledger 耗时：257 ms；本地内部消费：USD `0.001924535`（`cost_status=complete`）。

## Function 调用链

| 序号 | Function Call ID | 调用 | 结果 |
|---:|---|---|---|
| 1 | `call_3IOTxRWTn1GVMq7ZEL15JPqc` | `describe_model` | 完成；检查相关模型字段。11 ms。 |
| 2 | `call_ZEnS2VH7Zev7flp7CAWcftli` | `search_records` | 完成；完整物化 248 行本地 Dataset。134 ms。M2O `picking_Out.name` 成功投影。 |
| 3 | `call_aaKZcNyPKmLHL3HzfUgbdsQH` | `create_dataset_view` | 完成；创建 Action 1492、只读 List View 4053。112 ms。 |

链路为 Auto Knowledge Manifest → `describe_model` → 在当前用户权限下 ORM 查询及完整 Many2one 投影 → 本地 Dataset → Dataset-only List View → 用户打开 Action 1492。没有直接在出库业务模型创建视图，没有拒绝或部分 Dataset。

## 验收结论

- TV01 技术交付：**PASS**（单模型 Dataset、关联字段投影、完整物化、只读 Action 及 UI 打开）。
- 出库日期字段语义：**待用户确认**；实现实际投影订单字段 `o_date`，未声称是 Picking 完成日期。
- 真实 UI 页面及观察到的列/分页/样例值归档在 [TV01/TV02 2026-12-17 浏览器证据](evidence/cc02-tv01-tv02-rerun-20261217-ui.md)。Runtime 事件见本地 Odoo 日志及对应 run_id。
