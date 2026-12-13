# PVT-02 权限准备后补充执行报告 — 2026-12-12

状态：**PARTIAL / 未满足完整任务条件；本次获批的单次补充执行已结束，不重提。** GPT-6 Luna 成功合并正数库存与未取消出库来源，建立 69 项产品档案 List View；两种入库明细来源在当前 Odoo 运行上下文中被拒绝，因此不是三来源完整并集。

## 执行与前置条件

- 环境：本地非生产 Docker Odoo `odoo18e_llm`，`127.0.0.1:8070`，用户 UID 1344。
- Thread / Message / Run：`34297` / `1157` / `6d08df047cdc49b1a59df31220a52a0e`。
- 模型与知识模式：`gpt-6-luna` / Auto + Manual；Manifest 完整，SHA-256 `55d4a0add91371eda87b86516700029dbb17f05d82762c2fb0ff533eb884ccf9`。解析到 `mapping.contact`、`mapping.inbound_order`、`mapping.outbound_order`、`mapping.product`、`mapping.stock`、`skill.inbound_order`、`skill.outbound_order`、`skill.stock`。
- 4 次 Responses，7 次 Function；输入 / 缓存输入 / 输出 Token：`97,153 / 71,570 / 2,589`；Runtime `30.540s`。
- 19 个模型的 Agent Read grant 为 ID 360–378，临时 Odoo Read 组 ID 256，相关 ACL ID 1624–1626，Record Rule ID 604–607；均在本 Run 开始前创建。Run 的 Function 错误显示入库 ACL 拒绝。随后新的 Odoo Shell 核验中，UID 1344 当前对这两个模型的 Odoo ACL、空记录访问及 Agent Read 均通过。运行时拒绝与后续 Shell 状态不一致，现有审计数据不足以确认该差异是权限提交时序、会话上下文还是规则缓存所致；归类为**测试运行访问上下文不一致，根因未定**，不据此判产品退化。

## 调用链与结果

```text
Agent Chat (UID 1344)
  → Message 1157 / Run 6d08df04… / GPT-6 Luna
  → 完整知识 Manifest
  → Product 字段描述成功
  → 入库托盘子行 search_records：Agent grant 通过，Odoo 当前用户访问拒绝
  → 出库产品行及 stock.quant 本地查询成功，投影至 product.product
  → 入库父产品行 search_records：Odoo 当前用户访问拒绝
  → 模型尝试未注册的 world.depot.inbound.order.product.details，Agent grant 拒绝
  → create_recordset_view 建立 Action 1326，69 项，仅出库与正数库存来源
  → UI 明示结果不包含入库来源
```

| 顺序 | Function | 关键结果 | 耗时 |
|---:|---|---|---:|
| 1 | `describe_model(product.product)` | 成功，返回八个任务字段的元数据 | 25 ms |
| 2 | `search_records(world.depot.inbound.order.products.pallet)` | `odoo_model_access_denied`；未读取该来源 | 7 ms |
| 3 | `search_records(world.depot.outbound.order.product)` | 成功，3 个来源行投影为产品记录 | 50 ms |
| 4 | `search_records(stock.quant)` | 成功；本地处理 43,352 个匹配来源行，得到 69 个产品，不向模型返回完整业务行 | 671 ms |
| 5 | `search_records(world.depot.inbound.order.product)` | `odoo_model_access_denied`；未读取该来源 | 5 ms |
| 6 | `search_records(world.depot.inbound.order.product.details)` | `object_agent_denied`；该模型不在授权模型集 | 8 ms |
| 7 | `create_recordset_view` | 成功创建 Action 1326，69 项，按 `default_code asc, id asc`，八个任务字段 | 63 ms |

UI 可见答复为部分结果，并明确指出入库托盘产品明细及托盘组模型不可读。列表路由：[Action 1326](http://127.0.0.1:8070/odoo/action-1326)。本报告不检查或披露业务行值，不把部分结果判为业务 PASS。

## 调用链路分析

- 两个登记模型的 Object Read 准备不等于普通 Odoo ACL 自动放行。Function Trace 中的 `odoo_model_access_denied` 是 Runtime 对当前 Odoo 用户访问检查的拒绝；它没有绕过 ACL、Record Rules 或使用 sudo。
- 任务模型在第一次拒绝后继续处理出库与库存来源，并交付 69 项可用部分结果；没有把这份视图描述成三来源完整结果。
- 在运行开始前已有临时权限记录，且之后新 Shell 会话检查通过；这组证据不足以断定运行时为何仍拒绝。该不一致记录为环境/执行上下文问题，不能从这一 Run 推导成产品能力退化。
- 本项已使用授权的一次补充提交额度；不重复提交。权限在全部获批任务结束后统一恢复。

完整的脱敏事件序列、每次请求用量、Manifest 摘要及每个 Function 的参数/耗时/结果见 [Runtime Trace](evidence/runtime-trace.jsonl)。
