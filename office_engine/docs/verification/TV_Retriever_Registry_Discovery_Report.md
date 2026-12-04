# Retriever Registry Discovery 技术验证报告

| 项目 | 内容 |
|---|---|
| 文档状态 | Draft，待评审；不是冻结设计，也不是实施记录 |
| 验证范围 | 在现有 `odoo_record_retriever` 上通过下游继承扩展 Schema / 分发；Registry 元数据与 ORM 业务访问的权限边界；`world.depot.outbound.order` 样例 |
| 验证方式 | `/private/tmp` 临时 addon + Odoo 自动化测试；专用一次性数据库 |
| 最终运行结果 | 3 个 TV 用例：0 failed、0 error；Odoo 日志统计 793 queries、0.37 秒 |

## 0. 待验证问题

能否在不改上游 `odoo-llm`、不新增公开 Registry Tool 的前提下，通过下游继承扩展现有 Retriever 的工具 Schema / 分发；模型和字段元数据是否能按权限矩阵与 ORM 业务数据访问隔离；Agent 工具协议能否对样例完成模型发现、字段理解和记录查询。

## 1. 结论

**TV 结论：所验证的技术假设 VERIFIED，可进入设计评审。** 可以不改上游 `odoo-llm`，以临时下游 addon 继承 `llm.tool`，扩展现有 `odoo_record_retriever_execute` 的签名；项目现有 `get_input_schema()` 能从继承后的方法签名生成含 `operation` 的 Schema，原有消息分发器也能按同一工具名解析 Agent JSON 并执行 `llm.tool.execute()`。

权限矩阵符合本次验证基线：模型发现与字段结构读取不受业务模型 ACL 阻断；`fields_get()` 仍遵守字段组限制；业务记录读写继续由 ORM 的 ACL、Record Rules 和字段权限控制。样例字段及其关联可通过“发现 → 描述 → 查询”协议获得。

这证明的是 Schema、消息分发、ORM 权限及 Registry API 的技术链路；**没有调用真实 LLM Provider，也没有验证模型是否能自主选择正确的操作和参数**。本报告不等于正式功能已实施或生产验收通过。

## 2. 验证方法与隔离边界

- 在 `/private/tmp/tv_retriever_registry_discovery` 创建临时 addon，依赖 `office_engine_m2` 和 `worlddepot`，通过 `_inherit = "llm.tool"` 扩展方法。临时实现只检查 Registry 名称 / 描述、使用 `fields_get()` 读取结构；业务查询委托给 `super().odoo_record_retriever_execute()`。没有硬编码 WMS 模型分支，也没有调用 `sudo()`。
- 复用 XML ID `llm_tool.llm_tool_odoo_record_retriever`，没有注册第二个公开工具。Schema 通过项目实际使用的 `get_input_schema()` 检查；Agent JSON 经 `mail.message._execute_tool_with_context()` 分发到实际 `tool.execute()`。测试没有发起 Provider 请求。
- 在一次性数据库 `tv_retriever_registry_discovery_20261112_8d1f6c` 建立合成出库单、读者 / 写者 / 无 ACL 用户和 Record Rule fixture；未使用 `odoo18e_llm` 数据库。最初两轮仅暴露测试夹具问题：首次不必要地绑定整套 Office 工具导致 setup 停止；随后断言误把 `get_input_schema()` 当作 MCP 的 `inputSchema` 包装对象。改用现有 Retriever 记录和真实 Schema 接口后，最终运行通过。

实现链路的代码位置：

| 环节 | 代码位置 |
|---|---|
| 项目对现有 Retriever 生成 Schema | [llm_thread.py](/Users/lijianqiang/Documents/odoo18e_llm/office_engine/office_engine_m2/models/llm_thread.py:835) |
| 上游工具 Schema / 参数校验和执行 | [llm_tool.py](/Users/lijianqiang/Documents/odoo18e_llm/odoo-llm/llm_tool/models/llm_tool.py:171) |
| 现有 ORM Retriever | [llm_tool_record_retriever.py](/Users/lijianqiang/Documents/odoo18e_llm/odoo-llm/llm_tool/models/llm_tool_record_retriever.py:19) |
| 既有消息工具分发 | [mail_message.py](/Users/lijianqiang/Documents/odoo18e_llm/odoo-llm/llm_tool/models/mail_message.py:226) |
| 样例模型及字段 | [outbound_order.py](/Users/lijianqiang/Documents/odoo18e_llm/addons/worlddepot/models/outbound_order.py:19) |

最终测试命令：

```bash
venv/bin/python odoo-bin -c odoo.conf \
  -d tv_retriever_registry_discovery_20261112_8d1f6c \
  --addons-path=odoo/addons,addons,queue,odoo-llm,office_engine,/private/tmp \
  --test-enable --test-tags /tv_retriever_registry_discovery \
  --stop-after-init --http-port=0 --gevent-port=0 --without-demo=all \
  --limit-time-real=1200 -u tv_retriever_registry_discovery
```

运行证据摘录：[run_excerpt.log](evidence/TV_Retriever_Registry_Discovery/run_excerpt.log)。最终 Odoo 日志时间为 `2026-11-12 21:05:56`，结果为 `0 failed, 0 error(s) of 3 tests`。临时测试用例运行期间曾使用 synthetic 数据执行写入断言；这些事务由 Odoo 测试框架回滚。

## 3. 权限矩阵实测

| 操作 | 约定权限 | 实测结果 | 状态 |
|---|---|---|---|
| Registry 模型发现 | 不受用户业务模型 ACL 限制 | 没有 `world.depot.outbound.order` 读 ACL 的用户仍按关键词发现该模型及其描述；未调用 `has_access()` / `sudo()` | VERIFIED |
| Registry 字段结构读取 | 不受模型 ACL 限制；字段组限制仍生效 | 同一用户可读取样例模型的字段结构；`res.users.totp_secret` 因字段组限制未出现在 `fields_get()` 结果中 | VERIFIED |
| ORM 业务记录读取 | 遵守 ACL、Record Rules、字段权限 | 无模型 ACL 用户的 Retriever 查询抛 `AccessError`；有读 ACL 但被 Record Rule 隐藏的用户得到空结果；读取 `totp_secret` 被字段权限拒绝 | VERIFIED |
| ORM 业务记录修改 | 遵守 ACL、Record Rules、字段权限 | 无写权用户的写入被 ACL 拒绝；有写 ACL 用户成功写入 synthetic 记录；Record Rule 隐藏用户写入被拒绝；`totp_secret` 写入被字段权限拒绝 | VERIFIED |

`odoo_record_retriever` 当前仅实现业务记录读取；写入权限用合成记录上的 ORM 写操作验证，没有向 Retriever 增加写能力。

## 4. 样例与协议证据

使用 `world.depot.outbound.order` 完成同一工具协议的连续调用：

1. `discover(keyword="outbound")` 找到 `world.depot.outbound.order`。
2. `describe(model=...)` 返回模型描述 `Outbound Order`；`billno` 为 `char` / `BillNo`；`type`、`state` 提供 Selection 值；`project` 为指向 `project.project` 的 Many2one；`outbound_order_product_ids` 为指向 `world.depot.outbound.order.product` 的 One2many，反向字段为 `outbound_order_id`。
3. `search(model=..., domain=[["id", "=", synthetic_id]], fields=["id", "billno"])` 返回测试夹具记录。

Schema 包含 `operation` 的 `search / discover / describe` 枚举，且 `model` 对 Registry 操作可省略。三步均通过既有 `odoo_record_retriever` 名称和 Odoo 消息分发方法执行。样例实现中的模型名只出现在测试数据与断言中，Registry 逻辑本身按运行时注册模型及 `_description` 匹配。

## 5. 风险与限制

- 按给定权限矩阵，Registry 发现会向没有业务记录权限的用户暴露加载模型的技术名称和模型描述；字段标签、关系名及 Selection 也属于可见结构元数据。是否允许暴露全部 Registry 模型、是否需要通用排除策略，应在 TDD 明确。
- 临时发现逻辑遍历 `env.registry.models`；虽然有结果上限，稀疏匹配时仍需扫描模型集合。正式方案需要确定结果数量上限、搜索行为和耗时预期。
- TV 使用 Odoo 方法级 Schema 与消息工具分发验证；未连接 Provider、未进行自然语言 Agent 回合，也未覆盖真实会话中工具注册状态变化。
- `worlddepot` 加载日志含有若干既有字段参数警告；最终测试不受影响，但这些警告不是本 TV 的修复范围。
- 清理时 Odoo `db drop` 管理命令报告该一次性数据库已不存在；因此没有执行删除。报告保留最终测试日志摘录；`/private/tmp/tv_retriever_registry_discovery` 临时 addon 和运行日志目录已清理，未加入项目模块目录。

## 6. TDD 输入与建议的 CC 边界

### 对 TDD 的事实输入

- 技术扩展点已在下游继承实验中成立；现有工具 Schema 生成和消息分发可承载新增操作。
- Registry 元数据操作可以不检查业务模型 ACL，但 `fields_get()` 会依据字段组隐藏受限字段；正式契约应明确这个区分。
- ORM 记录读取和修改在当前用户环境下继续经过 Odoo 权限检查；不需要也不应以 `sudo()` 实现本验证目标。
- 模型关键字搜索、Registry 结果数量、元数据公开范围和未知字段处理仍需在 TDD 明确；本 TV 的最小实现不构成这些行为的正式契约。

### 建议的 CC 边界

以下只是技术边界建议，不是 CC，也不代表授权进入实施：

1. **Retriever 契约与分发**：在下游继承中定义操作参数、默认值、校验与兼容规则；保持现有公开工具名和 `search` 行为，不新增 Registry 工具、不修改上游。
2. **通用 Registry 元数据读取**：实现模型发现及字段结构描述；使用 Odoo Registry / `fields_get()`，处理结果上限、未知模型、字段组过滤和输出序列化，不含业务记录读取。
3. **权限回归与协议闭环**：覆盖无模型 ACL、读写 ACL、Record Rule、字段组限制，并通过现有 Schema 和消息分发执行链验证 discover → describe → search；确保业务记录路径不使用 `sudo()`。

正式 CC 前应由 TDD 决定模型元数据暴露范围与搜索契约，再按项目 Implementation Plan 门禁处理。本 TV 不创建 CC、不修改冻结设计、不实施生产功能。
