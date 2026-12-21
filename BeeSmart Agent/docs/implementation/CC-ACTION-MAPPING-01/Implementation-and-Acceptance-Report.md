# CC-ACTION-MAPPING-01 实施与验收报告

版本：v1.0  
状态：实施完成；用户确认问题已解决  
完成日期：2026-12-21

## 1. 结论

Action Mapping 已从业务 Mapping 中解耦，统一由公共知识 `mapping.navigation_actions` 提供。运行时只读取该已发布 Mapping，模型和 Action 清单来自正文，不在 Python 中枚举当前模型或 Action。新增模型的实际测试使用 `product.template`；仅增加 Mapping 条目即可解析，无需修改 Runtime 或创建/关联 Skill。

Action Mapping 解耦、Runtime 导航元数据发现指令修正、定向 Odoo 自动化测试及 Knowledge Transfer 测试均已完成。SRS、TDD、首装静态知识及 Knowledge Transfer v1 制品已更新。8070 开发服务已恢复，登录页返回 HTTP 200。用户随后确认 Action URL 问题已解决；本报告记录该用户验收反馈，但未独立访问生产环境核验。未调用真实 LLM。

## 2. 实施内容

### 2.1 Runtime

`wd_agent/models/agent_runtime.py::_mapping_navigation_actions()` 现在仅按稳定 code `mapping.navigation_actions` 查找 active、公共且已发布的 Mapping。

- `wd_agent_actions` 条目中的 `model` 决定模型匹配；没有 Python 模型白名单或当前 Action 名单。
- `model_hints` 不参与中央 Mapping 的运行时匹配，静态 Catalog 项保持为空。
- 每个条目继续经过现有 XML ID 格式、Window Action、目标模型、active、Form 和当前用户 Action groups 校验。
- 目标业务模型读取授权仍由 `describe_model` 既有路径检查。
- 不扫描 inbound、outbound、stock 业务 Mapping；Action 元数据不授予业务记录权限，也不执行 Action。
- Auto、Manual、Auto + Manual、All 及无 Skill 选择使用同一个解析入口。
- 用户要求业务记录 URL 时，Runtime 指令与 `describe_model` Function 描述明确要求按每个目标模型调用该 Function 获取 `navigation_actions`，即使 Mapping/Skill 已经给出模型及字段。此前“已知模型时避免调用 describe_model”的一般指令会与 URL Action 元数据要求冲突；本次已消除该歧义，不新增 Function 或授权。

### 2.2 公共 Mapping 与首装资产

新增 `wd_agent/mappings/navigation_actions.md`，作为单独公共 Mapping，包含迁移来的五个既有场景：

- Inbound 常规及 SUNRISE。
- Outbound 常规及 SUNRISE。
- Stock Picking 通用 Action。

`inbound_order.md`、`outbound_order.md`、`stock.md` 中的旧 Action 块已移除，业务映射内容保留。静态 Catalog 首装清单新增中央 Mapping；既有管理员维护内容仍按现有冲突保护机制保留，不会被模块升级静默覆盖。

### 2.3 测试

- `test_result_string_and_url.py`：验证中心 Mapping 条目、多场景、额外模型 `product.template`、Action 目标模型校验、知识模式一致性及忽略旧业务 Mapping 中遗留 Action 块。
- `test_knowledge_catalog.py`：验证中央 Mapping 是独立公共知识、无 `model_hints`/Skill 关联、静态迁移幂等、首装对象数量更新为 12，并保留已有 Catalog 内容冲突保护。
- `test_knowledge_transfer.py`：复用既有导入 Draft、显式发布、导出、幂等和授权测试。

没有新增模型、Function、Action 管理界面、权限体系或 Skill 关联。

## 3. 自动化验收

环境：项目现有 Docker Odoo 开发服务、数据库 `odoo18e_llm`；通过 Odoo 原生模块升级和测试运行器执行，测试数据经 Odoo 测试事务处理，没有直接 SQL。

| 定向套件 | 结果 |
|---|---|
| Action Mapping、URL/describe_model、中央知识迁移及首装幂等 | Odoo 报告：21 tests，0 failed，0 error；套件统计 25 test executions（包含测试子项） |
| Knowledge Transfer | Odoo 报告：9 tests，0 failed，0 error；套件统计 11 test executions（包含测试子项） |
| Python 编译检查 | `agent_runtime.py`、`test_result_string_and_url.py`、`test_knowledge_catalog.py` 通过 |
| `git diff --check` | 本次相关源码、测试、Mapping、SRS/TDD 和报告通过 |

实际运行命令均针对 `wd_agent` 执行模块升级及指定测试标签。完整输出归档于 [Action Mapping 定向测试日志](Evidence/action-mapping-targeted-tests.log) 和 [Knowledge Transfer 测试日志](Evidence/knowledge-transfer-tests.log)。

核心测试命令（在每次运行前短暂停止 8070 服务，运行后自动启动并验证）：

```bash
docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' run --rm --no-deps odoo \
  -d odoo18e_llm -u wd_agent --test-enable \
  --test-tags '/wd_agent:TestWdAgentResultStringAndUrl,/wd_agent:TestWdAgentKnowledgeCatalog.test_navigation_actions_mapping_is_standalone_and_content_driven,/wd_agent:TestWdAgentKnowledgeCatalog.test_static_migration_is_exact_idempotent_and_reports_conflicts,/wd_agent:TestWdAgentKnowledgeCatalog.test_post_init_hook_seeds_static_catalog_idempotently' \
  --stop-after-init --http-port=8092 --log-level=test

docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' run --rm --no-deps odoo \
  -d odoo18e_llm -u wd_agent --test-enable \
  --test-tags '/wd_agent:TestWdAgentKnowledgeTransfer' \
  --stop-after-init --http-port=8092 --log-level=test
```

测试日志 SHA-256：

- Action Mapping 定向测试：`1770a11cf2ca7f4986d9307e3c9964b5946ac83b6582f46c1da591da11c82114`
- Knowledge Transfer：`666f2985f8f01894bd91316efafbf42b51c116ea7e83d8e1ee16bc7eba292162`

升级日志同时出现既有 Odoo Registry 错误 `Model column.filter.field.info has no table`，另有若干第三方/业务模块字段警告。定向测试仍正常完成并报告 0 failed、0 error。该 Registry 问题与 Action Mapping 无关，本次未修改或扩大处理范围。

## 4. Knowledge Transfer v1 制品

通过 Odoo ORM 调用现有 Knowledge Transfer 导出向导生成 ZIP；导出后回滚了用于生成制品的临时 Catalog/向导事务，没有将临时内容留在数据库。

- 制品：[CC-ACTION-MAPPING-01 Knowledge Transfer v1](Knowledge-Transfer/CC-ACTION-MAPPING-01-Knowledge-Transfer-v1.zip)
- 格式：Knowledge Transfer schema v1；ZIP 结构校验通过。
- 包含 4 个公共 Mapping：`mapping.navigation_actions`、`mapping.inbound_order`、`mapping.outbound_order`、`mapping.stock`。
- 中央 Mapping 的 `model_hints` 为空，正文含五个 Action 条目；三个业务 Mapping 的 Action block 数均为 0。
- 文件大小：5,635 bytes。
- SHA-256：`00e75b8d800e25b3e12dc72105f3c3bf8f17f94cb30fc22a369cd3c2df27764d`

### 已有环境导入发布顺序

按冻结契约执行，不要将四个对象一次性同时发布：

1. 通过 Knowledge Catalog 的 Knowledge Transfer 导入 ZIP；导入结果为 Draft，不会自动发布。
2. 先审核并发布 `mapping.navigation_actions`，保持 `model_hints` 为空。
3. 升级 BeeSmart Agent 模块，使 Runtime 改为仅读取中央 Mapping。
4. 最后审核并发布清理后的 inbound、outbound、stock 三个 Mapping，移除旧 Action 配置。
5. 通过 `describe_model` 验证目标模型 Action 返回值及当前用户权限行为。

新安装由当前静态 Catalog seed 提供中央 Mapping；升级不会覆盖已维护的 Catalog 正文，因此已有环境按上列顺序显式导入和发布。

## 5. 文档及文件清单

- Runtime：`wd_agent/models/agent_runtime.py`
- 测试：`wd_agent/tests/test_result_string_and_url.py`、`wd_agent/tests/test_knowledge_catalog.py`
- 静态知识：`wd_agent/mappings/navigation_actions.md`；更新 `inbound_order.md`、`outbound_order.md`、`stock.md`
- 产品需求：`docs/design/bee-smart-agent-v1.0-consolidation/BeeSmart-Agent-SRS-v1.0.md`
- 技术设计：`docs/design/bee-smart-agent-v1.0-consolidation/BeeSmart-Agent-TDD-v1.0.md`
- 冻结方案及契约：`docs/design/action-url-dataset-rendering/Action-Mapping-Decoupling-Design-v1.0-Frozen.md`、`CC-ACTION-MAPPING-01-v1.0-Frozen.md`
- 交付包及证据：本目录下 `Knowledge-Transfer/` 与 `Evidence/`

产品 SRS/TDD 版本仍是 `v1.0 Frozen`；修订记录注明 CC-ACTION-MAPPING-01 实施同步。

## 6. 生产复验现状与诊断边界

- 用户提供的 2026-12-21 04:45 生产回复确认：174 行 List View 已生成，但逐条出库订单/仓库单链接缺失。回复本身不包含 Function 调用轨迹，不能据此判定是 `describe_model` 未调用，还是调用后返回空 `navigation_actions`，或返回有效 Action 后模型没有继续构造 URL。
- 源码检查发现旧 Runtime 指令同时要求“模型已由 Mapping/Skill 说明时避免 `describe_model`”与“生成 URL 必须使用其返回的 Action”；旧 Function 描述也只提字段和关联。该冲突可能使模型跳过导航元数据查询。已在本地 Runtime 指令与现有 Function 描述中补充：URL 任务应按每个目标模型调用 `describe_model`，即使模型已知。自动化测试覆盖该调用要求。
- 旧 inbound/outbound/stock Action 块清理不是新解析器工作的前置条件：新 Runtime 只读中央 `mapping.navigation_actions`。第 3 步属于迁移收尾，可延后。
- 随后用户确认问题已解决。因无新的生产 Function Call 记录，本报告不声称已独立确认其具体生产调用链；不额外执行真实 LLM 或生产验证。
- 修正进入生产后若仍失败，应从同一 Run 的 Function Call 证据判别：无 `describe_model` 调用表示模型未遵循调用指引；有调用但 Action 数组为空则检查中央 Mapping 中模型/XML ID 与生产 Action 的 `res_model`、active、Form 和用户 groups；数组有有效项但结果无 URL，则转查后续 Dataset/`transform_result` 调用。

## 7. 开发环境恢复及范围确认

- Docker Odoo 容器：`bee-smart-ipcc03-l2-odoo-1`，状态 running。
- 访问验证：`http://127.0.0.1:8070/web/login` 返回 HTTP 200。
- 数据库：`odoo18e_llm`。
- 未操作生产实例或生产 Catalog，未调用真实 LLM。

本地实施及交付已完成，用户确认问题已解决。本次不执行其他生产操作。
