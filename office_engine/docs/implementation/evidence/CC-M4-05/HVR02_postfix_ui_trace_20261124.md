# CC-M4-05 HVR-02 修复后真实 UI 验收轨迹（2026-11-24）

## 验收范围

- Odoo：`http://127.0.0.1:8091/odoo`，数据库 `odoo18e_llm`。
- 通过 Codex 桌面内置浏览器在 Odoo Discuss 页面操作；所有业务请求、确认、最终交付和下载均经 UI。
- 登录身份：Administrator，按负责人明确指示执行。
- Provider / 模型：OpenAI GPT-5.6 Luna / `gpt-5.6-luna`。
- 本次发送前 UI 选择 `odoo_record_retriever` 与 `office`（Tools (2)）。不向 Agent 提供模型、字段、Domain、关系答案或 Oracle。
- 用户任务原文：`请把客户名称中带有“M4 HVR 1F31FE4E”的未发送草稿报价整理成 Excel。日期范围为 2026 年 11 月 1 日至 11 月 10 日（含首尾）。一张明细表列出每笔报价及其商品明细，包括报价编号、客户、日期、商品、数量、单价和未税金额；另一张表按客户和商品汇总数量与未税金额。请包含全部符合条件的数据，不要修改任何报价。`

## 失败候选 v844 的精确差异

复核对象：`HVR02_postfix_failed_candidate_v844.xlsx`，SHA-256 `ee6b185ec8623ebbd7e53c6045568eae03691f4ddf5dd96497c8d8622a8ba131`，16,301 bytes。独立核对使用封存的 `sales_hvr_oracle.json`，SHA-256 `2fbaecb7f74ebc6203e20caca29626ce80666380bb00d6e3c3260ea2906192b9`。

| 工作表 / 规则 | 实际差异 | 影响 |
|---|---|---|
| `报价商品明细`：关系明细必须包含 `__office_parent_id` 与 `__office_record_id` | 表头只有 7 个可见列，两个身份列都缺失 | 按 M3 投影契约拒绝；296 行无法证明父子身份覆盖 |
| `报价商品明细!B4`：客户值必须来自对应父记录 | 报价 `S00002` 实际为 Customer Red，Oracle 为 Customer Blue | 明细首个可定位业务值错误；全量逐行核对有 264 条 expected/actual 行实例不匹配，涉及 132 个订单。工作簿仍有 296 个物理明细行，说明这是错值/错关联而非单纯行数截断 |
| `客户商品汇总`：分组键、数量与未税金额必须与完整源数据一致 | 实际 12 行，Oracle 预期 12 组，但 12/12 组均不匹配 | 汇总不能交付；样例：Customer Red / Bracket 应为数量 117、金额 2193.75，而文件汇总被错误归组 |

逐差异机器报告：`HVR02_postfix_failed_v844_diff_analysis.json`。这份旧候选被保留，没有覆盖或修补后冒充原始输出。

## 根因分类

1. **Retriever / Collector 与业务查询：未发现数据集缺失。** 原始工具回执及 Collector 数据核对为 148 个根记录、296 个关联明细和 296 个父子关系对；最终重跑也从相同开发库 Oracle 覆盖全部目标记录。此项不能解释 v844 的错关联。
2. **数据交付契约：已确认根因。** 旧交接给 Hosted Code Interpreter 的是分开的父记录、子记录与关系对，要求其自行重建关系行；虽源数据齐全，但关联字段投影不够确定，生成端没有一个按已验证 pair 直接读取的行视图，也没有逐工作表的精确身份列清单。
3. **Provider / Hosted Code Interpreter 输出：观察到的失败表现。** v844 输出缺两列关系身份，并把多个报价的客户值关联错误，最终 12 个汇总组也全错。Provider 返回了完成响应和可读 XLSX，输出用量 7,024 tokens；没有 Provider incomplete 错误或证据表明输出预算截断。不能从现存证据推断 Hosted Code Interpreter 内部为何选错关联。
4. **Agent 计划缺陷：另外由真实重试确认。** 某些纠正回合把 One2many 同时放入 `source_query.fields` 和 `collections`，或在存在聚合列时使用 `semantic_transform`。工具原有门禁正确拒绝这些计划，但 Agent 首次没有立即据具体错误生成修正调用。此为计划/恢复行为问题，不是 v844 工作簿的唯一根因。
5. **完整性验证器：不是错误放行根因。** 旧规则正确拒绝缺身份和错值文件，Candidate 未推进 Current。诊断信息曾不足以指出工作表/单元格；修复只提高拒绝信息精度，未放宽身份、字段值、关系、分页或汇总要求。

## 最小修复

- `office_engine_m3/services/data_handoff.py`：基于 Collector 已核对的 `(parent_id, record_id)` pair 确定性构造 `provider_projection`；每个子行直接带其父记录上已选择的 `parent.<field>` 值，并提供逐工作表可见列与隐藏身份列契约。缺 ID、重复 ID、断裂 pair 或覆盖不全仍失败。
- `office_engine_m3/models/llm_thread.py`：通用指引要求 Hosted Code Interpreter 直接使用投影，不得从行顺序、标签或相似值重建连接；同时明确 One2many/Many2many 仅进入 `collections`，含聚合列的计划使用 `grouped_aggregate`，收到明确且未执行的可修复拒绝时发出修正工具调用并保留用户条件。
- `office_engine_m3/services/dataset_collector.py`：对错误字段位置返回针对字段的可执行提示；合法字段、关系、查询和权限行为不变。
- `office_engine_m3/services/export_verification.py`：严格核对完整身份和值/父子关系，并在失败时定位工作表、单元格、字段来源及期望/实际值；没有降低验证标准。
- 未改公开 Tool Schema、Retriever 权限、M2 Candidate 状态契约或 Excel 本地写入逻辑。

## 修复后 HVR-02：Thread 2655

最终成功工具调用：`call_s7PTRHirSjkRpdgL7X3hoeCg`。Agent 自主确定以下计划，没有在用户消息中预置任何技术答案：

| 计划部分 | 实际值 |
|---|---|
| 根模型 / Domain | `sale.order`；状态为 draft；`date_order >= 2026-11-01 00:00:00` 且 `< 2026-11-11 00:00:00`；`partner_id.name ilike M4 HVR 1F31FE4E` |
| 根字段 / 排序 | `name`、`partner_id`、`date_order`；`date_order asc, name asc` |
| 关系集合 | `order_line` → `sale.order.line`，反向字段 `order_id`；子字段 `name`、`product_id`、`product_uom_qty`、`price_unit`、`price_subtotal`；按 `order_id asc, sequence asc` |
| 明细表 | 报价编号、客户、日期使用对应父记录字段；商品、数量、单价、未税金额使用对应子记录字段；隐藏父/子身份列按 contract 输出 |
| 汇总表 | 按客户和商品分组；对数量、未税金额求和；使用 `grouped_aggregate` |

计划没有把 O2M 字段重复放入根字段。根查询最终返回 148 个报价，超过 100 条单页上限；Collector 自动完成分页并收集 296 条明细及 296 个父子关系对，输出明细表和 12 个客户/商品分组。

| 项目 | 实际证据 |
|---|---|
| Provider response / request | `resp_0138debfe37eeac2016b0503c223f087d0b863d9c2b1ce68da` / `req_5b91f72ef9d24305a67437d27953ea34`；`error=null`，输入 98,490、输出 4,548、合计 103,038 tokens，耗时 60,820 ms |
| Server-configured output budget | `odoo.conf:28` 为 `office_engine_m2_provider_max_output_tokens = 16384`；`edit_orchestrator.py` 从该配置建立 `AdapterLimits`，Responses Adapter 调用使用 `max_output_tokens=limits.max_output_tokens`。本次原始 HTTP 请求体没有持久化，因此不能声称单独审计了线上报文的实际字段值；配置、调用实现和成功响应 usage 相互吻合 |
| Data handoff | SHA-256 `33f3bbac35f1cc708d918fc32c17e8da8328871c114098bd8fc702f0a132f797`，87,307 bytes；Provider projection 输入 SHA-256 `8765c9813e9a3917b518b7cdbd933dde62ed0215e44e5088e42f7b0e5d40bde6` |
| Projection verification | `VERIFIED`；2 张表、296 条明细、296 个身份关系对、12 个汇总组，无缺失/重复/错配 |
| Candidate | version 889；状态 `partially_verified`（保留 M2 总体验证等级，不改称完全 VERIFIED）；文件 `odoo_quote_export.xlsx`；SHA-256 `c39b9f8ec009eef8ea8e3871ceba2cdc62ed889a3a6fdae50dbe0ccfc6a233e1` |
| Candidate → Current | UI Accept `call_ZYZpTyEfRRMUPaNKtHJNGAnQ` 返回 `accepted_current`；Current / Last Valid 均为 889，document revision 1；SHA 未变 |
| Finalize / attachment | UI Finalize `call_9z69Axp4ASbQz5cFNTvo3Kyw` 返回 `finalized` / delivered；附件 13098，delivery message 506420；Current=889，SHA 未变 |
| 真实下载与独立 Oracle | UI 下载文件 19,214 bytes，SHA 同为 `c39b9f8ec009eef8ea8e3871ceba2cdc62ed889a3a6fdae50dbe0ccfc6a233e1`；296 行、148 个报价 ID、296 个明细 ID、296 个父子对、12 个汇总组全部匹配 Oracle；隐藏身份列正确隐藏 |

独立核对脚本 `verify_hvr02_candidate_v889.py` 对 Candidate 和最终下载件分别运行，报告为 `HVR02_postfix_candidate_v889_oracle_verification.json` 与 `HVR02_postfix_final_v889_oracle_verification.json`，均为 PASS。真实 UI 证据：`HVR02_postfix_before_send_20261124.png`、`HVR02_postfix_candidate_889_ui_20261124.png`、`HVR02_postfix_finalized_ui_20261124.png`。未修改报价。

## 自动化回归

- ATR-RUN-015：Provider projection / pair / 身份契约定向回归，日志最终汇总 0 failed、0 error。
- ATR-RUN-016、017：M3 全量回归及 Collector/Agent 计划提示修复后的回归，均无失败/错误。
- ATR-RUN-018：最终 M3 全模块回归，`0 failed, 0 error(s) of 80 tests`，测试数据库 `odoo18e_llm`；覆盖完整关系投影、错误计划、身份列、聚合与既有 M3 行为。
- 仅 M3 数据交接、Collector、验证器和 M3 Agent 指引改变；本轮最终代码未改 `office_engine_m2`，因此未因本次 M3 修复重复执行 M2 套件。M2 Candidate/Accept/Finalize/下载契约已由真实 HVR 流程实际经过；先前 M2 定向回归仍保留 ATR 原始记录。

## 判定与边界

- 修复后 HVR-02 的业务结果、分页完整性、明细值/身份/关系、12 组聚合、Candidate、用户确认、Finalize 与下载均 PASS（Administrator 执行范围）。
- v844 的确切工作表、身份规则、可见差异及根因现已由保留文件和独立 Oracle 确定；不再把本轮失败归因标为 UNKNOWN。
- 2026-11-23 更早 Provider incomplete 事件的原始 `incomplete_details` 未留存，其历史触发原因仍 UNKNOWN；不影响本次已完成 HVR-02 的判定。
- 原始线上请求体未保存；Provider response/request IDs 与用量、应用配置和 Adapter 调用边界可追溯，但不冒称已保存完整 wire payload。
- 本记录为 HVR-02 修复重测，不修改冻结 CC，不自行关闭 CC，不执行 Git 提交。
