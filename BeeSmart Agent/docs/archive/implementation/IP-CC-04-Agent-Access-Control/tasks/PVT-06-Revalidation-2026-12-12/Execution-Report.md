# PVT-06 真实任务回归 — 2026-12-12

状态：**PARTIAL / 未交付 List View**。真实 Agent UI 中 GPT-6 Luna 按 Manual 模式执行了一次，选择 Inbound Order Skill 并加载关联 Mapping。由于当前 Odoo 用户无入库托盘产品模型的普通 Read ACL，模型没有读取业务明细，也没有生成或伪造替代 List View。

## 执行条件

- 环境：本地非生产 Odoo，`http://127.0.0.1:8070`，数据库 `odoo18e_llm`，UI 用户 UID `1344`；版本 `wd_agent 18.0.1.0.34`。
- Thread / Message / Run：`34294` / `1151` / `e3ce210924c4431b9775916b76c092d7`。
- 模型：`gpt-6-luna`；Business Skills 模式：Manual；唯一勾选 `Inbound Order Skill`，未勾选其他 Skill。
- Manifest：`skill.inbound_order`（手工选择）与 `mapping.inbound_order`（Skill 关联自动加载），解析状态 complete。
- 任务：沿用 PVT-06 原始用户提示，要求按客户名 Hoymiles、2026 年 9 月订单日期、已确认正常入库筛选托盘产品明细，按托盘数乘单托产品数量计算小计，并返回 List View。
- 本 Run 共 3 次 Responses、5 次 Function；输入 / 缓存输入 / 输出 Token：`33,952 / 21,787 / 1,854`；Runtime 耗时 `20.530s`。脱敏事件见[Runtime JSONL](evidence/runtime-trace.jsonl)。

## 结果与授权路径

按用户批准，本任务临时创建 7 个 Agent Object **Read-only** grants：入库托盘产品子行、入库订单产品、入库订单、产品、计量单位、项目、联系人。grant ID `345–351`；没有授予 Create、Write 或 Unlink。结束后删除 7 个，按 ID 复查剩余 0。UID `1344` 普通 Odoo Read ACL 前置检查：`world.depot.inbound.order.products.pallet` 与 `world.depot.inbound.order.product` 为拒绝；其余 5 个支持模型允许。ACL、Record Rules 和用户组未修改。

调用链：

```text
Agent Chat（UID 1344，Manual，仅 Inbound Order Skill）
  → Message 1151 / Run e3ce2109… / GPT-6 Luna
  → 加载 inbound_order Skill + Mapping
  → describe_model(入库托盘产品 / 入库订单产品)
  → Agent Read grant 存在
  → 当前用户 Odoo ACL 拒绝这两个模型的读取
  → search_records(入库托盘产品) 同样被拒
  → 不读取业务明细，不创建 List View
  → UI 明确告知权限限制并指出不采用可能过期的派生汇总结果
```

Function 顺序：

1. `describe_model(world.depot.inbound.order.products.pallet)` 被当前用户 Odoo ACL 拒绝。
2. `describe_model(world.depot.inbound.order.product)` 被当前用户 Odoo ACL 拒绝。
3. `describe_model(world.depot.inbound.order)` 成功，返回订单类型、日期、客户参考号、货主和状态等元数据。
4. `describe_model(product.product)` 成功，返回产品编码、名称和单位元数据。
5. `search_records(world.depot.inbound.order.products.pallet)` 被当前用户 Odoo ACL 拒绝。

Agent 最终回答明确表示无法生成符合任务要求的产品明细 List View，没有给出其他模型的替代链接。此次没有业务记录进入模型输出，亦未检查业务值或数量小计。

## 调用链路分析

- 临时 Agent Read grants 未覆盖普通 Odoo ACL。两个直接入库明细模型在 Function 执行入口仍被当前用户 ACL 拒绝；这与直接数据访问采用 Agent grant 与 Odoo ACL 交集的设计相符。
- 模型在首次权限错误后继续读取有限的订单与产品元数据，之后对明细模型做一次真实查询，受到相同 ACL 拒绝。没有绕行受限模型，也没有使用受保护的派生/历史结果。
- 该 Run 验证了 Manual Skill/关联 Mapping 解析与 ACL 拒绝链；未验证完整任务交付，不能判 PVT-06 PASS。

## 恢复与状态

- 临时 Agent Read grants：创建 7，删除 7，剩余 0。
- 普通 Odoo ACL、Record Rules、用户组、Mapping、Skill、Prompt、模型策略：未修改。
- 本地 Docker Odoo 已恢复运行。
- PVT-06 保持 **PARTIAL**，不重跑已提交 Run；历史 2026-12-09 的通过证据独立保留，不替代本次用户要求的新授权路径回归。
