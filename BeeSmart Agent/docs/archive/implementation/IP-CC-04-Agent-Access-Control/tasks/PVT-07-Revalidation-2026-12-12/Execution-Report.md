# PVT-07 真实任务回归 — 2026-12-12

状态：**PARTIAL / 业务结果未验证**。本次新授权路径真实 UI Run 创建了可打开的 List View，但筛选结果为 0 行。因此只确认 Auto Function、数据集视图创建和路由可用，不判业务任务完整 PASS，也不推断数据库中无符合条件的记录。

## 执行条件

- 环境：本地非生产 Odoo，`http://127.0.0.1:8070`，数据库 `odoo18e_llm`，UI 用户 UID `1344`；版本 `wd_agent 18.0.1.0.34`。
- Thread / Message / Run：`34295` / `1153` / `2517d2f140904b688376bfa4331d5e1b`。
- 模型：`gpt-6-luna`；Business Skills 模式：Auto。
- Manifest：`mapping.contact`、`mapping.outbound_order`、`mapping.product`、`skill.outbound_order`，解析完整。
- 用户提示：沿用 PVT-07 原始提示，查询 Hoymiles 客户 2026 年 9 月已确认的正常出库订单产品明细，显示订单/收货方/国家/产品字段，按日期、订单、产品编码升序。
- 本 Run 共 4 次 Responses、5 次 Function；输入 / 缓存输入 / 输出 Token：`33,065 / 23,612 / 1,486`；Runtime 耗时 `22.293s`。脱敏事件见[Runtime JSONL](evidence/runtime-trace.jsonl)。

## 结果与授权路径

按用户批准，本 Run 临时建立 8 个 Agent Object **Read-only** grants，涉及出库订单产品行、出库订单、产品、计量单位、项目、联系人、国家和公司，grant ID `352–359`。8 个模型的 UID `1344` 普通 Odoo Read ACL 均为允许；没有授予 Create、Write 或 Unlink。任务完成后删除 8 个，ID 复查剩余 0。ACL、Record Rules 和用户组未修改。

调用链：

```text
Agent Chat（UID 1344，Auto）
  → Message 1153 / Run 2517d2f1… / GPT-6 Luna
  → 解析 contact、outbound_order、product mappings 与 outbound Skill
  → describe_model × 3（出库产品行、出库订单、产品）
  → search_records(world.depot.outbound.order.product)
  → Agent Read 与普通 Odoo ACL 均允许；本地生成 0 行数据集
  → create_dataset_view 创建 Action 1325（0 行）
  → GPT-6 Luna 返回可打开的 List View 链接并报告 0 条
```

Function 顺序：

1. `describe_model(world.depot.outbound.order.product)`：成功。
2. `describe_model(world.depot.outbound.order)`：成功，包含收货方与送货国家关系。
3. `describe_model(product.product)`：成功。
4. `search_records(world.depot.outbound.order.product)`：本地处理，耗时 76ms；形成数据集。
5. `create_dataset_view`：创建 Action `1325`，0 行，字段为订单号、客户参考、日期、收货公司、送货国家、产品编码、产品名称、数量、单位。

真实 UI 最终回复显示筛选结果 0 条。浏览器实际打开 [Action 1325](http://127.0.0.1:8070/odoo/action-1325)，页面标题为 `1344 Hoymiles 2026年9月已确认正常出库产品明细`，可见九个要求的字段列，日期列显示升序指示。页面为空；没有读取业务行或判断业务结果的正确性。PVT-07 2026-12-09 既有用户确认 PASS 证据保留，但不替代本次新授权路径回归的空结果。

## 调用链路分析

- Agent Object Read grants 与当前用户 Odoo ACL 同时允许订单、产品及关系模型读取；不存在由 Business API 路径触发或绕过的授权。
- Auto Manifest 加载了 contact/outbound/product 所需文档。模型一次并行字段描述、一次本地 `search_records`、一次 `create_dataset_view` 即完成技术交付；没有失败 Function。
- 生成的空数据集与可打开 List View 只证明调用链和视图构造成功，不证明业务数据确实为空。用户仍需判断任务数据是否符合预期。

## 恢复与状态

- 临时 Agent Read grants：创建 8，删除 8，剩余 0。
- Odoo ACL、Record Rules、用户组、Mapping、Skill、Prompt、模型策略：未修改。
- Odoo 服务已恢复运行。
- 本次保持 **PARTIAL / 等待业务验收**；Run 不重提。
