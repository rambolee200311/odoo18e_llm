# CC-BUSINESS-SKILL-KNOWLEDGE-SELECTION 实施验收报告

| 属性 | 内容 |
|---|---|
| 日期 | 2026-12-10 |
| 模块版本 | `wd_agent 18.0.1.0.21` |
| 环境 | 本地 Docker Odoo 18 CE、Python 3.11、数据库 `odoo18e_llm` |
| 范围状态 | CC-BUSINESS-SKILL-KNOWLEDGE-SELECTION 用户验收通过并关闭 |
| 约束 | 未调用 LLM、未提交用户业务任务、未执行 PVT |

## 1. 实施内容

### Composer

- Knowledge Document 候选查询加入 `kind = skill`，普通用户的 Agent Composer 只显示 Business Skill。
- 标签和空状态文案改为 Skill-only。
- 从历史 Thread 恢复 Composer 手选项时，仅把当前可用 Skill ID 放回 UI 状态；没有回写 Message、Manifest、Conversation 或旧选择记录。

### Runtime Resolver

- Manual 只接受用户选择的可用 Skill，不再直接注入 Mapping。旧客户端或历史记录传入 Mapping ID 时，沿用 Manifest warning 记录 `manual_mapping_selection_ignored`，不阻断任务。
- Auto 和 Auto + Manual 保留既有 aliases、`model_hints`、当前页面上下文以及订单兼容路由。选中 Skill 后加载其可读、启用且已发布的关联 Mapping，并按 Knowledge Document ID 去重。
- Auto 不再把已关联到任何当前用户可用 Skill 的 Mapping 独立加入候选；该 Mapping 由命中的 Skill 带入。
- 若 Mapping 没有可用关联 Skill，包括关联 Skill 已停用、没有当前发布版本或当前用户不可读，则仍可按 Mapping 自身 aliases / `model_hints` 独立发现。Mapping 本身仍须对当前用户可读、启用且已发布。此路径不加载不可用 Skill，也不绕过权限。
- 修正具体 Inbound / Outbound Skill 被选中后仍误触发泛订单双向回退的判断；泛订单和复合出入库的既有兼容规则保留。
- All 先选择全部可用 Skill，再通过 Skill 关联加载 Mapping；孤立 Mapping 不由 All 直接加载。关联读取异常和不可用关联继续以非阻断 warning 记录。
- 未更改 Knowledge Manifest 结构/哈希、版本和权限机制、Responses/Conversation 路径或 Runtime Instructions。

### 管理能力与数据兼容

- 未新增模型、字段、关联表、迁移脚本、选择引擎或依赖解析组件。
- Knowledge Catalog、管理员原生 List/Form、版本发布/恢复和 Skill—Mapping 关联维护未改。
- 未修改 Mapping/Skill 正文、Catalog 关联、Prompt、工具 Schema、历史 Message 或 Conversation。
- 初次实现将 `wd_agent` 从 `18.0.1.0.19` 提升到 `18.0.1.0.20`；最终 UI 标签收尾后提升到 `18.0.1.0.21`。

### 验收收尾

- 按用户验收意见移除 Skill 名称后的重复 `Skill` 类型标签，保留 `Business Skills` 选择区域及 Skill 名称。
- 将模块版本更新为 `18.0.1.0.21`，通过正在运行的 Docker Odoo Apps 界面更新应用列表并升级模块；再打开 Agent Composer 检查，Skill 列表只显示名称，不重复显示类型标签。
- 用户确认 CC 验收通过；本 CC 已关闭。该次 UI 变更没有触及 Runtime 逻辑、知识内容、历史数据或业务功能。

## 2. L1 自动化验证

### 受影响 Runtime 组件测试

在 `odoo18e_llm` 上升级模块并运行 `TestWdAgentRuntimeKnowledge`：**14 项通过，进程退出码 0**。覆盖四种模式、手选 Skill、旧 Mapping ID 非阻断处理、关联 Mapping 去重、Auto 对停用/未发布 Skill 关联 Mapping 的独立发现、订单兼容回退、权限筛选、Manifest 和 Conversation 续调路径。

执行命令：

```bash
docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' run --rm --no-deps odoo \
  -d odoo18e_llm -u wd_agent --test-enable \
  --test-tags /wd_agent:TestWdAgentRuntimeKnowledge \
  --stop-after-init --http-port=8092
```

### 模块全量回归

另行运行整个 `wd_agent` 测试集，共 75 项：**3 FAIL、7 ERROR，退出码 1**。失败均发生在本 CC 未修改的测试/组件：

| 分类 | 记录的失败 | 实际表现 |
|---|---|---|
| Knowledge Catalog 既有迁移夹具/数据库状态 | `test_static_migration_is_exact_idempotent_and_reports_conflicts` | 测试期望导入/跳过合计 11，实际为 6；迁移报告已有 5 项冲突。 |
| Python Worker 环境限制 | 2 项脚本执行测试 FAIL、2 项 Worker 隔离/资源测试 ERROR | Docker Odoo 测试环境返回 `script_sandbox_unavailable`；相关失败涉及 Worker 能力，不属于本 CC 变更。 |
| 测试数据库/夹具约束 | 5 项 View / Local Result / Projection 测试 ERROR | 创建 `res.partner` 夹具时违反现有 `autopost_bills NOT NULL` 约束，依赖测试未到达被测功能。 |

没有为这些非本 CC 问题修改代码或扩大范围。全量回归不是全绿；这与受影响 Runtime Knowledge 测试的通过结果分开记录。

全量测试命令：

```bash
docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' run --rm --no-deps odoo \
  -d odoo18e_llm -u wd_agent --test-enable --test-tags /wd_agent \
  --stop-after-init --http-port=8092
```

### 静态检查

- `python3 -m py_compile`：Runtime 与受影响 Python 测试文件通过。
- `node --check`：Composer JavaScript 通过。
- `lxml` 解析 Composer XML 模板：通过。

## 3. L2 Odoo UI / 组件集成验证

使用已认证的真实 Odoo 浏览器会话，连接本地 Docker Odoo（HTTP 端口 `8070`）。初次模块升级通过定向测试命令完成；最终收尾通过运行中 Odoo Apps 界面更新模块清单并点击 `Upgrade`。

1. 打开 Agent Composer，确认四种选择模式仍存在。
2. 选择 Manual 与 Auto + Manual：候选列表仅显示现有五个 Skill：Inbound Order、Outbound Order、Package、Project、Stock；没有 Mapping 项，也不再在 Skill 名称后重复显示 `Skill` 类型标签。
3. 选择 All：界面不显示逐项 Mapping 复选框；模式本身负责加载可用 Skill 及其关联 Mapping。
4. 将界面恢复为 Auto；未创建或发送任务。
5. 打开管理员 Knowledge Catalog：现有 11 个文档（6 Mapping、5 Skill）仍可查看；打开 Inbound Order Skill 表单，确认 `Related Business Mappings` 及发布版本/版本历史界面仍在。
6. UI 操作只读，没有更改 Catalog 内容、Skill/Mapping 关联或业务数据。

最终界面截图：

- 标签清理前（显示重复类型标签）：[manual-skills-only-before-label-cleanup.png](../../prototype/evidence/CC_Business_Skill_Knowledge_Selection/manual-skills-only-before-label-cleanup.png)
- 普通 Agent Composer 的 Skill-only 选择（无重复类型标签）：[manual-skills-only-final.png](../../prototype/evidence/CC_Business_Skill_Knowledge_Selection/manual-skills-only-final.png)
- 管理员 Catalog 的 Mapping 关联和版本界面：[admin-skill-mapping-version.png](../../prototype/evidence/CC_Business_Skill_Knowledge_Selection/admin-skill-mapping-version.png)

## 4. 验收映射

| CC 要求 | 结果 | 证据 |
|---|---|---|
| 普通用户仅选择 Skill | 通过 | Composer ORM domain、模板及真实 UI。 |
| Manual 仅加载手选 Skill 与其关联 Mapping | 通过 | 14 项 Runtime Knowledge 测试中的 Skill-only / 关联加载覆盖。 |
| Auto + Manual 合并且去重 | 通过 | 对应 Runtime 测试及 Manifest 来源检查。 |
| Auto 保留孤立/无可用 Skill 关联 Mapping 的发现能力 | 通过 | 停用、未发布关联 Skill fallback 测试；Mapping 可用性仍受自身权限、active 和发布状态限制。 |
| All 加载全部可用 Skill 及关联 Mapping | 通过 | All 测试与 Composer UI；孤立 Mapping 不直接加载。 |
| Manifest、权限、Catalog、版本及 Conversation 机制保留 | 通过（本 CC 影响范围） | 关联 Runtime 测试；管理员 Catalog 真实 UI。 |
| 不调用 LLM、不执行 PVT | 通过 | 本次仅执行自动化测试和 UI/组件集成验证。 |

## 5. 服务及已知事项

- Docker Odoo 在验证结束后已恢复为运行状态；浏览器可打开 Agent UI。`/odoo` 路由返回正常重定向（HTTP 303）。
- 模块全量测试有 3 FAIL / 7 ERROR，详见第 2 节；不得将全量测试表述为全部通过。
- 本 CC 的 L1 相关测试和 L2 UI/组件集成检查已完成；最终用户验收通过，CC 已关闭。
- Docker Odoo 经本次升级后仍在运行，`http://127.0.0.1:8070/odoo` 返回 HTTP 303 正常重定向。近期日志只有已记录的 `column.filter.field.info has no table` Registry 错误；没有发现本次前端变更相关异常。
- 本 CC 相关文件已单独暂存并提交、推送；其他历史未提交/未跟踪文件未纳入。

## 7. 用户收尾验收

- 用户确认 CC-BUSINESS-SKILL-KNOWLEDGE-SELECTION 验收通过，并要求移除 Composer 中重复的 Skill 类型标签。
- 完成 XML 中标签移除、模块版本升至 `18.0.1.0.21`，通过 Odoo Apps UI 升级后在真实 Agent Composer 的 Manual 模式检查五项 Skill 名称；名称后无重复 `Skill` 标签，Mapping 项仍不可见。
- 最终界面证据：[manual-skills-only-final.png](../../prototype/evidence/CC_Business_Skill_Knowledge_Selection/manual-skills-only-final.png)。检查后将临时 Composer 模式恢复为 Auto，没有发送任务或修改对话内容。
- 全量回归测试的 3 FAIL / 7 ERROR 及其根因记录保持不变，没有重新运行全量测试，也没有修复无关失败。
- **最终验收：通过；CC：关闭。** 未调用 LLM、未执行 PVT、未扩大范围。
