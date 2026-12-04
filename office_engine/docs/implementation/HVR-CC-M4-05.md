# CC-M4-05 人工验证记录（HVR）

## 1. Verification Metadata

| 字段 | 值 |
|---|---|
| Intent ID | CC-M4-05 |
| CC Version | v0.2 Frozen |
| IHR | `IHR-CC-M4-05.md` |
| ATR | `ATR-CC-M4-05.md` |
| Module | `office_engine_m2` / `office_engine_m3` |
| Environment | `odoo.conf` 指定的 `odoo18e_llm`，Odoo HTTP 8091 |
| Provider / Model | OpenAI GPT-5.6 Luna / `gpt-5.6-luna`；HVR-01～03 原始回执见既有记录，HVR-02 修复后轨迹见 `evidence/CC-M4-05/HVR02_postfix_ui_trace_20261124.md`；HVR-04 首次失败 Thread 2730 与复测 Thread 2807 分别保留，复测轨迹见 `evidence/CC-M4-05/HVR04/HVR04_rerun_thread2807_20261124.md` |
| Browser | `mcp__node_repl__js` 控制 Codex Desktop 内置浏览器；Odoo tab ID `2`；可读取快照、点击、下载 |
| HVR 执行时的 Odoo 用户 | Administrator（依负责人 2026-11-24 明确指示执行）；该角色结果不代表非管理员权限验收 |
| Verification Date | 2026-11-27（早期历史尝试按原记录保留） |
| Human Verifier | Codex 通过 Odoo UI 操作 Administrator 会话；不声称由负责人本人点击 |

## 2. Human Verification Contract Baseline

| CC 引用 | 标题 | 状态 |
|---|---|---|
| HVR-01 / CC-TEST-002 | 简单自然语言数据导出 | PASS（Administrator 路径；15/15 记录身份及字段与 Oracle 一致；Accept、Finalize、下载 SHA 一致。M2 结构等级仍为 `PARTIALLY_VERIFIED`，已如实披露） |
| HVR-02 / CC-TEST-003 | 多条件、跨模型关联、分组汇总与分页完整性 | PASS（修复后 Thread 2655：148 父记录/296 明细/296 关系对；296 行与 12 汇总组匹配 Oracle；v889 经 UI Accept、Finalize、下载，SHA 一致。保留 M2 总体 `PARTIALLY_VERIFIED` 级别） |
| HVR-03 / CC-TEST-004 | 同一 Thread 多轮追加、修改与业务纠正 | PASS（Administrator 路径；日期局部更改后其余条件保留；15 订单、30 明细、10 汇总组与 Oracle 一致；Accept、Finalize、下载 SHA 一致） |
| HVR-04（负责人追加） | 出库订单导出及同 Thread 追加产品明细描述 | Thread 3666 按用户最新澄清的订单日期及“名称包含 Hoymiles 的相关项目”范围，v1/v2 数据内容分别通过 Oracle，Accept/Finalize/真实下载完成；但 v2 的新增“产品明细描述”列处于隐藏状态，Agent 两次 UI 格式修正均未生成新 Candidate，故本次补测 FAIL。Thread 2730、2807 及此前 `o_date` 结果作为历史记录保留，不覆盖 |
| HVR-05（负责人追加） | 入库订单三轮连续 Excel 操作 | Thread 3307 v1/v2/v3 文件与独立 Oracle 核对：225订单身份、旧7列及目标位置逐单匹配；v3 v1285 已 UI Accept、Finalize、下载。数据验收通过；新列实际标题为 `Target Location`，Candidate 总体验证等级仍为 `PARTIALLY_VERIFIED`，均如实披露 |
| CC-TEST-005～008 | 生命周期、最终文件、消息可见性及兼容性 | 已按实际范围验证；明细见第 6 节及 ATR |
| CC-TEST-009 | STD-03 整体门禁 | 保持待负责人评审；HVR-04 目标业务结果 FAIL，早期失败及 CC-TEST-001/007、Administrator 执行范围等既有偏差仍保留；冻结 CC 保持原样，未宣布关闭 |

## 3. Current Human Verification Status

| 字段 | 值 |
|---|---|
| Human Verification Required | Yes |
| Required Scenarios | 冻结 CC 原要求 3 项；负责人追加 HVR-04、HVR-05 |
| PASS / FAIL | HVR-01～03：既有3项 PASS（Administrator 范围）；HVR-05 三轮数据与生命周期验收通过（标题差异披露）；HVR-04 最新补测 FAIL（新增业务列隐藏且未能通过 UI 生成修正版）。旧 HVR-04 Thread 2730/2807 失败均保留 |
| BLOCKED / PARTIAL | 文件 Candidate 的 Office 状态保留 `PARTIALLY_VERIFIED`。HVR-04 的内容 Oracle 通过，但用户可见交付未通过；两次格式修正调用无 Candidate。HVR-05 第三轮目标位置数据 Oracle 通过，文件 SHA 与 Candidate 一致 |
| NOT RUN | 本次请求的 Accept、Finalize、实际 UI 下载均已执行；失败的是 HVR-04 后续修正 Candidate，未通过时未手工改文件或绕过生命周期 |
| Current Valid Evidence | HVR-04 Thread 3666 两轮下载件、独立 Oracle、隐藏列检查、两次 UI 修正失败轨迹；HVR-05 v1285 UI 下载、Oracle 及 Finalize 轨迹。此前 Thread 2730/2807、v1284 关系路径失败等原始证据继续保留 |
| Evidence Baseline Status | HVR-05 第三轮当前数据结果通过；HVR-04 两轮内容正确但最终交付仍不满足可见性要求。CC-M4-05 整体继续等待负责人评审，不改写冻结 CC，不宣布关闭 |

## 4. Human Verification Coverage Matrix

| Scenario | 状态 | 实际执行 | 证据 / 阻断 |
|---|---|---|---|
| HVR-SCN-001 简单数据导出 | PASS（Administrator；不替代非管理员权限验收） | Thread 2529。初次输出工作表缺失，保留失败；有界恢复后 Candidate v807。Oracle 核对 15/15 唯一记录 ID 及报价编号、客户、日期、未税金额全部一致；Odoo UI Accept、Finalize、再次下载，Candidate/Finalize/下载 SHA 一致 | `evidence/CC-M4-05/browser_hvr_admin_retest_20261124.txt`；`evidence/CC-M4-05/HVR01_admin_final_报价导出.xlsx` |
| HVR-SCN-002 多条件、关系、分组与分页完整性 | PASS（Administrator，修复后） | Thread 2655。Agent 从自然语言形成有效查询及关系/聚合计划；Collector 交付 148 父记录、296 明细和 296 关系对；明细 296 行、12 汇总组、所有身份/值/关系与隐藏 Oracle 一致。v889 经真实 UI Accept、Finalize、下载，候选及下载 SHA 一致；M2 overall 状态仍按回执为 `PARTIALLY_VERIFIED` | `evidence/CC-M4-05/HVR02_postfix_ui_trace_20261124.md`、`HVR02_postfix_final_v889_oracle_verification.json` |
| HVR-SCN-003 多轮追加、修改与业务纠正 | PASS（Administrator；不替代非管理员权限验收） | Thread 2500。用户把日期局部收敛至 2026-11-02，Agent 保留客户、状态、字段与汇总范围。Candidate v805；Oracle 核对 15 笔订单、30 条明细、10 个客户/商品汇总组均一致；Odoo UI Accept、Finalize、下载文件 SHA 一致 | `evidence/CC-M4-05/browser_hvr_admin_retest_20261124.txt`；`evidence/CC-M4-05/HVR03_admin_final_odoo_draft_quotes_2026-11-02.xlsx` |
| HVR-04 订单导出及同 Thread 追加明细描述（负责人追加） | FAIL（Thread 3666 最新补测） | 最新用户澄清范围下，v1287/v1290 的248条记录身份及业务值与 Oracle 匹配，旧列逐格保持；但真实下载 v1290 的新增“产品明细描述”列隐藏。两次 UI 请求均未生成修正 Candidate；失败的 edit 调用因空 `source_query` 对象被 M3 作为数据导出计划处理，并被缺失 tables 拒绝。Thread 2730/2807 原 FAIL 与 Outbound Date 零记录结果继续保留为历史 | `evidence/CC-M4-05/HVR04/HVR04_96_round2_final_download_oracle_20261127.json`、`HVR04_98_visibility_correction_attempts_20261127.txt`、IHR-026 |
| HVR-05 入库订单三轮连续操作（负责人追加） | PASS（数据与生命周期；保留表头差异） | Thread 3307；v1/v2 为既有下载件，v3 v1285 经真实 UI 下载且 SHA 匹配。225订单身份及原7列不变，4,547条实际明细位置逐单 Oracle 差异0。输出列标题实际为 `Target Location`，不是中文原词；Candidate 状态 `PARTIALLY_VERIFIED` | `evidence/CC-M4-05/HVR05/HVR05_59_v1285_oracle_comparison.json`、`HVR05_60_finalized_v1285_ui_20261127.txt`、IHR-026 |

## 5. Verification Scenarios

按冻结 CC §3.2、§8 的 HVR-01～03 执行。场景输入、测试数据、预期 Oracle、用户角色与步骤均须在实际执行前留存；不把未执行场景写成结果。

## 6. Verification Run History

HVR-01 有真实 UI 场景提交尝试记录（同一自然语言任务提交 2 次），两次均在 Odoo UI 返回 `Lost connection to AI service. Please try sending your message again.`；无工具的 `READY` 连通性控制也返回相同错误。关闭提示后线程仍为空，未见 Provider 响应、工具执行、Candidate 或下载文件。是否有请求到达 Provider UNKNOWN。用户明确要求本轮用 Administrator 路径继续，因此该执行不满足冻结 CC 的普通业务用户验收边界；不把这一角色偏差隐藏，也不记为 HVR PASS。HVR-02/03 未执行。合成夹具与独立 Oracle 仍按 `evidence/CC-M4-05/fixture_setup_verification_20261123.txt` 留存。

**路由修复后的追加尝试：** Thread 2498 通过 UI 选中 OpenAI GPT-5.6 Luna / `gpt-5.6-luna` 及 `odoo_record_retriever`、`office`，发送 HVR-01 自然语言任务。页面短暂显示 `AI is thinking...`，随后空 Thread；再点击 New Thread 时显示 `Odoo Session Expired`。Provider 是否收到请求 UNKNOWN，不据此认定修复后链路通过或将其归因于路由。具体记录见 `evidence/CC-M4-05/browser_session_expired_hvr_attempt_20261123.txt`。HVR-01 仍 BLOCKED，HVR-02/03 未运行。

**本轮追加 HVR-01～03（2026-11-23）：** HVR-01 Thread 2498 与 HVR-02 Thread 2499 都到达可见 Office 执行回执，但 Hosted Code Interpreter 返回不完整，没有可交付 XLSX；两项按端到端业务目标均为 FAIL。HVR-01 的“未确认”表述有业务语义歧义，且无文件可供 Oracle 核验，因此不据 160 与 148 的差异单独断言模型选择错误。HVR-02 Retriever/handoff 计数为 148/296，但不等于文件完整性通过。HVR-03 Thread 2500 第一轮仅有未核验的 Agent 文件声明；第二轮聚合版本被 identity-column 校验拒绝；第三轮日期修正发送后没有可见消息/回复，随后页面转到登录表单。没有一次 Accept、Finalize 或下载。详见 `evidence/CC-M4-05/browser_hvr01_03_attempts_20261123.txt`。所有尝试使用 Administrator，不能替代冻结 CC 要求的普通业务用户验收。

**复测 HVR-01～03（2026-11-24）：** 当前 Browser 会话以 Administrator 执行，明确按负责人的最新指示。HVR-01 与 HVR-03 通过真实 UI 完成 Accept、Finalize、下载，并经独立 Oracle 核对，结论 PASS（管理员范围）；HVR-02 在两个独立 Thread 重跑，查询返回 148/296，但因 Office 计划和 Provider 输出完整性失败而未交付，结论 FAIL。具体调用 ID、Provider response/request ID、Token 用量、Candidate 版本、SHA、Oracle 结果均见 `evidence/CC-M4-05/browser_hvr_admin_retest_20261124.txt`。当前发送/会话链路可用；2026-11-23 历史 Session/CSRF 事件的精确触发原因仍 UNKNOWN。HVR-01/03 的 `PARTIALLY_VERIFIED` 文件验证等级保留在记录中，不称为全量结构验证。

**HVR-02 修复后重测（2026-11-24，Thread 2655）：** 保留 v844 失败文件并独立核对。工作表 `报价商品明细` 缺 `__office_parent_id` / `__office_record_id`；首个差异为 `B4`（S00002 客户实际 Red、Oracle Blue），全表有 264 条 expected/actual 行实例不匹配、132 个订单值不匹配；`客户商品汇总` 的 12/12 组都不符。数据源计数完整，故障位于 Hosted Code Interpreter 需要自行重建父子关联的交接表示，表现为文件生成错联；验证器拒绝正确，没有放行错误文件。该结论与更早已不可取回的 2026-11-23 工作簿分开，不将历史文件的触发原因外推。

最小修复后，Agent 在真实 UI 根据用户自然语言形成计划，得到 148 个父记录、296 条明细和 296 个父子关系对；明细集合、关联身份/字段值及 12 个分组全部与隐藏 Oracle 相符。Candidate v889 projection `VERIFIED`，整体状态保留 `PARTIALLY_VERIFIED`；UI Accept `call_ZYZpTyEfRRMUPaNKtHJNGAnQ` 后 Current/Last Valid 为 889，Finalize `call_9z69Axp4ASbQz5cFNTvo3Kyw` delivered。Candidate、Finalize 和真实下载 SHA 均为 `c39b9f8ec009eef8a8e3871ceba2cdc62ed889a3a6fdae50dbe0ccfc6a233e1`；下载件 Oracle 二次核验 PASS。Provider response/request、output tokens、handoff SHA 与精确调用计划见 `evidence/CC-M4-05/HVR02_postfix_ui_trace_20261124.md`。M3 最终自动化回归 80 tests、0 failed、0 error（ATR-RUN-018）。

**负责人追加 HVR-04 首次执行（2026-11-24，Thread 2730）：** 按 UI 原文执行两轮请求。首轮 discover/describe 找到目标模型和所需字段，但第一次项目等值查询 0 条后，Agent 将条件放宽为 `ilike`，命中合成子项目 7 单并生成 Candidate v890。隐藏 Oracle 显示精确 `HOYMILES` 项目按 Order Date 有 228 单 / 382 明细、按 Outbound Date 有 0 单；日期含义有实质差异，应由 Agent 澄清。Candidate 的 `projection_verification=VERIFIED` 只覆盖错误范围下的 7 行，整体为 `PARTIALLY_VERIFIED`。未接受该 Candidate。第二轮 UI 消息成功进入 Provider；Agent describe 明细与产品模型后请求 Office `edit`，工具以 `A current Office workbook upload is unavailable.` 拒绝，因 v890 尚未 Accept 为 Current。没有第二个 Candidate、Accept、Finalize 或真实浏览器下载。**Thread 2730 首次执行 FAIL**，后续 Thread 2807 复测见第 8 节。完整调用轨迹、请求/响应证据边界、Oracle 与截图见 `evidence/CC-M4-05/HVR04/`。

## 7. 历史阻断与当前状态

历史阻断：此前 `mcp__node_repl__js` 中的 `setupBrowserRuntime()` 返回 `setupBrowserRuntime is not defined`；原始证据保留在 `evidence/CC-M4-05/browser_preflight.txt`。该结果只说明当时那个入口失败。

当前状态：HVR-01/02/03 的既有真实 UI 与 Oracle 结果保留。Thread 2807 两轮 UI 与生命周期步骤完成，但原 HVR-04 条件是 `o_date`（Outbound Date），project ID 1 该月为 0 条，正确行为应报告无记录。Thread 2807 却输出 7 行合成 project ID 29，故 HVR-04 业务判 FAIL。用户后来贴出的 `date` 查询只作为 Order Date 对照，结果为 228 单/382 明细，不更改冻结 HVR 条件。Thread 2730 失败及其他偏差继续保留；CC-M4-05 整体仍待负责人评审。

## 8. HVR-04 复测（Thread 2807）

**Thread 2807 原复测记录：** 文件、调用、Oracle 和 SHA 事实保留在复测报告。其最初评估采用名称包含 Hoymiles 的范围；最新核对用户指向的 project ID 1 后，证实原 Oracle 范围包含了测试项目，不能作为目标业务 PASS。更正细节见 `evidence/CC-M4-05/HVR04/HVR04_scope_recheck_20261124.md`。

## 9. HVR-04 ORM 范围复核与更正

HVR-04 的日期条件是此前确认的 `o_date`（Outbound Date），project ID 1 在 2026-09 为 0 单/0 明细。用户后来贴出的 `date` Domain（Order Date）由 ORM 原样执行得 228 单/382 明细，仅作日期字段对照，不更改 HVR 条件。Thread 2807 的下载文件只有 7 行，全部属于合成 project ID 29；地址、城市、邮编均为 False，产品名称包含 `M4TV-...`。

故 HVR-04 是查询范围错误：冻结验收条件 `o_date` 下目标为零行，Agent 不应生成工作簿；Thread 2807 却生成了 7 行合成 project ID 29。用户后来贴出的 `date` 对照结果为 228 单/382 明细，但不修改原验收条件。之前将 7 行对宽泛 contains Oracle 的一致性判为业务 PASS，是错误结论。Candidate v936/v937、Accept、Finalize、下载 SHA 及文件值事实保留；HVR-04 最终状态为 FAIL，CC 整体不关闭，提交负责人评审。

## 10. HVR-05 三轮入库订单操作（2026-11-25，Thread 3289）

| 轮次/验收点 | 实际结果 |
|---|---|
| 运行前条件 | Codex 内置浏览器真实 Odoo UI、Administrator、OpenAI GPT-5.6 Luna / `gpt-5.6-luna`、Tools (2)：`odoo_record_retriever` 与 `office`。Agent 自主询问日期语义和 Hoymiles 项目歧义；用户只作业务澄清，未提供技术模型、字段或关联路径。 |
| 第一轮查询与文件 | Agent 正确选定 HOYMILES 主项目、2026-06-01 至 2026-09-30、已确认状态及要求的 4 列，生成 Candidate v1114、228 个投影行。独立 ORM Oracle 显示目标“入库订单”应为 225 条（225 inbound + 3 条 service 被错误混入 228 查询）。因此业务范围不正确，HVR-05 第一轮 FAIL；`projection_verification=VERIFIED` 仅说明 228 条所选数据与对应投影匹配，不代表 228 条都符合用户要求。 |
| Candidate 生命周期 | v1114 通过真实 UI 对话被拒绝；第一次带解释的拒绝没有被 Office 契约接受，精确发送“拒绝”后回执 `candidate_rejected`。Current、Last Valid 未变化；没有 Accept、Finalize 或下载。 |
| 第二、三轮 | NOT REACHED：没有正确 v1 可作为连续修改基线，不在错误 Candidate 上继续。 |
| 根因 | 已确认直接原因：Office `source_query.domain` 缺少“仅实际入库订单”的子类型条件；该查询在项目/日期/确认状态范围内返回 225 条入库订单和 3 条 service 记录。Agent 为什么没有从可用元数据规划该条件，现有可见证据不足，深层认知原因 UNKNOWN。 |
| 结果与状态 | **HVR-05 FAIL（第一轮）；HVR-05 第二、三轮 NOT REACHED。** 本次不修改代码、Prompt、Domain 语义、验证器或冻结 CC。CC-M4-05 保持未关闭，等待负责人评审。 |
| 证据 | IHR-022；`evidence/CC-M4-05/HVR05/04_round1_oracle_scope_comparison.json`；Thread 快照、Candidate 与拒绝截图及 SHA 见 ATR §13。 |

## 11. HVR-05 第二轮修复后复测（Thread 3307，2026-11-26）

获批最小修复后，真实 Provider 在同一 Thread 中对第二轮“增加关联入库单据完成状态和日期”的请求，首次在最终调用中规划了 Many2one `collections`；主表保持每单一行。Source scope 继续限定 HOYMILES、2026 年 6–9 月、已确认、入库订单。结果为 225 个源订单、224 个关联入库单及 224 个父子关系对。

候选 v1187 经真实 UI Accept、Finalize 和 Odoo 附件原生 Download。下载文件 SHA 与候选 SHA 相同。独立 ORM Oracle 核对 225/225 记录身份；与 v1 对比，订单编号、Ref、订单日期、托盘数量完全一致且逐列零差异；关联完成状态 217“是”/8“否”，日期 217 行非空并全部与 Oracle 的完成日期匹配。v1 与 v2 的 225 个身份集合相同，无缺漏、重复或额外记录。Oracle 及对比数据见 `evidence/CC-M4-05/HVR05/HVR05_12_round2_oracle_comparison.json`。

**第二轮数据结果：通过独立 Oracle 核对。** Office 内建回执仍为 `PARTIALLY_VERIFIED` / `INSUFFICIENT_EVIDENCE`，没有将其改写成 VERIFIED。另记录一项字面差异：输出表头为“入库单完成日期”，原任务用词为“入库单生效日期”；值匹配已确认的完成日期口径。

**第三轮：等待业务澄清。** 同一 Thread 已收到新增“目标货位”指令。Agent 发现单据级目标位置与明细行目标位置是两种不同口径，尚未检索或调用 Office；等待负责人选择后继续。现场截图与同 Thread 快照见 `evidence/CC-M4-05/HVR05/HVR05_13_round3_business_clarification.png` 和 `HVR05_13_round3_thread3307_pending.txt`。HVR-05 三轮全流程验收尚未完成，CC-M4-05 保持开放。


## 12. HVR-05 第三轮续测（Thread 3307，2026-11-27）

| 项目 | 实际结果 |
|---|---|
| 业务口径 | 负责人已澄清为入库明细行级“目标位置”。本轮沿用 v2 的 225 张订单、225 行及既有 7 列；新增的目标位置按每张订单关联明细的实际目标位置去重拼接。未向 Agent 提供模型名、字段名、关联路径或预计算值。 |
| Agent 与正式工具链 | 在同一 Odoo UI Thread 3307、真实 GPT-5.6 Luna Provider 下，Agent 经 Retriever 元数据/查询及 Office `export_records` 路径生成 Candidate v1284。Office 回执报告 225 条根记录和 708 条关联数据。前序失败与修正后的调用轨迹见 `evidence/CC-M4-05/HVR05/HVR05_43_round3_tool_trace_20261127.txt`。 |
| Candidate | 文件 `入库订单_第三轮候选.xlsx`，附件 ID 14642，SHA-256 `01cc31f26b7f0d988bf9b308fe748e3cc2665d08c120a6a1a87317fdaa531892`。状态 `PARTIALLY_VERIFIED`；这不是独立业务数据正确性结论。Provider request/response ID、Token 和时长见 IHR-024。 |
| 下载及 Oracle | Odoo 页面仅给出 `sandbox:/web/content/14642?download=true`。内置 Browser 对页面可见下载链接的 `downloadMedia()` 调用被 URL 协议策略拒绝，仅允许 `http:`、`https:`，并明确禁止用其他入口、curl、ORM 或原始 CDP 绕过。实际 XLSX 尚未取得，不能检查 225 行旧值保留、每单目标位置去重拼接，也不能执行独立 Oracle 对照。原始阻断见 `evidence/CC-M4-05/HVR05/HVR05_50_browser_download_policy_block_20261127.txt`。 |
| 生命周期 | v1284 未 Accept、未 Finalize、未发布；Current 仍为 v1187。 |
| 判定 | HVR-05 第三轮 BLOCKED，业务结果 UNKNOWN；本次不是业务 FAIL，也不是 PASS。取得实际下载 XLSX 并完成 Oracle 核验后再继续。 |

## 13. HVR-04 补测状态（按 2026-11-27 指令顺序）

HVR-04 补测尚未开始。负责人要求先完成 HVR-05 第三轮；当前轮因内置 Browser 禁止获取 `sandbox:` 下载文件而未完成。为维持既定顺序并确保以真实下载件验收，本轮尚未向 HVR-04 Thread 提交补测指令。取得并核验 v1284 后再执行 HVR-04 补测；原 HVR-04 历史 FAIL 与业务验收口径保持不变。


## 14. HVR-05 第三轮文件身份与关联路径复核（2026-11-27）

用户手工提供的 `HVR05_52_round3_manual_download.xlsx` 的 SHA 为 `41cb4abe5357e39ad5f3fe517284701530d3956175d416dfa234aca055d6b14f`，与 v1284 回执 SHA `01cc31f26b7f0d988bf9b308fe748e3cc2665d08c120a6a1a87317fdaa531892` 不同；实际文件与旧 v1198 被拒绝文件 SHA、字节数相同，故不能作为 v1284 验收件。旧 v1198 的已知 Oracle 差异为108/225单，本结论不外推到 v1284。文件为何对应旧版本仍 UNKNOWN。

只读 ORM 复核确认：708 条是225张订单下354条产品明细与354条托盘记录的合计；其 `cspaceid` 全部为空。此次“入库明细行级目标位置”的 Oracle 路径为225张订单关联224个 Picking，Picking 下有4,547条唯一库存移动明细；目标字段路径为每条库存移动的目标位置名称。4,547行均有位置名称，按225单逐一比较既有 Oracle，行数与去重位置集合差异均为0。

展开的 v1284 Office 参数选择的是订单→产品明细→托盘记录及 `cspaceid`，没有取得4,547条库存移动明细。故708不是 Collector 对同一明细集合的截断，而是 Agent 选择了不同的数据关系与字段；当前 Candidate 的数据计划不能满足已验证的目标位置口径。另因手工文件 SHA 与 v1284 不一致，无法对 v1284 做文件级 Oracle 验收。v1284 未接受、未发布，Current 保持 v1187。证据与完整关系口径见 `evidence/CC-M4-05/HVR05/HVR05_55_round3_download_and_orm_relation_audit_20261127.md`。

**后续状态：** 请重新从 Thread 3307 最新的版本1284链接下载并提供独立文件，先验证 SHA。只有 SHA 对应正确候选后，才继续检查225张身份、旧7列、目标位置并决定是否 Accept/Finalize。HVR-04 仍按顺序待 HVR-05 完成后执行。

## 15. 后续 HVR 结果：HVR-05 第三轮与 HVR-04 补测（2026-11-27）

本节更新第 13～14 节之后的执行状态；旧章节仍保留当时记录，不再代表当前状态。此次没有改动产品代码、Prompt、Tool Schema、下载策略或业务数据。

| 场景 | 实际验收结果 |
|---|---|
| HVR-05 第三轮文件身份 | Thread 3307 Candidate v1285 的 SHA 与实际 Odoo UI 下载件一致：`09d8b0d3ab282bf96117ac282edf0bee64bd66506998d60d54a3c62720a26ac2`。独立 Oracle 对照 JSON SHA-256：`879b2cadf8dbde46d35e20f42df6cc6c276c336d1b41e0d1c0b34a741ce9882a`。 |
| HVR-05 订单与原有数据 | 225/225 个订单身份与 Oracle 相同；v2 原有7列的表头和值全部保留，0 单元格差异；新增目标位置按225单逐单匹配，0 差异。4,547条库存移动明细逐单归属及目标位置集合与 Oracle 一致；219单有位置、6单为空。 |
| 708 与4,547的统计口径 | 708 = 354条入库订单产品行 + 354条托盘记录；该关系子图不是目标位置数据，也不是分页截断。正确目标位置路径为225订单→224个 `stock.picking`→4,547条 `stock.move.line`。最终 handoff/receipt 为4,771条节点记录（224个 picking + 4,547条明细）。明细路径、字段取值及逐单对照见 `evidence/CC-M4-05/HVR05/HVR05_55_round3_download_and_orm_relation_audit_20261127.md` 与 v1285 Oracle JSON。 |
| HVR-05 生命周期与呈现 | 用户在独立核验后，于真实 Odoo UI 接受 v1285 并 Finalize；最终版本1285已发布并下载。新增列实际标题为英文 `Target Location`，任务原词为中文“目标货位”，字面标签差异披露。Office Candidate 回执仍是 `PARTIALLY_VERIFIED`，不以独立 Oracle 结果改写系统回执。 |
| 下载策略边界 | 先前 v1284 的 `sandbox:` 链接无法由 Browser `downloadMedia()` 读取，策略错误见 `HVR05_50_browser_download_policy_block_20261127.txt`。v1285 验收文件通过 Odoo Discuss 附件的 UI Download 路径取得；未改产品下载机制，也未用 curl、ORM 或其他浏览器替代。 |
| HVR-04 第一轮 | Thread 3666。用户澄清按订单日期，并包含项目名称带 Hoymiles 的相关项目；Agent 自主发现项目并查询248单。v1287 UI 下载 SHA：`393a70debd1217e69a1b63dc052602b22eb5fea790cbfbb44abbcdccde2b2c4`。Oracle 核对248/248身份、5个业务字段和值，空白保持空白，0差异；Accept、Finalize、UI 下载完成。 |
| HVR-04 第二轮数据与生命周期 | v1290 Candidate 与 UI 下载件 SHA 均为 `5b2b87d9c3e38a3af7b1ee29eb26eabe9152ebba2f5199dc0146225d467dd419`。Oracle：248/248身份，旧5列逐格与 v1 一致，435条产品明细逐单匹配，订单 id 3565 无明细并保持空白；数据检查通过。v1290 已 Accept、Finalize 并下载。 |
| HVR-04 可见性与失败修正 | 下载 XLSX 的 `产品明细描述` 列 `hidden=true`；辅助列 `__office_record_id` 隐藏不计作缺陷。Oracle 重核输出 `data_status=PASS`、`presentation_status=FAIL`、整体 `FAIL`，JSON SHA-256 为 `852bed88869eb7e2a89f181f1dba64130786ba503114ec2de0921beea546227d`。两次 UI 格式修正均未生成 Candidate。第二次调用参数虽然包含 `action=edit`、`workbook_source=current`，也带有空 `source_query`、空 `tables`；工具实际回执为 `action=export_records`、`export_rejected` / `export_plan_or_integrity_invalid`，提示缺少 tables plan。当前 v1290 未被修改。新增列为何最初被写成隐藏仍 UNKNOWN。调用与截图见 `HVR04_98_visibility_correction_attempts_20261127.txt`、`HVR04_99_visibility_correction_failure_20261127.png`；实际 UI 下载事件见 `HVR04_100_ui_download_event_20261127.txt`。 |
| 当前判定 | HVR-05 第三轮的数据、连续性和生命周期核对通过，保留 `Target Location` 英文表头差异及 Candidate `PARTIALLY_VERIFIED` 状态。HVR-04 补测 **FAIL**：数据值正确，但新增业务列不可见，且 UI 未能生成显示修正版本。旧 Thread 2730/2807、v1284 错误关系计划、早期下载策略阻断均保留为历史。CC-M4-05 未关闭，等待负责人评审。 |

## 16. 负责人结论及后续 HVR-04 / HVR-06（2026-11-27）

本节更新当前状态；此前章节保留为历史记录。

### HVR-05 关闭

负责人接受 HVR-05 第三轮结果并批准关闭 HVR-05。v1285 数据、225 张订单、原7列保持、4,547条库存移动明细目标位置关系、Accept / Finalize / 下载均按第15节证据完成。新增列标题实际为英文 Target Location；负责人裁定其为非阻断缺陷并要求记录。此标签差异不改变 HVR-05 的关闭决定，也不把 Candidate 的 PARTIALLY_VERIFIED 回执提升为 VERIFIED。

### HVR-04 根因与补测

1. v1290 的“产品明细描述”列处于隐藏状态。文件层直接原因是 XLSX 第6列的 hidden 属性为 true；该列在先前工作簿中曾承担隐藏身份数据用途。Hosted Code Interpreter 最终执行代码未持久化，故生成时具体如何继承该属性仍 UNKNOWN。
2. Thread 3666 中明确的 Office 参数是 action=edit，但同一调用带有空的 export 专用 source_query / tables，运行时却返回 action=export_records 并要求 tables plan。该错误发生在 Office 工具分派/运行时行为边界；不是 Agent 把 action 写成 export_records，也未执行数据重查。
3. 现有分派实现 office_action.py:44 以 action 是否等于 export_records 决定进入 M3 Collector；其他动作交由 M2。Schema 和 Agent 指引现明确：对既有工作簿的纯编辑选 edit，导出专用参数可空，不需重新取 Odoo 记录或 tables plan。
4. 修正后真实 UI edit 调用收到 action=edit 回执，基于 current workbook 创建 v1324，未调用 Collector。该调用随后通过 Accept、Finalize 和标准 Odoo Discuss 下载完成。
5. 10:35 发生错误时正在运行的服务端代码/注册表快照未留档。当前源码分派及修复后 UI 结果符合 action 优先契约；但究竟是当时运行实例未加载该版本，还是运行期其他分派状态，历史运行时根因不能唯一确认（UNKNOWN）。不把推测写成已证实事实。

v1324 仅将第6列设为可见，248 个订单身份、249 行结构、全部单元格和其他列可见性均与 v1290 相同。Candidate 与实际 Odoo UI 下载 SHA 为 f3c193fd8568b6a5b3f4accd27857803dd6e4de7c2c3613557a6945a32a09d9e。真实 UI 完成 Accept、Finalize 和附件下载；Oracle PASS。具体证据见 evidence/CC-M4-05/HVR04/HVR04_108_root_cause_and_fix_20261127.md 与 HVR04_104～107 文件。M3 自动化回归 ATR-RUN-019 为90 tests、0 failed、0 errors。

据此，HVR-04 补测 PASS；之前范围、数据和可见性失败历史全部保留。

### HVR-06 当前执行结果

Thread 3784 的首次 Candidate v1325 仅有出库订单、出库产品明细和非月度产品汇总，缺少入库订单明细与按月的双向数量、结余及订单数；因不符合原任务，已在真实 UI 拒绝，未 Accept / Finalize。

同一 Thread 后续 Agent 报告入库443、出库1,546，与独立 ORM 范围 Oracle 不符。Oracle 在 HOYMILES 主项目、订单日期2026-06-01至2026-09-30、已确认条件下得到：入库基础228条，其中 inbound 225、service 3；出库基础619条，其中 outbound 619。符合 HVR 的订单明细行数分别为入库354、出库1,174。Oracle 方法及证据见 evidence/CC-M4-05/HVR06_05_scope_oracle_20261127.md。

Agent 随后报告关联明细查询因 INVALID_QUERY 失败，并指出 fields 参数名被生成成无效的 fields [。mail.message 保留了工具调用开始与最终说明，没有保存原始 Provider tool arguments，故这一参数根因只能标为 Agent 报告、未能原始报文独立证实。没有完整关联明细、三表工作簿、候选、Accept / Finalize 或下载。

当前 HVR-06 判定为 FAIL / 未完成；不得以 v1325 文件可读或订单分页完成代替业务验收。现阶段尚未开始单元格级月度 Oracle 对照。真实 UI 证据见 HVR06_02～04。

**当前 HVR 状态：** HVR-04 PASS；HVR-05 CLOSED（负责人批准，英文表头记录为非阻断缺陷）；HVR-06 FAIL / 未完成。CC-M4-05 尚未关闭。



## 17. HVR-06 Thread 3786 续测与多根数据路径 RCA（2026-11-27）

本节更新第16节的 HVR-06 状态。保留 Thread 3784 v1325 被拒绝及 Thread 3785 的分页/关联列表漂移历史。Thread 3786 在真实 Odoo UI、Administrator、OpenAI GPT-5.6 Luna、`odoo_record_retriever` 与 `office` 下重新执行；执行者只作项目/服务类业务澄清，没有提供技术模型、字段或关系答案。

| 环节 | 实际证据与结果 |
|---|---|
| 根记录查询 | Agent 查询 HOYMILES 主项目、日期 [2026-06-01, 2026-10-01)、已确认及各自订单类型。Retriever 消息534670返回225/225入库；534672/534674返回500+119=619/619出库。订单产品明细 Oracle 为354/1,174行。 |
| 第一次 Office 计划 | 消息534676以入库订单为唯一根，但月度列引用未选字段，出库表源未在关系计划中声明。工具以 `export_plan_or_integrity_invalid` 拒绝；没有文件操作。 |
| 第二次 Office 计划 | 消息534692/534694/534696重查根记录后，消息534698仍把一个不存在的出库订单关系字段挂在入库根上。校验返回 `The selected collection field is not a supported relation on its parent model.` 没有 Candidate。 |
| 新建工作簿尝试 | 用户消息534700要求使用新建工作簿流程。该轮实际只有 `discover`（534702），没有完整记录重查或 Office 调用；助手534704声称本轮已重新取得完整数据，不受持久化调用轨迹支持。没有 Candidate、Accept、Finalize、下载。 |
| 共同根只读核验 | Registry 找到的 `statement.period` 关系覆盖目标记录0；`stock.picking` 覆盖224/225入库、616/619出库；其他已扫描共同关系对象覆盖0。不存在能据此完整承载本范围225/619身份的已验证共同关系根。详见 HVR06_08 JSON。 |
| create 契约 | fileless `action=create` 的服务端函数确实会附加本轮 Retriever 结果，但直接注册 V1/Current。M3 Agent 指引禁止其用于 Odoo 导出，T-M3-VERSION-001 也要求 M3 导出走 Candidate。不能把它作为本次合法绕行方式。 |
| 当前结论 | HVR-06 **FAIL / 未完成**：订单根范围正确，但产品明细、月度汇总和三张工作表未生成。无文件可做独立 Oracle，业务结果、公式/聚合、用户确认及最终交付均未验证。CC-M4-05 仍开放。 |

完整 RCA 和证据路径见 `evidence/CC-M4-05/HVR06_09_multi_root_export_root_cause_20261127.md`。HVR-05 保持负责人批准关闭；`Target Location` 英文列名差异仍为非阻断缺陷。HVR-04 保持 v1324 真实 UI 下载 Oracle PASS。


## 20. HVR-06 Thread 4179（CC-M3-06 关闭后真实 UI 续测，2026-11-27）

本节追加多根嵌套数据交付实施完成后的 HVR-06 真实 Agent UI 试跑结果。CC-M3-06 已获负责人批准关闭；其组件集成证据不代表 HVR-06 业务验收通过。本节不覆盖 Thread 3784、3786 的历史结果。

| 验收环节 | 实际证据与判定 |
|---|---|
| UI 环境 | Thread 4179，Administrator，真实 Odoo UI（`localhost:8091`），OpenAI GPT-5.6 Luna / `gpt-5.6-luna`。Thread 绑定 `odoo_record_retriever` 与 `office`。未向 Agent 提供技术模型、字段、Domain 或关系路径；只确认项目、订单日期、状态、订单类别及数量口径。最终页面截图见 `evidence/CC-M4-05/HVR06/HVR06_12_thread4179_final_ui_20261127.png`，SHA-256 `8c960c1075cd15ad15948322906c4fb06cd08401738b6d1564a45a3a8fa6324f`。 |
| 根记录 | Agent 的正式 Retriever 查询返回225/225入库订单，出库订单500+119=619/619。独立只读 Odoo ORM Oracle 对相同范围得到225和619；该阶段通过。 |
| 入库产品依赖 | Agent 曾收到无效 Domain（544817），随后以正确父订单集合查询到354条父级产品记录（544833），但因父级产品关联为空而停止。独立 ORM Oracle 证实354条父级行的产品关联为空；其 One2many 下另有354条实际产品明细，产品关联缺失0、数量总和与父级计算数量总和均为78,404。代码中对应关系见 `addons/worlddepot/models/inbound_order.py:631-654,737-760`。Agent 未读取该子级数据，因此入库产品字段要求未满足。 |
| 出库第一次查询 | 工具调用544845被 `INVALID_QUERY` 拒绝。随后544849/544851/544853返回500+500+200=1,200行；各页请求的父订单ID列表大小617/627/627，结果计数1174→1200。合并后1,174唯一行、26重复，与Oracle相比缺7行、多7行，且关联到2个范围外订单。 |
| 出库范围重试 | 544857/544861/544863每页的父订单ID列表大小626/627/628，结果计数1170→1173。合并后1,173唯一行、无重复；Oracle为1,174行，缺2行、多1行，并包含1个范围外订单。`has_more=false` 因而不能证明源集合完整。 |
| Office 与交付 | 本 Thread 没有 Office Tool Call；没有进入多根 Collector/Handoff、Hosted Code Interpreter、Candidate、工作簿验证、Accept、Finalize 或下载。无 Excel 可做独立 Oracle 核验。 |
| 用户可见答复 | 最终回复没有交付文件，并直接展示了技术模型名、字段名及关联对象名；还把父级产品关联为空表述为入库侧没有可核验产品来源。ORM 已证实更深一层产品行存在。本项另构成技术过程未对业务用户保持透明的问题；不改变数据失败判定。 |
| 判定 | **HVR-06 FAIL / 未完成。** 根订单查询正确；入库 Agent 未继续查询真实子级产品行，出库分页反复生成不同父订单ID集合并导致身份差异。用户要求的三张表及业务结果均未交付。 |

脱敏 Tool Execution 参数、调用 ID、分页回执及 Oracle 比对见 `evidence/CC-M4-05/HVR06/HVR06_12_thread4179_tool_trace_20261127.json`，SHA-256 `4424d61bf275958b788402cd815f9497e02b661f0d498810029895f0845d85eb`；最终真实 UI 截图如上。持久化线程没有本轮 Provider HTTP request ID，因此不将 `tool_call_id` 冒充 Provider request ID。

本次未修改产品代码、Prompt、Tool Schema、业务数据或候选生命周期。HVR-06 失败发生在完整 Office 数据集形成之前；CC-M3-06 多根交付的 Provider 组件集成已按其 CC 关闭，但其在本次自主 Agent E2E 中没有被调用，故该项业务链验证为 NOT REACHED，不能归因为该组件已失败，也不能将组件集成 PASS 等同于 HVR PASS。CC-M4-05 保持开放。

### HVR-06 Candidate 1873 后续确认交付（2026-12-03）

负责人接受已由独立 Oracle 核对通过的 Candidate 1873，并要求不重新生成文件。Thread 5721 经既有 Agent/Office 工具链完成 Accept 和 Finalize：状态先到 `accepted_current`，随后为 `finalized`；验证等级仍是 `PARTIALLY_VERIFIED`。Final 附件 ID 17353、73,473 bytes，SHA-256 为 `8c372672324637c1b35211ecd0d1e47bb17162635579da6b4534f439b6b1d004`，与 Candidate SHA 完全相同。该结果证明 Shell 驱动的确认及附件交付路径成功；没有观测浏览器实际下载事件，UI 下载体验仍未验证。证据：`evidence/CC-M4-07/HVR06_closeout_20261203/closeout_result.json`。


## 21. HVR-07 — CMR 国际公路运输运单生成（登记及执行记录，2026-12-03）

**原始登记状态：REGISTERED / NOT STARTED。** 以下前半部分保留任务首次登记时的状态和范围；负责人随后授权执行，实际结果追加于本节末尾。

### 验证目标与输入

- 验证 Office Engine Agent 能否依据一张真实、已确认的出库订单，自主获取相关业务数据，按 CMR 运单栏目业务含义填写空白 Excel 模板并完成文件交付。
- 模板：`/Users/lijianqiang/Downloads/CMR_A4_Template.xlsx`。执行时应从测试库 `odoo18e_llm` 选择并记录一张具有代表性的已确认出库订单；本次登记未选单、未读取模板内容。
- 任务：使用上传的 CMR Excel 模板，生成英文 CMR Consignment Note；从系统读取可确定的业务数据，填入对应栏目；系统没有或无法确定的信息留白并说明待补内容，不编造；保留栏目编号、边框、合并单元格、版式和 A4 纵向单页打印设置；签名、盖章及实际收货确认栏目留空；生成 Candidate 供审核、确认与下载。

### 执行与验收边界

- 使用现有 Agent、Mapping、Retriever、Collector、Hosted Code Interpreter；Agent 自主发现模型、关系、字段和含义。不得向 Agent 提供预制 CMR 字段映射、查询方案或计算答案。
- 不开发 CMR 专用组件，不修改产品代码、Prompt、Mapping、Tool Schema，不增加规则、门禁或业务特例；不新建 CC、不重复 HVR-06。
- 不以浏览器登录问题阻断核心能力验证。验收需通过独立 ORM Oracle 对照业务数据，并对生成工作簿执行版式及打印效果检查。
- 通过标准：栏目语义正确、已填数据与订单及关联数据一致、未知信息留空且无虚构、原模板格式和单页打印属性保留、Candidate 经过用户审核和确认后完成最终交付。
- 执行记录需包含 Agent 模型、Retriever / Office 工具调用数、Agent 与 Hosted CI Token、可观测的 API 费用、实际耗时，以及模板、Candidate、最终文件、Oracle 和版式检查证据。不能从现有计量数据取得的费用应如实记为 UNKNOWN。

### 首次登记时未执行事项

以上为登记当时事实，不代表后续未执行。登记时尚未查询 Odoo、选择订单、读取模板内容、创建 Thread/Candidate、调用 Provider、执行 Oracle、检查打印布局或进行 Accept / Finalize / 下载；不改变当时的 HVR-01～06 历史状态。

### 2026-12-03 GPT-6 Luna 实际执行结果

完整证据及判定见 [`HVR07_CMR_Verification_Report.md`](evidence/CC-M4-07/HVR07_CMR/HVR07_CMR_Verification_Report.md)。本次真实 Agent 使用模型 `gpt-6-luna`，建立 Thread 5724；进行了14次 Provider 请求、13次工具调用（Retriever 11次，Office 2次）。Retriever 请求全部是 `describe`，没有单独的业务记录 `search`；第一次 Office 请求确实提交了根查询、关系 collections 和输出表的 Collector 计划，但未版本化的上传模板被当作 `workbook_source=current` 交给 `export_records`，收到 `This upload has no accepted, versioned workbook.`，在进入 Collector 之前失败。第二次请求改为 `create`，被 `office_context_unavailable` 阻止。Agent 最终答复确认未取得订单数据、没有文件。

Provider 用量：输入294,584、输出2,984、缓存输入244,480、总计297,568 Token；任务调用耗时42.067秒，含 Thread 设置总耗时42.209秒。没有 Hosted CI 调用、Candidate、输出 XLSX、文件 SHA、输出 Oracle 或 UI 下载；其账单金额 UNKNOWN。只对原始空白模板完成了A4纵向单页打印基线检查，不计为 Candidate 版式验收。HVR-07 判定 **FAIL / 未完成**。

直接失败是已拟定的 Collector 查询计划被工作簿来源契约拒绝：上传的初始模板不是已接受 Current。Agent 随后改路由为 create，却未执行数据查询或保留模板。Schema/指引将 `edit` 描述为不读取 Odoo 的工作簿修改、将 `export_records` 描述为读取 Odoo 的路径，可能造成混合任务路由歧义；单次运行不能证明它是唯一诱因。现有 M2 edit 可从初始私有上传开始并接收同一轮 Retriever 成功结果，但本轮未尝试此路径；M3 Collector 当前仅接受新空白载体或已接受的 Current，不能直接从未版本化的初始上传模板开始。未更改代码、Prompt、Mapping、Schema、业务记录或候选状态；不在本轮自行选定改造路线。
