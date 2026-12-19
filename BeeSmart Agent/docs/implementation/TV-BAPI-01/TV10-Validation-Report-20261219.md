# TV10 — Skill 引导的标准历史库存查询

日期：2026-12-19  
结论：**PASS**

## 提示词及知识版本

> 请查询存货分类“All / 7go”在 2026-11-11 日终的历史库存明细，按产品、批次/序列号、货位、托盘、数量和库存单位列出，并说明记录数。

用户没有指定 API Code、Model 或 Method。Thread 23412 的 Message 306 为 Manual 模式；运行 Manifest 明确记录公共 Skill `skill.historical_inventory_query_analysis` v1（Document 306 / Version 341，内容 SHA-256 `259c844bc6e718242b263525cc9cef328b5b3b303a8a4b3e41cdbaa376e11a0c`），以及关联 `mapping.product`、`mapping.stock`。

## 调用与结果

Agent 选择已启用 API `stock.historical_inventory` 一次，参数为 `inventory_category=All / 7go`、`history_date=2026-11-11`。Dispatcher 创建完整 2 行本地 Dataset（Header 和 ORM 持久化行数均为 2），并创建 List View Action 1227。来源结构覆盖产品、批次、货位、托盘、数量和单位；两条库存事实经本地 ORM 核对：EB2-GBB-18EU25 / 202509-7go000001，分别在 SPN/Output 为 4 Units、SPN/Stock/LOODS13/15 为 6 Units。API 摘要显示 Amsterdam 时区、无负库存警告。Agent 没有将完整业务记录发送给 Provider。

## 用量和无 Skill 对照

Run `ef34be92708d46a3b0973dc5fe78c6fa`：3 Responses、2 Function Calls（历史库存 API 一次、Dataset View 一次）；19,313 input / 17,995 cached input / 421 output / 131 reasoning tokens；13,122 ms。List View URL `/odoo/action-1227`。实际成本不可确认，价格记录缺失。

这与 TV01 的自然语言提示、分类、日期和验收目标相同；TV01 已 PASS（3 Responses、2 Function Calls、12,463 input、575 output、15,848 ms，已记录 USD 0.00095528）。两者 API 行数和交付相同，TV10 没有增加正确性收益；TV10 输入 Token 多 6,850，Provider 成本因价格表缺失不可比较。TV01 不重跑，其原报告保留。
