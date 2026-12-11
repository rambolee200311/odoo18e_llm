# PVT-02 Hoymiles 产品档案：第1–9轮执行报告

执行日期：2026-12-04。实际环境：`odoo18e_llm` 数据库、Odoo Agent Runtime、GPT-6 Luna/Sol 和 Codex 内置浏览器。

数据行数是所有 `search_records` 响应中返回行的累计实例数，重复记录会重复计入，不表示去重产品数，也不代表唯一数据集大小。缓存 Token 是输入 Token 的子集。

## 总体结论

- 第1–8轮均未交付经任务要求的完整结果：第3轮 Action 975 和第6轮 Action 976 都只覆盖部分业务范围，第6轮又由用户人工核查判定为部分失败。第9轮通过 Odoo 本地结果引用完成了 List View 技术交付，并在浏览器打开 Action 978；业务记录集合与字段值由用户在该视图判断，本轮未做独立 Oracle 核查。
- 第3轮 GPT-6 Sol 创建了 `/odoo/action-975`，但 Agent 自己注明范围仅覆盖库存和已生成库存移动，未证明涵盖所有订单产品。
- 第6轮 GPT-6 Luna 创建 `/odoo/action-976`，真实浏览器确认原生 List View 可打开。用户随后人工核查判定为**部分失败**：视图数据并非 Hoymiles 客户的订单及产品。创建参数中的 Domain 只有有效产品和正数库存条件，没有 Hoymiles 订单归属条件。我们没有读取或核对其业务记录。
- 第7轮首个 Responses 请求包含入库、出库、产品 Mapping，不包含任何 Skill。Agent 没有调用 `create_view`，拒绝将不完整样本当作完整结果。
- 第8轮将订单客户归属规则补入两份 Skill；Luna 实际使用 `project.owner.name ilike "Hoymiles"` 查询订单产品行，但受 100 行返回上限影响未能完成去重并集，没有创建 View。
- 第7轮相较第6轮少4次工具调用、输入 Token 减少约49.6%、累计 Search 返回行从406降为206；耗时从59.226秒增至63.343秒。每种条件仅执行一次，不能据此断言 Skill 的因果效果。

## 九轮汇总

| 轮次 | 模型 / 上下文 | 耗时 | Responses 完成/开始 | Function Calling | Token 输入 / 输出 / 缓存 | Search 返回行实例 | 结果 |
|---|---|---:|---:|---|---:|---:|---|
| 第1轮 | GPT-6 Luna；Luna；无 Mapping/Skill | ≥144.366s（中断，未完成） | 17/18 | 85（discover_models 7, describe_model 17, search_records 61） | 167,270 / 10,539 / 146,395 | 4,042 | 被中断；无 View |
| 第2轮 | GPT-6 Luna；Luna；有 Mapping 优先文字，无 Mapping/Skill 内容 | 139.661s | 14/14 | 50（discover_models 2, describe_model 17, search_records 31） | 169,781 / 11,201 / 116,887 | 1,706 | 完成；无 View，询问测试单规则 |
| 第3轮 | GPT-6 Sol；Sol Medium；有 Mapping 优先文字，无 Mapping/Skill 内容 | 80.130s | 8/8 | 32（describe_model 14, search_records 17, create_view 1） | 199,570 / 4,438 / 161,512 | 223 | Action 975；范围部分，未证完整 |
| 第4轮 | GPT-6 Luna；Luna；仅入库 Mapping/Skill | 68.661s | 8/8 | 24（discover_models 1, describe_model 13, search_records 10） | 129,163 / 4,743 / 85,953 | 606 | 完成；无 View |
| 第5轮 | GPT-6 Luna；Luna；双 Mapping/双 Skill | 65.558s | 6/6 | 25（describe_model 16, search_records 8, discover_models 1） | 123,117 / 5,288 / 78,541 | 606 | 完成；无 View |
| 第6轮 | GPT-6 Luna；Luna；新版提示词、双 Mapping/双 Skill | 59.226s | 7/7 | 19（describe_model 12, search_records 6, create_view 1） | 95,559 / 4,560 / 72,471 | 406 | Action 976；用户人工核查：部分失败 |
| 第7轮 | GPT-6 Luna；Luna；双 Mapping，无 Skill | 63.343s | 7/7 | 15（describe_model 10, search_records 5） | 48,212 / 4,967 / 32,561 | 206 | 完成；未创建 View |
| 第8轮 | GPT-6 Luna；双 Mapping、已更新双 Skill | 48.543s | 5/5 | 14（describe_model 9, search_records 5） | 46,018 / 3,386 / 27,007 | 305 | 使用 `project.owner.name`；无 View |
| 第9轮 | GPT-6 Luna；双 Mapping、双 Skill；本地结果模式 | 46.166s | 6/6 | 16（describe_model 6, search_records 9, create_view 1；其中2次工具失败） | 52,038 / 3,047 / 41,117 | 20 | 本地查询源记录124,072行；Action 978，浏览器打开，视图报告129条 |


第1轮的 Token 只累计已完成的17次 Responses；第18次请求已开始但没有完成，任务至少运行到144.366秒后被中断。因此该耗时不是完整任务耗时。

## 逐次 Responses 链路

下表逐次列出 Responses 耗时、Token、该次模型输出的工具调用名称，以及进入该次请求的业务记录行数。精确调用参数和结果摘要保存在每轮 `execution.json`；完整 Runtime 请求、模型输出、工具参数及返回结果保存在对应 `*.raw.log`。原始日志可能含业务记录值，文件权限仅限当前用户。

### 第1轮：gpt-6-luna，144.366s

| Req | API耗时 ms | Token 输入 / 输出 / 缓存 | Function Calls | 本次请求输入业务行数 | Search 返回摘要 |
|---:|---:|---:|---|---:|---|
| 1 | 6054 | 2,316 / 178 / 0 | discover_models×3 | 0 | — |
| 2 | 7097 | 2,577 / 93 / 2,313 | discover_models×3 | 0 | — |
| 3 | 5586 | 2,753 / 67 / 2,574 | discover_models×1 | 0 | — |
| 4 | 5276 | 2,849 / 227 / 2,750 | describe_model×5 | 0 | — |
| 5 | 5965 | 4,068 / 342 / 2,846 | describe_model×5 | 0 | — |
| 6 | 6068 | 5,646 / 153 / 4,065 | search_records×1 | 0 | res.partner 5/5 |
| 7 | 7335 | 6,093 / 125 / 5,643 | search_records×1 | 5 | project.project 1/1 |
| 8 | 4938 | 6,317 / 222 / 6,090 | search_records×2 | 1 | world.depot.inbound.order: error; world.depot.outbound.order: error |
| 9 | 4914 | 6,583 / 161 / 6,314 | search_records×2 | 0 | world.depot.inbound.order 10/536，截断; world.depot.outbound.order 10/1800，截断 |
| 10 | 5818 | 7,465 / 242 / 6,580 | search_records×2 | 20 | world.depot.inbound.order 100/528，截断; world.depot.outbound.order 100/1747，截断 |
| 11 | 5708 | 14,058 / 284 / 7,462 | describe_model×3 | 200 | — |
| 12 | 10185 | 14,691 / 808 / 14,055 | describe_model×4 | 0 | — |
| 13 | 7478 | 16,159 / 552 / 14,688 | search_records×4 | 0 | world.depot.inbound.order 0/0; world.depot.outbound.order 0/0; world.depot.inbound.order.product 2/831，截断; world.depot.outbound.order.product 2/2951，截断 |
| 14 | 7668 | 17,074 / 521 / 16,156 | search_records×3 | 4 | world.depot.inbound.order 0/0; world.depot.outbound.order 2/2; stock.quant 5/106672，截断 |
| 15 | 10459 | 18,076 / 813 / 17,071 | search_records×3 | 7 | stock.quant 5/43352，截断; stock.quant 5/835，截断; world.depot.outbound.order 2/2 |
| 16 | 9319 | 19,718 / 798 / 18,073 | search_records×4 | 12 | world.depot.inbound.order.product 0/0; world.depot.inbound.order.products.pallet 1/839，截断; world.depot.outbound.order.product 1/2951，截断; stock.quant 1/43352，截断 |
| 17 | 29998 | 20,827 / 4,953 / 19,715 | search_records×39 | 3 | world.depot.inbound.order.products.pallet 100/839，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.inbound.order.products.pallet 39/839; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.outbound.order.product 51/2951 |
| 18 | 未完成 | 0 / 0 / 0 | 无工具调用 | 3,790 | — |
每次工具调用的完整参数及结果摘要：[`gpt-6-luna/attempt-1-interrupted.json`](gpt-6-luna/attempt-1-interrupted.json)。

### 第2轮：gpt-6-luna，139.661s

| Req | API耗时 ms | Token 输入 / 输出 / 缓存 | Function Calls | 本次请求输入业务行数 | Search 返回摘要 |
|---:|---:|---:|---|---:|---|
| 1 | 6393 | 2,351 / 116 / 0 | discover_models×1 | 0 | — |
| 2 | 5333 | 2,496 / 318 / 2,348 | describe_model×6 | 0 | — |
| 3 | 6745 | 4,016 / 280 / 2,493 | describe_model×5, discover_models×1 | 0 | — |
| 4 | 5783 | 5,189 / 172 / 4,013 | search_records×1 | 0 | res.partner 5/5 |
| 5 | 5024 | 5,635 / 137 / 5,186 | search_records×1 | 5 | project.project 1/1 |
| 6 | 6763 | 5,867 / 363 / 5,632 | describe_model×3 | 1 | — |
| 7 | 5344 | 6,664 / 254 / 5,864 | describe_model×1 | 0 | — |
| 8 | 7105 | 7,103 / 280 / 6,661 | search_records×2, describe_model×1 | 0 | world.depot.inbound.order 10/528，截断; world.depot.outbound.order 10/1747，截断 |
| 9 | 9904 | 8,473 / 882 / 7,100 | describe_model×1, search_records×3 | 20 | world.depot.inbound.order 0/0; world.depot.outbound.order 0/0; stock.quant 5/251763，截断 |
| 10 | 11905 | 9,781 / 1,166 / 8,470 | search_records×3 | 5 | world.depot.inbound.order.product 1/831，截断; world.depot.inbound.order.products.pallet 1/839，截断; world.depot.outbound.order.product 1/2951，截断 |
| 11 | 12900 | 11,186 / 1,343 / 9,778 | search_records×9 | 3 | world.depot.inbound.order.product 100/831，截断; world.depot.inbound.order.product 100/831，截断; world.depot.inbound.order.product 100/831，截断; world.depot.inbound.order.product 100/831，截断; world.depot.inbound.order.product 100/831，截断; world.depot.inbound.order.product 100/831，截断; world.depot.inbound.order.product 100/831，截断; world.depot.inbound.order.product 100/831，截断; world.depot.inbound.order.product 31/831 |
| 12 | 6482 | 23,784 / 370 / 11,183 | search_records×3 | 831 | world.depot.inbound.order.product 0/0; world.depot.inbound.order.products.pallet 1/839，截断; world.depot.outbound.order.product 1/2951，截断 |
| 13 | 10105 | 24,381 / 996 / 23,781 | search_records×9 | 2 | world.depot.inbound.order.products.pallet 100/839，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.inbound.order.products.pallet 100/848，截断; world.depot.inbound.order.products.pallet 39/839 |
| 14 | 35420 | 52,855 / 4,524 / 24,378 | 无工具调用 | 839 | — |
每次工具调用的完整参数及结果摘要：[`gpt-6-luna/attempt-2-mapping-priority.json`](gpt-6-luna/attempt-2-mapping-priority.json)。

### 第3轮：gpt-6-sol，80.130s

| Req | API耗时 ms | Token 输入 / 输出 / 缓存 | Function Calls | 本次请求输入业务行数 | Search 返回摘要 |
|---:|---:|---:|---|---:|---|
| 1 | 6648 | 2,351 / 360 / 0 | describe_model×8 | 0 | — |
| 2 | 6907 | 4,301 / 256 / 2,348 | describe_model×4, search_records×2 | 0 | res.partner 5/5; project.project 4/4 |
| 3 | 7074 | 18,195 / 550 / 4,298 | search_records×5, describe_model×1 | 9 | project.project 1/1; world.depot.inbound.order.product 2/831，截断; world.depot.inbound.order.products.pallet 2/839，截断; world.depot.outbound.order.product 2/2951，截断; stock.quant 2/43352，截断 |
| 4 | 10431 | 27,216 / 713 / 18,192 | search_records×4 | 9 | product.product 2/69，截断; world.depot.outbound.order.product 100/2951，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.inbound.order.product 0/0 |
| 5 | 17820 | 35,057 / 1,556 / 27,213 | search_records×3, describe_model×1 | 202 | world.depot.outbound.order 1/201，截断; world.depot.inbound.order 1/85，截断; product.product 1/113，截断 |
| 6 | 9590 | 36,903 / 455 / 35,054 | search_records×3 | 3 | world.depot.outbound.order 0/0; world.depot.inbound.order 0/0; world.depot.outbound.order 0/0 |
| 7 | 9460 | 37,510 / 433 / 36,900 | create_view×1 | 0 | — |
| 8 | 5113 | 38,037 / 115 / 37,507 | 无工具调用 | 0 | — |
每次工具调用的完整参数及结果摘要：[`gpt-6-sol-medium/execution.json`](gpt-6-sol-medium/execution.json)。

### 第4轮：gpt-6-luna，68.661s

| Req | API耗时 ms | Token 输入 / 输出 / 缓存 | Function Calls | 本次请求输入业务行数 | Search 返回摘要 |
|---:|---:|---:|---|---:|---|
| 1 | 5744 | 3,342 / 148 / 0 | discover_models×1 | 0 | — |
| 2 | 4787 | 3,519 / 369 / 3,339 | describe_model×6 | 0 | — |
| 3 | 8571 | 5,248 / 536 / 3,516 | search_records×1, describe_model×3 | 0 | res.partner 5/5 |
| 4 | 8076 | 6,416 / 648 / 5,245 | describe_model×2, search_records×3 | 5 | world.depot.inbound.order: error; world.depot.outbound.order: error; stock.quant 100/251763，截断 |
| 5 | 7831 | 11,617 / 523 / 6,413 | describe_model×1, search_records×2 | 100 | world.depot.inbound.order 100/1594，截断; world.depot.outbound.order 100/3136，截断 |
| 6 | 7565 | 27,661 / 487 / 11,614 | describe_model×1 | 200 | — |
| 7 | 8648 | 28,171 / 839 / 27,658 | search_records×4 | 0 | project.project 1/1; world.depot.inbound.order.product 100/831，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.outbound.order.product 100/2951，截断 |
| 8 | 12265 | 43,189 / 1,193 / 28,168 | 无工具调用 | 301 | — |
每次工具调用的完整参数及结果摘要：[`gpt-6-luna-business-skill/execution.json`](gpt-6-luna-business-skill/execution.json)。

### 第5轮：gpt-6-luna，65.558s

| Req | API耗时 ms | Token 输入 / 输出 / 缓存 | Function Calls | 本次请求输入业务行数 | Search 返回摘要 |
|---:|---:|---:|---|---:|---|
| 1 | 6637 | 4,904 / 491 / 0 | describe_model×9 | 0 | — |
| 2 | 6150 | 6,909 / 378 / 4,901 | search_records×1, describe_model×4 | 0 | res.partner 5/5 |
| 3 | 18330 | 8,368 / 1,171 / 6,906 | search_records×4 | 5 | project.project 1/1; world.depot.inbound.order 100/528，截断; world.depot.outbound.order 100/1747，截断; stock.quant 100/43352，截断 |
| 4 | 10337 | 28,359 / 982 / 8,365 | discover_models×1, describe_model×3 | 301 | — |
| 5 | 6064 | 30,016 / 459 / 28,356 | search_records×3 | 0 | world.depot.inbound.order.product 100/831，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.outbound.order.product 100/2951，截断 |
| 6 | 15969 | 44,561 / 1,807 / 30,013 | 无工具调用 | 300 | — |
每次工具调用的完整参数及结果摘要：[`gpt-6-luna-business-skill/fifth-execution.json`](gpt-6-luna-business-skill/fifth-execution.json)。

### 第6轮：gpt-6-luna，59.226s

| Req | API耗时 ms | Token 输入 / 输出 / 缓存 | Function Calls | 本次请求输入业务行数 | Search 返回摘要 |
|---:|---:|---:|---|---:|---|
| 1 | 7886 | 4,993 / 608 / 0 | describe_model×10 | 0 | — |
| 2 | 9995 | 7,135 / 1,029 / 4,990 | search_records×1, describe_model×1 | 0 | res.partner 5/5 |
| 3 | 5667 | 8,518 / 166 / 7,132 | search_records×1 | 5 | project.project 1/1 |
| 4 | 6928 | 8,762 / 572 / 8,515 | search_records×4 | 1 | world.depot.inbound.order.product 100/831，截断; world.depot.inbound.order.products.pallet 100/839，截断; world.depot.outbound.order.product 100/2951，截断; stock.quant 100/251763，截断 |
| 5 | 6320 | 21,332 / 360 / 8,759 | describe_model×1 | 400 | — |
| 6 | 13028 | 21,749 / 1,227 / 21,329 | create_view×1 | 0 | — |
| 7 | 7658 | 23,070 / 598 / 21,746 | 无工具调用 | 0 | — |
每次工具调用的完整参数及结果摘要：[`gpt-6-luna-prompt-adjustment/execution.json`](gpt-6-luna-prompt-adjustment/execution.json)。

### 第7轮：gpt-6-luna，63.343s

| Req | API耗时 ms | Token 输入 / 输出 / 缓存 | Function Calls | 本次请求输入业务行数 | Search 返回摘要 |
|---:|---:|---:|---|---:|---|
| 1 | 5918 | 2,948 / 400 / 0 | describe_model×8 | 0 | — |
| 2 | 6057 | 4,645 / 318 / 2,945 | search_records×1 | 0 | res.partner 5/5 |
| 3 | 5054 | 5,257 / 152 / 4,642 | search_records×1 | 5 | project.project 1/1 |
| 4 | 9651 | 5,504 / 795 / 5,254 | describe_model×1 | 1 | — |
| 5 | 13837 | 6,322 / 1,524 / 5,501 | describe_model×1 | 0 | — |
| 6 | 8032 | 7,903 / 552 / 6,319 | search_records×3 | 0 | world.depot.inbound.order.product 0/0; world.depot.inbound.order.products.pallet 100/848，截断; world.depot.outbound.order.product 100/2951，截断 |
| 7 | 11549 | 15,633 / 1,226 / 7,900 | 无工具调用 | 200 | — |
每次工具调用的完整参数及结果摘要：[`gpt-6-luna-mapping-no-skill/execution.json`](gpt-6-luna-mapping-no-skill/execution.json)。

### 第8轮：gpt-6-luna，48.543s

| Req | API耗时 ms | Token 输入 / 输出 / 缓存 | Function Calls | 本次请求输入业务行数 | Search 返回摘要 |
|---:|---:|---:|---|---:|---|
| 1 | 7039 | 5,175 / 390 / 0 | describe_model×8 | 0 | — |
| 2 | 7146 | 6,801 / 389 / 5,172 | describe_model×1 | 0 | — |
| 3 | 5075 | 7,341 / 222 / 6,798 | search_records×1 | 0 | res.partner 5/5 |
| 4 | 7145 | 7,702 / 598 / 7,338 | search_records×4 | 5 | inbound.order.product 0/0; inbound.order.products.pallet 100/839，截断; outbound.order.product 100/2951，截断; stock.quant 100/251760，截断 |
| 5 | 16075 | 18,999 / 1,787 / 7,699 | 无工具调用 | 300 | — |
每次工具调用的完整参数及结果摘要：[`gpt-6-luna-mapping-skill-v2/execution.json`](gpt-6-luna-mapping-skill-v2/execution.json)。


## 各轮链路结论与差异

### 第1轮：Luna 初轮

- 首个 Responses 上下文没有入库、出库或产品 Mapping，也没有 Skill。模型反复调用 `discover_models`（7次），最终触发17次已完成 Responses、85次工具调用，其中61次 `search_records`。
- Search 工具累计返回4,042行实例；入库托盘子行和出库产品行被反复分页。第18次 Responses 已开始，输入含大量先前查询结果，但该请求未完成；没有 `create_view` 或最终结果。
- 任务至少运行144.366秒后被中断。原始证据在 `gpt-6-luna/attempt-1-interrupted-runtime-events.raw.log`。

### 第2轮：Luna + Mapping 优先文字提示

- 用户文字要求优先使用 Mapping，但首个 Responses 实际输入仍没有 Mapping 文档或 Skill 内容。提示模型优先用 Mapping，与把 Mapping 文本加载到上下文是不同的事。
- 14次 Responses、50次工具调用（discover 2、describe 17、search 31），累计返回1,706行实例；模型将入库产品行分页到 offset 800，仍没有 `create_view`。最终回复询问测试单规则，没有交付 View。

### 第3轮：GPT-6 Sol Medium 对照

- 首个 Responses 没有 Mapping/Skill 文件内容，但执行条件含 Mapping 优先文字提示。8次 Responses、32次工具调用（describe 14、search 17、create_view 1），耗时80.130秒。
- Agent 创建 Action 975，Domain 包含有效产品、库存货主和已生成的入/出库库存移动；真实浏览器打开 List View，字段包括编码、名称、类别、单位、条码、重量、体积、HS Code。Agent 表示它可能漏掉尚无库存移动的源订单产品行，且测试单规则未解决，故未证明结果完整。
- 之前的验证指令要求记录实际费用，但 API 运行日志只记录 Token，没有返回账单金额。用 GPT-6 Sol 官方 Standard 单价，根据输入199,570、缓存输入161,512、输出4,438计算，Token 用量估算约 **US$0.1528**，不含日志未提供的 cache-write、区域、账户折扣等因素；这不是账单实际金额。单价见[OpenAI GPT-6 Sol 定价](https://developers.openai.com/api/docs/models/gpt-6-sol)。截图：[`list-view-opened.png`](gpt-6-sol-medium/list-view-opened.png)。

### 第4轮：Luna + Skill 初次加载

- 首个 Responses 只加载入库 Mapping/Skill，没有加载出库 Mapping/Skill。复合词“出入库”命中“入库”别名后，既有“已选中订单 Mapping”条件又阻止了补入出库 Mapping/Skill。
- 8次 Responses、24次工具调用（discover 1、describe 13、search 10），累计返回606行实例，没有 `create_view`。Agent 依据订单/托盘层级与工具的100行上限，无法确认完整产品集，未交付 View。
- 此轮延续第3轮的 Mapping-priority 执行条件，含人工 Mapping 提示，不能把结果只归因于 Skill。

### 第5轮：修复复合词加载后，Luna + 双 Mapping/双 Skill

- 新 Thread 的首个 Responses 已确认同时包含入库、出库 Mapping 和两个 Skill；用户任务没有附加人工技术提示。
- 6次 Responses、25次工具调用（discover 1、describe 16、search 8），累计返回606行实例。模型探索订单模型、订单行和库存关系，但没有 `create_view`；最终说明测试订单标记规则尚不明确、完整跨模型去重产品集无法通过当前工具完整表达。
- 复合词导致漏加载的 Mapping/Skill 问题已修复，但加载两套 Skill 仍未直接解决产品集合交付。

### 第6轮：修改通用提示词，Luna + 双 Mapping/双 Skill

本轮按用户授权修改 `_INSTRUCTIONS`：把 Mapping/Skill 作为已知模型、关联和查询方法的首要上下文；已知模型时不要重复发现；仅在字段/关系未覆盖时调用 `describe_model`，模型无法识别时才调用 `discover_models`；`search_records` 最多返回100行，避免为模型上下文完整分页；跨模型任务优先使用目标模型可表达的完整 Domain，无法表达时说明限制，不声称完整。没有编写联系人或 Hoymiles 专项逻辑。第7轮未再次修改提示词。

- 首个 Responses 加载了入库、出库、产品、库存 Mapping 和两套 Skill。任务使用第6轮的短文本，没有单独写“排除服务订单及测试订单”。
- 7次 Responses、19次工具调用（describe 12、search 6、create_view 1），Search 累计返回406行实例。Agent 创建 Action 976：模型 `product.product`，Domain `active = true AND stock_quant_ids.quantity > 0`，字段为编码、名称、类别、单位、条码、重量、体积和 HS Code，按编码升序。
- 真实浏览器确认 `/odoo/action-976` 可打开且是原生 List View。我们未读取或核对业务记录。用户随后人工核查判为**部分失败**：数据并非 Hoymiles 客户订单及其产品。工具 Domain 也确实没有任何 Hoymiles 项目/订单归属条件，且视图只覆盖库存子集，不是所需完整并集。链接：[打开 action-976](http://localhost:8091/odoo/action-976)。

### 第7轮：Luna + 双 Mapping，不加载 Skill

- 使用与第6轮完全相同的四行任务、同一 GPT-6 Luna 和同一新版通用 `_INSTRUCTIONS`。为满足“不使用 Skill”，提交前临时将入库/出库 Skill 文件改名，使 Runtime 仍加载 Mapping 但读不到 Skill；首个请求日志确认两个 Skill 标题都未出现后立即恢复原文件。没有添加技术提示，Skill 正文未改变。
- 首个 Responses 输入为5,787字符，包含入库、出库、产品 Mapping，不包含两个 Skill。7次 Responses、15次工具调用（describe 10、search 5），输入/输出/缓存 Token 为48,212 / 4,967 / 32,561，耗时63.343秒。Search 累计返回206行实例；入库托盘和出库产品样本均被截断，没有读取完整数据集。
- Agent 没有创建 View，解释 `product.product` 目前没有能够完整表达订单产品集合的反向关联；拒绝创建只含库存或订单样本的局部视图。没有进行业务记录正确性核对。


### 第8轮：修改客户归属 Skill，Luna + 双 Mapping/双 Skill

- 两份 Skill 将订单客户/货主归属具体化为订单 `project.owner.name`，并列出入库父行、托盘子行和出库产品行可沿用的关系路径；同时明确库存 `stock.quant.owner_id` 不应自动等同项目 Owner。Skill 修改前后文本保存在本轮目录。系统提示词、Mapping 和 Tool Schema 未变。
- 新 Thread 首个 Responses 确认两套 Mapping、两套 Skill 和 `project.owner.name` 规则都已进入输入。5次 Responses、14次 Function Calling（describe 9、search 5），耗时48.543秒，输入/输出/缓存 Token 为46,018 / 3,386 / 27,007。
- Luna 在入库托盘产品行及出库产品行的查询 Domain 中实际使用 `project.owner.name ilike "Hoymiles"`。查询返回入库托盘行839条、出库产品行2,951条，但每次只将100条样本返回给模型；正数库存查询也有251,760条 Quant、返回100条。Search 返回总计305行实例。没有 `create_view`；最终仍称“Hoymiles”客户身份不明确并要求用户指定客户。
- 因此，新规则让模型实际使用了用户指定的订单归属路径，但没有解决产品去重并集与完整视图交付；也没有解决库存产品集合的归属口径。没有验证业务记录正确性。

### 第9轮：本地结果引用，Luna + 双 Mapping/双 Skill

- 使用新 Thread 41、GPT-6 Luna、与第8轮相同的原始任务文本；Mapping、Skill 均已在首个 Responses 输入中确认。没有附加技术提示、人工干预、重试或切换模型。Responses 参数仍为输出 Token 上限12,000、客户端超时180秒、重试0次。
- 共6次 Responses、16次 Function Calling（`describe_model` 6、`search_records` 9、`create_view` 1）；其中2次 `search_records` 因查询不存在的 `name` 字段失败。总耗时46.166秒，输入/输出/缓存 Token 为52,038 / 3,047 / 41,117。
- 3次成功的本地结果查询报告源记录839条入库托盘行、2,951条出库产品行、120,282条正库存 Quant；将其投影至 `product.product` 后分别报告127、116、120条。加总源记录124,072条留在 Odoo 本地，模型只收到引用和计数。一次此前的 sample 库存查询返回20行实际业务记录值，该样本进入第4次 Responses；因此本轮并非零业务记录传给模型。
- Luna 将三份本地结果引用传给 `create_view`，在 Odoo 本地合并、去重并应用 `active = true`，请求字段为编码、名称、类别、单位、条码、重量、体积和 HS Code，并按编码、名称排序。Action 978 返回链接 `/odoo/action-978`，工具报告129条记录。真实浏览器打开成功，分页器显示1–80 / 129，列表列与请求字段一致。
- 本轮证明了完整集合可以留在 Odoo 本地处理，并完成原生 List View 技术交付。业务记录是否确为任务所需由用户判断；本轮没有额外读取记录值或运行独立 Oracle。相较第8轮，耗时下降2.377秒（约4.9%），Responses 增1次，工具调用增2次，输入 Token 增约13.1%，返回模型的 sample 行从305降至20；新增的本地查询报告扫描124,072条源记录。两轮上下文相同，但只有单次运行，不能据此归因于单一因素。

## Mapping 与 Skill 的实际作用对照

- 第1–3轮首个 Responses 均没有 Mapping 文档，即使第2、3轮有“优先使用 Mapping”的文字要求。第4轮开始才自动附加 Mapping。
- 第4轮只附加入库 Mapping/Skill；第5轮修复“出入库”组合词选择后，两套 Mapping/Skill 都进入上下文，这是可验证的加载变化。
- 第5轮仍未完成 `create_view`。Mapping/Skill 已能解释模型层级，但不能替代跨模型完整集合的服务端执行能力。
- 第9轮同时加载双 Mapping/双 Skill；Luna 先在元数据探索和样本查询中发生错误/零命中，随后转到三个本地结果查询，最后一次性调用 `create_view`。本地模式解决了工具向模型逐页返回完整数据的问题，但本轮未做业务 Oracle 核查，不能据此确认所选业务集合正确。
- 第6轮有 Skill 时创建了用户后来判为客户归属错误的库存视图；第7轮无 Skill 时拒绝交付局部 View；第8轮加入更明确的 `project.owner.name` 规则后实际按该路径查了订单行，但仍未交付 View。各条件均为单次运行，不能断言 Skill 是这些差异的原因。
- 前八轮可复现的技术限制：sample `search_records` 每次至多100行；当时没有服务端完整结果合并能力；`create_view` 只接收目标模型 Domain，而 `product.product` 没有能直接覆盖所有订单行的反向关系。仅将部分订单行样本交给模型，无法构成完整去重集合；分页读取完整数据则会把大批业务行送入上下文。第九轮加入的本地结果引用补上了本地查询、合并、去重和目标模型筛选能力。


## 前八轮的100行限制与第九轮本地结果模式

第八轮遇到的100行上限来自当时 `wd_agent` 的 sample 查询实现，不是 Odoo ORM 或 OpenAI Responses API 限制，也不是用户任务要求。前八轮 `search_records` 的 sample 路径将返回行数限制在100；第九轮新增 `result_mode="local"` 后，ORM 在当前用户权限下执行完整搜索，不设固定行数上限，且仅返回运行期引用、模型和计数。Sample 模式仍用于有限样本读取。第九轮也观测到一次 sample 查询总数为120,282、返回20行；这20行样本值进入了后续模型请求，完整本地结果集没有传给模型。

## 验证边界与证据

- 未新增 Runtime 业务结果核对、Oracle、数据验证功能或保护门禁。第6轮正确性判定来自用户人工核查；第7轮只记录 Agent 最终决定。
- 第6轮只验证链接可以打开且原生 List View 已加载，没有查看业务行值或记录数量。第7轮没有 View 链接。
- 第9轮按批准方案扩展 `search_records` 本地结果模式与 `create_view.result_refs`，更新 Tool Description、通用 Prompt 和两份 Skill；没有增加查询引擎、持久化结果模型、本地规划器、业务验证器或额外门禁。第7轮发送时曾短暂改名两个 Skill 文件，随后原样恢复；第8轮仅按授权修改两份 Skill 的归属说明。第9轮结束后停止，没有进入 PVT-03。
- 第九轮原始诊断日志、截图和执行 JSON 设为仅当前用户可读写；原始日志可能含 sample 业务行值，本报告仅展示参数结构、字段、行数和调用摘要。历史各轮附件保留各自原有权限。

## 各轮证据索引

- 第1轮：[`execution.json`](gpt-6-luna/attempt-1-interrupted.json)，[`runtime events`](gpt-6-luna/attempt-1-interrupted-runtime-events.raw.log)。
- 第2轮：[`execution.json`](gpt-6-luna/attempt-2-mapping-priority.json)，[`runtime events`](gpt-6-luna/attempt-2-mapping-priority-runtime-events.raw.log)。
- 第3轮：[`execution.json`](gpt-6-sol-medium/execution.json)，[`runtime events`](gpt-6-sol-medium/sol-medium-runtime-events.raw.log)，[`List View 截图`](gpt-6-sol-medium/list-view-opened.png)。
- 第4轮：[`execution.json`](gpt-6-luna-business-skill/execution.json)，[`runtime events`](gpt-6-luna-business-skill/runtime-events.raw.log)。
- 第5轮：[`execution.json`](gpt-6-luna-business-skill/fifth-execution.json)，[`runtime events`](gpt-6-luna-business-skill/fifth-runtime-events.raw.log)。
- 第6轮：[`execution.json`](gpt-6-luna-prompt-adjustment/execution.json)，[`runtime events`](gpt-6-luna-prompt-adjustment/runtime-events.raw.log)，[`提交前截图`](gpt-6-luna-prompt-adjustment/before-send.png)，[`List View 页面截图`](gpt-6-luna-prompt-adjustment/list-view-opened.png)。
- 第7轮：[`execution.json`](gpt-6-luna-mapping-no-skill/execution.json)，[`runtime events`](gpt-6-luna-mapping-no-skill/runtime-events.raw.log)，[`提交前截图`](gpt-6-luna-mapping-no-skill/before-send.png)，[`最终回复截图`](gpt-6-luna-mapping-no-skill/final-response.png)。
- 第8轮：[`execution.json`](gpt-6-luna-mapping-skill-v2/execution.json)，[`runtime events`](gpt-6-luna-mapping-skill-v2/runtime-events.raw.log)，[`提交前截图`](gpt-6-luna-mapping-skill-v2/before-send.png)，[`最终回复截图`](gpt-6-luna-mapping-skill-v2/final-response.png)，[`入库 Skill v1`](gpt-6-luna-mapping-skill-v2/inbound_order-skill-v1.md)，[`入库 Skill v2`](gpt-6-luna-mapping-skill-v2/inbound_order-skill-v2.md)，[`出库 Skill v1`](gpt-6-luna-mapping-skill-v2/outbound_order-skill-v1.md)，[`出库 Skill v2`](gpt-6-luna-mapping-skill-v2/outbound_order-skill-v2.md)。
- 第9轮：[`执行报告`](round-09-gpt-6-luna/report.md)，[`脱敏逐次执行 JSON`](round-09-gpt-6-luna/execution.json)，[`提交前截图`](round-09-gpt-6-luna/before-send.png)，[`浏览器 List View 截图`](round-09-gpt-6-luna/list-view-opened.png)。诊断原始日志保留在 `debug_logs/odoo_181.log`；原始日志可能含业务样本值，不在报告中展示。
