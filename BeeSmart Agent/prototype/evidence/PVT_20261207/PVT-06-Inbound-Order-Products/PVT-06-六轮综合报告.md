# PVT-06：入库订单产品明细——六轮综合报告

日期：2026-12-07（Asia/Shanghai）  
数据库：`odoo18e_llm`；模型：六轮均为 GPT-6 Luna  
Odoo 端口：8091

## 综合结果

第六轮创建并通过真实浏览器打开了 Action 999，但列仅包含订单、托盘组、托盘号、产品和单托数量。用户要求的托盘数量、单托产品编码和单位、订单日期及客户参考号、乘法后的小计没有完整展示；指定排序也未能验证。因此第六轮有可用链接，但没有完整交付任务。未检查业务记录行值或集合正确性。

六轮合计 30 次 Responses、37 次 Function Calling，Runtime 耗时 218.459 秒，输入 Token 558,428、输出 Token 15,512；缓存输入 Token 439,369 是输入 Token 的子集。输入加输出 Token 合计 573,940。工具调用 30 次成功、7 次失败。

## 六轮指标对照

| 轮次 | 任务变化 | Responses / Function Calling | 工具失败 | Runtime 耗时 | 输入 / 输出 Token（缓存输入） | 结果 |
|---|---|---:|---:|---:|---:|---|
| 第1轮 | 2026年11月；未明确写出乘法公式 | 3 / 5 | 0 | 22.951秒 | 54,276 / 1,813（35,404） | 未建 View |
| 第2轮 | 2026年11月；提示词明确托盘数×单托数量 | 5 / 4 | 1 | 36.930秒 | 91,283 / 2,532（71,521） | Action 996；三列，单托数量 |
| 第3轮 | 改为2026年8月；保留公式 | 4 / 6 | 0 | 30.967秒 | 72,469 / 1,998（52,622） | Action 997；五列，单托数量 |
| 第4轮 | 改为2026年9月；客户语义为名称包含 Hoymiles | 8 / 10 | 3 | 50.201秒 | 152,041 / 3,039（131,459） | Action 998；51条工具摘要，字段/数量/排序不完整 |
| 第5轮 | 与第4轮提示词相同；Inbound Skill 示例表格化 | 4 / 5 | 1 | 29.679秒 | 70,576 / 2,162（52,117） | 未建 View；没有链接 |
| 第6轮 | 明确要求托盘数量、单托产品字段及数量小计；其余与第4轮同月和范围 | 6 / 7 | 2 | 47.731秒 | 117,783 / 3,968（96,246） | Action 999；链接可用，展示字段及排序不完整 |
| **合计** | 前四轮提示词变化；第5、6轮也分别改变 Skill 表达和任务字段 | **30 / 37** | **7** | **218.459秒** | **558,428 / 15,512（439,369）** | **没有一轮完整交付指定字段、数量口径和排序** |

总耗时为各轮 Runtime elapsed 相加，不是连续墙钟时间。缓存 Token 不另行加入总数。

## 逐轮执行摘要

- **第1轮：** 5次 `describe_model` 探索后结束；无 `search_records`、`create_view` 或链接。见[第1轮报告](gpt-6-luna/round-01/report.md)和[Trace](gpt-6-luna/round-01/runtime-trace.json)。
- **第2轮：** 元数据查询后，第一次 `create_view` 因关联排序字段失败，改用直接字段后创建 Action 996；视图仅三列，数量为单托数量。见[第2轮报告](gpt-6-luna/round-02/report.md)。
- **第3轮：** `discover_models` 搜索返回零个模型，随后查询元数据并创建 Action 997；五列仍显示单托数量。零模型是发现搜索结果，不代表没有入库模型。见[第3轮报告](gpt-6-luna/round-03/report.md)。
- **第4轮：** 加载四套 Mapping 和 Inbound/Stock Skills；本地查询后创建 Action 998，工具摘要为40张订单、51条托盘产品行。关系排序多次失败后改为直接字段；没有业务数据核对。见[四轮综合报告](PVT-06-四轮综合报告.md)及[第4轮 Trace](gpt-6-luna/round-04/runtime-trace.json)。
- **第5轮：** 重启 Odoo 并加载表格化后的 Inbound Skill；与第4轮提示词相同。Agent 做字段探索后没有调用 `search_records` 或 `create_view`，拒绝生成不能计算小计的视图。见[第5轮报告](gpt-6-luna/round-05/report.md)。
- **第6轮：** 新 Thread，一次提交。首请求加载 Contact、Inbound Order、Product、Stock Mapping 及 Inbound/Stock Skills。Agent 三次描述模型；两次因 `inbound_order_product_id.pallet_no` 关系排序失败；一次默认 sample 查询返回51条中的1条；最后创建 Action 999，浏览器打开成功。视图只有订单、托盘组、托盘号、产品、单托数量五列。见[第6轮完整报告](gpt-6-luna/round-06/report.md)。

## 六轮共同观察

1. Inbound Skill 明确了父托盘组的 `pallets` 和托盘产品子行的 `quantity`，以及逐产品实际数量的乘法口径；但这些知识没有转化为本轮 List View 中的数量小计列。
2. 当前交付模型是托盘产品子行。它的直接字段不包含父托盘数量、客户参考号、订单日期、产品编码及单位；Many2one 展示关联记录名称不能替代独立字段列。
3. 多轮模型尝试用关系路径排序，均遇到工具/ORM 的字段排序错误。成功创建视图的轮次通过省略这些排序路径完成交付，但无法保证符合用户指定顺序。
4. 第6轮一次 `search_records` 默认 sample 调用返回一条样本进入模型上下文，总数为51；没有把完整业务数据集或 ID 列表传给模型。此样本没有用于独立正确性核查。
5. 不同轮次更改过月份、提示词或 Skill 表达，Token 和耗时仅供描述性对比，不能解释为单一变量的因果效果。
6. 业务正确性由用户判断；六轮均没有开发侧逐行 Oracle 核验。浏览器检查仅确认链接可打开及列标题。

## 证据索引

- 六轮逐轮原始材料：`gpt-6-luna/round-01/` 至 `gpt-6-luna/round-06/`。
- 第六轮 Runtime Trace：[runtime-trace.json](gpt-6-luna/round-06/runtime-trace.json)；执行摘要：[execution-summary.json](gpt-6-luna/round-06/execution-summary.json)。
- 第六轮 Mapping / Skill 加载核验：[knowledge-load-check.json](gpt-6-luna/round-06/knowledge-load-check.json)。
- 第五轮综合报告仍保留：[PVT-06-五轮综合报告.md](PVT-06-五轮综合报告.md)。

第六轮已结束；没有自动进入 PVT-07。
