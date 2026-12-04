# HVR-07 CMR 复验记录（CC-M4-08）

**日期：** 2026-12-03  
**执行方式：** Odoo Shell 驱动真实 Thread / Agent / Provider / Tool 调用；不是浏览器 UI HVR。  
**结果：FAIL；未生成 Candidate。** 保留原 Thread 5724 的历史 FAIL，不覆盖原记录。

## 1. 任务与输入

复用原 HVR-07 用户任务、代表订单 `OO202611092750` 和原始 CMR 模板。未向 Agent 提供技术模型、字段、关系路径、CMR 栏目映射或单元格位置。模板副本与既有原件 SHA 相同：`11e92c52473685759555ecf8830547ee12e3e18943e2e6cb20a5e2718fd82ed1`。

Thread `5744` 使用 uid 2。Provider 显示名为 `OpenAI GPT-5.6 Luna`，实际请求模型为 `gpt-6-luna`，`reasoning_effort=none`。首个请求上下文实际载入 Outbound Order Mapping，也同时载入 Inbound Order Mapping；本轮未修改 Mapping。

## 2. 实际过程

- Provider 请求/响应：13/13；无 SDK/Provider 异常。
- Token：输入 457,426，输出 6,054，缓存输入 325,278，合计 463,480。账单费用遥测不可用，记为 UNKNOWN。
- Agent 工具调用：16 次，其中 Retriever 12 次、Office 4 次。
- Retriever 自主探索了出库订单、订单产品、包装信息、包装产品和库存拣货相关模型；实际读到 1 张订单、3 条出库产品明细及 1 条拣货记录。
- Office 前三次调用因计划结构错误被拒绝：`source_query must be an object`（Provider 请求中该值看起来确为 object）、根查询误含 One2many、关系字段误列入父 collection 字段。Agent 按回执调整了计划。
- 第四次 Office 调用进入 Collector，但在读取 `world.depot.outbound.order.pack.product` 时返回 AccessError。该错误出现在下一次实际 Provider 请求的 tool 消息中，Agent 随后说明无法完成。
- Candidate 数量 0；Hosted CI 0 次；输出 XLSX、文件 Oracle、Candidate/Accept/Finalize/下载均未触达。

最终答复称当前账号没有该模型的读取权限，并请求管理员授权。工作簿没有被改写。

## 3. 权限根因核验

在同一数据库、同一 uid 2 上以非 sudo ORM 只读复核：

| 对象 | `read` ACL | 搜索结果 |
|---|---:|---|
| `world.depot.outbound.order.pack.info` | True | `search_count([]) = 2001` |
| `world.depot.outbound.order.pack.product` | False | `AccessError: No group currently allows this operation.` |

Provider 审计中的第四次 Office tool 回复与 ORM 结果一致。权限拒绝属于现有 ACL 边界；本次没有绕过权限或修改 ACL。

Agent 获得的订单产品明细和包装信息并不足以完成其自行规划的全套包装关系读取；Agent 选择停止而没有生成带空白/缺失说明的 Candidate。因此，本次业务任务未完成。当前证据支持的直接阻断是 `world.depot.outbound.order.pack.product` 读取权限拒绝；前三次计划错误已被 Agent 修正，不是最后阻断原因。

## 4. HVR 判定

| 验收项 | 状态 | 证据 |
|---|---|---|
| 原任务及原模板输入 | PASS | `run_manifest.json`、`first_request_context.json`、模板 SHA |
| GPT-6 Luna 真实 Agent / Provider | PASS（执行链） | `provider_sdk_audit.jsonl`，13 请求/响应 |
| 自主模型/关系探索及 Collector 计划 | PARTIAL | `agent_run_trace.json`，多模型 describe、订单和产品明细 search、Collector 计划 |
| Collector / Hosted CI | FAIL / NOT REACHED | Collector 在受限关系模型读取处停止；Hosted CI 0 次 |
| Candidate 与 XLSX | NOT REACHED | Candidate 0；无输出文件 |
| 独立业务 Oracle / A4 版式 | NOT REACHED | 无输出文件 |
| 用户确认、Finalize、下载 | NOT REACHED | 无 Candidate |
| 浏览器 UI | NOT REACHED | 当前 IAB 标签页列表为空；`open_in_codex` 排队后复查仍为空。未到登录页面，故本次不是通过登录或下载限制导致的核心失败。 |

**总体：FAIL。** 本轮已完成真实 Agent 核心尝试；没有把 Shell 执行说成 UI HVR，也没有将权限失败改写为浏览器阻断。是否调整验收用户的读取权限属于权限决策，本轮未擅自处理。

## 5. 证据

- `run_hvr07_agent.py`：本轮 Shell 执行脚本，保持原任务和订单；唯一运行环境差异为输出目录。
- `first_request_context.json`：首个 Provider 请求任务、Tool Schema 和 system context。
- `provider_sdk_audit.jsonl`：13 轮实际 Chat Completions 请求/响应及第四次 Office 权限错误回执。
- `agent_run_trace.json`：持久化消息、16 次工具调用、候选及 Token 汇总。
- `run_manifest.json`：运行参数、模板 SHA、结果状态。
- 同目录原模板副本：SHA 与原始 HVR-07 一致。



## 6. ACL 配置复核（2026-12-03）

补充只读核查确认：`world.depot.outbound.order.pack.product` 的运行时 `ir.model.access` 记录数为 0，Administrator uid 2 的 `read` ACL 返回 False，普通 `search_count([])` 被 AccessError 拒绝。对照模型中，出库订单、订单产品、包装信息分别可读取 3227、6894、2001 条；Administrator 属于 Inventory Administrator (`stock.group_stock_manager`) 及 Project Administrator/Manager。pack.product 没有 Record Rule 记录，因此是模型 ACL 缺项，而非记录规则过滤。

源码定义位于 `addons/worlddepot/models/outbound_order_pack_info.py`，而 `addons/worlddepot/security/ir.model.access.csv` 没有该子模型的 ACL 行。`pack.info` 的四条运行时 ACL 没有 XML ID，来源模块/创建者未知。

**待负责人决策的最小建议：** 在 World Depot ACL CSV 为现有 `stock.group_stock_manager` 增加该模型只读权限（`perm_read=1`，其余为 0）。这会授权该组读取该模型全部记录；当前 pack.product 无记录规则，故需负责人明确接受该数据范围。建议方案详见 `HVR07_ACL_Review_20261203.md`。负责人批准前不修改 ACL、不使用 `sudo()`、不重跑 Provider。

## 历史记录说明

以上正文记录的是 ACL 修正前 Thread 5744 的失败与当时权限状态。负责人随后批准只读 ACL 范围，升级和后续复验见 [`HVR07_CMR_Rerun_Report_20261203_Addendum.md`](HVR07_CMR_Rerun_Report_20261203_Addendum.md)。正文保留为历史记录，不代表修正后的当前权限状态。
