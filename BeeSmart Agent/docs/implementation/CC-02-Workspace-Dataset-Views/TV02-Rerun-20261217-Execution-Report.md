# TV02 — Sunrise 分类库存投影重跑报告（2026-12-17）

## 执行信息

- 环境：本地非生产 Docker Odoo，数据库 `odoo18e_llm`，端口 8070。
- 模块：`wd_agent 18.0.1.0.46`。
- 用户：`CC-02 Business Read HVR`，UID 1629；普通业务用户，非系统管理员，未加入 TV-PRIVATE-SKILL-01 专项限制组。
- Knowledge Mode：Auto；实际模型 `gpt-6-luna`。
- Thread / Message / Run：41504 / 1736 / `d84d5aa04b7441ed82236e1672c8312a`。
- Knowledge Manifest：`0be8302fada54c8a0de3714872f7e83400c8c12f17465ccd752ee7c3694ae416`；解析完整，引用 `mapping.product` v1、`mapping.stock` v1、`skill.stock` v1。
- 任务状态：Run completed；完整 Dataset、只读 List Action 和浏览器交付成功。新 Run 不覆盖 12-16 的传输中断历史。

任务原文（使用用户此前指定的筛选修订）：

> 请列出产品分类名称包含 Sunrise 的当前库存明细，生成可打开的列表，显示产品编码、产品名称、仓库、库位、批次、现存数量和预留数量。

## 交付核验

- 新建 Action **1493**、List View **4055**、Search View **4056**；Action 固定使用 `wd.agent.result.row` 并显式绑定自己的 List/Search View。
- Dataset Header **1257** 属于 UID 1629，`row_count=968`；独立 ORM 只读计数亦为 968 行。浏览器打开 `http://localhost:8070/odoo/action-1493`，显示 1–80 / 968。
- 七列均在实际 UI 出现：产品编码、产品名称、仓库、库位、批次、现存数量、预留数量。关系投影来源为 `product_id.default_code`、`product_id.name`、`warehouse_id.name`、`location_id.complete_name`、`lot_id.name`；数量取 `quantity`、`reserved_quantity`。
- Runtime 最终答复将结果限定为产品分类名称包含 Sunrise 且现存数量大于 0。本提示词只指定了 Sunrise 分类，未指定数量下限；因此 `quantity > 0` 是模型加入的业务假设，正/零/负库存是否均应纳入由用户确认。968 行是本次实际完整物化的结果集行数，不推定它等于所有可能的 Sunrise 库存记录。
- UI 未显示新建、编辑或删除业务记录入口。只读保护的服务端及 RPC 自动化证据沿用 CC-02 已通过的 L1/L2。

## Responses、Usage 与费用

全部 Response 为 completed，返回模型 `gpt-6-luna`。费用是本地内部定价快照，不是 Provider 账单核对。Hosted CI 未启用（0 次调用、0 会话）。

| # | Response ID | Input | Cached | Output | 响应耗时 ms | Function calls |
|---:|---|---:|---:|---:|---:|---:|
| 1 | `resp_0a3c0bede32bd52c006b233999c28c8195a702866295c224e9` | 9,066 | 0 | 585 | 7,620 | 1 |
| 2 | `resp_0a3c0bede32bd52c006b2339a193f88195918d0d738f2cef5e` | 9,697 | 9,063 | 568 | 7,803 | 1 |
| 3 | `resp_0a3c0bede32bd52c006b2339ac4000819597b03470ed6555b5` | 10,646 | 9,694 | 117 | 4,146 | 1 |
| 4 | `resp_0a3c0bede32bd52c006b2339b080d88195bc59f27102bcc86a` | 10,917 | 10,643 | 164 | 4,436 | 0 |
| **合计** | — | **40,326** | **29,400** | **1,434** | **24,005** | **3** |

- Runtime：29.592 s；Usage Ledger Function 耗时：2,937 ms；本地内部消费：USD `0.00237645`（`cost_status=complete`）。

## Function 调用链

| 序号 | Function Call ID | 调用 | 结果 |
|---:|---|---|---|
| 1 | `call_yKTxuotZZLuaqgwK1ICHrxBq` | `describe_model` | 完成；检查库存和关联字段。7 ms。 |
| 2 | `call_NcamSyBQ0Z25gzECvZJonlY6` | `search_records` | 完成；完整物化 968 行本地 Dataset，产品、仓库、库位、批次的 Many2one 字段全部完成投影。2,898 ms。 |
| 3 | `call_7nZ4dndvxNTPtey3aBH0y6av` | `create_dataset_view` | 完成；创建 Action 1493、只读 List View 4055。29 ms。 |

链路为 Auto Knowledge Manifest → 字段探查 → 当前用户 ORM 库存查询及关系投影 → 完整 Dataset → Dataset-only List View → 用户打开 Action 1493。无 `AgentObjectAccessError`，未补权限、绕过 Record Rules、修改 Worker 或重新尝试模型调用。

## 验收结论

- TV02 技术交付：**PASS**（关系投影、完整物化、只读 Action 及 UI 打开）。
- 业务筛选边界：**待用户确认**；`quantity > 0` 未由提示词明确提出。
- 真实 UI 页面证据见 [TV01/TV02 2026-12-17 浏览器证据](evidence/cc02-tv01-tv02-rerun-20261217-ui.md)。Runtime 事件见本地 Odoo 日志及对应 run_id。
