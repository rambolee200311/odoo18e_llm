# TV09 — Skill 引导的复杂二次计算与结果交付

日期：2026-12-19  
结论：**PASS（最终结果通过；保留工具重试）**

## 任务及知识

> 请查询产品 CF0483 在 2026-11-11 日终、货位 SPN/Stock/LOODS11/F03/S26/01 和 SPN/Stock/LOODS11/F04/S38/01 的历史库存，按产品和货位汇总数量，并统计托盘数量和批次数量。请生成 Excel 报表，并提供可查看库存明细的 List View。

Thread 23411 使用公共 Skill `skill.historical_inventory_query_analysis` v1（Version 341，SHA-256 `259c844bc6e718242b263525cc9cef328b5b3b303a8a4b3e41cdbaa376e11a0c`）及关联 Product / Stock Mappings。提示词没有 API Code、Model、Method 或 Worker 操作指示。

## 完整数据和交付

Agent 对 `All / SUNRISE`、`2026-11-11` 调用 API 一次，来源 673 行完整物化于本地 Workspace。按产品和用户指定的两个完整货位路径筛选出 2 行明细；按产品、货位、单位汇总为 2 行，托盘及批次数均按非空标识去重计数。明细及汇总均交付为 Dataset，List View Action 1226 指向结果 Dataset。

独立 ORM 对 673 行来源重新筛选得 2 行，和明细 Dataset 完全一致；重算数量及 distinct 托盘/批次数后，2 个汇总组全部匹配，0 个不匹配。Workbook 附件 `CF0483_历史库存_2026-11-11.xlsx`（附件 id 17825，6,458 bytes）经 ZIP 完整性检查可打开，含工作表“按货位汇总”和“库存明细”。

## 工具和运行数据

Run `73fe8b7df0004138aca9da11320d057b`：11 Responses、11 Function Calls；97,195 input / 89,752 cached input / 4,449 output / 2,256 reasoning tokens；117,903 ms。执行中出现一次 `transform_result` 工具失败和一次 `execute_local_script` 调用失败；后续 Local Worker 调用成功完成筛选、统计、导出和视图创建。失败发生在工具/生成脚本调用，不是 Podman Worker 启动故障。最终数据集、Excel 和 List View 均经核对。

完整业务明细没有进入 Responses 或 Hosted CI；Hosted CI 调用为 0。Run 费用 `partial`，费率目录未含 `gpt-6-luna`，实际 USD 金额不能确认。

原 TV05 使用相同任务、无 Skill，已 PASS 且核对同样的 2 行；TV09 也通过，但多 4 次 Responses、3 次 Function Calls，且出现重试，耗时增加 74,765 ms。两项虽同提示与业务结果，执行环境和模型采样不同，不能单独将差异归因于 Skill；当前亦不能计算可靠金额成本差。
