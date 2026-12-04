# CC-M4-05 Odoo AI Service 连接故障分析报告

**日期：** 2026-11-23  
**范围：** 诊断 `Lost connection to AI service`，修复路由方法不匹配，并验证 Provider、自动化回归及真实 UI。  
**状态：** 根因已确认并修复；修复后的 UI 复验因 Odoo 重启后浏览器会话失效，等待用户重新登录。

## 结论

故障不是 GPT Provider 的基础连接问题。GPT-5.6 Luna 的非流式和流式请求均通过 Odoo 已配置的 Provider 客户端成功返回 `READY`。

真实 UI 的连接错误由下游 M3 Controller 将 `/llm/thread/generate` 限制为 `POST` 引起；上游 Discuss 使用 `EventSource` 发 `GET`。修复后 Odoo 路由允许 GET，新增路由回归与既有 SSE 缓冲回归均通过。由于重启使浏览器会话返回登录页，尚未取得修复后的真实 UI 回复，因此本报告不将 UI 复验或 CC-M4-05 HVR 记为通过。

## 复现步骤与实际结果

1. 使用当前已登录的 Odoo UI，打开 Thread 2495。页面显示 Provider `OpenAI GPT-5.6 Luna`、模型 `gpt-5.6-luna` 和 2 个已选工具。
2. 提交 `Connectivity check: reply with exactly READY. Do not use tools.`。
3. 页面显示 `Lost connection to AI service. Please try sending your message again.`；关闭提示后对话仍为空。该消息没有可见的 Provider 回复或工具结果。
4. 此次提交发生在修复前。既有 HVR 记录还记载了未选工具的 READY 控制提交也显示相同错误，见 `browser_hvr01_ai_service_error_20261123.txt`。

## 检查与证据

| 检查 | 实际结果 |
|---|---|
| 非流式 Provider 请求 | 在 `odoo18e_llm` 中以 `provider.openai_chat(stream=False, tools=None, reasoning_effort="none")` 调用配置的模型；Provider `OpenAI GPT-5.6 Luna` 返回 `READY`，约 3.165 秒，usage 为 28 prompt / 4 completion / 32 total tokens。API Key 仅检查已配置状态，未输出凭据。 |
| 流式 Provider 请求 | 同一配置以 `stream=True, tools=None` 调用；Odoo Provider 适配器返回一个标准化 `{"content":"READY"}` 事件，正常结束，约 2.556 秒，无错误。 |
| 流式适配器契约 | `llm_openai` 的 `_openai_process_streaming_response()` 产出标准化字典事件，而非 SDK 原始 chunk。首次诊断脚本按原始 SDK chunk 读取而未提取到文本；按实际适配器契约重测后得到 `READY`。首次解析结果不是 Provider 失败证据。 |
| UI 前端调用 | `odoo-llm/llm_thread/static/src/services/llm_store_service.js:96-103` 使用 `new EventSource(url)` 连接 `/llm/thread/generate`；浏览器 EventSource 使用 GET。`onerror` 在 `:112-122` 显示本次 UI 错误。 |
| 原生 Controller | `odoo-llm/llm_thread/controllers/main.py:113-142` 定义原生 SSE 路由，没有显式收窄 HTTP methods，并返回 `text/event-stream`。 |
| 修复前 Odoo 活动路由 | Odoo `ir.http.routing_map()` 实际返回该路由 `methods=[OPTIONS, POST]`，Endpoint 是 `OfficeM4LLMThreadController.llm_thread_generate`；没有 GET。路由层不接受 EventSource 的方法，因此不会进入 Thread Agent 或 Provider 调用。具体 HTTP 状态码未在本次捕获，记为 UNKNOWN。 |
| Odoo 日志 | 现有日志级别是 `error`，未提供修复前 UI GET 的请求记录。可见的 OpenAI `200 OK` 来自 Provider 直连诊断，不能冒充 UI 请求证据。 |

## Agent / SSE 调用链

```text
Discuss sendLLMMessage
  → EventSource(GET /llm/thread/generate)
  → Odoo 路由匹配
  → Controller._llm_thread_generate
  → llm.thread.generate / generate_messages
  → llm.model.chat(stream=...)
  → llm.provider.openai_chat
  → OpenAI Chat Completions
  → Provider 标准化事件
  → Controller 编码 SSE
  → EventSource.onmessage / Discuss 展示
```

修复前链路在路由匹配处中止：M3 仅允许 POST，浏览器发送 GET。因而本次失败没有触达 Agent 提示、Tool Schema、业务工具或 Provider 参数。Provider 直连成功只证明基础 API 与当前模型可用；流式直连成功进一步证明该 Odoo Provider 适配器的无工具流式路径可用，不能替代真实 UI 验收。

## 对三项架构问题的回答

1. **M3 覆盖路由的原因：** `office_engine/office_engine_m3/controllers/llm_thread.py` 的覆盖用于只对指定非流式 Office 请求延迟 SSE 字节，直到上游生成器耗尽、其 Odoo Cursor 事务结束后再释放事件。原生入口没有这层响应缓冲；M3 代码注释明确说明这是为了避免客户端先看到尚未提交的 `mail.message`。
2. **覆盖是否必要：** 若保留该事务可见性保证，需要在现有 Controller 扩展点包装原 Response。可以通过继承并覆盖方法实现，不必改变路由契约。本次修复移除了子类显式的 `methods=["POST"]`，让 Odoo 按父路由的默认方法注册；不需要修改上游 `odoo-llm` 的路由或公开接口。
3. **POST 限制来源与意图：** `git blame` 将该行定位到提交 `2719bceb67a6b119492239321fa81b2f7538b181`（2026-11-21，`feat(office-engine): close CC-M4-03 message recovery`），Git 作者账号为 `rambolee200311`。该提交加入了 Controller 覆盖；提交说明和代码注释解释的是事务后发送 SSE，没有说明需要 POST。结合 EventSource GET 契约及修复后 GET 路由回归，该 POST-only 限制属于开发时误收窄路由的实现缺陷；无法仅凭 Git 元数据判断具体操作者身份。

## 修复内容

- 在 `office_engine/office_engine_m3/controllers/llm_thread.py` 删除显式 `methods=["POST"]`，保留原生路由方法；更新中文 Docstring 说明 EventSource GET 兼容要求及缓冲目的。
- 在 `office_engine/office_engine_m3/tests/test_silent_retrieval.py` 增加 `test_thread_generate_route_preserves_native_eventsource_get`，使用活动 Odoo 路由表验证 GET 可匹配。
- 将 `office_engine/office_engine_m3/__manifest__.py` 版本从 `18.0.7.0.8` 提升到 `18.0.7.0.9`。
- 未修改冻结 CC、上游 `odoo-llm`、Provider 配置、Tool Schema 或业务数据；未提交 Git。

## 修复后的验证

- `py_compile`：Controller、测试和 Manifest 均通过。
- `git diff --check`：通过。
- 定向 Odoo 自动化：新增 GET 路由测试及现有 SSE 事务缓冲测试共 **2/2 PASS**；日志 `/tmp/m4_ai_route_regression_2.log` 汇总为 `0 failed, 0 error(s) of 2 tests`。
- 测试初始化日志另有既存的 `column.filter.field.info has no table` Registry 错误和自定义字段警告；相同 Registry 错误在本次修改前的 `debug_logs/odoo_181.log` 中已出现。定向测试本身通过；本次没有将整个开发库日志宣称为无错误。
- 重启后 Odoo 活动路由通过 `ir.http.routing_map().bind("localhost").match(..., method="GET")` 核验为可匹配，POST 也可匹配；`office_engine_m3` 为 installed，`latest_version=18.0.7.0.9`。8091 当前由新 Odoo 进程 PID 44995 监听。
- **修复后真实 UI 复验：BLOCKED。** 重启后重新加载原 Odoo 标签页跳转到 `/web/login`。没有代填/重置密码，没有使用“Log in as superuser”绕过认证。需要用户在当前内置浏览器完成登录后，才能复验 UI READY 消息并继续 HVR-01～03。

## 未解决事项

1. 等待用户重新登录 Odoo 8091；随后通过真实 UI 再发 READY，确认消息可见且 Thread 不再报连接错误。
2. READY UI 复验通过后，继续 CC-M4-05 的 HVR-01～03；本报告不把 Provider 直连或路由自动化测试当作 HVR。
3. 修复前 EventSource GET 的具体 HTTP 响应码未捕获；根因由实际路由方法表与前端 EventSource 方法不匹配直接证明，响应码仍为 UNKNOWN。
