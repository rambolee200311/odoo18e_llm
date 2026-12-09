# PVT-08 AWS Run 01 执行报告

## 结论

- **技术链路：PASS。** GPT-6 Luna 在真实 Odoo Agent UI 中完成 ORM 本地提取、Python Worker 加工、临时数据集保存、`create_dataset_view` 和原生 List View 交付；Worker 在 Ubuntu rootless Podman 中运行。
- **用户业务验收：待用户确认。** 仅核实 Action 链接、List View 加载、列标题和分页。未核查业务记录、数量计算、客户范围或排序值。
- 原始任务只提交一次，没有追加提示、人工修改脚本或重试用户任务。模型在同一 Run 内根据两次工具错误自行修正查询，再继续完成任务。
- 运行中实际使用的 Skill 是 Inbound v3、Outbound v2、Stock v2。PVT-02 Run 05 中“首次知识发布事务未提交”的配置偏差另行保留，不影响本 Run Manifest。

## 环境与原始任务

- 主机：AWS Ubuntu 24.04.5 LTS x86_64，`ip-172-31-37-109`。
- Odoo 测试实例：`odoo18e_llm`，PostgreSQL `127.0.0.1:5555`，Odoo `127.0.0.1:8091`；进程 PID `183495`，以普通用户 `ubuntu` 运行。
- `wd_agent` 数据库模块版本：`18.0.1.0.17`。本地与远端 Manifest、Runtime、Worker Executor、View Generator 四个关键文件 SHA-256 一致。
- Podman 4.9.3，`rootless=true`，cgroup manager 为 systemd；Worker 镜像 `localhost/wd-agent-worker:18.0.1.0.15`。现有配置：60 秒、256 MB、1 CPU、64 PID。该镜像已有 IP-CC-03 Ubuntu L2 验收证据，本轮未重建镜像。
- 8069 上的 `ginlong` 进程未停止或修改。预检只发出一次未认证的 `/web/login` 状态请求（HTTP 200）；没有登录、查询该实例数据库或写入数据。
- Thread `23394`，Message `228`，Run `5612e1d0e86944ccad28838aba27caeb`；模型 `gpt-6-luna`；知识选择模式 Auto。
- 完整预检见 [preflight.json](preflight.json)，真实 UI 证据见 [before-send.png](before-send.png) 和 [after-send.png](after-send.png)。

本次提交给 Agent 的原始任务：

> 统计 名称包含Hoymiles 的客户 2026 年 6 月至 9 月每个月各产品的入库订单数量和出库订单数量。  
> 仅统计已确认的正常出入库订单，以订单日期为准。  
> 显示月份、产品编码、产品名称、入库数量、出库数量及当月净入库数量。  
> 当月净入库数量等于入库数量减去出库数量，不代表实际期末库存。  
> 每个月每个产品仅显示一条记录，按月份及产品编码升序排列。  
> 返回可直接打开的 List View 链接。

## 实际 Knowledge Manifest

Manifest 在首次 Responses 请求前写入成功，`resolution_status=complete`。

- Manifest SHA-256：`4e695235e01128c60ae698278851306b6d249156b785bd8de7dc1191beebcc13`
- Knowledge Block SHA-256：`b15ff1abeb2bc01ad70b6364243bf546298c9d49946cf88e5bf156ac828bda38`

| 知识文档 | 版本 | 自动选择来源 |
|---|---:|---|
| Contact Mapping | v1 | 客户别名 |
| Inbound Order Mapping | v1 | 入库别名、现有复合订单兼容规则、Inbound Skill 关联 |
| Outbound Order Mapping | v1 | 出库别名、现有复合订单兼容规则、Outbound Skill 关联 |
| Product Mapping | v1 | 产品别名 |
| Stock Mapping | v1 | 库存别名、Stock Skill 关联 |
| Inbound Order Skill | v3 | 入库别名、现有订单知识选择规则 |
| Outbound Order Skill | v2 | 出库别名、现有订单知识选择规则 |
| Stock Skill | v2 | 库存别名 |

本次没有加载 Project Mapping、Project Skill 或 Package Skill。每份正文哈希、知识来源和 Manifest 原文见 [manifest.json](manifest.json)。

## Responses 与工具调用

共 **6 次 Responses、8 次 Function Calling**；其中 2 次 `search_records` 因 Domain/Order 被拒绝，后续在同一 Run 内修正。总输入 **154,247 Token**、输出 **3,999 Token**、缓存输入 **127,530 Token**（包含在输入 Token 中）。Responses API 请求耗时合计 **55.993 秒**；Runtime 端到端耗时 **59.353 秒**；Function 执行耗时合计 **2.047 秒**。API 没有提供可从本日志确认的费用，本报告不估算。

| Responses | 输入 / 输出 / 缓存 Token | 请求耗时 | 可见结果及后续原因 |
|---:|---:|---:|---|
| 1 | 22,669 / 847 / 1,633 | 11.908 秒 | 发起入库、出库两次本地查询；两次都返回 `invalid_domain_or_order`，模型根据错误调整 Domain/Order。 |
| 2 | 23,604 / 743 / 22,666 | 7.548 秒 | 两次查询均成功；得到入库、出库数据集引用及 Schema/数量。模型随后增加产品身份键以便按产品合并。 |
| 3 | 24,915 / 1,101 / 23,601 | 12.611 秒 | 重新提取两类订单数据，并加入隐藏的 `product_id` 列。随后调用 Python Worker 汇总。 |
| 4 | 26,676 / 1,058 / 24,912 | 12.245 秒 | 调用 `execute_local_script`；Worker 处理成功。模型随后把新数据集交给 View Function。 |
| 5 | 28,048 / 134 / 26,673 | 6.148 秒 | 调用 `create_dataset_view`，创建原生 List View。随后模型组织最终回复。 |
| 6 | 28,335 / 116 / 28,045 | 5.533 秒 | 返回 List View 链接，任务自然结束。 |

逐请求输入/输出、Function 参数/返回、异常、脚本正文、Token 和耗时见 [runtime-trace.jsonl](runtime-trace.jsonl)。Trace 共 28 条事件；没有把完整业务行或完整 ID 列表传给模型。

### Function Calling 明细

| 序号 | Function | 具体执行及返回 | 耗时 |
|---:|---|---|---:|
| 1 | `search_records` | 入库产品子行，日期区间 2026-06-01 至 2026-10-01、状态 `confirm`、类型 `inbound`、项目 Owner 名称 `ilike Hoymiles`；首次 Domain/Order 无效，返回 `invalid_domain_or_order`。 | 14 ms |
| 2 | `search_records` | 出库产品行，同一日期区间及客户条件、状态 `confirm`、类型 `outbound`；首次 Domain/Order 无效，返回 `invalid_domain_or_order`。 | 9 ms |
| 3 | `search_records` | 修正后重查入库。结果集 `ca2990fc61974e878b25206fe55607b4`，354 行，1 批。 | 187 ms |
| 4 | `search_records` | 修正后重查出库。结果集 `64bb6ede6e6b4f219262dfa20e45421a`，1,174 行，3 批。 | 518 ms |
| 5 | `search_records` | 入库再次提取，增加隐藏字段 `product_id.id` 作为产品分组键。结果集 `2fe071628de948a088e48f2749220156`，354 行。 | 148 ms |
| 6 | `search_records` | 出库再次提取，增加同一产品分组键。结果集 `3ceac00c8ac849b892e0939f8028a42f`，1,174 行，3 批。 | 473 ms |
| 7 | `execute_local_script` | 输入上述两个数据集；Python Worker 分 4 页读取 1,528 行，7 次 Worker RPC，耗时 678 ms，产生 285 行新数据集 `98b5f57888684313b441778a71a03888`。脚本按月份和产品 ID 累加；入库量使用单托数量 × 托盘数，出库量使用订单数量，计算净入库量并按月份/产品编码排序。 | 679 ms |
| 8 | `create_dataset_view` | 使用单个数据集引用，展示月份、产品编码、产品名称、入库数量、出库数量、当月净入库数量，按月份及产品编码升序。返回 Action `/odoo/action-1204`、Action ID 1204、View ID 3713、记录数 285。 | 19 ms |

## 完整链路与效率分析

`Auto Knowledge → 两次初始 search_records 失败 → 两次修正查询 → 两次增加产品 ID 的重复提取 → execute_local_script → create_dataset_view → 用户回复`。

- 第一次两次查询的错误是模型生成的 Domain/Order 与所选模型契约不兼容。运行时返回可见错误后，模型在同一任务中自主改用稳定 `id asc` 并完成提取；没有代码修改或人工补充。
- 初始查询没有包含稳定的产品身份键，后续为避免仅靠产品名称/编码聚合而重复查询两类源数据各一次。这两次重取可视为本链路中唯一明显的冗余成功读取；更短的候选路径是在首轮投影中直接包含隐藏 `product_id.id`，但本次没有修改工具或 Prompt。
- 显式提取的成功源数据为入库 354 行和出库 1,174 行；模型只收到本地结果引用、字段 Schema、数量和技术摘要。完整数据集保留在 Odoo/Worker 本地。
- Python Worker 运行成功；`execute_local_script` 的结果直接进入 `create_dataset_view`，证明新 Dataset Function 与 Linux Worker 的完整串联可用。
- 285 行及字段/排序来自工具返回和浏览器页码，只作为技术交付信息；开发者未核对业务正确性。没有 Oracle、第二次业务查询或额外核验。
- 未通过本次执行修改代码、Prompt、Mapping 或 Skill。

## 浏览器交付

最终链接：[打开 PVT-08 月度出入库 List View](http://127.0.0.1:8091/odoo/action-1204)。真实 IAB 打开后显示原生列表，标题为“2 Hoymiles 客户 2026年6月至9月各产品月度入库、出库及净入库数量”，可见六个指定列；页面显示 `1-80 / 285`。浏览器证据见 [list-view-opened.png](list-view-opened.png) 和 [browser-summary.json](browser-summary.json)。

业务记录、值、分组及统计口径仍由用户判断；本次没有执行额外业务数据核对。

## 验收状态

- Ubuntu Linux Python Worker 端到端调用：**PASS**。
- `create_dataset_view` 工具调用及结果集 List View 技术交付：**PASS**。
- 真实浏览器打开、六列呈现和分页：**PASS**。
- 用户业务结果：**待确认**。
- PVT-08 本轮结论：**技术通过；业务验收未完成，等待用户检查**。
- Runtime 与测试 Odoo 保持运行，以供用户审阅；本次结束后确认没有遗留 Worker 容器。
