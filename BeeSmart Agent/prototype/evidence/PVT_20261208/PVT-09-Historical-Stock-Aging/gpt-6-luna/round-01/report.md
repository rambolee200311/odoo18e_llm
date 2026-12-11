# PVT-09：历史库存货龄分析执行报告

- 执行日期：2026-12-08（Asia/Shanghai）
- 状态：Agent 已完成并交付原生 List View；业务结果由用户判断。
- 环境：现有 Odoo 数据库 odoo18e_llm，真实 Agent Runtime 与真实 Odoo 浏览器。
- 模型：GPT-6 Luna。提交前只读 ORM 检查 wd_agent.model_id，值为 gpt-6-luna；整个 Runtime run 未切换模型。
- Thread ID：7800；Message ID：102；Run ID：7692d1212e1f4d379ed683560fdd3287
- 用户任务：只提交一次；没有追加提示、人工修改脚本、重试用户任务或更改代码/Prompt/Mapping/Skill/Tool Schema。

## 原始用户任务

> 查询 名称包含Hoymiles 的客户截至 2026 年 11 月 30 日仍在库的托盘及产品库存，并计算截至该日的在库天数。 入库当天计为第 1 天，仓内移位不重新计算货龄。 显示托盘号、产品编码、产品名称、入库日期、截至该日的库存数量、在库天数及货龄区间。 货龄区间为 1–30 天、31–60 天、61–90 天、91–180 天及超过 180 天。 按在库天数降序排列。 返回可直接打开的 List View 链接。

## 结果与浏览器确认

Agent 返回链接：[打开 List View](http://127.0.0.1:8091/odoo/action-1080)。

Tool 返回的技术摘要为 548 行，Action ID 1080、View ID 3542，结果模型为 wd.agent.result.row。真实浏览器页面可正常打开，标题为“[BeeSmart Agent Action] 2 Hoymiles 截至2026-11-30在库托盘与产品货龄”，页码显示 1–80 / 548。UI 显示列标题：托盘号、产品编码、产品名称、入库日期、截至2026-11-30库存数量、在库天数、货龄区间。create_view 的排序参数是 age_days 降序。

浏览器截图：[list-view-opened.png](./list-view-opened.png)。我只验证链接和视图可访问性及列标题，没有核对记录集合、业务归属、库存数值、货龄计算或整表排序正确性。

## Responses、工具与 Token

- Responses 请求：**15 次**
- Function Calling：**19 次**：discover_models 2、describe_model 5、search_records 6、execute_local_script 5、create_view 1。
- Token：输入 **421,669**，缓存输入 **385,510**（包含在输入 Token 中），输出 **12,742**。
- Responses 请求耗时合计 **134.509 秒**；本地工具调用耗时合计 **4.620 秒**；Runtime 端到端 **140.611 秒**（约 11:26:28–11:28:48）。
- 搜索提取的本地数据：包装/托盘 636 行、历史移动 5,411 行、内部库位 1,597 行。最终成功脚本本地读 7,644 行并输出 548 行；没有将完整数据集传给模型。中途另有两次 limit=10 的抽样 search_records 调用，返回总数/截断摘要及小样本，不是完整数据集。

### 每次 Responses 用量

| 请求 | 完成时间（本地） | 请求耗时 | 输入 Token | 输出 Token | 缓存输入 Token |
|---:|---:|---:|---:|---:|---:|
| 1 | 11:26:34 | 4,794 ms | 17,695 | 163 | 1,174 |
| 2 | 11:26:39 | 5,133 ms | 17,887 | 325 | 17,692 |
| 3 | 11:26:44 | 5,368 ms | 18,841 | 367 | 17,884 |
| 4 | 11:27:02 | 17,896 ms | 20,254 | 2,231 | 18,838 |
| 5 | 11:27:11 | 8,996 ms | 22,888 | 884 | 20,251 |
| 6 | 11:27:35 | 21,427 ms | 24,422 | 2,874 | 22,885 |
| 7 | 11:27:46 | 10,734 ms | 27,498 | 1,299 | 24,419 |
| 8 | 11:27:53 | 6,895 ms | 29,154 | 533 | 27,495 |
| 9 | 11:28:06 | 13,046 ms | 31,952 | 1,271 | 29,151 |
| 10 | 11:28:11 | 5,339 ms | 33,264 | 349 | 31,949 |
| 11 | 11:28:18 | 6,610 ms | 33,728 | 507 | 33,261 |
| 12 | 11:28:27 | 8,360 ms | 34,436 | 512 | 33,725 |
| 13 | 11:28:37 | 9,308 ms | 35,470 | 1,060 | 34,433 |
| 14 | 11:28:43 | 5,697 ms | 36,889 | 257 | 35,467 |
| 15 | 11:28:48 | 4,906 ms | 37,291 | 110 | 36,886 |

每次 Responses 的完整请求对象和模型返回对象见 [responses-exchanges.jsonl](./responses-exchanges.jsonl)；逐条 Function 参数/结果、完整脚本、异常及本地分页事件见 [runtime-events.jsonl](./runtime-events.jsonl)。证据只筛选本次 Run，并移除了 Responses 输出中不可读的 encrypted_content reasoning 字段。

## 实际加载的业务知识

首个 Responses 请求中有 4 份 Mapping：Contact、Product、Inbound Order、Stock；有 2 份 Skill：Inbound Order、Stock。没有加载 Project Mapping/Skill。首请求的完整上下文在 exchanges 文件第 1 行。

## 逐次 Function Calling 链路

| F | 请求 | 工具 | 实际调用及结果 |
|---:|---:|---|---|
| 1 | R1 | discover_models | 历史托盘库存相关模型发现，返回 0 个模型。 |
| 2 | R2 | describe_model | 描述 stock.quant.package 及货主、入库托盘、生命周期字段。 |
| 3 | R2 | describe_model | 描述 stock.quant 及当前数量、包装、库位、入库时间字段。 |
| 4 | R2 | discover_models | stock.move.line 历史库存模型发现，返回 0 个模型。 |
| 5 | R3 | describe_model | 描述 stock.move.line 的完成移动、数量、源/目标包装、库位字段。 |
| 6 | R3 | describe_model | 描述 world.depot.inbound.order.actual.pallet。 |
| 7 | R3 | describe_model | 描述 world.depot.inbound.order 的项目、Owner、入库日期字段。 |
| 8 | R4 | search_records | 本地提取 636 个 Hoymiles 关联包装/托盘记录，含生命周期起始时间和 Owner 关系。 |
| 9 | R5 | search_records | 本地提取截至日完成的 stock.move.line 记录 5,411 行，含来源/目标包装和内部库位类型。 |
| 10 | R6 | execute_local_script | 首次历史库存重建脚本失败：start_result 返回 invalid_output_schema。 |
| 11 | R7 | execute_local_script | 脚本运行成功但输出 0 行；读取 6,047 行输入数据、13 页。 |
| 12 | R8 | search_records | 抽样查询 stock.move.line，limit=10；工具摘要称总数 5,411、is_truncated=true。 |
| 13 | R8 | search_records | 抽样查询 stock.quant.package，limit=10；工具摘要称总数 636、is_truncated=true。 |
| 14 | R9 | execute_local_script | 诊断脚本引用了不可用的结果引用，返回 result_unavailable。 |
| 15 | R10 | execute_local_script | 另一诊断脚本以 RuntimeError 退出，未生成结果集。 |
| 16 | R11 | search_records | 本地提取 usage=internal 的 stock.location，共 1,597 行。 |
| 17 | R12 | search_records | 重新本地投影 5,411 行 stock.move.line，加入源/目标 location_id。 |
| 18 | R13 | execute_local_script | 最终本地加工成功：3 个结果集共读 7,644 行、17 页，输出 548 行。 |
| 19 | R14 | create_view | 创建原生 List View，按 age_days 降序，Action 1080 / View 3542。 |

### 本地加工脚本链路

1. F10 第一版脚本基于包装和完成移动记录重建截至日的逐包/产品余额及货龄，start_result 阶段报 invalid_output_schema。
2. F11 调整后的脚本读取包装与移动结果集共 6,047 行，执行成功但生成 0 行。
3. F12、F13 各做一次 limit=10 的普通查询抽样，以查看移动和包装样本；没有完整数据集返回模型。
4. F14 的脚本参数含不可用的第二个 result_ref，工具报 result_unavailable。F15 的诊断脚本抛出 RuntimeError，没有生成结果集。
5. F16 补充内部库位结果集；F17 重新查询移动行并增加源/目标库位 ID。
6. F18 使用包装、移动、内部库位三个本地结果集进行加工。脚本按内部库位方向对包装/产品余额做加减，以生命周期起始时间/入库日期/首个入库移动确定入库日，按截止日减入库日加一计算天数，映射到五个区间，并按天数降序排序。工具记录读取 7,644 行、17 页、21 次 Worker RPC，生成 548 行。
7. F19 将 F18 的 result_ref 交给 create_view，创建 Action 1080 并设 age_days 降序。

以上只描述模型调用和工具运行事实，不对库存重建口径或业务结果作正确性判断。

## 最终回复与判定边界

Agent 声称依据托盘生命周期起始日期计算入库日、仓内移位不重置货龄，并按截至日已完成的仓库移动记录重建库存。该陈述及 548 条结果是 Agent/工具交付摘要，不代表我已独立验证历史库存事实或货龄计算。真实浏览器确认链接可开及指定列可见；业务结果由用户判断。

本轮仅执行 PVT-09，现已结束；未进入后续 PVT，未修改产品代码、Prompt、Mapping、Skill 或工具定义。
