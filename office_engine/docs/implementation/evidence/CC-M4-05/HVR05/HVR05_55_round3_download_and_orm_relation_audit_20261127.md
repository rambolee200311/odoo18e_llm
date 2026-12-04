# HVR-05 第三轮下载身份与关联数据口径复核

日期：2026-11-27（Asia/Shanghai）  
Thread：3307；数据库：`odoo18e_llm`；ORM UID：1（只读）  
状态：HVR-05 第三轮未通过验收，Candidate v1284 未 Accept / Finalize。

## 1. 下载文件身份

Candidate v1284 的 Odoo Office 回执将候选 SHA 记录为 `01cc31f26b7f0d988bf9b308fe748e3cc2665d08c120a6a1a87317fdaa531892`，附件 ID 为 14642，页面可见链接标签为“下载版本1284候选文件”。用户手工下载到 `/Users/lijianqiang/Downloads/入库订单_第三轮候选.xlsx` 的文件已复制到本目录 `HVR05_52_round3_manual_download.xlsx`。

| 检查 | 结果 |
|---|---|
| 下载件 SHA-256 | `41cb4abe5357e39ad5f3fe517284701530d3956175d416dfa234aca055d6b14f` |
| v1284 回执 SHA-256 | `01cc31f26b7f0d988bf9b308fe748e3cc2665d08c120a6a1a87317fdaa531892` |
| 下载件与 v1284 SHA 是否一致 | 否 |
| 下载件与先前拒绝的 v1198 文件 | SHA 与字节数（16,228）完全一致 |
| 工作簿结构 | `入库订单` 单工作表；225 条数据行；8 列 |

当前下载件与 v1284 的候选哈希不符，不能作为 v1284 验收件。它与旧 v1198 下载件逐字节 SHA 一致；v1198 的既有 Oracle 记录显示目标位置 225 单中 108 单不匹配（含 6 单应空但填写、6 单应有值但为空），不得把该旧结果归因于 v1284。为何当前下载件对应旧字节内容尚不能确定：可能下载了旧消息中的同名链接，也可能是下载链路返回了旧内容；目前没有证据区分，根因记为 UNKNOWN。

Thread 当前 DOM 快照确认最新候选消息的链接标签为版本 1284，URL 对应附件 14642。快照及展开后的实际 Office 参数分别见 `HVR05_53_candidate1284_ui_snapshot_20261127.txt`、`HVR05_54_candidate1284_expanded_call_20261127.txt`。Browser 对 `sandbox:` 下载调用的策略拒绝仍见 `HVR05_50_browser_download_policy_block_20261127.txt`；未使用替代网络/数据库路径取回文件。

## 2. 708 与 4,547 的计数口径

使用 `./venv/bin/python ./odoo-bin shell -c ./odoo.conf -d odoo18e_llm` 对第二版工作簿中的 225 个 `__office_record_id` 做只读 ORM 复核。225 个 ID 均存在；同一项目、订单日期、已确认及入库类型的 ORM 结果也为 225 条。

| 数据集 | 实际路径 | 数量 | 含义 |
|---|---|---:|---|
| Candidate v1284 回执的 708 | `world.depot.inbound.order` → `inbound_order_product_ids` → `world.depot.inbound.order.product`；再由 `inbound_order_product_pallet_ids` → `world.depot.inbound.order.products.pallet` | 354 + 354 = 708 条关系记录/关系对 | 产品明细行与托盘明细行两层节点的合计，不是 708 条库存目标位置行 |
| HVR 原目标位置 Oracle 的 4,547 | 订单 `stock_picking_id` → 224 个 `stock.picking` → `move_line_ids`（inverse `stock.move.line.picking_id`） | 4,547 条唯一 `stock.move.line` | 每条入库作业明细的目标位置取 `location_dest_id.complete_name` |

ORM 字段关系确认：`stock_picking_id` 为 Many2one 到 `stock.picking`；`move_line_ids` 为 One2many 到 `stock.move.line`，反向字段 `picking_id`；`location_dest_id` 为 Many2one 到 `stock.location`。4,547 行均有目标 location 及 `complete_name`，225 单中 224 单有关联 Picking。与既有逐单 Oracle `HVR05_35_round3_detail_line_oracle.json` 比较，明细行数量差异为 0，逐单去重目标位置差异为 0；219 单有位置，6 单无位置。

产品/托盘路径本身也与 ORM 一致：225 单有 354 条产品明细、354 条托盘记录，合计正好 708；354 条托盘记录的 `cspaceid` 全部为空。该路径与本次已确认的“入库作业明细行级目标位置”不是同一个数据集合。

## 3. Candidate 计划与验收结论

展开的最终 Office 参数显示源范围正确（225 单），但 `collections` 选了订单→产品明细→托盘记录，并从托盘记录读取 `cspaceid`。它没有收集 224 个 `stock.picking` 及其 4,547 条 `stock.move.line`，因此 708 不是 Collector 丢失 3,839 条同类记录，而是 Agent 计划选择了另一条关系路径和另一种位置属性。对本次目标而言，这属于数据依赖/关系路径选择不匹配；不是 708 计数本身的分页不完整。

由于手工下载件 SHA 不等于 v1284 回执 SHA，且下载内容实际是已拒绝的 v1198 文件，不能使用该文件判定 v1284 的单元格结果。即使数量回执正确，也不能替代逐单文件 Oracle。v1284 尚未 Accept、未 Finalize、未发布；Current 仍为 v1187。

## 4. 下一步

请在 Thread 3307 最新的 2026-11-27 09:32 消息中，点击明确标注“下载版本1284候选文件”的链接，并将下载件另存为不同文件名或直接附在回复中。后续先核对 SHA 是否等于 v1284 回执值，再逐单检查225张身份、原有7列与新增目标位置。若 SHA 再次不匹配，需先调查下载内容与 Candidate SHA 的差异；不得 Accept。HVR-04 按既定顺序在 HVR-05 第三轮验收完成后再执行。
