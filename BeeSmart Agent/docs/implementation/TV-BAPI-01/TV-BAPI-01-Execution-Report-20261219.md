# TV-BAPI-01 — 执行前置检查报告

日期：2026-12-19  
环境：本机 Docker Odoo，`odoo18e_llm` 开发测试数据库  
结论：**INCOMPLETE — 前置条件不满足，五项任务均未提交给 Agent。**

## 1. 结果摘要

本次只进行了只读前置检查，没有创建 Thread/Run，没有向真实 Provider 发起 Responses 请求，没有调用 Function，没有读取或准备具体库存测试数据，也没有修改业务记录、Registry、系统参数或权限。真实 Provider 消耗为 **0 Responses、0 Function Calls、0 Tokens、0 成本**。没有加载 Business Skill。

本次未达到 TV-BAPI-01 的自主任务验证阶段。不能把本报告记作任何 TV01–TV05 的 PASS 或模型执行失败；五项均为 **INCOMPLETE（未执行）**。

## 2. 环境及 API 前置条件

| 前置条件 | 只读检查结果 | 状态 |
|---|---|---|
| 复用指定 Odoo 环境 | `bee-smart-ipcc03-l2-odoo-1` 正在运行；`http://127.0.0.1:8070/web/login` 返回 HTTP 200；ORM Shell 连接 `odoo18e_llm` | PASS |
| 历史库存 API 的实现绑定 | `stock.move.line._agent_api_historical_inventory` 在运行 Registry 中可调用，绑定 Provider 为 `stock_barcode_lite`，绑定状态 `registered` | PASS |
| 管理员已在 Registry 注册、AI 分析、审核并启用历史库存 API | 当前 Registry 有 7 条记录，均为禁用；没有历史库存 API 注册项。历史库存适配器尚无 API Code、定义、Schema 或启用状态 | **BLOCKED** |
| Local Data Workspace 可用 | `wd_agent.local_data_workspace_enabled=False` | **BLOCKED** |
| Hosted Code Interpreter 可用 | `wd_agent.hosted_ci_runtime_enabled=False` | **BLOCKED** |
| API 完整数据可进入 Workspace | 源码中未发现 Business API JSON 结果到 Local Data Workspace Dataset 的通用物化路径，见第 3 节 | **BLOCKED** |
| 当前 Agent 用户能读取产品、分类、货位 | 尚未通过实际 Agent 用户及其 Object Access、ACL、Record Rules 验证；只读 Shell 使用者不能代替 Agent 用户验权 | NOT VERIFIED |
| 有效测试数据及独立预期结果 | 前置条件未通过，因此未检索业务记录、未挑选实例、未计算预期值 | NOT PREPARED |
| 真实 Provider 预算 | 数据库配置了模型 ID `gpt-6-luna` 且存在 API Key；没有本次 TV 的明确调用预算上限 | **待确认** |

Provider 凭据值未读取或输出。ORM 预检使用 Odoo Shell，只读调用 ORM 并回滚；没有直接 SQL。

## 3. Workspace 数据路径检查

当前实现无法满足“Business API 提供完整标准事实，Agent 将全量数据放在 Local Data Workspace 再二次计算”的数据边界：

1. Registry Dispatcher 在 `business_api_registry_model.py` 的 `_dispatch_function()` 中执行 Handler，并将 Handler 返回的完整 JSON 结果原样返回。
2. `agent_runtime.py` 的 Business API 分支直接调用 `_dispatch_function()`；随后 Runtime 将 `json.dumps(output)` 放进下一次 Responses 的 `function_call_output`。因此历史库存 API 返回的全部明细会被发回模型上下文，而不是获得 Workspace `result_ref`。
3. 当前 `search_records(result_mode="local", columns=...)` 只从通过当前用户权限检查的 Odoo 模型查询并物化 Workspace Dataset。它没有接收 Business API JSON 或 API 结果引用的通用输入路径。
4. `transform_result` 支持筛选、数值列计算和排序；其 Function 说明明确不支持 Join、Union、聚合及日期比较。TV03–TV05 所需的跨数据集合并、对比及分组统计需要 `execute_local_script`。
5. 项目 Docker 验证指南已记录，Odoo 容器内 Podman 返回 `cannot clone: Operation not permitted`；Worker 真实启动未验收。该已有限制意味着不能仅凭 Worker Function 定义就声称本环境可执行上述二次计算。
6. Runtime 的 Function 列表没有发现通用 Office Engine / Dataset 到 Excel 的导出 Function。当前 Hosted CI 开关关闭；源代码能处理 Provider 返回的附件，但没有发现从 Workspace Dataset 直接生成 Excel 的 Office Engine 执行路径。

关键源码位置：

- `BeeSmart Agent/wd_agent/models/business_api_registry_model.py:480-505` — Dispatcher 实际执行、JSON 序列化及结果返回。
- `BeeSmart Agent/wd_agent/models/agent_runtime.py:1077-1084, 1134` — 启用 API Function 暴露及调用分支。
- `BeeSmart Agent/wd_agent/models/agent_runtime.py:634-639` — Function 输出序列化并作为下一次 Responses 输入。
- `BeeSmart Agent/wd_agent/models/agent_runtime.py:1311-1380` — Local Dataset 查询仅由 Odoo 模型投影物化。
- `BeeSmart Agent/wd_agent/models/agent_runtime.py:1000-1065` — `transform_result`、`execute_local_script`、`create_dataset_view` 的 Function 契约。
- `BeeSmart Agent/wd_agent/models/res_config_settings.py:22-34` — Workspace 与 Hosted CI 配置参数。
- `addons/stock_barcode_lite/models/stock_move_line_history_summary.py:24-180` — 已实现的历史库存标准计算与返回结构。
- `BeeSmart Agent/dev-env/ipcc03-l2/Docker-Odoo-Development-Guide.md` §5 — 现有 Odoo 容器内 Worker 启动限制及历史验证证据。

## 4. 五项任务独立状态

统一用户提示模板：按本次 TV-BAPI-01 定义的各原始提示词。没有向任何 Thread 发送提示词；因此没有 API 选择结果、实际参数、API 调用数、返回行数、Workspace Dataset、二次计算、交付物或独立预期结果可供核对。

| 任务 | 状态 | 阻断及未产生的证据 |
|---|---|---|
| TV01 标准历史库存查询 | **INCOMPLETE** | 历史 API 未在 Registry 注册或启用；没有 Provider 请求或库存明细返回。 |
| TV02 指定产品与货位筛选 | **INCOMPLETE** | 缺少已启用 API、Workspace 开关及 API 结果物化路径；没有查询产品/货位或筛选数据。 |
| TV03 跨存货大类合并 | **INCOMPLETE** | 除共通阻断外，跨数据集合并与聚合需 Worker；当前 Worker 环境有已记录启动限制。 |
| TV04 跨日期比较 | **INCOMPLETE** | 除共通阻断外，需要数据集对齐/缺失侧补零及差额计算；当前 `transform_result` 不支持 Join/Union，Worker 路径未验证。 |
| TV05 复杂计算、Excel 与 List View | **INCOMPLETE** | 除共通阻断外，Hosted CI 关闭；未发现 Dataset 到 Excel 的 Office Engine Function。无 Dataset、Excel 或 List View 产物。 |

每项均为 0 Responses、0 Function Calls、0 Token、0 Provider 成本；没有异常重试。无需分析模型规划或 Function 冗余，因为 Runtime 任务没有开始。

## 5. 分类结论

- **Business API 定义/部署：** 适配器代码与 Provider 绑定有效；管理员登记、AI 分析、审核和启用未完成。
- **Workspace 数据处理：** Business API 完整结果无法通过现有通用接口写入 Workspace；这是前置能力缺口，不是单个 TV 任务的提示词或 API 参数问题。
- **Agent Runtime / Worker：** Local Worker 在本机 Odoo 容器中的可执行性已有未解决限制；聚合、并集与跨日期比较无法依据当前 Function 声明直接完成。
- **Office Engine 交付：** 当前 Runtime 暴露工具中没有确认 Dataset→Excel 的通路；本环境 Hosted CI 也关闭。
- **LLM 任务规划、API 描述质量及历史库存业务正确性：** 本轮未执行，不能下结论。

## 6. 操作和恢复记录

- 使用已有 Compose 环境只读检查容器状态；没有创建容器、数据库、网络或数据卷。
- 使用 `odoo-bin shell` 通过 ORM 检查 Registry、系统参数及方法绑定；未执行 SQL；没有写入。
- 服务本次开始前已运行；结束后仍为运行状态。8070 登录页 HTTP 200。
- 一次可选用户计数探针使用了不存在的 `res.users.group_ids` 字段并报错；它发生在只读 Shell 中，没有执行写操作。后续针对性预检成功完成。
- 本报告是本次唯一新增文件；没有修改业务源码或 Odoo 配置。

## 7. 进入 TV 执行前需补齐

1. Administrator 按既定流程在 Business API Registry 注册历史库存 API，完成 AI 分析、人工审核并启用。保留 API 入参仅为存货分类和历史日期。
2. 解决通用 Business API JSON → Local Data Workspace Dataset 的数据交付缺口，并确保完整数据不进入模型上下文；此能力建设不在本轮 TV 验证范围内。
3. 在指定 Docker 环境验证可用的 Local Data Workspace 二次计算执行路径；至少覆盖当前 Function 不支持的跨数据集合并和聚合。
4. 明确 Dataset 生成 Excel 的现有 Office Engine / Hosted CI 路径，并使其在测试环境可用。
5. 通过实际 Agent 用户核对产品、分类和货位可读权限，选定五项任务所需的测试实例及独立预期值。
6. 确认真实 Provider 的本轮最大花费上限；收到明确预算前不发送 Responses 请求。

达到上述条件后，TV01–TV05 应按原计划逐项执行并分别形成独立报告；本报告不替代那些执行报告。
