# IP-CC-04 — PVT-02 Auto + Manual 执行报告

## 最终结论（2026-12-09 11:21:55.704 Asia/Shanghai）

- **知识选择与 Manifest：PASS。** 新 Thread 的 `auto_plus_manual` Manifest 完整解析并写入 Message；Auto 与手工选择的知识都能追溯。
- **用户任务交付：INCOMPLETE / USER-TERMINATED。** 用户授权终止后重启本地 Odoo 容器，结束仍挂起的第 14 次 Responses 请求。Runtime 没有写出 `task_terminated` 或 `responses_request_failed` 事件；最终答复和 List View 链接均不存在。
- **业务结果：NOT VERIFIED。** 没有交付 List View，用户无业务结果可核查。
- 没有修改代码、Prompt、Mapping、Skill、工具定义或数据集；本次未新增重试。

## 固定任务及环境

用户任务原文保存在 [user-prompt.txt](user-prompt.txt)。本次使用 Odoo 18 CE Docker 开发环境中的真实 `odoo18e_llm` 数据库和 Agent Runtime，真实 Agent UI；`wd_agent` 为 `18.0.1.0.16`，模型为 `gpt-6-luna`。运行标识：Thread `23393`、Message `227`、Run `0d6d6b9ce8ee41d981f5cf02b330e8c2`。

Run 于 11:06:41.935 开始，容器在 11:21:55.704 终止旧 Odoo 进程；统一墙钟耗时为 **15 分 13.769 秒**。Responses #14 从 11:08:49.612 起一直 pending，到终止时已过 **13 分 6.092 秒**。重启后的 Odoo 容器恢复运行，`http://127.0.0.1:8070/web/login` 返回 HTTP 200。重启前浏览器证据 [status-pending-responses-14.png](status-pending-responses-14.png) 显示没有最终回复或 View 链接；本次没有导航到业务视图。

## Auto + Manual 知识选择证据

UI 选择模式为 `Auto + Manual`。手工只选中 `Inbound Order Skill` 和 `Outbound Order Skill`；没有手工勾选 Mapping。首个模型请求前 Manifest 已完整解析并成功写入 Message。

| 知识 | 版本 | 本 Run 来源 |
|---|---:|---|
| `mapping.contact` | 1 | Auto：Catalog alias `客户` |
| `mapping.inbound_order` | 1 | Auto alias `入库`、现有兼容规则、Inbound Skill 关联 |
| `mapping.outbound_order` | 1 | 现有兼容规则、Outbound Skill 关联 |
| `mapping.product` | 1 | Auto：Catalog alias `产品` |
| `mapping.stock` | 1 | Auto alias `库存`、Stock Skill 关联 |
| `skill.inbound_order` | 1 | 手工选择；并由 Auto/现有兼容规则选中 |
| `skill.outbound_order` | 1 | 手工选择；并由现有兼容规则选中 |
| `skill.stock` | 1 | Auto：Catalog alias `库存` |

Manifest SHA-256：`a2b09caa82a2adcf056f71d541a8e7bd8e26aa24b208fc9662807d64b178b4e4`。Knowledge Block SHA-256：`9bf6445fc1f860b15da1dd2b11c9e086c8a7ca2892edf524eb1c8f68caf8f37b`。逐项内容哈希及来源记录见 [execution-summary.json](execution-summary.json)。这证明本 Run 实际选择并注入了以上知识，不代表模型无法利用原生 Conversation 的历史内容。

## Responses 请求链路

完整可见请求、输出、工具调用和技术返回保存在脱敏 [runtime-trace.json](runtime-trace.json)。Trace 删除加密 reasoning，遮蔽原生 Conversation 标识及业务行数组；业务记录字段、结构和数量摘要保留。下表 Token 为已完成请求；缓存 Token 是输入 Token 子集。

| # | 可见请求动作/工具输出 | 输入 / 缓存输入 / 输出 Token | API 耗时 |
|---:|---|---:|---:|
| 1 | 按入库、出库产品明细和正库存来源查询；发现 Product 字段 | 21,920 / 1,174 / 1,080 | 10.034 秒 |
| 2 | 查询订单头样本；描述入库、出库产品行关系 | 23,468 / 21,917 / 437 | 5.434 秒 |
| 3 | 查询订单产品行样本 | 25,368 / 23,465 / 319 | 5.160 秒 |
| 4 | 将订单产品行转为本地结果引用 | 26,154 / 25,365 / 343 | 4.929 秒 |
| 5 | 首次调用 `create_view`，参数缺少 Recordset View 必需项 | 26,607 / 26,151 / 222 | 5.010 秒 |
| 6 | 再次以同类缺参方式调用 `create_view` | 26,869 / 26,604 / 542 | 7.018 秒 |
| 7 | 尝试用 `execute_local_script` 查看已有 result_ref | 27,451 / 26,866 / 186 | 4.630 秒 |
| 8 | 重查三个来源的临时结果；隐藏产品键未提供显示标签 | 27,678 / 27,448 / 1,473 | 11.538 秒 |
| 9 | 修正列标签后，成功在本地物化入库、出库和库存结果 | 29,279 / 27,675 / 838 | 6.970 秒 |
| 10 | 尝试用 Python 在本地合并及去重 | 31,555 / 29,276 / 677 | 7.708 秒 |
| 11 | 再次以缺少必需参数的方式调用 `create_view` | 32,278 / 31,552 / 466 | 6.585 秒 |
| 12 | 再次描述 `product.product` 的关系字段 | 32,784 / 32,275 / 626 | 7.244 秒 |
| 13 | 仅传库存 result_ref 和列字段再次调用 `create_view` | 33,467 / 32,781 / 340 | 5.910 秒 |
| 14 | 已开始；用户授权重启容器时仍无输出、Token、完成或异常事件；Run 随 Odoo 进程终止 | 未知 | API 延迟无法由 Runtime 完成事件测得；Run 总耗时按下节统一口径计算 |

13 次已完成 Responses 累计 **364,878 输入、332,549 缓存输入、7,549 输出 Token**；缓存 Token 是输入 Token 的子集。已完成请求 API 耗时合计 **88.170 秒**。#14 的用量和 API 完成延迟未知，不计入。Runtime 未提供可核实的美元费用，本报告不估算。

## Function Calling 与本地数据链路

Function Calling 共记录 **25 次：16 次成功、9 次失败**。实际参数与结果保存在 Runtime Trace；以下按功能归纳所有调用，完整逐项参数和技术错误见 Trace 的 `function_call_seq`。

| 调用序号 | 工具及结果 |
|---|---|
| 1–4 | `search_records` 本地查入库托盘产品行、出库产品行、正库存产品；首次两个订单行来源使用 `project.owner.name = Hoymiles`，均返回 0。`stock.quant` 源查询 106,672 行，在本地投影为 963 个产品结果。`describe_model(product.product)` 成功。 |
| 5–8 | `search_records` 样本查询订单头：入库总数 528、返回 10 行；出库总数 1,747、返回 10 行。两次 `describe_model` 获取产品行关系。 |
| 9–10 | `search_records` 样本查询出库产品行总数 2,951、返回 5 行；入库托盘子行总数 839、返回 5 行。合计 30 行样本返回给模型，未传完整数据集。 |
| 11–12 | 两个订单行来源在本地生成 127 条入库产品结果和 116 条出库产品结果。 |
| 13–14 | `create_view` 两次失败。实参提供 `result_refs`，但未同时提供必需的 `model`、`domain`、`fields`、`order`；底层异常为 `Recordset views require name, view_type, model, domain, fields, and order.` 对外工具结果被映射为通用 `view_creation_failed`。 |
| 15 | `execute_local_script` 尝试读取前三个 result_ref，返回 `result_unavailable`。没有完成任何脚本加工。 |
| 16–18 | 三个 `search_records(result_mode="local")` 调用失败：内部 `product_key` 列没有显示标签，工具要求每个列均提供 display label。 |
| 19–21 | 修正列标签后，三类完整数据在 Odoo 本地物化成功：入库托盘产品行 839、出库产品行 2,951、正库存 `stock.quant` 106,672。结果保存在本地 result_ref；模型只收到 Schema、引用和数量摘要。库存量物化耗时 34.206 秒。 |
| 22 | `execute_local_script` 尝试跨结果集去重失败：当前 Docker Odoo 未配置预加载 Python Worker 镜像。该环境错误由 Runtime 明确返回，没有改变执行环境。 |
| 23 | `create_view` 再次因缺少 `model/domain/fields/order` 失败。 |
| 24 | 再次 `describe_model(product.product)`；字段早在 Function 4 已获取，属于重复探索。 |
| 25 | 仅传一个库存 result_ref 与字段列表调用 `create_view`，仍缺少必须参数而失败。 |

ORM/本地工具累计耗时 **38.155 秒**，其中 `stock.quant` 完整本地结果物化 34.206 秒。完成请求 API 耗时 88.170 秒；最大墙钟区间是 Responses #14 长时间没有完成事件，其次是库存本地扫描。

## 链路分析与失败分类

- **知识选择效果：** Auto + Manual 机制本身工作正常。手工 Inbound/Outbound Skills 与 Auto Mapping/Stock Skill 同时进入首个请求，关联 Mapping 去重后列入 Manifest。可见工具链尝试了入库、出库及库存三种来源。
- **可见的重复/无效调用：** 用同类缺参参数重复调用 `create_view` 共四次；三次本可通过完整列定义修正的临时结果查询中，先有三次因隐藏列无标签失败；两次 `describe_model(product.product)` 重复。Agent 在成功本地物化之后没有完成 View 交付。
- **本地 Python Worker：** Agent 自主尝试脚本处理，但工具返回当前 Docker Odoo 没有预加载 Worker 镜像。此为当前运行环境配置限制；没有证据表明 Ubuntu Worker L2 有故障。本路径成功的 Local Data Workspace 查询本身不需要用 Python Worker。
- **基础能力/工程缺陷：** 有完整本地结果集，但当前 Run 没有使用完整 `create_view` 必需参数成功交付；未据此认定 View Generator 代码缺陷，也未修改代码。工具异常日志保留了底层原因，但 Function 返回用户侧为泛化错误。
- **模型工具编排：** 可见证据显示模型重复使用缺参 View 调用，并在字段已描述后再次探索；不能推断模型内部 reasoning。Model 未充分利用当前工具契约完成最后一步。
- **业务知识：** Mapping/Skill 实际加载；初次 `project.owner.name = Hoymiles` 两来源返回 0 后，模型改用订单 Owner 的 `ilike` 搜索。未对结果集合做业务核对。任务中未见明确的测试/服务单排除条件，业务范围由用户判断。
- **环境限制：** `execute_local_script` 报错 `A preloaded local Python worker image must be configured.` 对本地脚本路径构成环境限制；不是本次交付失败的唯一原因，后续仍有可修正的 `create_view` 调用。
- **任务耗时/数据：** 从 `task_started` 到 Docker `die` 事件的主墙钟耗时为 15 分 13.769 秒；当中 #14 的最后一段 pending 区间为 13 分 6.092 秒。13 个已完成 Responses 消耗大量上下文；#14 未报告 Token。完整查询数据留在本地；只有四个 sample 查询总计返回 30 行样本给模型，没有把完整订单或库存数据集返回给模型。
- **更短候选链路：** 已成功本地化三来源完整集合后，应直接以该能力支持的完整参数创建目标产品 View；如需脚本去重，应仅在 Worker 已配置的环境使用。此为基于实际工具结果的后续分析，不是本次执行中的提示或修正。

## 统一耗时口径、终止及验收状态

本报告统一使用 **Run 墙钟耗时**作为总耗时：从 Runtime `task_started` (`2026-12-09T03:06:41.935Z`) 到 Docker `die` 事件 (`2026-12-09T03:21:55.703820Z`)，共 **913,769 ms / 15:13.769**。Responses #14 的 pending 区间单列为 **786,092 ms / 13:06.092**。13 个已完成 Responses 的 API 耗时和已完成 Function 的本地执行耗时分别报告，不再与墙钟总耗时相加；第 14 次未完成请求无 Token/API 耗时统计。

用户要求终止后，执行 `docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' restart odoo`。Docker 生命周期日志记录旧容器 `die` 于 `03:21:55.703820Z`，新容器 `start` 于 `03:21:55.772558Z`。Runtime 原始事件仍为 56 条，最后一条是 Responses #14 的 `responses_request_started`，没有伪造 Runtime 终止事件。完整外部终止依据在 [termination-record.json](termination-record.json)。

## 证据与验收状态

- [脱敏 Runtime Trace](runtime-trace.json)：截至当前截点 56 个事件，含 Manifest、逐次请求、工具参数/结果、Token 与耗时；#14 只有 started 事件。
- [执行摘要](execution-summary.json)：Run/Message/知识哈希、已完成用量、逐次 Function Calling 参数与结果及统一墙钟耗时。
- [终止记录](termination-record.json)：用户授权、Docker 生命周期时间戳、旧 Run 最后事件及重启后健康状态。
- [提交前选择页面](before-send.png)；[当前 pending 页面](status-pending-responses-14.png)。
- **Auto + Manual 知识选择技术验收：PASS。**
- **PVT-02 List View 技术交付：INCOMPLETE；Run 已按用户要求终止，无链接。** Runtime 未记录 API 超时或自然结束；终止原因为用户授权的 Odoo 容器重启。
- **PVT-02 业务验收：NOT VERIFIED。** 用户尚无视图可检查。本报告不自动进入其他 PVT，也不改动系统以迎合本次模型调用。
- AWS Ubuntu 复验环境检查见 [revalidation-environment-check.md](revalidation-environment-check.md)；当前尚未执行远端 PVT-02，也未修改远端模块。
