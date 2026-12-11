# PVT-02 Run 04 — Runtime / View Generator 源码诊断

审查日期：2026-12-09。范围仅限本 Run 的脱敏 Runtime Trace、实际运行环境源码和 Odoo 应用日志；没有修改代码或重跑 PVT。

## 一、源码对应关系

AWS `addons_path` 指向测试项目中的 `wd_agent`。已比较本地与 AWS 实际部署文件 SHA-256，文件内容完全一致：

| 文件 | SHA-256 |
|---|---|
| `wd_agent/models/agent_runtime.py` | `00a95ee66504f7b52ac16a71a2312d4b403a37fd3a41b7c090fd595d641d22fe` |
| `wd_agent/models/view_generator.py` | `d016db5eecd62966f956cd649c115bf6a5992d82679e021ca078be2c24045163` |

因此以下 Schema 与 Runtime 行为就是该次 Run 实际部署的源码行为。

## 二、`create_view` 的三个调用模式

| 模式 | 当前输入形态 | 必需参数（Runtime 分支） | 实际后端 | 引用含义 |
|---|---|---|---|---|
| 直接业务模型 View | 不带引用 | `name, view_type, model, domain, fields, order` | `wd.agent.view.generator.create_view()` | 直接对业务模型按当前用户权限建原生 List View / Action |
| 单个临时结果集 View | `result_ref`（单数） | `name, view_type, result_ref`；`fields`、`order_by` 可选 | `create_result_view()` | 指向 Local Data Workspace 的 Header + Typed Row；视图模型固定为 `wd.agent.result.row`，按 Header 限定结果集 |
| 多 Recordset 合并 View（旧模式） | `result_refs`（复数） | `name, view_type, model, domain, fields, order, result_refs` | 先在 Runtime 合并记录集，再调用 `create_view()` | 指向本轮 Python `local_results` 中的 Odoo Recordset；必须同模型、同用户，并非持久化 Typed Row 数据集 |

直接模型与多 Recordset 模式共用 View Generator；单个 Typed Result 模式则调用 `create_result_view`，但三者都由同一个 Function 名 `create_view` 暴露。实现分别见 [`agent_runtime.py`](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:1153>) 与 [`view_generator.py`](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/view_generator.py:26>)、[`view_generator.py`](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/view_generator.py:157>)。

## 三、为什么两次都漏传 `model`

1. 当前 Function Schema 在 `agent_runtime.py:501–513` 把三种模式的字段混在同一个 `properties` 中，只将 `name`、`view_type` 列入 `required`；`model/domain/fields/order/result_refs/result_ref/order_by` 全是可选项，`strict=false`。Schema 没有用互斥分支表达“选择 `result_refs` 时 `model` 也必需”。
2. Description 明确列了 Direct mode 的 `model/domain/fields/order`，也列了单个 `result_ref` mode；但对 legacy `result_refs` 只说“available”，没有说明它是内存 Recordset 合并路径及其必需参数。模型本轮传 `result_refs`，看起来把它当成已有结果引用就足以交付，未选到 Dispatcher 要求的 Recordset 分支契约。
3. Runtime 在 `_create_view_from_tool` 的 plural 分支要求 `model` 等六个公共字段（`agent_runtime.py:1184–1188`）。第 2 次 Responses 的 Call 4 确实提供了 `name/view_type/result_refs/domain/fields/order`，缺 `model`，触发该错误；Call 8 仍用 plural refs，仍缺 `model`，并且也没有 `domain`。
4. 首次异常在日志中保存了精确 ValidationError，但传回模型的 Function Output 经 `_tool_error` 映射为通用 `view_creation_failed`、通用文案和空 `details`（`agent_runtime.py:1585–1598`）。模型没有收到“缺少 model”这一可操作错误，因而第二次保持了相同错误路径。两次遗漏不能仅归因于模型能力；Schema 契约与错误反馈均未清楚表达该分支的约束。

## 四、Function Schema 是否完整

不完整。它表达了参数名称和基础类型，但没有表达互斥模式、模式专属必需字段，也没有禁止 Direct-only 字段与 Result-only 字段组合。`strict=false` 与只有两个 Required 字段使得当前 Schema 接受许多运行时必然拒绝的对象。例如 `result_refs` 存在但 `model` 缺失的输入在 Schema 中合法，在 Dispatcher 中无效。

这次 Trace 还证明 Runtime 错误返回做了过度归并：本地日志有明确 missing-required-fields 文本，模型收到的却是通用错误。诊断日志正确保留异常文本，但没有将可安全披露的参数缺失列表作为结构化错误返回给模型。

## 五、是否拆成三个 Function

**可以，且这是最小、直接的接口澄清方案；无需重写 View Generator。** 建议由三个 Function 名及互不重叠的 Schema 对接现有实现：

- `create_model_view`：Required 为 `name, view_type, model, domain, fields, order`；映射到现有 `wd.agent.view.generator.create_view()`。
- `create_dataset_view`：Required 为 `name, view_type, result_ref`；可选 `fields, order_by`；映射到现有 `create_result_view()`。
- `create_recordset_view`：Required 为 `name, view_type, model, domain, fields, order, result_refs`；映射到 Runtime 当前 Recordset 合并分支，最终仍调用 `create_view()`。

这只改变 Function Calling 的语义分派与参数 Schema，不新增数据处理功能、View Generator 或持久化模型。实现前需决定旧 `create_view` 是否只保留为兼容别名；当前用户要求本轮只分析，故未改动。

## 六、`result_ref` 与 `result_refs` 的边界

两者目前不是同一种资源的单数/复数写法：

- `result_ref`：`search_records(columns=...)`、`transform_result` 或 `execute_local_script` 返回的持久化 Local Data Workspace 引用。它通过 `run_key` 读取 Header/Typed Row；View 以逻辑列键和 `order_by` 展示，并由 Header 限定行范围。具体逻辑见 [`view_generator.py`](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/view_generator.py:157>)。
- `result_refs`：旧的、单次 Run 内 `local_results` 字典持有的原生 Odoo Recordset 引用，主要由 `search_records(result_mode="local", result_field=...)` 返回。Dispatcher 用 `model` 验证所有 Recordset 同模型、同用户，Recordset union 与去重后再按 `domain/order` 查询；它不指向 Typed Row 表。见 [`agent_runtime.py`](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:618>) 和 [`agent_runtime.py`](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:1192>)。

当前描述称 plural refs 是“legacy Recordset merge mode”，但没有明确它的短生命周期内存 Recordset 语义和完整参数。名称相近、存储/模型/排序/Domain 语义不同，容易被理解成 `result_ref` 的批量形式。拆成独立 Function 后，这个边界会更显眼。

## 七、`stock.quant` 投影 `InterfaceError`

### 已证实

- Function Call 12 在 `104,823 ms` 后失败；返回类型 `result_materialization_failed`，详情仅 `exception_type=InterfaceError`，无部分结果保留。
- 同一 Run 先前用 `result_field=product_id` 搜索 120,282 条 `stock.quant` 来源记录，约 3.586 秒完成，得到 120 个产品引用；重复搜索约 372 ms 完成。
- 故障调用改用 9 个产品字段投影，Runtime 处理的是 `stock.quant` 来源记录；同一字段投影在入库 839 行和出库 2,951 行分别约 603 ms、1,305 ms 成功。
- 投影代码按稳定分页，对每条来源记录读取 `product_id.*` 及类别、单位等关联字段，再写入 Typed Row。所有分页、关系读取、值转换、行写入都被一个 broad `except Exception` 包住（`agent_runtime.py:659–740`）。
- 该异常处理只保留 `type(exc).__name__`，并 `raise ... from None`；Function Call 日志于是只能保存外层 `SafeToolExecutionError` 和泛化消息。主 Odoo logfile 没有该调用的 traceback。stderr 中虽然出现多次 `psycopg2.InterfaceError: connection already closed`，但其 traceback 都属于 `odoo.service.cron.cron0`，而不是本次 `/wd_agent/send` Runtime 调用，且 stderr 没有时间戳，无法与 Function Call 12 关联。PostgreSQL 日志在 `2026-12-09 07:15–07:17 UTC` 只发现 07:15:54 的 checkpoint 开始记录，没有数据库重启、连接终止或匹配的 FATAL/ERROR。

### 不能证实的部分

本次 Function Call 的底层技术原因**仍无法从现有证据精确确定**。PostgreSQL 同时段没有服务端关闭/重启证据，因此“数据库服务重启”不成立；stderr 中 `cron0` 的 `connection already closed` 也不能直接归因到此 Run。当前错误类型只能确认是 Odoo/psycopg 调用侧遇到已关闭连接接口，但具体哪个对象、由哪段逻辑关闭，异常在分页 `search`、关联字段读取、结果行写入或事务/连接处理的哪一步触发，均无本次调用的 traceback/batch 记录可证。120,282 行、多关联字段投影耗时长是故障上下文，不是已证实根因。

### 最小改进建议

后续若获准修复，可只在该既有异常边界记录受限服务端诊断：原始异常类型、脱敏 message/traceback、当前阶段及 batch/offset；不把 SQL 参数、业务记录或堆栈细节返回模型，不新增查询或数据处理功能。这样下次同类问题才可定位实际故障点。

## 八、停止 Run 的实际处置

本地 UI 在此前已退出 `Working…`，Send 重新启用；当前前端 `fetch` 错误路径会恢复原文本并清除 busy 状态（`static/src/js/wd_agent_action.js:127–159`）。但 Runtime Trace 没有 `task_completed`/`task_terminated`，也没有 Run 级取消 Route；`/wd_agent/send` 通过同步 SSE generator 执行。源码没有 Stop 按钮、AbortController 或可按 Run ID 取消上游 Response 的机制。

按用户“停止当前 Run”的指令，为使遗留执行确实结束，已对测试 Odoo 单进程 PID `73810` 发送 `SIGTERM`，随后以原 Python、odoo-bin 和配置启动 PID `181611`。这是整实例重启，不是 Run 级取消；检查时没有其他已建立的 Odoo HTTP 连接，但服务重启会断开该实例上的会话。重启后 `http://127.0.0.1:8069/web/login` 返回 HTTP 200；当前 Odoo 配置 `http_port=8069`，测试主机 `127.0.0.1:8091` 当前拒绝连接，未修改代理或端口配置。Run 未自然结束，故 Trace 最后一条仍是 Request 7 `responses_request_started`，没有终止事件；本地归档 Trace 保留了 27 条原始脱敏事件。没有再次提交 PVT。
