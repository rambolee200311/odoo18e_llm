# TV06 — Skill 引导的指定产品与货位筛选

日期：2026-12-19  
结论：**PASS**

## 任务及知识

TV06 使用与 TV02 完全相同的提示词：

> 请查询产品 CR0120、CF0011、CP0087 在 2026-11-11 日终的历史库存，货位为 SPN/Stock 和 SPN/Stock/LOODS11/F01/S04/00，显示产品、批次/序列号、托盘、货位、数量和库存单位。

用户文字没有 API Code、Model、Method 或操作步骤。新 Thread 23408 的 Message 298 使用 Manual 知识模式；Manifest 确认明确加载公共 Skill `skill.historical_inventory_query_analysis` v1（Document 306、Version 341、内容 SHA-256 `259c844bc6e718242b263525cc9cef328b5b3b303a8a4b3e41cdbaa376e11a0c`），并通过 Skill 关联加载 `mapping.product` 与 `mapping.stock`。API 定义与原 8070 验收实例同步一致；该 Skill 只提供分类解析方法，不授予调用权限。

## 调用及核对

Agent 查询三个产品的直接 `categ_id.complete_name`，均为 `All / SUNRISE`，据此调用已启用 `stock.historical_inventory` 一次，参数 `inventory_category=All / SUNRISE`、`history_date=2026-11-11`。API 完整返回 673 行 Dataset；本地筛选两个指定货位后生成 3 行 Dataset，并创建 List View Action 1223。Agent 没有要求用户补充分类路径。

独立 ORM 核对：三个产品的直接分类全部为 `All / SUNRISE`；从来源 Dataset 按三个产品及两个指定货位重筛得到 3 行，与交付明细逐行一致。没有把 673 行完整库存发送给 Provider，Hosted CI 为 0。

## 运行数据与边界

Run `941a1f7dd0d142dab855d0083ba83907`：8 Responses、7 Function Calls；58,418 input / 48,782 cached input / 1,956 output / 962 reasoning tokens；51,965 ms。Runtime 完成状态为 `completed`。

TV02 原无 Skill Run 仍为 **FAIL**：Agent 两次 `discover_models` 后要求用户补充分类，没有调用 API。TV06 的 Prompt 完全相同且 API 描述、Schema、执行环境保持对齐；Skill Manifest 提供精确产品分类解析规则后，任务通过。这是观察到的业务正确性改善，但成本对比不可计算：本机费率表未配置 `gpt-6-luna` 价格，当前 Run `cost_status=partial`，不得把 known subtotal `0` 解读为实际零成本。

此前在权限记录补齐前有一次 TV06 设置试跑（Thread 23402，Business API Function 被记录访问范围拒绝）；它不作为验收 Run。该路径随后仅补齐测试环境所需的只读 Object Access 后，最终 Run 23408 通过。
