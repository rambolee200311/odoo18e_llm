# CC-M4-07 实施移交记录（IHR）

**日期：** 2026-12-03  
**依据：** 冻结的《CC-M4-07 — Business Semantic Mapping v0.2》  
**状态：** 五份 Mapping、通用加载机制及自动化/定向回归已完成；HVR-06 既有 Oracle 通过的 Candidate v1873 已经 Accept/Finalize 并核对最终附件 SHA；HVR-07 GPT-6 Luna 任务失败且未生成 Candidate，真实 UI 下载未触达。CC 不关闭。  
**环境：** 本地开发库 `odoo18e_llm`；Odoo UI `http://127.0.0.1:8091/odoo`。

## 1. 本轮完成

1. 五份源控 Markdown Mapping 更新为 v1.1：Inbound Order、Outbound Order、Stock、Project、Contact。补充日常中英文别名、具体关系字段及关系类型/目标模型，并依据源码加入必要的粒度、特殊语义和计算口径。普通字段字典仍由 Retriever `describe` 提供。
2. 通用加载机制按当前 Thread 用户消息中的别名选择相关 Mapping；系统提示说明 Mapping 是结构知识，不是筛选条件或业务决策。未命中、文件无效或无关任务不加载 Mapping，保留现有动态 Discovery 和纯工作簿编辑路径。
3. 对开发库 Registry 的 24 条关系边执行只读核对，结果 24/24 与资产描述相符。特别记录：`world.depot.outbound.order.pack.product.lot_id` 在当前 Registry 解析为 `_unknown`，`stock.production.lot` 不存在；Mapping 没有将它描述成可用的 `stock.lot` 关系。
4. M3 自动化回归最终 111/111 通过；M2 路由/编辑定向回归 17/17 通过。首次新增内容断言因预期短语与最终资产文字不一致而失败，修订后完整重跑通过；初始日志保留，没有作为最终结果。

## 2. 代码与资产

| 类别 | 文件 | 实施内容 |
|---|---|---|
| 通用加载 | `office_engine/office_engine_m3/models/llm_thread.py` | Markdown JSON front matter 读取、用户消息别名匹配、按任务加入相关 Mapping；读取/格式异常时跳过，不改变动态发现路径。 |
| 自动化测试 | `office_engine/office_engine_m3/tests/test_silent_retrieval.py` | 资产、关系边、别名、特殊语义、用户文本匹配、动态回退及非 Office 编辑路径覆盖。 |
| Mapping 资产 | `office_engine/office_engine_m3/prompts/business_semantic_mapping/{inbound_order,outbound_order,stock,project,contact}.md` | 五份中英别名与通用业务关系知识，均为 v1.1。 |
| 模块版本 | `office_engine/office_engine_m3/__manifest__.py` | 当前版本 `18.0.7.0.44`。 |

本轮未新增公开 Tool、ORM Mapping 模型、业务规划器、计算/报表引擎或运行时业务结果门禁；没有改变 Retriever、Collector、Hosted CI、Candidate 生命周期、用户确认机制及 M2 文件路径。

## 3. 尚未完成

- **真实 Provider Agent 任务：FAIL。** 已通过 Thread 5520 的实际 OpenAI Provider 调用验证 Mapping 加载及部分 Retriever 探索，但 Agent 未形成完整关联收集计划或生成文件。详细结果见第 4 节与 Shell 运行报告。
- **原始 HVR-06 业务文件验收：NOT COMPLETED。** 没有 Candidate/Excel，故文件 Oracle、Accept/Finalize、下载及 SHA 核验均未触达。
- **真实 UI HVR：NOT COMPLETED，单独记录。** 本次授权的 Odoo Shell 方法不操作 UI；UI HVR 保持独立未完成，不阻断已完成的 Shell Agent 运行结果记录。
- 认证与登录状况保留为此前 UI HVR 的历史记录，未在本次继续检查或处理；见 `ATR-RUN-009_authentication_state.txt`、`ATR-RUN-012_playwright_login_review.txt`。

## 4. 2026-12-03 Odoo Shell Agent 验收追加记录

按负责人最新指令停止认证操作，并通过现有 Odoo Shell/`llm.thread.generate()` 路径建立真实 Thread 5520。Provider 请求已实际包含 Inbound、Outbound、Project、Stock 四份 v1.1 Mapping，且传入了 `odoo_record_retriever` 与 `office` 两个 Provider Tool Schema。Agent 共 12 次 Retriever 调用，未调用 Office；未形成 Collector 计划，未进入 Hosted CI，也没有 Candidate 或文件。

本轮 Agent 自主发现模型并按项目/日期/状态查询；发现出库结果 619 条但只取 500 条，未继续分页。Agent 最后尝试的关联查询被返回 `INVALID_QUERY`，没有纠正；尽管 Inbound Mapping 已给出父子产品粒度及数量口径，Agent 仍以缺少统一业务事实停止。独立 ORM Oracle 复核入库订单/父产品行/子产品行分别为 225/354/354，出库订单/产品行分别为 619/1,174；未将结果提供给 Agent。

实际 Provider 原始 usage 共 872,498 tokens（含独立 Discovery 重排请求）；15 条 `office.llm.usage` Agent 回执共 853,106 tokens；三次生成约 90.7 秒。无 Hosted CI Token、无生成文件、无文件 SHA。业务结果 FAIL；因没有 Candidate，Accept/Finalize/Current/下载未触达。UI HVR 明确分开为 NOT COMPLETED，而不是认证阻断。完整过程和证据目录见 [HVR-06 Shell Agent Run Report](evidence/CC-M4-07/HVR06_shell_20261203/HVR06_Shell_Agent_Run_Report.md)。

负责人已要求将 user id 1283 的专用账号保留为本项目长期 HVR/E2E/模拟人工账号，不在本 CC 完成后停用。此前浏览器未建立可用登录态；负责人随后改为授权 Shell 验收，因此真实 Provider 已经执行，不再以登录状态作为其前置条件。原 Thread 5286 的失败历史保留。

## 6. HVR-06 Candidate 1873 后续交付与 HVR-07 执行结果（2026-12-03）

### HVR-06

按负责人授权复用 Oracle 已通过的 Candidate v1873，未重新生成。Thread 5721 经标准 Agent/Office 调用完成 Accept 与 Finalize；状态为 `finalized`，原验证等级仍是 `PARTIALLY_VERIFIED`。最终附件 SHA 与 Candidate SHA 一致，为 `8c372672324637c1b35211ecd0d1e47bb17162635579da6b4534f439b6b1d004`，大小73,473 bytes。Accept/Finalize 耗时分别6.274秒、5.199秒。Shell 路径证明附件交付成功，但没有实际浏览器下载事件。证据目录：`evidence/CC-M4-07/HVR06_closeout_20261203/`。

### HVR-07

使用 `gpt-6-luna` 对 Thread 5724 执行一次真实 Agent 任务，Provider 请求成功返回14/14，无 Provider 层错误。请求实际加载 Inbound/Outbound Order 两份 v1.1 Mapping（Inbound 与本任务相关性未知）。Agent 共调用 Retriever 11次（全部 `describe`，没有独立 `search`）与 Office 2次；首次 Office `export_records` 参数中带有完整根查询、关联 collections 和输出表计划。由于输入模板尚不是版本化 Current，`workbook_source=current` 返回 `This upload has no accepted, versioned workbook.`，未进入 Collector。第二次 `create` 被 `office_context_unavailable` 阻止。没有 Candidate、Hosted CI 调用、输出工作簿、业务 Oracle 结果或下载事件。任务判定 FAIL / 未完成；Token、耗时、回执和模板检查详见 [HVR-07 CMR 验证报告](evidence/CC-M4-07/HVR07_CMR/HVR07_CMR_Verification_Report.md)。

只对空白输入模板检查 A4 单页基线。没有修改产品代码、Prompt、Mapping 或 Schema，没有重试 Provider。现有源码显示初始上传可经 M2 `edit` 路径使用，但该路径没有 Collector；M3 Collector 路径要求 `new` 空白载体或已接受的 Current。工具/指引的 action 描述可能使“从 Odoo 获取数据并填写上传模板”的混合任务产生路由歧义，单次运行未能证明其为唯一原因。后续路线待负责人决定。

## 5. 证据位置

自动化日志、Registry 核对记录、初始失败日志及认证状态处理记录位于：

`office_engine/docs/verification/evidence/CC-M4-07_HVR06_20261203/`

本次真实 Provider Agent 执行、Thread 轨迹、Provider SDK 审计及独立 ORM 计数位于：

`office_engine/docs/implementation/evidence/CC-M4-07/HVR06_shell_20261203/`

逐项结果、旧运行基线和未完成范围见 [ATR-CC-M4-07.md](ATR-CC-M4-07.md)。

---

## 5. Prompt 精简及 HVR-06 真实 Provider 追加验收（2026-12-03）

依据 Thread 5520 RCA 精简 M2 Route B 与 M3 Office/Collector 指引，明确来源已确认 Mapping 事实无需重复确认，Retriever 只做必要元数据/少量样本探索，Collector 承担完整分页与关系组装，Hosted CI 承担计算和 Excel 生产。Tool Schema 的描述文字缩短，属性结构、required、类型及工具能力保持一致；Retriever 返回字段和分页契约未裁剪。

M2/M3 定向自动化结果为 84/84 PASS。精简后在同一 Odoo Shell Agent Thread 5717 实际调用 GPT-5.6 Luna、Retriever、Office、Collector 和 Hosted CI。Agent 初始两次 Office 请求格式错误，工具返回错误后通过一条不含技术答案的通用继续指令自行修正并生成 Candidate。Independent Oracle 判定业务结果 FAIL：入库 354 条产品明细的产品编码/名称为空，月度汇总为 252 行而 Oracle 预期 285 行；出库明细和月度订单数核对通过。实际附件 SHA 与 Candidate SHA 一致。Agent 未将 Mapping 已说明的入库托盘产品子关系加入 Collector plan，造成产品身份缺失；不据此宣称 Collector、文件传输或文件 SHA 有缺陷。

Candidate version 1872 处于 `partially_verified`，没有执行 Accept、Finalize、Current 切换或 UI 下载。业务任务及文件 Oracle 验收为 FAIL，真实 UI HVR 仍未完成，CC-M4-07 不关闭。完整差异、调用证据、Token 和报告见 [HVR06 Prompt 精简与执行报告](evidence/CC-M4-07/HVR06_prompt_trim_20261203/HVR06_Prompt_Trim_Execution_Report.md)。
