# IP-CC-02 Acceptance Test Record (ATR)

| 属性 | 内容 |
|---|---|
| 状态 | L1 PASS；L2 PASS |
| 日期 | 2026-12-11 |
| 产品版本 | `wd_agent` 18.0.1.0.30 |
| 环境 | 本地 Docker Odoo 18 CE / Ubuntu 24 / Python 3.11，数据库 `odoo18e_llm`（非生产） |
| 真实 LLM | 未调用 |

## 1. 验收追溯

| 验收点 | 结果 | 证据/说明 |
|---|---|---|
| API 授权记录只含注册 API Code 与 Enabled；缺省拒绝、唯一性、未知 Code 拒绝 | PASS | `test_access_record_is_default_deny_registered_only_and_unique` |
| 仅管理员可读取/维护 API 授权配置 | PASS | 系统管理员在真实 List/Form 完成查看、新建、保存和启停；`test_admin_only_configuration_acl` 验证普通用户 ORM 读写拒绝；菜单及 Action 限于 `base.group_system` |
| Function 仅为已启用注册 API 暴露；禁用只移除自身 Function | PASS | `test_enabled_function_is_exposed_and_disabling_it_preserves_other_functions` |
| Function Schema 独立，缺参、错类型、额外参数在处理器前拒绝 | PASS | `test_schema_and_registration_reject_before_handler` |
| API Object binding 拒绝先于处理器，包括管理员身份 | PASS | `test_agent_partner_or_country_denial_is_before_method_execution` |
| 当前用户 Model ACL 拒绝先于处理器 | PASS | `test_current_user_acl_denial_is_before_method_execution` |
| Record Rules 仅由实际 ORM 查询处理，不作额外预查询 | PASS | 联系人规则过滤到空结果；国家规则过滤或 ORM 拒绝，均允许处理器已启动 |
| 只读 `partner.lookup_address` 结果及无匹配语义 | PASS | `test_old_function_list_is_rechecked_after_disable_and_restore`、`test_missing_contact_returns_empty_object_and_method_is_gated_for_direct_rpc` |
| 直接调用测试 Model Method 不能绕过 API Enabled/Object/ACL 检查 | PASS | 同上；禁用后直调返回 `business_api_disabled` |
| ORM Service / Model Method Savepoint 回滚及请求可继续 | PASS | `test_orm_service_and_http_stub_are_fixed_and_savepoint_rolls_back` |
| HTTP Stub 固定目标，不接受 URL 覆盖、不发起网络请求 | PASS | 同上 |
| 已构造的旧 Function 清单不能绕过后续 API 撤销 | PASS | `test_old_function_list_is_rechecked_after_disable_and_restore` |
| 诊断日志不记录地址参数值或结果值 | PASS | `test_function_schema_and_api_logs_do_not_include_address_values` |
| IP-CC-01 Object Access 回归 | PASS | 最终组合命令中 `TestWdAgentObjectAccess` 9 项通过 |
| Odoo List/Form、菜单父级/顺序、UI 保存及 UI 下禁用确认 | PASS | 内置浏览器实际访问 `Configuration → Agent Security`；截图记录两个同级项、列表、默认关闭、启用和恢复关闭；真实保存后 Runtime Function 状态另以 Odoo Shell 确认 |
| 独立已提交事务/新 cursor 撤权后 dispatch 检查 | PASS | [L2 证据记录](evidence/ip-cc-02-business-api-access/IP-CC-02-L2-cross-cursor.md)：提交 Enabled 后新 cursor dispatch 成功；提交 Disabled 后新 cursor 收到 `business_api_disabled`；测试 finally 恢复原始授权状态 |

UI 截图及逐项结果见 [L2 证据索引](evidence/ip-cc-02-business-api-access/INDEX.md)。管理员通过真实浏览器完成 UI 操作；普通用户拒绝依 Odoo `base.group_system` 菜单/Action 与 ACL 规则，并由 `with_user` ORM 读写拒绝测试验证，没有另开第二个普通用户浏览器会话。

## 2. 最终自动化验收

最终回归日志为 [IP-CC-02-L1-final-regression.log](evidence/ip-cc-02-business-api-access/IP-CC-02-L1-final-regression.log)：

- `wd_agent_api_test`：12 项通过。
- `wd_agent` 的 `TestWdAgentObjectAccess`：9 项通过。
- 组合结果：21 项，0 failed，0 error。
- 模块升级及测试针对现有非生产 `odoo18e_llm` 数据库执行；未调用 LLM。

完整测试尝试及早期失败日志见同目录 `IP-CC-02-L1-*.log`。首次全量回归为 108 项，3 failed、9 error；其中暴露了测试夹具遗漏/断言问题，并遇到已有数据库与全量测试前置条件不一致（知识迁移数据数量、本地 Worker 镜像缺失、`res.partner.autopost_bills` 列约束不一致、旧 Object Access/知识测试数据冲突）。后续 CC-02 范围内可复现的测试问题已修正并由最终 21 项定向组合回归覆盖；未修复无关历史故障。

## 3. 当前结论

授权决策、真实 ORM Record Rule、Savepoint、参数契约、独立事务撤权与隔离边界的自动化、Odoo 集成和管理员真实 UI 验收均通过。普通用户未另开浏览器会话；其菜单/Action 受系统管理员组限制，ORM 读写拒绝已由 Odoo ACL 测试验证。实施验收证据已提交，等待用户最终验收/关闭；不执行 CC-03/04。
