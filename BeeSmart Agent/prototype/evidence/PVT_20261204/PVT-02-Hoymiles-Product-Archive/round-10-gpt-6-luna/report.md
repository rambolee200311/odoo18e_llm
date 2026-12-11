# PVT-02 第十轮独立执行报告：不加载 Business Skill

日期：2026-12-04（Asia/Shanghai）  
数据库：`odoo18e_llm`  
新 Thread：`42`；Message：`56`；Run：`85bd9922a213485983fb1de2cbabc095`  
模型：`gpt-6-luna`  

## 结果

Agent 创建了 Action 979，真实浏览器成功打开原生 List View，页面分页显示 `1–80 / 1023`，列为 Internal Reference、Name、Product Category、Unit of Measure、Barcode、Weight、Volume、HS Code。

**用户判定：部分失败，返回的数据大部分不是 Hoymiles 项目的。** 本轮未读取或核对业务行值；此结果按用户判断记录。第九轮视图报告129条，本轮报告1,023条，增加894条。本轮结果数不表示数据正确。

Agent 最终回复称已按 Hoymiles 关联项目、未取消订单和正库存范围生成视图。实际工具参数与这段描述有差异，见下方调用链路。

Agent 回复原文：

> [打开 Hoymiles 有效产品 List View](/odoo/action-979)
>
> 列表已去重，按产品编码升序排列，并显示产品编码、名称、类别、计量单位、条形码、重量、体积和 HS Code。范围按项目客户关联到 Hoymiles、排除已取消订单，并包含订单产品行及入库托盘子行；正库存按所有内部库位的现存数量大于 0 判断。仅显示有效产品。

## 对照条件与单变量确认

- 用户任务与第九轮完全相同，逐字一致；新建 Odoo Thread。
- 模型、模型参数、System Prompt、Tool Schema 和 Mapping 内容均与第九轮相同。请求日志核对结果：System Prompt、Tool Schema、原始任务文本相同；输出上限12,000 Token、超时180秒、API 自动重试0次，模型为 GPT-6 Luna。
- 首个 Responses 输入载入相同的五套 Mapping，顺序为 `contact.md`、`product.md`、`inbound_order.md`、`stock.md`、`outbound_order.md`。没有加载入库、出库两份 Skill；首个请求中没有 Skill 区块或 Skill 正文。
- 为本轮仅暂时将两份 `SKILL.md` 文件改名，Runtime 按原路径读取时无法加载。任务结束后已恢复文件；两份 Skill、Runtime 和六套 Mapping 的文件哈希均与本轮开始前一致，没有遗留临时文件。
- 没有追加技术提示、人工介入模型执行、重试或切换模型。一次提交后任务自然完成。

## 总体指标

| 指标 | 第九轮（有 Skill） | 第十轮（无 Skill） | 变化 |
|---|---:|---:|---:|
| 总耗时 | 46.166 秒 | 53.466 秒 | +7.300 秒（+15.8%） |
| Responses 请求 | 6 | 7 | +1（+16.7%） |
| Function Calling | 16 | 20 | +4（+25.0%） |
| 输入 Token | 52,038 | 44,078 | -7,960（-15.3%） |
| 输出 Token | 3,047 | 2,663 | -384（-12.6%） |
| 缓存输入 Token | 41,117 | 35,877 | -5,240（-12.7%） |
| Search 业务行返回给模型 | 20 | 0 | -20 |
| Local 模式各调用 source_count 之和 | 124,072 | 362,234 | +238,162（约2.92倍） |
| View | Action 978，129条 | Action 979，1,023条 | +894条 |
| 用户业务判定 | 第九轮未做独立核对 | **部分失败：大部分数据不是 Hoymiles 项目** | 第十轮由用户判定 |

`Local source_count` 是各次查询的调用计数直接相加，跨调用可能重复，不能当作唯一记录数。本轮所有 `search_records` 都使用 `result_mode="local"`，模型只接收引用和计数，没有完整业务记录或 ID 列表进入上下文。第九轮有一次 sample 查询将20条记录值送入模型，第十轮没有 sample 行。

## 逐次 Responses 链路

| Req | API 耗时 | 输入 / 输出 / 缓存 Token | 本次输出的 Function Calling | 当次之后的可见进展 |
|---:|---:|---:|---|---|
| 1 | 7.366s | 3,130 / 456 / 0 | `describe_model` ×9 | 探索入库单、订单行、托盘子行、出库单及出库行、项目、库存、产品和模板字段；请求输入含五套 Mapping、无 Skill。|
| 2 | 8.006s | 4,993 / 694 / 3,127 | `search_records` ×4 | 本地搜索入库产品行、入库托盘、出库产品行和正数库存；模型随后追加探索出库包装关系及库存库位。|
| 3 | 7.292s | 5,908 / 510 / 4,990 | `describe_model` ×3 | 获取出库包装信息、包装产品、库位用法关系；随后查询包装产品和内部库位库存。|
| 4 | 5.690s | 6,861 / 228 / 5,905 | `search_records` ×2 | 包装产品查询为0；内部库位正数库存得到本地引用，模型之后补查产品模板字段。|
| 5 | 5.949s | 7,198 / 391 / 6,858 | `describe_model` ×1 | 补查产品类别、HS Code、单位及模板字段，随后创建 View。|
| 6 | 5.298s | 7,805 / 276 / 7,195 | `create_view` ×1 | 使用5个本地引用创建 Action 979，工具报告1,023条。|
| 7 | 5.036s | 8,183 / 108 / 7,802 | 无 | 根据已创建的链接结束任务。|

**为什么继续请求（只依据可观察的工具结果）：** 首轮元数据返回后，模型执行四个本地查询；这些查询给出零结果、子行产品计数和库存计数。之后模型探索包装层级和库位类型，又进行了两条本地查询；得到结果后补查显示字段，最后创建 List View 并回复。没有 `discover_models`，也没有工具失败。

## Function Calling 逐次记录

模型字段描述的结果只列可见字段与关系；本地查询返回仅列源行数和投影目标数。完整结构化参数和输出见 [`execution.json`](execution.json)，其中临时结果引用已别名化。

| FC | Req | 工具及参数 / 查询范围 | 返回摘要 | 耗时 |
|---:|---:|---|---|---:|
| 1 | 1 | `describe_model`: `world.depot.inbound.order`；请求 `project, state, order_type, inbound_order_product_ids` | 返回 `project, state, inbound_order_product_ids` | 22ms |
| 2 | 1 | `describe_model`: `world.depot.inbound.order.product`；请求 `inbound_order_id, product_id, inbound_order_product_pallet_ids` | 返回三项关系字段 | 3ms |
| 3 | 1 | `describe_model`: `world.depot.inbound.order.products.pallet`；请求订单产品行及产品字段 | 返回 `inbound_order_product_id, product_id` | 2ms |
| 4 | 1 | `describe_model`: `world.depot.outbound.order`；请求项目、状态、类型及产品行关系 | 返回 `project, state, outbound_order_product_ids` | 7ms |
| 5 | 1 | `describe_model`: `world.depot.outbound.order.product`；请求订单及产品字段 | 返回两项关系字段 | 4ms |
| 6 | 1 | `describe_model`: `project.project`；请求 `owner, partner_id, name` | 返回三字段；`owner` 和 `partner_id` 均为 `res.partner` 关系 | 9ms |
| 7 | 1 | `describe_model`: `stock.quant`；请求产品、数量、库位 | 返回三字段 | 4ms |
| 8 | 1 | `describe_model`: `product.product`；请求 active、编码、名称、模板、条码、重量、体积、单位 | 返回八个可读字段 | 1ms |
| 9 | 1 | `describe_model`: `product.template`；请求类别、单位、HS Code、重量、体积及 active | 返回六个可读字段 | 1ms |
| 10 | 2 | `search_records` local：入库产品行，`inbound_order_id.state != cancel`、`inbound_order_id.project.partner_id.name ilike Hoymiles`、产品非空；投影 `product_id` | 0源行、0产品 | 33ms |
| 11 | 2 | `search_records` local：入库托盘子行，父订单状态非 cancel、项目 `partner_id.name ilike Hoymiles`、产品非空；投影 `product_id` | 848源行、127产品 | 39ms |
| 12 | 2 | `search_records` local：出库产品行，订单状态非 cancel、项目 `partner_id.name ilike Hoymiles`；投影 `product_id` | 2,951源行、116产品 | 70ms |
| 13 | 2 | `search_records` local：`stock.quant`，条件仅 `quantity > 0`；投影 `product_id` | 251,763源行、1,252产品；本引用未传入最终 `create_view` | 5,621ms |
| 14 | 3 | `describe_model`: `world.depot.outbound.order.pack.info`；请求出库单和包装产品关系 | 返回两项关系字段 | 11ms |
| 15 | 3 | `describe_model`: `world.depot.outbound.order.pack.product`；请求包装信息及产品关系 | 返回两项关系字段 | 3ms |
| 16 | 3 | `describe_model`: `stock.location`；请求 `usage` | 返回库位用途选择字段 | 8ms |
| 17 | 4 | `search_records` local：出库包装产品；订单状态非 cancel、项目 `partner_id.name ilike Hoymiles`；投影 `product_id` | 0源行、0产品 | 22ms |
| 18 | 4 | `search_records` local：`stock.quant`，`quantity > 0` 且 `location_id.usage = internal`；投影 `product_id` | 106,672源行、963产品 | 140ms |
| 19 | 5 | `describe_model`: `product.product`；补查 `categ_id, hs_code, uom_id, product_tmpl_id, weight, volume` | 返回六个字段 | 2ms |
| 20 | 6 | `create_view`：`product.product`，Domain `active = true`，8个用户要求字段，按 `default_code asc`，合并5个引用 | 创建 Action 979，工具报告1,023条；返回 `/odoo/action-979`，最终顺序 `default_code asc, id asc` | 84ms |

## 与用户判定相关的可见链路

- 第九轮两份 Skill 提供了以 `project.owner.name` 判断订单项目客户归属的说明；第十轮首个请求确认未加载 Skill。第十轮三次订单产品查询均使用 `project.partner_id.name ilike Hoymiles`。本报告只记录查询参数和用户的部分失败判断，不独立判定关联业务字段。
- 第十轮两次库存查询分别只用 `quantity > 0`，以及 `quantity > 0 AND location_id.usage = internal`，均未包含客户/货主条件。后一次库存引用被传入最终 View；前一次全库正数库存查询的引用没有传入最终 `create_view`。
- 工具参数可见的订单查询条件主要是状态不为 `cancel`；未见对 `order_type` 的筛选。最终回答称涵盖未取消的 Hoymiles 订单，但实际参数使用的是项目 `partner_id` 路径。
- 以上是工具输入与用户反馈之间的可观察差异，不是对列表记录的复核；没有读取行值或运行独立 Oracle。单次对照不能证明没有 Skill 是失败的唯一原因。

## 浏览器交付

实际浏览器从 Agent 返回的 Action 链接打开 `http://localhost:8091/odoo/action-979` 成功。第一次按预期英文标签定位链接未匹配；重新读取页面快照确认实际可访问标签后点击一次成功，没有重跑 Agent。页面标题为“Hoymiles 有效产品（订单或正库存）”，分页显示 `1–80 / 1023`，显示八个请求列并按 Internal Reference 升序。没有查看产品行值；业务正确性依用户判断。

截图：[`before-send.png`](before-send.png)、[`final-response.png`](final-response.png)、[`list-view-opened.png`](list-view-opened.png)。

## 文件与证据

- [`execution.json`](execution.json)：7次 Responses 输入、可见输出、Token、耗时、20次工具调用参数和返回摘要；隐藏推理内容不包含在执行报告中，所有记录集字段值均未写入该 JSON，临时结果引用用别名代替。
- [`baseline.json`](baseline.json) 与 [`restore-check.json`](restore-check.json)：执行前配置/文件哈希、模型参数及恢复校验。
- [`browser-summary.json`](browser-summary.json)：只记录页面 URL、列名、分页及用户判断，不含业务行值。
- 原始运行日志在 `debug_logs/odoo_181.log`，权限600。截图及执行证据均设为当前用户可读。

本轮未修改代码、Prompt、Mapping、工具或模型；未运行自动化测试或模块升级。第十轮结束后停止，等待评审。
