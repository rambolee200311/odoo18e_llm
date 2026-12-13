# PVT-02 真实任务回归 — 2026-12-12

状态：**PARTIAL / 未完整交付**。本次按用户指定的原始任务仅提交一次。GPT-6 Luna 成功读取出库与正库存来源并创建 120 条产品档案 List View；入库来源被当前 Odoo 用户 ACL 拒绝，Agent 明确将结果标注为不完整。

## 执行条件

- 环境：本地非生产 Docker Odoo，数据库 `odoo18e_llm`，UI 用户 ID `1344`，`wd_agent 18.0.1.0.34`。
- Thread / Message / Run：`34292` / `1147` / `2bfcfbd0ce354c18af2c7c56ed29d412`。
- 模型：`gpt-6-luna`；知识模式：Auto + Manual；手工选择 `Inbound Order Skill` 与 `Outbound Order Skill`，没有手工选其他 Skill。
- 用户提示：沿用 PVT-02 Run-05 的原始任务文本，要求合并 Hoymiles 未取消正常入库、未取消正常出库及正数库存的有效产品，去重并交付八字段产品 List View。
- 实际调用 3 次 Responses、6 次 Function。输入 / 缓存输入 / 输出 Token：`73,226 / 47,181 / 3,122`；Runtime 总耗时 `32.607s`，Responses 等待合计 `28.605s`。每次请求输入输出与使用量、工具参数和返回摘要见 [脱敏 Runtime JSONL](evidence/runtime-trace.jsonl)。

## 结果与授权路径

按用户授权，本 Run 前只为本任务涉及的模型临时创建 11 个 Agent Object **Read-only** grant，未授予 Create/Write/Unlink；任务完成后 11 个 grant 全部删除。普通 Odoo ACL 和 Record Rules 未变更。

调用链：

```text
Agent Chat (用户 1344)
  → Message 1147 / Run 2bfcfbd0… / GPT-6 Luna
  → 可信 Runtime Function 调用
  → Agent Object Read 检查通过
  → 当前用户 Odoo ACL 检查
       入库 pallet 行：拒绝 odoo_model_access_denied
       出库行、stock.quant：允许并在 Odoo 本地生成 Result
  → 合并已授权的出库与库存来源
  → create_recordset_view 创建 Action 1323
  → Agent 返回明确标注缺少入库来源的部分结果
```

Function 顺序与结果：

1. `discover_models` 返回 0 项。
2. `describe_model(product.product)` 返回产品档案字段元数据。
3. `search_records(world.depot.inbound.order.products.pallet)` 因用户无该模型 Read ACL 被拒；错误为 `odoo_model_access_denied`，没有读取入库数据。
4. `search_records(world.depot.outbound.order.product)` 通过当前用户 ACL，返回 3 个来源行并生成本地 `product.product` Result。
5. `search_records(stock.quant)` 通过当前用户 ACL，在 Odoo 本地处理 `120,282` 条来源记录，形成 120 个有效正库存产品；完整业务行没有作为 Function 输出交给模型。
6. `create_recordset_view(product.product)` 创建 Action `1323`，本地视图为 120 条记录，字段为编码、名称、类别、单位、条码、重量、体积、HS Code，按产品编码升序。

UI 最终答复写明“未能纳入未取消正常入库订单中的产品”且结果不完整。真实浏览器打开 [Action 1323](http://127.0.0.1:8070/odoo/action-1323)，页面标题为 `1344 Hoymiles 有效产品（出库订单与当前正数库存）`，显示 `1–80 / 120` 及八个字段。该 List View 是部分结果，不能作为完整 PVT-02 验收通过证据。未核验业务记录和值。

## 调用链路分析

- Object Read grant 只满足 Agent 对象授权；它没有覆盖普通用户的 Odoo ACL。入库 pallet 模型在 Object 检查通过后，由 Odoo ACL 正确拒绝，证明两条授权在直接数据访问路径上取交集。
- 模型仍自主选择了三个业务来源。入库来源失败后，它继续使用已授权的出库和库存来源并交付可用的部分视图，同时在最终答复披露缺项；本 Run 内没有重复尝试入库访问。
- `discover_models` 的 0 结果没有推进任务，后续 `describe_model` 和三路来源查询均有明确作用。库存来源查询处理量最大（120,282 条），但在本地完成约 1.98 秒，完整记录未返回给模型。
- 结果创建符合原始任务的交付形式，但完整性条件未满足。可能的缩短链路只能在适当用户拥有入库模型 ACL 的前提下讨论；本次不修改 ACL、用户组、Mapping、Skill、Prompt 或模型策略，不重跑已提交任务。

## 恢复

- 临时 Agent Read grant：创建 11，删除 11，剩余 0。
- 普通 Odoo ACL、Record Rules、Settings 组和其他临时权限：未修改。
- 本地 Docker Odoo 已恢复运行。
- 证据保留在本报告和 `evidence/runtime-trace.jsonl`；历史 PVT-02 Runs 未覆盖。
