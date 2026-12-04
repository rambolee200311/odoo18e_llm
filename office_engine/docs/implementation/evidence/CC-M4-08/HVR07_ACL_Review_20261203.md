# HVR-07 ACL 配置复核与最小修正建议

**日期：** 2026-12-03  
**范围：** 仅只读检查 `odoo18e_llm` 中的模型 ACL、用户组和对应业务模块源码；未修改 ACL、用户或业务记录，未使用 `sudo()` 读取业务记录。

## 1. 结论

Administrator（`res.users` uid 2，`info.nl@panexwd.eu`）读取 `world.depot.outbound.order.pack.product` 失败的直接原因是：该模型在当前 Registry 中没有任何 `ir.model.access` 记录。`check_access_rights('read', raise_exception=False)` 返回 `False`，真实 ORM `search_count([])` 抛出 `AccessError: No group currently allows this operation.`。这不是 Record Rule 过滤导致的空结果，也不是 HVR-07 特定的权限模拟问题。

模型类在 `addons/worlddepot/models/outbound_order_pack_info.py:171-183` 声明。World Depot 模块 Manifest 加载 `security/ir.model.access.csv`，但源码 ACL 文件没有 `world.depot.outbound.order.pack.product` 条目。模型定义和 ACL 缺项位于同一业务模块，因此这是 World Depot 权限配置缺口的强证据；但 ACL 的期望授权组属于业务权限决策，实施前仍需负责人确认。

## 2. 运行时权限证据

以数据库 ORM 读取 ACL 配置，并对业务模型使用 `with_user(uid=2)` 执行非 sudo 权限检查：

| 模型 | uid 2 `read` ACL | `search_count([])` | 当前 ACL 组配置摘要 |
|---|---:|---:|---|
| `world.depot.outbound.order` | True | 3227 | Project Administrator、Project Manager、OFOUNDATION、Portal、VAS User 等 |
| `world.depot.outbound.order.product` | True | 6894 | Project Administrator、Project Manager、OFOUNDATION、Portal |
| `world.depot.outbound.order.pack.info` | True | 2001 | Inventory Administrator/User、Project Manager、OFOUNDATION |
| `world.depot.outbound.order.pack.product` | **False** | **AccessError** | **没有任何 ACL 行** |

uid 2 属于 `stock.group_stock_manager`（Inventory / Administrator）、`stock.group_stock_user`、Project Administrator/Manager 等组。它可以正常读取包装信息父模型，但不能读取包装产品子模型。包装产品模型在当前数据库也未发现对应 `ir.rule`，拒绝发生在 ACL 检查阶段。

数据库中 `pack.info` 的四条现有 ACL 均没有 `ir.model.data` 外部 ID；来源模块/创建者在现有数据库记录中为 UNKNOWN，不能将它们误称为由当前 `worlddepot/security/ir.model.access.csv` 提供。`worlddepot/security/ir.model.access.csv` 本身没有 pack info 或 pack product ACL 行。

## 3. 原始业务模块视图与关系

`world.depot.outbound.order.pack.info` 通过 `pack_product_ids` One2many 关联 `world.depot.outbound.order.pack.product`；子模型字段包括 `pack_info_id`、`product_id`、`quantity`、`lot_id`、单位和重量。其模型定义和关系位于同一 `worlddepot` Python 文件。现有表单视图的产品明细页有注释掉的布局片段，不能单凭该片段证明普通 UI 用户应有子模型读取权；但实际业务模型关系、Agent 的 HVR 计划及用户授权的 CMR 任务均显示其数据可能用于完整业务记录读取。授权范围仍由负责人决定。

## 4. 最小修正建议（待负责人确认）

如果负责人确认 Administrator 的 HVR 用户可读取该模型全部产品明细，建议仅在 `addons/worlddepot/security/ir.model.access.csv` 增加一条只读 ACL：

```csv
access_world_depot_outbound_order_pack_product_stock_manager,world.depot.outbound.order.pack.product stock manager,model_world_depot_outbound_order_pack_product,stock.group_stock_manager,1,0,0,0
```

理由：该单行授权使用现有 `stock.group_stock_manager`，不新建组；uid 2 已属于该组，且其现有 `pack.info` 读取 ACL 也覆盖 Inventory Administrator。它只授予 `read`，不授予 `write/create/unlink`；不使用 `sudo()`，不新增 Record Rule，不修改 Office Engine。

**范围影响：** Odoo ACL 是模型级授权。当前 `pack.product` 没有记录规则，因此这条 ACL 会使该组用户能读取此模型的所有记录，而不是只读本次 CMR 对应订单。该组当前本已能够读取所有 `pack.info` 行（没有模型记录规则）；但产品、批次和数量明细属于额外数据暴露。需负责人明确确认该范围后才可实施。若不接受全模型只读，应由负责人另行确定现有授权组/数据范围；本报告不自行增加规则。

## 5. HVR-07 当前状态

本次 HVR-07 Thread 5744 在第四次 `office` 调用进入 Collector 后被上述 ACL 拒绝。Provider 已收到该错误，随后停止并未生成 Candidate。Hosted CI、CMR 文件 Oracle、A4 版式、Accept/Finalize 和下载均未触达。原 HVR-07 任务、独立 Oracle 和验收口径保持不变。

在负责人确认 ACL 授权前，不修改 ACL，不运行 Collector 权限绕过，不重新调用 Provider。获批并完成模块升级、通过受影响回归后，方可使用 GPT-6 Luna 继续原始 HVR-07。

## 6. 可追溯源码及执行记录

- 模型类和关系字段：`addons/worlddepot/models/outbound_order_pack_info.py:36-77,171-183`。
- World Depot ACL 文件：`addons/worlddepot/security/ir.model.access.csv`（无 pack info / pack product 行）。
- World Depot Manifest：`addons/worlddepot/__manifest__.py`（加载该 ACL CSV）。
- HVR Provider 与 Tool 轨迹：`evidence/CC-M4-08/HVR07_RERUN_GPT6_LUNA/provider_sdk_audit.jsonl`、`agent_run_trace.json`。
- 先前的非 sudo ORM 复核：`evidence/CC-M4-08/HVR07_CMR_Rerun_Report.md`；本次按 uid 2 对照根/子模型 ACL 和 Record Rules，数值见上表。
