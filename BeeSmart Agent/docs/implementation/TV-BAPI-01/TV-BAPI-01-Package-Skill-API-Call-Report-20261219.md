# TV-BAPI-01 — Package Skill 引导 API 调用小样本验证

日期：2026-12-19  
结论：**PASS（限本次 2 行小样本的 Package Skill 引导调用及结果核对）**  
边界：不代表完整 TV01–TV05 验收，不验证 Local Data Workspace、Worker、Excel 或大数据量任务。

## 1. 测试执行

- 环境：现有 Docker Odoo `8070`，数据库 `odoo18e_llm`；Odoo 用户 `Administrator`，当前公司 `World Depot B.V.`，用户时区 `Europe/Amsterdam`。
- 独立 Thread：`86153`，Run：`ffeee55766f04106babddf54aa0137ae`，Message：`2247`。
- Provider / Model：已配置 OpenAI Responses Provider / `gpt-6-luna`。
- 知识模式：`Manual`；明确选择且仅选择 **Package Skill**。Odoo 保存的 Knowledge Manifest 状态为 `complete`，document `skill.package`，公开 Skill v1，version id 9，内容 SHA-256：`cd9d2932e9098d1c252cc34b855378c5c059d26463eb815020ea453c0e6a438f`。
- 原始用户提示词与无 Skill 项完全相同：

  > 请查询存货分类“ All / 7go ”在 2026-11-11 日终的历史库存明细，列出产品、批次/序列号、货位、托盘、数量和库存单位，并说明记录数。

提示词没有给出 API Code、Model 或 Method。Skill 只作为业务指导；API 是否可调用仍由 Registry 启用状态与 Dispatcher 决定。

## 2. API 选择与调用证据

Agent 通过 `Package Skill` 的库存/历史移动口径并结合 API 自身描述，选择已启用 API `stock.historical_inventory`，Function：`business_api__stock_historical_inventory`。

Provider 实际请求参数：

```json
{
  "inventory_category": "All / 7go",
  "history_date": "2026-11-11"
}
```

- API 调用：1 次；无重试、无其他 Function。
- 返回记录：2 行；时区 `Europe/Amsterdam`，负库存数 0。
- API Function 耗时：66 ms（Runtime 日志）。
- Workspace：未调用，系统开关保持关闭。
- Direct 返回使 2 行库存明细进入 Provider Responses。与无 Skill 验证复用同一 2 行样本，详见自主选择报告的数据传输边界。

## 3. 结果与独立预期核对

本地 Odoo ORM/Dispatcher 与独立 ORM 重算得到相同的 2 行预期，规范化 SHA-256 均为 `d62f5f5b59279e60111606a0ed408f2dbbe6693c8be82e2082bc3b5d87109c1b`：

| 产品编码 | 批次 | 货位 | 托盘 | 数量 | 单位 |
|---|---|---|---|---:|---|
| EB2-GBB-18EU25 | 202509-7go000001 | SPN/Output | 无 | 4 | Units |
| EB2-GBB-18EU25 | 202509-7go000001 | SPN/Stock/LOODS13/15 | P02024053000003-7go000001-0001 | 6 | Units |

Agent 给出日期、时区、分类、批次/序列号、货位、托盘、数量与库存单位；记录数为 2、无负库存，均与预期一致。没有创建/修改/删除正式库存记录。

## 4. Provider 用量、成本与耗时

Usage Ledger 状态为 `complete`，按实际 Provider 返回记录：

| Responses | 输入 Token | Cached Input | 输出 Token | Reasoning Token | Function Call | Provider 耗时 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 8,869 | 0 | 136 | 72 | 1 | 4,216 ms |
| 2 | 9,427 | 8,866 | 331 | 63 | 0 | 4,674 ms |
| 合计 | 18,296 | 8,866 | 467 | 135 | 1 | 8,890 ms |

Run 总耗时：10,092 ms；API Function：66 ms；Provider 实际成本：**USD 0.00150076**。没有异常、重试或无效调用。相较无 Skill 验证，本次输入 Token 增加 12,508、成本增加 USD 0.000885475；其中包含显式加载的 Skill 及第二个独立 Thread 的上下文开销。两次 Responses 仍是调用 API 并让模型解读其返回值的必要链路。

## 5. 与无 Skill 执行对照及边界

两个独立 Thread 使用同一自然语言提示、同一 API、参数、2 行预期及 Administrator 权限。两次都自主发现并调用 API，最终数据均匹配本地预期；本次小样本任务没有观察到 Package Skill 对结果正确性或 API 选择的额外收益，且 Token/成本更高。Skill 为本次任务提供了相关库存业务背景，但不能赋予 API 权限；API 的授权仍来自已启用状态及 Dispatcher 检查。

本项只证明小数据场景的 Skill 加载与调用边界。它不证明 Skill 对复杂历史库存需求的普遍效果，也不替代完整 TV01–TV05。大数据/二次计算尚受 Business API→Workspace 通用交付缺口及 Odoo 容器 Worker 限制影响。

