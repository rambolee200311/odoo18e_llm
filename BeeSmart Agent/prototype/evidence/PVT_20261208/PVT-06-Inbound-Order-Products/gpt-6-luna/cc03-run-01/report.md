# PVT-06：入库订单产品明细 — CC-03 最终集成验证

## 执行结论

- **结果：** Agent 创建原生 List View 并返回可打开链接；真实 Odoo 浏览器已打开该页面。
- **View：** [打开 PVT-06 List View](http://127.0.0.1:8091/odoo/action-1059)
- **结果集：** 本地 ORM 物化 51 条明细，1 批完成；浏览器显示 `1–51 / 51`。
- **展示：** 用户任务所需 10 列均显示；Action 排序为订单日期、订单号、托盘号、产品编码升序。
- **业务核对：** 未读取任何订单/产品行值；产品范围、数量与计算结果由用户检查。
- **执行：** GPT-6 Luna，现有 `odoo18e_llm`，当前 Runtime、新 Thread，固定任务只提交一次；未人工补充提示或再次提交任务。

## 固定用户任务

```text
查询 名称包含Hoymiles的 客户 2026 年 9 月份已确认的正常入库订单的产品明细，以订单日期为准。
显示入库订单号、客户参考号、订单日期、托盘号、托盘数量，单托盘产品编码、单托盘产品名称、单托盘产品订单数量及计量单位，数量小计=托盘数量*单个托盘上的产品订单数量
按订单日期、订单号、托盘号及产品编码升序排列。
返回可直接打开的 List View 链接。
```

本次未添加模型、字段、Domain、关联关系或其他技术提示，未修改代码、Prompt、Mapping 或 Skill。

## 执行标识、耗时与 Token

| 项目 | 值 |
|---|---|
| 日期 | 2026-12-08（Asia/Shanghai） |
| Thread / Message | `5585` / `92` |
| Runtime Run ID | `6671bcb335f24f51a4da5dbfe2c667a9` |
| 模型 | `gpt-6-luna` |
| UI 提交 | 09:10:01.453 |
| Runtime 开始 / 完成 | 09:10:02.262 / 09:10:24.779 |
| Runtime 总耗时 | **22.519 秒** |
| UI 点击至结束 | **23.326 秒** |
| Responses API 请求耗时合计 | **21.529 秒** |
| 工具执行耗时合计 | **0.103 秒** |
| Responses 请求 / Function Calling | **4 / 3** |
| 工具调用成功 / 失败 | **2 / 1** |
| 输入 / 缓存输入 / 输出 Token | **75,538 / 55,574 / 1,687** |
| 输入 + 输出 Token | **77,225** |

缓存 Token 是输入 Token 的子集，未重复计入。

## 实际加载的 Mapping 与 Skill

首个 Responses 请求正文 34,952 字符。将首个请求中的语义上下文和工作区文件逐字比对，确认实际加载：

| 类型 | 文件 | SHA-256 |
|---|---|---|
| Mapping | `mappings/contact.md` | `3ca5e5c2d525061f75cf63f27a35a9a992b1262d4d57b9ab5c9ef5fa59b3557b` |
| Mapping | `mappings/inbound_order.md` | `686417c1e7387b47509e9014c5e651b046e5bee8fb045aa9a9d03a5a8b87d5cf` |
| Mapping | `mappings/product.md` | `4d1ca255f1b0066a45153e077376a944975535ad192090ed1af465287b7fa0bd` |
| Mapping | `mappings/stock.md` | `8648780460f0ffa6c69204bfc4e56271df75a7450b74e35c520e37b62a205df7` |
| Skill | `skills/inbound_order/SKILL.md` | `d4ed268d06109d36158eb85942ffdc8e99bf98901ba88e50f94898677338ffb6` |
| Skill | `skills/stock/SKILL.md` | `da523aa20a732ee96204176807863513a335c722db4f2f1b39bfb93f65d36c00` |

Outbound Order Mapping/Skill 与 Project Skill 未出现在首个请求上下文中。实际加载清单见 [knowledge-load-check.json](knowledge-load-check.json)。

Runtime 源文件 SHA-256：`ab2e47ad322e6642795e21e4bd90d6f3e1157909c614eff438208bc1e889638e`；模块版本 `18.0.1.0.6`；活动 Odoo PID `53064`。

## 逐次 Responses 请求

每次请求的完整脱敏输入、可见输出、工具定义、Token 和耗时保存在 [runtime-trace.json](runtime-trace.json)。不包含模型内部 reasoning 内容。

| # | 输入与前序结果 | 可见输出 / 后续动作 | 输入 / 缓存 / 输出 Token | API 耗时 |
|---:|---|---|---:|---:|
| 1 | 原始用户任务、相关 Mapping/Skill 和页面上下文；首个正文 34,952 字符 | `search_records` 本地模式；声明托盘数 `pallets` 为 Integer | 17,492 / 0 / 955 | 8.560 秒 |
| 2 | 上一步返回 `column_type_mismatch` 工具错误 | 再次调用 `search_records`，将 `pallets` 类型改为 Float；获得 51 条本地结果 | 18,512 / 17,489 / 473 | 5.157 秒 |
| 3 | 本地结果引用、Schema、记录数和批次数 | 调用 `create_view`，传入 10 个字段和四级升序排序 | 19,579 / 18,509 / 176 | 4.249 秒 |
| 4 | `create_view` 成功结果：Action 1059、51 行、字段及排序 | 返回 List View 链接并结束 | 19,955 / 19,576 / 83 | 3.563 秒 |

### 错误反馈与调用链分析

1. 第一轮 `search_records` 使用模型 `world.depot.inbound.order.products.pallet`，从入库订单托盘产品行读取订单号、客户参考号、日期、托盘号/数量、产品及数量，并定义 `托盘数量 × 单托产品订单数量` 计算列。
2. 该调用因将源字段 `inbound_order_product_id.pallets` 声明成 `integer` 失败。Runtime 返回 `column_type_mismatch`，明确指出类型与源字段不匹配。
3. GPT-6 Luna 在同一个 Runtime Run 中再次调用 `search_records`，仅把 `pallets` 类型改为 `float`；其余 Domain、投影和计算定义保持相同。该调用成功，本地工具报告 51 行、1 批，耗时 76 ms（Function Calling 记录为 78 ms）。完整数据没有传给模型。
4. 第三次 Responses 请求取得结果引用后调用 `create_view`，工具成功返回 51 行及四级排序。第四次请求不再调用工具，直接回复用户。

本任务确实有一次模型自主的工具级修正；用户任务只提交一次，没有人工重试、补充提示或另起第二个 Runtime Run。此处的“为何继续”依据可观察到的 Function Calling 与工具错误反馈，不推断模型内部 reasoning。

## Function Calling 明细

### Call 1 — 失败的本地结果查询

- **请求：** Responses #1；耗时 1 ms。
- **模型 / Domain：** `world.depot.inbound.order.products.pallet`；客户名称 `ilike Hoymiles`；订单日期 `>= 2026-09-01` 且 `< 2026-10-01`；状态 `confirm`；类型 `inbound`。
- **排序：** 源查询 `id asc`；结果列排序按订单日期、订单号、托盘号、产品编码升序。
- **定义：** 10 列，含托盘数量、单托产品数量，以及 `pallets × quantity_per_pallet` 的数量小计。
- **错误：** `column_type_mismatch` — `inbound_order_product_id.pallets` 的声明类型与源字段类型不一致；原声明为 Integer。

### Call 2 — 同一 Run 内更正类型后的本地结果查询

- **请求：** Responses #2；工具耗时 78 ms（本地物化耗时 76 ms）。
- **更改：** `pallets` 类型改为 `float`；其余查询条件、投影和计算定义不变。
- **结果：** `result_ref=2d2daf2bb82e4979898573b595c7535a`；源模型如上；51 行、1 批。模型收到结果引用、Schema、数量和技术耗时，没有收到完整行或 ID。

10 个投影/计算列：

| 显示列 | ORM 来源 / 计算 |
|---|---|
| 入库订单号 | `inbound_order_product_id.inbound_order_id.billno` |
| 客户参考号 | `inbound_order_product_id.inbound_order_id.reference` |
| 订单日期 | `inbound_order_product_id.inbound_order_id.date` |
| 托盘号 | `inbound_order_product_id.pallet_no` |
| 托盘数量 | `inbound_order_product_id.pallets`（Float） |
| 产品编码 | `product_id.default_code` |
| 产品名称 | `product_id.name` |
| 单托产品订单数量 | `quantity` |
| 计量单位 | `product_id.uom_id.name` |
| 数量小计 | `pallets × quantity_per_pallet` |

### Call 3 — 创建 List View

- **请求：** Responses #3；工具耗时 24 ms。
- **参数：** `result_ref=2d2daf2bb82e4979898573b595c7535a`；List View；字段为上述 10 列；排序字段为 `order_date, order_no, pallet_no, product_code`，全部 `asc`。
- **结果：** Action 1059、List View 3512、Search View 3513、51 行；模型 `wd.agent.result.row`。

## 浏览器与技术资源检查

通过 Agent 返回链接在真实浏览器打开：

- URL：`http://127.0.0.1:8091/odoo/action-1059`
- 页面标题：`[BeeSmart Agent Action] 2 Hoymiles 2026年9月已确认正常入库产品明细`
- 实际表头：入库订单号、客户参考号、订单日期、托盘号、托盘数量、产品编码、产品名称、单托产品订单数量、计量单位、数量小计。
- Pager：`1–51 / 51`；页面具有原生搜索框。表头显示订单日期升序标记；Action 配置包含四个任务排序字段且方向均为升序。
- 未读取或比对业务行值。

只读 ORM 元数据检查：

- Header ID `145`；owner `2`；Run Key 与本次 Run ID 相同；公司上下文 `[1]`。
- Header 和本地 Row 计数均为 `51`，按 owner 统计也为 `51`；未读取行值。
- 创建于 `2026-12-08 01:10:16 UTC`，到期于 `2027-01-07 01:10:16 UTC`，TTL 为 30 天。
- Action/View/Search View 使用用户组 ID `143`；该组只有用户 ID `2`。结果行模型 ACL 为只读，Record Rule 为 `owner_id = user.id`。

业务记录、产品范围以及实际数量/小计是否符合业务预期，交由用户检查，不在本报告中判断。

## 证据文件

- [Runtime 逐次 Trace](runtime-trace.json)
- [执行统计](execution-summary.json)
- [实际 Mapping/Skill 加载清单](knowledge-load-check.json)
- [浏览器摘要](browser-summary.json)
- [结果资源权限与 TTL](resource-check.json)
- 截图：[发送前](before-send.png)、[Agent 回复](final-response.png)、[List View](list-view-opened.png)
- 原始活动日志 `/private/tmp/cc02-server-final.log`，从预运行偏移 `154723` 按 Run ID 提取 13 条本次事件。

## 用户检查点

用户于 2026-12-08 检查 List View 后正式判定 **PVT-06 PASS**。本次 Function Calling 曾因托盘数量的声明类型不匹配失败一次，Luna 在同一 Run 中按工具错误改为 Float 后完成结果集；该调用链已保留。用户业务验收通过，PVT-06 正式结束；不自动执行其他 PVT 或后续 CC。
