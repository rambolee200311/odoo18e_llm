# CC-M3-04 — Hosted Code Interpreter JSON 文件交付缺陷修复 v0.1

**状态：** Draft / 已由负责人直接授权在本地开发环境实施和验证；待验收评审关闭。  
**授权日期：** 2026-11-25  
**目标数据库：** 仅 `odoo.conf` 指定的 `odoo18e_llm`；不新建数据库、不访问生产环境。

## 1. 目标与依据

修复 M3 完整 Collector dataset 被拼入 Provider `input_text`、但没有可靠送入 Hosted Code Interpreter 执行容器的问题。依据：2026-11-25 JSON 文件交付 A/B TV。现有 228 条导出中，完整 JSON 放在 `input_text` 的 A 路线生成 0 行；将同一 JSON 上传并通过 `container.file_ids` 挂载的 B 路线生成 228 行，五列字段经独立 Oracle 全量匹配。正式 TV 报告：`office_engine/docs/verification/m3_tv/TV_Hosted_Code_Interpreter_JSON_File_Handoff_20261125.md`。

本 CC 只修复交接载体和现有 Adapter 请求组装，不新建业务模型或公开工具，不改 Collector 查询计划、数据结构、ACL / Record Rules、字段权限、完整性验证标准、M2 Route B、Candidate / Accept / Reject / Finalize、版本与 SHA 门禁。

## 2. 冻结设计修订候选

依据 `TDD_office_engine_m3_v0.5_DRAFT.md`：Office Engine 将原有 Collector payload 封装为 UTF-8 canonical `dataset.json`，并保留 payload SHA、字节数和 provider projection。现有 Responses Adapter 增加可选 `input_files` 参数：对每个补充文件使用 Files API `purpose=user_data` 上传，再将返回的 ID 放入同一 Responses 请求的 Hosted Code Interpreter `container.file_ids`。`input_text` 只保留文件引用、必要结构信息、当前业务任务和必要完整性约束，不包含完整业务 dataset。M2 调用未传补充文件时维持原请求形状与行为。

失败边界：上传失败、缺少 file ID、超字节预算、请求未完成、CI 未产出唯一有效 XLSX 或清理状态异常，均按现有 Adapter / Office 失败语义处理；不得退回把完整 payload 拼入文本，不得静默截断，不登记为完整 Candidate。保持当前一次请求/重试与 indeterminate 安全策略。

## 3. 范围内交付

1. 最小修改并复用既有 `llm_openai` Responses Adapter，增加安全 supplemental-file upload / `container.file_ids` 支持及清理回执。
2. M3 `data_handoff` 产出最小 `input_text` 与独立 `dataset.json` 文件；`export_orchestrator` 以同一次 Route B 调用提交 JSON 文件并将文件名、文件 SHA/字节数、Provider IDs 记录在现有完整性 receipt。
3. 自动化回归覆盖：M2 旧请求形状、文件上传和挂载、JSON 不出现在 `input_text`、文件名/MIME/字节预算拒绝、Provider/文件输出失败、容器和上传文件清理、handoff SHA 与 Candidate receipt。
4. 真实 Provider 组件集成：使用合成 JSON 和空白 XLSX，GPT-5.6 Luna 读取挂载文件并生成输出；核对实际请求确有 `container.file_ids`、文件输入 ID 与回执关联、返回 XLSX 可读、结果按独立期望值核对，记录模型、请求 ID、Token、耗时、上传/清理结果。不得把模拟 Adapter 测试当作真实 Provider 证据。
5. 用现有 M3 导出真实 UI 路径完成 HVR-04 / HVR-05。HVR-04 首轮为自然语言导出 Hoymiles 项目 2026 年 9 月（以用户确认的 `date` / “Order Date”口径）出库订单，包含订单编号、Ref、收货地址、收货城市、收货邮编。HVR-05 在**同一 Thread**要求增加“产品明细描述”，按“产品名称：数量”拼接到每张订单对应单元格。
6. HVR 两轮均使用真实 Odoo UI、真实 Provider 与现有工具链；Agent 自主选择模型/字段/关系/查询，不能收到技术模型名、字段名、Domain 或关联路径提示。独立 Oracle 核对首轮与次轮订单身份、行数、五列值及产品明细关系/描述；第二轮保留首轮范围、行数、已有字段与值。按既有 M2 契约完成人工 Candidate 审阅、Accept、Finalize 和真实下载 SHA/可读性检查。
7. 修复缺陷后重跑受影响的 M3/M2 自动化回归，并重跑 HVR-04/05 完整路径；保留此前失败证据，不覆盖历史结论。

## 4. 范围外与兼容约束

- 不修改公开 Tool Schema、`office` / Retriever 操作契约、Collector 查询或分页实现。
- 不引入本地 XLSX Writer、业务规划器、Mapping、缓存/快照、公开 Tool 或新模型。
- 不扩大外发数据：只能传递已由 Collector 按当前用户权限和本任务范围收集的数据；沿用既有外发授权。
- 不改变 Candidate 生命周期、用户确认、Current、版本 lineage、文件安全和 SHA 校验。
- 不修改 HVR 自然语言请求以提供技术答案，不降低 HVR Oracle 标准。
- 不提交或推送 Git，除非负责人另行指示。

## 5. 验收矩阵

| ID | 范围 | PASS 条件 | 证据 |
|---|---|---|---|
| M3-04-AUTO-01 | Adapter 单元回归 | 旧调用无 `file_ids`，原始 XLSX 和文本请求结构保持兼容；补充文件按 Files API 上传并将 ID 加入 CI container；不把 JSON bytes 写入 input_text | 适配器测试结果、请求 mock 断言 |
| M3-04-AUTO-02 | 输入安全与资源 | 不安全文件名、空/非 bytes 数据、非法 MIME、组合字节超限被拒绝；失败时不错误登记 Candidate | 自动化失败用例 |
| M3-04-AUTO-03 | 生命周期/回执回归 | 文件 SHA/bytes、handoff profile 和返回 XLSX SHA 与现有 Candidate receipt 一致；清理状态可观察；M2 现有 create/edit 路径通过 | Odoo TransactionCase、M2 定向回归 |
| M3-04-CI-01 | 真实 Provider 组件集成 | 真实 GPT-5.6 Luna 请求包含文件 ID 挂载；CI 实际读取 JSON 文件并生成可读 XLSX；Oracle 结果精确匹配；无业务记录写入 | 脱敏 Provider 请求摘要、响应 ID、工具轨迹、用量、XLSX SHA、Oracle 断言 |
| M3-04-HVR-04 | 首轮真实 UI | 自然语言任务自主完成；完整符合范围的订单与五列正确；Candidate → 人工 Accept → Finalize → 真实下载；下载 SHA/内容独立匹配 | Thread/调用轨迹、Candidate/版本/附件 IDs、下载文件 SHA、Oracle |
| M3-04-HVR-05 | 同 Thread 第二轮修改 | 保留首轮完整订单范围、记录数量与已有字段/值；增加每单产品明细描述且父子关系正确；重新核验版本、人工确认和下载 | 两轮 Thread 消息与工具轨迹、前后 XLSX/版本 SHA、逐订单 Oracle |
| M3-04-REG-01 | 受影响回归 | 相关 M3 Collector/Export 与 M2 Route B、Candidate 生命周期及文件安全回归无本轮新增失败 | 测试命令、测试总数、失败列表；环境既有失败单列说明 |

状态只按实际证据记录为 PASS / FAIL / BLOCKED / NOT RUN；Provider 调用成功、Agent 自述或本地文件结构通过不能替代 Oracle 与下载核对。

## 6. 回滚与失败关闭

如新增输入文件传输失败，保留 M2 原请求行为；M3 export 明确失败并不产生完整 Candidate。不得回退到完整业务 JSON 文本拼接。因升级 Adapter manifest 或 M3 模块失败时，停止 HVR、保留数据库与版本原状态，记录日志并修复。测试上传文件与 Hosted CI container 必须按 Adapter 清理回执删除；清理失败如实记录并安全处理，不记录凭据或业务 payload 到普通日志。

## 7. 执行记录

| 日期 | 项目 | 状态 | 证据 / 备注 |
|---|---|---|---|
| 2026-11-25 | A/B 最小 TV | PASS（文件路线）；FAIL（input_text 路线） | 228 条数据、输入/输出哈希、Tokens 与差异见正式 TV 报告；真实数据文件仅保存在受限临时目录 |
| 2026-11-25 | 自动化 / Odoo 集成 | PASS（限定范围） | Responses Adapter 离线契约 38/38；M3 全模块 84/84；M2 定向 28/28。首次过时 prompt 断言失败保留在原临时记录，修正后最终结果见 [`ATR-CC-M3-04.md`](ATR-CC-M3-04.md) 和 `evidence/CC-M3-04/ATR-RUN-*` |
| 2026-11-25 | 真实 Provider 组件集成 | PASS | GPT-5.6 Luna 真实读取合成 `dataset.json` 挂载文件并输出可读 XLSX；Oracle 精确匹配、上传文件清理完成。另有真实 HVR Provider 轨迹，见 ATR / HVR |
| 2026-11-25 | HVR-04 / HVR-05 | PASS（限定业务澄清范围） | 同一 Thread 两轮真实 UI；228 订单、382 产品明细 Oracle、Accept / Finalize、下载 SHA 均核验；历史失败 Candidate 已 Reject，详见 [`HVR-04-05_20261125.md`](evidence/CC-M3-04/HVR-04-05_20261125.md) |
| 2026-11-25 | 负责人关闭评审 | PENDING | 实施报告识别到 `semantic_transform` 的 `source_field=null` 对既有 `office` Schema 作向后兼容扩展，与本 Draft §4 “不修改公开 Tool Schema”存在字面偏离；未自行豁免或关闭，待负责人裁决 |


### 7.1 实施偏离说明（提交评审）

为支持 HVR-05 在父记录原行中输出用户要求的关联明细描述，实施将既有输出列 `source_field` 增加受限 `null` 语义：只允许 `verification_profile=semantic_transform`，不作为 ORM 查询字段、不改变 Collector 字段集、dataset envelope 或本地验证标准；复杂文本仍由 Hosted Code Interpreter 生成，产品回执保持 `PARTIALLY_VERIFIED`。没有新增 Tool、action、模型或业务硬编码。

该变更是既有 `office` Tool 输入 Schema 的可选增量，与 §4 “不修改公开 Tool Schema”原句不一致。此处记录事实并请求负责人关闭评审，不修改原验收标准、不自我追认为已获豁免。证据见 `IHR-CC-M3-04.md`、`ATR-CC-M3-04.md`、`FR-CC-M3-04.md`、`../design/TDD_office_engine_m3_v0.6_DRAFT.md` 和 HVR 报告。

---

**关闭门禁：** 自动化与组件集成测试、真实 Provider 集成、HVR-04/HVR-05 与受影响回归均取得实际证据后，提交负责人关闭评审；本 CC 不因本文件创建或实现完成而自行关闭。
