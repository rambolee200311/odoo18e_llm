# PVT-08 AWS 补充执行记录（身份偏差）

## 结论

**INVALID：本次运行不构成批准范围内的 PVT-08 验收。** 任务从 AWS 8091 的 BeeSmart Agent UI 提交并完成，但实际 Odoo 会话是 UID 2 `Administrator`；批准要求由 UID 1342 `CC04 TV User A` 执行。管理员权限下的运行不能替代测试账号 A 的验证。

独立核查发现本次已生成的交付结果确实不合格：Action 页面无法打开；结果集仅有 5 行，内容为单字符字段片段且数量为 0，和历史 285 行有效结果不匹配。记录此执行的输出缺陷，但不将其归因为普通用户权限问题或 L4 证据。按最新 CC-04 范围，不重跑 PVT-08。

## 环境与任务

- 环境：AWS `8091`，数据库 `odoo18e_llm`；没有操作 `8069`。
- 浏览器页面显示 Odoo 用户 `Administrator`。数据库核验：线程 `user_id=2`、`create_uid=2`；UID 2 是 `Administrator`。获批测试账号为 UID 1342 `CC04 TV User A`（登录名 `cc04-tv-a-20261212`）。
- UI Knowledge 模式：`Auto`。
- 实际模型：`gpt-6-luna`。
- 线程：23397；用户消息：238；Assistant 消息：239；Provider Response ID：`resp_0380c40a282d9c11006b1d3e0fef2081908a4912496b0d277d`。
- 本地 Odoo 消息元数据记录：9 次 Responses、10 次 Function Calling；输入 247,366 tokens，输出 8,158 tokens，缓存输入 214,954 tokens；Runtime 82.558 秒，Requests 合计 82.578 秒。上述为消息记录中的元数据。
- 结果链接：`/odoo/action-1208`。后续按用户要求只读打开该页面，页面报 `The Agent view resource is unavailable.`；随后核查既有结果集 671 的记录数、字段值和历史结果集 667 的月度汇总，未重新调用模型。

用户提交的任务原文：

> 统计 名称包含Hoymiles 的客户 2026 年 6 月至 9 月每个月各产品的入库订单数量和出库订单数量。  
> 仅统计已确认的正常出入库订单，以订单日期为准。  
> 显示月份、产品编码、产品名称、入库数量、出库数量及当月净入库数量。  
> 当月净入库数量等于入库数量减去出库数量，不代表实际期末库存。  
> 每个月每个产品仅显示一条记录，按月份及产品编码升序排列。  
> 返回可直接打开的 List View 链接。

## 可核实的调用链路

`Agent Chat UI（Auto） → GPT-6 Luna Responses → Function Calling（10 次） → UI 显示 execute_local_script completed → 返回 /odoo/action-1208 List View 链接`。

UI 中可见模型摘要按项目货主名称包含 Hoymiles、订单日期筛选、将入库托盘明细按托盘数展开，并使用 `execute_local_script` 汇总。消息记录显示 `gpt-6-luna`、Function 总数及最终 Action URL。

没有保存逐次 Function 参数/结果、每次请求 token、Worker PID 或 Worker RPC 明细。尝试从 AWS Odoo 运行日志提取逐调用参数及结果时，自动审批拒绝了该动作，理由是日志字段可能含业务数据或敏感内容；未尝试绕过该拒绝。故本报告仅保留 UI 可见链路与 Odoo 消息元数据，不推断未见的 Function 明细。

## Action 1208 结果核查及历史比较

- 从 Agent 消息的可见链接打开 Action 1208。Odoo 页面返回 **“The Agent view resource is unavailable.”**，浏览器中没有渲染 List View。
- 只读核实 Action 1208 指向结果集 671，owner UID 2，创建于 `2026-12-12 12:28:56`，有效期至 `2027-01-11 12:28:56`；所以当前页面错误不能解释为结果集已过期或数据库中没有该结果集。
- 结果集元数据记载 5 行，物理记录也为 5 行。其列定义是月份、隐藏产品记录 ID、产品编码、产品名称、入库数量、出库数量、净入库数量。
- 5 行实际值均不是有效业务结果：月份/产品字段只存有单字符，依次是 `o/r/d/e`、`p/r/o/d`、`u/n/i/t`、`p/a/l/l`、`q/u/a/n`；三项数量列全部为 0。没有任何行的月份符合 `2026-06` 至 `2026-09`。该形态像是把 `order`、`product`、`unit`、`pallet`、`quantity` 等字段名的字符写成了结果行；只凭现存结果不能确认具体生成原因。
- 历史 PVT-08 Action 1204 指向结果集 667，共 285 行：2026-06 为 74 行，入库 34,714、出库 8,559、净入库 26,155；2026-07 为 70 行，入库 14,544、出库 7,382、净入库 7,162；2026-08 为 72 行，入库 15,960、出库 9,007、净入库 6,953；2026-09 为 69 行，入库 13,186、出库 7,870、净入库 5,316。历史行的净入库公式均与入库减出库一致。
- 两个结果集按月份、产品编码及产品名无法匹配：Action 1208 有效月份行 0、非零数量行 0；历史 285 行全部仅存在于历史结果。故 Action 1208 的已存结果与历史 PVT-08 明显不一致，不能作为业务回归通过结果。

以上数据核查是对现存结果集的只读审阅，不重新调用模型。Action 1208 仍无法通过其 Odoo List View 页面打开；业务对比来自两个已生成结果集的字段值和汇总，不代表 Action 页面已修复。

## 安全与验收状态

- 此次运行没有更改 Agent Read grants、Business API 状态、ACL 或 Record Rules。
- 因执行用户错误，**不作为普通用户读取权限或 L4 的验收证据**。
- Action 1208 的交付物检查失败：页面资源不可用、记录数仅 5，字段内容与历史业务结果不一致。保留为这次错误身份运行的业务输出问题；根因未确定。
- 后续安排：按收敛后的 CC-04 范围不重跑 PVT-08；Action 1208 输出异常和身份偏差保留并转入后续产品综合回归。AWS 双 Worker L4 已由 UID 1343 CC04 TV User B 完成，详见 [L4 独立报告](../L4-AWS-8091-Cross-Worker-Revocation-2026-12-13/Execution-Report.md)。
