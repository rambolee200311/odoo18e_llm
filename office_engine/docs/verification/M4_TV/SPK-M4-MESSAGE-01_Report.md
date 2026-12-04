# SPK-M4-MESSAGE-01：最终消息丢失 RCA / Spike

| 项目 | 内容 |
|---|---|
| 状态 | 消息丢失边界已定位；精确子原因 UNKNOWN；未修改发布逻辑 |
| 复现对象 | M4 Retest D02-B，Agent Thread 866，handoff 故障注入 |
| 环境 | 本地 Odoo UI、开发库 odoo18e_llm、OpenAI GPT-5.6 Luna / gpt-5.6-luna |
| 证据 | [M4_TV_Retest_20261118.md](M4_TV_Retest_20261118.md) §5；evidence/retest_20261118/provider_audit_index.jsonl、tool_execution_traces.jsonl；下面列出的源码 |

## 1. 问题

handoff 注入发生在 Retriever 成功返回 14 条合成产品、Office 收集完整数据之后、Hosted Code Interpreter handoff 之前。Office 返回失败，未创建 Candidate / version，Current 未变。Provider 后续产生准确失败说明，但 Thread / UI 未出现这条最终 assistant 消息。

## 2. 完整消息链检查

| 边界 | 实际检查与结果 | 结论 |
|---|---|---|
| Provider 请求/响应 | [Provider 审计索引](evidence/retest_20261118/provider_audit_index.jsonl) 中 Thread 866 的最终非工具响应 request_id 为 5d847751-c591-4168-b2ce-e8c8f1ddbed8；模型 gpt-5.6-luna，finish_reason=stop，response_tool_calls=[]，响应文本说明 14 条查询成功但 handoff 中断、没有生成或接受工作簿。 | Provider SDK 审计证实收到非空最终响应。 |
| Odoo LLM 处理 | [llm_thread.py::_generate_assistant_response()](../../../../odoo-llm/llm_assistant/models/llm_thread.py#L289-L329) 调用 model.chat 后，非流式路径进入 [_handle_non_streaming_response()](../../../../odoo-llm/llm_assistant/models/llm_thread.py#L487-L511)；后者提取 content/tool_calls，再调用 message_post，随后才 yield message_create。 | 源码规定正常非流式最终答复应先持久化，再产生消息事件。没有本次逐函数 entry/return 运行探针，无法确认最终响应是否到达该 handler。 |
| Thread 消息 / mail.message | 只读 ORM 记录 Thread 866 的 13 条消息，ID 471917–471929；最后一条是 Office Tool Execute 471929。没有 Provider 最终响应之后的 assistant mail.message。 | 最终文本没有持久化为 Thread assistant 消息。 |
| Silent Retrieval 分类 | [office_engine_m3/models/llm_thread.py::_office_m3_should_mark_silent()](../../../office_engine_m3/models/llm_thread.py#L258-L275) 只将空 body 的纯 Retriever assistant Tool Call 及 Retriever tool 消息标静默。Thread 866 的 Office assistant Tool Call 471928 和 Tool Execute 471929 都不属于静默类别。最终响应是非空纯文本；若按正常路径调用 message_post，也不符合静默判定。 | “已写入后被 M3 静默分类”不能解释数据库中没有该消息。 |
| Bus / SSE | M3 的 [message_post 与 _notify_thread](../../../office_engine_m3/models/llm_thread.py#L276-L311) 在持久化时设置标记并决定是否抑制 Bus；[generate 事件过滤](../../../office_engine_m3/models/llm_thread.py#L313-L357) 只按已持久消息的静默标记筛选。[SSE controller](../../../../odoo-llm/llm_thread/controllers/main.py#L31-L111) 消费 generate 已产出的事件。 | 没有数据库消息时，Bus/SSE/UI 过滤不能单独解释持久化缺失；是否还发生了一个次级事件丢失不影响上述判断。 |
| Discuss UI | 按复测记录刷新并重新打开 Thread 866 后仍看不到最终说明。 | 与持久消息缺失一致；不支持“仅瞬时 UI 未渲染但已存库”。 |

## 3. 根因判断

**已确认：** 最终答复缺口位于“SDK 已返回最终文本”到“assistant mail.message 持久化”之间。它不是单纯的 Bus/SSE 广播失败、UI 未渲染或已持久消息被 Silent Retrieval 过滤。

**UNKNOWN：** SDK 响应之后究竟是 Provider Adapter 未将内容返回给 Odoo LLM 处理器、处理器未进入非流式 handler、请求生成器提前停止、message_post/事务失败，还是其它异常。现有审计只记录 SDK 请求/响应和 Odoo 消息最终状态，缺少连接这两个边界的运行关联记录。不得把此原因归咎于 Silent Retrieval。

**刷新/重开：** 已在原 D02-B 实测，重新打开后仍不可见；没有重新调用 Provider。当前数据库证据说明失败消息没有持久化，故刷新不能恢复。

## 4. 最小修复范围建议

后续实现应只在下游补齐可关联、无凭据的状态观测和最终消息可靠发布：

1. 用现有 Thread/request correlation 关联 SDK response received、Adapter 返回、LLM handler 进入、message_post 成功/异常及生成结束状态。
2. 非空的最终业务结果、澄清或错误说明须持久化为可刷新读取的 assistant message；只能在消息事务成功后广播对应可见事件。
3. 最终 answer/error 不得被 Retriever 静默规则分类；纯 Retriever 消息仍保留内部审计并沿原规则隐藏。
4. 保留原工具调用、失败结果、Candidate/Current 及版本审计；handoff 失败不得创建 Candidate。
5. 对 D02-B 加故障注入回归：Provider 已返回文本，Odoo Thread 无可见最终消息应失败；刷新/重开仍可见为通过。

上述是修复边界建议，不是本轮实现。禁止通过吞掉 handoff 错误、伪造成功答复或改变 M2/M3 Candidate 门禁绕开问题。

## 5. 限制与未解决

- 没有新增 message_post 前后的只读探针，故只能定位到持久化前边界，不能指定最终代码行根因。
- 审计没有记录 API 凭据；实际用户业务数据的日志脱敏、保留及访问策略仍受 SRS OPEN-OFFICE-15 限制。
- 源码路径涵盖非流式主链；流式 generator 续接不在本 Spike 的修复范围，不能据此声称流式路径通过。
- 本结论只适用于 Thread 866 的一次 handoff 失败，不推断所有 Provider / UI 消息路径均存在同一缺陷。

