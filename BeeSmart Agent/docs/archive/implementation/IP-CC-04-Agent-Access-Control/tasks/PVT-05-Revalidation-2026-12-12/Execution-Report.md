# PVT-05 真实任务回归 — 2026-12-12

状态：**PARTIAL / 未完整交付**。真实 UI 中按 Auto 模式执行一次，模型调用库存 Functions 并创建了可直接打开的 Odoo List View。但最终视图为 0 行，且当前 Odoo 用户无 `stock.lot` Read ACL，无法读取批次关系。

## 执行条件

- 环境：本地非生产 Odoo，`http://127.0.0.1:8070`，数据库 `odoo18e_llm`，UI 用户 UID `1344`；版本 `wd_agent 18.0.1.0.34`。
- Thread / Message / Run：`34293` / `1149` / `57a3e409ba8d442dbf0e66c718b37645`。
- 模型：`gpt-6-luna`；Business Skills 模式：Auto。解析到 `mapping.product`、`mapping.stock`、`skill.stock`。
- 任务提示：查询 Sunrise 产品大类的当前正数库存，要求仓库、库位、托盘号、产品编码、产品名称、批次、保质期、数量、单位，按仓库、库位、托盘号、产品编码升序，并返回可直接打开的 List View。
- 本 Run 共 7 次 Responses、6 次 Function；输入 / 缓存输入 / 输出 Token：`80,966 / 67,528 / 3,250`；运行时间 `41.248s`。事件摘要见[脱敏 Runtime JSONL](evidence/runtime-trace.jsonl)。

## 结果与授权路径

按用户批准，本 Run 仅临时建立下列 8 个 Agent Object **Read-only** grants（记录 ID `337–344`），没有 Create、Write 或 Unlink。任务结束后删除 8 个，按 ID 复查剩余 0；普通 Odoo ACL 与 Record Rules 未修改。

调用链：

```text
Agent Chat（UID 1344，Auto）
  → Message 1149 / Run 57a3e409… / GPT-6 Luna
  → 解析 product 与 stock mapping、stock Skill
  → search_records(stock.quant)
  → Agent Object Read 临时 grant 通过
  → 当前用户 Odoo ACL 检查关系目标
       stock.lot：拒绝读取
  → 模型调整查询后，在本地创建空数据集
  → create_dataset_view 创建 Action 1324（0 行）
  → UI 返回 0 条并说明批次字段受 ACL 限制
```

Function 顺序与结果：

1. `search_records(stock.quant)` 因当前用户无法读取关系目标失败。
2. `describe_model(stock.quant)` 读取到库存数量、仓库、位置、托盘、批次、保质期和计量单位字段定义。
3. 再次 `search_records(stock.quant)`，仍因关系目标 ACL 被拒。
4. `create_model_view(stock.quant)` 被当前 Odoo 用户对 `stock.lot` 的 Read ACL 拒绝。
5. `search_records(stock.quant)` 通过本地结果集路径完成，耗时 57ms；没有把库存行返回模型。
6. `create_dataset_view` 建立 Action `1324`，结果行数为 0。视图字段为 `warehouse, location, pallet, product_code, product_name, expiration_date, quantity, uom`；因批次关系权限缺失，视图字段中没有批次号。

Agent 最终回复显示符合条件 0 条，并说明当前用户无 `stock.lot` 权限。浏览器实际打开 [Action 1324](http://127.0.0.1:8070/odoo/action-1324)，页面标题为 `1344 Sunrise 产品大类—当前内部库存`，可见仓库、库位、托盘号、产品编码、产品名称、保质期、库存数量及计量单位列，列表为空。本报告不判断查询条件或业务记录的正确性。

## 调用链路分析

- 临时 Agent Object Read grant 没有绕开 Odoo ACL。`stock.lot` 是 `stock.quant.lot_id` 的关系目标；用户原生 ACL 拒绝后，查询/视图路径报错。没有提升用户组、授予 native ACL 或使用 sudo。
- GPT-6 Luna 自主尝试了直接查询、模型描述、重新组织查询及数据集视图。查询受到 ACL 限制后仍交付空列表，最终答复披露 0 条和批次字段限制；因此只证明 Auto Function 链路及空视图创建，不构成 PVT-05 业务任务通过。
- 真实浏览器确认 Action 1324 可打开，验证了 Function 返回的直接 Odoo 路由和列表列定义；空结果不能说明业务库确实没有符合条件的库存，本次不作该业务判断。

## 恢复与状态

- 临时 Agent Read grant：创建 8，删除 8，剩余 0。
- 普通 ACL、Record Rules、用户组、Mapping、Skill、Prompt、模型策略：未修改。
- Odoo 服务撤权后已恢复，容器状态 Up，端口映射 `127.0.0.1:8070→8069`。
- 本项保留为 **PARTIAL**，不重跑已提交任务；独立证据见本目录 `evidence/runtime-trace.jsonl`。
