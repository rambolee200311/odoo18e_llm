# Thread 5520 Agent 上下文与 Token 消耗 RCA

**日期：** 2026-12-03  
**范围：** 仅分析 Thread 5520 已有 Provider SDK 审计、持久化消息、Oracle 记录及源码。未调用 Provider、未重跑 HVR、未修改产品代码。  
**结论：** Thread 5520 的用户任务、后续澄清、4 份相关 Mapping（包括入库产品数量公式）均实际进入 Agent 的 Provider 上下文。872,498 是 16 次 Provider 请求的累计用量，其中绝大多数来自每轮重复发送的系统提示、工具 Schema 和大型 Retriever 结果。任务未完成的直接原因是 Agent 未将已知 Mapping 转成 Office Collector 计划；它发出一个格式错误的 Retriever 查询，在收到明确 `INVALID_QUERY` 后未纠正，同时没有续完出库分页，最终自行结束。未发现上下文截断、Mapping 漏注入、错误消息丢失或 Odoo 生成循环提前终止的证据。

## 1. 证据范围与边界

主要原始证据：

- [provider_sdk_audit.jsonl](provider_sdk_audit.jsonl)，32 条 `sdk_request_submitted` / `provider_response_received` 事件；SHA-256：`03e64565d1bde9974a85f62a8644e21c0a3ed77890105f26294a6423f6e85cce`。
- [provider_request_summary.json](provider_request_summary.json)：逐请求 Token、工具 Schema、Mapping 标识及调用摘要。
- [run_manifest.json](run_manifest.json)：Thread、持久化消息、Retriever 调用、usage receipt、Office/Collector/Hosted CI 状态。
- [agent_thread_trace.json](agent_thread_trace.json)、[agent_followup_trace.json](agent_followup_trace.json)、[continuation_trace.json](continuation_trace.json)：各轮持久化消息及工具执行状态。
- [oracle_scope_counts.json](oracle_scope_counts.json)：现有开发库的只读 Oracle 计数。该文件未传给 Provider。

审计文件含业务查询返回值，保留在现有受限证据目录，本报告不复制记录内容。Provider usage 可精确按请求统计；OpenAI 未提供按 system prompt、Mapping、Schema、单条历史消息分别拆分的 Token 数，因此这些组件的精确 Token 归属为 **UNKNOWN**。以下字符数仅用于解释重复规模，不能换算成精确 Token 或费用。

## 2. 872,498 Token 的组成

SDK 审计中有 16 个请求/响应对：15 次 Agent 对话请求，以及 1 次 Registry Discovery 内部语义重排请求。

| 请求类别 | 请求数 | Prompt Token | Completion Token | 合计 |
|---|---:|---:|---:|---:|
| Agent 对话（包含工具调用轮次） | 15 | 850,999 | 2,107 | 853,106 |
| Discovery GPT 重排 | 1 | 19,370 | 22 | 19,392 |
| **SDK 审计总计** | **16** | **870,369** | **2,129** | **872,498** |

Agent 每轮平均输入 56,733 Token；首轮为 13,891，最高一轮为 111,140。Prompt Token 占总量约 99.8%，主要消耗是反复输入已有上下文，不是模型生成长篇答案。审计 usage 另报告 555,812 `cached_tokens` 和 314,509 `cache_write_tokens`；它们属于 Provider 的缓存统计，不能据此推算本次费用。

### 逐请求上下文与用量

`S/U/A/T` 分别表示 Provider payload 中 system/user/assistant/tool 消息数；Agent 请求还带两份工具 Schema。Token 数为该次 Provider 响应的原始 usage。

| # | 请求 ID 前缀 | 类型与当轮动作 | 消息数 S/U/A/T | Prompt | Completion |
|---:|---|---|---:|---:|---:|
| 1 | `29f7d2e4` | Agent：Registry discover | 7/1/0/0 | 13,891 | 71 |
| 2 | `555cc747` | 内部重排：用户查询 + 757 个候选元数据，无 Thread 历史/工具 | 1/1/0/0 | 19,370 | 22 |
| 3 | `2e31b5dd` | Agent：describe 入库订单 | 7/1/1/1 | 16,769 | 38 |
| 4 | `7d77bfda` | Agent：describe 出库订单 | 7/1/2/2 | 23,072 | 38 |
| 5 | `7d04a537` | Agent：describe 项目 | 7/1/3/3 | 32,292 | 34 |
| 6 | `faea2593` | Agent：搜索目标项目 | 7/1/4/4 | 41,521 | 66 |
| 7 | `9100166f` | Agent：describe 入库产品行 | 7/1/5/5 | 41,669 | 39 |
| 8 | `fd72a858` | Agent：describe 出库产品行 | 7/1/6/6 | 43,764 | 39 |
| 9 | `270d9c9a` | Agent：describe 产品 | 7/1/7/7 | 48,424 | 34 |
| 10 | `2b3d0f62` | Agent：询问入库产品数量来源，未调用工具 | 7/1/8/8 | 61,662 | 263 |
| 11 | `930efea6` | Agent：收到产品数量澄清后 describe 托盘子产品行 | 7/2/9/8 | 61,969 | 41 |
| 12 | `2659bf2c` | Agent：搜索入库订单，返回 225 条 | 7/2/10/9 | 64,339 | 117 |
| 13 | `5609607e` | Agent：搜索出库订单，返回 500/619，`has_more=true` | 7/2/11/10 | 78,700 | 117 |
| 14 | `abe271a2` | Agent：以数量来源未定及 119 条未读取为由停止 | 7/2/12/11 | 111,140 | 320 |
| 15 | `15b1f825` | Agent：尝试查询 225 个父记录关联，Domain 含非法字符串 | 7/3/12/10 | 108,644 | 723 |
| 16 | `cb9b5372` | Agent：收到 `INVALID_QUERY` 后最终停止 | 7/3/12/10 | 103,143 | 167 |

第 3 至 16 次 Agent 请求都重复带入相同的 7 条系统消息、两个工具 Schema 和 4 份 Mapping；对话消息及工具回执逐轮累加，后期受 25 条 Thread 消息窗口限制而淘汰更早消息。该表同时显示：Provider 输入从首轮 13,891 增至峰值 111,140 Token；请求 16 仍保留三条 user 消息以及前序错误工具回执。

### 重复输入证据

每次 Agent 请求都重发 7 条 system 消息，合计 42,265 字符；每次还发送 `odoo_record_retriever` 和 `office` 两份 Schema，合计 14,877 字符。15 次 Agent 请求因此重复发送约 633,975 个 system 字符、223,155 个 Schema 字符。四份 Mapping 本身共 17,288 字符，每次 Agent 请求均出现，合计 259,320 个字符。

前序工具结果也随消息历史重复进入后续 Provider 请求：审计中 12 份不同 Retriever 结果合计 299,789 字符，但它们在各轮请求 payload 中累计出现 2,146,414 个字符，重复部分为 1,846,625 个字符。较大的结果包括产品模型 `describe`、500 条出库订单搜索结果及入库订单搜索结果。到后期请求，Provider 每轮接收 32 条消息：7 条系统消息和最近 25 条 Thread 对话消息；在这个窗口内，大型工具结果会随后续调用继续计入输入。

另有一次 Discovery 重排把 757 个 Registry 候选的模型名、描述及 `_rec_name` 放入请求，user payload 约 85,545 字符，消耗 19,370 Prompt Token。源码 `_retriever_chat_rerank_discovery()` 使用空消息集，只附当前查询和 Registry 候选，不带 Thread 历史、业务记录、工具 Schema 或 Oracle（[llm_tool.py:603-655](../../../../../../office_engine/office_engine_m3/models/llm_tool.py)）。

因此，872,498 的直接解释是：Agent 多次调用 Provider；每次都重发较长 system 指引、Mapping、工具 Schema 及仍在 25 条窗口中的旧工具结果，再加一次完整 Registry 候选重排。不是 872,498 个 Token 的新业务数据，也不是单次上下文大小。

### Token 计量差异

`run_manifest.json` 中 15 条 `office.llm.usage` receipt 合计 853,106 Token，与 15 次 Agent 对话请求一致；SDK 审计另有 19,392 Token 的重排调用。源码显示 Thread 非流式响应在 M2 `_handle_non_streaming_response()` 中记录 usage（[llm_thread.py:645-669](../../../../../../office_engine/office_engine_m2/models/llm_thread.py)），而 Registry 重排从 Retriever 代码直接调用 `provider.chat()`（[llm_tool.py:648-655](../../../../../../office_engine/office_engine_m3/models/llm_tool.py)）。现有 Thread usage receipt 未包含这次内部调用。若 `office.llm.usage` 被当作 Thread 的全部 Provider 消耗，这构成 19,392 Token 的计量缺口；SDK 审计则记录完整。

## 3. 上下文与 Mapping 是否正确传入

### 用户任务没有丢失

Thread 最终持久化消息数为 32。末两次 Provider 请求均带 7 条 system 消息、3 条 user 消息、12 条 assistant 消息和 10 条 tool 消息。三条 user 消息包含原始 HVR-06 业务要求、关于“产品数量而非托盘数量”的澄清，以及要求依据现有信息继续且不提供技术提示的后续指令。最后请求仍包含原始项目、日期、状态、排除测试项目、输出工作表、计算要求及数量口径。

M2 的 `get_llm_messages(limit=25)` 对 Route B 将所有有效 Thread 用户消息与最近消息窗口合并（[llm_thread.py:188-211](../../../../../../office_engine/office_engine_m2/models/llm_thread.py)）。本 Thread 仅有三条用户指令，审计确认它们均在最终 Provider 请求中。因此本次失败**不是原始任务或用户澄清被 25 条窗口裁掉**。

### Inbound Order Mapping 和公式已实际注入

15 次 Agent Provider 请求全部包含以下四份系统 Mapping：

- `SEM-MAP-INBOUND-01`（4,455 字符）
- `SEM-MAP-OUTBOUND-01`（5,010 字符）
- `SEM-MAP-PROJECT-01`（3,161 字符）
- `SEM-MAP-STOCK-01`（4,662 字符）

未注入 Contact Mapping。Inbound Mapping 的原文包含父行到托盘子产品行的关系、父产品为空时从子层取得产品，以及公式：

> 父行.quantity = Σ(每条托盘子产品行.quantity × 父行.pallets)

此口径也与实际模型 `_compute_quantity()` 一致：对子行 `pallet.quantity * record.pallets` 求和（[inbound_order.py:657-668](../../../../../../addons/worlddepot/models/inbound_order.py)）。Mapping 加载器只按当前用户消息匹配别名并将正文作为 system message 添加（[llm_thread.py:114-153](../../../../../../office_engine/office_engine_m3/models/llm_thread.py)）；原始 SDK payload 在 15 次 Agent 请求中均能找到公式文本。故 Mapping 的加载、注入或公式传递没有缺失。

## 4. 实际调用链与任务停止点

1. Agent 首轮提交 `discover`。内部重排请求基于完整 Registry 候选；Retriever 返回的 discover 页面为 100 条且 `has_more=true`。Agent 随后描述入库订单、出库订单、项目、入库/出库产品行、产品及托盘子产品模型，并查到目标项目。
2. Agent 成功查询入库订单 225 条。
3. Agent 查询出库订单时，Retriever 明确返回 `count=619`、`returned_count=500`、`has_more=true`、`next_offset=500`。之后没有 offset=500 的下一页调用。最后答复也指出尚有 119 张订单未读取。
4. Agent 没有生成 Office `export_records` 计划，也没有提交 `effective_task`、`sources[]` 或关系 `collections`。因此 Collector、`dataset.json` handoff、Hosted Code Interpreter、Candidate、Accept、Finalize 和文件生成均未发生；`run_manifest.json` 对这些调用的计数均为 0。
5. 用户澄清产品数量口径后，Provider 第 15 个请求发出一个 Retriever 搜索，模型为 `world.depot.inbound.order.product`。Domain 含合法的 `inbound_order_id in [...]` 条件，随后多出一个字符串项 `"fieldsAndOrder?"`；Tool Call 仅提交 `operation`、`model`、`domain`，没有字段、排序、limit 或 offset。该请求被拒绝，回执为：`INVALID_QUERY: domain[1] must be a logic token ('|', '&', '!') or a 3-item term [field, operator, value]; got string.`
6. 第 16 个 Provider 请求的 tool 消息中包含以上完整错误。模型没有再次调用 Retriever，也没有转为 Office Collector 计划，而是以“缺少统一产品数量业务来源”和 119 条出库订单未读取为由结束。该结论与它已收到的 Inbound Mapping 公式不一致。

原始 `continuation_trace.json` 记录最后一次工具 `tool_failed`，随后持久化 assistant 最终答复；SDK 最后一轮 `finish_reason=stop`，无 tool call。此处的停止是模型返回最终答复后的正常结束，不是 Odoo 循环吞掉工具错误或提前退出。

## 5. 按问题分类的根因判断

| 现象 | 已确认的直接事实 | 分类与判断 |
|---|---|---|
| 累计 Token 达 872,498 | 15 次 Agent 请求合计 853,106；1 次 757 候选重排 19,392；大段 system、Schema 和工具历史每轮重复 | **确定性上下文成本特征**；非业务执行缺陷。逐组件精确 Token 归因 UNKNOWN。 |
| Inbound 数量公式未采用 | Mapping 及源码公式已传入；Agent 最终仍声称无统一来源 | **Agent 对已提供业务元数据的采用失败**。其内部判断原因不可观测，UNKNOWN。 |
| `INVALID_QUERY` 未纠正 | 模型生成 Domain 中非法字符串；校验器按工具 Schema 所要求的标准结构拒绝；下一请求收到具体错误，未尝试修正 | **Agent 参数生成及错误恢复决策失败**。未见本地转换篡改参数或超出 ORM 的校验证据。 |
| 出库分页未完成 | 明确返回 619/500、`has_more=true`、`next_offset=500`；无下一页请求；模型最终提到 119 条缺失 | **Agent 执行规划/继续执行失败**。Retriever 分页回执正常；Collector 自动分页能力未被调用。 |
| 任务未产出 Excel | Agent 在数据探索阶段停止；Office 工具、Collector、Hosted CI 调用均为 0 | **Agent 未从探索切换到完整数据收集和文件任务**。不是 Hosted CI 数据交接或文件验证问题，因为这些组件没有被触达。 |
| 最终答复及错误可见 | 失败结果保存在 tool message，后续 Provider 请求包含错误，assistant 答复持久化 | 本次没有证据支持消息持久化、Bus/SSE 或 Discuss 丢失缺陷。 |

### 是否存在确定性工程缺陷

针对本次任务完成失败，**未确认** Retriever、Collector、Office 或 Odoo 消息循环存在直接工程缺陷。Retriever 正确返回分页状态；错误校验拒绝了不符合 Domain Schema 的调用；错误也到达模型。Collector、Handoff 与 Hosted CI 未被调用，因此无法把失败归因于它们。

确认有一项独立的 **Token 计量覆盖差异**：Thread usage receipt 未计入 Discovery 重排调用的 19,392 Token。它影响内部汇总完整性，不是本次任务停止原因。

## 6. 指令重复、歧义及过度谨慎评估

每轮 Agent 请求的 system messages 共 42,265 字符，另有 14,877 字符工具 Schema。当前有效指令在多个层重复：完整任务/最新用户指令优先级、不得扩大范围、字段依据、分页完整性、Mapping 不产生筛选条件、执行前业务范围检查。这增加上下文长度，也使关键计算语义淹没在大量约束中。

可观察到一处潜在语义张力，但不能断定其导致本次失败：Mapping 外层说明称其为“schema knowledge, not a query filter or business decision”；Inbound Mapping 正文却提供了有源码依据的产品数量计算口径。另一个指引提醒“依赖声明可能缺失，不定义公式；若业务公式仍不清楚则应询问”。这些规则本意是防止模型臆造业务规则，但没有明确区分**Mapping 中经源码确认的计算事实**与**由用户决定的筛选范围/业务取舍**。模型最终把已提供公式仍当作待用户确认事项，符合“过度谨慎或未采用 Mapping”的表象；隐藏推理没有记录，因果仍为 UNKNOWN。

本任务中以下要求并非缺失：

- M3 指引明确说明 Retriever 用于发现和有界核实，不能手动搬运完整工作簿数据；Collector 执行声明的计划并负责分页/嵌套组装（[llm_thread.py:524-550](../../../../../../office_engine/office_engine_m3/models/llm_thread.py)）。
- Retriever 工具描述要求在用户需要全部匹配结果时继续分页直到 `has_more=false`；搜索回执返回 `count`、`returned_count`、`has_more`、`next_offset`（[llm_tool.py:328-360](../../../../../../office_engine/office_engine_m3/models/llm_tool.py)、[llm_tool.py:903-930](../../../../../../office_engine/office_engine_m3/models/llm_tool.py)）。M3 指引另要求分页查询维持相同模型、Domain、排序和源集合，并让 Collector 执行声明的完整数据计划（[llm_thread.py:394-401](../../../../../../office_engine/office_engine_m3/models/llm_thread.py)、[llm_thread.py:534-550](../../../../../../office_engine/office_engine_m3/models/llm_thread.py)）。
- M3 指引允许只读失败后最多两次针对性纠正，并禁止为取得结果而丢弃条件（同文件 341-356、416-429 行）。
- Retriever Schema 描述标准 Odoo Domain，限定 Domain 项为逻辑 token 或三项条件（[llm_tool.py:42-70](../../../../../../office_engine/office_engine_m3/models/llm_tool.py)、[llm_tool.py:1140-1199](../../../../../../office_engine/office_engine_m3/models/llm_tool.py)）。

所以“指引没有告诉 Agent 用 Collector、如何分页或错误后可以纠正”不符合现有证据。更准确的判断是：系统提示内容冗长且部分语义分层不够清晰，模型在执行中没有遵循若干已经存在的指引。

## 7. 最小改进建议

1. **不改数据链路或验证器。** 现有调用没有触达 Collector、Hosted CI 或 Verifier；扩大这些组件不能修复本次失败。
2. **压缩并统一重复指引。** 保留用户范围、权限及完整性要求，但将重复的“不得扩大范围/必须查全/描述后再查”合并为少量可执行规则。不要继续叠加更长的通用提示词。
3. **明确 Mapping 的决策边界。** 将“Mapping 不作业务决策”精确限定为“不替用户新增筛选范围或业务取舍”；Mapping 中有源码依据的关系和计算口径可作为 Agent 可使用的事实，避免已给出的公式被重新当作未知业务口径。
4. **以最小恢复行为表达现有政策。** 对工具明确指出的 Domain 结构错误，在保留原业务条件前提下修正错误项并重试；不允许用删除条件或扩大范围来规避错误。无需增加自动重试组件。
5. **区分 Thread Agent 用量与完整 Provider 用量。** 若 `office.llm.usage` 用作 Thread 总 Token，应把内部 Discovery 重排调用纳入统计；否则在用量报表中明确其不含内部重排。该项只修正可观测性口径，不改变任务执行。
6. **暂不设计新的上下文管理架构。** 本次用户指令和 Mapping 已完整到达模型；Token 问题主要是历史工具结果与指引重复输入。先按以上精简和计量建议评估，不据此直接引入摘要存储、关系规划器或业务门禁。

## 8. 最终判断

- **核心失败层：** Agent 的业务数据计划和错误后续决策。它未依据已加载 Mapping 形成跨模型数据依赖计划，没有选择 Collector 完整收集；错误调用后结束。
- **未发现：** 用户任务上下文丢失、Mapping 未注入、Retriever 错误未回传、分页元数据未返回、Odoo 循环提前终止、Collector/CI 执行故障。
- **确定的非功能性问题：** 若内部 usage receipt 被视为完整 Provider 账单，则漏计 1 次 Discovery 重排的 19,392 Token。
- **未知：** 模型为何在可见 Mapping 和明确错误存在时，仍判断公式不确定并终止。不能从 Provider API 结果反推出隐藏推理。
- **业务验收：** Thread 5520 没有调用 Office、Collector 或 Hosted CI，未生成工作簿，业务结果为 FAIL；真实 UI HVR 未在本次 Shell 运行中完成。

本报告是基于既有证据的补充 RCA，不改变任何历史 TV/HVR 状态，也不触发代码实施或新的验收轮次。
