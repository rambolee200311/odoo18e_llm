# IHR — CC-M4-08 原始上传模板与 Odoo 数据收集集成

**日期：** 2026-12-03  
**基线：** 冻结 CC-M4-08 v0.2；M3 TDD v0.12 / Plan v0.8；M4 TDD v0.6 / Plan v0.5。  
**实施结果：** 范围内代码、自动化回归和一次真实 GPT-6 Luna + Hosted CI 组件链已执行；原始 HVR-07 已按同一业务要求尝试，因 ACL 拒绝而 FAIL。CC 保持待负责人验收，不自行关闭。

## 1. 实施变更

1. M3 `office` Schema 将 `workbook_source` 扩展为 `new / current / upload`。`action` 继续是显式路由；可空 export 参数不会把 `edit` 改道。
2. `export_records + workbook_source="upload"` 复用 M2 `_resolve_initial_source()` 解析当前 Thread 当前用户可读的最新私有 XLSX，并复用 `_initial_session()` 建立上传来源 Session。Collector 完整数据仍以 `dataset.json` 独立文件交给既有 Route B/Hosted CI，原上传 XLSX 作为 workbook 输入。
3. Hosted CI 返回 XLSX 后复用 `register_initial_candidate()`，Candidate 绑定原始上传附件/SHA 和输出附件/SHA；不伪造 Accepted Current，不自动 Accept/Finalize。
4. M2/M3 的 Tool Schema、Office Tool 描述和 Agent 指引统一 `create / edit / export_records` 与 `new / current / upload` 含义；M2 既有原始上传编辑和 fileless create 保持。
5. M2/M3 manifest patch version 分别提升到 `18.0.26.0.25` / `18.0.7.0.46`。

核心源码：

- `office_engine/office_engine_m3/models/llm_tool.py`
- `office_engine/office_engine_m3/models/office_action.py`
- `office_engine/office_engine_m3/models/llm_thread.py`
- `office_engine/office_engine_m3/services/export_orchestrator.py`
- `office_engine/office_engine_m2/models/llm_thread.py`
- `office_engine/office_engine_m2/models/office_mapping_tools.py`
- `office_engine/office_engine_m2/services/edit_orchestrator.py`（复用，无本轮修改）
- `office_engine/office_engine_m3/tests/test_export.py`
- `office_engine/office_engine_m3/tests/test_silent_retrieval.py`

## 2. 冻结设计符合性

- 未新增 Tool、模型、附件选择机制、Collector、Route B 或 Candidate 生命周期。
- `edit` 仍执行 M2 工作簿编辑；`export_records` 才执行 Collector；`upload` 只表示当前 Thread 的原始上传输入。
- 原始上传解析仍检查 Thread 所有者、附件读取权限、私有 XLSX 类型及用户意图消息；未使用 sudo 绕过业务数据 ACL。
- 未新增业务结果门禁。生成候选、用户确认、Current 和 Finalize 仍按 M2 原契约。
- 没有代码提交或推送。

## 3. 自动化验证

针对 Schema、显式 edit 路由、上传输入/initial Candidate、缺少上传时提前失败、M2 原上传编辑/fileless create、M3 new/current、多根 Collector、候选 Reject/Accept/Finalize、资源/分页/handoff/provider 失败与无效 XLSX 运行了定向用例。

- 成功测试执行：20 次（包含必要重叠复跑）；18 个不同测试方法通过。
- 首次新增“缺少上传”用例运行出现 1 个测试代码错误：旧用例两条断言被放进新方法作用域。已修正并复跑；不是产品逻辑失败。
- 成功运行记录：`targeted_tests_6_pass.log`、`targeted_regression_9_pass.log`、`upload_boundary_2_pass.log`、`targeted_compatibility_3_pass.log`。
- 最终各次摘要：6/6、9/9、2/2、3/3 PASS；数据库均为 `odoo18e_llm`。运行时反复出现的 `column.filter.field.info has no table` 初始化错误及现有字段 warning 没有导致这些目标用例失败，本轮未处理。

## 4. 真实 Provider + Hosted CI 组件集成

Thread `5743` 使用合成联系人及普通模板，Provider 实际模型 `gpt-6-luna`、`reasoning_effort=none`。实际完成：Provider Tool Schema → Agent Retriever → `export_records/upload` → Collector 3 条记录 → 852-byte `dataset.json` handoff（SHA `6a180178fe6d19052ea20f215515fa3c13175c052a2a7ff09c6f4afd53ffa5d0`）→ OpenAI Files ID `file-RkzP44xU3sCZnGD9PAHzPX` → Hosted CI → initial Candidate v1887。6 次 Chat 请求/响应，5 次 Agent Tool Call，1 次 Responses API，CI 报告输入/输出 Token 为 5,223/2,534。

下载 Candidate `candidate_v1887.xlsx` 的 SHA 为 `6650764a4c71b895779aa14028b50bf74cd8f239082c743c645c588b489781e2`，与 Odoo 输出附件/版本 SHA 一致。独立 Oracle 逐值核对三名合成联系人及邮箱；输出工作簿保留 `Contact List` 工作表、标题、表头、合并区域与冻结窗格。Current 未变化，未 Accept/Finalize。

结果边界：Candidate 状态为 `partially_verified`，现有投影回执为 `MISMATCH: A planned export worksheet is missing.`，原因是 Agent 的表格计划名与输入模板既有工作表名不一致；实际 Candidate 的工作表和业务数据经独立 Oracle 检查正确。Agent 依回执告知用户暂勿使用。该业务结果/计划兼容问题保留为观察项，本轮不修改验证器或扩大 CC。

审计限制：Files SDK 包装器没有保存文件流原始字节为单独 `dataset.json`；但本地 Handoff receipt 保存 852 字节和 SHA，Files API 响应保存文件 ID/bytes，Responses 实际请求把该 File ID 放入 `container.file_ids`，CI 执行轨迹读取了 `roots` 与 3 条数据，Candidate 和 Oracle 结果也留存。未声称本地归档了原始上传文件流。

详细证据位于 `office_engine/docs/implementation/evidence/CC-M4-08/`：`provider_audit.jsonl`、`hosted_ci_audit.jsonl`、`provider_tool_schema.json`、`provider_component_report.json`、`candidate_v1887.xlsx`、`synthetic_template.xlsx`。

## 5. HVR-07

组件验证后，按原任务、原 CMR 模板和订单 `OO202611092750` 执行新的真实 GPT-6 Luna Thread `5744`。Agent 自主探索后进入 Collector；Collector 尝试读取包装产品明细模型，但同一用户 uid 2 的 ORM `read` ACL 为 false。Provider 收到 AccessError 后报告未完成；Candidate 0、Hosted CI 0、输出 Oracle/版式/Accept/Finalize/下载均未触达。未修改任务、ACL 或业务数据。详见 `evidence/CC-M4-08/HVR07_CMR_Rerun_Report.md`。

Browser 插件已初始化但 IAB 标签页列表为空；`open_in_codex` 的本地 Odoo 打开请求为 queued，随后 tabs 仍为空。由于 HVR 核心链先在 Collector ACL 处停止，UI 步骤未到达，不能以 UI 接管问题代替业务失败原因。

## 6. 遗留事项

1. 负责人决定 HVR 验收用户是否应具有 `world.depot.outbound.order.pack.product` 读取权限；实施未变更该 ACL。
2. 审核 `tables[].name` 与上传模板既有 sheet 名不一致时，Agent 可能收到 `MISMATCH`，虽然实际输出正确；本 CC 不改验证器。
3. 原始 HVR-07 的 Candidate、确认、Finalize、浏览器下载和 A4 候选版式没有通过。

## 补充记录 — 2026-12-03 ACL 批准后 HVR-07

负责人批准将 `world.depot.outbound.order.pack.product` 的只读权限授予 `stock.group_stock_manager` 后，已完成 WorldDepot 模块升级；uid 2 的 ORM 读权限为 True，写入权限均为 False。没有使用 `sudo()`。

HVR-07 按原任务和订单继续运行：GPT-6 Luna 在 ACL 修正后可进入 Collector 并生成候选，但后续修订出现输入附件未传入 Hosted CI 的证据；依据实际调用记录改用 GPT-6 Sol 新 Thread 从原始空白模板重新完成 Agent 执行。Thread 5762 / Candidate v1904 为当前最完整候选。其产品、包装及地址数据已与独立 ORM Oracle 对照，CMR 主表 A4 纵向单页与原模板 112 个合并区域一致；附件 SHA 与 Candidate 版本 SHA 一致。

HVR-07 仍 **PARTIAL / 未通过**：Candidate `partially_verified`，UN 3480 未出现在 CMR 正文第 9 栏（仅在 Review notes），references 放在第 13 栏需业务审阅；浏览器确认、Accept、Finalize、实际 UI 下载未完成。详见 [`evidence/CC-M4-08/HVR07_CMR_Rerun_Report_20261203_Addendum.md`](evidence/CC-M4-08/HVR07_CMR_Rerun_Report_20261203_Addendum.md)。



## 负责人关闭记录 — 2026-12-03

负责人接受 CC-M4-08 组件验收结果并批准关闭。本记录不改写上文在关闭评审前生成的执行状态。关闭范围为 CC-M4-08 v0.2 组件契约、自动化回归和真实 Provider / Hosted CI 组件集成。CC-M4-05 下 HVR-07 仍为 FAIL，当前待负责人确认 pack.product 只读 ACL 的授权范围；详见 `evidence/CC-M4-08/HVR07_ACL_Review_20261203.md`。
