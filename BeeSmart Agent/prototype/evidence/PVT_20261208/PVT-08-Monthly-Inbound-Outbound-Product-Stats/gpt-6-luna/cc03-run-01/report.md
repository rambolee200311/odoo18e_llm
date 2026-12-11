# PVT-08 执行报告：月度产品出入库统计

## 结果

本轮未完成用户要求的月度汇总，Agent 没有生成 List View，也没有返回访问链接。Agent 最终答复称当前工具不支持跨入库/出库明细合并后按月份和产品分组，也不支持从订单日期计算月份；因此它没有用未汇总的明细视图冒充汇总结果。

本轮只提交任务一次，使用真实 Odoo Agent UI、真实 Runtime 和数据库 `odoo18e_llm`。未进行 ORM 业务数据读取；未运行 `search_records`、`transform_result` 或 `create_view`；没有记录集合、列值或业务正确性核对。

## 运行环境与知识加载

- 模型：GPT-6 Luna (`gpt-6-luna`)。
- `wd_agent` 版本：`18.0.1.0.7`。
- 新 Thread：`6693`；消息：`98`；Run：`cb6e6ac7e5a947dba296c8069d4bcf50`。
- 提交时间：2026-12-08 09:47:07.986（Asia/Shanghai）；Runtime 执行：09:47:08.156–09:47:25.494。
- 首个 Responses 输入加载了 Contact、Product、Inbound Order、Outbound Order、Stock 五套 Mapping，以及 Inbound Order、Outbound Order、Stock 三份 Skill。没有独立的 Project Skill。完整实际输入见 `runtime-trace.json`。
- Runtime Instructions 和工具定义包含 `search_records(result_mode="local")`、`transform_result` 与 `create_view`。本地工具说明支持关联字段投影、基础数值计算和排序，但不支持 Join、Union、聚合或日期计算。
- 任务文本逐字保存于 [`user_prompt.txt`](user_prompt.txt)。没有额外技术提示、人工干预、重试或模型切换。

## 逐次 Responses 链路

| 请求 | 模型输入 | 模型输出/工具调用 | Token（输入/输出/缓存） | 耗时 |
| --- | --- | --- | ---: | ---: |
| 1 | 原始用户任务、相关 Mapping/Skill、运行指令、工具定义和空的 ERP 页面元数据上下文。 | 调用 `discover_models`，查询“按客户、订单日期、产品汇总的月度入库和出库订单数量统计报表……”。工具返回 `models=[]`。 | 21,714 / 181 / 0 | 4.726 秒 |
| 2 | 收到第一个空模型发现结果。 | 再次调用 `discover_models`，查询“入库出库订单产品明细数量和日期，月度按产品汇总报表模型”。工具仍返回 `models=[]`。 | 21,924 / 230 / 21,711 | 5.354 秒 |
| 3 | 收到第二个空模型发现结果。 | 没有继续调用工具；答复无法生成月度汇总 List View，没有链接，并说明当前工具缺少跨来源合并、按月分组及日期计算能力。 | 22,183 / 474 / 21,921 | 6.206 秒 |

**总计：** 3 次 Responses；2 次 Function Calling，均为 `discover_models`；输入 Token **65,821**、输出 **885**、缓存输入 **43,632**。模型请求耗时合计 **16.286 秒**；本地工具耗时合计 **6 毫秒**；Runtime 总耗时 **17.339 秒**；从点击发送到完成约 **17.508 秒**。

## Function Calling 明细

1. **`discover_models`，请求 1 / 调用 1，3 ms**：查询复合月度出入库统计/汇总模型。返回 `{"models": [], "count": 0, "is_truncated": false}`。
2. **`discover_models`，请求 2 / 调用 2，3 ms**：查询入库、出库明细数量、日期及按产品月度汇总报表模型。返回 `{"models": [], "count": 0, "is_truncated": false}`。

之后没有调用其他工具。完整脱敏请求输入、模型可见输出、调用参数、返回值、Token 与耗时见 [`runtime-trace.json`](runtime-trace.json)；不输出加密 reasoning 内容。

## 链路分析

**知识已加载，但模型重复做了模型发现。** 首个请求已包含 Inbound Order 和 Outbound Order Mapping/Skill，其中明确了根订单、产品明细以及托盘产品数量关系。Runtime Instructions 要求 Mapping 已提供模型时不要重新发现。Agent 仍以两个宽泛的“月度统计报表模型”问题调用 `discover_models`，两次结果为空。它没有调用 `describe_model` 检查 Mapping 已指出的业务模型，也没有尝试 ORM 数据查询。

**本轮未触达数据工具或 View Generator。** 没有 `search_records`、`transform_result` 或 `create_view` 调用，所以没有数据读取、数据集物化、汇总视图或 View 创建错误。没有数据行传入模型。

**当前通用工具能力不足以表达所需结果。** 用户要求将入库、出库两个来源按月份和产品合并，再分组汇总，并计算净入库数量；入库订单数量还依赖托盘数量与托盘产品数量的乘积。当前工具 Schema 提供本地字段投影、基础四则计算、筛选和排序，但未提供多来源 Join/Union、分组聚合或从日期提取月份。因此当前已暴露能力不能直接生成用户要求的每月每产品一条汇总记录。本轮 Agent 对这一限制的说明与工具描述中的能力边界相符；Agent 没有用明细视图替代汇总结果。

此轮可确认：工具能力边界导致汇总结果无法交付；同时模型在 Mapping 已列出业务模型的情况下重复调用 `discover_models`，属于本轮可观察到的探索路径问题。由于它未进入查询和计算阶段，不能据本轮评价模型执行实际分组计算的能力。

## 验收边界与证据

- List View 链接：**未生成**。
- 用户要求的月度产品统计：**未交付**。
- 业务数据正确性：未核对；没有结果集供用户检查。
- PVT-08 状态：**本轮未通过技术交付，等待用户评审/下一步指令**。不自动进入 PVT-09。

证据文件：`user_prompt.txt`、`runtime-trace.json`、`execution-summary.json`、`browser-summary.json`、`before-send.png`、`final-response.png`。
