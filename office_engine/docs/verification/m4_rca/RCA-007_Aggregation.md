# RCA-007 — 新文件生成与聚合完整性

**关联缺陷：** DEF-M4-006  
**状态：** NOT REACHED（未取得有效源数据，不能评价业务聚合器）

## 证据

- Thread 811 TV-19 使用 `office(action=create)` 建立版本 449。附件实物包含“使用说明”“明细数据”“横向汇总”三张表；说明页写明“未预置筛选条件或原始明细；请粘贴已按最新筛选条件筛选后的数据”。“明细数据”仅三列标题，无数据行；横向汇总仅有 50 个占位产品编码列及 `SUMIF` 公式模板，没有任何 Odoo 源数据。
- Thread 824 TV-19 的 Retriever 查询面向 `sale.order` 且结果 0，未创建文件。
- Thread 825 TV-19 一次 Retriever 查询返回 `INVALID_QUERY`，随后 Registry discovery 为 `models=[]`，没有有效业务数据或 Export Candidate。
- 三轮都没有成功的 M3 `office(action=export_records)`，没有完整 Collector receipt，也没有传给 Hosted Code Interpreter 的源数据集。

## 结论

Thread 811 的 XLSX 是一个带公式的空模板；文件生成能力确实创建了工作簿，但没有运行在收集到的真实源数据上。其它两轮停在查询 / 模型发现阶段。故当前证据只能定位到模型发现、查询和错误 Office action，不能归因 Hosted Code Interpreter 的聚合逻辑，也不能宣称聚合本身已通过或失败。

后续 TV 应先证明 Retriever → 完整 Collector → Office `export_records` 的数据交接，再验证明细和汇总输出。不得用空模板或占位产品编码代表聚合验收。
