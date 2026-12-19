# TV07 Auto 知识模式补充验证

日期：2026-12-20（Asia/Shanghai）  
环境：Ubuntu `3.79.7.8:8091`，数据库 `odoo18e_llm`，`wd_agent 18.0.1.0.53`  
结论：**PASS**

本报告补充既有 TV07 Manual Skill 报告；原报告及其结果保持不变。

## 执行

独立新 Thread `23413`，用户消息 `308`，Run `45bb07a91dfd494288b9ecb0afb5fa4e`。Administrator（uid 2）通过真实 `wd.agent.runtime.run_turn` 执行。消息 `knowledge_mode=auto`，未手工选择 Skill，也未在提示词中指定 API、Model 或 Method。

原始提示词：

> 请查询产品 EB2-GBB-18EU25、CF0011、CF0012 在 2026-11-11 日终的历史库存，按产品和货位汇总数量，并显示计量单位。

运行 Manifest 明确记录：

- `skill.historical_inventory_query_analysis` v1 由 Auto Alias `历史库存` 命中。
- `skill.stock` v2 由 `库存`、`货位` 自动命中。
- `mapping.product`、`mapping.stock` 通过 Skill 关联加载。
- 全程未手工选择 Knowledge 文档。

## API 与本地计算

Agent 通过 `product.product.categ_id` 解析直接分类，再对 `2026-11-11` 分别调用历史库存 API：

| 分类 | API 来源行 | 产品分类匹配 |
|---|---:|---|
| `All / 7go` | 2 | EB2-GBB-18EU25 |
| `All / SUNRISE` | 673 | CF0011、CF0012 |

完整 675 行保存在本地 Workspace，来源 Dataset 为 704、705。Agent 按三个产品筛选 73 行并汇总为 56 个“产品 × 货位 × 计量单位”组，输出 Dataset 706。授权页读取接口逐页重新核验了 Dataset Owner、Run、TTL、API 来源范围；独立重算结果为 56 组，数值差异 0、额外组 0、负库存行 0。

Agent 额外创建 Excel 附件 `历史库存汇总_2026-11-11.xlsx`（6,931 bytes，ZIP 完整性有效，工作表“按产品货位汇总”）；任务没有要求 Excel，故记录为额外交付。没有创建 List View；任务未要求 List View。

完整库存行未进入 Responses 或 Hosted CI。

## Provider 与执行链路

| 项目 | 结果 |
|---|---:|
| Responses / Function Calls | 6 / 6 |
| Input / Cached Input / Cache Write | 87,991 / 71,149 / 16,824 tokens |
| Output / Reasoning | 2,602 / 1,212 tokens |
| Run 耗时 | 37,191 ms |
| Usage Ledger 成本 | USD 0.004117290，`complete` |
| Hosted CI | 0 |

主要调用：`search_records` 一次、历史库存 API 两次、`execute_local_script` 两次、`export_dataset_xlsx` 一次。第一次 Worker 脚本失败，Odoo 脱敏日志记录为 `SafeToolExecutionError / script_execution_failed`，耗时 910 ms；第二次脚本成功。无源码或业务算法修改。

## 结论

Auto Knowledge Resolver 在自然语言任务中自动选择历史库存 Skill，Agent 完成跨两个直接存货分类的 API 取数及本地汇总。此次补充验证通过；TV02 无 Skill 原始 FAIL 仍保留，不由本结果改写。
