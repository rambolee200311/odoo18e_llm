# BeeSmart Agent OpenAI Conversation 与 Knowledge 注入机制分析

**日期：** 2026-12-09

**范围：** 只读检查当前 `wd_agent` 源码、PVT-10 Runtime Trace 与 OpenAI 官方 API 文档；未修改代码、Prompt、Knowledge 或 Runtime 行为。

## 结论摘要

1. 正常持久化路径下，一个 `wd.agent.thread` 复用一个 OpenAI Conversation ID。Runtime 读取 `openai_conversation_id`，只有该字段为空时才创建 Conversation 并写回 Thread。
2. Mapping、Skill 正文与当前任务、页面上下文拼接后，作为 `input` 中的一条 `role=user` 消息提交。静态 Runtime 指令 `_INSTRUCTIONS` 则单独放在 Responses 请求的顶层 `instructions` 参数。
3. 每个新 Run 会重新解析知识并把所选 Mapping、Skill 正文再放入新的用户消息。由于新 Run 仍使用同一个 Conversation，OpenAI 会将这条输入及其响应继续加入历史；后续请求会带上 Conversation 中已有项目。因此相同知识正文在当前实现中重复累积。
4. PVT-10 每轮首请求的输入 Token 分别为 30,616、60,608、90,240、120,030；逐轮增加 29,992、29,632、29,790。每轮提交的输入体约 63.3k 字符，Knowledge Block 哈希完全一致。证据强烈支持“重复注入同一知识块 + Conversation 历史增长”造成阶梯式增长；Usage 只有整次请求的 Token 数，没有逐条消息的 Token 拆分，因此不能把每个增量精确归于知识正文。
5. OpenAI Conversation 能保留以前注入的知识，因此应用若后续不再发送相同正文，可以避免再次添加副本；但 OpenAI 不会自动按内容哈希去重，也不会因版本相同而只保留一份。当前实现每个 Run 都显式重发，所以原生 Conversation 机制没有阻止重复。

## 1. 源码执行路径

### 1.1 Thread 与 OpenAI Conversation ID

[`agent_thread.py`](../../wd_agent/models/agent_thread.py#L9-L14) 在 `wd.agent.thread` 上定义单值字段 `openai_conversation_id`。Runtime 在 [`agent_runtime.py`](../../wd_agent/models/agent_runtime.py#L166-L182) 读取该字段；仅在为空时执行 `client.conversations.create()`，随后把新 ID 写回 Thread。

每个 Run 的 Responses 循环都将这同一个局部 `conversation_id` 传给 `_stream_response()`（[`agent_runtime.py`](../../wd_agent/models/agent_runtime.py#L204-L225)）。所以同一持久 Thread 的正常执行路径使用相同 Conversation；新建 Thread 则没有此字段，首次 Run 会创建自己的 Conversation。若字段未保存、被清空或 Thread 被替换，Runtime 会重新创建，故“始终相同”应理解为正常持久化路径上的行为。

### 1.2 Knowledge 正文放在哪个 API 参数

`_prepare_user_input_with_manifest()` 在 [`agent_runtime.py`](../../wd_agent/models/agent_runtime.py#L1585-L1649) 读取所选 Knowledge 的已发布正文，生成带类型、代码和版本标记的片段，形成 `knowledge_block`，然后将它追加到当前用户任务及可选 ERP 页面上下文后面：

```text
user_input = [{"role": "user", "content": 当前任务 + 页面上下文 + Knowledge Block}]
```

Responses 请求在 [`agent_runtime.py`](../../wd_agent/models/agent_runtime.py#L359-L366) 分别设置：

- `input`: `input_items`，新 Run 首次请求时即包含上述用户消息。
- `instructions`: 静态 `_INSTRUCTIONS`，属于 Runtime 行为指令，不是 Mapping 或 Skill 正文。
- `conversation`: 当前 Thread 的 OpenAI Conversation ID。

OpenAI 对 `instructions` 的定义是高层行为指令，优先级高于 `input` 中的用户消息；Conversation State 文档还指出顶层 `instructions` 只应用于提交该参数的请求。参见[官方 Text generation 指南](https://developers.openai.com/api/docs/guides/text)及[Conversation state 指南](https://developers.openai.com/api/docs/guides/conversation-state)。

### 1.3 新 Run 与同一 Run 的工具续调

每个新消息都会重新调用 `_prepare_user_input_with_manifest()`，以该 Message 的知识选择结果建立新 Manifest 和输入消息；函数没有检查该 Thread 的历史是否已经含有同一 `knowledge_block_sha256`，也没有跳过旧正文的逻辑。

同一 Run 内模型发出 Function Calling 后，Runtime 将 `pending_input` 改为工具输出（[`agent_runtime.py`](../../wd_agent/models/agent_runtime.py#L235-L285)），不会在每次工具续调时再次显式发送完整知识块。不过这些 Responses 请求仍引用同一个 Conversation，API 会把既有历史纳入有效上下文。

## 2. PVT-10 Trace 证据

证据目录：[`PVT-10-Continuous-List-View-All`](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-10-Continuous-List-View-All/)。汇总文件为 [`knowledge-repetition-evidence.json`](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-10-Continuous-List-View-All/knowledge-repetition-evidence.json)，其中保留每轮原始 Runtime Trace 的相对路径。

四次任务均在 Odoo Thread `23395` 中运行，消息 ID 为 `230 / 232 / 234 / 236`，各自有独立 Run。四轮的 `knowledge_block_sha256` 均为：

```text
3856bef6c3c65515bb7584a7f95b2af2da08e8b442488302fd8f35ff2eb781a4
```

四轮 All 模式选择的知识正文相同：六份 Mapping（Contact、Inbound Order、Outbound Order、Product、Project、Stock）及五份 Skill（Inbound Order、Outbound Order、Package、Project、Stock）。Knowledge Block 相同，但每个 Run 的 Manifest SHA-256 不同，因为 Manifest 还绑定各自的 Run、Message 等信息。

| PVT-10 任务 | 首次 `input` 字符数 | 首请求 `input_tokens` | 其中 `cached_input_tokens` | 相比上一轮 Token 增量 |
|---|---:|---:|---:|---:|
| 1 | 63,377 | 30,616 | 1,174 | — |
| 2 | 63,341 | 60,608 | 31,122 | +29,992 |
| 3 | 63,337 | 90,240 | 60,773 | +29,632 |
| 4 | 63,344 | 120,030 | 90,557 | +29,790 |

每一轮首个请求都明确包含当前 Knowledge Block。每个请求体约 63.3k 字符并不代表这些字符全是知识正文：其中还包括该轮用户任务及上下文；但四轮知识块哈希相同，且正文在每个新 Run 都重新附加。

### Token 增长原因及证据强度

增长由两个同时发生的因素构成：

1. **重复注入知识：** 新 Run 的用户消息再次包含约 63.3k 字符的完整请求文本，其中有同一组 Knowledge 正文；按实际 Token 总量观察，该块带来的增量级别约为每轮 3 万 Token。
2. **Conversation 历史累积：** OpenAI Conversation 保留此前任务、模型回应、工具调用及工具结果。当前 Run 的有效输入不仅包含新消息，也包含历史。

因此，约 30k 的规律增量与一次重复知识块相符，但不能仅凭总 Usage 把增量精确切分为“知识块恰好 X Token”与“其他历史恰好 Y Token”。用户任务文本每轮略有变化，历史中的回应及工具结果也不同。证据自身也明确注明：它证明了重复注入和上下文增长，但未把所有 Token 增量归结为单一因素。

## 3. OpenAI 原生 Conversation 能力与边界

Responses API 的 `conversation` 参数会把 Conversation 中的项目追加到该次请求的有效输入前；响应完成后，本次输入项目和输出项目也会加入 Conversation。见[Responses API 官方 Create response 参考](https://developers.openai.com/api/reference/resources/responses/methods/create)。因此当前流程为：

```text
Run 1: 当前任务 + Knowledge Block → Conversation 历史
Run 2: 旧历史 + 当前任务 + 同一 Knowledge Block → Conversation 历史
Run 3: 上述历史 + 当前任务 + 同一 Knowledge Block → Conversation 历史
```

原生机制会保留先前知识，但它是会话状态存储与延续机制，不是内容去重机制。`knowledge_block_sha256` 是 BeeSmart Runtime 记录的证据字段；源码没有把该哈希传给 OpenAI 作为去重键，OpenAI API 也没有“若该正文此前出现过则不再加入”的 Conversation 参数。

若应用在后续 Run 不再把相同版本正文放入新 `input`，Conversation 中已有的历史项目仍会提供此前上下文；这会避免新增一个重复副本，但不删除既有项目，也不压缩旧历史。若 Knowledge 更新，旧版本仍留在历史里；本分析不把这种情况延伸为具体产品设计。

### Prompt caching 不是 Conversation 去重

PVT-10 中 `cached_input_tokens` 随历史增长，从 1,174 上升到约 90,557，说明请求有大量前缀缓存命中。这可以减少重复前缀的重算、降低缓存 Token 的输入单价及首 Token 延迟；它不会从 Conversation 删除旧消息，也不会让 `input_tokens` 变小。OpenAI 官方说明缓存复用的是相同前缀的 KV 状态，缓存 Token 仍计入 TPM；见[Prompt caching 指南](https://developers.openai.com/api/docs/guides/prompt-caching)。因此“已缓存”不等于“知识没有再次累积”。

## 4. 证据限制

1. Runtime 日志脱敏规则将键名含 `conversation` 的值替换为 `[REDACTED]`（[`runtime_logging.py`](../../wd_agent/models/runtime_logging.py#L9-L15)）。所以 PVT-10 原始 Trace 不能直接展示四次请求的实际 Conversation 字符串 ID 是否逐字相同；同一 Thread、持久字段及 Runtime 读取/复用逻辑共同支持该结论，但 Trace 的 ID 本身不可核验。
2. Responses Usage 记录的是请求级 Token 总数和缓存 Token 数，不含每条 Conversation item、每段 Knowledge 文本的独立 Token 分解。因此 29.6k–30.0k 是观察到的 Run 间增量，不是逐字段解析后的精确知识块 Token 数。
3. 本次没有重新运行 PVT，也没有从 OpenAI 远端读取 Conversation item 列表；分析基于已存源代码和 PVT-10 原始证据文件。

## 5. 回答汇总

| 问题 | 结论 |
|---|---|
| 同一 Thread 是否始终用同一个 Conversation ID？ | 正常持久化路径会复用 Thread 字段中的 ID；字段为空时创建新 ID。PVT-10 Trace 因脱敏未暴露 ID 字符串。 |
| Mapping / Skill 在 `input` 还是 `instructions`？ | 正文在 `input` 的 `role=user` 内容里；`instructions` 只有静态 `_INSTRUCTIONS`。 |
| 每个新 Run 会否把相同正文再次写入 Conversation？ | 会。源码每 Run 重新解析并拼入输入；Responses Conversation 会累积完成的输入和输出。 |
| PVT-10 每轮约 +30k Token 的原因？ | 每 Run 重复加入同一约 63.3k 字符 Knowledge Block，同时 OpenAI Conversation 历史变长。Token 总量无法按消息精确拆分，但这是与 Trace 一致的直接解释。 |
| OpenAI 原生 Conversation 能否避免重复累积？ | 它会保留旧知识；应用不再重复提交正文即可不再新增副本。API 不会自动按版本/哈希去重，也不会自动移除已存的重复内容。 |

## 参考的 OpenAI 官方文档

- [Conversation state](https://developers.openai.com/api/docs/guides/conversation-state)：Conversations API 持久保存 Conversation 项目，并供多轮 Responses 使用。
- [Responses API — Create response](https://developers.openai.com/api/reference/resources/responses/methods/create)：Conversation 项目会先进入本次输入，完成后的本次输入和输出会追加到 Conversation。
- [Text generation — instructions 与 input](https://developers.openai.com/api/docs/guides/text)：`instructions` 用于高层行为指导，优先于 `input` 中的用户消息。
- [Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching)：缓存重用相同前缀的计算；缓存 Token 仍计入 TPM。
