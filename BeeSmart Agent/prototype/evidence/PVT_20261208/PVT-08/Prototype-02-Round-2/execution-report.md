# Prototype-02 / PVT-08 第二轮执行报告

- 日期：2026-12-08（Asia/Shanghai）
- 状态：**Prototype-02 技术验收通过；PVT-08 正式关闭。** 业务数据正确性由用户判断。
- Odoo 数据库/UI：odoo18e_llm，本地 127.0.0.1:8091
- wd_agent：18.0.1.0.8（Manifest 版本；运行错误栈来自当前 BeeSmart Agent/wd_agent/tools/local_python_worker.py）
- 模型：GPT-6 Luna（全程未切换）
- 新 Thread ID：7799；消息 ID：100
- Runtime run ID：0defffa4a1424c71ba467e4773b3a784
- 用户任务提交：**1 次**；无追加提示、无人工脚本修改、无代码/Prompt/Mapping/Skill 修改。

## 原始用户任务

> 统计 名称包含Hoymiles 的客户 2026 年 6 月至 9 月每个月各产品的入库订单数量和出库订单数量。仅统计已确认的正常出入库订单，以订单日期为准。显示月份、产品编码、产品名称、入库数量、出库数量及当月净入库数量。当月净入库数量等于入库数量减去出库数量，不代表实际期末库存。每个月每个产品仅显示一条记录，按月份及产品编码升序排列。返回可直接打开的 List View 链接。

## 结果与运行统计

- 最终交付：[打开月度出入库 List View](http://127.0.0.1:8091/odoo/action-1079)
- View：Odoo 原生 List View；Action ID 1079；View ID 3540；模型 wd.agent.result.row；最终结果集引用 f52e6bcb10ae489f8a046911fa9b737e。
- View 声明 285 行；浏览器显示 1–80 / 285，页面可访问，呈现六列：月份、产品编码、产品名称、入库数量、出库数量、当月净入库数量。
- 浏览器证据：[list-view-browser.png](./list-view-browser.png)。仅验证页面访问及列展示；没有核对业务记录集合、字段值或统计正确性。
- Responses：**7 次**；Function Calling：**8 次**（search_records 5 次、execute_local_script 2 次、create_view 1 次）。
- Token：输入 177,165；缓存输入 149,195（包含于输入 Token）；输出 4,288。
- Responses 请求耗时合计：52.935s；端到端 Runtime 耗时：55.901s（约 11:13:38 至 11:14:34）。
- 成功的本地脚本调用耗时 116 ms；View 生成工具耗时 46 ms。总链路含一次脚本错误及模型自行修正。

### Responses 逐次用量

| 请求 | 完成时间（本地） | 请求耗时 | 输入 Token | 输出 Token | 缓存输入 Token |
|---:|---:|---:|---:|---:|---:|
| 1 | 11:13:50 | 10236 ms | 21898 | 917 | 0 |
| 2 | 11:13:59 | 8742 ms | 23119 | 690 | 21895 |
| 3 | 11:14:08 | 9111 ms | 24125 | 961 | 23116 |
| 4 | 11:14:17 | 7992 ms | 25754 | 761 | 24122 |
| 5 | 11:14:24 | 7331 ms | 26630 | 740 | 25751 |
| 6 | 11:14:30 | 5539 ms | 27687 | 110 | 26627 |
| 7 | 11:14:34 | 3984 ms | 27952 | 109 | 27684 |

每次 Responses 的完整请求载荷、返回对象和 Token 用量见 [responses-exchanges.jsonl](./responses-exchanges.jsonl)；逐条 Runtime 事件见 [runtime-events.jsonl](./runtime-events.jsonl)。两份证据均只含本 run，并去掉 Responses 输出中的加密 reasoning blob；可读请求、模型输出、工具参数、脚本、结果和耗时均保留。查询采用本地 result_mode；日志中的数据提取结果为结果集引用、Schema 和数量，不包含完整业务记录。

## 实际加载的业务知识

首个 Responses 请求载入 5 份 Mapping：Contact、Product、Inbound Order、Outbound Order、Stock；载入 3 份 Skill：Inbound Order、Outbound Order、Stock。本次没有加载 Project Mapping 或 Project Skill。Inbound/Outbound Mapping 本身描述了项目归属关系。首请求实际上下文可在 exchanges 文件第 1 行查看。

## 完整执行链路

| 步骤 | Responses / Function | 实际执行与结果 |
|---:|---|---|
| 1 | R1 / F1 search_records | 查询入库托盘产品子行，订单日期 2026-06-01 至 2026-10-01（结束日期不含）、状态 confirm、类型 inbound、project.owner.name ilike Hoymiles。首次尝试在投影中计算单托数量乘托盘组数量；工具返回 invalid_expression：计算操作数须引用先前投影列或数字常量，耗时 0 ms。 |
| 2 | R1 / F2 search_records | 查询出库产品行，使用同一日期区间、状态 confirm、类型 outbound、项目 Owner 名称 ilike Hoymiles；采用本地结果模式，提取 1,174 行及日期、产品编码/名称、数量，耗时 308 ms。 |
| 3 | R2 / F3 search_records | 将入库数量计算改为分别提取托盘产品子行数量与父托盘组托盘数，留给本地脚本相乘；提取 354 行，耗时 110 ms。 |
| 4 | R3 / F4 search_records | 重新提取入库子行，增加 product_key = product_id.id 供按产品身份分组；354 行，耗时 86 ms。 |
| 5 | R3 / F5 search_records | 重新提取出库产品行，并增加相同的 product_key；1,174 行，耗时 205 ms。脚本采用这两份最新本地结果集：2a12264d4a4a4baf85f86c4cbb52a3ba 和 7800d7836e574a9ca6bdc017a6de62b2。 |
| 6 | R4 / F6 execute_local_script | 首次 Python 脚本尝试读取 input_result_refs，Worker 抛出 NameError，脚本第 3 行；耗时 63 ms。模型收到工具异常后自行重发修正版；没有重新提交用户任务或人工修改脚本。 |
| 7 | R5 / F7 execute_local_script | 修正版直接以两个 result_ref 调用 dataset_rows；本地读取 1,528 行（入库 354、出库 1,174），4 页，Worker RPC 7 次。脚本按月份及 product_key 汇总，入库数量为单托数量乘托盘组托盘数，出库数量为订单数量，计算净入库量，生成月份/产品编码升序的结果集。输出 285 行，结果引用 f52e6bcb10ae489f8a046911fa9b737e，耗时 116 ms。 |
| 8 | R6 / F8 create_view | 用新结果集创建原生 List View，排序月份升序、产品编码升序；返回 Action /odoo/action-1079，工具耗时 46 ms。 |
| 9 | R7 | Luna 回复用户并交付 List View 链接；Runtime 任务自然完成。 |

### Python 脚本证据

首次失败脚本及最终成功脚本的完整原文记录在 [runtime-events.jsonl](./runtime-events.jsonl) 中对应的 F6 和 F7 事件（字段 arguments.script）。它们完整体现模型生成脚本、收到 NameError 以及自行修正后的实际执行链路。

## 链路分析

- 模型未调用 discover_models、describe_model 或 transform_result；使用 search_records 的 local 结果模式、execute_local_script 和 create_view。
- 首次投影计算被工具能力拒绝后，模型转而提取原始数量，在本地 Python 中计算。
- 首次脚本因 NameError 失败后，模型依据工具异常修正了读取接口并再次执行，随后创建 View。
- 数据集内容留在本地；模型收到的是本地结果引用、列 Schema、记录数和执行信息。没有把完整业务数据集提交给模型。
- 没有使用或运行独立的业务结果核验器。

## 验证边界及后续状态

本轮确认 Agent Runtime 完成结果集生成，真实浏览器能打开该 List View。没有通过独立 Oracle 核对结果，也没有判断客户归属、记录集合、数量、统计值或排序业务正确性；这些由用户判断。本轮到此结束，不进入 PVT-09，不恢复 CC-04/05，不修改 SRS、TDD 或 Implementation Plan。

## 验收与关闭记录（2026-12-08）

- 用户确认 Prototype-02 技术验收通过。
- 用户正式关闭 PVT-08。
- 未启动 PVT-09 或恢复 CC-04/05。
