# CC-M4-07 最终实施报告（阶段稿）

**日期：** 2026-12-03  
**依据：** 冻结的《CC-M4-07 — Business Semantic Mapping v0.2》  
**状态：** 阶段实施已记录；HVR-06 既有 Oracle 通过的 Candidate v1873 已经 Accept/Finalize，并核对最终附件与 Candidate SHA 一致（未观测浏览器下载）；HVR-07 GPT-6 Luna 任务未完成、无 Candidate。此报告不是 CC 关闭报告，CC 不关闭。  
**环境：** 本地 Odoo 开发环境，数据库 `odoo18e_llm`。

## 1. 已完成的工作

- 完善 Inbound Order、Outbound Order、Stock、Project、Contact 五份 Mapping 至 v1.1，添加中英日常业务别名、实际模型关联字段与方向、关系类型、目标模型、数据粒度，以及必要特殊业务语义和计算口径。
- 通过现有 M3 `LLMThread` 上下文装配机制按用户任务加载 Markdown 资产；未新增服务、公开工具、数据库模型或业务规则引擎。无匹配/无效资产仍保留 Retriever 动态发现。
- 对当前开发库关键关系边核对 24/24；对来源模型、字段、关系类型和目标模型保存了自动化审计证据。
- M3 111/111 与 M2 定向回归 17/17 通过。测试结果只证明代码和资产选择机制的自动化/定向范围。

## 2. 未完成的强制验收

真实 Provider 集成及原始 HVR-06 UI 验收未执行。本轮不存在 Mapping 生效后的真实 Provider 任务结果，因此不能报告业务任务达成，也不能比较 Mapping 前后 Agent 工具调用、Token 或端到端耗时。Playwright 已成功读取 Odoo 登录表单；自动提交专用测试账号凭据的调用在执行前被自动审批拒绝，要求用户本人输入并提交且不得通过其他工具绕过。未发生实际密码提交或登录尝试，详见 `ATR-RUN-012_playwright_login_review.txt`。

原始 Administrator 登录仍未恢复可用，但本 CC 已依用户指示新建专用 HVR 用户 id 1283，并保留其启用状态，作为本项目后续 HVR/E2E/模拟人工账号。该账号权限组/公司与原验收用户一致。用户报告已登录后，新 `/odoo` 导航仍重定向到 `/web/login`，因此当前浏览器会话尚未建立；本轮没有创建 HVR Thread、没有生成/确认/Finalize Candidate，也没有下载或 Oracle 结果。会话检查见 `ATR-RUN-011_session_probe.txt`。

## 3. 已知基线与边界

Mapping 前 Thread 5286 的持久化调用轨迹是 Retriever 12 次、Office 1 次，共 13 次工具调用；Hosted CI 回执为 24,987 tokens、109,662 ms。该次业务结果失败，Thread 没有独立 Provider SDK 请求审计，Agent 总 Token/完整端到端耗时 UNKNOWN。此数据作为历史参照，不作为 Mapping 后对照值。

CC-M4-07 的目标是降低重复发现并帮助 Agent 完成完整任务；关系说明准确和提示词成功注入本身不等于业务任务成功。Mapping 后的效果须以真实 Provider 计划、Collector 数据、Hosted CI 输出与独立 Oracle 及冻结 Candidate 生命周期结果判断。

## 4. 交付文件及证据

- 实施移交：[IHR-CC-M4-07.md](IHR-CC-M4-07.md)
- 自动化验收：[ATR-CC-M4-07.md](ATR-CC-M4-07.md)
- 证据目录：`office_engine/docs/verification/evidence/CC-M4-07_HVR06_20261203/`
- 五份提示资产：`office_engine/office_engine_m3/prompts/business_semantic_mapping/`

## 5. 当前状态与后续验收

本文件当前作为实施进度报告保存，不申请 CC-M4-07 关闭。真实 Provider 现已通过 Shell 路径执行，但 Agent 未完成业务任务；详见第 6 节。真实 UI HVR 作为独立项目仍未完成。没有 Candidate 或 Excel 文件，故下载 SHA 与文件级 Oracle 比对未触达。

## 6. Odoo Shell 真实 Agent 执行更新（2026-12-03）

负责人调整验收顺序后，本轮不依赖 UI 登录执行真实 Agent 任务。真实 Thread 5520 已经通过 GPT-5.6 Luna 完成实际调用；实际 Provider 请求证明四份相关 Mapping 已加载，模型发现和 `describe` 成功，但 Agent 没有完成分页/关联查询计划，且未调用 Office。一次 Retriever 参数错误未被纠正，随后 Agent 因其认为产品数量来源不明而停止。Agent 任务状态为 **FAIL**，不是认证或 Provider 连通性错误。

未调用 Collector、Hosted CI、Candidate、Accept/Finalize 或下载服务，因而没有实际 Excel 及可比较的文件 SHA。独立 ORM Oracle 只确认输入范围计数，不能代替文件级业务 Oracle；文件核验保持 NOT RUN。UI HVR 单独标记 NOT COMPLETED，不再作为本次 Shell 验收的前置条件。

完整过程、工具参数、返回、Provider 用量和 Oracle 计数见 `office_engine/docs/implementation/evidence/CC-M4-07/HVR06_shell_20261203/`。不修改代码、不新增门禁、不重复已经通过的自动化测试，也不据此次运行自行关闭 CC。

---

## 7. Prompt 精简与 HVR-06 追加报告（2026-12-03）

在原阶段记录后，基于 Thread 5520 RCA 完成 M2/M3 运行指引精简、Mapping 事实直接使用说明及 Office Schema 描述压缩；84/84 受影响自动化/定向回归通过。实测 System 指令字符减少 52.85%、非 Mapping 指令减少 87.28%、紧凑 Schema 减少 25.05%，Schema 结构保持相同。Agent 的 Thread-scoped Provider Token 由旧 Thread 的 853,106 降至新 Thread 的 250,825；两次调用数、返回内容和执行步骤不同，因此只作为真实任务观察值，不宣称纯 Prompt 因果收益。

新 Thread 5717 使用真实 Provider 和现有 Odoo Agent/Office 流程生成 Candidate 1872。Oracle 核对失败：入库产品编码/名称为空、月度汇总 252 行而预期 285 行；出库明细及月度单据计数符合 Oracle。Candidate 附件 SHA 与 version 字段一致。Agent 的来源 Mapping 已包含入库托盘产品子关系和数量计算口径，但其最终收集计划未声明该子关系；回执显示入库 Many2one 产品目标 0 条。这是本次业务结果失败，不能把文件生成、Candidate 状态或 Agent 的完成表述当作 HVR PASS。

未执行真实 UI、用户 Accept/Finalize、Current 切换或下载，因此最终 UI HVR 仍未完成，CC-M4-07 不关闭。详细证据及文件在 [HVR06 Prompt 精简与执行报告](evidence/CC-M4-07/HVR06_prompt_trim_20261203/HVR06_Prompt_Trim_Execution_Report.md)。本次未自行扩大修复范围或关闭 CC。

## 8. HVR-06 交付与 HVR-07 CMR 验收追加记录（2026-12-03）

### HVR-06 已有 Candidate 的确认交付

根据负责人指示使用已有且独立 Oracle 已通过的 Candidate v1873，没有重新生成。Thread 5721 通过现有 Agent/Office 路径完成 Accept 与 Finalize；Candidate 状态最终为 `finalized`，验证等级保持 `PARTIALLY_VERIFIED`。Final 附件 17353 为73,473 bytes，SHA-256与Candidate一致（`8c372672324637c1b35211ecd0d1e47bb17162635579da6b4534f439b6b1d004`）。本次只证明 Shell 驱动确认与附件投递；没有观察到实际浏览器下载事件。证据位于 `evidence/CC-M4-07/HVR06_closeout_20261203/`。

### HVR-07 真实 Agent 执行

使用模型标识 `gpt-6-luna`、`reasoning_effort=none` 执行单次任务。Thread 5724 共14次 Provider 请求，均收到响应。请求上下文包含 Inbound/Outbound Order 两份 v1.1 Mapping（Inbound 的相关性未知）。Agent 调用 Retriever 11次（全部 `describe`，无单独的 `search`）和 Office 2次。第一次 Office `export_records` 请求本身包含根查询、collections 和输出表的 Collector 计划；但传入 `workbook_source=current` 时，上传模板尚不是已接受的版本化 Current，服务返回 `This upload has no accepted, versioned workbook.`，并在 Collector 前终止。第二次调用 `create` 被 `office_context_unavailable` 阻止。Agent 最终说明没有取得订单数据、没有生成文件。任务结果为 **FAIL / 未完成**，不是 Provider 连通性错误。

Agent Token 总计297,568（输入294,584、输出2,984、缓存输入244,480、推理0），调用耗时42.067秒，含 Thread 设置42.209秒；费用 UNKNOWN。Hosted CI、Collector、Candidate、输出 Oracle 和浏览器下载均未触达。只对输入模板完成A4纵向单页基线预览；候选模板版式不能判定。

**技术原因边界：** Retriever 没有完成记录查询，Collector 计划在数据读取之前被工作簿来源解析拒绝。M2 `edit` 可以解析初始私有上传并附上本轮 Retriever 成功读取结果；M3 `export_records` 的 `current` 要求已接受的版本化 Current，`new` 使用空白载体。现有 Office action 描述将 Odoo 读取与模板修改分开，可能促成混合任务误路由；但单次运行不能确认其为唯一原因。M2 edit 可用初始上传但不调用 Collector，M3 export 可调用 Collector 但不能直接以未版本化初始上传为输入，存在已由源码确认的工作流能力边界。没有证据指向 Retriever 查询执行、Collector 执行、Hosted CI、文件完整性或 Candidate 生命周期实现缺陷，因为这些路径未被成功触达。本轮未修改产品代码、Prompt、Mapping、Schema 或业务数据。

完整任务记录、调用序列、原始回执、Token 汇总、模板结构和 Oracle 源记录见 [HVR-07 CMR 验证报告](evidence/CC-M4-07/HVR07_CMR/HVR07_CMR_Verification_Report.md) 及同目录证据文件。CC-M4-07 不申请关闭，等待负责人评审后续路线。
