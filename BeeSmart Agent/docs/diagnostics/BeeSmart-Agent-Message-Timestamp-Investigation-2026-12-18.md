# BeeSmart Agent Thread、Message、Run 时间戳专项调查

调查日期：2026-12-18（Asia/Shanghai）  
调查范围：`wd.agent.thread`、`wd.agent.message`、Run/Usage Runtime 持久化、SSE 流式事务、前端显示及时区换算。  
方式：源码阅读、Ubuntu `3.79.7.8` 只读 SQL/日志核对、当前浏览器页只读检查。未修改源码及业务数据。

## 结论

已确认两项互相关联的时间呈现问题：

1. **Assistant 回复显示成用户发送时间。** 用户与助手消息在同一 PostgreSQL/Odoo 事务中创建。Odoo 标准 `create_date` 和 `write_date` 使用当前游标的事务时间 `cr.now()`；事务期间重复读取该值会得到同一个时间。当前 SSE Controller 在 Runtime 完成后才创建助手消息，并在同一事务中最后提交，所以两条消息的 `create_date` 相同，即使 Run 已执行数十秒或更久。
2. **用户消息不会在执行期间显示。** 服务端先创建用户消息、发出 `accepted`，再运行 Agent，但消息未提交。前端既不处理 `accepted` 事件，也不乐观插入用户消息；它等待读完 SSE 后才重新查询 Thread/Message。因此用户看到消息时，Run 已结束。时间戳值虽靠近请求进入服务端的时刻，出现时机却在任务完成后，容易被理解成时间记错。

实际样本显示，用户消息 `create_date` 与 Runtime `task_started` 日志相差约 **5–71 毫秒**，说明它可作为服务端接受请求的近似时间；助手消息却复用同一个时间，早于实际完成 **21.6–107.4 秒**。当前证据未显示 UTC 与 `Asia/Shanghai` 换算错误。UI 隐藏秒数，显示精度为分钟。

精确的浏览器点击/发送时刻没有被提交，也没有单独持久化。因此现有字段只能表示服务端处理请求的时间，不能证明与用户设备的点击时刻毫秒级一致。

## 环境与证据边界

- Ubuntu 主机：`3.79.7.8`，Ubuntu 24.04.5 LTS，PostgreSQL 16，数据库时区 `Etc/UTC`。
- `odoo18e_llm` 的安装模块版本为 `wd_agent 18.0.1.0.34`，Odoo 配置数据库为该库，服务监听本机 `8091`；服务器代码位于 `/home/ubuntu/beesmart-cc03/addons/wd_agent`，日志位于 `/home/ubuntu/beesmart-cc03/odoo.log`。
- `wd_agent_usage_run` 表及 `wd.agent.usage.run` 模型在该 `.34` 数据库中不存在；实际旧版 Run 信息由结构化服务端日志和助手消息 `usage_json` 保留。
- 该主机另一 Odoo 实例 `8069` 使用 `ginlong`，此库没有安装 `wd_agent`。本机当前打开的浏览器标签是 Odoo 业务列表，不是 `odoo18e_llm` 的 Agent 对话页。因此没有把它当作目标对话的可视化证据。
- 当前工作区源码为 `wd_agent 18.0.1.0.50`。其消息持久化及前端时间渲染调用链与上述缺陷一致，但新增的 Usage Run 模型不能说成已在 `.34` 实例中运行。
- SQL 只读取角色、ID、Thread、时间、时区及运行耗时；没有读取消息正文、凭据或模型输入输出。

## 实际时间交叉验证

以下数据来自 `odoo18e_llm` 中 Thread `23401`，并按消息 ID 关联同一 `/wd_agent/send` 请求的服务端 `task_started`、`task_completed` 事件。所有数据库和日志时间均为 UTC；用户配置时区是 `Asia/Shanghai`。同一对用户/助手消息的 `create_date` 在数据库中精确到微秒完全相同。

| 消息 ID（用户/助手） | 数据库 `create_date`（UTC，二者相同） | `task_started`（UTC） | `task_completed`（UTC） | Runtime 耗时 / Controller 总耗时 |
|---|---|---|---|---|
| 276 / 277 | 12:09:46.334628 | 12:09:46.406 | 12:11:33.852 | 107.447 秒 / 108.236 秒 |
| 278 / 279 | 12:12:45.967851 | 12:12:46.031 | 12:13:22.049 | 36.018 秒 / 36.412 秒 |
| 280 / 281 | 12:14:24.216346 | 12:14:24.224 | 12:14:45.843 | 21.619 秒 / 21.961 秒 |
| 282 / 283 | 12:15:08.484080 | 12:15:08.490 | 12:15:37.106 | 28.616 秒 / 29.031 秒 |
| 284 / 285 | 12:15:53.822694 | 12:15:53.828 | 12:17:15.760 | 81.932 秒 / 82.222 秒 |

例如，消息 284 的用户记录在 `12:15:53.822694Z` 创建，日志在 `12:15:53.828Z` 开始 Run，`12:17:15.760Z` 才完成；助手记录仍显示 `12:15:53.822694Z`。Controller `request_elapsed_seconds` 与 Runtime 单调时钟耗时存在约 0.29–0.79 秒差值，来自 Runtime 外的请求处理工作，不代表 Run 绝对起止时间错误。

前端按 `Asia/Shanghai` 换算时，样本预期显示为 `20:09`、`20:12`、`20:14`、`20:15`、`20:15`；每对消息仍显示相同分钟。秒数被界面省略。由于未打开该库对应的 Agent 对话页，以上是按数据库时区与当前前端格式化代码推导的显示值，并非目标页截图/DOM 实测。

Thread `23401` 的 `create_date` 为 `11:30:16.688555Z`，`write_date` 为 `12:09:46.334628Z`。它反映标准 ORM 创建/最后写入时间；不能用它代表后续 Run 的结束时间。Message 模型没有自定义发送或回复时间字段，只有 Odoo 自动日志字段 `create_date`、`write_date`。

## 源码调用链与时间字段

### 接收、创建、提交

当前源码中，`/wd_agent/send` 的 `stream()` 开始后创建独立游标；校验 Thread 后创建用户消息及附件并发出 `accepted`，随后调用 `runtime.run_turn()`。成功路径在 Agent 返回、创建助手消息及附件之后才 `cr.commit()`。旧版 `.34` 服务端 Controller 也已只读确认相同顺序。

Odoo 核心在 ORM 创建记录时把 `create_date`、`write_date` 设为 `self.env.cr.now()`；该方法返回当前事务 `NOW() AT TIME ZONE 'UTC'` 并在游标中缓存。因此同一事务内先创建的用户消息和稍后创建的助手消息获得相同时间。实际表的 `create_date` 是无时区 timestamp，数据库列无默认值，由 ORM 写入。

前端发送链路清空输入后 `fetch('/wd_agent/send')` 并持续读取 SSE。`accepted` 当前不更新 Thread 消息区；SSE 结束后才调用 `_loadThreads()`、`selectThread()`。历史/刷新加载选择 `create_date`，没有选择 `write_date` 作为消息时间。模板对 user 和 assistant 均渲染同一 `message.create_date`。

### Thread、Message、Run 分工

- **Thread：** 无专用消息活动时间字段。标准 `create_date` / `write_date` 只表示 ORM 创建/写入；侧栏使用 `write_date` 排序，不是 Run 完成时间。
- **Message：** 当前没有 `sent_at`、`replied_at` 等自定义字段。UI 使用标准 `create_date` 显示两种角色。
- **Run（当前 `.50` 源码）：** `wd.agent.usage.run` 有 `started_at`、`ended_at`、`elapsed_ms`、`task_status`。Runtime 以 `time.monotonic()` 计算 `elapsed_ms`；Usage Ledger 用独立 Registry cursor 写入并逐次 commit，使 Run 状态可独立于消息事务保存。开始/结束绝对时间由 Odoo UTC Datetime 生成；`ended_at - started_at` 与单调时钟耗时只应近似一致，不能要求逐毫秒完全相等。关联 `thread_id`、`message_id` 是整数逻辑引用，不是外键。
- **实际 `.34` 样本：** 没有 Usage Run 表；`usage_json.runtime_elapsed_seconds`、`usage_json.request_elapsed_seconds` 及日志可记录时长，但不提供独立持久化的 Run 起止行。

## Streaming 异常、事务与记录丢失

下表区分源码可推出的行为与本次实际验证：

| 场景 | 当前源码路径 | 影响 | 实际验证 |
|---|---|---|---|
| 正常完成 / Incomplete | 用户与助手在长事务中创建；结束时一次 commit | 两条消息时间相同；消息在 SSE 结束前尚未对其他事务可见 | 正常完成已由以上 5 组实际数据确认；`.50` 的 Incomplete 分支未单独请求验证 |
| Runtime 普通异常 | 捕获异常后创建失败助手消息并 commit | 用户消息被保存；user/assistant 时间仍相同 | 未在本轮触发异常请求；由源码判断 |
| 后续预算校验阻断 | 当前 Controller 对 Runtime 中的 `BudgetSubmissionBlocked` 执行 `cr.rollback()` | 先前未提交的用户消息和附件一起回滚。Runtime 的第二次预算检查发生在 `start_run()` 之前，因此该分支不会创建 Usage Run | 未在本轮触发阻断；由源码判断。前置预算检查发生在创建消息之前，阻断时不会创建消息 |
| Controller 外层普通异常 | 外层 `except Exception` 调用 `cr.rollback()` | 未提交消息/附件可能丢失 | 未触发；由源码判断 |
| SSE 客户端断开/生成器关闭 | Runtime 捕获 `BaseException`、尽力把 Run 设为 `interrupted` 并重抛；Controller 的 `except Exception` 不捕获 `GeneratorExit`；游标上下文退出且未 commit | 主事务中的 user 消息和附件可能回滚；独立 Run 可能保留。进程被强制终止时 Runtime 无机会写终态，Run 可能停留在 `running` | 未人为断连/终止；由源码判断 |
| Provider 请求超时 | 当前 Run 的 Provider 异常路径标为失败并上抛；Controller 普通异常路径提交失败助手消息 | 消息仍使用任务事务起点，不是超时/失败时刻 | 未在本轮注入超时；由源码判断 |

“消息创建”“事务提交”“前端出现”是三个不同时间点。成功运行时，消息行在任务前已在事务内创建，但到任务末尾才提交；若 UI 只在 SSE 完成后重新读取，用户不会在流式执行中看到自己的消息。浏览器网络失败时，当前 `sendMessage` catch 会恢复文本但不刷新 Thread；若服务端已提交而响应中断，刷新前端页面后才可能看到已保存记录。

## 前端时区与精度

当前 `.50` 源码的 `wd_agent_action.js` 将当前用户 `tz` 交给 `formatMessageTimestamp`；`messageDateTime()` 给 Odoo UTC naive 值追加 `Z`，明确作为 UTC；`chat_display_utils.js` 通过 Odoo `deserializeDateTime` 和 `formatDateTime` 按用户时区格式化，并设置 `showSeconds: false`。实际用户配置 `Asia/Shanghai`，数据库 UTC 到上海时区应加 8 小时，样本换算符合规则。

当前前端测试只断言目标时区格式化结果非空，没有锁定精确时刻、夏令时边界、UTC 转换结果或隐藏秒后的显示文本。当前浏览器标签不是 Agent 对话页，故 UI 像素/DOM 实测为 **未验证**。安装在验收主机的 `.34` 静态模板也没有 `<time>`/`create_date` 时间展示标记；当前源码 `.50` 模板才显示时间。实际用户看到的时间页面需要与运行中的版本、数据库对应后才能做最终可视验证。

## 根因与最小修复方向（本轮未实施）

根因是把**任务时间**当作**消息创建时间**：一次长事务包住整个流式任务，ORM 的标准日志时间在该事务中固定为事务时间；assistant 也在任务末尾沿用同一时间。前端刷新又被推迟至 SSE 读完。UTC 处理没有证据显示为主因；分钟精度会隐藏秒，但不能解释两条消息相同的时间戳。

如确认进入修复阶段，建议优先复用现有字段和事务机制，不加字段：

1. 用户消息及其附件创建后先提交，再发出 `accepted`。让前端处理该事件并立即呈现已确认的用户消息；网络中断时刷新也能读回持久化消息。
2. 在任务完成后创建助手消息前开始新的事务（Odoo `Cursor.commit()` 会重置当前游标缓存的事务时间），再提交助手消息。这样现有 `create_date` 可表示各自实际服务端记录时间。
3. 保留当前 Run 的独立持久化与单调时钟耗时；失败/取消/断连时明确区分“用户消息已保存”和“Run 最终状态未知/中断”，避免回滚用户已提交消息。
4. 补充一个精确断言时区与秒精度显示的前端测试，并用验收实例观察流式中的消息立即出现、助手时间位于完成附近、同版本刷新一致。是否采用及具体边界仍待用户确认后再实施。

## 关键源码位置

- [`controllers/main.py:161`](../../wd_agent/controllers/main.py:161)：创建用户 Message；[`controllers/main.py:188`](../../wd_agent/controllers/main.py:188)：发送 `accepted`；[`controllers/main.py:232`](../../wd_agent/controllers/main.py:232)：创建助手 Message；[`controllers/main.py:261`](../../wd_agent/controllers/main.py:261)：成功路径提交。
- [`agent_message.py:4`](../../wd_agent/models/agent_message.py:4)：Message 模型字段定义，无自定义消息时间。
- [`agent_thread.py:8`](../../wd_agent/models/agent_thread.py:8)：Thread 排序使用 `write_date`。
- [`agent_runtime.py:263`](../../wd_agent/models/agent_runtime.py:263)：Run 单调时钟起点；[`agent_runtime.py:634`](../../wd_agent/models/agent_runtime.py:634)：耗时测量；[`agent_runtime.py:730`](../../wd_agent/models/agent_runtime.py:730)：中断分支。
- [`usage_ledger.py:15`](../../wd_agent/models/usage_ledger.py:15)：Run 时间字段；[`usage_ledger.py:184`](../../wd_agent/models/usage_ledger.py:184)：独立游标；[`usage_ledger.py:402`](../../wd_agent/models/usage_ledger.py:402)：Run 结束时间和耗时写入。
- [`wd_agent_action.js:75`](../../wd_agent/static/src/js/wd_agent_action.js:75)：用户时区；[`wd_agent_action.js:168`](../../wd_agent/static/src/js/wd_agent_action.js:168)：读取 `create_date`；[`wd_agent_action.js:283`](../../wd_agent/static/src/js/wd_agent_action.js:283)：提交并等待 SSE；[`wd_agent_action.js:314`](../../wd_agent/static/src/js/wd_agent_action.js:314)：流后重新加载。
- [`chat_display_utils.js:16`](../../wd_agent/static/src/js/chat_display_utils.js:16)：前端格式化；[`wd_agent_action.xml:72`](../../wd_agent/static/src/xml/wd_agent_action.xml:72)：user/assistant 共用 `create_date`。
- [`models.py:5115`](../../../odoo/models.py:5115)：ORM 写 `create_date = cr.now()`；[`sql_db.py:511`](../../../odoo/sql_db.py:511)：`cr.now()` 为缓存的事务 UTC 时间；[`sql_db.py:477`](../../../odoo/sql_db.py:477)：提交时清空事务时间缓存。

本次只读调查结束。未修改业务代码、未对既有数据库或服务进行写操作，也未发送新的 Agent 请求。
