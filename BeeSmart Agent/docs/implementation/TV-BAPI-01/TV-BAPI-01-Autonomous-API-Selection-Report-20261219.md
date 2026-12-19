# TV-BAPI-01 — 无 Skill 自主 API 选择小样本验证

日期：2026-12-19  
结论：**PASS（限本次 2 行小样本的自主 API 选择与返回核对）**  
边界：不代表完整 TV01–TV05 验收，不验证 Local Data Workspace、Worker、Excel 或大数据量任务。

## 1. 测试执行

- 环境：现有 Docker Odoo `8070`，数据库 `odoo18e_llm`；Odoo 用户 `Administrator`，当前公司 `World Depot B.V.`，用户时区 `Europe/Amsterdam`。
- Thread：`86152`，Run：`831263db8372496ebbd2a972b964039a`，Message：`2245`。
- Provider / Model：已配置 OpenAI Responses Provider / `gpt-6-luna`。
- 知识模式：`Manual`，已持久化 Knowledge Manifest `documents=[]`，无 Business Skill 或手工 Skill 被加载。
- 原始用户提示词：

  > 请查询存货分类“ All / 7go ”在 2026-11-11 日终的历史库存明细，列出产品、批次/序列号、货位、托盘、数量和库存单位，并说明记录数。

提示词没有给出 API Code、Model、Method 或技术调用步骤。

## 2. API 发现与调用证据

Agent 自主选择已启用 API：`stock.historical_inventory`，Function：`business_api__stock_historical_inventory`。

Provider 实际请求参数：

```json
{
  "inventory_category": "All / 7go",
  "history_date": "2026-11-11"
}
```

- API 调用：1 次；无重试、无其他 Function。
- 返回记录：2 行；日期 `2026-11-11`，时区 `Europe/Amsterdam`，负库存数 0。
- API Function 耗时：262 ms（Runtime 日志）。
- Workspace：未调用，系统开关保持关闭。
- Direct 返回使这 2 行库存明细进入本次后续 Provider Responses。该验证按用户授权的小样本范围执行；相同 2 行也会在第二项 Skill 验证中再次传输，因此本轮实际 Provider 收到 4 个行记录副本（2 行 × 2 次验证），唯一业务行仍为 2 行，低于获准的 6 行上限。

## 3. 结果与独立预期核对

通过当前 Administrator 的 Odoo ORM/Dispatcher 本地核对，并以独立 ORM 重算完成比对；没有使用 SQL。API 两行内容为：

| 产品编码 | 批次 | 货位 | 托盘 | 数量 | 单位 |
|---|---|---|---|---:|---|
| EB2-GBB-18EU25 | 202509-7go000001 | SPN/Output | 无 | 4 | Units |
| EB2-GBB-18EU25 | 202509-7go000001 | SPN/Stock/LOODS13/15 | P02024053000003-7go000001-0001 | 6 | Units |

独立预期与 Dispatcher 返回行列表规范化 SHA-256 均为 `d62f5f5b59279e60111606a0ed408f2dbbe6693c8be82e2082bc3b5d87109c1b`；两者完全一致。Agent 回答了正确日期、时区、精确分类、2 行、对应批次/货位/托盘、4 与 6 Units，且报告无负库存。表格中的产品显示名做了轻微格式规范化，产品编码及业务值一致。

## 4. Provider 用量、成本与耗时

Odoo Usage Ledger 状态为 `complete`，以下均为实际 Provider 返回及项目账本记录：

| Responses | 输入 Token | Cached Input | 输出 Token | Reasoning Token | Function Call | Provider 耗时 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2,634 | 0 | 98 | 38 | 1 | 4,526 ms |
| 2 | 3,154 | 2,631 | 291 | 54 | 0 | 4,928 ms |
| 合计 | 5,788 | 2,631 | 389 | 92 | 1 | 9,454 ms |

Run 总耗时：11,595 ms；API Function：262 ms；Provider 实际成本：**USD 0.000615285**。没有异常、重试或无效调用。两次 Responses 是先选 API/提交 Function，再读取 Function output 并生成答案的必要链路。

## 5. 结论限制

本项证明当前配置下，模型可以仅依据自然语言任务和已启用 API 的 Description、Schema、Usage Instructions 自主选择并正确调用 API；小数据 API 结果与本地 ORM 预期一致。它不证明大数据传输安全，不代表完整 TV01–TV05 通过。现有 Direct 路径确实会把 Function 返回行传给 Provider；后续大结果必须先解决通用 Dataset 交付设计并通过评审。

