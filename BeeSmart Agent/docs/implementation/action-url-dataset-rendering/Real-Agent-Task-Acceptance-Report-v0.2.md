# Agent 自主生成业务 URL 真实任务验收报告 v0.2

日期：2026-12-20（Asia/Shanghai）  
环境：现有 Docker Odoo `http://127.0.0.1:8070`，数据库 `odoo18e_llm`  
知识模式：Auto；TV01、TV02、TV03 使用独立新 Thread。未加载 URL Skill，提示词未包含 Base URL、Action ID 或 URL 拼接说明。  
实际浏览器 Origin：`http://127.0.0.1:8070`；当前 `web.base.url`：`http://localhost:8091`。两者不一致，Runtime 采用本次认证浏览器的 Origin，并按代码记录差异事件；未改系统参数。

## TV01 — 出库订单

**原始提示词**

> 查询项目名称包含 Hoymiles、订单日期为2026年9月的出库订单，生成 List View，包含以下字段：订单号、订单日期、Reference、出库订单完整 URL。要求每条 URL 能够直接打开对应的出库订单详情页面。

**结果：PASS。** Agent 交付 248 行 Dataset List View（`/odoo/action-2123`），字段与请求相符。示例首行：出库单 `OO202609011909`、日期 `2026-09-01`、Reference `SH202608130056`、URL `http://127.0.0.1:8070/odoo/action-686/2457`。浏览器打开该链接后，详情页显示单号、Reference 及项目 Hoymiles，均与列表记录相符。

## TV02 — 最近完成的入库单

**原始提示词**

> 查询最近完成的20张入库单，生成 List View，包含以下字段：入库单号、客户名称、完成日期、入库单完整 URL。要求每条 URL 能够直接打开对应的入库单详情页面。

**结果：PASS。** Agent 交付 20 行 List View（`/odoo/action-2124`），按实际入库完成时间 `i_datetime` 降序，显示请求的四列。可见首行 `IO202605150289`，客户 `Hoymiles Power Electronics B.V.`，完成时间 `2026-05-18 19:36:17`，URL `http://127.0.0.1:8070/odoo/action-685/1312`。点击后详情页为 `IO202605150289`，其完成时间一致。

本次调用通过既有 `search_records` 的 ORM order/limit 物化 20 行，再创建 Dataset List View；Function Call 树显示 `search_records`、`create_dataset_view` 完成，没有 `execute_local_script`。因此最近 20 条查询不再依赖 Worker 排序/截断。

## TV03 — 出库订单及关联出库单

**原始提示词**

> 查询项目名称包含 Hoymiles、订单日期为2026年9月的出库订单，生成 List View，包含以下字段：出库订单号、订单日期、Reference、关联出库单号、出库订单完整 URL、关联出库单完整 URL。没有关联出库单的记录，其关联出库单号及 URL 留空。

**结果：PASS（带抽样点击核验）。** Agent 交付 248 行 List View（`/odoo/action-2125`），包含请求的六列。列表中没有关联出库单的样例行，其关联编号和 URL 显示为空。有关联的可见样例为第 15 行：`OO202609021924`，Reference `PINL260805103-2`，关联单 `SPN/OUT/01742`，主单 URL `http://127.0.0.1:8070/odoo/action-686/2472`，关联单 URL `http://127.0.0.1:8070/odoo/action-254/6120`。点击关联单 URL 后打开 `SPN/OUT/01742` 详情页，状态为 Done。

由于浏览器分页为每页 80 行，本次对代表性关联记录执行了点击核验，并观察到未关联记录的字段为空；没有逐一打开全部 248 行的链接，也没有对全部 248 行逐格人工审计。此项通过 Agent 交付及样例核验，不代表对每个链接逐个点击。

## 验收汇总

| 验收项 | 结果 | 证据 |
|---|---|---|
| Agent 自主获取 Base URL | PASS | 未向用户询问；生成的绝对 URL 均采用浏览器 Origin `127.0.0.1:8070`。 |
| Agent 自主发现匹配 Action | PASS | 出库用 Action 686、入库用 Action 685、关联库存作业用 Action 254；均是映射中的现有 Action。 |
| 使用真实记录 ID | PASS | 示例 URL record ID 与页面打开的记录编号一致。 |
| List View 结果 | PASS | TV01/TV03 各 248 行；TV02 20 行。 |
| 链接行为 | PASS | TV01 出库、TV02 入库及 TV03 关联出库单示例均打开对应详情页。 |
| 有界查询语义 | PASS | TV02 20 行是指定排序及 limit 的完整查询窗口，不宣称为所有已完成入库单。 |
| 权限边界 | PASS（范围内） | 当前用户 ORM 查询、映射 Action 解析和原生单据页面访问；本次没有改权限配置。不是完整安全矩阵复测。 |

## 执行数据及计量边界

- 三项均使用真实 Agent Runtime 与真实业务记录；没有修改正式业务记录。
- 已用 Odoo ORM 从 Usage Ledger 按 Dataset View → ResultSet `run_key` 关联到准确 Run。三个 Run 的模型为 `gpt-6-luna`，Usage 与 Cost 状态均为 `complete`。Input/Output/Reasoning 中 cached 与 reasoning 分别是子集，不重复相加。

| 任务 | Thread / Message / Run | Responses | Function Calls | Function 耗时 | Input / Cached Input | Output / Reasoning | Total Tokens | Run 耗时 | Cost USD |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| TV01 | `86175 / 2289 / 9bb1ccb7a0f74102acf47d9fe1261430` | 5 | 4 | 230 ms | 70,243 / 55,162 | 1,505 / 924 | 71,748 | 26.298 s | 0.00318887 |
| TV02 | `86176 / 2291 / e2b5ff7610e640a59e42d796f598e61e` | 11 | 10 | 305 ms | 196,946 / 175,392 | 2,614 / 1,590 | 199,560 | 52.380 s | 0.005754345 |
| TV03 | `86177 / 2293 / 5738dbe628d044b5b7fd87829eb16214` | 7 | 6 | 613 ms | 107,961 / 102,315 | 4,482 / 3,058 | 112,443 | 45.178 s | 0.003969375 |
| **合计** | 3 个独立 Thread | **23** | **20** | **1,148 ms** | **375,150 / 332,869** | **8,601 / 5,572** | **383,751** | **123.856 s（Run 耗时求和）** | **0.012912590** |

- ResultSet 查询来源记录：TV01 `world.depot.outbound.order`，`date asc, billno asc`，无 limit，248 行，完整范围为所有匹配记录；TV02 `world.depot.inbound.order`，`i_datetime desc, billno desc`，`limit=20, offset=0`，20 行，完整范围为该查询窗口；TV03 同 TV01 排序和范围，248 行。
- TV02 无 Python Worker 排序/截断。Run 账本保留工具调用总次数及总耗时，不保存可供本报告逐项展开的所有 Function 参数；此处的 Function Calls 为 Usage Ledger 已标记完整的计数。
- TV02 日期口径补核：通过 Dataset 3568 的授权清单 ORM 取回该 Dataset 实际的 20 个入库根单 ID，再逐行比较 `i_datetime == stock_picking_id.date_done`，20/20 相等。首行 `IO202605150289` 的两个字段均为 UTC `2026-05-18 11:36:17`，与页面显示的 Asia/Shanghai `19:36:17` 一致。`i_datetime` 是后续同步字段而非实时 related 字段；本次记录一致不代表其它未测试记录不会因同步延迟而暂时过期。
- 早先 v0.1 的 TV01/TV02/TV03 失败记录保持原样。本报告仅记录 v0.2 原始提示词重跑结果，不将旧失败改写为通过。

## 可人工复核的浏览器入口

验收时生成的页面位于本机开发实例：

- TV01：`http://127.0.0.1:8070/odoo/action-2123`
- TV02：`http://127.0.0.1:8070/odoo/action-2124`
- TV03：`http://127.0.0.1:8070/odoo/action-2125`

示例详情页：`http://127.0.0.1:8070/odoo/action-686/2457`（TV01），`http://127.0.0.1:8070/odoo/action-685/1312`（TV02），`http://127.0.0.1:8070/odoo/action-254/6120`（TV03）。本机 Docker Odoo 8070 已恢复可用；页面数据仍受当前用户权限控制。
