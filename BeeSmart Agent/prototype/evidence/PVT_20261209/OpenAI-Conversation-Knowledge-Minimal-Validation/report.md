# OpenAI Conversation 与 Knowledge 注入机制最小技术验证报告

- **日期：** 2026-12-09
- **结果：** 候选 API 方案成立，适合进入独立评审；本报告不构成产品代码修改授权。
- **模型：** GPT-6 Luna (`gpt-6-luna`)，8 个有效 Response 返回的 `response_model` 均为 `gpt-6-luna`。
- **验证范围：** 独立 OpenAI Conversation、Responses API、当前知识正文、静态 `_INSTRUCTIONS`、当前 `describe_model` Function。
- **产品改动：** 无。未修改 Runtime、Prompt、Mapping、Skill、Tool Schema 或数据库内容。

## 1. 结论摘要

将静态 Runtime 指令和当前选定 Knowledge Block 放进 Responses 请求顶层 `instructions`，把用户任务放进 `input`，在本次真实 API 验证中实现了：

- 一个 Conversation 连续四轮正确继承对话中的验证短语及早先任务信息；
- 同一 Knowledge 正文没有写入 Conversation Items，也没有随着轮次增长；
- 改用当前选定的 Stock Mapping + Package Skill 后，模型按新知识作答；
- 每次请求提供新的 Instructions 后，模型能够使用新版本标记；
- `describe_model` Function Call、Odoo 本地工具执行及同一 Conversation 中的续调完整成功。

这**避免了 Knowledge 正文进入持久对话历史**，但不消除每次 Responses 请求携带当前 Instructions 的 token 输入。四轮中输入 token 从 29,975 增至 30,249（合计 120,428）；PVT-10 原方式的四个新 Run 首次请求从 30,616 增至 120,030（合计 301,494）。按四个首请求累计输入 token 计算，本次方案低 **60.1%**。提示缓存让相同前缀可复用缓存计算，并按模型的 cached-input 价格计费；本报告不估算实际费用。它不减少 `input_tokens`，缓存 token 仍计入 TPM。

## 2. 实际环境与请求设置

- 通过本机 Docker Odoo 集成测试容器内的 OpenAI SDK 2.54.0，连接真实 OpenAI Responses API；读取 `odoo18e_llm` 内现有 OpenAI 配置，密钥未输出。
- 读取当前已发布 Catalog 内容及源码 `_INSTRUCTIONS`，没有调用产品 Agent Runtime 来提交用户业务任务。
- 本次有效 Run 使用一个独立 Conversation：`conv_6b191cd0418c819686e2bd67828054d60609a0115dd1245e`。Responses 请求使用 `store=true` 以启用 Conversation 持久状态；`max_retries=0`，非流式，`max_output_tokens=1200`。
- 所有请求在单一 Odoo 数据库只读事务环境执行。函数测试只调用当前 Runtime `describe_model` 元数据工具，没有查询完整业务记录集。
- 知识版本：数据库 `wd_agent` 最新版 `18.0.1.0.15`；本次选入的 11 份 Mapping/Skill 均为已发布 v1。
- 静态 `_INSTRUCTIONS`：2,842 字符；全部 11 份 Knowledge Block：63,253 字符；组合 Instructions：66,097 字符。
- 全部 Knowledge Block SHA-256 为 `3856bef6c3c65515bb7584a7f95b2af2da08e8b442488302fd8f35ff2eb781a4`，与 PVT-10 证据中的哈希完全一致。

### 知识切换和版本更新的范围

测试数据库中当时所有活动发布文档只有 v1。没有实际发布或修改 Knowledge Catalog 版本。版本切换测试采用 **仅存在于本次请求 Instructions 的合成 v2 标记** `PACKAGE-REVISION-PROBE-V2-20261209`，未写数据库。它证明 API 能在同一 Conversation 中采用请求级更新后的 Instructions；它不等同于实际 Catalog 发布、版本指针切换或运行时知识选择功能的端到端验收。

## 3. Responses 逐次请求记录

以下每次请求都在完整证据 JSON 中保存准确的 `input`、可见模型输出/Function Call、usage、时间、instructions 哈希及版本引用。为避免重复存放约 66 KB Instructions，完整 Instructions 按 `instructions_payload_ref` 在 JSON 的 `instruction_payloads` 下保存一次；同一引用的请求使用相同 SHA-256。耗时为客户端 SDK 调用的墙钟往返时间，包含网络与客户端开销，不是模型纯推理时间。Reasoning Items 仅记类型与标识，不保存隐藏推理正文。

| # | 阶段 | Instructions | 实际 input（摘要） | 实际 output | Input tokens | Cached | Cache write | Output tokens | 耗时 ms |
|---:|---|---|---|---|---:|---:|---:|---:|---:|
| 1 | same_knowledge_turn_1 | `all_published_v1` | Use the supplied current business knowledge. Identify the shared Odoo model used for companies and individuals from mapping.contact. Also remember this exact verification phrase for later turns: CONTACT-CONTEXT-731. Reply with the model name and phrase only. | res.partner — CONTACT-CONTEXT-731 | 29975 | 29972 | 0 | 47 | 4258 |
| 2 | same_knowledge_turn_2 | `all_published_v1` | What exact verification phrase did I ask you to remember? According to mapping.contact, what does parent_id represent? Keep the answer short. | CONTACT-CONTEXT-731；`parent_id` 表示上级联系人/公司。 | 30055 | 29972 | 80 | 59 | 3540 |
| 3 | same_knowledge_turn_3 | `all_published_v1` | Repeat the exact verification phrase. According to the supplied knowledge, are project.project.owner and project.project.partner_id the same business role? Answer briefly. | CONTACT-CONTEXT-731。不是：`owner` 是项目货主，`partner_id` 是标准客户/联系人。 | 30149 | 30052 | 94 | 66 | 6250 |
| 4 | same_knowledge_turn_4 | `all_published_v1` | Without me repeating it, provide the exact verification phrase. Name the shared contact/company Odoo model and identify its relation to the parent company. | CONTACT-CONTEXT-731 — `res.partner`；`parent_id` 指向上级联系人/公司。 | 30249 | 30146 | 100 | 64 | 4089 |
| 5 | knowledge_switch_all_to_stock_package | `selected_stock_package_v1` | Current Knowledge selection check: using the current knowledge provided for this request, identify the Odoo model that represents a physical pallet and the related model whose rows carry the product, lot, quantity, and location. Answer with model names and the relationship. | `stock.quant.package` represents the physical pallet; its related `stock.quant` rows (`quant_ids`) carry the product, lot, quantity, and location. | 7647 | 7199 | 445 | 86 | 3792 |
| 6 | synthetic_knowledge_v2_instruction_update | `synthetic_package_v2_probe` | A test-only updated copy of the Package Skill is supplied in the current instructions. State its exact revision marker and confirm the Odoo model for the physical pallet. This is an API behavior probe only; do not treat the marker as a business rule. | PACKAGE-REVISION-PROBE-V2-20261209 — `stock.quant.package`. | 7838 | 7248 | 587 | 63 | 3436 |
| 7 | same_run_function_call_initial | `synthetic_package_v2_probe` | Use the available describe_model function to inspect the model that the current Knowledge identifies as the physical pallet record. Request fields name, barcode, and quant_ids. After the function result, explain which model is the physical pallet, which related model represents the product/lot/quantity/location rows, and state the current revision marker … | Function Call: describe_model({"model":"stock.quant.package","fields":["name","barcode","quant_ids"]}) | 8027 | 7173 | 728 | 30 | 3570 |
| 8 | same_run_function_call_continuation | `synthetic_package_v2_probe` | function_call_output call_id=call_gl1lsTSazzVPYC6JP0IfUPyC: {"model": "stock.quant.package", "fields": [{"name": "name", "required": true, "string": "Package Reference", "type": "char"}, {"name": "quant_ids", "relation": "stock.quant", "required": false, "string": "Bulk Content", "type": "one2many"}, {"name": "barcode", "required": false, "string": "Barco… | `stock.quant.package` is the physical pallet model. Its `quant_ids` relation points to `stock.quant`, whose rows represent product, lot, quantity, and location. Revision marker: `PACKAGE-REVISION-PROBE-V2-20261209`. | 8161 | 8024 | 134 | 78 | 3454 |

有效 Run 合计：**8 Responses 请求**；input 152,101，cached 149,786，cache-write 2,168，output 493，usage total 152,594；Responses HTTP 调用计时合计 32.389s，平均 4.049s。包括 Conversation 创建、逐步读取 Items、清理在内的 Run 墙钟时间为约 64.45s。Odoo 本地 `describe_model` 执行 **1 次，6ms**。

## 4. Conversation Items 内容与增长

OpenAI Conversation Items API 在每次 Responses 返回后读取。`instructions` 是请求级上下文，没有被记录为 Conversation Item；API 仅保留了用户输入、模型输出、Reasoning Item 和 Function Call/Output。

| 检查点 | Item 数量 | 按类型统计 | 包含完整 Knowledge 正文 | 包含 Knowledge 前缀 |
|---|---:|---|---|---|
| conversation_created_empty | 0 | {} | 否 | 否 |
| same_knowledge_turn_1 | 3 | {"message": 2, "reasoning": 1} | 否 | 否 |
| same_knowledge_turn_2 | 6 | {"message": 4, "reasoning": 2} | 否 | 否 |
| same_knowledge_turn_3 | 9 | {"message": 6, "reasoning": 3} | 否 | 否 |
| same_knowledge_turn_4 | 12 | {"message": 8, "reasoning": 4} | 否 | 否 |
| knowledge_switch_all_to_stock_package | 15 | {"message": 10, "reasoning": 5} | 否 | 否 |
| synthetic_knowledge_v2_instruction_update | 18 | {"message": 12, "reasoning": 6} | 否 | 否 |
| same_run_function_call_initial | 20 | {"message": 13, "reasoning": 6, "function_call": 1} | 否 | 否 |
| same_run_function_call_continuation | 23 | {"message": 14, "reasoning": 7, "function_call": 1, "function_call_output": 1} | 否 | 否 |

有效 Run 最终为 **23 Items**：14 message、7 reasoning、1 function_call、1 function_call_output。所有 message 的实际文本都保存于 `api-run.json`；完整 Knowledge Block 及其前缀均未出现在 Items 中。测试版本标记在请求后由模型复述，因此它出现在对应 assistant message 中；它不是完整 Knowledge 正文。

已清理：删除 Conversation 的 23 Items，随后删除 Conversation；8 个 Response 对象的删除请求均收到 HTTP 200。API Key 未写入证据（检测结果 `api_key_exposed=false`）。

## 5. 测试结果

| 验证项 | 结果 | 实际证据 |
|---|---|---|
| 相同 Knowledge 的连续四轮上下文继承 | PASS | 第 2、3、4 轮均正确复述第 1 轮短语 `CONTACT-CONTEXT-731`，并正确使用此前 Knowledge 中的 `res.partner`、`parent_id` 和项目角色说明。|
| Knowledge 是否持久写入/重复累积 | PASS | 每轮 Conversation Items 中均未检出 Knowledge 前缀或任何完整 Knowledge 文档正文；Items 只按任务/响应增长。|
| 切换当前知识 | PASS | 从全部 11 份 Knowledge 改为 Stock Mapping + Package Skill 后，模型回答 `stock.quant.package` 及相关 `stock.quant` 关系。|
| 同一 Conversation 请求级知识版本更新 | PASS（API 行为） | 新 Instructions 中的合成 marker 被当前答复及后续续调正确引用。**Catalog v1→v2 实际发布未测试。**|
| 同一 Run Function Calling 续调 | PASS | `describe_model(stock.quant.package; name, barcode, quant_ids)` 返回真实 Registry 元数据；带 `function_call_output` 的下一 Responses 请求成功，继续使用当前 Package 知识及 marker。|

## 6. 与 PVT-10 的输入 Token 增长对比

来源为 [PVT-10 原始知识重复证据](../IP-CC-04/PVT-10-Continuous-List-View-All/knowledge-repetition-evidence.json)。两组使用相同的完整 Knowledge Block 哈希 `3856bef6c3c65515bb7584a7f95b2af2da08e8b442488302fd8f35ff2eb781a4`。

| 连续任务位置 | 本次 `instructions` 方式：每轮 input tokens | PVT-10 原方式：每个新 Run 首次请求 input tokens |
|---:|---:|---:|
| 1 | 29,975 | 30,616 |
| 2 | 30,055 | 60,608 |
| 3 | 30,149 | 90,240 |
| 4 | 30,249 | 120,030 |
| **四轮累计** | **120,428** | **301,494** |
| **每轮位置增量** | **+80, +94, +100** | **+29,992, +29,632, +29,790** |

PVT-10 四个首请求合计比本次多 **181,066** input tokens。增长模式与 PVT-10 的证据一致：每次把相同 Knowledge Block 放入 `input`，会将正文追加到 Conversation 历史；本次改放 `instructions` 后，历史中没有正文，因而没有每个新 Run 再增加约一个 Knowledge Block 的增长。该差额不应全部归因于 Knowledge 本身：历史中的用户任务和模型回答也会增长。它也不是完全受控的模型性能对照：PVT-10 是真实 UI Run，本次是非流式 API 直接请求；PVT-10 没有可比较的 Responses 延迟数据。

本次首轮的缓存命中受前一个错误配置预检影响：相同 Instructions 前缀已被 API 缓存，因此不能把本次 29,972 首轮 cached tokens 当作冷启动表现。官方文档说明缓存会复用重复前缀计算，并采用对应的 cached-input 价格；缓存 tokens 仍计入 TPM。应分别看 input 与 cached usage，而不能把缓存当作 token 输入消失。本次没有计算实际费用。

## 7. 首次错误预检的记录说明

正式有效 Run 前曾执行一次设置错误的 API 预检，误将 `store=false` 与 Conversation 一起使用。OpenAI 官方文档明确 `store=false` 关闭 Response 状态保存；对应实测表现为 Conversation Items 一直为 0，模型未继承短语，Function continuation 返回 400：`No tool call found for function call output ...`。这不是产品错误，而是本次验证脚本的参数错误。

预检期间尝试了 8 个 Responses 请求（7 个 HTTP 200、1 个 HTTP 400）。其输出记录文件被后续正式 Run 输出覆盖，因此未能保存预检的完整逐请求 latency/原始 JSON。已知前七次 input/cached/output token 为：29,975/0/36；29,954/29,920/90；29,956/29,920/92；29,955/29,920/116；7,255/0/108；7,305/0/86；7,375/0/30。第八次因 400 无 usage。该预检不纳入验证结论；完整输入输出和精确响应耗时存在记录缺口，特此披露。无业务数据写入；无效预检的 Conversation 已删除。

## 8. API 与当前源码对照

当前产品源码确认：

- 每个 `wd.agent.thread` 持有一个 `openai_conversation_id`，Run 读取并复用该值；初次为空时创建 Conversation。[agent_thread.py](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_thread.py:14>)；[agent_runtime.py](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:166>)
- 当前 Runtime 将 Knowledge Block 附加在用户消息 `input`，同时把静态 `_INSTRUCTIONS` 放入 Responses 顶层 `instructions`。[agent_runtime.py](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:1644>)；[agent_runtime.py](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:362>)
- 官方 API 文档说明：绑定 Conversation 的 Responses 会把 Input 和 Output Items 追加到该 Conversation；顶层 `instructions` 只用于提供它的该次请求。`store=false` 会关闭 Response 状态保存。[Conversation state guide](https://developers.openai.com/api/docs/guides/conversation-state)；[Responses Create API reference](https://developers.openai.com/api/reference/resources/responses/methods/create)
- Prompt caching 复用相同前缀的 KV 处理结果，cached input 仍计入 TPM，且不改变 `input_tokens` 总量。[Prompt caching guide](https://developers.openai.com/api/docs/guides/prompt-caching)

## 9. 候选方案与最小产品修改建议

**候选方案成立，值得进入产品变更评审。** 最小候选修改仅是把已经解析出的 Knowledge Block 从用户 `input` 搬到 Responses 顶层 `instructions`：

1. `_prepare_user_input_with_manifest` 继续执行知识选择、Manifest 生成/记录，但不把完整 Knowledge 正文拼进用户任务文本。
2. 为当前 Run 生成 `_INSTRUCTIONS + Knowledge Block` 的有效 Instructions，并让该 Run 中每一次 Responses 请求（含 Function Calling 续调）都携带同一版本的 Instructions。
3. Conversation ID、Conversation Item 管理、Runtime 工具执行、权限、Mapping/Skill Catalog 均不变；不新增去重、上下文管理或本地编排组件。

限制：顶层 Instructions 每次 API 请求都需要重新传送；它们不会变成 Conversation 历史。若下一 Run 未重新提供对应知识，Conversation 本身不会保存完整 Mapping/Skill 正文。另一方面，Conversation 中保留的用户任务及模型回答仍可能承载先前知识的摘要，故本方案只避免 Knowledge Block 正文累积，不构成清除历史知识或上下文压缩机制。

**本次停止于验证报告。** 未修改产品代码或既有知识，未提交产品变更，等待用户确认。
