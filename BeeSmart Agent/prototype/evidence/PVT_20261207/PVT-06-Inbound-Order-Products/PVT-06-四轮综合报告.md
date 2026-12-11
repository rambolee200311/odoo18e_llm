# PVT-06：入库订单产品明细——四轮综合验证报告

日期：2026-12-07（Asia/Shanghai）  
数据库：`odoo18e_llm`；模型：GPT-6 Luna  

## 综合结论

第四轮成功创建并通过真实浏览器打开 Odoo 原生 List View：[/odoo/action-998](http://127.0.0.1:8091/odoo/action-998)。Agent 的工具返回本地筛选结果为 40 张订单、51 条托盘产品明细；这个数字仅是 ORM/工具执行摘要，不是独立 Oracle 核对。视图包含订单、托盘组、托盘号、产品、数量五列。数量仍是单托数量，没有乘托盘组数量；客户参考号、订单日期、独立产品编码、计量单位没有作为列交付；最终排序也未达到用户要求。因此第四轮仍未完整满足任务。

四轮共同表现：Inbound Mapping/Skill 已在首个 Responses 输入中加载，Agent 能找到订单、托盘组和产品明细关系；但持续未把“托盘数量 × 单托产品数量”作为逐产品总数量展示。第四轮的额外耗时主要伴随三次排序字段错误、一次本地完整结果查询和三次 `create_view` 尝试。最终成功来自放弃跨关系排序字段，代价是没有按指定顺序排序。

没有对业务记录集合或字段值进行 Oracle 核查，业务正确性由用户打开视图判断。

## 四轮条件与结果比较

| 轮次 | 任务变化 | Responses / 工具调用 | 工具失败 | 总耗时 | 输入 / 输出 Token | List View 结果 |
|---|---|---:|---:|---:|---:|---|
| 第1轮 | 2026年11月；未在任务文字中写出乘法公式 | 3 / 5 | 0 | 22.951 秒 | 54,276 / 1,813 | 未创建 View；元数据探索后结束 |
| 第2轮 | 仍为2026年11月；提示词明确“托盘数量×单托数量” | 5 / 4 | 1 | 36.930 秒 | 91,283 / 2,532 | Action 996；三列，显示单托数量；排序字段第一次报错后改用直接字段 |
| 第3轮 | 改为2026年8月；保留乘法公式 | 4 / 6 | 0 | 30.967 秒 | 72,469 / 1,998 | Action 997；五列，仍显示单托数量；排序未完整满足 |
| 第4轮 | 改为2026年9月；客户改为“名称包含 Hoymiles”；保留乘法公式 | 8 / 10 | 3 | 50.201 秒 | 152,041 / 3,039 | Action 998；五列，返回 51 条本地结果摘要，数量仍未计算，排序降级 |
| 合计 | 日期及任务表述跨轮变化，不能视为只改变单一变量的对照实验 | **20 / 25** | **4** | **141.049 秒** | **370,069 / 9,382** |

缓存输入 Token 是输入 Token 的子集：四轮缓存输入合计 **291,006**，不应再加到输入 Token 总数。各轮的详细原始 Trace： [第1轮](gpt-6-luna/round-01/runtime-trace.json)、[第2轮](gpt-6-luna/round-02/runtime-trace.json)、[第3轮](gpt-6-luna/round-03/runtime-trace.json)、[第4轮](gpt-6-luna/round-04/runtime-trace.json)。

### 各轮执行链路摘要

- **第1轮，Thread 53：** 5次 `describe_model`，检查产品子行、托盘组、订单、展开明细及字段；最后对展开明细模型请求不存在的订单/单位等直接字段，返回空字段列表。没有 `discover_models`、`search_records` 或 `create_view`，Agent 未交付链接。
- **第2轮，Thread 54：** 2次 `describe_model` 后调用 `create_view`。第一次排序含关系路径，工具报无效 `order`；第二次删除跨关系排序，仅按直接字段排序，创建 Action 996。没有调用 `search_records`。
- **第3轮，Thread 55：** `discover_models` 把自然语言整句送入模型目录搜索，返回0模型；随后调用4次 `describe_model` 和1次 `create_view`，创建 Action 997。0模型是模型名称搜索结果，并不表示没有入库模型。
- **第4轮，Thread 56：** 首个请求加载四套 Mapping 和 Inbound/Stock Skills；随后描述模型、尝试查询/排序、在本地筛选订单并映射为产品子行，最终创建 Action 998。详细逐请求和逐工具记录见下文与 Trace。

## 第四轮原始用户任务

> 查询 名称包含Hoymiles的 客户 2026 年 9 月份已确认的正常入库订单的产品明细，以订单日期为准。  
> 显示入库订单号、客户参考号、订单日期、托盘号、产品编码、产品名称、产品实际订单数量及计量单位。注意产品数量=托盘数量*单个托盘上的产品数量  
> 按订单日期、订单号、托盘号及产品编码升序排列。  
> 返回可直接打开的 List View 链接。

使用真实 Odoo Agent UI 的新 Thread 提交一次，没有追加技术提示或人工修改。模型由实际 Runtime 诊断日志确认为 `gpt-6-luna`。Thread 56，消息 84，Run ID `fb9f7cc109864ab3a16fc001c6390f1b`。

### 实际知识加载

首个 Responses 输入正文 34,729 字符。逐字核验确认加载：

- Mapping：Contact、Inbound Order、Product、Stock。
- Skill：Inbound Order、Stock。
- 未加载：Project Mapping、Outbound Order Mapping、Project Skill、Outbound Order Skill。

文件 SHA-256 与首请求匹配情况见 [knowledge-load-check.json](gpt-6-luna/round-04/knowledge-load-check.json)。

### 第四轮执行统计

| 指标 | 实际值 |
|---|---:|
| Responses 请求 | 8 |
| Function Calling | 10（成功7，失败3）|
| API 请求耗时合计 | 48.926 秒 |
| 本地工具耗时合计 | 0.108 秒 |
| Runtime 总耗时 | 50.201 秒 |
| Odoo UI 从点击 Send 至最终回复 | 56.342 秒 |
| 输入 Token | 152,041（缓存输入 131,459，已包含在输入中）|
| 输出 Token | 3,039 |
| 输入+输出 Token | 155,080 |

### 逐次 Responses 请求与后续动作

| # | 输入 / 缓存 / 输出 Token | API耗时 | 模型发出的工具调用或可见输出 |
|---:|---:|---:|---|
| 1 | 17,031 / 0 / 173 | 5.838秒 | `describe_model` 查询托盘产品子行及其父关系、产品、数量、托盘号等候选字段。|
| 2 | 17,410 / 17,028 / 207 | 4.558秒 | 并行4次 `describe_model`：托盘组、订单、产品；另对托盘产品子行请求 `fields=["__all__"]`，返回空字段列表。|
| 3 | 18,168 / 17,407 / 1,054 | 9.706秒 | 首次 `create_view`；查询范围用 `owner.name ilike Hoymiles`、9月订单日期、正常入库和已确认；排序使用 `inbound_order_product_id.pallet_no`，工具报该字段路径无效。|
| 4 | 19,245 / 18,165 / 253 | 5.490秒 | `search_records` 在同一托盘产品子行模型上尝试相同的排序字段，仍报无效字段。|
| 5 | 19,521 / 19,242 / 309 | 5.360秒 | 改为本地 ORM 查询订单，再用 `result_field=inbound_order_product_ids.inbound_order_product_pallet_ids` 投影到托盘产品子行。工具只返回 `result_ref`、40张源订单及51条子行的计数，没有返回行数据。|
| 6 | 19,895 / 19,518 / 292 | 6.020秒 | `create_view` 通过 `result_ref` 创建视图，仍使用关系路径排序，再次收到同一无效字段错误。|
| 7 | 20,210 / 19,892 / 236 | 5.311秒 | 将排序降级为 `inbound_order_id, inbound_order_product_id, product_id` 等直接字段，`create_view` 成功，返回 Action 998。|
| 8 | 20,561 / 20,207 / 515 | 6.643秒 | 无工具调用；返回 Action 链接，并说明实际总数量、字段及排序仍不满足要求。|

### 第四轮 Function Calling 参数与结果

| # | 工具 | 参数 / 目的 | 结果 / 耗时 |
|---:|---|---|---|
| 1 | `describe_model` | 托盘产品子行候选字段 | 返回 `inbound_order_product_id`、`product_id`、`quantity`、`inbound_order_id`、`pallet_no` 等字段元数据；1ms。|
| 2 | `describe_model` | 托盘组：`pallet_no, pallets, inbound_order_id` | 返回订单关系、托盘号、托盘数量；4ms。|
| 3 | `describe_model` | 入库订单：`billno, reference, date, owner, project, type, state` | 返回订单号、参考号、日期、客户/项目关系、类型及状态；10ms。|
| 4 | `describe_model` | 产品：`default_code, name, uom_id` | 返回产品编码、名称及计量单位；9ms。|
| 5 | `describe_model` | 托盘产品子行：`fields=["__all__"]` | 返回 `fields=[]`；它没有枚举全部字段，只查了名为 `__all__` 的候选。0ms。|
| 6 | `create_view` | 子行模型，Hoymiles `ilike`、2026-09日期、类型 inbound、state confirm；关联字段排序 | 失败：`Invalid field 'inbound_order_product_id.pallet_no' on model 'world.depot.inbound.order.products.pallet'`；5ms。|
| 7 | `search_records` | 同一子行查询与无效排序 | 失败：同一 `Invalid field`；25ms。|
| 8 | `search_records` | 订单模型上过滤 `owner.name ilike Hoymiles`、日期、类型、状态；本地 `result_mode=local`，关联到托盘产品子行 | 成功：仅返回运行期 `result_ref`、40张订单与51条子行计数；13ms。|
| 9 | `create_view` | 用本地 `result_ref` 建视图，仍传入失败的关系路径排序 | 失败：同一 `Invalid field`；1ms。|
| 10 | `create_view` | 使用同一 `result_ref`，字段 `inbound_order_id, inbound_order_product_id, pallet_no, product_id, quantity`；排序改为直接模型字段 | 成功：Action 998 / View 3449，返回 `/odoo/action-998`、计数51；40ms。|

### 浏览器交付检查与业务核查边界

点击 Agent 返回的 `/odoo/action-998` 后，真实浏览器成功打开该 Odoo 页面。可见列头为 `Inbound Order`、`Inbound Order Pallet`、`Pallet No`、`Product`、`Quantity`。没有逐条对照业务记录、确认客户订单集合或核验任何字段值。浏览器快照为读取列头也包含了页面行文本；本报告不引用这些行值，也没有将其与独立标准比较。

Agent 的最终回复称共51条明细，并清楚提示：`Quantity` 仍是单托数量，不是乘以托盘数后的实际订单总量；客户参考号、订单日期、独立产品编码、单位未作为列；最终排序也没有按指定的日期、订单号、托盘号和产品编码完成。业务正确性由用户判断。

### 第四轮链路分析

1. **客户模糊匹配：** 这轮提示词明确“名称包含 Hoymiles”，Agent 使用 `owner.name ilike "Hoymiles"`，与本轮文字相符；订单日期、类型和状态筛选也传入了 ORM。
2. **本地数据处理：** 最终成功链路在 Odoo 本地按订单查询并映射到托盘产品子行，返回 `result_ref` 与计数，没有把完整业务数据或 ID 列表交给模型。
3. **排序错误导致重复请求：** 第3、4、6次 Responses 后的工具调用都传入不被当前排序校验支持的关系路径。模型在错误后继续尝试；最终省略具体日期/订单号/托盘号/编码排序字段，才成功创建 Action。
4. **数量字段仍停留在源子行：** 最终 List View 直接展示子行 `quantity`，没有将父托盘组的 `pallets` 乘进数量。Skill 的算术说明并没有变成运行时计算字段。
5. **字段粒度与展示限制：** 描述过订单、产品和托盘组元数据，但创建视图时最终仍选用托盘子行模型的直接字段；订单参考号、日期、产品编码与单位没有成为独立列。
6. **结果质量：** 链接可打开、筛选结果计数由工具返回；用户任务的数量口径、完整字段及排序仍失败。没有独立 Oracle，不对业务数据正确性作结论。
7. **不受控因素：** 四轮月份和提示词不同；第4轮还将客户语义改成“名称包含”。因此四轮Token、耗时和任务完成差异只能作为观察，不能归因于单一变量。

## 原始证据文件

- 第4轮：[runtime-trace.json](gpt-6-luna/round-04/runtime-trace.json)、[execution-summary.json](gpt-6-luna/round-04/execution-summary.json)、[knowledge-load-check.json](gpt-6-luna/round-04/knowledge-load-check.json)、[用户提示词](gpt-6-luna/round-04/user_prompt.txt)。
- 第4轮截图：[提交前](gpt-6-luna/round-04/before-send.jpg)、[Agent最终回复](gpt-6-luna/round-04/final-response.jpg)、[List View已打开](gpt-6-luna/round-04/list-view-opened.jpg)。
- 前三轮：[第1轮报告](gpt-6-luna/round-01/report.md)、[第2轮报告](gpt-6-luna/round-02/report.md)、[第3轮报告](gpt-6-luna/round-03/report.md)。

本轮仅完成第四轮并归档四轮报告；没有修改代码、Mapping、Skill、Prompt、Runtime 或 Tool Schema，没有重新提交任务，也没有进入 PVT-07。
