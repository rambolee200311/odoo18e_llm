# PVT-07 第二轮执行报告：出库订单产品明细

## 结果

Agent 在真实 Odoo Agent UI 的新 Thread 中单次完成任务，使用了本地结果投影路径，并交付可打开的原生 List View：

**[打开 PVT-07 第二轮 List View](http://127.0.0.1:8091/odoo/action-1067)**

Agent 与 `create_view` 返回的结果行数均为 **306**。浏览器确认该链接打开了 Odoo 页面，标题为“[BeeSmart Agent Action] 2 Hoymiles 2026年9月已确认正常出库产品明细”。这里只确认链接和页面可用；没有核对记录集合或字段值，业务正确性由用户检查。

## 环境与约束

- 数据库：`odoo18e_llm`；真实 Odoo Agent Runtime 与真实浏览器。
- `wd_agent`：`18.0.1.0.7`；本轮 Runtime 文件 SHA-256：`2acacab68049de02e3d22be6cb19d7f0a8acc5f4f90ace6d9c2f0f9b76b0c639`。
- 模型：GPT-6 Luna (`gpt-6-luna`)；新 Thread `6692`，消息 `96`，Run `ef56f42fbacf46e289f1841ac37c0bae`。
- 原始任务：见 [`user_prompt.txt`](user_prompt.txt)，与第一轮任务一致；新 Thread 仅提交一次，无补充提示、人工干预或模型重试。
- 首个 Responses 请求实际加载 Contact、Product、Outbound Order 三套 Mapping，以及 Outbound Order Skill。没有独立 Project Mapping 或 Project Skill。完整首请求输入和后续请求内容见 [`runtime-trace.json`](runtime-trace.json)。
- 本轮没有修改代码、Prompt、Mapping 或 Skill。

## 逐次 Responses 链路

| 请求 | 模型收到的输入 | 模型输出/工具动作 | Token（输入/输出/缓存） | 请求耗时 |
| --- | --- | --- | ---: | ---: |
| 1 | 原始任务、ERP 页面元数据上下文、相关 Mapping/Skill、Runtime 指令及工具定义。 | `describe_model`：查询 `world.depot.outbound.order.product` 的 `outbound_order_id`、`product_id`、`quantity`。 | 6,063 / 170 / 6,060 | 5.010 秒 |
| 2 | 第一次模型元数据结果。 | 并行调用两个 `describe_model`：查询 `product.product` 的编码、名称、单位、模板关系；查询 `world.depot.outbound.order` 的订单号、客户参考、日期、收货公司、送货国家、类型、状态和货主。 | 6,356 / 128 / 6,060 | 4.010 秒 |
| 3 | 两个元数据调用结果。 | `search_records` 以 `result_mode="local"` 查询出库产品行，生成九列投影并在 Odoo 本地物化结果集。 | 6,946 / 840 / 6,353 | 7.218 秒 |
| 4 | 本地结果集引用、列结构和计数等技术摘要；没有完整记录或 ID。 | `create_view` 使用 `result_ref` 创建 List View，排序为订单日期、订单号、产品编码升序。返回 Action `1067`、View `3522`、Search View `3523`，行数 306。 | 8,287 / 165 / 6,943 | 4.592 秒 |
| 5 | 创建视图的元数据结果。 | 模型答复交付链接及筛选/排序摘要。 | 8,631 / 76 / 8,284 | 3.080 秒 |

**总计：** 5 次 Responses，5 次 Function Calling；输入 Token **36,283**、输出 Token **1,379**、缓存输入 **33,700**。模型请求耗时合计 **23.910 秒**；本地工具执行耗时合计 **223 毫秒**；Runtime 总耗时 **26.476 秒**，从点击发送到任务完成约 **27.273 秒**。完整诊断事件包含每次请求输入、模型输出、Token、耗时以及工具参数和返回结果，已保存于 `runtime-trace.json`。

## Function Calling 明细

1. `describe_model` — `world.depot.outbound.order.product`：确认订单、产品关联及数量字段，4 ms。
2. `describe_model` — `product.product`：确认产品编码、名称、计量单位和模板关系，12 ms。
3. `describe_model` — `world.depot.outbound.order`：确认订单字段及业务状态选项，15 ms。
4. `search_records` — 本地结果模式，144 ms。Domain 使用 `outbound_order_id.owner.name ilike Hoymiles`、订单日期 `2026-09-01` 至 `2026-10-01`、`type=outbound`、`state=confirm`。按源记录 `id asc` 稳定读取；投影九列：出库订单号、客户参考号、订单日期、收货公司、送货国家、产品编码、产品名称、订单数量、计量单位。返回 `source_count=306`、`result_count=306`、1 批、`result_ref=aecd2eaa6f394e0b92fa1d39d83fa32c`。
5. `create_view` — 48 ms。使用同一 `result_ref` 展示九列，并按 `order_date`、`order_no`、`product_code` 升序。返回 `/odoo/action-1067`。

本地查询结果保持在 Odoo 中；模型只收到结果引用、逻辑列结构、数量及耗时等摘要，没有收到完整业务行或记录 ID 列表。

## 工具路径与错误恢复分析

第二轮与第一轮的明显差异是工具路径：第一轮在元数据探索后把关联字段作为点路径传给直接模型 `create_view`，触发字段路径不支持的错误；Runtime 将它误映射成 `access_denied`，Agent 未纠正并结束任务。第二轮在元数据探索后，直接使用 `search_records(result_mode="local", columns)` 投影关联字段，随后以 `result_ref` 调用 `create_view`，任务完成并交付链接。

本轮没有产生工具错误，也没有触发新加入的 `unsupported_relation_path` 错误。因此，本轮证明了 Agent 在这次运行中选择并完成了本地结果集路径，但**没有验证 Agent 收到结构化技术错误后的自主纠错能力**。也不能仅凭两次随机模型执行，将路径变化归因于某一项单独代码改动。

## 与第一轮对照

| 指标 | 第一轮 | 第二轮 |
| --- | ---: | ---: |
| `wd_agent` 版本 | 18.0.1.0.6 | 18.0.1.0.7 |
| Responses 请求 | 4 | 5 |
| Function Calling | 5 | 5 |
| 工具路径 | 4 次 `describe_model` + 直接 `create_view` 失败 | 3 次 `describe_model` + 本地 `search_records` + `create_view(result_ref)` 成功 |
| 输入 Token | 26,625 | 36,283 |
| 输出 Token | 958 | 1,379 |
| 缓存输入 Token | 19,266 | 33,700 |
| Runtime 执行时间 | 21.257 秒 | 26.476 秒 |
| 本地查询结果 | 未查询 | 306 条，留在 Odoo 本地 |
| 交付 | 无 List View 链接 | Action 1067 链接，真实浏览器已打开 |
| 错误处理观察 | 收到误导性的 `access_denied` 后停止 | 未发生技术错误；自主错误恢复未被触发 |

第二轮多 1 次 Responses，但 Function Calling 总次数不变；模型少调用了一次重复字段探索，并增加了本地查询和结果视图交付。Token 和耗时高于第一轮，换来了成功的技术交付。记录数 306 只记录工具结果，不构成独立 Oracle 或业务正确性判定。

## 证据清单

- [`user_prompt.txt`](user_prompt.txt)：实际提交原文。
- [`runtime-trace.json`](runtime-trace.json)：完整脱敏 Runtime 诊断事件。
- [`execution-summary.json`](execution-summary.json)：模型、计数、耗时、Token、版本和 Run 标识。
- [`browser-summary.json`](browser-summary.json)：真实 UI 最终答复及链接打开结果。
- `new-thread-empty.png`、`before-send.png`、`final-response.png`、`list-view-opened.png`：真实浏览器截图。

## 用户验收与关闭

执行报告提交后，用户确认第二轮技术交付通过，并确认业务数据、列展示及排序正确。PVT-07 正式判定 **PASS** 并关闭，确认日期为 2026-12-08（Asia/Shanghai）。此确认是用户的业务验收结论；执行期间未由产品 Runtime 或开发测试代码核对业务数据。

**状态：PVT-07 PASS，已关闭。未执行 PVT-08。**
