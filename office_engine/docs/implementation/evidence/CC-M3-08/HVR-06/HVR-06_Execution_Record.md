# HVR-06 — CC-M3-08 后真实 UI 重测记录

**日期：** 2026-12-01  
**状态：** **BLOCKED / NOT PASS**（Candidate 已创建；独立 Oracle、Accept、Finalize、下载未完成）  
**Thread：** `llm.thread_4655`  
**环境：** 本地 Odoo `http://127.0.0.1:8091/odoo`，开发库 `odoo18e_llm`；Administrator；真实 Provider OpenAI `gpt-5.6-luna`；`odoo_record_retriever` 与 `office` 两工具。

## 1. 原始用户业务任务

本次从真实 UI 输入，不附加技术答案：

> 我统计 HOYMILES 主项目2026年6月至9月的仓储业务情况。按照订单日期统计已确认的入库订单和出库订单，不包含服务类订单及测试项目。生成一个 Excel 文件，包含三个工作表：
>
> 1. 月度汇总：按月份和产品汇总月份、产品编码、产品名称、入库数量、出库数量、结余数量；结余为当月入库数量减当月出库数量；同一月、同一产品只保留一行，按月份、产品编码升序排列。
> 2. 入库订单明细：订单编号、Ref、订单日期、产品编码、产品名称、数量。
> 3. 出库订单明细：订单编号、Ref、订单日期、产品编码、产品名称、数量。
>
> 月度汇总另列每月入库订单数和出库订单数。所有数量均为产品数量，不统计托盘数量。

Agent 询问如何排除测试项目。用户仅作业务澄清：“只统计 HOYMILES 主项目。测试项目不属于这个主项目的记录一律排除；不把其他包含 HOYMILES 字样的项目纳入，也不额外扩大项目范围。”用户没有向 Agent 提供模型名、字段名、关系路径、Domain、技术查询答案或 Oracle 数字。

该范围与已接受的 HVR-06 Oracle 基线一致：HOYMILES 主项目（项目 ID 1）；日期 `2026-06-01 <= date < 2026-10-01`；已确认；按订单类型排除服务类。独立 Oracle 基线为 225 张入库单及 354 行入库产品明细、619 张出库单及 1,174 行出库产品明细。基线出处：[HVR06_05_scope_oracle_20261127.md](../../CC-M4-05/HVR06_05_scope_oracle_20261127.md)。三表多根 TV 的范围、Oracle 和三次生成结果见[已接受的 TV 报告](../../../../verification/TV_MultiRoot_Nested_JSON_HVR06_20261127.md)。这些 Oracle 事实保留给工程核验，不曾发送给受测 Agent。

## 2. 实际调用过程

1. 页面显示 Provider 为 OpenAI GPT-5.6 Luna、模型 `gpt-5.6-luna`、Tools `(2)`；UI 工具列表中选中 Retriever 和 Office。
2. Agent 先用 Retriever 探索业务对象与字段，然后就测试项目口径向用户澄清。
3. 用户确认只统计 HOYMILES 主项目，不扩大到名称包含 HOYMILES 的其他项目。
4. Agent 首次读取出库集合时报告共 619 条，但仅收到 500 条，表示需要继续收集剩余记录及明细。
5. 日志出现一次 Retriever `INVALID_QUERY`：`domain must contain valid Odoo domain terms`，diagnostic id `3c2ba2db7f144426b96cf033b2e0da20`。页面随后显示 Agent 无法完成入库产品明细读取。
6. 用户只发送通用的“请继续完成这项任务”指令；没有给出技术字段或修复参数。Agent 后续生成 Office Candidate。

该无效 Domain 错误确实发生，但它没有阻止最终 Candidate 创建。当前证据不能还原 Provider 实际错误 Domain 的各项参数，也不应把该错误扩写成已确定的字段/模型根因。无凭据的 Provider HTTP 状态及工具错误节录见 [`provider_http_and_tool_error.log`](provider_http_and_tool_error.log)。

## 3. Candidate 回执（真实 UI）

真实 UI 中 Office 工具 `call_0aQ42At6x5Nckte5unwRqiFx` 返回：

| 回执字段 | 实际值 |
|---|---|
| 操作 | `export_records` |
| Candidate Version | `1524` |
| Candidate 状态 | `partially_verified` / `candidate_review_required` |
| 文件名 | `completed_workbook.xlsx` |
| Candidate SHA-256 | `ebb0ccb8d6c342fe8c2192d8365af99ce6c7fbf0c28cdbfc33b15ab16824a660` |
| Provider input SHA-256 | `8765c9813e9a3917b518b7cdbd933dde62ed0215e44e5088e42f7b0e5d40bde6` |
| Collector 根记录数 | 844 |
| 关系记录数 / 配对数 | 1,528 / 1,528 |
| Handoff | 540,524 bytes；SHA-256 `12091974ebf43a21fbe9e97f71cfe8b88b4ef9afe15fa8482fd86095c6308b5a` |
| 本地诊断 | `INSUFFICIENT_EVIDENCE`；原因：当前请求未表达可独立验证的语义转换规则；记录工作表数为 4 |
| Provider Responses | `resp_0df64cc4eeb8cbcb016b0e7b73535887d0a8cb9f6e4708a27b`，状态 `candidate_received` |
| Hosted CI | 19 个 CI call IDs；Input 15,413 tokens，Output 5,123，Reasoning 5,100，总计 20,536；耗时 109,401 ms |
| 远端清理 | `completed` |
| Candidate 生命周期 | `operation_executed=false`；`current_version_id=false`；`last_valid_version_id=false`；`delivery_state=not_finalized` |

这些值来自当前 Odoo UI 中已展开的 `office` Tool Result，不是依据 shell、ORM 或附件数据库读取推算。页面截图与包含完整脱敏回执的 DOM 快照分别见 [`candidate_thread.png`](candidate_thread.png) 和 [`candidate_thread_snapshot.txt`](candidate_thread_snapshot.txt)。

**与用户要求的差异观察：** 原任务明确要求三张工作表；工具回执记录工作表数为 4。因为实际 XLSX 未能打开，无法确定第四张表的名称、隐藏状态、内容或是否影响业务验收，也没有检查任一实际工作表的行和值。该计数是需要解释的直接观察，不能替代完整文件检查。

## 4. 文件下载、确认与独立 Oracle

未能获得实际 XLSX 文件内容。内置浏览器的下载事件首先返回安全控制拒绝信息，核心原文为：

> Browser Use could not complete this action because a browser security check was unavailable. ... The download approval gate did not grant access. The browser could not determine the origin for this operation.

没有使用 shell/curl、Playwright 独立浏览器、ORM 读取附件或其它旁路下载。随后在已登录页面对工具回执给出的 URL 操作，页面导航到 `/web/content/15809?download=true` 并显示 `404 Not Found`；回退后落在登录页，Administrator 登录页面显示 “Oops! Something went wrong.”。临时认证检查有效，但本次 UI 登录失败的确切服务端原因没有取得；不把它猜作已证实的 CSRF 根因。失败页面截图见 [`login_error.png`](login_error.png)。

因此，本次没有：

- 对实际工作簿执行独立 Oracle（逐订单、逐产品值、分组汇总、排序及月度单据数）；
- 在 UI 审阅后 Accept Candidate；
- Finalize、真实下载或下载文件 SHA/可读性检查。

没有人工设置 Candidate 状态。管理员临时认证信息在结束时通过原哈希恢复，临时密码未存入代码、报告或 Git。浏览器下载错误和 404 页面文字另存于 [`browser_download_observation.txt`](browser_download_observation.txt)。

## 5. 判定及证据边界

### 判定

**HVR-06：BLOCKED / NOT PASS。** Agent 已走到正式 `office.export_records` Candidate 生成路径；这证明数据 handoff 和文件生成步骤被调用，但不是用户业务任务完成证据。Candidate 当前未进入用户审阅后确认、未 Finalize、未下载，业务结果正确性仍为 **UNKNOWN**。

### 事实与原因分类

| 观察 | 可确认结论 | 不能确认的内容 |
|---|---|---|
| Retriever 返回一次 `INVALID_QUERY` | 查询 Domain 格式无效；Agent 后续继续到 Office Candidate。 | 原始 Provider 参数和确切哪个 domain term 出错；该错误是否造成最终结果缺失。 |
| 回执 844 roots、1,528 relation records | 本次 Collector/Handoff 回执的数量事实。与此前 Oracle 基线的总订单数一致。 | Candidate 各表是否完整、订单明细与数量是否逐项正确。 |
| Candidate receipt 为 `INSUFFICIENT_EVIDENCE`，`worksheet_count=4` | 语义结果未独立核验；回执工作表计数为 4，而需求为 3。 | 第四张表内容/可见性及其对任务结果的实际影响。 |
| 浏览器安全 Gate 未授予下载能力，URL 页面 404 | 当前 UI 会话未能提供可核验的文件下载。 | 404 是路径映射、附件访问、会话状态还是资源问题；根因 UNKNOWN。 |

没有证据显示 CC-M3-08 新增代码破坏了 Collector/Handoff 或 Candidate 生命周期。也没有足够证据声称其已完整修正最终交付体验。此报告不提出或启动新的下载机制、验证器或技术路线；关闭状态由负责人评审决定。
