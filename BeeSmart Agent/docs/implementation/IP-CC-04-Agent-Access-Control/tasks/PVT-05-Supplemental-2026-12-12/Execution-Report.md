# PVT-05 权限准备后补充执行报告 — 2026-12-12

状态：**技术交付 PASS；业务结果待用户验收。** 按获批范围，本地 UI 中使用 GPT-6 Luna 执行一次 Sunrise 当前正数库存查询，成功创建 674 行的 Odoo List View，包含要求的九个字段并按指定顺序排序。

## 执行条件

- 环境：本地非生产 Docker Odoo `odoo18e_llm`，`127.0.0.1:8070`，用户 UID 1344。
- Thread / Message / Run：`34298` / `1159` / `6abc9d4ec59540c9a78ccd8332545da7`。
- 模型 / 模式：`gpt-6-luna` / Auto。知识 Manifest 完整，SHA-256 `a538f742602f1671bd305b67ecf622d12b071c9ba4fcdb67bd2ef3da4f6c51e6`，解析到 `mapping.product`、`mapping.stock`、`skill.stock`。
- 实际提交提示：查询 Sunrise 产品大类当前正数库存；限定 Sunrise 产品大类、内部库位、数量大于 0；显示仓库、库位、托盘号、产品编码、产品名称、批次、保质期、库存数量、计量单位，按仓库、库位、托盘号、产品编码升序并返回 List View。
- 6 次 Responses、9 次 Function；输入 / 缓存输入 / 输出 Token：`65,505 / 53,144 / 1,659`；Runtime `34.501s`。无 Function 失败。

## 结果与调用链路

```text
Agent Chat (UID 1344, Auto)
  → Message 1159 / Run 6abc9d4e… / GPT-6 Luna
  → manifest(product mapping + stock mapping + stock Skill)
  → stock.quant / category / location / product / lot 元数据查询
  → 产品大类限定为 Sunrise；stock.quant 限内部库位、数量 > 0
  → Agent Read + 当前 Odoo ACL/Record Rules 检查通过
  → 本地生成 674 行 dataset（完整业务行留在 Odoo）
  → create_dataset_view 创建 Action 1327（9 列、指定顺序）
  → Agent Chat 返回可直接打开的列表链接
```

| 顺序 | Function | 结果 | 耗时 |
|---:|---|---|---:|
| 1–3 | `describe_model(stock.quant/product.category/stock.location)` | 成功，读取任务字段元数据 | 12 / 4 / 5 ms |
| 4 | `search_records(product.category)` | 成功，按 Sunrise 精确名称查类别 | 13 ms |
| 5–6 | `describe_model(product.product/stock.lot)` | 成功，读取编码、名称、保质期字段元数据 | 13 / 5 ms |
| 7 | `search_records(product.category)` | 成功，按 Sunrise 名称匹配 | 7 ms |
| 8 | `search_records(stock.quant)` | 成功，本地物化 674 行；仅回传 dataset 结构摘要 | 3,543 ms |
| 9 | `create_dataset_view` | 成功创建 Action 1327，9 字段，按仓库/库位/托盘/产品编码升序 | 53 ms |

真实 Agent Chat 回复列出 **674 条**并提供 [Action 1327](http://127.0.0.1:8070/odoo/action-1327)。Function 执行链路和视图结构验证通过；没有读取业务行来评判库存金额或逐行值，最终业务内容由用户验收。

## 调用链路分析

- 此次直接数据访问满足 Agent Read 与当前 Odoo 用户 ACL/Record Rules 两条授权条件。`stock.lot` 批次关系与 `stock.quant` 查询均成功；没有使用 Business API、sudo 或写入操作。
- GPT-6 Luna 自主使用模型描述和类别搜索后再形成本地结果集；没有将完整库存行返回给模型。库存条件与排序被 Function 参数显式记录。
- 行数 674 与当前任务查询及临时授权范围一致；列表链接可由聊天直接打开。业务记录的准确性未另作独立抽样。

本项一次授权提交已完成，不重提。详细脱敏事件、Manifest、各请求 token 和 Function 参数见 [Runtime Trace](evidence/runtime-trace.jsonl)。所有临时权限留到 PVT/CMR 与 AWS L4 批次结束后统一恢复。
