# HVR-06 Thread 5272 `INVALID_QUERY` 根因分析

**日期：** 2026-12-03  
**范围：** 只读调查 Thread 5272 的 Retriever 查询失败，并与 CC-M4-06 Thread 5270 对照。未修改代码、Prompt、Tool Schema、数据或验收规则；未重跑完整 HVR-06。

## 结论摘要

Thread 5272 的失败 Tool Call 由 Provider 生成了一个结构错误的 Odoo Domain。其 `domain` 第二项是普通字符串 `"fields:["`，不是逻辑运算符，也不是 `[字段, 操作符, 值]` 项。参数经 JSON 解析及工具签名的 Pydantic 校验后仍保持原值；Retriever 本地结构校验在 ORM 查询之前拒绝了它。因此：

- **主因：Agent/Provider 生成了无效查询参数，之后没有自我纠正。**
- **没有证据支持参数转换层篡改了 Domain。**
- **对本次这个字符串项的拒绝是正确的，不是过度校验；ORM 没有执行该查询。**
- **另确认一项与本次故障无关的表达能力缺口：当前 Schema 和本地校验不接受 Odoo 原生支持的嵌套 `any` / `not any` Domain。**
- **没有发现工具错误导致 Agent 循环提前终止的机制。** 错误回执后线程继续向 Provider 发起下一轮请求；Agent 随后结束并向用户报告失败，没有再发起修正查询。

Thread 5270 与此有相似表象：Agent 把解释性文字放进 Domain。但该请求被 CC-M4-06 的合成数据隔离守卫挡在 Office 执行之前；它不是生产 Retriever 返回的 `INVALID_QUERY`，也没有进入 Retriever Domain 校验或 ORM。

## 证据与调用链

### Thread 5272 的 Provider 原始调用

只读检查开发库 `odoo18e_llm` 中 Thread 5272 的技术消息，找到失败调用：

- Provider assistant message：`mail.message` **567825**
- Tool result message：`mail.message` **567826**
- Tool call ID：`call_DCCaaXL5iYTiGKF13F2q9kYP`
- Tool：`odoo_record_retriever`，`operation="search"`
- 参数 SHA-256：`73cd9e565799610a3ad6a617438d3bd44bff717231d19ec14a5913aae3273024`
- 失败诊断 ID：`f2ff1d4b9cd84173a3acbb9e34026df9`

为避免在报告中重复大量业务 ID，原始 Domain 按结构摘要如下：

```json
{
  "model": "world.depot.inbound.order.product",
  "domain": [
    ["inbound_order_id", "in", "<225 个父订单 ID>"],
    "fields:["
  ],
  "limit": 1
}
```

调用未提供 `fields`，`offset` 也未提供。原始第二项类型为字符串，长度 8，内容即 `fields:[`。

完整处理路径：

1. Odoo LLM 非流式响应处理把 Provider 返回的 `tool_calls` 原样存入 assistant message 的 `body_json`：`odoo-llm/llm_assistant/models/llm_thread.py:487-505`。该调用可从 Thread 消息读取，故不是事后由日志文本推测。
2. 工具消息解析 JSON 参数并调用已选工具：`odoo-llm/llm_tool/models/mail_message.py:226-260`。M3 `domain` 参数签名为 `list[Any] | None`：`office_engine/office_engine_m3/models/llm_tool.py:402-413`。
3. 用当前方法签名构造的 Pydantic 模型校验参数后执行方法：`odoo-llm/llm_tool/models/llm_tool.py:133-147,196-206`。最小 Python 对照显示，JSON 解析和 `list[Any]` Pydantic 校验均保留 `"fields:["` 字符串，没有把它变成或插入 Domain 项。
4. `operation="search"` 分发至 `_retriever_search`：`office_engine/office_engine_m3/models/llm_tool.py:455-477`。它先解析模型、limit、fields，再调用 `_retriever_validate_domain`：同文件 `895-920`。
5. `_retriever_validate_domain` 接受逻辑 token 或三元组；字符串 `"fields:["` 不满足任一形式，在 `1151-1155` 抛出 `INVALID_QUERY`。这一检查发生在 `search_read/search`：`918-931` 之前。
6. 因此失败调用**没有进入 ORM 查询**。日志中有 Retriever Domain 错误，不代表 ORM 曾接受或执行过该 Domain。

日志 `debug_logs/odoo_181.log:158291` 记录相同错误码、诊断 ID 和失败时间；之前的 Provider HTTP 请求成功。UI 及运行记录见 [HVR06_Run_Report.md](../implementation/evidence/CC-M4-05/HVR06_current_enhanced_20261202/HVR06_Run_Report.md) 及同目录 `04_provider_failure_ui_snapshot.txt`。该 HVR 报告当时将更深根因记为 UNKNOWN；本 RCA 用持久化 Tool Call 参数补足了这项历史证据，不改写原始验收记录。

## 与 Thread 5270 的对照

CC-M4-06 Thread 5270 的原始记录是 `office_engine/docs/implementation/evidence/CC-M4-06/final_relation_rerun_20261202_v041_statusguard/RUN-02_trace.json`：

| 项目 | Thread 5272 / HVR-06 | Thread 5270 / CC-M4-06 |
|---|---|---|
| 错误发生位置 | Retriever 的本地 Domain 结构校验 | Office 调用前的合成数据隔离守卫 |
| 错误 Domain 项 | `"fields:["` | `"fields using selected root values only is not supported here"` |
| 是否进入 Retriever 校验 | 是；在进入 ORM 前拒绝 | 否；被测试守卫拦截 |
| 是否执行 ORM | 否 | 该 Office 请求未执行；不能据此推断其后续结果 |
| 运行计数 | 有失败 Retriever Tool Call | trace 记录 12 次 Retriever 调用、`office_call_count=0`、Hosted CI 0 次，并保存 `guard_blocked_call` |
| 同类性 | Provider 生成的自然语言内容污染了 Domain 数组 | 同一类参数规划错误，但执行边界和实际错误不同 |

5270 trace 的守卫理由为 `test oracle blocked access outside this run's synthetic records`。所以它不是一次生产 Retriever 返回的 `INVALID_QUERY`。两个 Thread 显示相似的 Agent 参数生成问题，但不能把 5270 的拦截归因于 M3 Domain 校验，也不能说它证明了 ORM 查询错误。

## 本地校验是否过度限制

### 对 Thread 5272 的拒绝：合理

Odoo 18 `odoo/osv/expression.py:205-225` 的 `normalize_domain` 把 Domain 项规范化；每个条件项需要是合法 tuple/list term，或由 `|`、`&`、`!` 组成的表达式。独立调用原生解析器也不会把任意自然语言字符串变成合法 term。因此 `"fields:["` 不是可由 ORM 接受的 Domain 条件，本地在执行前拒绝避免了含义不明的查询。

### 另有可复现的过度限制：嵌套 `any` / `not any`

Odoo 原生 `TERM_OPERATORS` 明确包含 `any`、`not any`：`odoo/osv/expression.py:139-141`；原生 `normalize_domain` 会递归规范化这两个操作符的子 Domain：同文件 `220-224`。独立最小复现：

```python
normalize_domain([['line_ids', 'any', [['product_id', '=', 42]]]])
# [('line_ids', 'any', [('product_id', '=', 42)])]
```

但 Retriever 当前 Schema 把三元组值限定为标量或标量数组：`office_engine/office_engine_m3/models/llm_tool.py:335-363`；运行时校验也拒绝非标量数组元素：同文件 `1162-1168`。这会拒绝合法表达的关系子 Domain，故确有超出 Odoo 原生语法的限制。是否某个具体 `any`/`not any` 查询对给定模型有效，仍由其关系字段和 ORM 语义决定；此次复现只确认语法与工具契约的表达能力差距。

此外 `_retriever_validate_field_path(..., require_searchable=True)` 要求 Domain 字段按 `store or search` 可搜索：同文件 `1175-1202`。这与已有设计意图一致，且不是 Thread 5272 的失败原因。225 项 `in` 数组没有触及 1000 项上限。

## 错误信息与 Agent 恢复

### 错误回执是否回到模型

上游执行器捕获工具异常并把 `status="error"` 与错误文本写入工具消息：`odoo-llm/llm_tool/models/mail_message.py:159-178`。M3 扩展保留 Retriever 错误、错误码及诊断 ID：`office_engine/office_engine_m3/models/mail_message.py:51-81`。成功 Retriever 的 UI 静默过滤只影响 Discuss 展示，不排除模型上下文：同文件 `22-49`；`get_llm_messages()` 选择当前 Thread 中 `llm_role` 非空且 `is_error=False` 的消息：`odoo-llm/llm_assistant/models/llm_thread.py:340-379`。OpenAI 消息适配器将工具错误序列化为 tool-role 消息内容 `{"error": "..."}`：`odoo-llm/llm_openai/models/mail_message.py:120-145`。

本次错误文本能明确表明 Domain 格式错误，但没有指出 `domain[1]`、实际类型或有效项格式；因此足以提示“查询 Domain 无效”，不够精确地指出应修哪一项。源代码表明错误回执进入上下文；本次未保存完整的出站 Provider HTTP 请求体，故不能声称对网络边界上的最终序列化内容做过独立抓包验证。

### 为什么没有修正查询

没有发现工具错误触发框架提前终止的证据：

- `_should_continue()` 对最后一条 `llm_role="tool"` 消息返回 True：`odoo-llm/llm_assistant/models/llm_thread.py:409-423`。
- 主生成循环随后会再调用 `_generate_assistant_response()`：同文件 `259-284`。
- Thread 5272 失败回执之后，日志记录了下一次 Provider HTTP 请求成功；Agent 最终发出失败说明，但没有发出第二个修正 Retriever Tool Call。

因此，本次是**Agent 没有选择纠正查询或改用 Office Collector 继续完成任务**，不是执行框架因工具错误自动停环。现有证据无法判断模型内部为何选择停止，也不能把单次表现归因于固定 Prompt 缺陷。该调用的 `limit=1`、缺少 `fields` 表明它本身不是完整结果集交付调用；但它可能是探索性样本查询，不能仅据此断言 Agent 原本打算把一条记录作为最终结果。

## 根因分类

| 类别 | 判断 | 证据边界 |
|---|---|---|
| Agent 规划/工具参数错误 | **已确认** | Provider 原始 Tool Call 含非法 Domain 字符串；失败后没有纠正 Tool Call。 |
| 本地参数转换缺陷 | **未发现** | JSON 与 `list[Any]` Pydantic 最小复现均保留原字符串；无转换改写证据。 |
| 本地 Domain 过度校验 | **部分确认，非本次直接原因** | `any`/`not any` 的合法嵌套子 Domain 被 Schema 和运行时标量数组检查拒绝；本次字符串项仍属非法。 |
| 工具错误导致执行循环提前结束 | **未发现** | `_should_continue` 对 Tool 消息继续；错误后有下一次 Provider 请求。 |
| Agent 失败恢复不足 | **本次行为已确认** | 模型收到/可获得错误回执后未再调用工具，转而报告失败；这是单次观察，不足以断言所有错误场景都不能恢复。 |

## 最小整改建议

1. **保留本次的结构拒绝，不绕过校验。** 不应把任意字符串当 Domain term 传给 ORM；不新增拒绝机制或业务门禁。
2. **修正 Domain 契约与原生 ORM 的表达差距。** 若要让 Retriever 支持 Odoo 原生合法查询，应使公开 Schema 和运行时校验可表达并正确检查 `any`/`not any` 子 Domain，而不是宣称当前 Schema 覆盖全部原生 Domain。实施范围应只限于通用 Domain 结构兼容，不引入业务模型特例。
3. **改善现有错误的可操作性，但不加新错误码或重试框架。** 同一 `INVALID_QUERY` 可指出出错条目索引及预期结构，例如 `domain[1] must be a logic token or [field, operator, value]; got string`，避免回显大数组或敏感值。
4. **不把本次现象转成新增 Prompt 规则。** 现有执行循环已经把失败交回 Provider；本次缺的是模型自我修正行为。若后续需要验证恢复能力，应使用有界的真实 Provider 组件测试观察“收到现有错误→修正参数→继续”，不要据此增加本地自动重试或提前阻断。

本报告只提出建议，不实施代码修改，不新增 CC，不执行完整 HVR-06。

## 证据索引

- HVR-06 原始验收记录：`office_engine/docs/implementation/evidence/CC-M4-05/HVR06_current_enhanced_20261202/HVR06_Run_Report.md`
- HVR-06 UI 失败快照：同目录 `04_provider_failure_ui_snapshot.txt`
- 5272 Provider Tool Call / 回执：开发库 `odoo18e_llm` 中 `mail.message` 567825 / 567826；只读调查，参数摘要及 SHA 见本文。
- Odoo 运行日志：`debug_logs/odoo_181.log:158291`，可按诊断 ID `f2ff1d4b9cd84173a3acbb9e34026df9` 定位。
- CC-M4-06 Thread 5270 对照：`office_engine/docs/implementation/evidence/CC-M4-06/final_relation_rerun_20261202_v041_statusguard/RUN-02_trace.json`。
- Odoo 18 原生 Domain 实现：`odoo/osv/expression.py:139-141,205-225`。
