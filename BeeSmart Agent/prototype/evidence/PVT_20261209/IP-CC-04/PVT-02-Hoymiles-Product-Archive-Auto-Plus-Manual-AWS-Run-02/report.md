# PVT-02 Auto + Manual：AWS Ubuntu 单次执行报告

日期：2026-12-09（Asia/Shanghai）  
技术状态：**FAIL / 交付 INCOMPLETE**  
业务结果：**NOT VERIFIED**（没有 List View 可供用户判定）

## 执行摘要

在 AWS Ubuntu 测试 Odoo 的真实 Agent UI 新 Thread 提交了一次 PVT-02 原始任务，模型为 GPT-6 Luna，知识模式 Auto + Manual。Agent 完成 7 次 Responses 请求、13 次 Function Calling，运行墙钟 55.301 秒。最终没有创建或交付 List View 链接。

首批入库、出库订单产品查询各返回 0；正数库存查询在 Odoo 本地处理 251,760 行，产生 1,252 个去重后的产品结果引用。其后入库查询因数据库中缺少 ORM Registry 已声明的 `serial_number` 列而报错；该 SQL 异常没有在工具调用边界恢复事务，导致后续 9 次 Function Calling 均遇到 `InFailedSqlTransaction`。虽然模型生成了失败说明，控制器在保存 Assistant 消息时也因同一事务已中止而回滚，UI 中未留下可见消息。

这次“0 条”仅指头两次订单行搜索结果，不是库存查询结果，也不是最终产品集合。因没有成功合并来源或生成视图，无法据此判断完整用户任务的业务结果。

## 任务与运行标识

- 实际提交时间：2026-12-09 14:19:30.218（Asia/Shanghai）；Runtime 开始：14:19:31.221；结束：14:20:26.522。
- Runtime Run：`0da682e6735c44359dd860edc49aff3f`；Thread：`23391`；Message：`223`。
- Odoo：AWS Ubuntu 24.04.5 x86_64，测试库 `odoo18e_llm`，`wd_agent 18.0.1.0.16`，真实 Agent Runtime/真实浏览器。
- 仅提交一次；没有追加提示、人工干预、切换模型或再次提交。未执行 PVT-08。
- 实际 Prompt 原文见 [`user-prompt.txt`](user-prompt.txt)。

### Run 后的语义澄清

用户在本次 Run 完成后补充，客户筛选意图是“客户名称中包含 Hoymiles”。这晚于实际提交，不能回写成本次 Prompt。该说明单独保存在 [`post-run-clarification.md`](post-run-clarification.md)。

## 实际加载知识

Manifest 状态为 `complete`，模式 `auto_plus_manual`，写入成功。Manifest SHA-256：`616f9d7c19cb8c51a05bacf20257d13a766d1ecbe8ee0675723d5a606c2527f0`；Knowledge Block SHA-256：`9bf6445fc1f860b15da1dd2b11c9e086c8a7ca2892edf524eb1c8f68caf8f37b`。

实际加载文档（均为 v1）：

- Mapping：`mapping.contact`、`mapping.inbound_order`、`mapping.outbound_order`、`mapping.product`、`mapping.stock`。
- Skill：`skill.inbound_order`、`skill.outbound_order`、`skill.stock`。

Inbound/Outbound Skill 来自 Manual 选择；订单相关 Mapping 及部分 Skill 由自动匹配、旧版兼容关联及 Skill 关联加载；Stock Mapping/Skill 由 Auto 选择。实际选择来源、内容哈希及关联理由见 [`manifest.json`](manifest.json)。此次 Manifest 中未出现 `mapping.project` 或其他知识文档。

## Responses 请求逐次记录

累计输入 165,142 Tokens、输出 2,606 Tokens，其中缓存输入 140,142 Tokens。各次原始请求输入对象、输出、Usage 和 Response ID 均在 [`runtime-trace.json`](runtime-trace.json)。

| 请求 | 输入 / 输出 / 缓存 Tokens | 请求耗时 | Agent 输出与继续原因 |
|---|---:|---:|---|
| 1 | 21,920 / 645 / 0 | 8.161 s | 并行搜索入库、出库产品明细及正数库存。前两者分别 0；库存本地结果 1,252。|
| 2 | 22,734 / 342 / 21,917 | 4.913 s | 将入/出库项目归属名称条件改为 `ilike Hoymiles` 重试；Inbound SQL 报 `UndefinedColumn`，同批 Outbound 因事务中止失败。|
| 3 | 23,166 / 290 / 22,731 | 5.058 s | 对入库托盘、入库产品、入库订单、出库产品、出库订单执行 5 次 `describe_model`，均因事务中止失败。|
| 4 | 23,683 / 246 / 23,163 | 6.580 s | 改查出库订单的 `owner.name` 路径，仍因事务中止失败。|
| 5 | 23,976 / 658 / 23,680 | 6.690 s | 再尝试 `owner` 关联条件，仍因事务中止失败。|
| 6 | 24,681 / 254 / 23,973 | 4.927 s | 用库存结果引用请求创建“Hoymiles 有效产品（正数库存部分）”List View，仍因事务中止失败。|
| 7 | 24,982 / 171 / 24,678 | 3.966 s | 返回失败说明：无法把订单产品与正库存产品合并去重，因此没有给出部分视图链接。|

请求累计 API 等待时间 40.295 秒；工具执行累计 12.908 秒；Runtime 墙钟总耗时 55.301 秒。请求输入从 21,920 增至 24,982 Tokens，后续请求的历史上下文持续累加；其中缓存输入累计 140,142 Tokens。未从本次 Runtime 记录取得美元费用，故不估算费用。

## Function Calling 完整链路

| 序号 | 对应请求 | 工具及关键参数 | 实际结果 / 耗时 |
|---:|---:|---|---|
| 1 | 1 | `search_records`: `world.depot.inbound.order.products.pallet`，项目货主名称 `= Hoymiles`、Inbound、未取消、有效产品，`result_field=product_id` | 成功；source/result 0/0；65 ms。|
| 2 | 1 | `search_records`: `world.depot.outbound.order.product`，项目货主名称 `= Hoymiles`、Outbound、未取消、有效产品 | 成功；0/0；14 ms。|
| 3 | 1 | `search_records`: `stock.quant`，`quantity > 0`、有效产品，`result_field=product_id` | 成功；251,760 条源库存行留在本地，返回 1,252 个产品结果；12,778 ms。模型只收到本地 `result_ref`、模型名和数量摘要，没有完整记录或 ID 列表。|
| 4 | 2 | 入库明细，项目货主名称 `ilike Hoymiles` | 失败；`UndefinedColumn: column world_depot_inbound_order_products_pallet.serial_number does not exist`；41 ms。|
| 5 | 2 | 出库明细，项目货主名称 `ilike Hoymiles` | 失败；`InFailedSqlTransaction`；3 ms。|
| 6–10 | 3 | 5 次 `describe_model`，字段涉及入库托盘/产品/订单及出库产品/订单 | 全部 `InFailedSqlTransaction`；各 0–1 ms。|
| 11 | 4 | 出库产品，条件调整为 `outbound_order_id.owner.name ilike Hoymiles` | `InFailedSqlTransaction`；2 ms。|
| 12 | 5 | 出库产品，条件再调整为 `outbound_order_id.owner ilike Hoymiles` | `InFailedSqlTransaction`；1 ms。|
| 13 | 6 | `create_view`，引用 `d217336644964d258db49ebc48476a6d`，请求 8 个产品字段及编码升序 | `InFailedSqlTransaction`；1 ms；未创建可访问 Action/View URL。|

成功 3 次，失败 10 次。完整逐次参数、返回、原始异常及计时见 [`runtime-trace.json`](runtime-trace.json)。

## 错误原因与归类

### 首发环境/Schema 错误

本次远端运行时 Registry 检查显示 `world.depot.inbound.order.products.pallet` 上有已存储的 `serial_number` 字段，但数据库表中没有该列。对照当前工作区源码，入库托盘明细模型定义在 [`inbound_order.py`](../../../../../../addons/worlddepot/models/inbound_order.py#L737)，字段列表里没有 `serial_number`；同一文件把 `serial_number` 定义在另一个模型 `world.depot.inbound.order.product.serial.number`（[字段定义](../../../../../../addons/worlddepot/models/inbound_order.py#L806)）。因此，已确认是远端运行时 Registry/数据库与当前核对源码不一致；具体哪个已安装模块或版本把字段扩展到托盘模型，尚未定位。

`serial_number` 是单件序列号/SN，不是条形码。用户要求的产品条形码字段是 `product.product` 上的 `barcode`（Odoo 产品源码：[product_product.py](../../../../../../odoo/addons/product/models/product_product.py#L44)）。本次 Function Calling 参数没有请求 `serial_number`。`search_records(result_mode="local", result_field="product_id")` 在托盘模型执行搜索并投影产品关联（[读取路径](../../../../../wd_agent/models/agent_runtime.py#L632)）；返回记录触发 ORM 读取时，SQL 预取包含了这个 Registry 中的异常字段，才报缺列。首次 `=` 搜索返回空集，没有触发同样的记录读取；改成 `ilike` 后在取回记录阶段触发错误。

这属于测试环境运行时 Registry、数据库 Schema 与当前源码之间的不一致，不是 `barcode`/`serial_number` 混淆导致的查询参数错误，也不是权限拒绝；同样不能用该错误判断客户名称条件的数据匹配结果。

### 可复现 Runtime 事务隔离缺陷

`agent_runtime.py` 的工具异常分支捕获异常并生成工具错误，但未使用 Savepoint 回滚当前 PostgreSQL 事务。因此第一次 `UndefinedColumn` 后事务保持 aborted，后面 9 次工具调用即使业务参数不同也只能收到 `InFailedSqlTransaction`。源代码位置：[`agent_runtime.py`](../../../../../wd_agent/models/agent_runtime.py#L255)。

错误映射 `_tool_error` 对普通数据库异常只向模型给出通用 `tool_failed` 和异常类型，不返回具体缺失列信息，位置：[`agent_runtime.py`](../../../../../wd_agent/models/agent_runtime.py#L1599)。原始异常仍保存在 Runtime 诊断日志里。

Runtime 最后发出了失败说明，但 Controller 在 `main.py` 第 176 行创建 Assistant 消息时连接已处于 aborted 状态；外层捕获后在第 219 行 rollback，浏览器没有收到已保存的最终消息。位置：[`main.py`](../../../../../wd_agent/controllers/main.py#L176)。数据库中仅残留空 Thread，无 PVT 用户/Assistant Message。最终截图见 [`final-screen.png`](final-screen.png)。

分类：首发问题是 **测试库与加载 Registry 的工程/Schema 不一致**；其余级联失败及消息未保存是 **Runtime 数据库异常后未隔离事务的工程缺陷**。模型后续重复探索发生在它只收到通用工具失败信息之后。当前没有证据可判定用户业务范围是否正确。

## 调用链路效率分析

- **必要且有效：** 首轮并行发起入库、出库和库存搜索，数据量留在 Odoo 本地，符合不向模型传全量数据的要求。库存读取耗时 12.778 秒，占工具累计时间约 99%。
- **零结果但非错误：** 两个首轮订单搜索确实各返回 0；它们使用 `=`。用户在 Run 后补充希望按“客户名称包含 Hoymiles”筛选，实际原始任务没有明确“包含”语义。第二个请求改用 `ilike` 后没能完成，故 0 行不构成数据正确性结论。
- **重复/无效调用：** 首发 SQL 异常后，5 个模型描述、3 次后续搜索及 1 次 View 创建都处于事务已中止状态，不能产生新信息；这是级联失效。`describe_model` 还重新描述了 Mapping 已涉及的模型，但它们是模型收到不充分错误后主动探索。
- **继续请求原因：** 每轮 Responses 都在消费先前工具失败反馈，尝试调整关联路径并试图交付正库存部分视图；然而工具连接本身已不能执行 SQL。
- **知识加载效果：** 两个手工订单 Skill 和 Auto 的 Stock Skill 均加载，订单及库存 Mapping 也在首个请求上下文。当前 Manifest 证明了知识被加载，不代表模型按业务意图选择了正确操作符。
- **性能：** 库存本地全量扫描约 12.8 秒；其余失败工具几乎即时返回。总计 55.3 秒，主要耗时来自模型请求和库存 ORM 查询。
- **可能更短的链路：** 如果首发 SQL 错误被事务隔离，或按项目既有的单次任务规范在首个不可恢复工具错误后停止继续探索，后续 9 个无效工具调用及 5 次额外 Responses 可以避免；此为报告分析，不代表已修改运行策略。

## 交付和验收状态

- List View 链接：**无**。没有 `create_view` 成功，也没有有效 Action URL。
- UI：Runtime 产生了最终失败文本，但控制器未能保存消息；最终浏览器页显示空的新 Thread，见截图。
- 业务数据：**未核对**，用户尚未判断业务结果。
- PVT-02 本次运行：**技术执行失败 / 用户任务 INCOMPLETE**。
- PVT-08：未执行。
- 不修改代码、Prompt、Mapping、Skill、Tool Schema 或数据；不重试本次任务。

## 归档文件

- [`user-prompt.txt`](user-prompt.txt)：实际提交原文。
- [`post-run-clarification.md`](post-run-clarification.md)：Run 后补充的名称包含语义。
- [`runtime-trace.json`](runtime-trace.json)：逐次 Responses 输入/输出、Usage、Function 参数/返回/异常及计时。
- [`manifest.json`](manifest.json)：本 Run 实际知识清单。
- [`execution-summary.json`](execution-summary.json)：机器可读的统计摘要。
- [`before-send.png`](before-send.png)、[`after-send.png`](after-send.png)、[`final-screen.png`](final-screen.png)：真实 UI 状态截图。
