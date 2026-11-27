# CC-M3-06 实施历史记录（IHR）

**日期：** 2026-11-27

**状态：** 实施与冻结验收证据已提交；等待负责人验收，不自行关闭。

**数据库：** 仅使用现有开发库 `odoo18e_llm`；未创建数据库，未访问生产环境或其他业务数据库。

**冻结基线：** [M3 TDD v0.10](../design/TDD_office_engine_m3_v0.10.md)、[Implementation Plan v0.6](IMPLEMENTATION_PLAN_office_engine_m3_v0.6.md)、[CC-M3-06 v0.2](CC-M3-06_通用多根嵌套JSON数据交付_v0.2.md)。

## 1. 目标与边界

在既有 `office` 单一 Tool、Dataset Collector、Data Handoff、Responses Adapter、Hosted Code Interpreter 和 M2 Candidate 生命周期中实现通用多根数据计划。Tool 请求使用 `sources[]`，文件 envelope 使用 `roots[]`；Collector 逐根查询、分页并组装唯一 envelope，Hosted CI 执行业务计算及 XLSX 生产。

按冻结范围完成自动化回归、真实 Provider / Hosted CI 组件集成和证据报告。未执行用户界面 HVR、Accept / Finalize、Git 提交或推送；HVR-06 仍由 CC-M4-05 验收。

## 2. 实施记录

| 时间顺序 / 范围 | 实施内容 | 证据与边界 |
|---|---|---|
| 冻结契约核对 | 对齐请求 `sources[]`、文件 `roots[]`、`source_nodes[]` / `source_refs[]`、receipt v5、累计预算和旧单根兼容。核对 `action` 是显式路由依据。 | 冻结契约见 TDD v0.10 §21、Plan v0.6 §10、CC-M3-06 v0.2 §4–8。未改写冻结设计。 |
| Tool / 路由 | 扩展既有 `office` Tool 的多根导出参数。只有显式 `action=export_records` 进入 Collector；`action=edit` 即使含 `sources=null` 等 M3 可空参数仍走 M2 edit。 | `models/llm_tool.py`、`models/office_action.py`；回归 `test_explicit_edit_keeps_m2_route_even_with_nullable_export_parameters`。 |
| Collector / Handoff | 旧单根请求规范化为一个 root 后进入同一处理链；多个 root 各自执行 ORM 查询、稳定分页和显式多层关系收集，再生成一份 canonical nested JSON。Handoff 核对原 payload bytes/SHA 并把相同字节作为唯一 `dataset.json` 文件交付，不复制扁平数据。 | `services/dataset_collector.py`、`services/data_handoff.py`；自动化核对 roots、关系边、分页和 payload/file 字节摘要。 |
| Receipt / 验证 | 新 Candidate 写 receipt v5；复合来源身份和隐藏列仅用于可逐行追溯的 record projection。跨根聚合不要求身份列、不构造伪身份，验证器不重算聚合。 | `services/export_orchestrator.py`、`services/export_verification.py`；新增 v4 原文保留回归。 |
| 测试补充 | 多根/混合关系 Collector 测试使用普通 `base.group_user` 环境；再增加事务内合成 Record Rules，分别限制两个 root 模型与 relation 模型的可见记录，并以普通用户 ORM 查询作为 Oracle。 | `tests/test_export.py::test_multi_root_collects_independent_models_relations_and_composite_projection`、`test_multi_root_honors_ordinary_user_record_rules_for_roots_and_relations`；显式断言 `env.su == False`，测试清理后确认规则未持久化。 |
| 真实组件集成 | 通过正式 Tool 入口、现有 Provider Adapter 和 Hosted CI 运行合成双根及关系数据，采集 Provider request/response、CI 执行代码、dataset 文件和候选 XLSX；独立 ORM Oracle 核对。 | `evidence/CC-M3-06/provider_component_run_02/`。正式入口为 `office.mapping.tool.office(action=export_records)`，不是只调用 Collector 或直接调用 Provider。 |
| 清理核对 | Provider 容器清理完成；测试事务回滚。随后只读检查数据库及模块版本。 | [最终 ORM 后检记录](evidence/CC-M3-06/ATR-RUN-004_postrun-orm-check.txt)：M3 installed/latest 均为 `18.0.7.0.25`；合成 Partner、Category、Thread、Record Rule 数为 0；Candidate 1393 不存在。 |

## 3. 自动化与环境执行记录

最终验证命令：

```text
venv/bin/python -m py_compile office_engine/office_engine_m3/tests/test_export.py
venv/bin/python odoo-bin -c odoo.conf -d odoo18e_llm -u office_engine_m3 --http-port=0 --test-enable --test-tags /office_engine_m3 --stop-after-init --log-handler=odoo.tests:INFO --log-handler=odoo.tests.stats:INFO
```

Odoo 全局测试结果为 `0 failed, 0 error(s) of 94 tests`，与四个 M3 测试文件中 94 个 `test_` 方法相符。模块 stats 行记录 102 个计时条目；Odoo 将 4 个测试类各自的 `setUpClass` / `tearDownClass` 也纳入计时统计，因此是 94 个测试加 8 个类生命周期条目。最终原始日志见 [ATR-RUN-003](evidence/CC-M3-06/ATR-RUN-003_m3-tests-final-record-rules.log)，机器可读摘要见 [测试摘要](evidence/CC-M3-06/ATR-RUN-003_m3-tests-summary.json)。

测试日志含负向路径预期产生的 Retriever / ACL 错误日志，以及启动时既有 `Model column.filter.field.info has no table` Registry ERROR。它们没有造成 Odoo 测试 runner 失败；此处记录为运行日志观察，不归因于 CC-M3-06，也未扩大修复范围。

一次默认沙箱下的测试启动被操作系统拒绝连接本地 PostgreSQL `127.0.0.1:5555`，没有执行数据库操作。按用户既有的本地开发库授权改用项目同一测试命令访问明确指定的 `odoo18e_llm`，全套测试完成；过程中没有创建数据库。最终模块版本和回滚状态由独立只读 ORM 检查确认。

## 4. Provider / Hosted CI 组件执行顺序及结果

1. 使用正式工具入口 `office.mapping.tool.office(action=export_records)`，复用配置的 OpenAI `gpt-5.6-luna`、Responses Adapter 和 Hosted CI。
2. 仅交付合成 `res.partner` / `res.partner.category` 数据：两个 root（各 2 条根记录），一个 Many2many 关系 edge，3 条父子关系 pair；没有把独立 Oracle 期望值交给模型。
3. Collector 产出一份 `dataset.json`，1,961 bytes，SHA-256 `6cc08cb151133ac0de028af6b92904555578fd119dca3d99497ea8a479d9bd76`；实际挂载文件与 receipt payload bytes/SHA 一致。
4. Provider 返回 `completed`；1 次 Responses 请求中包含 7 次 Hosted CI 调用。Usage：input 4,465、output 1,567、reasoning 1,540、total 6,032 tokens；运行耗时 42,658 ms，远端清理状态 `completed`。
5. Candidate XLSX 为 8,873 bytes，SHA-256 `cca8e041fde69909275424eec0d555adb2cd96c36452be626a6db5aaa3026021`。Oracle 逐工作表核对 `Partners` 2 行、`Partner Categories` 3 行、`Categories` 2 行；来源身份、关系父子身份及可见字段值均匹配。
6. Candidate 的投影核验为 `VERIFIED`，现有 M2 版本结果仍为 `partially_verified` 并要求用户审阅。没有执行 Accept / Finalize，因此不把本组件集成描述成用户交付验收。

可复核材料：正式运行 [manifest](evidence/CC-M3-06/provider_component_run_02/integration_manifest.json)、[请求](evidence/CC-M3-06/provider_component_run_02/provider_requests/request_01.json)、[响应](evidence/CC-M3-06/provider_component_run_02/provider_responses/response_01.json)、[Hosted CI 执行代码与输出](evidence/CC-M3-06/provider_component_run_02/hosted_ci/execution_01.json)、[输入 dataset](evidence/CC-M3-06/provider_component_run_02/dataset.json) 和 [Candidate XLSX](evidence/CC-M3-06/provider_component_run_02/candidate_multi_root.xlsx)。请求审计未包含 Authorization、API key 或其值。

## 5. 既有能力及未执行范围

- M2 Route B、单根嵌套 JSON、原有 Candidate / Accept / Reject / Current / Finalize、权限、文件 SHA 和显式 action 路由均保持兼容；HVR-04 的 edit 路由专项回归已保留并执行。
- 用户当前 ORM 权限环境内执行多根读取，不使用 `sudo()`。本 CC 没有新增 Tool、模型、业务规划器、本地 Excel Writer、业务规则、验证类别或用户门禁。
- 没有重做已批准的多根嵌套 JSON TV，也没有实施 HVR-06。Provider 组件输出和独立 Oracle 只证明该合成任务的组件集成，不证明 Agent 自主发现和真实用户 UI 业务流程。
- 工作区在本轮开始时已有跨 M1–M4 的其他未提交改动；没有重置、暂存、提交或推送。此报告只归属 CC-M3-06 明确范围及其证据。

**实施方结论：** CC-M3-06 冻结范围内的代码、自动化回归、真实 Provider / Hosted CI 组件集成及交付报告已完成，现提交负责人验收；不自行宣布关闭，HVR-06 保持后续验收状态。
