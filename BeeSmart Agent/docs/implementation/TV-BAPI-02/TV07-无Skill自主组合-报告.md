# TV-BAPI-02 TV07 — 无 Skill 自主组合对照

## 结论：PASS（主业务输出正确；保留 Skill 差异）

**环境与知识**：Ubuntu `3.79.7.8:8091`，`odoo18e_llm`；新 Thread `23429` / Run `c3568fd96a544de0996cf7dca192e2a4`。无引导 Skill；用户提示词与 TV05 完全相同。

**原始用户提示词**：

> 请分析 SUNRISE 客户产品 CF0011、CF0012、CF0019 在 2026年11月份的库存情况。统计期初库存、期末库存及库存净变化，并分析每日库存数量及货位分布变化。对月末库存按照1–30天、31–90天、91–180天、180天以上进行库龄分析，列出超180天库存及其所在货位。生成 Excel 综合分析报表，并提供超期库存明细 List View。数量按库存单位分别统计，不要混加不同单位；请说明数据异常及模拟 FIFO 库龄的限制。

**调用与结果**：无 Skill 条件下 Agent 自主选择并调用 API01、API02、API03，产生期初 669 行、期末 673 行、月度分布 15,661 行、库龄 673 行 Dataset。Workspace 的匹配差异集为 0，超 180 天记录为 0。生成 Excel 附件 17834（65,049 字节），ZIP 有效，含 7 个工作表；并创建 List View Action 1233（0 行）。本次没有 `execute_local_script` Worker 错误。

**对照**：与 TV05 的 Skill 引导执行相比，Agent 自主识别三个 API 并完成同一核心计算。TV07 Function Calls 22、TV05 为 21；TV07 耗时 141.993 秒、TV05 为 185.555 秒。两次结果摘要一致，但不能据单次比较推断稳定的成本或耗时优势。

**运行统计**：13 Responses、22 Function Calls；Input 126,686（Cached 111,130、Cache-write 15,517），Output 9,379，Reasoning 4,373；USD `0.007744325`；141.993 秒。成本状态 complete。

**核验边界**：报告依据 API/Dataset 行数、Workspace 输出、Excel 结构及 Agent 报告的摘要对账；不将 Excel 文件结构核对误称为独立逐格业务值核对。
