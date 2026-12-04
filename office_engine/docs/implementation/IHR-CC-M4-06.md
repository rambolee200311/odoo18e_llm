# CC-M4-06 实施移交记录（IHR）

**日期：** 2026-12-02  
**依据：** 冻结的《CC-M4-06 v0.2 — Agent 业务数据语义理解与数据依赖规划》  
**状态：** 实施与验证已执行；测试结果含未通过项，提交负责人评审，不代表 CC 关闭。

## 1. 实施范围

本轮只按冻结 CC 增强现有 Odoo 字段元数据及 Agent 数据依赖规划指引，并在现有工具链中验证。未新增公开 Tool、模型、Collector、关系规划器、本地计算/报表引擎或运行时业务结果门禁；未改变 M2/M3 文件生命周期、用户权限和确认机制。没有执行完整 UI HVR，也没有提交 Git。

## 2. 实施内容

| 范围 | 文件 | 结果 |
|---|---|---|
| Registry 字段来源元数据 | `office_engine_m3/models/llm_tool.py` | `describe` 保留既有字段标签、类型、关系、Selection，并提供可得的 `help`、`computed`、`stored`、`related_path` 与静态 `declared_dependencies`。动态依赖回调不执行；无法可靠序列化时省略依赖属性，不阻断描述。 |
| Agent 数据依赖规划指引 | `office_engine_m3/models/llm_thread.py` | 基于完整 `effective_task` 识别输出、行粒度、维度、指标、过滤条件与计算；要求按描述元数据及只读证据探索必要关系；分别规划非对称数据根；把直接值与关系边放入正确的查询/collection；由 Collector 执行计划，不要求它补全 Agent 漏掉的关系。 |
| 通用行为回归 | `office_engine_m3/tests/test_retriever.py`、`test_silent_retrieval.py` | 覆盖字段来源元数据、关系/Selection、动态依赖安全降级、数据依赖与粒度指引、可选 tables/verification_profile 语义及旧调用兼容。 |
| 真实组件验收及独立 Oracle | `docs/implementation/evidence/CC-M4-06/` | 以合成 Odoo 数据建立多根、多层混合关系任务，使用真实 Provider、Retriever、Office、Collector、嵌套 JSON 和 Hosted CI；新增离线 handoff Oracle，另行核验关系身份、字段、配对、聚合结果和工作簿。 |

模块版本从工作区基线升级为 **18.0.7.0.41**，并通过本地 XML-RPC 升级。新 Odoo Shell 核实 installed/latest 均为 `.41`。

## 3. 验证摘要

- Python 编译检查：本轮改动文件通过。
- M3 定向自动化：日志最终结果行为 **94 项，0 failed，0 error**；同日志模块统计行写 100 tests，计数差异未查明。
- M2 定向兼容回归：日志最终结果行为 **100 项，0 failed，0 error**；同日志模块统计行写 106 tests，计数差异未查明。
- 真实 Provider 三 Thread 组件验收：**2 PASS / 1 FAIL**。两个通过 Thread 均完成两根数据源的收集、Hosted CI 跨层计算、XLSX 生成，并分别通过独立 handoff 与 workbook Oracle。第三个 Thread 的 Office 计划有缺陷，测试安全隔离器在 Office 执行前阻止该调用；没有 Candidate 或 Hosted CI 结果。
- CC-M4-06 TEST-008 的最低要求（至少一个真实 Hosted CI 跨层计算并生成 Excel）：**已通过，实际 2 次通过**。
- CC-M4-06 TEST-009 的三次重复稳定性：**未通过，2/3**，不可平均成 PASS。

原始记录见：

- `evidence/CC-M4-06/ATR-RUN-003_M3_targeted_v041_94tests.log`
- `evidence/CC-M4-06/ATR-RUN-004_M2_targeted_v041_100tests.log`
- `evidence/CC-M4-06/final_relation_rerun_20261202_v041_statusguard/`
- `evidence/CC-M4-06/ATR-RUN-005_module_upgrade_v041.txt`
- `evidence/CC-M4-06/ATR-RUN-006_cleanup_check_v041.txt`
- `evidence/CC-M4-06/ATR-RUN-007_final_evidence_verification.txt`
- `evidence/CC-M4-06/EVIDENCE-MANIFEST-20261202.md`

## 4. 失败与边界

失败 Thread 5270 在 12 次 Retriever 调用后，先用与“普通联系地址”不符的 Selection 值得到零结果，随后查询范围没有保留该分类约束；最终 Office 请求把说明性文本混入 Domain。安全测试隔离器无法证明该 Office 请求仅访问合成记录，故在工具执行前阻断。Provider 的计划错误是直接证据；Office、Collector、handoff 和 Hosted CI 对这次调用均未执行，不能归因给这些组件。

前一批测试还曾被测试隔离器误挡住新建 Thread 的空候选 `office.status` 只读调用。该测试设施已改为仅允许无候选版本的 Thread 状态读取；原批次记录保留，新批次结果如上。此修正未改变产品行为。

测试未证明所有字段同名歧义、空字段后多层探索或计算依赖解释场景都稳定通过；相关逐项状态见 ATR。它们不能由两个成功工作簿替代。

## 5. 环境清理与安全

所有真实 Provider 调用只针对本轮创建的合成任务和合成记录，隐藏 Oracle 未进入 Provider 或 Hosted CI 请求。审计扫描记录 41 个 Provider 请求与 41 个响应，模型为 `gpt-5.6-luna`，工具为 `odoo_record_retriever` 和 `office`；未发现凭据字段的非脱敏值或 API key 形态字符串。Hosted CI 审计保存了 `dataset.json` 文件上传/挂载、执行响应及调用输出。

Provider 批次结束后以新 ORM 会话确认所有合成业务记录均已回滚、临时升级管理员为 0、测试 Thread 未留在审计 allowlist；8091、8092 均无监听。没有修改真实业务记录或管理员原密码。

## 6. 评审建议

实现及冻结 CC 要求的验证均已执行并留证，但 TEST-006/007/009 存在真实 Agent 计划失败，故本 IHR 不申请自动关闭。建议负责人按 ATR 中证据审阅是否接受本轮能力边界，或要求在 CC 范围内继续针对失败计划处理；不得将当前结果表述为三次稳定通过。
