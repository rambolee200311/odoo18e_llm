# TV01 — 标准历史库存查询

日期：2026-12-19  
状态：PASS（标准 API 调用、完整 Dataset 物化及列表交付）

## 执行记录

- Thread 86154；Run 368b5c9681564e43a46411377da7e73a；用量记录 712。
- 模型：gpt-6-luna。新建独立 Thread；未加载 Business Skill，未向 Agent 指定 API Code、Model 或 Method。
- 原始提示词：“请查询存货分类“All / 7go”在 2026-11-11 日终的历史库存明细，按产品、批次/序列号、货位、托盘、数量和库存单位列出，并说明记录数。”
- Agent 自主选择 API Code stock.historical_inventory（Function business_api__stock_historical_inventory）并调用 1 次；实际业务参数为 inventory_category=All / 7go、history_date=2026-11-11；取得 2 行。完整 2 行物化入 Dataset，Workspace List View Action 2083 指向 wd.agent.result.row。API 调用和 View 创建合计 2 Function Calls。
- 独立 ORM 核对：Dataset Header 与实际存储行数均为 2；没有将库存明细发送给 Provider。历史库存计算口径另由 Historical-Inventory-API-Independent-Validation-Report-20261219.md 及 5 项计算测试覆盖。

## Provider 与耗时

3 Responses；12,463 input、7,738 cached、575 output、308 reasoning tokens；成本 USD 0.00095528；Run 耗时 15,848 ms。无异常重试；Hosted CI 0 次。交付为 Dataset 引用及列表入口。

## 结论边界

本任务证明 Agent 能从自然语言选择 API，并完整物化和交付结果。业务算法正确性依据独立验证报告，不以模型最终文本替代核对。
