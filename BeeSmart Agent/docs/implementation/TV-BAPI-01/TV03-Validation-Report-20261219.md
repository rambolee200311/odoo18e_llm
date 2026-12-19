# TV03 — 跨存货大类合并汇总

日期：2026-12-19  
状态：PASS（跨类取数、合并、汇总及独立核对）

## 执行记录

- Thread 86156；Run 3ccd39d475a945eba2729dd91abd5df5；用量记录 714。
- 模型：gpt-6-luna。独立新 Thread；无指导 Skill，无 API Code/Model/Method 指示。
- 原始提示词：“请查询产品 EB2-GBB-18EU25、CF0011、CF0012 在 2026-11-11 日终的历史库存，按产品和货位汇总数量，并显示计量单位。”
- Agent 通过 product.product 查询目标产品和分类；选择 API Code stock.historical_inventory（Function business_api__stock_historical_inventory），对 All / 7go 与 All / SUNRISE 两个分类各以 history_date=2026-11-11 调用一次，共 2 次；来源 Dataset 分别 2 行及 673 行（合计 675）。本地 Worker 按任务筛选 73 行并汇总为 56 组，生成只读 List View。
- 独立 ORM 从完整来源 Dataset 重算产品/货位/计量单位分组，得到 56 组；与派生 Dataset 全部数值一致，Header 记录数和持久化行数一致。没有将完整明细发送至模型。

## Provider 与耗时

8 Responses；41,181 input、36,580 cached、2,611 output、1,572 reasoning tokens；8 Function Calls；成本 USD 0.002245825；耗时 43,653 ms。无失败重试；Hosted CI 0 次。

## 结论边界

验证了跨两个存货分类重复调用、完整 Dataset 合并/筛选及汇总。结果核对以独立 ORM 重算为依据。
