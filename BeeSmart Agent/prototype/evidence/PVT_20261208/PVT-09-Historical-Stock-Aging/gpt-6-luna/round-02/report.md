# PVT-09 第二轮：历史库存货龄分析执行报告

- 执行日期：2026-12-08（Asia/Shanghai）
- 结果：Agent 自然完成，创建并返回原生 Odoo List View；业务数据正确性由用户判断，本轮未做独立核对。
- 环境：真实 Odoo 数据库 `odoo18e_llm`、现有 `wd_agent` Agent Runtime、真实 Odoo 浏览器。
- 模型：GPT-6 Luna（`gpt-6-luna`）；Runtime 本轮未切换模型。
- Thread ID：7801；Message ID：104；Run ID：`d530d43b07524f3680b6c930862cc78c`。
- 用户任务：新 Thread 单次提交；没有追加技术提示、人工修改脚本、重试任务或更改代码、Prompt、Mapping、Skill、工具定义。

## 本轮用户任务

> 查询 产品大类名称包含Sunrise 的产品截至 2026 年 11 月 30 日仍在库的托盘及产品库存，并计算截至该日的在库天数。入库当天计为第 1 天，仓内移位不重新计算货龄。显示托盘号、产品编码、产品名称、入库日期、截至该日的库存数量、在库天数及货龄区间。货龄区间为 1–30 天、31–60 天、61–90 天、91–180 天及超过 180 天。按在库天数降序排列。返回可直接打开的 List View 链接。

实际单次提交文本见 [user-prompt.txt](./user-prompt.txt)。

## 结果及真实浏览器确认

Agent 返回链接：[打开 Sunrise 产品货龄 List View](http://127.0.0.1:8091/odoo/action-1081)。

`create_view` 成功创建 Action 1081、View 3544、Search View 3545，结果模型为 `wd.agent.result.row`，工具报告 674 行，并设置 `age_days` 降序。真实浏览器打开 URL `http://127.0.0.1:8091/odoo/action-1081` 成功；页面标题为“[BeeSmart Agent Action] 2 Sunrise产品截至2026-11-30在库托盘货龄”，Pager 显示 `1-80 / 674`。页面列头为：托盘号、产品编码、产品名称、入库日期、截至日库存数量、在库天数、货龄区间。

浏览器证据：[list-view-opened.png](./list-view-opened.png)。这里只确认链接可访问、页面已加载、Pager 与列头；没有核对任何记录值、客户/产品业务范围、历史余额、货龄计算或完整结果排序。业务结果由用户判断。

Agent 的最终回复另说明：货龄优先使用托盘生命周期起始日期，缺失时使用可查到的首次入库内部库位日期；仓内移位不重置货龄；库存数量从当前库存快照结合截止日之后已完成移动回溯；若库存快照的数据日期落后于截止日，未记录的之后变动无法预测。这些是 Agent 对所用方法的说明，不代表独立确认其业务正确。

## 执行指标

- Responses 请求：**9 次**。
- Function Calling：**13 次**：`discover_models` 3、`describe_model` 6（其中 1 次失败）、`search_records` 2、`execute_local_script` 1、`create_view` 1。
- Token：输入 **182,931**；输出 **6,481**；缓存输入 **157,854**（包含于输入 Token）。
- Agent Runtime 端到端：**79.163 秒**（约 11:31:17–11:32:37 Asia/Shanghai）。
- Responses 请求累计耗时：**76.146 秒**；本地 Function 调用累计耗时：**1.302 秒**。
- 本地脚本读取两个结果集：`stock.quant` 674 行 + `stock.move.line` 3,331 行，共 **4,005 行、9 页**；Worker RPC 13 次；脚本报告输出 674 行，执行 225 ms。
- 完整业务数据通过 `result_mode="local"` 留在 Odoo 本地；LLM 收到结果引用、字段 Schema 和工具摘要，没有收到完整行集或全量 ID 列表。

### 每次 Responses 请求

| 请求 | 完成时间（上海） | 耗时 | 输入 Token | 输出 Token | 缓存输入 Token | 后续动作 |
|---:|---:|---:|---:|---:|---:|
| 1 | 11:31:24 | 4494 ms | 17,332 | 106 | 1,174 | discover_models |
| 2 | 11:31:28 | 4654 ms | 17,467 | 64 | 17,329 | discover_models |
| 3 | 11:31:33 | 4661 ms | 17,560 | 213 | 17,464 | describe_model |
| 4 | 11:31:37 | 3867 ms | 17,812 | 52 | 17,557 | discover_models |
| 5 | 11:31:43 | 6275 ms | 17,893 | 375 | 17,809 | describe_model, describe_model, describe_model, describe_model, describe_model |
| 6 | 11:32:03 | 19601 ms | 19,681 | 2,409 | 17,890 | search_records, search_records |
| 7 | 11:32:22 | 18470 ms | 23,040 | 2,528 | 19,678 | execute_local_script |
| 8 | 11:32:27 | 4855 ms | 25,919 | 166 | 23,037 | create_view |
| 9 | 11:32:37 | 9269 ms | 26,227 | 568 | 25,916 | 最终回复 |

## 首次请求实际加载的知识

首个 Responses 输入包含 **3 套 Mapping**：Product、Inbound Order、Stock；包含 **2 份 Skill**：Inbound Order、Stock。没有加载 Contact Mapping，也没有单独 Product Skill。实际完整输入保存在 exchanges 文件第 1 行。

## 逐次调用链路分析

| Function | Responses | 工具及实际动作 | 结果 / 继续请求的可观察原因 |
|---:|---:|---|---|
| F1 | R1 | `discover_models`：查询托盘库存历史、截止日库存、货龄及 Sunrise 分类相关模型。 | 返回 0 个模型；后续仍继续模型/字段探索。 |
| F2 | R2 | `discover_models`：查询库存移动历史、托盘库存与截至日期的货龄相关模型。 | 返回 0 个模型。 |
| F3 | R3 | `describe_model`：尝试描述 `stock.move.line.history.summary` 的全部字段。 | 返回 `invalid_model`；这是模型不可用错误，不是权限拒绝。 |
| F4 | R4 | `discover_models`：再次以历史库存余额、产品/包装/截止日期为线索发现模型。 | 返回 0 个模型。 |
| F5–F9 | R5 | 依次 `describe_model`：`stock.move.line`、`stock.quant.package`、`stock.quant`、`product.product`、`product.category`。 | 返回实际 Registry 字段元数据，随后进入本地数据查询。 |
| F10 | R6 | `search_records`：以 `stock.quant` 本地模式查询当前内部库存。 | 建立本地结果集；投影产品、托盘、生命周期日期与数量。 |
| F11 | R6 | `search_records`：以 `stock.move.line` 本地模式查询 Sunrise 产品已完成移动。 | 建立历史移动本地结果集；用于重建截至日的库存与入库日期。 |
| F12 | R7 | `execute_local_script`：读取两个本地结果集并生成货龄结果。 | 成功输出 674 行；本地处理，没有把完整数据送入 LLM。 |
| F13 | R8 | `create_view`：以计算结果 `result_ref` 创建原生 List View。 | 成功创建 Action 1081 / View 3544，设置 `age_days` 降序。 |
| — | R9 | 模型最终回复用户，给出 Action 链接、结果行数与其计算口径说明。 | 任务结束。 |

R1–R4 的模型发现调用均返回 0 个候选；其中 R3 对一个不存在/不可用的历史汇总模型描述失败。运行日志的 reasoning 内容是加密字段且没有可读摘要，因此不能据此声称模型隐藏的逐步思维或具体心理理由。上表的“继续原因”只描述可观察链路：工具空结果/技术错误后，新请求继续并改查实际 Odoo 模型，再读取本地数据、加工和创建视图。

### 两次数据查询的实际参数与数量

1. `stock.quant` domain：`quantity > 0`、`package_id != False`、`location_id.usage = internal`、`product_id.categ_id.name ilike Sunrise`；order 为 `package_id, product_id, id`。本地投影包括托盘 ID/号、生命周期起点、产品 ID/编码/名称、库存数量。Worker 分页读取 674 行（500 + 174）。
2. `stock.move.line` domain：`state = done`、`product_id.categ_id.name ilike Sunrise`；order 为 `date, id`，没有在 ORM domain 中加截止日期条件。本地投影包括移动日期、产品、数量、来源/目标库位类型及来源/目标托盘。Worker 分页读取 3,331 行（7 页）。
3. 脚本按 `(package_id, product_id)` 汇总当前 quant 数量；对 2026-12-01 及之后的已完成内部库位移动反向调整余额；用托盘 `lifecycle_start_datetime`，缺失时回退至截止日之前最早目标库位为 internal 的已完成移动日期；只保留正余额，计算 `(截止日 - 入库日).days + 1`，映射五个区间，然后生成本地结果集并设定 `age_days desc`。脚本时间解析将 ISO datetime 的 tzinfo 直接移除后取日期。以上记录脚本实际做法，不评判其业务口径是否正确。

### 可观察的错误与执行特征

- 唯一失败的 Function 是 F3：`describe_model(stock.move.line.history.summary)` 返回 `invalid_model`，耗时记录为 0 ms；后续查询有效模型并成功交付。
- 本轮没有 `search_records` 样本模式调用，没有向 LLM 返回业务行样本，也没有本地脚本重试。
- 本地脚本读取 4,005 行、Worker 分页 9 次、Worker RPC 13 次，产出 674 行。Function 结果仅含 `result_ref`、schema、错误或技术摘要。

## 与 PVT-09 第一轮的过程对照

| 指标 | 第一轮（Hoymiles 客户） | 第二轮（Sunrise 产品大类） |
|---|---:|---:|
| Responses / Function Calling | 15 / 19 | 9 / 13 |
| 输入 / 输出 Token | 421,669 / 12,742 | 182,931 / 6,481 |
| Runtime 耗时 | 140.611 秒 | 79.163 秒 |
| 本地数据加工 | 5 次脚本调用，含失败/诊断步骤 | 1 次脚本调用，成功 |
| List View 行数（工具摘要） | 548 | 674 |
| Action | 1080 | 1081 |

两轮提示任务不同（客户归属筛选变为产品类别名称包含 Sunrise），故行数和交付内容不可视为同题正确性对比。流程指标显示本轮调用更少、脚本一次成功；不能据此推导业务结果更准确。第一轮选择上下文包含 Contact、Product、Inbound Order、Stock 四套 Mapping；本轮为 Product、Inbound Order、Stock 三套 Mapping；两轮均加载 Inbound Order 与 Stock Skill。

## 证据文件

- [responses-exchanges.jsonl](./responses-exchanges.jsonl)：每次 Responses 的完整请求输入与响应输出、Token 和耗时；仅移除不可读的 `encrypted_content` reasoning 字段。
- [runtime-events.jsonl](./runtime-events.jsonl)：本 Run 的完整 Runtime 事件，包括工具参数/结果、本地分页、脚本及任务终止记录；同样移除不可读的加密 reasoning 字段。
- [user-prompt.txt](./user-prompt.txt)：本轮一次性提交的原文。
- [list-view-opened.png](./list-view-opened.png)：真实 Odoo 浏览器中已打开的 List View。

本轮 PVT-09 第二轮已结束；没有进入其他 PVT，没有更改产品代码、Prompt、Mapping、Skill、Runtime 或工具定义。业务数据是否符合要求由用户在 List View 中判断。
