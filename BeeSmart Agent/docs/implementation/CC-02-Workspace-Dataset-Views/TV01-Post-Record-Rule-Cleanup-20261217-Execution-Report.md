# TV01 — 完整清理三项库存模型 Record Rules 后的执行报告

## 执行范围与结果

- 环境：本地 Docker Odoo，数据库 `odoo18e_llm`，HTTP 8070；未操作生产环境。
- 目标：删除 `stock.picking`、`stock.move`、`stock.move.line` 的全部 Record Rules；保留 ACL、Agent Object Access、用户组及其他模型规则；以用户 A 原生 ORM 检查并重做 TV01。
- 结果：三个模型的 Record Rule 数量均为 0；用户 A 以非 sudo ORM 读取成功；TV01 创建 248 行 Dataset，Action 1495 在浏览器成功打开。
- 源码与权限策略未修改。没有新增 Record Rule，也没有通过 sudo 执行业务查询。

## 删除前快照及删除记录

删除前的只读 ORM 枚举于 `2026-12-17T01:38:27Z` 取得，内容见 [规则配置快照](evidence/local-stock-record-rules-before-bulk-delete-20261217.json)。该快照包括当时剩余的 5 条规则及此前按用户先前指示删除的专项规则 552 配置。

| 规则 ID | 模型 | 名称 | 规则类型/范围 |
|---:|---|---|---|
| 552 | `stock.picking` | TV-PRIVATE-SKILL-01 records stock.picking | 专项组规则；在本次批量操作前已按用户此前指示删除 |
| 78 | `stock.picking` | stock_picking multi-company | 全局公司规则 |
| 251 | `stock.picking` | Portal Follower Transfers | Portal 组规则 |
| 84 | `stock.move` | stock_move multi-company | 全局公司规则 |
| 85 | `stock.move.line` | stock_move_line multi-company | 全局公司规则 |
| 420 | `stock.move.line` | Marstek Portal Stock Move Line Project | Portal 组规则 |

**备份顺序说明：**删除前已从只读 Odoo ORM 捕获并输出完整五条规则快照；首次尝试序列化时读取了 `ir.rule.sequence`（该模型没有此字段）而失败。规则删除完成后，才从已捕获的删除前结果写入上述 JSON 文件。因此，快照数据本身来自删除前状态，但文件并未在删除前落盘。这是操作顺序偏差，不能表述为“已在删除前生成并保存备份文件”。

批量删除仅按上述三个 `ir.model` 精确限定。之后 Odoo ORM 查询确认：

| 模型 | 删除后 Record Rule 数 |
|---|---:|
| `stock.picking` | 0 |
| `stock.move` | 0 |
| `stock.move.line` | 0 |

删除操作没有触及这些模型的 `ir.model.access`、`wd.agent.access`、用户组，或其他模型的 `ir.rule`。用户 A 的三个模型 Odoo ACL Read 与 Agent Object Read 均为有效；Agent Create/Write/Unlink grants 保持关闭。

## 用户 A 的 ORM 读取核验

用户：`TV-PRIVATE-SKILL-A`，UID 1344。`with_user(1344)` 下未使用 `sudo()` 查询业务数据：

| 模型 | Odoo Read ACL | 用户当前可读记录数 |
|---|---:|---:|
| `stock.picking` | 允许 | 6,468 |
| `stock.move` | 允许 | 21,616 |
| `stock.move.line` | 允许 | 479,724 |

关联路径 `outbound.order.picking_Out.name` 可读取，且实际投影成功。另查得 `stock.picking.outbound_order_id` 关联 174 条 Picking，涉及 169 张订单；这些 Picking 的 `picking_type_code` 全部为 `internal`，其中 168 条有 `date_done`。因此，该反向字段结果不能直接等同于最终出库单。

**用户身份限制：**UID 1344 是本次指定的 A 账号，但其当前有效组包含 `Access Rights` 与 `TV-PRIVATE-SKILL-01 CMR Read Only`。本结果证明该账号在本次配置下的 ORM 读取及关系投影，不构成最小权限普通业务账号的隔离验收。

## TV01 真实任务与浏览器交付

任务原文：

> 请列出项目名称包含 Hoymiles、订单日期为 2026 年 9 月的出库订单，生成可打开的列表视图，包含订单号、订单日期、Reference、关联出库单号和出库日期。

- Thread 41505，用户消息 1758，Run `bc36e10047264c9c922538c16bb4b189`，用户 UID 1344。
- Auto Knowledge Mode；模型 `gpt-6-luna`；Manifest SHA256 `1bfcf3fa43d864d6991781cf8500d323e8ed6f6220551e2c440777a9223c7bf7`。
- 创建 Dataset Header 1262，owner UID 1344，完整行数 248；Action 1495 显式绑定 List View 4059 与 Search View 4060，目标模型为 `wd.agent.result.row`。
- 浏览器打开 `http://127.0.0.1:8070/odoo/action-1495`，显示 1–80 / 248 及五个请求列：订单号、订单日期、Reference、关联出库单号、出库日期。样例 `OO202609021924` → `SPN/OUT/01742`。
- 列表按项目名称与订单日期筛选，并未另加“已出库”状态过滤；248 是符合订单筛选条件的总数，不是已完成出库单数。

原生 ORM 对 248 张订单进一步核实：3 张有 `picking_Out`，其关联 Picking 类型为 `outgoing`、状态为 `done`；订单 `o_date` 和 `actual_outbound_datetime` 各有 7 张非空。因而，当前已核实的字段数据中，日期、状态及最终出库 Picking 关联数量不一致。删除 Record Rules 已消除读取范围限制，但不能仅凭该结果断言业务数据里所有出库单都由 `picking_Out` 存储；`outbound_order_id` 查到的 174 条是内部 Picking。数据关系的业务解释仍待后续单独核实。

## Responses 与费用

Usage Ledger 记录本轮 5 个 completed Responses、4 个 Function 调用、完整 Usage；Runtime 30.653 秒、Function 累计耗时 271 毫秒、Hosted CI 0 次/0 会话、本地内部费用 USD `0.001119535`。逐 Response 价格快照不是 Provider 账单核对。

| # | Response ID | Input | Cached | Output | ms | Function calls | USD |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | `resp_03ff5aeeb3d16beb006b233e222dc081969fd8642799b41f0a` | 8,506 | 8,503 | 259 | 5,404 | 1 | 0.00021483 |
| 2 | `resp_03ff5aeeb3d16beb006b233e27b53c8196acf5b7af8580ce33` | 9,000 | 8,503 | 43 | 3,799 | 1 | 0.00016858 |
| 3 | `resp_03ff5aeeb3d16beb006b233e2c245c81969cc541a0aff495ba` | 9,089 | 8,997 | 366 | 7,977 | 1 | 0.000284395 |
| 4 | `resp_03ff5aeeb3d16beb006b233e33bcf08196935a255c6f8fa981` | 9,755 | 9,086 | 128 | 4,274 | 1 | 0.00023841 |
| 5 | `resp_03ff5aeeb3d16beb006b233e3837a48196ac6e551abc3aa87f` | 10,035 | 9,752 | 161 | 5,454 | 0 | 0.00021332 |
| **总计** | — | **46,385** | **44,841** | **957** | **26,908** | **4** | **0.001119535** |

Usage Ledger 仅保存逐 Response 汇总，不保存成功 Function 的 `function_call_id` 与名称；当前 Odoo 日志配置为 `log_level=error`，无法从持久日志恢复成功调用的逐项 ID/参数。故本报告只记录已持久化的 4 次调用总数及实际生成的 Dataset/Action，不编造调用 ID。

## 同线程后续追问（单独一轮，不计作 TV01 首轮）

用户随后追问 9 月订单为何不像预期有更多已出库记录。该追问已由用户提交并实际触发另一模型 Run；未由本报告作者重发：Run `09f1cf22586f44e8940ba8baca4e0706`，Message 1760/1761，创建修正版 Action 1496、Header 1270（248 行）。模型答复承认原“出库日期”字段说明不准确，并指出只有 7 条 `o_date`、3 条直接 Picking 关联。此 Run 的结果没有被用作第二次 TV01 验收，也未声称 Action 1496 已在浏览器打开。

第二 Run 使用 `gpt-6-luna`，6 Responses / 10 Functions，Runtime 54.676 秒，Function 累计 612 毫秒，Hosted CI 0 次/0 会话，本地内部费用 USD `0.00376989`，费用状态 complete。

| # | Response ID | Input | Cached | Output | ms | Function calls | USD |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | `resp_03ff5aeeb3d16beb006b233e68e1b0819697697a0f128d8da3` | 7,480 | 5,686 | 891 | 10,866 | 1 | 0.000726535 |
| 2 | `resp_03ff5aeeb3d16beb006b233e74ffa88196b31f3512b399b332` | 8,794 | 7,477 | 803 | 10,218 | 3 | 0.00064082 |
| 3 | `resp_03ff5aeeb3d16beb006b233e7e5b3481969e5236c41b352d78` | 9,949 | 8,791 | 1,506 | 12,653 | 4 | 0.000985585 |
| 4 | `resp_03ff5aeeb3d16beb006b233e8b265c81969ef03b2dcbed4d47` | 12,061 | 9,946 | 600 | 7,789 | 1 | 0.00066376 |
| 5 | `resp_03ff5aeeb3d16beb006b233e9314a88196bb743977949b59c5` | 12,954 | 12,058 | 100 | 4,237 | 1 | 0.000282505 |
| 6 | `resp_03ff5aeeb3d16beb006b233e9764b88196bebe787592d0acfb` | 13,201 | 12,951 | 620 | 7,725 | 0 | 0.000470685 |
| **总计** | — | **64,439** | **56,909** | **4,520** | **53,488** | **10** | **0.00376989** |

## 结论

- 本地三模型规则数已清零；指定 A 用户以原生 ORM 可读取记录和关联字段；TV01 技术交付成功。
- 248 条是订单筛选范围，不是已出库数量。当前 `picking_Out` 上只有 3 条关联最终 outgoing/done Picking；另有 174 条 `outbound_order_id` 关联 Picking 全部是 internal 类型。日期、业务状态和最终出库单关系的差异没有被规则清理掩盖，应按数据关系单独解释。
- 该用户含额外权限组，结果不等同于最小权限普通用户验证。
- 删除前规则配置已捕获，但 JSON 文件是在删除后写出；此过程偏差保留记录。
- 不修改产品源码，不操作生产环境；本报告生成时业务日期字段与“已出库”业务口径待验收。CC-02 后于 2026-12-17 按用户明确指示关闭；这些业务口径维持 DEFERRED，见 [Final Acceptance Report](Final-Acceptance-Report-CC-02.md)。
