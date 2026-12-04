# Silent Retrieval 技术验证报告

**项目：** `odoo18e_llm`  
**日期：** 2026-11-13  
**类型：** Technical Verification（隔离实验；未实施正式功能）

## 结论

**NOT VERIFIED（完整 Silent Retrieval 目标）**

下游继承方案已在项目代码中的 Office GPT-5 非流式工具路径完成 ORM 级验证：两次 `odoo_record_retriever` 调用的助手工具请求消息和工具结果消息不出现在 SSE 消息事件及 Discuss 历史查询中；两次真实 ORM Retriever 执行、工具成功事件、持久化工具结果、后续 LLM 上下文、最终回答、错误和澄清均保留。Candidate、Accept、Reject、Finalize 和确认门禁的四个既有测试也通过。本轮未读取服务运行时配置或业务库，不能证明当前运行实例确实选择了该分支。

不能把整体目标标为 `VERIFIED`，因为两条可见性边界尚未闭合：

1. 测试中的流式非 Office 路径只调用一次 Provider，Assistant 的 Retriever tool-call 消息已持久化，但未继续分发工具。源代码显示 [M2 的非活动、非 GPT-5 分支](/Users/lijianqiang/Documents/odoo18e_llm/office_engine/office_engine_m2/models/llm_thread.py:541) 执行 `yield from super()` 后直接 `return`，没有把上游生成器的返回消息传回工具循环。项目中的 GPT-5 Office 工具路由被强制使用非流式，因此本次通过的范围与该分支一致；其他流式模型路径未通过验证。
2. 临时实验在 `message_post()` 之后才标记隐藏。Odoo 的 `mail.thread.message_post()` 会在返回前调用 `_notify_thread()`；若用户显式订阅 LLM Assistant/Tool subtype，标准 Bus 通知可能早于 SSE 过滤到达。默认 LLM subtype 不是自动订阅项，但显式订阅的 fan-out 未验证。最终实现必须在消息发出通知前分类/抑制该路径。

因此，**“下游可扩展并能满足项目中的 GPT-5 非流式 Office 工具路径”已验证；“所有模型/订阅方式下均无冗余可见消息”未验证。**

## 1. 当前消息链路与冗余来源

| 环节 | 当前实现 | 用户可见结果 |
|---|---|---|
| 用户请求 | `llm.thread.generate()` 用 `message_post()` 持久化 `llm_role=user`，随后发 `message_create` | 请求气泡，应保留 |
| Agent 工具请求 | `llm_assistant.generate_messages()` 调 Provider；非流式处理器将 assistant 正文和 `body_json.tool_calls` 存成一条 `mail.message`，发 `message_create` | Discuss 模板渲染 “Tools Requested” 和工具名；若附带 “我来查一下” 也在这条气泡中 |
| Retriever 调用 | `mail.message.post_tool_call()` 为每次调用创建一条 `llm_role=tool` 的 `mail.message`，包含工具名、参数和 `requested` 状态 | 工具卡片显示工具名、ID、参数 |
| Retriever 执行 | `execute_tool_call()` 写 `executing/completed/error` 和结果；发 `tool_called/succeeded/failed`，并发 `message_update` | `tool_*` 事件前端当前只写 console；工具 `message_update` 更新可见工具卡片和结果 |
| 最终回答/澄清 | Provider 返回无 tool call 的 assistant 消息 | 普通回答或澄清气泡，应保留 |
| 失败 | Tool 执行失败时写 error 状态并发 `tool_failed`；Agent 错误/失败说明由 assistant error message 发布 | 必须保留可见失败及诊断信息 |

主要代码位置：

- Agent 循环、工具循环和继续条件：[llm_assistant `generate_messages()` / `_should_continue()`](/Users/lijianqiang/Documents/odoo18e_llm/odoo-llm/llm_assistant/models/llm_thread.py:225)
- 非流式 assistant tool-call 消息：[非流式处理器](/Users/lijianqiang/Documents/odoo18e_llm/odoo-llm/llm_assistant/models/llm_thread.py:487)
- 流式 assistant placeholder、chunk、tool_calls：[流式处理器](/Users/lijianqiang/Documents/odoo18e_llm/odoo-llm/llm_assistant/models/llm_thread.py:425)
- Tool `mail.message` 建立和执行状态/结果：[post_tool_call / execute_tool_call](/Users/lijianqiang/Documents/odoo18e_llm/odoo-llm/llm_tool/models/mail_message.py:27)、[状态与诊断事件](/Users/lijianqiang/Documents/odoo18e_llm/odoo-llm/llm_tool/models/mail_message.py:119)
- LLM 上下文：[get_llm_messages() 只排除 `is_error`](/Users/lijianqiang/Documents/odoo18e_llm/odoo-llm/llm_assistant/models/llm_thread.py:340)
- Discuss 历史查询入口：[LLM `mail.message._message_fetch()`](/Users/lijianqiang/Documents/odoo18e_llm/odoo-llm/llm_thread/models/mail_message.py:20) → [Odoo 基础 `_message_fetch()`](/Users/lijianqiang/Documents/odoo18e_llm/odoo/addons/mail/models/mail_message.py:1087)
- 前端接收 `message_create/update/chunk` 并将消息插入 Store；`tool_*` 为 no-op：[LLM Store SSE handler](/Users/lijianqiang/Documents/odoo18e_llm/odoo-llm/llm_thread/static/src/services/llm_store_service.js:145)
- Assistant 工具请求徽标和 Tool 结果卡片：[message_patch.xml](/Users/lijianqiang/Documents/odoo18e_llm/odoo-llm/llm_thread/static/src/patches/message_patch.xml:14)、[llm_tool_message.xml](/Users/lijianqiang/Documents/odoo18e_llm/odoo-llm/llm_thread/static/src/components/llm_tool_message/llm_tool_message.xml:3)
- SSE 控制器会消费 `llm.thread.generate()` 产生的事件：[controller](/Users/lijianqiang/Documents/odoo18e_llm/odoo-llm/llm_thread/controllers/main.py:47)

这里的 Tool call / result **不是独立的审计模型**，而是具有 `llm_role=assistant/tool`、`body_json` 的 `mail.message`。`tool_called/succeeded/failed` 则是独立的流事件；当前前端不将其渲染成聊天气泡。Odoo 服务日志和持久化 `body_json` 结果是额外诊断证据，不应删除。

## 2. 下游继承隔离实验

### 方法

在 `/private/tmp/tv_silent_retrieval` 建立临时 addon，依赖 `office_engine_m2`，未修改或安装到正式工作库。临时扩展仅做：

1. 给 `mail.message` 增加隐藏标志；
2. 在 LLM thread 的 `_message_fetch()` 域中过滤标记消息，以验证历史加载可以只影响 Discuss 而保留数据库记录；
3. 包装 `_handle_non_streaming_response()` 和 `_execute_tool_call()`，屏蔽纯 Retriever 的 Store 事件；
4. 不屏蔽 `tool_called/succeeded/failed`；检测 Tool error 后解除隐藏并保留错误更新。

测试使用随机命名的测试联系人和本地 `res.partner` ORM 检索；Provider 由 Mock 返回预定 tool calls，未发真实 Provider 请求。目标库为专用临时库 `tv_silent_retrieval_20261113_a79c3e`，不是 `odoo18e_llm`。测试通过 Odoo test runner 执行，未访问生产库、未用 SQL/RPC 查询数据、未使用 Docker，也未提交 Git。

### 实际结果

| 验证点 | 结果与证据 |
|---|---|
| 一轮包含两次 Retriever 调用 | **PASS**。真实 Odoo ORM 执行两次 `res.partner` 检索；SSE `message_create` 只包含 user 和最终 assistant，不含 assistant tool-call 气泡或两张 tool-result 气泡。 |
| 结果/审计记录未删除 | **PASS**。三个静默消息仍在 `mail.message`：1 条 assistant tool-call、2 条 Retriever tool messages；两条 Tool 状态为 `completed` 且保留结果。 |
| LLM 上下文不受 UI 隐藏影响 | **PASS**。上述三个 message ID 仍包含在 `thread.get_llm_messages()`；Discuss `_message_fetch()` 不返回它们。 |
| 诊断事件保留 | **PASS**。两次 `tool_called` 和两次 `tool_succeeded` 均存在；日志记录两次 Retriever 执行。 |
| 失败可见 | **PASS**。不存在的模型产生 `tool_failed`、可见 `status=error` Tool message 和最终 assistant 失败说明；错误 Tool message 未打静默标志。 |
| 必要澄清可见 | **PASS**。无 tool call 的澄清 assistant message 正常发出。 |
| Office 状态和确认门禁 | **PASS，4/4 个既有 ORM 测试**：initial Candidate→Accept、Reject 不推进 Current、风险确认前不调用 Adapter / 确认后才执行、Finalize 交付精确 accepted Current。 |
| 流式非 Office tool call | **FAIL / NOT VERIFIED**。试验产生并隐藏了 assistant tool-call `mail.message`，但 Provider 只被调用一次，未产生 `tool_called`；数据库留有 tool_calls assistant message。M2 的非活动、非 GPT-5 分支在 `yield from super()._generate_assistant_response()` 后直接 `return`，丢弃上游返回的 assistant message，故工具循环无法继续。 |
| Odoo 标准 Bus fan-out | **NOT VERIFIED**。上下文消息和 SSE 已验证；显式订阅 LLM subtype 的 `mail.message/inbox` Bus 通知路径未运行实验。 |

**非流式核心测试命令**（2 个选中用例，退出码 0，`0 failed, 0 error(s) of 2 tests`）：

```bash
venv/bin/python odoo-bin -c odoo.conf \
  -d tv_silent_retrieval_20261113_a79c3e \
  --addons-path=odoo/addons,addons,queue,odoo-llm,office_engine,/private/tmp \
  --test-enable \
  --test-tags '/tv_silent_retrieval:TestSilentRetrievalTV.test_multiple_retriever_calls_are_silent_but_stay_in_context_and_audit,/tv_silent_retrieval:TestSilentRetrievalTV.test_retriever_errors_clarifications_and_office_lifecycle_messages_remain_visible' \
  --stop-after-init --http-port=0 --gevent-port=0 \
  -u tv_silent_retrieval --log-level=test
```

**Office 回归命令**（4 个选中用例，退出码 0，`0 failed, 0 error(s) of 4 tests`）：

```bash
venv/bin/python odoo-bin -c odoo.conf \
  -d tv_silent_retrieval_20261113_a79c3e \
  --addons-path=odoo/addons,addons,queue,odoo-llm,office_engine,/private/tmp \
  --test-enable \
  --test-tags '/office_engine_m2:TestEditOrchestration.test_initial_upload_single_edit_creates_candidate_then_accepts_v1,/office_engine_m2:TestEditOrchestration.test_reject_does_not_advance_current_or_last_valid,/office_engine_m2:TestEditOrchestration.test_confirmation_is_only_requested_when_agent_reports_a_business_risk,/office_engine_m2:TestEditOrchestration.test_finalize_delivers_exact_accepted_current' \
  --stop-after-init --http-port=0 --gevent-port=0 \
  -u office_engine_m2,tv_silent_retrieval --log-level=test
```

**流式诊断命令**以同一临时库、`gpt-4o-mini` synthetic model 和流式 chunk mock 运行。退出码为 1；日志证据显示仅一次 Provider 调用，数据库保留一条带 Retriever `tool_calls` 的 assistant 消息，没有 Retriever 执行记录。该结果与 M2 源码中的返回值丢失相符；不能算成 Silent Retrieval 流式通过。

首次探索测试有两个失败：一个断言误把 Odoo 的 HTML `Markup('<p>…</p>')` 当纯文本比较，改为包含文本断言后，核心两例通过；另一个是上述流式续接未通过，保留为未验证项，没有通过改期望值掩盖。核心通过摘要见 [Odoo 日志第 3660 行](/Users/lijianqiang/Documents/odoo18e_llm/debug_logs/odoo_181.log:3660)，Office 回归摘要见 [第 4041 行](/Users/lijianqiang/Documents/odoo18e_llm/debug_logs/odoo_181.log:4041)，流式诊断及其数据库消息证据见 [第 3534 行起](/Users/lijianqiang/Documents/odoo18e_llm/debug_logs/odoo_181.log:3534)。Odoo 使用该日志文件而非命令重定向文件输出运行日志；日志按数据库名和时间 `2026-11-13 01:30–01:36 UTC` 定位。

## 3. 可见性与安全边界

| 消息/事件 | Silent Retrieval 策略 |
|---|---|
| 成功的纯 Retriever assistant tool-call 占位消息 | 隐藏 Discuss/SSE；保留原始 `mail.message` 和 tool_calls 上下文 |
| 成功的 Retriever tool message / 结果 / status 更新 | 隐藏 Discuss/SSE；保留 `requested/executing/completed`、参数、结果和服务端日志 |
| Retriever 失败消息、`tool_failed`、assistant 错误说明 | 保留并显示；诊断不降级 |
| 普通最终 assistant 业务结果 | 保留并显示 |
| 必要澄清 assistant 消息 | 保留并显示 |
| Office / 其他 Tool 调用与结果、Candidate、Accept、Reject、Finalize、确认请求及用户确认 | 不做 Retriever 隐藏；保持现行事件和门禁 |
| 混合 tool_calls（Retriever 与其他工具在同一 assistant 消息） | 不隐藏整条 assistant 请求；只可单独隐藏 Retriever 结果消息 |

必须不改动 `get_llm_messages()` 的现有读取范围；如果仅靠删除/过滤原始记录或 LLM 上下文来“静默”，会破坏工具调用续接与审计。失败消息也不得沿用成功消息的隐藏标志。

**Bus 通知风险：** [LLM Assistant/Tool subtype 设为 `default=False`](/Users/lijianqiang/Documents/odoo18e_llm/odoo-llm/llm/data/mail_message_subtype.xml:3)，因此常规自动订阅不会接收这些 subtype；但标准 [`message_post()` 在返回前调用 `_notify_thread()`](/Users/lijianqiang/Documents/odoo18e_llm/odoo/addons/mail/models/mail_thread.py:2272)，并可通过 [_notify_thread_by_inbox() 发 Bus Store 通知](/Users/lijianqiang/Documents/odoo18e_llm/odoo/addons/mail/models/mail_thread.py:3240) 给显式订阅者。`llm.thread.message_post()` 还在 [`super().message_post()` 返回后才写 `body_json`](/Users/lijianqiang/Documents/odoo18e_llm/odoo-llm/llm_thread/models/llm_thread.py:258)。因此只在 SSE wrapper 或之后写隐藏标志，并不能普遍阻止已发送的 mail Bus 消息。应在下游 `message_post()` 根据 incoming `llm_role/body_json` 预置标志，并在通知收件人计算阶段对成功 Retriever 消息抑制 fan-out；错误与 final assistant 不匹配该规则。需为默认/显式订阅者分别增加 ORM 测试。

## 4. Office Engine 不受影响证据

临时扩展只对 `tool_name == odoo_record_retriever` 和全 Retriever tool-call 轮次过滤事件。Office M2 的工具许可检查、`office` 执行、Candidate 状态、用户 Accept/Reject、确认和 Finalize 代码未改变；现有四个 `TestEditOrchestration` 用例在安装扩展的临时数据库全部通过。它们是 Odoo ORM/service 级测试，不是浏览器 E2E，也不代表真实 Provider 调用。

Office 工具路由与 Candidate/Finalize 扩展位置：[Office 工具名集合含 Retriever](/Users/lijianqiang/Documents/odoo18e_llm/office_engine/office_engine_m2/models/llm_thread.py:17)、[M2 非流式 GPT-5 路由](/Users/lijianqiang/Documents/odoo18e_llm/office_engine/office_engine_m2/models/llm_thread.py:536)、[M2 tool 分发/许可检查](/Users/lijianqiang/Documents/odoo18e_llm/office_engine/office_engine_m2/models/llm_thread.py:663)；测试来源：[Candidate→Accept](/Users/lijianqiang/Documents/odoo18e_llm/office_engine/office_engine_m2/tests/test_edit_orchestration.py:233)、[Reject](/Users/lijianqiang/Documents/odoo18e_llm/office_engine/office_engine_m2/tests/test_edit_orchestration.py:327)、[确认门禁](/Users/lijianqiang/Documents/odoo18e_llm/office_engine/office_engine_m2/tests/test_edit_orchestration.py:360)、[Finalize](/Users/lijianqiang/Documents/odoo18e_llm/office_engine/office_engine_m2/tests/test_edit_orchestration.py:393)。

## 5. 最小正式改造方案与估时

建议在下游新增独立技术 addon（依赖 `office_engine_m2`），不修改 `odoo-llm`：

1. 给 `mail.message` 增加非删除型静默标志；在 `llm.thread.message_post()` 的 `super()` 前识别纯 Retriever assistant tool-call 及非错误 Retriever tool message，使后续通知处理可用该标志。
2. 扩展 Discuss `_message_fetch()`，只过滤静默记录；维持 `get_llm_messages()` 完整读回。
3. 当前 GPT-5 非流式工具调用中抑制静默消息的 `message_create/update` SSE 事件；继续发布 `tool_called/succeeded/failed` 内部事件；只隐藏全部为 Retriever 的 assistant tool-call 气泡。
4. 在标准 Odoo Bus 收件人路径中过滤成功 Retriever 消息的通知，并验证普通自动订阅和显式 subtype 订阅都不会收到隐藏消息。
5. 对失败、final、澄清、混合工具、Office 工具、Candidate/Accept/Reject/Finalize/确认门禁写完整的 ORM 回归；如需支持通用流式模型，先修复/验证 M2 `_generate_assistant_response()` 对上游返回值的透传，再增加 streaming SSE 测试。

**估时：** 当前 GPT-5 非流式路径、Bus 边界和回归测试约 **1–2 个 CC / 1–2 个开发日**。若承诺支持通用流式模型，另需解决 M2 返回值问题并覆盖流式事件缓冲/用户体验，预留 **1–2 个开发日**。这只是验证建议，不是实施授权。

## 6. 停止范围与待评审项

- 本轮仅做了临时 addon 和隔离 Odoo 测试，没有改动正式模块或上游文件，没有访问 `odoo18e_llm` 业务库、真实 Provider 或浏览器，没有 Docker，也没有 Git commit。
- 测试结束后的 Odoo CLI 清理调用返回 `Database tv_silent_retrieval_20261113_a79c3e does not exist.`；因此只报告清理时该数据库不存在，不推断具体由哪个步骤回收。`/private/tmp/tv_silent_retrieval` 临时 addon 已删除。
- 项目代码中的 Office GPT-5 非流式关键链路通过；流式非 Office 执行因 M2 generator 返回值未透传而未通过；Bus 显式订阅路径及实际运行实例的模型路由未验证。
- **TV 到此停止，等待评审；未进入编码。**
