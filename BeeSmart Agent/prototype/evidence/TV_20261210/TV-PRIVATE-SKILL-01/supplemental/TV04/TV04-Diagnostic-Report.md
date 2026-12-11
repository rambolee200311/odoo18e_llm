# TV04 第 6 次 Responses 无终态诊断报告

日期：2026-12-10  
范围：只诊断既有 TV04 Run，不重提任务、不调用模型、不改代码、Prompt、Skill、Mapping、Retriever 或执行机制。原始 Run 记录保持不变。

## 诊断结论

### 已确认：用户消息未持久化是事务提交边界的结果

TV04 的控制器在流式请求的独立 Odoo cursor 内创建用户消息和附件，并先发送 `accepted` SSE 事件；只有 Runtime 返回最终结果、助手消息及输出附件创建完成后，才在 `controllers/main.py` 的 `cr.commit()` 处提交。该请求没有到达最终 `complete`/助手消息阶段。随后请求流结束时，尚未提交的事务被关闭/回滚，因此数据库中不存在 Message 835，Thread 30676 仍存在但消息数为 0。这与当前数据库检查结果一致。

源码位置：

- `wd_agent/controllers/main.py:120-147`：创建用户消息/附件并在提交前发送 `accepted`。
- `wd_agent/controllers/main.py:172-213`：只有最终结果和助手附件创建后才执行 `cr.commit()`。
- `wd_agent/controllers/main.py:214-217`：普通异常路径执行 `cr.rollback()`。

这解释了消息为何丢失，但不单独解释 HTTP 流为何中断。

### 观测事实

- Run `988b1a672dfb4827977827387fb11ad4`，Thread `30676`，Message ID `835`。
- 09:09:58.052 UTC：记录 `task_started`。
- Responses 1–5 完成；第 6 次请求于 09:11:05.980 UTC 记录 `responses_request_started`。此后没有该请求的 `responses_request_completed` 或 `responses_request_failed`，也没有 `task_completed` 或 `task_terminated`。
- 同一时间窗口出现 HTTPX `POST ... 200 OK` 日志，但该日志不带 Run ID / request sequence，不能严格归属第 6 次请求；即便属于该请求，也只证明 HTTP 响应已建立，不证明 Responses 流完成。
- 浏览器界面后来显示原任务文本恢复在 Composer 中、消息列表为空。前端 `sendMessage()` 只在 `fetch`、读 SSE 流或解析事件抛出异常时走 catch 分支并恢复原文本。该现象证明前端观察到异常，但不能区分网络断开、读流异常或事件解析异常。
- Odoo 容器 `restart_count=0`，但此值不能排除容器内 Odoo 进程自我 re-exec。
- 当前 Odoo 模块为 `wd_agent 18.0.1.0.26`；只读数据库检查确认 `Message 835` 不存在、`Thread 30676` 存在且消息数为 0。
- 当前诊断时 `pg_stat_activity` 未发现持续超过 60 秒的事务；这是当前状态，不能还原请求中断瞬间。
- TV04 完成的前 5 次 Responses 共 64.689 秒。请求 6 开始时距 `task_started` 约 67.928 秒。

### 最可能但未证实的触发原因：Odoo HTTP 请求实时时限小于模型客户端超时

读取本地测试实例有效配置得到：`workers=0`、`evented=False`、`limit_time_real=120`；因此 Odoo 选择 `ThreadedServer`。Odoo 18 源码显示：

1. `ThreadedWSGIServerReloadable.process_request()` 给 HTTP 线程设置 `type='http'` 和启动时间（`odoo/service/server.py:245-257`）。
2. `ThreadedServer.process_limit()` 按 `limit_time_real` 监测 HTTP 线程；超限后将其标记为超时线程（`odoo/service/server.py:446-477`）。
3. 超限线程可能触发 ThreadedServer reload；停止时被标记超限的线程不会加入正常等待列表，随后 Odoo 通过 `os.execve()` 在同一容器内重新执行进程（`odoo/service/server.py:592-610, 614-665, 672-673, 1316-1327`）。这种进程级重启可能中断请求线程，使 Python generator 的正常异常收尾和 Runtime 终态日志来不及执行。

Runtime 的 OpenAI client 配置为 `timeout=180, max_retries=0`。第 6 次请求在整次 HTTP 请求已运行约 68 秒后开始；若它继续超过约 52 秒，Odoo 的 120 秒请求实时时限可能先于 180 秒 SDK 超时触发。Hosted Code Interpreter 任务可能拉长该轮，但第 6 次请求没有完成日志，不能证明它具体在运行 Code Interpreter。

Docker 日志在 09:12:20.487 UTC 出现 `queue_job.post_load` 初始化日志，随后于 09:12:21 出现 Registry 加载时的四条模型 DeprecationWarning。这距 Run 开始约 142 秒，与 Odoo 重新初始化的时间相近；但没有找到明确的 `virtual real time limit reached`、`Dumping stacktrace`、`Initiating server reload` 或对应的超时错误行。因此这些日志仅是时间相关迹象，不能作为 Odoo 实时时限已触发的直接证明。

## 其他可能性与证据边界

- **浏览器 / HTTP SSE 连接中断：** 与前端 catch 恢复输入相符；但没有保存 TV04 浏览器 Network/Console 的具体异常，无法确定发起方和错误类型。
- **Responses 上游或 Hosted Code Interpreter 长时间无终态：** 第 6 次只有请求开始记录，原始 Trace 没有响应 ID、输出、Usage 或工具结果，无法证明上游完成或报错。
- **正常 Python 异常或 GeneratorExit：** 当前源代码中的 `_stream_response()` 和 `run_turn()` 对 `BaseException` 有失败/终止日志；本次没有这些事件，所以普通、可记录的异常收尾不符合观测。进程级硬中断、事件日志缺失或实际执行代码与当前源文件不一致仍不能排除。当前 Runtime Trace 没有记录源代码提交哈希，故无法做不可变的逐 Run 代码绑定。
- **用户权限 / Function 参数错误：** 前 13 次 Function Calling 均完成，没有失败工具事件；没有证据表明这导致第 6 次 Responses 无终态。

## 最终判断

- **用户消息未持久化的直接机制：已确认。** 消息在一个延迟提交的流式事务中创建，Run 未到最终 commit，事务随后回滚/关闭。
- **第 6 次请求为何没有终态：未能唯一确认。** 最符合时间和源码机制的假设是 Odoo `limit_time_real=120` 先于 OpenAI `timeout=180` 结束或 reload 流式 HTTP 请求；但日志缺少直接 timeout/reload 事件，因此目前只能列为高相关候选，不能写成已证实根因。
- 没有重新提交任务；没有修改任何产品代码、Prompt、Skill、Mapping、Retriever、Runtime 或配置。

## 证据文件

- [TV04 原始 Runtime Trace](runtime-raw.log)
- [TV04 UI 输入恢复截图](ui-restored-input-no-result.png)
- 既有汇总：[TV-PRIVATE-SKILL-01 补充验证报告](../../Supplemental-Report.md)

## 待用户确认

请先确认是否接受“消息丢失由未提交事务回滚造成；请求无终态的最可能候选为 Odoo 120 秒 HTTP 实时时限，但根因仍未被日志直接证实”的诊断。确认前不进行配置或代码调整，不重新执行 TV04。
