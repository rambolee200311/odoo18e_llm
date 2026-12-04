# CC-M3-08 实施历史记录（IHR）

**日期：** 2026-12-01  
**状态：** CC-M3-08-001～007 已完成；原 HVR-06 已实际启动但未完成，等待负责人关闭评审。  
**数据库：** 仅现有开发库 `odoo18e_llm`；未新建数据库、未访问生产环境。  
**冻结契约：** [CC-M3-08 v0.1](CC-M3-08_M3本地验证机制最小消减_v0.1.md)。

## 1. 实施目标与边界

本 CC 根据负责人冻结授权，对 M3 本地输出布局和业务结果验证的强制要求作最小消减。数据仍由当前用户 ORM 按权限收集，完整分页及嵌套数据 handoff 保持不变；Hosted Code Interpreter 继续生成 Excel；Candidate 仍遵守 M2 版本、SHA 和用户确认生命周期。

本轮没有新增工具、Schema、模型、业务规则、替代性门禁或 Excel Writer；没有修改 Retriever、Collector 的业务规划职责、M2 状态机或下载机制。没有执行 Git 提交或推送。工作区其他既存修改保持原状。

## 2. 实际代码变更

| 文件 | 本 CC 的变更 | 保留边界 |
|---|---|---|
| `office_engine/office_engine_m3/services/dataset_collector.py` | `tables` 和 `verification_profile` 可为空；合法单根/多根查询不再依赖输出列布局、身份映射或 Profile 才能开始采集。旧非空提示保留并兼容。 | 继续校验实际查询、字段、Domain、关系边、ORM 可访问性；照常分页、组装来源/父子身份及 receipt。 |
| `office_engine/office_engine_m3/services/data_handoff.py` | Hosted CI 指令不再要求把 `__office_*` 身份列写入最终 XLSX；可选 `tables` 仅为呈现提示，最终内容遵从用户任务。 | `dataset.json` 仍为唯一结构化数据源；字节、SHA、挂载文件和清理流程不变。 |
| `office_engine/office_engine_m3/services/export_orchestrator.py` | 在 M2 已完成文件技术验证后，M3 投影/业务诊断差异或诊断异常记录为 `MISMATCH` / `INSUFFICIENT_EVIDENCE`，不单独将技术有效的 Candidate 标为 failed。 | M2 XLSX 可读性、附件访问、资源上限、SHA/版本绑定仍可阻断；不自动 Accept、不推进 Current。 |
| `office_engine/office_engine_m3/models/llm_thread.py` | 本 CC 仅移除 `tables`、`verification_profile` 和隐藏身份列为必需条件的指引，保留用户指定的工作簿内容及现有查询/关系计划契约。 | 该文件的当前 Git diff 还包含此前 HVR-06 工作的未提交改动；这些历史改动不归属本 CC，本报告不将其作为本 CC 变更。 |
| `office_engine/office_engine_m3/tests/test_export.py` | 覆盖空布局收集、无隐藏身份列的 Candidate 审阅、业务投影差异可审阅、旧提示兼容、多根收集及技术失败边界。 | 断言 Candidate 不自动成为 Current，既有确认生命周期不变。 |
| `office_engine/office_engine_m3/tests/test_silent_retrieval.py` | 覆盖可选布局提示、显式 `action=edit` 路由兼容及既有工具/指引边界。 | 只保留本 CC 相关断言；同文件此前工作区中的其它改动不归属本 CC。 |

`office_engine_m3/__manifest__.py` 和 `controllers/llm_thread.py` 在本轮工作区中也显示未提交修改，但不是本 CC 本轮实施内容，不纳入本 CC 变更归属。

## 3. 自动化回归经过

最终命令：

```text
./venv/bin/python -m py_compile office_engine/office_engine_m3/services/dataset_collector.py office_engine/office_engine_m3/services/data_handoff.py office_engine/office_engine_m3/services/export_orchestrator.py office_engine/office_engine_m3/models/llm_thread.py office_engine/office_engine_m3/tests/test_export.py office_engine/office_engine_m3/tests/test_silent_retrieval.py
./venv/bin/python odoo-bin -c odoo.conf -d odoo18e_llm --stop-after-init --http-port=8092 -u office_engine_m3 --test-enable --test-tags /office_engine_m3:TestM3Export,/office_engine_m3:TestSilentRetrieval --logfile=/tmp/cc-m3-08-tests-r4.log --log-level=test
```

最终 Odoo 测试结果：`0 failed, 0 error(s) of 70 tests`。模块 stats 行记为 74 个计时项；其中两个测试类的 `setUpClass` / `tearDownClass` 各计一项，和 70 个测试方法相差 4。测试进程只更新和使用 `odoo18e_llm`。

实施迭代中保留了前 3 次未通过日志：首轮 8 failures；第二轮 1 failure / 1 error；第三轮 1 failure；最终第四轮通过。失败集中在既有测试仍断言隐藏身份列/输出布局必须硬阻断以及相关夹具、断言与新冻结契约未对齐。修正的是测试适配和本 CC 实现，不降低冻结验收标准。四份原始日志见 [证据目录](evidence/CC-M3-08/)。

## 4. HVR-06 执行与边界

CC-M3-08-001～007 通过后，按冻结 M4-05 路径通过 Odoo UI 和真实 OpenAI `gpt-5.6-luna` 执行 HVR-06。新 Thread 为 `llm.thread_4655`，使用 Administrator、`odoo_record_retriever` 与 `office`。Agent 对“测试项目”提出业务澄清；用户确认只统计 HOYMILES 主项目，不纳入其他包含 HOYMILES 字样的项目。未向 Agent 提供模型、字段、关系、Domain 或 Oracle 答案。

Agent 首次读取出库结果时只取得 500 条，并主动说明共 619 条，随后继续。一次 Retriever 调用实际返回 `INVALID_QUERY: domain must contain valid Odoo domain terms`（diagnostic id `3c2ba2db7f144426b96cf033b2e0da20`）；Agent 随后表示入库明细尚未完成。收到通用继续指令后，Agent 通过 Office 生成 Candidate：844 根记录、1,528 条关系记录；候选回执的 handoff 为 540,524 bytes，SHA-256 `12091974ebf43a21fbe9e97f71cfe8b88b4ef9afe15fa8482fd86095c6308b5a`。完整 Candidate 数据见 [HVR-06 执行记录](evidence/CC-M3-08/HVR-06/HVR-06_Execution_Record.md)。

Candidate 1524 的状态为 `PARTIALLY_VERIFIED`，本地诊断为 `INSUFFICIENT_EVIDENCE`；回执记载 4 张工作表，而原始任务要求 3 张。没有成功读取实际 XLSX，因此工作表名称、可见性、行、值、聚合和最终业务正确性均未由独立 Oracle 核对。没有 Accept、Finalize 或真实文件下载，HVR-06 不判 PASS。

浏览器下载首先被内置浏览器的下载安全授权检查拒绝，返回“无法确定此操作来源”；随后在浏览器页面尝试读取工具回执所列下载 URL，页面显示 `404 Not Found`，之后进入登录错误页。未使用 curl、Playwright 独立浏览器、数据库附件读取或其它旁路获取 XLSX。管理员原认证信息已恢复，临时凭据未写入项目文件。

**当前 RCA 边界：** 有证据证明 UI/Provider 链路达到 Candidate 创建；有证据证明一次 Retriever Domain 格式错误并由 Agent 后续继续；有证据表明回执中的 worksheet_count 与用户要求的数量不同。不能据此确定 Candidate 的实际可见布局或业务计算正确性。浏览器下载安全拦截、下载 URL 404 与登录错误页的底层原因尚未确定；也不能据此认定 CC-M3-08 的数据收集或 Handoff 实现有缺陷。HVR 结论为 **BLOCKED / NOT PASS**，实际业务结果为 **UNKNOWN**。

## 5. 环境收尾及关闭状态

仅使用开发库 `odoo18e_llm`。临时 Administrator 凭据已通过现有 Odoo shell 记录的原密码哈希恢复；临时密码文件已删除，没有改动生产环境。

CC-M3-08-001～007 已通过，CC-M3-08-008 已执行但无法完成 Oracle、Accept、Finalize 与下载验收。现提交负责人关闭评审：请结合本报告和 ATR/HVR 决定 CC 状态；实施方不自行宣布 CC CLOSED。
