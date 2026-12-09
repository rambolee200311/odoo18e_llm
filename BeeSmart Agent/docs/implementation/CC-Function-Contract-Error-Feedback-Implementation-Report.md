# CC — Function 契约澄清与技术错误反馈修复

**实施日期：** 2026-12-09  
**状态：** 技术验收 PASS（24 项定向回归通过；AWS PVT-02 Run 05 和 PVT-08 Run 01 分别验证 Recordset 与 Dataset Function 实际路径）。

## 1. 实施结果

Runtime 向模型暴露的统一 `create_view` Function 已拆分为三个独立 Function：

| Function | 必需参数 | 引用语义 |
|---|---|---|
| `create_model_view` | `name`, `view_type`, `model`, `domain`, `fields`, `order` | 直接业务模型视图，不接收结果引用 |
| `create_recordset_view` | 上述直接模型参数及 `result_refs` | 一个或多个当前 Run 的内存 Odoo Recordset 引用；数组至少一项 |
| `create_dataset_view` | `name`, `view_type`, `result_ref` | 单个持久化 Local Data Workspace 数据集引用；`fields`、`order_by` 可选 |

每个 Function 有独立 Schema、必需参数和引用说明；旧 `create_view` 不再出现在模型可见的 Function 列表中。内部 `_create_view_from_tool` 与现有 View Generator 保留复用，没有重构视图生成路径。

Runtime Instructions、`search_records` 和 `execute_local_script` 的 Function 描述，以及相关 Skills 已明确引用类型：

- `search_records(result_mode="local")` 不提供 `columns` 时返回内存 Recordset 引用；使用 `result_field` 时先投影到目标模型，仍是 Recordset 引用。通过 `create_recordset_view(result_refs=[...])` 展示或合并。
- `search_records` 提供 `columns` 时返回持久化数据集引用；`transform_result` 和 `execute_local_script` 也产生数据集引用。通过 `create_dataset_view(result_ref=...)` 展示。
- 两种引用不可互换。Runtime 会返回 `result_reference_type_mismatch` 并给出应使用的 Function 和引用来源。

参数校验在进入 View Generator 前执行。缺少参数、类型错误、未知参数、错误引用类型及 Recordset 目标模型不匹配均返回结构化的 `type`、可操作 `message` 与 `details`。真实 Odoo 权限检查和当前用户执行路径保持不变；未加入 `sudo` 或权限绕过。

## 2. 数据物化诊断日志

在现有 `_materialize_projection` 异常处理边界增加事务外 Runtime 诊断事件 `result_materialization_failed`。日志包含源模型、阶段、批次序号、分页 offset、失败前处理行数、异常类型、脱敏异常信息和 traceback 栈帧位置。源 ORM 分页异常及后续投影/保存异常均记录；原有错误返回及分页/物化行为没有改变。

异常消息会清除 SQL 查询文本及字符串字面量，并经过现有日志脱敏器处理常见凭据和个人信息。Traceback 记录文件名、行号和函数名，不记录局部变量或业务记录内容。模型仍只收到现有通用物化失败信息，不会收到服务端异常或业务数据。

## 3. 知识引用更新

更新了 Runtime Instructions 和直接受工具调用变化影响的 Skills：Inbound Order、Outbound Order、Project、Stock、Package。修改限于 Function 名称、结果引用类型与适用工具说明，未改业务知识和查询规则。

Business Mapping 目录中没有 `create_view`、`result_ref` 或 `result_refs` 工具调用契约说明，因此未修改 Mapping 正文。

## 4. 自动化验证

### 定向 Odoo 回归

在临时隔离数据库 `wd_agent_cc_function_contract_test_20261209` 上，以单次 Odoo 容器进程及测试端口 `127.0.0.1:8071` 执行。临时 Odoo 数据目录使用容器 `/tmp`，没有挂载或改写共享 Filestore。

最终命令：

```sh
docker compose run --rm --no-deps --publish 127.0.0.1:8071:8071 odoo \
  -d wd_agent_cc_function_contract_test_20261209 \
  -i wd_agent --test-enable \
  --test-tags /wd_agent:TestWdAgentResultProjection,/wd_agent:TestWdAgentLocalViewResults,/wd_agent:TestWdAgentViewGeneratorErrors,/wd_agent:TestWdAgentResultSetStorage.test_direct_model_view_remains_available_and_is_registered,/wd_agent:TestWdAgentLocalScriptExecutor.test_tool_schema_exposes_script_function_without_removing_existing_tools \
  --stop-after-init --http-port=8071 \
  --data-dir=/tmp/wd_agent_cc_function_contract_test_data --without-demo=all
```

**结果：** 进程退出码 `0`，24 项定向测试通过。覆盖三个 Schema 和旧 Function 不再暴露、缺参/错误类型/引用类型错误、Recordset 合并去重、Dataset List View、直接模型视图、当前用户权限、物化日志脱敏及 batch/offset 信息，以及本地脚本输出到 Dataset Function 的契约。

### 全模块测试尝试

曾在隔离空白数据库上运行完整 `/wd_agent` 测试集，49 项中报告 4 failures、3 errors，退出码 `1`。已见失败来自本 CC 范围外的环境前置条件：Local Python Worker 未配置预加载镜像；空白无 Demo 数据库缺少原测试假定存在的内部用户及知识目录记录（其中一处既有 `setUpClass` 使用 `cls.skipTest` 也无法按预期跳过）。这些项目不是本次 Function/日志改动的定向回归，本次没有修改 Worker、知识选择实现或相关业务能力；最终验收以独立运行并通过的 24 项定向测试为准。

### 静态检查

- `py_compile`：本次修改的 Runtime、View Generator 和测试文件通过。
- `git diff --check`：通过。

## 5. 测试环境与清理

- 执行前确认常驻 `bee-smart-ipcc03-l2-odoo-1` 位于 `127.0.0.1:8070`，使用共享数据库 `odoo18e_llm`；因此没有对常驻实例执行模块升级或测试。
- 测试使用单独数据库 `wd_agent_cc_function_contract_test_20261209` 和临时 Odoo 进程，测试端口 `8071` 在执行前空闲。
- 首次临时库初始化因 Compose 共享 Filestore 父目录权限而失败；该临时库已清理。之后改用 `/tmp` 数据目录，测试通过。
- 测试结束后已删除本 CC 创建的临时数据库。复核显示常驻 Docker Odoo 仍运行在 `8070`，共享 `odoo18e_llm` 保持选中，`8071` 未遗留监听或测试容器。

## 6. 变更清单

- Runtime Function Schema、分派、运行指令及数据物化诊断：`wd_agent/models/agent_runtime.py`
- 关联字段错误建议的新 Function 名称：`wd_agent/models/view_generator.py`
- 模块版本：`wd_agent/__manifest__.py`（`18.0.1.0.17`）
- 工具调用说明：`skills/inbound_order/SKILL.md`、`skills/outbound_order/SKILL.md`、`skills/project/SKILL.md`、`skills/stock/SKILL.md`、`skills/package/SKILL.md`
- 自动化回归：`tests/test_result_projection.py`、`tests/test_local_view_results.py`、`tests/test_view_generator_errors.py`、`tests/test_result_set_storage.py`、`tests/test_local_script_executor.py`

没有新增持久化模型、数据库字段、数据处理能力、业务校验或权限门禁。

## 7. 验收状态

- 组件级技术验收：**PASS**。24 项定向 Odoo 回归通过，静态检查通过；完整覆盖记录于本报告 §4。
- AWS Runtime 集成：**PASS**。PVT-02 AWS Run 05 在 `wd_agent 18.0.1.0.17` 中调用 `create_recordset_view` 并成功交付；PVT-08 AWS Run 01 调用 `create_dataset_view` 并成功交付。
- PVT-02 用户业务判定由用户另行确认 PASS 并关闭；Run 05 的旧 Skill 版本偏差仍保留，不声称新 Skill 参与该 Run。
- PVT-08 用户业务数据尚待用户确认；本条技术 PASS 不代表业务验收，也不关闭 PVT-08。
- 完整的 PVT-02 / PVT-08 请求、工具和浏览器证据分别见两项独立执行报告。
