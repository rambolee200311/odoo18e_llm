# TV-BAPI-02 TV05 — Skill 指导完整业务任务

## 结论：PASS（结果正确；保留 Worker 重试）

**环境**：Ubuntu `3.79.7.8:8091`，数据库 `odoo18e_llm`；新 Thread `23425` / Run `1504c93575ee420d8f258b13d290d072`。手工加载 Public Skill《产品库存综合分析》v1；Document 307，Published Version 342，Skill Markdown SHA-256 `2789c5d05970849f186ab4cfcb8ac11337f5e757a57ea0181aee92683f51fe95`。关联 `mapping.product` v1、`mapping.stock` v1。

**原始用户提示词**：

> 请分析 SUNRISE 客户产品 CF0011、CF0012、CF0019 在 2026年11月份的库存情况。统计期初库存、期末库存及库存净变化，并分析每日库存数量及货位分布变化。对月末库存按照1–30天、31–90天、91–180天、180天以上进行库龄分析，列出超180天库存及其所在货位。生成 Excel 综合分析报表，并提供超期库存明细 List View。数量按库存单位分别统计，不要混加不同单位；请说明数据异常及模拟 FIFO 库龄的限制。

**调用与计算**：Agent 调用三个标准 API：API01 月初快照 669 行、月末快照 673 行；API02 每日分布 15,661 行；API03 月末库龄 673 行。Workspace 输出按产品汇总 90 行、按产品/货位每日分布 1,800 行、库龄分组 4 行、超 180 天明细 0 行；报告的月末对账差异为 0。不同库存单位分开处理。

**交付物**：Excel 附件 17833（71,043 字节）有效，6 个工作表；日分布工作表 1,801 行（含表头），货龄组和超期明细工作表存在。Agent 创建超期库存 List View Action 1232；筛选结果为 0 行。由于页面无法从当前验收浏览器网络访问，未验证实际浏览器渲染耗时。

**失败/重试**：本 Run 中 `execute_local_script` 有 6 次失败后重试，最终成功生成数据集和工作簿，保留原始失败记录。

**运行统计**：8 Responses，21 Function Calls；Input 124,093（Cached 107,201、Cache-write 16,868），Output 11,414，Reasoning 3,875；成本 USD `0.008889910`；185.555 秒。成本状态 complete。

**独立核验边界**：基于三个 API 的 Dataset 行数、Workspace 计算输出、对账差异摘要及 Excel 结构；没有输出或复制业务明细到本报告，也未另行用 SQL 查询核对。模拟 FIFO 的限制见已发布 Skill。
