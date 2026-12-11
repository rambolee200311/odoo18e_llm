# IP-CC-04 — PVT-07 出库订单产品明细执行报告

## 结果

Agent 在本地 Docker Odoo 的真实 Agent UI 中，以 Auto 知识选择单次完成原始任务，创建原生 List View 并返回链接。链接已通过真实 Codex 浏览器打开，页面正常渲染请求的九个列标题，订单日期列显示升序标记。

用户随后确认本次业务数据正确，并于 2026-12-09 正式判定 PVT-07 PASS、关闭本轮。该确认记录见 [`acceptance.md`](acceptance.md)。

**[打开 PVT-07 List View](http://127.0.0.1:8070/odoo/action-1202)**

技术交付和用户业务验收均通过。执行者未检查视图中的业务记录和值；业务正确性结论来自用户确认。

## 任务与执行条件

- 日期：2026-12-09（Asia/Shanghai）；数据库：`odoo18e_llm`。
- 环境：本地 Docker Desktop、Ubuntu 24.04、Python 3.11、Odoo 18 CE；Odoo 容器 `bee-smart-ipcc03-l2-odoo-1`，`http://127.0.0.1:8070/web/login` 返回 HTTP 200。macOS Odoo 的 8091 端口没有监听。
- 模型：GPT-6 Luna (`gpt-6-luna`)；知识模式：Auto；新 Thread `23394`，Message `228`，Run `8aae01c8f819489d809d6b881cce8b58`。
- 用户任务只提交一次，没有追加技术提示、人工修改参数或重试。原文见 [`user-prompt.txt`](user-prompt.txt)。
- 源码 Manifest 版本为 `18.0.1.0.16`，当前 Odoo 进程挂载该源码；数据库 `ir_module_module.latest_version` 仍为 `.15`。本次未执行模块升级，也未改代码。该版本登记差异作为环境事实保留。
- 本机 `wd_agent.worker_image` 未配置；本任务没有调用 Python Worker。

## 知识选择与 Manifest

本 Run 的 Manifest 解析完整，且 Message 中已持久化。它记录本 Run 实际选择并注入的知识，不代表模型无法利用同一 Conversation 的历史知识。

| 知识 | 版本 | Auto 选择来源 |
|---|---:|---|
| `mapping.contact` | 1 | Catalog alias `客户` |
| `mapping.outbound_order` | 1 | Catalog alias `出库`；Outbound Skill 关联去重 |
| `mapping.product` | 1 | Catalog alias `产品` |
| `skill.outbound_order` | 1 | Catalog alias `出库` |

Manifest SHA-256：`b1b07b989a5e1f59ada9759ba64003b6464da75d4a9e8fde06f5d903acfc0c13`；Knowledge Block SHA-256：`41980f200cff930a47c0c5c27c30cce7ea87ebf72784abe6390ef1903d938484`。逐份版本及内容哈希见 [`manifest.json`](manifest.json)。

## Responses 请求链路

逐次实际输入、可见输出、工具 Schema、Token 和请求时长见脱敏 [`runtime-trace.json`](runtime-trace.json)。加密 reasoning payload 已遮蔽；可见请求/输出及工具信息保留。

| 请求 | 实际输入概要 | 可见模型动作/输出 | 输入 / 输出 / 缓存 Token | API 耗时 |
|---:|---|---|---:|---:|
| 1 | 原始任务、Auto Manifest 知识、当前 ERP 上下文、Runtime 指令与工具定义 | 一次 Responses 同时发出 3 个 `describe_model`：出库产品行、出库订单、产品模型 | 6,277 / 219 / 1,174 | 5.362 秒 |
| 2 | 首轮三个模型描述及工具结果 | 调用 `search_records`，在本地按用户条件投影九列，并按日期、订单号、产品编码升序 | 7,011 / 716 / 6,274 | 8.107 秒 |
| 3 | 本地结果引用、Schema、数量和技术摘要 | 调用 `create_view`，以 `result_ref` 生成原生 List View | 8,225 / 106 / 7,008 | 4.921 秒 |
| 4 | View 创建结果 | 返回创建成功说明及 Action 链接 | 8,507 / 74 / 8,222 | 4.109 秒 |

合计 4 次 Responses；输入 **30,020 Token**、输出 **1,115 Token**、缓存输入 **22,678 Token**（缓存是输入子集）。API 请求时长合计 **22.499 秒**。Runtime `task_started` 到 `task_completed` 为 **24.659 秒**；Odoo Message 创建至完成约 **24.802 秒**，控制器记录为 **24.806 秒**。总耗时采用 Runtime 墙钟口径，API 与工具时长分别列示，不相加替代总耗时。

## Function Calling 与本地数据链路

共 **5 次 Function Calling，全部成功，无失败调用**。

| 序号 | 工具 | 执行内容与结果 | 本地耗时 |
|---:|---|---|---:|
| 1 | `describe_model` | 描述 `world.depot.outbound.order.product` 的订单关系、产品关系及数量字段 | 7 ms |
| 2 | `describe_model` | 描述出库订单号、客户参考号、订单日期、收货公司、送货国家、类型及状态等字段 | 20 ms |
| 3 | `describe_model` | 描述产品编码、名称、计量单位字段 | 12 ms |
| 4 | `search_records` | `result_mode="local"`：按 `outbound_order_id.project.owner.name ilike Hoymiles`、订单日期 `2026-09-01 <= date < 2026-10-01`、`type=outbound`、`state=confirm` 查询产品明细；源分页按 `id asc`；本地投影收货公司、送货国家、订单和产品字段。返回 `result_ref=57d4d4830b124b8383a0173d582218ba`，306 行 | 198 ms |
| 5 | `create_view` | 对同一 `result_ref` 创建 Action `1202`、View `3710`、Search View `3711`；九列按 `order_date`、`order_no`、`product_code` 升序 | 73 ms |

完整调用参数和返回结果保留在 Runtime Trace。没有调用 `discover_models`、`transform_result` 或 `execute_local_script`。306 行完整投影保留在 Odoo 本地；完整业务数据和 ID 列表没有传给模型。

## 真实浏览器检查

真实 Codex 浏览器打开 `http://127.0.0.1:8070/odoo/action-1202`，页面标题为 `[BeeSmart Agent Action] 2 Hoymiles客户2026年9月已确认正常出库订单产品明细`。页面正常显示：出库订单号、客户参考号、订单日期、收货公司、送货国家、产品编码、产品名称、订单数量、计量单位；订单日期列可见升序指示。链接和视图可用性已验证，业务行内容未读取或核对。

浏览器截图：[提交前](before-send.png)、[提交后处理中](after-send.png)、[Agent 最终回复](final-response.png)、[List View 已打开](list-view-opened.png)。浏览器状态摘要见 [`browser-summary.json`](browser-summary.json)。

## 链路效率分析

- 三个不同模型的字段说明各调用一次；首次 Responses 将它们并行提出，没有重复 `describe_model` 或 `discover_models`。
- `search_records(result_mode="local")` 与 `create_view(result_ref)` 是完成字段投影和链接交付所需的两步。没有完整数据集回传模型。
- 知识 Manifest 精确加载 Contact、Outbound Order、Product Mapping 与 Outbound Order Skill；选择结果足以支持本次模型/字段探索及查询调用，未加载无关入库或库存知识。
- 本地工具共 **310 ms**；Runtime 总时长 **24.659 秒**。主要耗时来自模型请求（22.499 秒）；没有可复现工程错误或 Worker 环境错误。
- 链路中没有可见的重复或无效 Function Calling；4 次 Responses、5 次 Function Calling 后成功交付。

## 验收状态

- 技术交付：List View 创建成功并由真实浏览器打开。
- 知识选择/Manifest：Auto 选择完整并已记录。
- 业务正确性：用户已确认本次数据正确；没有进行 Oracle 或二次业务数据核对。
- 本次 IP-CC-04 Resolver/Manifest 路径 Run 的业务验收状态为 PASS，并正式关闭 PVT-07。
- 用户关闭 PVT-07 后授权继续 PVT-10；PVT-10 已在同 Thread 完成四项任务，详见其独立报告与汇总报告。

## 证据清单

- [`user-prompt.txt`](user-prompt.txt)：实际提交的原始用户任务。
- [`preflight.json`](preflight.json)：运行前环境事实及版本差异。
- [`manifest.json`](manifest.json)：本 Run 的知识选择清单与哈希。
- [`runtime-trace.json`](runtime-trace.json)：16 个事务外 Runtime 事件，含逐次请求、工具、Token、耗时和终止事件。
- [`execution-summary.json`](execution-summary.json)：汇总统计与 Run 标识。
- [`browser-summary.json`](browser-summary.json) 与截图：真实 UI 交付和视图可用性证据。
