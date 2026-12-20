# TV-BAPI-02 — 多 Business API 协同执行总验收报告

**执行日期**：2026-12-20。  
**测试环境**：Ubuntu `3.79.7.8:8091` 非生产 Odoo，数据库 `odoo18e_llm`。没有新建数据库/环境；没有直接 SQL；没有修改正式库存业务记录。完整库存 Dataset 未发送给外部 Provider。

## 当前验收结论：部分通过，等待 Administrator 人工验收

历史库存标准 API、每日货位分布、模拟 FIFO 库龄 API、Local Data Workspace、Worker 和 Excel 导出已完成真实 Provider 验证。TV01、TV03、TV04A–D、TV05、TV06A–C、TV07 的核心业务结果通过；TV02 未形成真实下游参数依赖调用，TV08 重复运行的工作簿/List View 端到端一致性未充分证明。Dataset View 浏览器页面的实际渲染和时延亦未测得。因此保留不完整项，不将其等同于全项通过。

## 环境与配置核对

- `wd_agent` 已安装版本 `18.0.1.0.57`。
- `stock_barcode_lite` 已安装版本 `18.0.1.2.2`。
- `stock.historical_inventory`、`stock.daily_location_distribution`、`stock.inventory_age` 均为 `registered`、enabled、Dataset 交付模式。
- 公共 Skill `skill.product_inventory_comprehensive_analysis`：Knowledge Document 307，Published Version 342（v1）；SHA-256 `2789c5d05970849f186ab4cfcb8ac11337f5e757a57ea0181aee92683f51fe95`。关联 `mapping.product` v1 与 `mapping.stock` v1。
- Skill Markdown 完整内容：[产品库存综合分析-SKILL.md](./产品库存综合分析-SKILL.md)。
- 8091 通过服务器本机 HTTP 检查可用；当前未保留临时 ngrok / SSH 隧道。

## TV 结果矩阵

| 验证项 | 结论 | 关键结果 |
|---|---|---|
| TV01 简单历史库存自主查询 | PASS（附效率问题） | API01 673 行；正确汇报 3 种单位、0 负库存；另外多调 API02 两次及 API03，属不必要调用。 |
| TV02 前后 API 参数依赖 | INCOMPLETE | 前序 2 行库存中筛得 1 个产品，但实际分类值未能安全提取并传到 API03；未调用下游，未猜测。 |
| TV03 多 Dataset 关联/对账 | PASS | API01/02/03 分别 673/15,661/673 行；报告两类差异均为 0。Worker 失败重试后成功。 |
| TV04A 单日快照条件调用 | PASS | 仅 API01，673 行。 |
| TV04B 每日趋势条件调用 | PASS | 仅 API02，15,661 行；完整明细 Excel。Worker 失败重试后成功。 |
| TV04C 库龄条件调用 | PASS | 仅 API03，673 行；生成本地分组。 |
| TV04D 综合按需组合 | PASS | API01/02/03 按任务需要组合；期初 669 行、期末 673 行、月度分布 15,661 行、库龄 673 行。Worker 多次失败后成功。 |
| TV05 Skill 引导的完整任务 | PASS | 三 API、期初/期末/每日/库龄 Dataset，Excel 及 0 行超期 List View Action；保留 Worker 重试。 |
| TV06 禁用/调用错误/有效空结果 | PASS | 禁用 API 时 0 Function Calls 且无伪造；非法日期被 API 拒绝；有效 0 行与失败明确区分。 |
| TV07 无 Skill 对照 | PASS | 相同 TV05 提示词下自主调用三 API，核心汇总与 TV05 一致，生成 Excel 与 List View Action。 |
| TV08 三独立 Thread 重复性 | INCOMPLETE | 核心摘要及 Dataset 行数相同；三次 Run 成功。但同名工作簿内容结构有差异、发生 Export 重试，未逐值比对且未在浏览器打开 List View。 |

每个验证的实际提示词、Thread/Run、调用、Token、费用、耗时及附件细节见独立报告：[TV01](./TV01-历史库存自主查询-报告.md)、[TV02](./TV02-真实参数依赖-报告.md)、[TV03](./TV03-多Dataset关联和对账-报告.md)、[TV04](./TV04-条件调用与计算-报告.md)、[TV05](./TV05-Skill指导完整业务任务-报告.md)、[TV06](./TV06-异常授权与空结果-报告.md)、[TV07](./TV07-无Skill自主组合-报告.md)、[TV08](./TV08-三个独立Thread重复性-报告.md)。

## Provider 统计

本轮 TV01–TV08 共 15 个真实 Provider Run，均已计价完整：

- 97 Responses；152 Function Calls。
- Input 1,168,501 tokens，其中 Cached 1,030,141、Cache-write 138,069；Output 79,101；Reasoning 34,822。
- Run `elapsed_ms` 累计 1,301,173 ms（各 Run 耗时相加，不代表整体墙钟时间）。
- 已知费用总计 **USD 0.067139635**，均非零缺费状态且低于新增预算 USD 5。

业务明细通过 Dataset/Workspace 保持在本地；传给 Provider 的是任务提示、工具定义、数据引用/字段结构/行数/摘要，不是完整库存表格。

## Worker、安全与交付补充

- 实际 Worker 完整读取：519 行 / 1.525 秒 / 2 页 / 5 ORM 调用；673 行 / 1.477 秒 / 2 页 / 5 调用；15,661 行 / 11.391 秒 / 32 页 / 35 调用。
- 16 个 Excel 附件均通过 ZIP 与 Workbook 结构检查；检查报告记录了工作表和行数，没有输出明细单元格。
- API03 禁用后，其直接 Dataset 与派生 Dataset 的重新授权检查都拒绝访问；之后 API 已恢复 enabled，Skill 保持 Published。
- 浏览器实际 Dataset View 访问/渲染未完成：临时 ngrok 登录重定向可达，但当前 Browser 网络连接被关闭。该临时隧道和 SSH 转发已立即停止。HTTP 200/0.036 秒仅是服务器回环检查，不代表浏览器加载性能。
- Worker 和 Excel 导出失败/重试已保留原始 Run 及附件证据；报告未将重试隐藏为成功的无异常执行。

完整 Worker、附件结构及页面访问记录见[性能与交付补充报告](./TV-BAPI-02-Worker-and-Delivery-Performance-Supplement-v0.1.md)。

## 人工验收入口

当前可验收实例：Ubuntu `3.79.7.8:8091`，数据库 `odoo18e_llm`。三个库存 Business API 保持启用、Dataset 模式；公共 Skill v1 保持 Published。请从可直接访问该验收机的管理员浏览器会话打开系统并检查 Run、Dataset、Excel 与 List View。

本报告不代表项目关闭，也不是生产部署批准。等待 Administrator 人工验收；后续须先处理 TV02 参数传递能力，并完成 TV08 文件内容/页面实际核对，方能把相应项更新为通过。
