# CC-M4-07 验收测试报告（ATR）

**日期：** 2026-12-03  
**基线：** 冻结 CC-M4-07 v0.2；开发库 `odoo18e_llm`；模块 `office_engine_m3` v`18.0.7.0.44`  
**结论：** Mapping 资产/加载与定向自动化 PASS；既有 HVR-06 Candidate v1873 已正常 Accept、Finalize 并核对附件 SHA；HVR-07 GPT-6 Luna 实际运行未完成、未产生 Candidate。真实 UI 下载及 HVR-07 输出验收未通过/未触达，不申请关闭。

## 1. 验收结果

| 验收项 | 状态 | 实际结果与证据 |
|---|---|---|
| 五份 Mapping 内容及别名 | PASS | 五份 v1.1 Markdown 包含中英文业务称呼、模型角色、实际技术关系字段/关系类型/目标模型、粒度及有源码依据的特殊口径。文件见 `office_engine/office_engine_m3/prompts/business_semantic_mapping/`。 |
| 源码/Registry 对照 | PASS（限定范围） | 开发 Registry 关系核对脚本检查 24 条代表性边，24/24 通过；证据 `ATR-RUN-008_mapping_source_registry_audit.txt`。其中一项 `_unknown` comodel 被显式记录为当前不可遍历关系。 |
| Mapping 按任务加载与非阻断回退 | PASS | 自动化验证相关领域载入、无关领域不载入、仅用户文本触发、无匹配保留 Discovery、坏 front matter 不阻断、独立编辑路径不注入业务 Mapping。见 M3 最终测试日志。 |
| M3 自动化回归 | PASS | 最终结果 `0 failed, 0 error(s) of 111 tests`，证据 `ATR-RUN-007_m3_mapping_tests_final.log`。 |
| M2 路由/编辑定向回归 | PASS | 最终结果 `0 failed, 0 error(s) of 17 tests`，证据 `ATR-RUN-003_m2_route_regression.log`。 |
| 真实 Provider Mapping 集成 | FAIL（任务未完成） | Odoo Shell 创建 Thread 5520 并经真实 GPT-5.6 Luna 执行。实际 SDK 请求加载 Inbound/Outbound/Project/Stock Mapping 1.1；Agent 进行 12 次 Retriever 调用，但未完成关联计划、出库分页或导出。详见 `evidence/CC-M4-07/HVR06_shell_20261203/HVR06_Shell_Agent_Run_Report.md`。 |
| 原始 HVR-06 真实 UI | NOT COMPLETED（单独记录） | 本次依授权改为 Shell 验收，没有执行浏览器/UI 操作。它不阻止本次 Shell Agent 结果记录；Candidate、Accept/Finalize、下载和文件 Oracle 均因 Agent 未生成文件而未触达。 |

### 测试运行记录

- M3 最终运行：`ATR-RUN-007_m3_mapping_tests_final.log`，111 项、0 failures、0 errors。
- M2 定向运行：`ATR-RUN-003_m2_route_regression.log`，17 项、0 failures、0 errors。
- 新增 Mapping 文本断言曾在第一次运行失败 3 项；原因是断言措辞未对应更新后的资产正文。资产/断言修订后最终完整回归通过。初始日志 `ATR-RUN-006_m3_mapping_tests_final.log` 保留供审计。
- 早期 M3 基线日志 `ATR-RUN-001_m3_mapping_tests.log` 保留；最终判定以修订后的 `ATR-RUN-007` 为准。

## 2. Registry 关系证据摘要

运行时审计覆盖 Inbound、Outbound、Project、Contact、Stock 关键关系，共 24/24 匹配。关系清单和逐项结果见 `ATR-RUN-008_mapping_source_registry_audit.txt`、`ATR-RUN-002_registry_mapping_edges.log`。该项证明资产中的指定关系字段在当前 Registry 对应所列类型与目标，不证明 Agent 已在真实任务中正确使用全部 Mapping。

## 3. Mapping 前后效果与性能

### 3.1 Mapping 前已知基线

原始失败 HVR-06 Thread 5286（Mapping 引入前）持久化记录可统计出 **13 次工具调用：Retriever 12 次、Office 1 次**。该 Thread 未取得独立 Provider SDK 请求审计；Hosted CI 回执记录输入 17,571 tokens、输出 7,416 tokens、合计 24,987 tokens、耗时 109,662 ms。其 Agent 总 Prompt/Completion Token 和端到端 UI 耗时未知。业务结果失败，不能把该次数字解释为可比的性能基准。原始证据：`HVR06_DomainFix_20261203/thread_5286_messages.json` 与 `Retriever_Domain_兼容性与HVR06验收报告_20261203.md`。

### 3.2 Mapping 后（真实 Shell Agent 运行）

Thread 5520 实际加载四份相关 Mapping；任务未达成。Agent 执行 12 次 Retriever 调用、0 次 Office 调用；Hosted CI 0 次。原始 Provider 审计为 16 次 SDK 请求、872,498 tokens；其中 1 次为 Registry 重排的独立请求。`office.llm.usage` 记录 15 次 Agent 完成请求共 853,106 tokens。进程内三次 `generate()` 合计约 90.7 秒。Mapping 后失败不能证明 Mapping 的收益；但已确认提示资产实际送达，且 Agent 未将其中已知的关联口径用于完整收集计划。详见 Shell 运行报告及 `run_manifest.json`。

## 4. 历史浏览器与认证记录（非本次 Shell 验收前置条件）

当前浏览器先经一次新 GET 导航恢复了 `/web/login` 表单；负责人尝试原始密码后，页面实际显示 `Wrong login/password`，未建立会话。先前 `ATR-RUN-004/005` 只记录临时凭证设置/恢复命令完成，不证明恢复后的密码通过认证；因此原认证可用性为 UNKNOWN。只读 ORM 确认 `odoo18e_llm` 中 Administrator 用户存在、active 且非 share 用户；未读取密码/hash。临时密码/hash 文件及可重放辅助脚本已移除。

尝试查询密码 hash 是否存在及长度的命令被自动审批拒绝（理由：即使不打印值，该操作仍直接读取 Administrator 密码/hash）；命令未执行。此后未读取或间接检查密码/hash。已依用户要求创建并保留独立 HVR 测试账号 id 1283，权限组及公司与原验收账号一致；创建记录见 `ATR-RUN-010_test_user_created.txt`。用户报告已登录后，新的浏览器 GET `/odoo` 仍重定向至 `/web/login?redirect=%2Fodoo%3F`，DOM 显示登录表单；随后 Playwright 自动填入并提交测试账号凭据的调用在执行前被自动审批拒绝。上述内容只保留为历史事实；按负责人最新指令，本次没有继续认证处理，而通过 Odoo Shell 执行真实 Agent 路径。Shell 的业务结果见第 6 节；UI HVR 仍独立未完成。

## 5. 判定

本 CC 的中间自动化及定向回归已通过。真实 Provider Agent 任务已执行并记录工具、Mapping 和 Token 证据，但业务结果 FAIL；没有文件，故文件级 Oracle 与 Candidate 生命周期验收未完成。Mapping 引入前后任务达成结果均失败，现有数据不足以证明 Mapping 带来任务完成或性能提升。真实 UI HVR 单独为 NOT COMPLETED。HVR-06 原任务及独立 Oracle 标准保持不变；测试账号 id 1283 按用户要求保留，不在 CC 完成后停用。

## 6. 2026-12-03 Odoo Shell 真实 Agent 执行追加记录

本追加记录按负责人最新指令执行，不覆盖上文历史认证/UI 观察。Shell 路径成功绕过了 UI 登录作为后端 Agent 验收的前置条件，但业务任务本身 **FAIL**：Agent 未调用 Office/Collector/Hosted CI，没有 Candidate、工作簿或文件 SHA；独立 Oracle 仅复核了当前数据范围计数，没有文件可供业务结果比较。真实 UI HVR 继续单独标为 NOT COMPLETED。

Provider 请求、实际 Mapping、工具调用、Token、Oracle 计数及未触达项的逐项证据见 [`HVR06_Shell_Agent_Run_Report.md`](evidence/CC-M4-07/HVR06_shell_20261203/HVR06_Shell_Agent_Run_Report.md)。关键事实：Discovery 返回 757 模型中的 100 个并标记有后续页；出库查询返回 619 条中的 500 条并标记 `has_more=true`，Agent 未继续分页；一次入库产品关联查询因参数中 `domain` 含多余字符串被 Retriever 返回 `INVALID_QUERY`，Agent 未纠正；虽然 Inbound Mapping 的数量与父子关系说明已进入 Provider 输入，Agent 仍以口径不明停止。此证据归属 Agent 规划/工具调用表现，Collector 与 Hosted CI 未被触达，不判定其缺陷。

截至本次执行，真实 Provider Mapping 接入已实际验证但原始业务 HVR 失败，且 UI HVR、文件 Oracle、Candidate 生命周期仍未完成，CC-M4-07 不申请关闭。

---

## 7. Prompt 精简及原始 HVR-06 真实 Provider 追加结果（2026-12-03）

| 项目 | 结果 |
|---|---|
| M2/M3 定向自动化 | PASS，84 tests，0 failures / 0 errors；日志 `debug_logs/cc_m407_prompt_trim_tests_verified.log` |
| System Prompt 规模 | 42,265 → 19,930 字符（-52.85%）；非 Mapping 指令 24,977 → 3,178 字符（-87.28%） |
| Tool Schema 规模 | 14,296 → 10,715 字符（-25.05%）；去除 description/title 后结构完全一致 |
| Agent Provider 用量 | Thread 5520: 853,106 Token / 15 requests；Thread 5717: 250,825 Token / 11 requests（描述性运行比较，非隔离因果基准） |
| Retriever 结果 | 返回字段和分页契约没有删减；实际去重回复字符 299,789 → 69,753。两个 Thread 的工具轨迹与数据量不同，不作为响应裁剪效果证明 |
| 工具执行 | Thread 5717：Retriever 14 次、Office 3 次；先有 2 次 Office 计划格式错误，后续通用继续指令后成功进入 Collector/Hosted CI |
| Candidate | version 1872/v1，`partially_verified`，附件 SHA 与记录一致；70,222 bytes，SHA `0cbf58b0949b84b0dd892795efbc8dedb12e31194bd738fd3cc3a8cfca25b09f` |
| 独立 Oracle | FAIL：入库明细 354 行中产品编码/名称为空；汇总 252 行，Oracle 为 285 行；出库 1,174 行和月度订单数匹配 |
| 生命周期/UI | 未执行 Accept、Finalize、Current 切换、下载；Shell 真实 Provider 运行不等于 UI HVR。HVR-06 FAIL，UI HVR NOT COMPLETED |

实际 Provider、Context、Schema、Collector receipt、Candidate SHA 及 Oracle 结果见 [本轮执行报告](evidence/CC-M4-07/HVR06_prompt_trim_20261203/HVR06_Prompt_Trim_Execution_Report.md) 及同目录原始证据。运行时包含四份相关 Mapping，关系与数量口径已进入请求；Agent 最终没有将入库托盘子关系列入 collections，故 Collector 收到的数据中入库产品 Many2one 目标数为 0。此为该次 Agent 数据依赖规划未落实已知关系的直接证据。未据此增加 Prompt、运行时业务门禁或新组件。

## 8. HVR-06 Candidate 1873 确认与最终附件追加记录（2026-12-03）

负责人指示使用既有、独立 Oracle 已通过的 Candidate 1873，不重新生成。Thread 5721 的真实 `llm.thread.generate()` 分别接受 Candidate 及执行 Finalize。状态从 `partially_verified` 到 `accepted_current`，随后到 `finalized`；验证等级仍为 `PARTIALLY_VERIFIED`。Final 附件 17353、73,473 bytes，SHA-256 `8c372672324637c1b35211ecd0d1e47bb17162635579da6b4534f439b6b1d004` 与 Candidate SHA 相同。Accept 耗时6.274秒，Finalize耗时5.199秒。未重新生成文件，也没有浏览器下载事件。详情见 `evidence/CC-M4-07/HVR06_closeout_20261203/closeout_result.json`、`agent_run_trace.json`、`provider_sdk_audit.jsonl` 及 Candidate/Final 附件副本。

## 9. HVR-07 CMR — GPT-6 Luna 实际运行（2026-12-03）

本次结果为 **FAIL / 未完成**，不属于 Provider 连通性失败。Thread 5724 使用模型 `gpt-6-luna`、`reasoning_effort=none`；14个 Provider 请求全部收到响应，没有 Provider 错误。请求上下文载入 Inbound/Outbound Order 两份 v1.1 Mapping（Inbound 看起来与本任务无关；加载原因 UNKNOWN）。Agent 用量：输入294,584、输出2,984、缓存输入244,480、总计297,568 Token；调用耗时42.067秒，含 Thread 设置总耗时42.209秒。账单费用 UNKNOWN。

Agent 共13次工具调用：Retriever 11次且全部为 `describe`，没有 Retriever 业务记录 `search`；不过第一次 Office `export_records` 参数包含根查询、关联 collections 和输出表的 Collector 计划。由于 `workbook_source=current` 对应的是未版本化的原始模板附件，工具在 Collector 执行前返回 `This upload has no accepted, versioned workbook.`。第二次改为 `create` 后收到 `office_context_unavailable` 阻断。Collector、Hosted CI、Candidate、输出 XLSX、文件 Oracle 和 UI 下载均未触达。仅原空白模板完成了 A4 纵向单页打印基线检查，不代表输出版式验收通过。

现有源码显示 M2 `edit` 能读取初始私有模板，并附带同一轮成功 Retriever 结果；M3 `export_records` 则使用新空白载体或已接受的 Current。本轮 Agent 没有进行业务记录查询。Office action 描述对“读 Odoo + 编辑上传模板”的混合任务存在潜在路由歧义，但单次运行不能证明该描述是唯一原因。没有修改产品代码或运行规则。实际 Tool Call、回执、Oracle 输入及根因分析见 [HVR-07 CMR 验证报告](evidence/CC-M4-07/HVR07_CMR/HVR07_CMR_Verification_Report.md)。
