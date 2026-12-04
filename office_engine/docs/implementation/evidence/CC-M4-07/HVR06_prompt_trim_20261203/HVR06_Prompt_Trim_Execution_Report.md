# CC-M4-07 Prompt 精简与 HVR-06 执行报告

**日期：** 2026-12-03  
**数据库：** `odoo18e_llm`  
**Provider：** OpenAI GPT-5.6 Luna (`gpt-5.6-luna`)  
**Thread：** 5520（精简前基线）；5717（精简后真实任务）  
**结论：** 提示和 Schema 精简及 84 项定向回归通过；精简后 Agent 建立了 Candidate，但独立 Oracle 核验业务结果 **FAIL**。本次不是完整 UI HVR，不申请关闭 CC-M4-07。

## 1. 执行范围

按 Thread 5520 RCA 对 M2/M3 Agent 运行上下文做最小整理：合并重复的任务优先级、字段探索、分页、权限和文件生命周期说明；明确来源已确认的 Mapping 关系、业务语义和公式可直接使用；明确 Retriever 做必要的 discover/describe/少量只读样本核实，Collector 执行完整分页和关系组装，Hosted Code Interpreter 做业务计算及工作簿生成。保留用户业务决定权、当前 Odoo 权限、数据收集/传输完整性和 Candidate 生命周期。

Tool Schema 只缩短字段说明，没有删除属性、required 项、类型、枚举或功能。Retriever 的搜索/描述返回字段和分页契约未删减；其结果内容规模下降来自本次实际调用与数据范围，不是截断业务结果。

## 2. 精简前后实测对比

数据来自 Thread 5520、5717 实际 Provider 请求审计，不是静态源码估算。字符/字节量是请求序列化的直接测量；Token 为 Provider 返回值。

| 指标 | 精简前 Thread 5520 | 精简后 Thread 5717 | 变化 |
|---|---:|---:|---:|
| 首个 Provider 请求中的 System 消息 | 7 条 / 42,265 字符 | 6 条 / 19,930 字符 | 字符减少 52.85% |
| 其中非 Mapping 指令 | 24,977 字符 | 3,178 字符 | 减少 87.28% |
| 相关 4 份 Mapping 正文及前缀 | 17,288 字符 | 16,752 字符 | 减少 3.10%，Mapping 事实仍实际注入 |
| Retriever + Office Schema（紧凑 JSON） | 14,296 字符 | 10,715 字符 | 减少 25.05% |
| Schema 去除 description/title 后结构 | — | 与精简前完全相同 | 属性和能力结构保留 |
| 首个 Provider 请求 Prompt Token | 13,891 | 9,224 | 减少 33.60%（单请求上下文不完全相同） |
| Agent Provider 请求数 | 15 | 11 | 减少 4 次 |
| Agent 累计 Prompt / Completion / Total Token | 850,999 / 2,107 / **853,106** | 245,271 / 5,554 / **250,825** | 总量减少 70.60% |
| 全部 Thread-scoped SDK 请求（含一次无工具重排请求） | 16 次 / **872,498 Token** | 12 次 / **270,176 Token** | 总量减少 69.04% |
| Retriever 回复正文累计字符（去重 / 所有请求中的重复发送） | 299,789 / 2,146,414 | 69,753 / 446,189 | 分别减少 76.73% / 79.21% |

Retriever 回复字段与分页信息没有做裁剪；因此上表回复量变化表示两次任务实际工具轨迹不同，不能解释为响应序列化器本身节省的量。精简前任务没有到达 Office/Hosted CI；精简后任务到达 Hosted CI，因此两次 Agent Token 和运行结果不是受控的单变量性能实验。Hosted CI 本次另用 **40,467 输入 + 3,995 输出 = 44,462 Token**，没有与 Thread 5520 相同阶段的可比值。测得的 `llm.thread.generate()` 时长为首轮 49.358 秒、继续执行 87.245 秒，合计 **136.603 秒**；不包括两次调用之间的等待时间。

实测 Prompt 与 Schema 文件：

- [精简前 Thread 5520 System Prompt](before_thread5520_system_prompt.txt)
- [精简后 Thread 5717 System Prompt](after_thread5717_system_prompt.txt)
- [精简前 Provider Tool Schema](before_thread5520_tool_schema.json)
- [精简后 Provider Tool Schema](after_thread5717_tool_schema.json)
- [前后规模与 Token 机器可读对比](prompt_schema_context_comparison.json)

## 3. 回归结果

执行现有 M2/M3 定向测试并升级对应模块，测试库仍为 `odoo18e_llm`：

`0 failed, 0 error(s) of 84 tests`

完整日志：[cc_m407_prompt_trim_tests_verified.log](../../../../../../debug_logs/cc_m407_prompt_trim_tests_verified.log)。范围覆盖精简后的 Agent 指引、Mapping 注入和已知关系可用性、M2 Route B、Office Tool Schema、Retriever 静默/导出路径及保留的分页、权限和生命周期契约。

## 4. 精简后真实 Provider 任务轨迹

在 Thread 5717 以 Administrator 用户通过 `llm.thread.generate()` 运行原始 HVR-06 中文任务及此前已确认的项目范围澄清。实际请求使用精简后的 4 份相关 Mapping（Inbound、Outbound、Project、Stock），并向 Provider 提交 `odoo_record_retriever` 与 `office` 两个 Schema。没有把独立 Oracle、技术答案或人工生成的查询计划送入 Agent。任务由真实 Retriever、Collector、Hosted Code Interpreter 和现有 Office Candidate 路径执行；本轮未操作 UI。

第一轮中 Agent 调用了 Retriever 14 次。它先提交了两份格式有误的 Office 计划：第一次同时传单根 `source_query` 与多根 `sources`，工具返回 `export_plan_or_integrity_invalid`；第二次的 `sources` 含重复 root key，工具再次拒绝。随后只追加一条不含技术答案的普通继续指令，Agent 自行重试并成功进入 Collector / Hosted CI，生成 Candidate。

最终计划包含两个根：225 条入库订单和 619 条出库订单。完整 Collector 回执记录 844 条根记录、1,618 条关系记录、2,702 个关系关联；`dataset.json` 为 474,204 bytes。回执显示：354 条入库父产品行的 `product_id` 关联目标为 **0 条**。计划只收集父级 `inbound_order_product_ids` 的 `product_id` 与 `quantity`，未声明 Mapping 已列出的 `inbound_order_product_pallet_ids` 子关系，也未取得子行产品及每托盘数量。因此产品身份没有进入输入数据。Agent 虽然收到 Mapping 中“父行可能没有产品、产品可能在托盘子行”及计算口径，最终仍未将该关系放入收集计划。

## 5. Candidate 与独立 Oracle

通过 Odoo ORM 只读取得当前实际 Candidate 附件：

- Candidate：version 1872 / v1，状态 `partially_verified`；工具返回 `confirmation_required`。
- 文件大小：70,222 bytes。
- Candidate 保存的 SHA 与实际附件 SHA 一致：`0cbf58b0949b84b0dd892795efbc8dedb12e31194bd738fd3cc3a8cfca25b09f`。
- 文件：[candidate.xlsx](candidate.xlsx)。

使用此前独立 ORM Oracle 快照（`TV_MultiRoot_HVR06_20261127/oracle_raw_source.json`，未交给 Provider/Hosted CI）核对：

| 检查 | Oracle | Candidate | 结果 |
|---|---:|---:|---|
| 入库产品明细行 | 354 | 354 行，但产品编码、产品名称为空 | **FAIL** |
| 出库产品明细行 | 1,174 | 1,174，记录与值一致 | PASS |
| 月度产品汇总行 | 285 | 252 | **FAIL**（Oracle 差异：缺 142、多 109） |
| 6–9 月各月入/出库订单数 | 101/143、46/184、38/127、40/165 | 完全一致 | PASS |
| 汇总排序、数量来源一致性、可见产品重复项 | 符合 Oracle | 排序正确；父行数量一致性检查无差异；无重复可见身份 | PASS（对应检查） |

独立核验结果：[independent_oracle_result.json](independent_oracle_result.json)。Agent 最终答复称三个工作表已包含，但 Oracle 证明业务任务没有正确完成，因此 HVR-06 业务结果为 **FAIL**，不能以文件生成或 Candidate 存在判定通过。

Candidate 的运行时回执为 `INSUFFICIENT_EVIDENCE`，原因是当前语义变换没有独立验证证据；CC-M3-08 的既定精简方向没有把本地业务验证变成强制阻断。用户确认、Accept、Finalize、Current 切换、UI 下载均未执行；这份报告不代替真实 UI HVR。

## 6. 结论与归因

1. System Prompt 非 Mapping 部分缩短了约 87%，Tool Schema 描述缩短 25%，Schema 结构完整保留。Agent Provider 累计 Token 从 Thread 5520 的 853,106 降至本次 250,825；同时请求数、工具调用和返回内容轨迹也变化，故此差异是实际运行观测，不是单独归因于 Prompt 编辑的因果估计。
2. Mapping 的来源事实、关系和公式实际进入 Provider 请求，无需用户再次确认的表述也已出现；这没有保证 Agent 把入库托盘子关系纳入数据计划。
3. 本次业务失败直接发生在 Agent 的数据依赖/关系收集计划：所选父行的 Many2one 目标为空，Agent 未继续声明已知托盘子级关系。Collector 按收到的计划完整执行，回执精确反映该路径缺少产品目标；文件 SHA 与 Candidate 一致。没有证据表明数据文件传输损坏或 Office 把正确的产品数据写错。
4. 两个最初的 Office 参数错误被工具明确拒绝，通用继续请求后 Agent 自主修正格式并继续执行；这并未修正缺失关系。Provider 请求/响应无传输错误。
5. 不在本次继续增加 Prompt、Planner、校验器或业务特例。后续应将“Mapping 已在上下文但 Agent 未落实关系依赖”作为现有 Agent 规划缺口记录；本次不改 CC-M4-07 的冻结范围或业务标准。

## 7. 证据清单

- 原始 Provider 请求/响应审计：[provider_sdk_audit.jsonl](provider_sdk_audit.jsonl)（包含业务请求和返回内容，文件权限为仅当前用户可读）。SHA-256：以 `final_run_manifest.json` 为准。
- 首次完整上下文快照：[first_request_context_snapshot.json](first_request_context_snapshot.json)。
- 首轮实际调用轨迹：[agent_run_trace.json](agent_run_trace.json)。
- 同一 Thread 后续修正轨迹：[continuation_trace.json](continuation_trace.json)。
- Candidate、Collector、Token、耗时及 Oracle 状态：[final_run_manifest.json](final_run_manifest.json)。
- Oracle 逻辑采用既有 HVR-06 独立验证器；其历史完整文件及 Oracle 位于 `office_engine/docs/verification/evidence/TV_MultiRoot_HVR06_20261127/`，未修改历史证据。

