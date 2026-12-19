# TV09 Skill 引导可重复性补充验证

日期：2026-12-20（Asia/Shanghai）  
环境：Ubuntu `3.79.7.8:8091`，数据库 `odoo18e_llm`，`wd_agent 18.0.1.0.53`  
结论：**PASS（两个独立 Thread 的业务结果及交付均可重复）**

原 TV09 PASS 报告保留不变。本报告新增两个互相独立的新 Thread，使用同一提示词及同一已发布 Public Skill v1。

## 固定任务与知识

两个 Thread 的提示词逐字相同：

> 请查询产品 CF0483 在 2026-11-11 日终、货位 SPN/Stock/LOODS11/F03/S26/01 和 SPN/Stock/LOODS11/F04/S38/01 的历史库存，按产品和货位汇总数量，并统计托盘数量和批次数量。请生成 Excel 报表，并提供可查看库存明细的 List View。

两条用户消息均为 `knowledge_mode=manual`，显式选择 `skill.historical_inventory_query_analysis` v1；Manifest 均包含关联的 `mapping.product`、`mapping.stock`。提示词没有 API Code、Model 或 Method。

## 两次执行结果

| 项目 | Thread A | Thread B |
|---|---|---|
| Thread / Message / Run | 23414 / 310 / `123168816e594fd78ef44fd0370aada1` | 23415 / 312 / `82e66fafbddf4ef5846db3aa665b1260` |
| Run 状态 | completed | completed |
| API 调用 | `stock.historical_inventory` 1 次，`All / SUNRISE`、2026-11-11 | 同左 |
| 完整来源 Dataset | 673 行 | 673 行 |
| 过滤明细 / 汇总组 | 2 / 2 | 2 / 2 |
| List View | `/odoo/action-1228` | `/odoo/action-1229` |
| Excel | `CF0483_2026-11-11_历史库存报表.xlsx`，6,454 bytes | `CF0483_历史库存_2026-11-11.xlsx`，6,363 bytes |
| Responses / Function Calls | 7 / 7 | 7 / 9 |
| Input / Cached / Cache Write | 52,518 / 42,903 / 9,594 | 56,503 / 50,569 / 5,913 |
| Output / Reasoning | 2,213 / 957 | 3,883 / 1,575 |
| 耗时 | 65,988 ms | 40,277 ms |
| 完整 Run 成本 | USD 0.002736880 | USD 0.003188415 |

两个 Workbook 都通过 ZIP 完整性检查，均含库存汇总和库存明细两个工作表（工作表名称略有差异）。

## 独立核对

通过 Local Data Workspace 现有授权页读取接口逐页核对；每次读取重新验证当前用户、Run、Owner、TTL、API 来源及公司范围。完整库存行没有传给 Provider。

两次结果均与 673 行 API 来源一致：

| 货位 | 明细数量 | 汇总数量 | 托盘数 | 批次数 |
|---|---:|---:|---:|---:|
| `SPN/Stock/LOODS11/F03/S26/01` | 42 CARTON | 42 CARTON | 1 | 1 |
| `SPN/Stock/LOODS11/F04/S38/01` | 21 CARTON | 21 CARTON | 1 | 1 |

每个 Thread 的明细差异 0、汇总数值差异 0、额外组 0。两个 Thread 的明细、汇总结果、List View 和 Excel 交付类型一致。

## 调用异常及核对器修正

Thread A 的 Function 调用全部成功。Thread B 的 `execute_local_script` 有两次失败、随后两次成功；验收机脱敏日志中的异常类别均为 `SafeToolExecutionError / script_execution_failed`（分别 1,163 ms、1,338 ms）。最终交付和独立计算仍匹配。两次尝试不被隐藏：Thread B 共 9 个 Function Calls，较 Thread A 多 2 次。

首次自动核对器把明细 Dataset 误识别为汇总 Dataset，报告 2 个假阳性差异。随后按 Schema 强制匹配 `pallet_count` 汇总字段，并对两组进行受控页读取；修正后差异均为 0。该问题是核对脚本选择条件错误，不是 Agent 输出或业务算法错误。

## 结论

两个独立 Thread 使用相同业务任务及同一 Skill v1，产出的库存事实、分组数量、计数口径及交付类型一致。TV09 可重复性补充验证通过。Function 数、耗时和 Workbook 文件名存在正常的模型/执行差异；可重复性结论针对业务结果，不声称工具调用轨迹完全相同。
