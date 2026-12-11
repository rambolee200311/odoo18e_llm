# PVT-02 重新验证执行报告 — Run 04

## 结论

**任务状态：INCOMPLETE / STOPPED（按用户指令重启测试 Odoo 进程终止本轮 Run；Runtime 未记录正常终态）**。本轮按指定任务只在新 Thread 提交了一次；没有追加提示、人工干预或重试。Agent 实际查询了三个来源并尝试创建 List View，但两次 `create_view` 都因缺少 `model` 参数失败；随后库存本地投影在处理约 120,282 条 `stock.quant` 来源记录后以 `InterfaceError` 失败。Runtime 启动了第 7 次 Responses 请求，但在报告截止时既没有完成事件，也没有失败/中断事件。没有交付 List View 链接，因此没有可打开的链接可供浏览器确认，业务数据正确性未核验。

## 本轮设置与身份

- 环境：AWS Ubuntu 测试 Odoo（经本地 SSH 转发访问真实 Agent UI）；未修改代码、Prompt、Mapping、Skill 正文或工具定义。
- 模型：`gpt-6-luna`（GPT-6 Luna）。
- 知识选择：`auto_plus_manual`（Auto + Manual）。Composer 中手工勾选 Inbound Order Skill 与 Outbound Order Skill；未手工选择其他 Skill。
- Thread：`23392`（新 Thread）；Message：`225`；Run：`0d08b4e9c46c4c8ea1cd8678aa32b0b2`。
- 首次模型请求时间：`2026-12-09 07:13:38.259 UTC`（中国标准时间 15:13:38.259）。
- 报告观察截止：`2026-12-09 07:26:02 UTC`（中国标准时间 15:26:02），从 Runtime 首次记录起约 **12 分 24 秒**。该数值是观察时长，不是已完成任务的最终耗时。
- 最后 Runtime 事件：`responses_request_started`，第 7 次请求，时间 `07:16:12.515 UTC`。截止时此请求已无新日志约 **9 分 49 秒**，其 Token、输出、耗时及最终状态均未知。
- Manifest 写入及 Runtime 事件日志均成功；`resolution_status=complete`、`warnings=[]`。Manifest SHA-256：`0e92f91adb7cacaee18a2c7000e9f0c0396dd9a560ae4f2e9c52aec54d6f3eed`；Knowledge Block SHA-256：`09554be51a0ef21254d68c091973b2d7a23f644a78f27924b3124386d1b68f2b`。

## 实际加载知识

Manifest 证明本 Run 首次 Responses 请求实际注入了以下知识版本：

| 文档 | 版本 | 加载来源 |
|---|---:|---|
| Contact Mapping | v1 | Auto：客户 |
| Inbound Order Mapping | v1 | Auto、Skill 关联及旧版兼容关联 |
| Outbound Order Mapping | v1 | Auto、Skill 关联及旧版兼容关联 |
| Product Mapping | v1 | Auto：产品、产品档案 |
| Stock Mapping | v1 | Auto：库存相关词及 Stock Skill 关联 |
| Inbound Order Skill | v2 | Manual，亦被 Auto 命中 |
| Outbound Order Skill | v1 | Manual，亦被 Auto 命中 |
| Stock Skill | v1 | Auto：库存相关词 |

本轮两个手工 Skill 均确实加载。Auto 另外加载了 Product、Stock、Contact 相关 Mapping 及 Stock Skill；没有手工选择 Project Skill，也没有在 Manifest 中加载该 Skill。Runtime Manifest 说明的是本 Run 的选择和注入情况，不表示模型无法从原生 Conversation 历史取得其他知识。

## Responses 请求与 Function Calling 链路

| 请求 | 结果/模型动作 | 输入 Token | 输出 Token | 缓存输入 Token | Responses 耗时 |
|---:|---|---:|---:|---:|---:|
| 1 | 调用 3 次 `search_records`，分别读取入库、出库和正数库存产品来源 | 21,844 | 1,006 | 1,174 | 11.465 秒 |
| 2 | 调用 `create_view`，参数使用三个 `result_refs` | 23,015 | 204 | 21,841 | 4.672 秒 |
| 3 | 重新调用三个 `search_records`，增加有效产品过滤 | 23,259 | 778 | 23,012 | 9.104 秒 |
| 4 | 再次调用 `create_view`，仍使用三个 `result_refs` | 24,206 | 142 | 23,256 | 4.516 秒 |
| 5 | 调用 `describe_model(product.product)` 确认展示字段 | 24,388 | 157 | 24,203 | 4.249 秒 |
| 6 | 再次分别对入库、出库、库存执行本地投影 | 24,850 | 1,170 | 24,385 | 9.246 秒 |
| 7 | 已记录请求开始；没有完成/失败事件，输出、Token 和耗时未知 | 未知 | 未知 | 未知 | 未知 |

已完成的 6 次 Responses 合计：**141,562 输入 Token、3,457 输出 Token，其中缓存输入 117,871 Token**；Responses API 已完成请求的耗时合计约 43.252 秒。此合计不包括第 7 次未完成请求。

### Function Calls 明细

| 序号 | 请求 | 工具及实际参数摘要 | 返回/错误 | 工具耗时 |
|---:|---:|---|---|---:|
| 1 | 1 | `search_records`：`world.depot.inbound.order.products.pallet`；`project.owner.name ilike Hoymiles`、订单 `type=inbound`、`state!=cancel`；`result_mode=local`、`result_field=product_id` | 839 个来源记录，127 个产品引用 | 58 ms |
| 2 | 1 | `search_records`：`world.depot.outbound.order.product`；`project.owner.name ilike Hoymiles`、订单 `type=outbound`、`state!=cancel`；本地返回 `product_id` | 2,951 个来源记录，116 个产品引用 | 79 ms |
| 3 | 1 | `search_records`：`stock.quant`；`owner_id.name ilike Hoymiles`、`quantity>0`；本地返回 `product_id` | 120,282 个来源记录，120 个产品引用 | 3,586 ms |
| 4 | 2 | `create_view`：名称“Hoymiles有效产品档案”、List、上述 3 个 `result_refs`、有效产品 Domain、8 个产品档案字段、`default_code asc`；未传 `model` | `ValidationError`：`Recordset views require name, view_type, model, domain, fields, and order.` | 0 ms |
| 5 | 3 | 重做入库 `search_records`，增加 `product_id.active=true`，其余模型/来源约束相同 | 839 来源记录，127 个产品引用 | 13 ms |
| 6 | 3 | 重做出库 `search_records`，增加 `product_id.active=true` | 2,951 来源记录，116 个产品引用 | 13 ms |
| 7 | 3 | 重做库存 `search_records`，增加 `product_id.active=true` | 120,282 来源记录，120 个产品引用 | 372 ms |
| 8 | 4 | 再次 `create_view`：使用新的 3 个 refs、8 个字段及排序；仍未传 `model` | 同一 `ValidationError`：缺少 `model` | 0 ms |
| 9 | 5 | `describe_model`：`product.product` 的 `default_code,name,categ_id,uom_id,barcode,weight,volume,hs_code,active` | 元数据确认字段及关联类型；未读取业务记录 | 12 ms |
| 10 | 6 | 入库本地投影：上述 9 列（产品 ID、编码、名称、类别、单位、条码、重量、体积、HS Code），来源路径为 `product_id.*` | 输出 839 行，2 个批次；返回本地 `result_ref` 和 Schema | 603 ms |
| 11 | 6 | 出库本地投影：同一组列及来源路径 | 输出 2,951 行，6 个批次；返回本地 `result_ref` 和 Schema | 1,305 ms |
| 12 | 6 | 库存本地投影：`stock.quant` 的 `owner_id.name ilike Hoymiles`、`quantity>0`、有效产品，并投影相同产品列 | 失败：`SafeToolExecutionError` / `InterfaceError`；`The local result could not be fully materialized; no partial result was retained.` | 104,823 ms |

## 链路分析

1. **知识选择有效。** 首次请求 Manifest 同时包含两个用户手工选中的订单 Skill，并自动选中了 Stock Skill 及关联 Mapping。模型没有调用 `discover_models`；使用的订单模型和关联路径已出现在本轮 Mapping/Skill 上下文中。
2. **重复调用与失败恢复。** 第一次 View 调用缺少 `model`，立即失败。模型重新执行了三路查询并增加 `product_id.active=true`，但第二次 View 仍未传 `model`，因此同一必需参数错误未被纠正。第二次 View 失败后，模型调用 `describe_model`，随后又重新投影三路来源。
3. **数据留在本地。** 工具响应只返回 `result_ref`、Schema、来源行数/结果数量及技术错误；Runtime 诊断中没有完整产品记录或完整 ID 列表回传给模型。最终产品集合没有成功合并、去重并交付。
4. **数据粒度变化。** 第一轮 `result_field=product_id` 返回产品模型引用，来源分别压缩为 127、116、120 个产品引用。后续投影改为按源业务行读取，入库与出库投影分别得到 839、2,951 行；日志中没有随后的 Union/去重操作或成功 View，因此不能证明最终结果满足“不重复”。
5. **性能瓶颈。** 库存记录集的本地产品列投影耗时 104.823 秒后返回 `InterfaceError` 类型失败，未保留部分结果。脱敏 Runtime 错误未提供底层 InterfaceError 的具体数据库消息，故无法进一步确定是连接中断、游标问题或其他原因。失败后第 7 次模型请求启动，但没有后续诊断事件。
6. **当前任务筛选留痕。** 首轮及重试的入/出库 Domain 使用了 `project.owner.name ilike Hoymiles`、订单方向和 `state!=cancel`；随后添加了有效产品条件。可见参数中没有独立的服务/测试订单排除条件。库存查询使用 `owner_id.name ilike Hoymiles`、`quantity>0`。本报告仅记录实际参数，不判定业务集合是否正确。
7. **可能的较短链路（观察性分析，不是本轮执行提示）。** 失败返回明确要求 `model`，两次 `create_view` 都未提供；这是本轮直接阻断交付的技术接口问题。库存投影前的 120,282 行扫描是主要耗时点。模型没有调用 `execute_local_script` 或 `transform_result`，也没有完成跨来源去重。以上是日志所示的执行路径，不代表自动修改产品或重跑本轮任务。

## 结果与验证边界

- List View：**未交付**；没有可打开链接。
- 浏览器：通过真实 Odoo Agent UI 提交一次。提交后曾显示 `Working… / search_records · running`；当前界面未显示 Agent 的最终消息或 List View，Composer 保留了任务文本且 Send 已重新启用。截图记录当前可见状态。
- 业务数据：未独立核对记录集合、字段值或排序；用户业务验收未发生。
- 任务是否成功：**否，未完成**。Runtime 只有 7 次请求开始、6 次完成；第 7 次无终态，不能认定已超时或已取消。
- 本轮没有改动代码、Prompt、Mapping、Skill、Tool Schema 或数据库配置；没有第二次提交。

## 诊断证据

- [逐事件 Runtime JSONL](runtime-trace.jsonl)（本 Run 的 27 条脱敏诊断事件）
- [本轮原始用户任务](user-prompt.txt)
- [发送前截图](before-send.png)
- [发送后运行中截图](after-send.png)
- [观察截止时 UI 截图](current-state.png)

注意：Runtime 日志将原生 Conversation 内容标为 `[REDACTED]`，并将模型 reasoning 以加密载荷记录；因此报告不复述不可读的隐藏推理，只按实际 Function Calling、参数、结果、Token 与耗时重建执行链路。第 7 次请求没有完成事件，因此不存在可报告的该次输出和 Token 数据。


## 后续停止与源码审查

用户要求停止当前 Run 后，已向测试 Odoo 原进程 PID `73810` 发送 `SIGTERM`，再以相同 Python、odoo-bin 和配置启动 PID `181611`。`http://127.0.0.1:8069/web/login` 返回 HTTP 200。当前配置端口 8069 可用；主机 8091 拒绝连接，未修改代理或端口配置。重启终止了服务端遗留执行，但没有写出 `task_terminated` 事件；原始 Trace 最后一条仍是第 7 次 Responses 请求开始。没有重跑 PVT。

三种 `create_view` 模式、Function Schema 缺口、两次缺少 `model` 的原因、`result_ref` / `result_refs` 的不同语义及 `InterfaceError` 的证据边界，详见 [源码诊断附录](diagnostic-review.md)。底层 InterfaceError 具体原因无法从本次 Trace/现有 Odoo 日志确定；报告没有猜测数据库断连或其他根因。


补充日志边界：AWS Odoo stderr 中有多次 `psycopg2.InterfaceError: connection already closed`，调用栈属于 `odoo.service.cron.cron0`，没有可关联到 Function Call 12 的时间戳。PostgreSQL 在 Function Call 12 前后没有记录服务重启或连接终止；详细区分见源码诊断附录。