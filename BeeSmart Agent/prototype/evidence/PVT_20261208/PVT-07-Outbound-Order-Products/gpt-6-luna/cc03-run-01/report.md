# PVT-07 执行报告：出库订单产品明细

## 结果

诊断补充（完整字段参数、原始异常/错误映射、权限与排序判定、CC-02 路径分析）：[diagnostic-report.md](diagnostic-report.md)。

**本轮未完成 List View 交付（技术失败）。** 单次提交后 Agent 调用了 `create_view`，但 View Generator 因请求字段未通过当前字段可用性检查而拒绝生成视图。最终 UI 文案称“当前 Odoo 用户无权访问”，这个概括不准确：Runtime 的实际异常是 `One or more requested fields are unavailable to the current user.`。源码中同一 `AccessError` 是在 `fields_get` 返回缺少所请求字段时抛出的；这不证明用户没有访问相关业务记录的权限。用户已指出其可正常访问该业务记录，并提供了[出库订单记录链接](http://127.0.0.1:8091/odoo/action-708/1399/world.depot.outbound.order/world.depot.outbound.order/15)；报告据此更正。该记录页可访问与 create_view 对关联字段的检查失败并不矛盾。

未返回 List View 链接，因此没有可打开的 PVT-07 结果视图。本轮未读取或核对业务结果行。

## 任务与运行环境

- 数据库：`odoo18e_llm`；真实 Odoo Agent UI、现有 Runtime。
- 模型：GPT-6 Luna（`gpt-6-luna`），仅本模型。
- 新 Thread：`5586`；消息：`94`；Runtime Run：`f171424b61f14cfe8b4752eb79a43ec4`。
- 提交：2026-12-08 09:17:14.871（Asia/Shanghai），一次；未追加提示、未重试、未切换模型。
- Runtime 执行：09:17:15.694–09:17:36.950，**21.257 秒**。从点击 Send 到任务结束约 **22.079 秒**。
- Responses：**4 次**；Function Calling：**5 次**。
- Token 合计：输入 **26,625**，输出 **958**，缓存输入 **19,266**。四次模型请求耗时合计 **19.272 秒**；本地工具执行时间合计 **19 毫秒**。
- 业务记录读取：**0**；送入模型的业务数据行：**0**。进入上下文的是用户任务、业务 Mapping/Skill 和模型元数据/工具结果。

## 实际加载的 Mapping 与 Skill

首个 Responses 请求的实际输入包含：

- Contact Mapping：`res.partner` 与联系人业务角色/关系。
- Product Mapping：模板、变体及产品关联。
- Outbound Order Mapping：出库根订单、产品行、订单字段及业务关系。
- Outbound Order Business Skill：出库模型层级、货主归属、订单类型/状态/日期和产品行的 `quantity` 语义。

没有独立注入 Project Mapping 或 Project Skill；出库 Mapping/Skill 已描述订单经 `project.owner` 归属客户。实际内容与文件 SHA-256 见 `knowledge-load-check.json`。

## 逐次调用链路

| 请求 | 输入与模型动作 | 输出 / 工具 | Token（输入/输出/缓存） | 模型耗时 |
|---|---|---|---:|---:|
| 1 | 完整原始用户任务 + 上述 Mapping/Skill + 当前上下文元数据；模型识别目标明细模型并查 `outbound_order_id`、`product_id`、`quantity` 元数据。 | `describe_model(world.depot.outbound.order.product)`；工具成功返回三个字段及关联。 | 6,063 / 118 / 0 | 5.311 秒 |
| 2 | 收到首轮字段元数据；继续确认订单过滤/展示字段、产品编码/名称/单位，以及订单行单位字段。 | 并行 Function Calling：① `describe_model(world.depot.outbound.order)`；② `describe_model(product.product)`；③ `describe_model(world.depot.outbound.order.product)` 请求 `product_uom`、`product_uom_id`、`uom_id`，返回空字段集。三个工具均无异常。 | 6,304 / 184 / 6,060 | 4.554 秒 |
| 3 | 收到三份元数据结果后，直接按订单行模型建立域和字段清单，没有读取业务记录。 | `create_view` 参数：域为项目货主名称 `ilike Hoymiles`、订单日期 `[2026-09-01, 2026-10-01)`、`type=outbound`、`state=confirm`；列含订单号、客户参考号、订单日期、收货公司、送货国家、产品编码/名称、数量、计量单位；排序 `outbound_order_id.date asc, outbound_order_id.billno asc, product_id.default_code asc`。调用失败。 | 6,908 / 401 / 6,301 | 5.023 秒 |
| 4 | 收到失败工具结果；未再次调用工具、未修改查询后重试。 | Agent 返回失败说明。该 UI 文案误称用户无权访问视图；日志/源码显示是字段检查失败。 | 7,350 / 255 / 6,905 | 4.384 秒 |

### 工具调用明细

1. `describe_model` — `world.depot.outbound.order.product`：`outbound_order_id`、`product_id`、`quantity`；6 ms，成功。
2. `describe_model` — `world.depot.outbound.order`：订单号、客户参考、日期、类型、状态、收货公司、送货国家；7 ms，成功。
3. `describe_model` — `product.product`：编码、名称、计量单位；6 ms，成功。
4. `describe_model` — 出库订单产品行的三个单位候选字段；0 ms，返回空字段集。
5. `create_view` — 见请求 3；0 ms，失败，`exception_type=AccessError`，`exception=One or more requested fields are unavailable to the current user.`。

完整的逐次 Responses 请求、模型输出（Function Call/最终文本）、使用量、耗时及工具参数/结果保存在 `runtime-trace.json`。不包含加密 reasoning 内容。

## 链路分析

- Mapping/Skill 已提供出库产品行模型及数量字段；模型正确选中 `world.depot.outbound.order.product`，并对客户归属、月份、正常出库、已确认及升序排序构造了对应参数。
- 数据集没有被查询或传给模型。`search_records`、本地结果集和完整 ID 列表均未调用/生成。
- Create View 请求中的八个关联展示字段都采用点路径（例如 `outbound_order_id.billno`、`product_id.default_code`），只有 `quantity` 是目标订单产品行模型上的直接字段。
- 只读源码确认 [view_generator.py](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/view_generator.py:36>) 先在目标模型上对原样 `selected_fields` 调用 `fields_get(allfields=selected_fields)`，再将未返回字段放入 `missing_fields` 并抛出上述 `AccessError`（第 36 行）。因此当前证据指向关联字段投影/字段校验与工具错误分类问题，而不是一般意义上的用户无权打开业务数据。日志没有逐个列出 `missing_fields`，所以不能声称运行日志明确指名哪几个字段；从参数与直接字段结构可见，点路径是失败请求的关键。
- 这轮没有完成视图生成，也没有 List View 链接；不判定业务结果正确或错误。用户可正常访问业务记录的反馈与这次字段校验失败并不矛盾。

## 浏览器与验收边界

真实 Odoo Agent UI 中已看到本次提交任务及最终答复；截图为 `final-response.png`。由于没有生成链接，未打开 List View、未检查列头/排序/分页，也没有读取业务行。用户负责判断业务结果，本轮未做独立 Oracle 核对。

## 证据清单

- `user_prompt.txt`：实际提交文本。
- `preflight.json`：数据库、运行代码版本/哈希及日志起始点。
- `before-send.png`、`final-response.png`：发送前和最终 UI。
- `runtime-trace.json`：完整脱敏运行链路。
- `knowledge-load-check.json`：实际加载知识及文件哈希。
- `browser-summary.json`、`execution-summary.json`：浏览器状态和汇总。

**PVT-07 状态：技术未通过 / 未交付。** 按规范本轮到此结束，不执行重试、不修改实现，也不进入下一项验证。
