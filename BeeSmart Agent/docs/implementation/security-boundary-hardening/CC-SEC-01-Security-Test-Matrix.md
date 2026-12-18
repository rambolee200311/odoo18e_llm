# CC-SEC-01 — 安全测试矩阵与证据索引

状态定义：**PASS** = 对契约场景有直接、可核实的测试；**PARTIAL** = 有相邻/单层测试，但没有覆盖契约要求的全部入口或时序；**NOT TESTED** = 没有执行契约要求的实际验证。代码审查本身不计为运行测试。任何 NOT TESTED 都不计 PASS。

## 结果总览

| 系列 | PASS | PARTIAL | NOT TESTED | 说明 |
|---|---|---|---|---|
| API-01…18 | 16 | 2 | 0 | API 授权、普通 ERP RPC 与授权后 in-flight 撤权用例通过；Provider 实际安装/卸载/重装及多 Worker 生命周期仍 PARTIAL。 |
| ARG-01…08 | 8 | 0 | 0 | Registry 与 Dispatcher 标量 Schema 定向测试。 |
| WS-01…15 | 9 | 6 | 0 | 已验证移除次级公司成员后旧 Dataset 拒绝；新增关闭开关后既有 Dataset 拒绝和现存来源撤权证据，WS-13 不再单列为未测。其它输出入口保留 PARTIAL。 |
| HIST-01…08 | 3 | 5 | 0 | 已按批准决策将 HIST-03 历史可读性和 HIST-06 新任务 Conversation 隔离评为 PASS；HIST-07 拒绝历史 Container citation，HIST-08 Runtime 文本输出通过。外部 Provider 文件留存和其它附件组合仍 PARTIAL。 |
| PATH-01…14 | 4 | 9 | 1 | 已完成 Local Worker Odoo Run 端到端、两 Worker Object Access 撤权、API in-flight 及 Responses 等待撤权用例；Provider 多 Worker 生命周期仍未测。 |

当前总计：**40 PASS / 22 PARTIAL / 1 NOT TESTED（共 63 项）**。按用户批准的历史访问决策和 r47 实际证据重新评估 HIST-03、HIST-06、WS-13；没有将未执行的部署生命周期验证计为通过。PARTIAL 与 NOT TESTED 均不计入 PASS。

### CC-SEC-01 核心权限边界补充验收（r47）

| 目标 | 状态 | 复用/新增证据 |
|---|---|---|
| 未授权 Function 与 Business API | PASS | `test_function_exposure_and_dispatch_apply_the_live_capability`、旧 Function 新鲜 Dispatch、`test_agent_capability_revoked_while_responses_waits_blocks_returned_function`、API 授权组与 JSON-RPC 用例。 |
| Object Access Rights 与数据输出 | PASS | 既有 Dataset 来源撤权、Record/字段权限/公司范围用例和双 HTTP Worker Object Access 撤权日志；新增关闭后拒绝已有 Workspace Dataset。 |
| 原生 ACL、字段权限、Record Rules | PASS | WS-03/04、投影关系/Record Rule 拒绝和当前用户 ORM 读取测试。 |
| 身份、Context 和资源引用伪造 | PASS | `/wd_agent/send` 会话身份、伪造公司/Context、Owner/Run/TTL 引用、API 标量 Schema 拒绝测试。 |
| 历史/Worker/替代路径 | PASS | 新增 `test_new_run_does_not_replay_history_or_old_attachments_to_provider`；同一 Thread 新任务使用新 Conversation，仅上传本条消息附件；既有 Worker 每页 Header/TTL 和来源授权检查用例继续运行。 |
| 撤权后新操作 | PASS | Object/Capability/API 新鲜授权与 Responses 等待期间 `agent.use` 撤权测试。 |
| 两个独立开关 | PASS | 新增 Hosted CI/Workspace 独立组合、缺失参数默认关闭、Dispatch/Responses/文件边界拒绝、系统管理员字段权限及既有 Dataset 关闭后拒绝回归。 |

补充用例纳入完整 Odoo 定向套件，最终执行器汇总为 **132 tests，0 failed，0 error**；原始日志为 `evidence/2026-12-18/ATR-RUN-r47-ccsec01-final.log`。WS-13 同事务“授权读取后撤销 ACL，再读取同一 Dataset”回归包含首次授权读取正向断言和撤权后拒绝断言。

## Business API（API）

| ID | 状态 | 证据 / 限制 |
|---|---|---|
| API-01 | PASS | Capability Resolver 的 Function 暴露及 Dispatch 拒绝；`test_agent_capabilities.py`。 |
| API-02 | PASS | 空授权组 fail-closed；`test_enabled_legacy_api_with_empty_group_set_remains_denied`。 |
| API-03 | PASS | 显式组授权正常暴露/调用；`test_api_authorization_uses_explicit_group_union_and_agent_capability`。 |
| API-04 | PASS | 多组并集正反测试，同上。 |
| API-05 | PASS | Odoo implied-group 生效测试；`test_api_authorized_group_can_be_inherited_through_odoo_group_implication`。 |
| API-06 | PASS | Enabled 但空组保持拒绝且不回填，旧 API 测试。 |
| API-07 | PASS | 已取出的旧 Function 在禁用/撤权后重新检查；`test_old_function_list_is_rechecked_after_disable_and_restore`。 |
| API-08 | PASS | 注册表固定 Function/Adapter/Schema 拒绝测试；`test_schema_and_registration_reject_before_handler` 及注册校验测试。 |
| API-09 | PASS | JSON-RPC `/web/dataset/call_kw` 对 `_agent_api_lookup_address` 返回拒绝且数据计数不变；`TestBusinessAPIPrivateAdapterHttp`。 |
| API-10 | PASS | `test_api_configuration_never_gates_ordinary_odoo_business_rpc` 通过 HttpCase 在 API Disabled 及 Enabled 但无调用组时读取普通 Odoo 联系人；Agent API 设置不改变原 ACL 路径。 |
| API-11 | PASS | 固定私有 Adapter/ORM Handler 及正常业务方法路径测试。 |
| API-12 | PARTIAL | API Access 管理 ACL 与受保护配置模型 ACL 单测；未对每种 HTTP/RPC/Function 写入路径分别做攻击测试。 |
| API-13 | PASS | Controlled sudo 对越权记录/字段和副作用做正反测试。 |
| API-14 | PASS | 当前用户 ORM ACL/Record Rule 过滤及拒绝测试。 |
| API-15 | PASS | 合约限定的 sudo 读取/写入范围和非授权用户拒绝测试。 |
| API-16 | PASS | 固定 HTTP Stub 与 scope check、拒绝副作用测试；未连接外部 Provider。 |
| API-17 | PARTIAL | Provider uninstall hook 在测试中确认禁用、清空组和批准版本；实际 install/uninstall/reinstall/restart 多 Worker 周期未测。 |
| API-18 | PASS | 安全契约版本变化未批准时拒绝，管理员批准后再调用。 |

## 参数 Schema（ARG）

| ID | 状态 | 证据 |
|---|---|---|
| ARG-01 | PASS | Registry 根 Schema 结构/关键字及 `additionalProperties` 校验。 |
| ARG-02 | PASS | object/array/null、引用/组合/未知关键字拒绝。 |
| ARG-03 | PASS | Dispatcher 缺字段、额外字段和非 object 输入拒绝。 |
| ARG-04 | PASS | bool 不可伪装 integer/number；类型严格。 |
| ARG-05 | PASS | NaN/Infinity 和 enum 错值拒绝。 |
| ARG-06 | PASS | 未完整支持的嵌套 Schema 注册时拒绝；无 Handler 调用。 |
| ARG-07 | PASS | 未声明身份、Context、公司、模型/方法等参数作为额外字段拒绝。 |
| ARG-08 | PASS | Registry 与 Dispatcher 对支持标量集合一致校验。 |

## Workspace（WS）

| ID | 状态 | 证据 / 限制 |
|---|---|---|
| WS-01 | PARTIAL | Capability 新 Cursor 撤权测试与旧 Dataset 访问拒绝；所有 URL/Run Key/Action 组合未覆盖。 |
| WS-02 | PASS | Object grant 撤销后 Header/Row 不再返回数据；来源清单回归及真实双 Cursor 用例。 |
| WS-03 | PASS | `test_acl_revocation_after_dataset_materialization_blocks_old_result` 在物化 `ir.sequence` Dataset 后撤销有效 Read ACL，再通过已有 Row 读取入口验证不返回值。 |
| WS-04 | PASS | `test_field_group_revocation_after_dataset_materialization_blocks_old_column` 在物化带 `base.group_erp_manager` 字段的 Dataset 后移除字段组，再读旧 Row 被拒。 |
| WS-05 | PARTIAL | 当前 Record Rule 投影拒绝及错误上下文测试通过；物化后变更 Rule 并覆盖所有输出入口未做。 |
| WS-06 | PARTIAL | Many2one 目标读取/Record Rule 与关系清单测试通过；One2many/Many2many 及每种入口未全测。 |
| WS-07 | PASS | `test_forged_stale_company_context_blocks_materialized_dataset` 拒绝伪造 `allowed_company_ids`；`test_removing_secondary_company_membership_blocks_old_dataset` 创建第二公司、物化后移除成员并拒绝读取旧 Dataset。 |
| WS-08 | PASS | 有效授权下 Dataset 正常查询、投影和访问的正向测试。 |
| WS-09 | PARTIAL | Transform/Worker 衍生 Dataset 继承来源清单且撤权拒绝；Export/Action/全部派生类型未全覆盖。 |
| WS-10 | PARTIAL | Owner、Run、TTL、resource ref 与 RPC/Action 路径有既有回归；伪造全部身份/Context 组合未覆盖。 |
| WS-11 | PASS | 缺失/畸形/未知 Manifest fail-closed。 |
| WS-12 | PASS | Dataset Row 只读、Owner 隔离及 Action/RPC 读取路径有自动化回归。 |
| WS-13 | PASS | `_check_source_authorization` 在 Header/Row 读取入口逐次执行当前授权；`test_acl_revocation_after_dataset_materialization_blocks_old_result` 先在同一事务成功读取，再撤销 ACL 并确认同一 Dataset 复读被拒；`test_existing_dataset_is_denied_after_workspace_switch_is_disabled` 证明开关关闭后既有 Dataset 被拒。基于同一服务端出口复用证据，不机械重复测试等价 API。 |
| WS-14 | PASS | `test_empty_local_dataset_keeps_source_and_field_authorization_requirements` 验证零行结果仍记录来源模型及字段路径并执行授权检查。 |
| WS-15 | PARTIAL | Worker 结果引用限定、无源凭据、网络/文件边界和真实隔离执行有测试；未覆盖所有伪造 IPC/RPC 场景。 |

## 历史数据与替代访问（HIST）

| ID | 状态 | 证据 / 限制 |
|---|---|---|
| HIST-01 | PARTIAL | `test_send_http_uses_authenticated_user_and_rejects_spoofed_thread_owner` 证明 `/wd_agent/send` 不能用伪造 uid/company/context 访问他人 Thread，Runtime 未调用且消息数不变；附件 RPC 亦被拒绝（见 HIST-04）。Message、Function Result、上下文各自的 ORM/RPC/Controller 全路径未覆盖。 |
| HIST-02 | PARTIAL | `agent.use` 对新执行的 Capability 检查已测；Owner 撤权后自身历史只读语义未完成验证。 |
| HIST-03 | PASS | 用户已明确：合法交付的历史正文和附件由原用户继续查看，不追溯撤权、动态脱敏或清理。`test_history_message_retains_previously_delivered_value_after_source_grant_revoke` 确认历史正文/context 可读；`test_new_run_does_not_replay_history_or_old_attachments_to_provider` 确认这些数据不自动进入新 Provider Run。其它历史消息呈现形式仍由现有 Odoo ACL 控制。 |
| HIST-04 | PARTIAL | `test_private_thread_attachment_blocks_cross_user_http_and_rpc` 验证跨用户 `/web/content` 不可读、`/web/image` 只返回通用占位图且不含附件秘密内容、附件 RPC 拒绝；所有者仍可按现有历史权限下载自己的附件。尚未验证原所有者撤权后的下载/预览零字节语义。 |
| HIST-05 | PARTIAL | `test_worker_page_rejects_header_expired_after_worker_resolution` 验证 Worker 已解析 Header 后 TTL 到期，下一次 Dataset IPC 分页经当前 Owner/Run/TTL 重查被拒，0 行返回；直接 Header/Row 过期拒绝另有测试。此前发现 `_dataset_page` 仅用 Worker 启动时缓存的 Header、未重查 TTL，已在 `local_script_executor.py::_dataset_page` 增加每页 Header 解析并回归通过。Workspace 不存在独立文件对象；历史附件、所有 HTTP/Action/Export 与 Provider 旧文件路径仍未全测。 |
| HIST-06 | PASS | `test_revoked_capability_blocks_reuse_of_existing_provider_conversation` 验证撤销 `agent.use` 后在 SDK 初始化前拒绝；新增 follow-up Runtime 用例验证新任务即使 Thread 持有旧 Conversation ID 也创建新 Conversation。不会自动重放旧 Function 输出；不推断或控制 Provider 的远端历史留存。 |
| HIST-07 | PARTIAL | `_download_output_files(..., allowed_container_ids=...)` 与 `test_hosted_ci_rejects_historical_container_file_citations` 验证旧 Container citation 不触发 Provider retrieve，而当前 Run Container 可读取。未覆盖来源撤权/Run 过期的完整 Runtime 到附件交付路径；Provider 远端留存不能由本地 Stub 证明。 |
| HIST-08 | PASS | `test_hist08_plain_action_and_url_text_is_not_executed` 经 Fake Responses 在真实 Runtime Run 输出 URL 与 `/odoo/action-*` 字符串；`action_url` 为空、Action/Dataset 数量不变。真实 Action 入口另由 `test_native_action_load_direct_url_rpc_and_dataset_owner_paths` 验证授权。 |

## HTTP/RPC/Export/Worker/并发（PATH）

| ID | 状态 | 证据 / 限制 |
|---|---|---|
| PATH-01 | PARTIAL | `test_send_http_uses_authenticated_user_and_rejects_spoofed_thread_owner` 以登录会话身份提交伪造 uid/user_id/company/business_context 和他人 thread_id；请求未进入 Runtime、没有新增 Message。没有逐一覆盖自有 Thread 上各类伪造公司/上下文组合。 |
| PATH-02 | PASS | 实际 JSON-RPC `call_kw` 私有 Adapter 拒绝，Handler 和业务计数无变化。 |
| PATH-03 | PASS | `test_api_configuration_never_gates_ordinary_odoo_business_rpc` 在 API Disabled 及 Enabled-but-unauthorized 状态下通过普通 `res.partner.search_read`，结果一致。 |
| PATH-04 | PARTIAL | Action Load、直接 URL SPA 路径、Dataset RPC/Owner 有 L1/L2 回归；新来源清单授权未在每个入口均通过完整撤权矩阵。 |
| PATH-05 | PARTIAL | `test_dataset_csv_and_xlsx_export_recheck_revoked_source_access` 证明授权时 CSV 含记录，撤销 Agent Read 后 CSV/XLSX 拒绝且不含秘密值，`export_data` JSON-RPC 被拒；未覆盖所有原生导出入口及失败文件零字节核查。 |
| PATH-06 | PARTIAL | `test_hosted_ci_export_upload_contains_only_authorized_orm_rows` 用 Fake Files 实际捕获上传字节，确认只含当前用户 ORM 授权行；撤销 Agent Read 后无第二次上传。没有覆盖所有来源/旧 Dataset ID、Container 创建组合。 |
| PATH-07 | PARTIAL | `test_hosted_ci_output_text_does_not_open_arbitrary_paths_or_urls` 注入 sandbox/file/http URL 及伪造引用，确认不调用 Provider 文件 retrieve；未覆盖所有旧 File/Container 引用和 Function Result 组合。 |
| PATH-08 | PASS | `test_run_turn_executes_real_worker_and_cannot_read_another_owners_dataset` 从 Odoo `run_turn` 经 Fake Responses 调用真实 Rootless Podman Worker，拒绝另一 Owner ref 并生成隔离结果；`test_worker_cannot_read_application_config_write_files_or_use_network` 验证只读、网络、凭据和资源边界。未调用真实 LLM。 |
| PATH-09 | PARTIAL | 两个 Odoo HTTP Worker（PID 9、10）对同一 Object Read grant：撤权前 30/30 读取 synthetic token；撤权提交后 40/40 拒绝且无 token。API/Capability 的双 Worker 一致性尚未验证。证据 `ATR-RUN-r28-multiworker-*.log`。 |
| PATH-10 | NOT TESTED | `test_contract_change_and_provider_uninstall_clear_approval_and_groups` 只验证事务内 uninstall hook；未执行模块真实安装→卸载→重装→Odoo 重启及 stale Worker 收敛。 |
| PATH-11 | PARTIAL | Object/Capability、Dataset 来源及 Business API 均有新 Cursor 撤权测试；Business API 用例还证明旧 Repeatable Read 快照仍允许旧判断，但 fresh check 拒绝。真实多 Worker 提交/撤权传播时序仍未证明。 |
| PATH-12 | PASS | `test_authorized_inflight_api_may_complete_after_later_revocation` 在 API fresh authorization 后撤权；已在途 Handler 完成，后续新请求按新状态拒绝且无额外副作用。 |
| PATH-13 | PARTIAL | `test_agent_capability_revoked_while_responses_waits_blocks_returned_function` 在 Fake Responses 等待期间撤销 `agent.use`，旧 Function Call 经 fresh Dispatch 被拒绝且未生成 Dataset。其他授权层在等待期间撤销的组合尚未覆盖。 |
| PATH-14 | PARTIAL | API schema/log 不含业务值及投影异常 redaction 用例通过；所有失败日志和凭据/参数类型未全量攻击验证。 |

## 关键源码索引

- Fresh cursor 与统一授权入口：`wd_agent/models/agent_access.py::_run_fresh_authorization_check`、`_check_agent_capability_fresh`、`_check_model_operation_fresh`。
- API 统一暴露/Dispatch：`wd_agent/models/business_api_access.py::_enabled_descriptors_fresh`、`_check_api_access_fresh`、`_require_api_caller_authorization`、`_dispatch_function`。
- Schema 与固定 Adapter：`wd_agent/models/business_api_registry.py::_validate_parameter_schema`、`register_business_api`。
- Dataset 源清单校验：`wd_agent/models/result_set.py::_check_source_authorization`。
- 运行期查询及导出：`wd_agent/models/agent_runtime.py::_search_records`、`_export_records`。
- Worker 输入和派生清单：`wd_agent/models/local_script_executor.py::_dataset_page`、`_start_result`。

## 安全结论

本地 `odoo18e_llm` 最新定向完整套件为 **132 tests，0 failed、0 error**（r47）。r39 及更早运行作为历史结果保留；r40-r44、r46 的中间失败输出也归档，不作为 PASS；r45 为阶段性通过。两个 Odoo Worker Object Access 撤权、Local Worker Odoo Run、历史消息保留/新任务隔离和两个能力开关均有直接证据。矩阵现为 **40 PASS / 22 PARTIAL / 1 NOT TESTED**；剩余项详列于相应矩阵行，不属于本轮批准核心边界的未验证替代授权机制。关闭评审意见见 `CC-SEC-01-Final-Acceptance-Report.md`。
