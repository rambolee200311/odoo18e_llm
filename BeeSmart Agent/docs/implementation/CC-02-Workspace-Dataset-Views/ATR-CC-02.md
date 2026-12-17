# ATR — CC-02 定向 L1/L2 与历史回归报告

## 结论

**CC-02 范围的 L1/L2 验收通过；真实 HVR 已执行并留下部分交付/权限前置失败。** 本次定向套件选中 166 项，CC-02 相关测试均通过；另有 1 项已知且不属于 CC-02 的 Knowledge Catalog 静态迁移测试失败，0 项错误。该失败保留原始状态，不改写为通过。TV01/TV02 首轮及 TV03 首轮调用链见 HVR 与独立报告；TV03 后续由用户修订筛选范围并在独立 Thread 完成补充执行。

## 执行环境与证据

- Compose：`BeeSmart Agent/dev-env/ipcc03-l2`
- Odoo/数据库：本地 Docker / `odoo18e_llm`
- 测试 Web 端口：8092；常驻 Web 端口：8070
- 定向命令：

```sh
docker compose --env-file .env -f compose.yaml \
  -f /private/tmp/cc02-privileged-one-shot.yaml \
  run --rm --no-deps odoo -d odoo18e_llm -u wd_agent \
  --test-enable --test-tags /wd_agent --stop-after-init \
  --http-port=8092 --limit-time-real=1800 --log-level=test
```

- 完整日志：[cc02-l1-l2-run-03.log](evidence/cc02-l1-l2-run-03.log)。执行前对常见 API Key、Bearer Token、`sk-` Token 和 password assignment 模式扫描均为 0 匹配。
- 数据库迁移前快照：[legacy-resource-pre-migration.json](evidence/legacy-resource-pre-migration.json)。迁移后 ORM 只读核实：预登记 13 个 Action 均保留为失效定位记录；其 13 个直接业务模型 View 全部停用。
- 日志测试汇总：`wd_agent: 210 tests, 16.12s, 17703 queries`；其中 166 项被选中执行。最终 Odoo 测试汇总：`1 failed, 0 error(s) of 166 tests`。
- 测试容器/Worker 使用本地预载 Linux Worker Image。脚本读取 3 行/2 页并产出 3 行 Dataset 的测试实际完成；受限 Worker 子进程日志记录 `script_timeout`，相应 timeout 断言通过。

## CC-02 覆盖结果

| 契约主题 | 实际结果 |
|---|---|
| Function 仅公开 Dataset List View 路径 | 通过：`create_model_view`、`create_recordset_view` 未公开；直接 Dispatch 无副作用拒绝；View Generator 旧源模型入口拒绝。 |
| Dataset 完整物化及关系投影 | 通过：无固定总行数 cap、稳定多批投影、Many2one 路径投影、本地转换和输出 Dataset。 |
| Workspace owner/run/TTL 与引用类型 | 通过：无效、过期、跨 owner/Run、Recordset 与 Dataset 类型混用均受服务端拒绝。 |
| Dataset View 固定模型、domain 与 Action/View 绑定 | 通过：目标固定为 `wd.agent.result.row`，Action 指向其精确 List/Search View，客户端不能替换模型/domain/Action ID。 |
| UI/RPC 只读及源业务数据不变 | 通过：Dataset Header/Row 的用户直接 create/write/unlink 被 ACL/服务端保护；查询 View 无编辑、创建、删除操作及可写业务关系入口。受控转换/清理仍通过。 |
| 普通业务默认视图隔离 | 通过 L1/L2；并通过本地浏览器观察 WorldDepot > Outbound > Orders：普通业务 Action `686` 仍显示标准 Outbound Orders 列、搜索行及 `1-80 / 2785` pager。另外，普通用户 A 会话也打开原生 Action 686，标准列表及 1–80 / 2785 pager 正常；同一用户访问 B 的 Action 1490 时没有看到任何 Dataset 数据。 |
| 历史资源迁移 | 通过：13 个精确登记的旧 Action 保留为 tombstone、13 个仅由其引用的 Agent View 停用；27 个无法精确登记的 Agent 前缀 Action 未被猜测迁移并继续由 owner/action 检查失败关闭。 |

## CC-01 run-03 的 11 项历史结果核对

原始 run-03 的 `3 Fail / 8 Error` 状态保留在 [CC-01 原始日志](../CC-01-Agent-Permissions/evidence/cc01-l1-l2-run-03.log)。以下记录给出 CC-02 当前 run-03 rerun 的实际结果：

| # | 原始失败/错误 | 本次核对结果 | 归类与处置 |
|---:|---|---|---|
| 1 | `test_static_migration_is_exact_idempotent_and_reports_conflicts` — FAIL | 仍 FAIL：当前 fixture 从静态清单实际导入/跳过 6 项，断言期待 11；迁移报告另列出 5 个冲突。 | Knowledge Catalog 静态夹具/历史内容差异，不属于 CC-02；保留且不修复。 |
| 2 | `TestWdAgentKnowledgeTransfer.setUpClass` — ERROR | 当前测试类成功运行，无 `setUpClass` 错误。 | 测试夹具已在事务内兼容本地 `res_partner.autopost_bills` schema；无产品数据库 schema 更改。 |
| 3 | `test_result_reference_scope_and_script_errors_do_not_leave_partial_output` — FAIL | 当前通过。 | 本地 Worker 前置已满足；脚本失败结构化错误及无部分 Dataset 输出断言通过。 |
| 4 | `test_script_reads_local_rows_computes_result_and_generates_native_view` — FAIL | 当前通过。 | 本地 Worker 完成 Dataset→分页读取→计算→新 Dataset；本次日志记录 3 行、2 页、3 行输出。 |
| 5 | `test_worker_cannot_read_application_config_write_files_or_use_network` — ERROR | 当前通过。 | 既有 Worker 沙箱边界测试完成。 |
| 6 | `test_worker_resource_limits_and_wall_timeout` — ERROR | 当前通过。 | 当前 Worker 资源限制和 wall timeout 断言完成；日志中的 `script_timeout` 为被验证行为。 |
| 7 | `test_local_search_has_no_fixed_cap_and_returns_only_reference_metadata` — ERROR | 当前测试改为 `test_complete_local_search_has_no_total_row_cap`，通过。 | 测试名称随投影接口调整；完整物化和仅返回 Dataset 元数据断言通过。 |
| 8 | `test_relation_projection_and_multiple_refs_are_merged_deduplicated_locally` — ERROR | Many2one 关系投影当前由 `test_relation_projection_is_materialized_before_list_view_creation` 和 `test_local_projection_resolves_many2one_path_and_computes_values` 覆盖并通过。Recordset 多引用视图路线已按 CC-02 决策退役；当前不提供任意多 Dataset union/merge Function。 | 关系投影通过；旧 Recordset merge-view 验收契约由 Dataset-only 架构决策取代，旧入口拒绝测试通过。未声称存在多 Dataset 合并实现；TV04 的多 Dataset 合并仍属可选探索项。 |
| 9 | `test_complete_projection_uses_stable_pages_larger_than_one_batch` — ERROR | 当前通过。 | 大于单批的数据使用稳定分页完整投影；临时 Agent Read grant 由测试事务回滚。 |
| 10 | `test_local_projection_resolves_many2one_path_and_computes_values` — ERROR | 当前通过。 | 关联路径投影与计算断言通过。 |
| 11 | `test_materialization_failure_logs_redacted_exception_phase_and_batch_position` — ERROR | 当前通过。 | 物化异常的阶段、批次信息与脱敏断言通过；测试不要求在日志中包含异常正文。 |

## 非阻断环境日志

本地完整定向加载时仍出现既有 `Model column.filter.field.info has no table` registry ERROR 和模块字段警告；测试进程中 `wd_agent` 的 166 项中只有上表 #1 失败、0 error。这些环境/他模块加载日志保留，不在 CC-02 范围内处理。测试日志里用于唯一约束测试的 duplicate-key 日志属于预期断言，不是未处理的测试错误。

## 后续真实任务补充记录（用户修订 TV03 提示词）

首次 HVR 及后续 AWS 隔离库执行均保留为独立历史。用户将 TV03 提示词由 Sunrise 项目关联筛选修订为产品分类名称包含 Sunrise 后，在新 Thread 完成了分类范围任务：1,317 行源 Dataset、218 行计算结果 Dataset、只读 Action 1217。完整链路与 5 个 Response 的 Usage 见 [TV03B 报告](TV03B-AWS-Category-Revision-Execution-Report.md) 和 [脱敏 AWS 事件](evidence/cc02-aws-hvr-runtime-events.jsonl)。

此前项目关联范围任务因 `stock.quant.package`、`world.depot.inbound.order.actual.pallet` 无 Agent Read grant，且一次 `stock.quant` 查询触发 Odoo `AccessError` 而未交付；见 [TV03A 报告](TV03A-AWS-Project-Association-Execution-Report.md)。两次成本均为 `rate_missing`，不报告为零成本。原 166 项 L1/L2 选择集及 1 个无关失败结果没有因补充 HVR 改写；该段记录时 TV01/TV02 尚未完整，CC-02 当时为 OPEN。之后的补充交付及最终关闭另行记录。

## 用户明确要求的 TV01 / TV02 HVR 重跑

2026-12-16 本地非生产库、普通用户 A、Auto Mode 下执行，**未运行或追加 L1/L2 测试**。TV01 重跑创建 Action 1491、物化 248 行，但 `picking_Out` 关系投影仍出现 `business_data_access_denied` / `AgentObjectAccessError`，只交付四列；TV02 重跑在首次 Responses 流遭 `RemoteProtocolError`，没有 Function 调用或业务数据输出，Usage 待核实。完整链路及实际响应/成本见 [TV01 重跑报告](TV01-Rerun-20261216-Execution-Report.md) 和 [TV02 重跑报告](TV02-Rerun-20261216-Execution-Report.md)。旧首轮记录、run-03 的 1 Fail/0 Error 汇总和历史 11 项分类均未变更。该次重跑记录时 CC-02 为 OPEN；后续关闭不改变这些历史结果。

## 截至本节记录时尚未完成的项目（历史状态）

截至本节形成时，12-16 之前 TV01/TV02 的部分交付及失败均保留；12-17 新普通用户的 TV01/TV02 技术交付已完成。TV03 的本地首轮 `script_sandbox_unavailable` 和项目关联范围权限失败仍保留；用户改为“产品分类名称包含 Sunrise”后的补充任务已生成 1,317 行源 Dataset、218 行汇总 Dataset 和只读 Action 1217。第二普通用户 A 的 Header/Row read、Action owner gate、原生 Action read 均被拒绝；原生出库菜单仍正常。TV04 按契约为非阻断探索项，未执行。TV01 `o_date` 日期业务含义及 TV02 的 `quantity > 0` 过滤边界仍待用户确认；当时 CC-02 保持 OPEN。随后新增的权限清理、TV01 和用户关闭指示分别记录在后续章节。

## 2026-12-17 补充权限路径回归与 TV01/TV02

### 无适用 Read Record Rules 的原生权限语义

源码检查结论：用户具备 Odoo ACL Read 和 Agent Object Access Read 时，目标模型没有适用 Read Record Rules 不会被 Agent 额外判定为无记录权限。`agent_runtime._model_for_read` 检查 Agent 模型授权及 Odoo 模型 ACL；查询使用当前用户的 Odoo ORM；`agent_access._check_model_operation` 对关系记录以当前用户环境重新 browse，并调用 Odoo 原生 `check_access("read")`。Agent 没有自行枚举/解析/合并 `ir.rule`，没有要求逐记录授权；Record Rules 仍由 Odoo ORM 按原生语义执行。

本地 Odoo 定向自动化新增并执行 2 项：

1. `test_many2one_record_rule_denial_preserves_projection_context`：来源 `res.partner` 可读，但目标 `res.country` 记录被测试专属 Read Record Rule 拒绝；断言错误为 `business_data_access_denied`，保留 `odoo_check_access`、源字段 `country_id.name`、目标模型 `res.country` 和实际拒绝原因；失败不留下部分 Dataset。
2. `test_model_read_and_many2one_projection_allow_when_target_has_no_read_rules`：先断言测试库 `res.country` 没有 active Read Record Rules；普通内部用户具备所需 Odoo ACL 与事务内 Agent Read 后，直接 `search_records` 读取国家记录成功，且 `res.partner.country_id.name` Many2one 投影成功物化 Dataset。

两项定向测试均完成，测试进程退出码 0；本轮没有运行全量套件。执行日志：[cc02-projection-access-context-l1.log](evidence/cc02-projection-access-context-l1.log)。日志含既有 `Model column.filter.field.info has no table` 启动期 registry ERROR，与本次测试无关，未扩大处理。另完成 Python 编译检查与 `git diff --check`。

### 新普通用户 TV01/TV02 补充 HVR

| 任务 | 新 Run / Thread | UI 交付 | Responses / Function / Usage | 结果 |
|---|---|---|---|---|
| TV01 | `e98db834467b460da284a7726ce4665c` / 41503 | Action 1492；完整 Dataset 248 行；五列列表已打开；`picking_Out.name` 投影成功 | 4 / 3；Input 37,023、Cached 27,096、Output 826；27.619 s；Function 257 ms；USD 0.001924535 | 技术交付通过。出库日期来自订单 `o_date`，与 Picking 完成日期的关系未验证。 |
| TV02 | `d84d5aa04b7441ed82236e1672c8312a` / 41504 | Action 1493；完整 Dataset 968 行；七列列表已打开；产品、仓库、库位、批次 Many2one 均已投影 | 4 / 3；Input 40,326、Cached 29,400、Output 1,434；29.592 s；Function 2,937 ms；USD 0.00237645 | 技术交付通过。模型回答加入 `quantity > 0`，提示词未明确数量下限。 |

两项均以 Auto Knowledge Mode、实际模型 `gpt-6-luna` 执行，Hosted CI 0 调用/0 会话；费用为本地有效价格快照而非 Provider 账单。执行用户 UID 1629 是普通业务读取用户，不属于 `base.group_system` 或 TV-PRIVATE-SKILL-01 专项限制组。用户 A/B、其 Record Rule、权限策略及 Worker 配置均未更改。Response ID、分项 Tokens、Function Call ID/顺序、知识 Manifest 和调用链分析见 [TV01 新报告](TV01-Rerun-20261217-Execution-Report.md)、[TV02 新报告](TV02-Rerun-20261217-Execution-Report.md) 与[浏览器证据记录](evidence/cc02-tv01-tv02-rerun-20261217-ui.md)。历史失败和此前费用记录未改写。

TV01/TV02 的技术链路通过；日期语义、数量下限和业务结果仍由用户最终判断。本段形成时 CC-02 保持 OPEN；后于 2026-12-17 按用户明确指示 CLOSED。

## 2026-12-17 本地 Record Rule 清理及 TV01 新运行

按用户限定，本地 `odoo18e_llm` 中 `stock.picking`、`stock.move`、`stock.move.line` 的全部 Record Rules 删除后，ORM 核实三个模型规则数均为 0。Odoo ACL、Agent Object Read grants、用户组及其他模型规则未由该限定删除操作触及。删除前捕获配置快照见 [JSON](evidence/local-stock-record-rules-before-bulk-delete-20261217.json)；文件在删除后才从删除前捕获结果落盘，序列化顺序偏差详见独立执行报告，未将其改写为“删除前已有备份文件”。

指定用户 A（UID 1344）在 `with_user(1344)`、不使用 sudo 的 ORM 查询中读取 `stock.picking` 6,468 条、`stock.move` 21,616 条、`stock.move.line` 479,724 条；读取 `outbound.order.picking_Out.name` 成功。A 同时属于 `Access Rights` 和 TV 专项组，本次不作为最小权限普通账号的安全隔离证据。

真实 TV01 新 Run `bc36e10047264c9c922538c16bb4b189` 创建 Action 1495、完整物化 248 行，并在真实 UI 打开五列列表；详情、逐 Response Usage、费用、Record Rule 删除清单与 `outbound_order_id` 数据分布见 [独立报告](TV01-Post-Record-Rule-Cleanup-20261217-Execution-Report.md) 和 [UI 记录](evidence/cc02-tv01-tv02-rerun-20261217-ui.md)。同线程后续用户追问另外触发了 Run `09f1cf22586f44e8940ba8baca4e0706`，报告将其与 TV01 分开记载，不计为再次 TV01 验收。

248 是订单项目/日期筛选总量，不是已出库数量；直接关联 `picking_Out` 的 outgoing/done Picking 有 3 张。经 `outbound_order_id` 查到的 174 条 Picking 全为 internal 类型。数据业务关系与日期口径未裁定；本段执行记录完成时 CC-02 尚未关闭，最终状态见下方用户关闭记录。
