# CC-BAPI-REG-01 v0.4 实施与产品完整性验收报告

**状态：** Frozen 范围的源码实施、定向自动化验收及 Administrator 人工产品验收均通过；CC-BAPI-REG-01 已关闭（2026-12-20）。

## 1. 本次完整性检查结论

| 项目 | 实际实现与验证 |
|---|---|
| Odoo 原生导入/导出 | Registry 使用 Odoo 原生字段导入导出。通过 `load()` 与 `export_data()` 验证；导入新 API 即使输入启用值也由服务端强制禁用，Function Name/Provider/状态由服务端重算，不能用 Import 改 API Code。 |
| API Code / Function Name 唯一性 | API Code 有唯一约束；Function Name 从 API Code 确定生成并有数据库唯一约束。覆盖点号转下划线的名称碰撞、重复 Code 和 Function Name 64 字符上限。Provider 从已安装 addon 中实际方法解析，并校验 addon 名称字符约束。 |
| 单一方法多 API 定义 | 同一可信 Model/Method 使用不同且不冲突的 API Code 可以建立两条 Registry 记录；二者 Function Name 和 Enabled 状态各自独立。 |
| Run / Function Call 追踪 | 沿用现有 `wd.agent.usage.run` Run Ledger 和 Runtime 结构化 Function Call 日志。单次 Function 事件通过 `run_id` 关联 Run，并记录 API Code、调用用户、Function Name、参数名/类型摘要、成功结果形状或失败错误类型、耗时。未记录原始业务参数值或结果值。 |
| 重复 AI 分析 / API 升级 | 既有 API 可重新打开 Analyze。分析重新读取当前部署源码和必要的静态关联 Helper；Mock Provider 收到关联 helper 与字段信息。分析前后 Registry 定义及 Enabled 保持原样，直到管理员显式 Apply。Apply 后 Model/Method/Schema 执行契约发生变化时禁用 API；只改描述类字段不禁用。同 Model/Method 可用新 Code 建立新的默认禁用 API。 |

## 2. 实施和最小修复

- Registry 是唯一 API 定义来源；运行时 Function Discovery 与 Dispatcher 从 `wd.agent.api.registry` 读取有效、已启用记录。独立 Access 模型及其菜单/Action/ACL 定义已从当前 addon 源码移除。旧数据按 Odoo 模块升级及 ORM 生命周期清理；迁移把全部既有 Registry 设为禁用。
- Function 暴露和实际调用继续使用既有统一 Dispatcher 与 fresh 授权检查。管理员启用是唯一 API 级授权状态；禁用后新调用会被 Dispatcher 拒绝。Agent 对 Registry 和分析/选择 Wizard 的管理能力由服务端检查及 protected-model 规则阻止。
- `jsonschema==4.26.0` 已在 `wd_agent` manifest 声明为直接依赖，并在 Python 3.12 离线依赖清单锁定。Output Schema 支持嵌套 object、array 及 Draft 2020-12 JSON 值结构。
- 首轮迁移试验显示 Odoo 不允许升级时手动删除带有模块字段的 `ir.model` 元数据。迁移已改为移除旧 Access 菜单、Action、视图、ACL、Object Access 授权及外部标识，让 Odoo 模块/模型加载生命周期自行处理字段元数据；未直接操作 SQL。最终 ORM 验收确认旧 Access 不在活动 Odoo Registry 中，旧管理 XMLID、ACL 及 Object Access grant 不可用。
- 定向测试发现并修复启用校验组装参数时漏传 `usage_instructions` 的缺陷。此前完整 API 会因此无法启用；现已补齐，最终测试覆盖启用成功。
- 测试夹具避免覆盖 Odoo `TransactionCase.registry` 属性；测试专用 Run 通过独立 ORM Cursor 清理，不留下本次模拟运行的持久化 Run 记录。

## 3. 关键代码和知识文件

- [Registry 模型、Schema 校验、源码分析与统一 Dispatcher](../../../wd_agent/models/business_api_registry_model.py)
- [API Code、Function Name 和 Handler 执行保护](../../../wd_agent/models/business_api_registry.py)
- [Runtime Function Discovery 与 Function Call 日志](../../../wd_agent/models/agent_runtime.py)
- [Odoo ORM 迁移](../../../wd_agent/migrations/18.0.1.0.52/post-migrate.py)
- [定向回归测试](../../../wd_agent_api_test/tests/test_business_api_access.py)
- [冻结契约 v0.4](../../design/business-api-registry/CC-BAPI-REG-01-Business-API-Registry-Management-v0.4-Frozen.md)

## 4. 自动化验收证据

测试环境为项目既有 Docker Odoo Compose、`odoo18e_llm` 数据库；没有新建容器、数据库或测试环境，没有使用 SQL/psql，也没有调用真实 LLM。

最终命令：

```text
docker compose -f "BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml" stop odoo
docker compose -f "BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml" run --rm --no-deps odoo \
  -d odoo18e_llm -u wd_agent,wd_agent_api_test \
  --test-enable --test-tags /wd_agent_api_test:TestBusinessAPIRegistry \
  --stop-after-init --http-port=8092 --max-cron-threads=0 \
  --log-level=test --log-handler=odoo.tests.result:INFO
docker compose -f "BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml" up -d odoo
```

结果：Odoo 执行器显示 **16 post-tests，0 failed，0 error**，退出码 0。日志中的模块统计为 18，包含套件的模块级统计口径；以 Odoo 最终汇总的 16 项 post-tests 为实际所选测试数。覆盖管理员/Agent 管理隔离、默认禁用、启停、API Code/Function Name 唯一性、Provider 命名、同方法多 Code、JSON Schema、导入导出、重复 AI 分析、Runtime API 发现与真实结构化成功/失败日志。

完整日志：[odoo18e_llm-final-product-completeness-20261218.log](evidence/odoo18e_llm-final-product-completeness-20261218.log)

静态 Python 编译、Registry XML 解析和 `git diff --check` 均通过。测试结束后原 Odoo 容器恢复为运行状态，`http://127.0.0.1:8070/web/login` 返回 HTTP 200。

## 5. 日志能力边界

Run Ledger 持久化 Run 身份、用户、时间、总耗时及聚合 Function Call 数量/耗时；详细 API Code、Function Name、参数/结果摘要、错误类型记录在现有结构化 Odoo Runtime 日志中，并用 `run_id` 关联。现有设计没有逐次 Function Call 的 ORM 子表，因此管理员不能从 Run Form 直接浏览每一条 API 调用明细；此实现满足本次复用现有日志、不新增 API Log 模型的边界。运行日志保留时长继续由现有 Odoo 日志部署配置决定。

## 6. 待人工验收与限制

- 需由 Administrator 在当前 8070 / `odoo18e_llm` 完成自然语言、无 API Code/Model/Method、无 Skill 引导的自主 API 选择与调用；该场景不能由 Mock 自动测试代替。
- 需完成 Markdown Business Skill 引用 API Code、调用、禁用后的明确反馈，以及 Skill 允许/禁止替代方案的人工场景。
- 需在 Odoo UI 完成 Registry 管理员手工注册、当前源码 AI 分析、审核 Apply、启用、调用、禁用，并人工确认 Import/Export 与已启用 API 重分析维护操作。
- 测试容器启动日志仍显示项目既有 `column.filter.field.info` 无数据库表诊断，且 Odoo 提示旧 `wd.agent.api.access` 曾由模块声明、当前版本不再加载。当前应用注册表、管理 XMLID、ACL 和 Object Access 路径均通过验收；本报告未扩大范围清理这些非活跃的 Odoo 技术元数据。
- 自动化 Mock 不代表真实 Provider/LLM 的语义表现，不代表生产部署批准。所有人工场景确认前 CC 保持打开。

## 7. Administrator 人工验收关闭记录

Administrator 于 2026-12-20 确认人工验收通过，覆盖 Registry 管理、AI 分析草稿审核、API 启用/调用/禁用，以及 TV-BAPI-01 中自然语言 API 选择、Skill 引导、API 禁用拒绝和重新启用恢复场景。CC-BAPI-REG-01 据此关闭。历史测试限制与运行记录保持不变；关闭不等同于生产发布批准。
