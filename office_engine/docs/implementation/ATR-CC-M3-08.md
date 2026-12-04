# CC-M3-08 验收测试报告（ATR）

**日期：** 2026-12-01  
**状态：** CC-M3-08-001～007 PASS；HVR-06 BLOCKED / NOT PASS；提交负责人关闭评审。  
**冻结契约：** [CC-M3-08 v0.1](CC-M3-08_M3本地验证机制最小消减_v0.1.md)。  
**数据库：** `odoo18e_llm`（本地开发库）。

## 1. 验收总览

| ID | 验收项 | 结果 | 证据与适用范围 |
|---|---|---|---|
| CC-M3-08-001 | 空布局的单根收集 | PASS | 普通合法查询在 `tables=null`、`verification_profile=null` 下采集成功；payload 保留 null 布局字段，counts、身份摘要、关系摘要稳定。见最终 Odoo 测试日志与 `test_export.py`。 |
| CC-M3-08-002 | 空布局的多根收集 | PASS | 每个 root 仍独立执行查询、分页、关系组装；统计及父子摘要与非空提示路径一致；无输出布局不改变采集事实。 |
| CC-M3-08-003 | 旧请求兼容和显式路由 | PASS | 非空旧提示仍被接受；新增可空值不覆盖 `action=edit`，M2 编辑路径回归通过。 |
| CC-M3-08-004 | 隐藏身份列不再是文件门槛 | PASS | 没有 `__office_*` 隐藏列的技术有效 Candidate 进入用户审阅状态；不自动 Accept、不改变 Current。 |
| CC-M3-08-005 | 业务差异不再硬阻断 Candidate | PASS | 投影差异可作为 `MISMATCH` 诊断保留并进入审阅；诊断不可用时为 `INSUFFICIENT_EVIDENCE`；均不自动声称正确或推进 Current。 |
| CC-M3-08-006 | 技术、权限及文件安全边界 | PASS | 定向自动化覆盖无效/不可读 XLSX、附件/SHA、已声明查询与关系权限、Record Rules 和 handoff 等失败边界。未使用 `sudo()`。 |
| CC-M3-08-007 | 定向 M2/M3 回归 | PASS | `TestM3Export` 与 `TestSilentRetrieval` 合计 70 项，0 failures、0 errors；Python 编译检查通过。 |
| CC-M3-08-008 | 原 HVR-06 真实 UI/Provider/Oracle/Accept/Finalize/下载 | BLOCKED / NOT PASS | 真实 UI/Provider 已创建 Candidate 1524，但浏览器下载失败；Candidate 有 4 张工作表的回执与“要求 3 张”不一致；未实际读取文件、未完成 Oracle、Accept、Finalize、下载。不能以 Candidate 创建替代 HVR 通过。 |

## 2. 自动化运行证据

编译命令：

```text
./venv/bin/python -m py_compile office_engine/office_engine_m3/services/dataset_collector.py office_engine/office_engine_m3/services/data_handoff.py office_engine/office_engine_m3/services/export_orchestrator.py office_engine/office_engine_m3/models/llm_thread.py office_engine/office_engine_m3/tests/test_export.py office_engine/office_engine_m3/tests/test_silent_retrieval.py
```

Odoo 定向回归命令：

```text
./venv/bin/python odoo-bin -c odoo.conf -d odoo18e_llm --stop-after-init --http-port=8092 -u office_engine_m3 --test-enable --test-tags /office_engine_m3:TestM3Export,/office_engine_m3:TestSilentRetrieval --logfile=/tmp/cc-m3-08-tests-r4.log --log-level=test
```

最终日志结果：`0 failed, 0 error(s) of 70 tests when loading database 'odoo18e_llm'`；stats 行为 74 个计时项，包含两个测试类各自的 `setUpClass` / `tearDownClass` 四项生命周期统计。最终原始日志及前三次迭代日志均保存在 [CC-M3-08 证据目录](evidence/CC-M3-08/)。

迭代日志原始汇总：

| 运行 | 实际结果 | 最终处理 |
|---|---|---|
| ATR-RUN-001 | 8 failures / 0 errors | 旧断言仍假设输出布局、身份列或验证器诊断必须阻断；按冻结契约更新受影响断言。 |
| ATR-RUN-002 | 1 failure / 1 error | 剩余关系用例的断言/夹具尚未与新非阻断语义对齐；继续最小修正测试。 |
| ATR-RUN-003 | 1 failure / 0 errors | 修正最后一个遗留断言。 |
| ATR-RUN-004 | 0 failures / 0 errors，70 tests | 定向套件最终通过。 |

本轮没有重复运行无关全量 M2/M3 套件；没有重复已通过的既有 Provider 组件 TV。

## 3. HVR-06 实际验证范围

真实页面：`http://127.0.0.1:8091/odoo`，LLM Thread `llm.thread_4655`。Provider 为 OpenAI `gpt-5.6-luna`；UI 显示 Retriever 与 Office 两工具已选。用户只提供原始业务任务和业务范围澄清，没有提供模型、字段、关联路径、Domain 或 Oracle 答案。

Agent 经一次 `INVALID_QUERY` 后生成 Candidate 1524。Office 回执记录：`source_record_count=844`、`source_relation_record_count=1528`、`source_relation_pair_count=1528`；`handoff_bytes=540524`，handoff SHA-256 `12091974ebf43a21fbe9e97f71cfe8b88b4ef9afe15fa8482fd86095c6308b5a`；Candidate SHA-256 `ebb0ccb8d6c342fe8c2192d8365af99ce6c7fbf0c28cdbfc33b15ab16824a660`；输出回执 `PARTIALLY_VERIFIED` / `INSUFFICIENT_EVIDENCE`，工作表计数 4。Provider request/response 和 Hosted CI 调用 ID、token、耗时见 [HVR 执行记录](evidence/CC-M3-08/HVR-06/HVR-06_Execution_Record.md)。

浏览器下载安全检查拒绝下载授权，错误说明来源无法确定；对回执 URL 的浏览器页面操作随后显示 404，并导致登录页面显示 Oops 错误。未使用命令行/ORM获取附件内容，未旁路下载检查。未执行独立 XLSX Oracle；未 Accept、Finalize 或下载。故业务正确性及最终交付均为 UNKNOWN，HVR-06 不通过。

## 4. 关闭评审状态

CC-M3-08-001～007 的组件实现和测试结果满足对应契约。CC-M3-08-008 已启动真实 HVR，但不满足其 PASS 条件。请负责人评审 HVR 阻断、四工作表计数观察以及下载入口 UNKNOWN 后决定下一步；本报告不将 HVR 标为 PASS，也不自行关闭 CC。
