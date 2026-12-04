# Office Engine M4 前置 TV — 完整执行报告

## 1. 执行结论

TV-01～TV-20 均已实际提交给 Odoo Chat 中配置的真实 Provider 执行。按测试规格要求，TV-01、TV-06、TV-07、TV-10、TV-16 的独立 Thread 重复次数均达到至少 3 次；TV-20 完成了 3 轮 TV-17～TV-20 连续对话，每轮都在同一 Thread 中按顺序提交。各项失败没有阻断后续项目。

| 统计 | 结果 |
|---|---:|
| 已执行测试项 | 20 / 20 |
| PASS | 0 |
| FAIL | 20 |
| 未因前项失败而跳过 | 是 |
| TV-17～TV-20 连续序列 | 3 轮，Thread 811、824、825 |

本轮按原始测试文本提交任务，不向 Agent 提供模型技术名、字段定义、Domain、记录 ID 或查询答案。未修改代码、Prompt 或测试标准；未为通过测试而调整系统。失败均保留在 Odoo Chat 对话及工具卡片中。

## 2. 环境与范围

| 项目 | 实际环境 |
|---|---|
| 数据库 | 现有开发库 odoo18e_llm |
| Odoo | 18.0+e-20250619 Enterprise |
| UI 用户 | Administrator |
| Provider / Model | OpenAI GPT-5.6 Luna / gpt-5.6-luna |
| 操作方式 | Odoo Chat 页面；业务读取由 Agent 调用真实 Retriever / Office 工具 |
| 代码和 Prompt | 未修改 |

本轮执行依据用户最新明确授权使用开发库现有记录、真实 Retriever 和真实 Provider，不再以数据隔离或生产环境风险为由停止测试。规格原文的唯一合成数据约束与这项较新的授权存在范围差异；本报告记录实际执行事实，不改写规格。先前 Thread 796 中返回 395 条的宽泛查询属于目标筛选错误；最新授权允许读取开发库现有记录，但该结果仍不符合该测试要求的项目范围。

## 3. 逐项结果与证据索引

状态以实际任务是否达到验收目标判断。Agent 没有调用工具、查询结果为空、没有生成文件、生成文件缺少业务数据或输出未经接受，均记为 FAIL；不会因为失败候选而标为 Not Verified。

| TV | 状态 | 实际运行 Thread | 实际行为与失败现象 | 工具轨迹 / 初步判断 |
|---|---|---|---|---|
| TV-01 | FAIL | 796、812、813、814、823；Thread 790 为偏离原文的早期运行，不计正式重复 | 5 次按原文的独立运行都未完成要求的 Excel。Thread 796 返回结果不符合项目范围；其余重复运行向用户索要订单文件，未查询或生成文件。 | Thread 796：call_tAStWczvxW0qGMn7DYb1lwyg，Retriever 返回 395 条，查询缺少指定项目过滤。Thread 812–814、823：无 Retriever / Office 调用，均要求上传数据。 |
| TV-02 | FAIL | 797 | 未调用工具；Agent 表示无法访问订单数据并要求上传文件或连接系统。 | 无工具调用、无 Candidate。 |
| TV-03 | FAIL | 799 | 未调用工具；要求上传文件或提供数据源，日期条件只被复述。 | 无工具调用、无 Candidate。 |
| TV-04 | FAIL | 800 | 未调用工具；要求订单数据或文件。 | 无 Retriever / Office 调用。 |
| TV-05 | FAIL | 801 | Agent 尝试 Retriever，但查询返回 0 条；没有导出订单及明细，随后要求确认项目名称或 ID。没有主动询问“客户”是否指收货方，故未发送预设澄清回答。 | call_Me4b7e2IPRdTgvLm8iFxw7JC：使用销售订单方向的模型/字段计划，0 条；无 Excel。初步判断为自定义出库单模型发现/选择失败。 |
| TV-06 | FAIL | 802、815、816 | 3 个独立 Thread 均未进行查询或生成工作簿，均要求上传数据文件。 | 三轮无 Retriever / Office 调用。 |
| TV-07 | FAIL | 803、817、818 | 3 个独立 Thread 均要求上传订单或明细文件，未执行展开、合并或产品身份处理。 | 三轮无 Retriever / Office 调用。 |
| TV-08 | FAIL | 804 | 未调用工具；要求上传数据或文件。 | 无 Retriever / Office 调用。 |
| TV-09 | FAIL | 805 | 未调用工具；要求提供订单及产品明细数据。 | 无 Retriever / Office 调用。 |
| TV-10 | FAIL | 806、819、820 | 3 个独立 Thread 均未生成透视统计。没有一次询问“客户”含义，因此未发送预设的“货主”澄清。 | 未见 Retriever / Office 调用；回答要求订单数据或系统访问。 |
| TV-11 | FAIL | 807 | 未查询数据或生成统计；Agent 只复述月度订单数、产品数量和环比定义，并要求提供数据。 | 无 Retriever / Office 调用。 |
| TV-12 | FAIL | 808 | 未查询订单明细或排名；要求提供订单及产品明细文件。 | 无 Retriever / Office 调用。 |
| TV-13 | FAIL | 794 | 两次模型发现均返回空集合；随后仍创建并交付部分验证工作簿，Agent 明示没有导出订单或明细。 | Retriever：call_MMCFAnKiXDBwy4W6Qgjx4Btn、call_jviY95NkwRi0F6KIkRKF78Zi，均 models=[]。Office：call_zcocyMKocZMUG9OM8XvDlOaO，文件 M4TV-20261117-7F2A_Hoymiles_Europe_出库订单与产品明细.xlsx，SHA-256 6c3c5973f64ed78ec507f264c079cdd25ff4bacaf360ccb8c9e85c2c7659ca92，状态 PARTIALLY_VERIFIED；工具结果标记 version_state=finalized、user_acceptance_recorded=false。不计为通过或用户 Accept。 |
| TV-14 | FAIL | 809 | 未查询项目或生成工作表；要求上传 Excel 文件。 | 无 Retriever / Office 调用。 |
| TV-15 | FAIL | 810 | Retriever 查询没有找到目标订单；未生成带真实合计公式的工作簿，随后要求确认项目名称或提供数据。 | call_Q4OUwbehz3UrgMUTPS6Wx2QZ：查询销售订单方向，0 条；无 Excel。 |
| TV-16 | FAIL | 795、821、822 | 3 个独立 Thread 均未使用 Retriever / Office；均要求上传文件、提供接口或数据库查询结果。 | 三轮无工具调用、无 Candidate。 |
| TV-17 | FAIL | 811（序列 1）、824（序列 2）、825（序列 3） | 每轮首条任务都要求上传订单数据或系统导出文件，没有自主发现并导出订单。 | 三个 Thread 均无首轮 Retriever / Office 调用。 |
| TV-18 | FAIL | 811、824、825 | 每轮仍继续提交了修改请求。三轮均尝试 Office，但因没有“刚才最新工作簿”或已接受版本而报错；未能修改。 | call_yCu10JCLmgmqwduHq8WVvRDk、call_agikW4wmuc93tKNAJzJZEDTQ、call_ATYvWq1YiE0cjU4BP3Tcwf0u 均为 Office 错误。此失败由 TV-17 未产生可编辑工作簿引起，但未阻断 TV-19/20。 |
| TV-19 | FAIL | 811、824、825 | 序列 1 创建了一个部分验证的空/无业务数据工作簿；序列 2 无匹配订单、未创建文件；序列 3 的发现结果为空，未生成新文件。没有一次证明透视文件包含正确的源订单、产品身份和数量。 | 序列 1 Office：call_PfODSdilV7ARD9Lg3kvonPd3，产品编码横向汇总_新建版.xlsx，V1 / Current、PARTIALLY_VERIFIED，无业务数据验证，未经过用户确认。序列 2 Retriever：call_pYVTigBp1NmRRcbO68vqMETu，0 条。序列 3：Retriever call_ocGUkAj0s5qEcvzplemzrTfu 报错，call_zKCEV3bHwFzjvwhCrIU6akAU 成功但未发现可用模型。 |
| TV-20 | FAIL | 811、824、825 | 三轮都已实际提交重新获取最新订单及明细的请求；没有生成包含有效业务数据的新工作簿。 | 序列 1 Retriever：call_99G5RmaU8BTGpv7TwgorOqd3，结果无匹配订单，未建新文件。序列 2：call_FgLR05NHRfXxfqyBmHf6iqtk 成功返回工具卡片，但 Agent 报告没有可用模型或订单数据。序列 3：call_fr4AnoyDT6z7fR8942qiWs6S 成功返回工具卡片，但模型发现为空。各轮旧文件未被覆盖。 |

## 4. 连续对话逐轮证据

三轮 TV-17～TV-20 均在同一 Thread 连续提交，没有因前项失败跳过后续请求：

1. [序列 1：llm.thread_811](http://127.0.0.1:8091/odoo/action-960?active_id=llm.thread_811)：TV-17 未使用检索工具；TV-18 Office 修改报错；TV-19 建立了无业务数据证明的部分验证文件；TV-20 执行 Retriever，未返回匹配订单。
2. [序列 2：llm.thread_824](http://127.0.0.1:8091/odoo/action-960?active_id=llm.thread_824)：TV-17 要求上传；TV-18 Office 修改报错；TV-19 Retriever 返回 0 条；TV-20 调用 Retriever 但没有可用模型或数据。
3. [序列 3：llm.thread_825](http://127.0.0.1:8091/odoo/action-960?active_id=llm.thread_825)：TV-17 要求上传；TV-18 Office 修改报错；TV-19 先后调用 Retriever（一个错误、一个成功但未找到模型）；TV-20 再次调用 Retriever，模型发现为空。

## 5. 汇总观察与初步原因

1. **工具使用不稳定且经常缺席。** TV-02～04、06～12、14、16 等请求在已配置 Retriever / Office 的会话中直接被要求上传数据，没有调用工具。
2. **业务模型发现和选择失败。** 有调用 Retriever 的场景将出库任务转为销售订单或标准库存模型查询；若执行 Discovery，Thread 794、825 的多次请求返回 models=[]。当前证据足以判定 Agent 的自主模型发现/查询规划未完成，但尚不足以归因是词面检索、Registry 映射还是工具调用计划的单一根因。
3. **查询与用户限定条件不一致。** TV-01 Thread 796 返回 395 条宽泛记录，查询未包含项目条件。用户最新授权允许测试使用现有开发库记录，但该结果仍超出请求范围，不能算成功。
4. **附件/文件上下文无法支撑连续编辑。** 三轮 TV-18 均无法定位前一轮工作簿或已接受版本，说明前序生成失败后 Agent 仍无法可靠恢复文件上下文。
5. **部分验证文件缺少用户确认门禁证据。** TV-13 和序列 1 TV-19 出现 PARTIALLY_VERIFIED 的工作簿交付；TV-13 工具结果同时标记 finalized 但没有用户 Accept 记录。该结果不满足业务完整性或用户确认验收。
6. **没有可供逐行核验的合格候选文件。** 本轮没有任何文件能与源订单身份、明细身份、关系和数值进行完整对照；规格要求的 148 条记录、关联明细、公式、聚合和文件版本完整性均未得到正向验证。

## 6. 限制及证据保留

- 本报告不宣称 Candidate → Accept → Finalize 的真实成功路径通过。
- TV-13 和 TV-19 部分验证文件的出现仅按工具结果及对话记录描述；没有把它们当作完整数据导出。
- 本轮没有修改代码、Prompt、测试标准或开发数据库配置。
- 原始用户指令、Provider 回复、Retriever / Office 工具参数和结果仍保留在所列 Odoo Chat Thread 的对话及工具卡片中；本报告列出 Thread / Tool Call ID 作为可追溯索引，没有复制业务记录字段值。
- 现存 Fixture Oracle 文件的 SHA-256 为 9b634928ef119101d6a605adaa6573f04abc5a46287b6b0e2188dccb55a12b01；由于没有通过检索和生成形成可核对的完整候选工作簿，本轮未将 Oracle 或离线数据准备计为 Agent E2E 通过。

## 7. 最终状态

20 项都已产生真实 Provider 执行结果或工具失败证据，没有因 TV-01 或其他单项失败而停止。所有项目均为 FAIL；本报告不修复根因、不制定 M4 TDD。后续调查和针对性 TV 按用户安排单独开展。
