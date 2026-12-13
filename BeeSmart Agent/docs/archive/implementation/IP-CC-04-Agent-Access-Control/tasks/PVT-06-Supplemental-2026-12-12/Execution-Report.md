# PVT-06 权限准备后补充执行报告 — 2026-12-12

状态：**技术交付 PASS；业务结果待用户验收。** 本地 Agent Chat 中使用 GPT-6 Luna、Manual 模式且仅勾选 Inbound Order Skill，按历史任务查询后创建 51 行产品明细 List View。托盘数量乘以单托产品数量并输出小计，字段与排序符合用户原任务。

## 执行条件

- 环境：本地非生产 Docker Odoo `odoo18e_llm`，`127.0.0.1:8070`，用户 UID 1344。
- Thread / Message / Run：`34299` / `1161` / `d59d656761ce417bb7202b8359510c82`。
- 模型 / 模式：`gpt-6-luna` / Manual。唯一手工选择 `Inbound Order Skill`；Manifest 完整，SHA-256 `b88dd7e202a925486b9a2633ad3a86b064e1c19991112a63c2ac7012d94b1560`，解析到 `mapping.inbound_order`、`skill.inbound_order`。
- 使用原历史任务文本：Hoymiles、2026 年 9 月、已确认正常入库，以订单日期筛选；展示订单号、客户参考、订单日期、托盘号/数量、单托产品信息及数量小计；按订单日期、订单号、托盘号、产品编码升序。
- 8 次 Responses、8 次 Function；输入 / 缓存输入 / 输出 Token：`97,036 / 82,907 / 2,312`；Runtime `41.877s`。

## 结果与调用链路

```text
Agent Chat (UID 1344, Manual / Inbound Order Skill)
  → Message 1161 / Run d59d6567… / GPT-6 Luna
  → inbound_order Skill + Mapping Manifest
  → 描述托盘产品、父产品和产品模型
  → 首个查询包含 inbound_order_id.owner.name 路径，Function 因非法 Domain/Order 拒绝
  → GPT-6 Luna 检查日期/状态/类型并查询样本
  → 按原生临时 Record Rule 限定 Hoymiles 范围，查询 51 行托盘产品
  → 本地计算 pallets × per-pallet quantity
  → create_dataset_view 创建 Action 1328（10 列）
  → Agent Chat 返回链接与 51 行结果
```

| 顺序 | Function | 结果 | 耗时 |
|---:|---|---|---:|
| 1–3 | `describe_model` 托盘子行、入库父行、产品 | 成功，确认数量、托盘号、产品和订单关系字段 | 10 / 7 / 12 ms |
| 4 | `search_records` 托盘子行，带 `owner.name` Domain 与排序 | `invalid_domain_or_order`，没有返回数据 | 63 ms |
| 5–6 | `search_records` 两次小样本检查 | 成功；最终查询沿用 owner/type/state/date 条件 | 35 / 33 ms |
| 7 | `search_records` 托盘子行 | 成功，本地处理 51 条，包含小计表达式和四级排序 | 506 ms |
| 8 | `create_dataset_view` | 成功创建 Action 1328，10 列 | 47 ms |

模型的初次 `owner.name` 过滤路径不合法，因此 Function 返回安全的 Domain/Order 错误。模型随后通过已允许的关联关系读取样本，并重新提交任务范围 Domain。临时 Odoo Rule 606 同时将 UID 1344 对入库托盘明细限制在 Hoymiles 所有者、正常入库、未取消状态；最终查询另加 2026 年 9 月和已确认条件，因此有效数据范围仍满足任务条件。真实 Agent Chat 返回 51 行并提供 [Action 1328](http://127.0.0.1:8070/odoo/action-1328)。本报告不复核业务行值，小计内容由用户验收。

## 调用链路分析

- Agent Read 与当前 Odoo 用户 ACL/Record Rules 均允许任务模型读取；没有使用 Business API、sudo 或写入操作。
- GPT-6 Luna 对错误 Domain 自主修正并在最终 Function 中通过本地数据集计算小计；原生 Record Rule 保证最终可访问记录的 Hoymiles 所有者范围。
- Runtime 将数据集保留在 Odoo 本地，模型只接收结果结构/计数，不接收完整明细行。
- 本项一次获批提交已完成，不重提。完整的脱敏 Function 参数、错误、数据计数和每次 Responses 用量见 [Runtime Trace](evidence/runtime-trace.jsonl)。临时权限在整批验证结束后统一恢复。
