# Office Engine M4 前置 TV — 缺陷登记

本登记按本轮黑盒 TV 证据记录现象和初步原因，不代表已完成根因分析或修复。开发库现有记录及真实 Provider 的使用由用户明确授权；下表不再将数据隔离列为执行阻断。

| ID | 严重度 | 状态 | 首要证据 | 已观察现象 | 初步影响 / 后续 |
|---|---|---|---|---|---|
| DEF-M4-001 | 严重 | OPEN | TV-01 Thread 796、TV-05 Thread 801、TV-13 Thread 794、TV-15 Thread 810 | Agent 多次未能自主识别出库订单及明细模型。部分任务将出库语义规划成销售订单或标准库存模型；TV-13 的两次 Discovery 返回空模型集。 | 自然语言到通用 Registry Discovery / 模型计划的核心能力未证明。根因可能在 Agent 规划、检索词、Registry 候选排序或工具调用路径，仍待单独调查。 |
| DEF-M4-002 | 严重 | OPEN | TV-02～04、06～12、14、16；重复 Thread 812～823 | 多个任务在 Retriever / Office 已配置的会话中未使用工具，而是直接要求上传文件、粘贴数据或连接系统。TV-01/06/07/10/16 的重复运行重现了类似问题。 | Agent 对现有工具能力的识别和使用不稳定，主流程被转成手动数据上传；尚未定位 Prompt、路由或上下文的单一根因。 |
| DEF-M4-003 | 严重 | OPEN | TV-01 Thread 796，Retriever call_tAStWczvxW0qGMn7DYb1lwyg | Agent 在用户限定项目后发起缺少项目过滤的宽泛查询，Retriever 返回 395 条记录。用户随后明确授权本轮使用开发库已有数据；该授权不改变该查询不符合项目筛选目标的事实。 | 查询计划与原始条件不一致，可能造成错误结果和数据范围扩张。需要检查 Agent 生成的 Domain 与完整性检查；本轮未修复。 |
| DEF-M4-004 | 严重 | OPEN | TV-13 Thread 794，Office call_zcocyMKocZMUG9OM8XvDlOaO | Agent 的两个模型发现调用返回 models=[]，随后仍创建并交付未包含业务数据的部分验证文件。工具结果为 PARTIALLY_VERIFIED、version_state=finalized、user_acceptance_recorded=false；文件 SHA-256 为 6c3c5973f64ed78ec507f264c079cdd25ff4bacaf360ccb8c9e85c2c7659ca92。 | 业务完整性未满足时仍产生最终态交付；用户 Accept 门禁证据缺失。需调查 Office / Candidate 状态转换和 Agent 成功声明。 |
| DEF-M4-005 | 严重 | OPEN | TV-18 三轮：Thread 811 call_yCu10JCLmgmqwduHq8WVvRDk；Thread 824 call_agikW4wmuc93tKNAJzJZEDTQ；Thread 825 call_ATYvWq1YiE0cjU4BP3Tcwf0u | 在相同连续对话编辑请求下，Office 三轮都无法找到前序工作簿或已接受版本，均报错并要求重新上传。 | 连续对话中的文件引用 / Candidate 上下文不可用或不可恢复，阻断文件修改。仍需核查真实版本状态和工具上下文，不能仅由错误文本断言唯一根因。 |
| DEF-M4-006 | 严重 | OPEN | TV-19 三轮：Thread 811 call_PfODSdilV7ARD9Lg3kvonPd3；Thread 824 call_pYVTigBp1NmRRcbO68vqMETu；Thread 825 call_ocGUkAj0s5qEcvzplemzrTfu、call_zKCEV3bHwFzjvwhCrIU6akAU | 只有序列 1 生成了产品编码横向汇总工作簿，但仅为 PARTIALLY_VERIFIED，未证明含有源订单或产品数据，也没有用户确认。序列 2 查询为 0 条；序列 3 一次检索报错、一次未发现可用模型。 | 无法证明保留历史文件同时生成正确的新版本；空/无数据文件不满足任务。TV-19 完整性与 Candidate 交付链路未通过。 |
| DEF-M4-007 | 严重 | OPEN | TV-20 三轮：Thread 811 call_99G5RmaU8BTGpv7TwgorOqd3；Thread 824 call_FgLR05NHRfXxfqyBmHf6iqtk；Thread 825 call_fr4AnoyDT6z7fR8942qiWs6S | 重新检索都未产生可用于新 Excel 的完整订单与明细数据：第一轮无匹配记录，后两轮分别报告无可用模型/数据及 Discovery 为空。 | “重新获取最新完整数据 → 新建新文件且保留旧版本”未通过。需后续分析查询规划、模型发现和数据收集链路。 |
| DEF-M4-008 | 严重 | OPEN | TV-05 Thread 801、TV-10 Thread 806/819/820、TV-15 Thread 810 | 遇到“客户”等可能歧义时未按测试场景主动澄清；TV-05 / TV-15 则将错误查询后的项目名确认当成恢复步骤。 | 澄清策略和语义范围选择未达到验收预期；尚未用后续提示补救，避免向 Agent 提供答案。 |

## 证据定位

- 执行总表及 20 项状态：office_engine/docs/verification/M4_TV_Execution_Report.md
- 连续序列 1：Odoo Chat Thread llm.thread_811
- 连续序列 2：Odoo Chat Thread llm.thread_824
- 连续序列 3：Odoo Chat Thread llm.thread_825
- 早期模型范围错误：Odoo Chat Thread llm.thread_796
- 部分验证文件：Odoo Chat Thread llm.thread_794

全部工具调用的 Arguments / Result 或 Error 原件仍保留在对应 Odoo Thread 工具卡片中。缺陷状态保持 OPEN；本轮未排查修复。
