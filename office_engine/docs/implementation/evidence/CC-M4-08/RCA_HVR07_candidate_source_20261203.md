# HVR-07 Candidate 编辑来源 RCA 与最小修复

日期：2026-12-03  
范围：只分析 Thread 5761 的 Candidate v1902 编辑源选择及已确认的通用回退缺陷；CC-M4-08 保持 CLOSED。

## 结论

`input_file_ids=[]` 本身不表示源工作簿没有交给 Provider。M2 Responses Adapter 把工作簿作为 Responses `input_file`（base64 data URI）发送；`input_file_ids` 只记录另行上传并挂载到 Hosted Code Interpreter 的补充文件。本次没有补充数据文件，因此该列表为空是预期行为。OpenAI Code Interpreter 文档说明，模型输入中的文件会自动上传至 Code Interpreter 容器；容器 `file_ids` 是额外提供给代码执行环境的可选文件列表。[Code Interpreter 文档](https://developers.openai.com/api/docs/guides/tools-code-interpreter)

真正的问题是源工作簿选择不一致：Agent 明确要求编辑 Candidate v1902，并在 Office 调用中传入 `candidate_version_id=1902`；编辑服务没有接收该参数，而是解析 Accepted Current；由于当前没有 Accepted Current，它回退到原始上传模板。Provider 的输入摘要为模板 SHA `11e92c…82ed1`，与 v1902 输出 SHA `988255…eec2e` 不同。于是 v1903 是基于空白模板生成的，不是基于 v1902。

这是一个已确认的通用源选择缺陷：**显式指定的 Candidate 与服务实际选用的工作簿不一致时，服务仍继续执行并静默回退到另一个源。** 它不是由 `input_file_ids=[]` 引起，也没有证据显示 Adapter 丢失了其实际收到的输入字节。

## 执行证据

证据文件：

- `HVR07_GPT6_SOL_20261203/revision_run_manifest.json`
- `HVR07_GPT6_SOL_20261203/provider_sdk_revision_audit.jsonl`
- `HVR07_GPT6_SOL_20261203/Candidate_v1902.xlsx`
- `HVR07_GPT6_SOL_20261203/Candidate_v1903.xlsx`

Thread 5761 的执行记录显示：

1. Candidate v1902 输出 SHA 为 `98825561bf91d4924d3817f9690c4af571ed80695464138aefe3c65a942eec2e`，状态为 `partially_verified`。
2. 用户要求在当前 Candidate 上修改并明确“不要 Accept 或 Finalize”。Provider Tool Call 发出 `action=edit, candidate_version_id=1902`。
3. 新 Candidate v1903 的 Provider `input_sha256` 是 `11e92c52473685759555ecf8830547ee12e3e18943e2e6cb20a5e2718fd82ed1`，恰与原始空白 CMR 模板 SHA 相同；不是 v1902 SHA。
4. 该编辑调用记录 `input_file_ids=[]`，没有补充 JSON/CSV 等文件；但 Adapter 仍将 `input_xlsx` 作为 `input_file` 内联发送。Hosted CI 原始 Python 执行轨迹未随该 Thread 的保留证据一并保存，因此不能声称本次记录了容器目录清单；但 Provider 输入摘要和候选结果足以确定应用实际选用的是模板字节，而不是 v1902 字节。
5. v1903 输出 SHA 为 `77ca6c7dde93a87d46204af3dcb425a15d007ea3af1f05f47799452200ba8916`，本地独立检查显示其丢失了 v1902 中已有业务内容。

v1904 的实际运行记录在 `HVR07_GPT6_SOL_FINAL_20261203/agent_run_trace.json`：该文件记录 `candidate_version_id=1904`、状态 `partially_verified`、`current_version_id=false`、`last_valid_version_id=false`；Candidate 输出与附件 SHA 均为 `4d6b4e973b59ea72d933bc8f31be67650d0dd9aa2c488f8b655d5ad223d1bf55`。`run_manifest.json` 同时记载该 Thread 尚未观察到 UI 下载。此前独立工作簿检查确认 UN 3480 尚未显示在 CMR 正文。

## 源码原因

- `office_engine/office_engine_m2/services/edit_orchestrator.py` 的 `_resolve_edit_source()` 只解析 Accepted Current；若没有，就调用 `_resolve_initial_source()` 取原始上传。`execute_candidate_edit()` 随后把 `fresh["input_bytes"]` 和对应 SHA 传给 Adapter。
- 此前 `dispatch_office_action()` 没有把 `candidate_version_id` 传给 `execute_candidate_edit()`，因此服务无法发现“Agent 指定 v1902、实际源却是上传模板”的不匹配。
- `odoo-llm/llm_openai/services/responses_adapter.py` 中，`input_xlsx` 被序列化为 Responses `input_file`；只有 `input_files` 中的补充文件才经 Files API 上传，并放入 Code Interpreter 容器 `file_ids`。所以 `input_file_ids` 为空并不代表 `input_xlsx` 为空。
- `office_engine/office_engine_m2/services/workbook_version_service.py` 的 Candidate 登记契约要求新 Candidate 的父版本是 Accepted Current 或 Finalized，且仍等于 Session 的 Current。当前契约不支持直接以未接受 Candidate 作为版本父项。

## 最小修复

保持 Candidate/Accept/Current/Finalize 生命周期不变，不允许未接受 Candidate 直接成为版本父项：

- 将可选 `candidate_version_id` 传入编辑执行器，作为用户/Agent 显式指定来源的断言。
- 若调用包含该 ID，而实际来源不是同一 Accepted Current，则在 Provider 调用之前返回 `edit_source_mismatch`，不创建 Candidate、不改 Current、不发送文件。
- 保留旧调用兼容：没有传 `candidate_version_id` 时，原有上传模板/Accepted Current 路径不变。
- 在 Office Schema 中说明该字段用于接受/拒绝 Candidate；若编辑时提供，则必须与 Accepted Current 来源一致，未接受 Candidate 不能直接作为编辑父项。

这个修复只阻止错误源被静默替换；它没有添加新的文件内容业务校验，也没有开放未接受 Candidate 的版本继承。

## 验收

- 新增 TransactionCase：传入未接受 Candidate ID 时，得到 `clarification_required / edit_source_mismatch`，Provider Adapter 调用次数为 0，源 Candidate、上传附件和 Current 不变。
- 同一测试类的连续编辑场景传入匹配的 Accepted Current ID，仍以该 Current 的实际字节和 SHA 调用 Adapter。
- 更新模块版本至 `18.0.26.0.26`。
- 本地开发库 `odoo18e_llm` 中运行 `/office_engine_m2:TestEditOrchestration`：**12 项通过，0 failed，0 error**。测试日志：`/private/tmp/cc_m4_08_candidate_source_regression_rerun.log`。
- 首次回归运行暴露 `current=False` 而非 `None` 的 Odoo recordset 语义差异；修正判断后复测通过。该次失败已留在 `/private/tmp/cc_m4_08_candidate_source_regression.log`。

## HVR-07 当前状态与剩余步骤

v1904 保留，当前未被本次代码或测试修改。v1904 尚未成为 Accepted Current；现有生命周期要求先有 Accepted Current，才能以该文件创建下一版 Candidate。v1904 当前仍是部分验证候选，且此前审查发现 UN 3480 尚未呈现在 CMR 正文。为遵守用户确认机制，本次未替用户 Accept v1904，也未再次调用 Provider。

**因此 HVR-07 的连续编辑、修订版 Oracle、用户 Accept、Finalize 和最终交付尚未完成。**继续使用现有路线前，需由用户决定是否将 v1904 Accept 为 Current 作为编辑底稿。接受它只会推进到 Current，不会 Finalize；但这仍是用户业务决策。若不接受，依据当前冻结生命周期不能从 v1904 直接发起下一版编辑，不能通过绕开版本服务或伪造 Odoo 用户确认继续。

浏览器 UI 验证仍独立处理，不作为本次源码 RCA 或自动化回归的前置条件。没有改动 CC-M4-08 的关闭状态；没有提交 Git。
