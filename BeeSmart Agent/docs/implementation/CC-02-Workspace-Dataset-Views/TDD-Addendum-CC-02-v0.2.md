# BeeSmart Agent TDD Addendum — CC-02 v0.2

状态：实现映射增补，2026-12-16。本文与冻结 CC-02 v0.2 对照，不新增 Runtime 组件或权限模型。

## 执行及结果交付契约

```text
当前 Odoo 用户
  → `_check_agent_capability("agent.use")`
  → 现有 Object Access 与当前用户 ORM/ACL/Record Rules
  → `search_records(result_mode="local", columns=...)`
  → 稳定分页、完整字段投影和 Dataset 持久化
  → （可选）现有 `transform_result` / `execute_local_script`
  → `create_dataset_view(result_ref=...)`
  → owner/run/TTL/schema 校验
  → 固定 `wd.agent.result.row` + Header domain/context
  → 显式绑定 List/Search View 的专属只读 Window Action
```

### 技术实现映射

- Runtime 工具定义与 Dispatcher：`wd_agent/models/agent_runtime.py`。旧的 `create_model_view` 与 `create_recordset_view` 不暴露；旧调用失败关闭。
- 查询与完整物化：沿用 `search_records` 的 local projection/page 写入机制，不引入额外行数门槛；物化失败不产生可被当作完整交付的 Dataset 引用。
- Dataset 存储与 ACL：`wd_agent/models/result_set.py`。直接用户 CRUD 受 ACL、模型校验和 owner 约束；受控内部转换/清理路径保留。
- View/Action 构造及迁移：`wd_agent/models/view_generator.py`。固定结果模型、显式 View/Search View ID、Header domain/context；`.45` post-migrate 处理已登记旧资源并保留旧 Action 的失效标识。
- 原生 Action/RPC 保护：`wd_agent/controllers/agent_action_security.py`；default view 隔离：`wd_agent/models/ir_ui_view.py`。
- 外部依赖：真实 HVR 使用当前模型路由 gpt-6-luna；TV03 的 execute_local_script 因本地 Worker/Sandbox 不可用而失败，细节见独立任务报告。

## 事务和迁移边界

升级在本地 `odoo18e_llm` 运行 Odoo 模块迁移。迁移仅针对 Header 的精确 `resource_refs_json`、Agent 资源标记和引用完整性可证明的 13 项历史 Action/View：停用 13 个直接业务模型 View，保留 13 个 Action tombstone；不改业务模型数据、菜单、普通业务 View、ACL、Record Rules、用户/组成员。无法确认来源的 27 个 Agent 前缀 Action 不自动迁移并由既有安全路径阻断。更新前机器可读快照保留用于核查/恢复分析。

## 实际验证差异

L1/L2 验证通过。TV01–TV03 首轮在普通用户 B 会话执行；之后用户明确要求用普通用户 A 在独立 Thread 重跑 TV01/TV02。TV01 重跑仍因 Runtime `odoo_source_field_read` / `AgentObjectAccessError` 未交付关联出库单号；TV02 重跑在首次 Responses 流遭 `RemoteProtocolError`，无 Function 调用。普通用户 A 直接读取 B 的 Dataset Header/Row 与 Agent Action 均由 owner 检查拒绝；原生 Action 686 仍呈现标准出库业务列表。TV03 的 Local Python sandbox 首轮失败、后续用户修订分类筛选已单独记录。详见 HVR 与 TV01/TV02 独立重跑报告。
