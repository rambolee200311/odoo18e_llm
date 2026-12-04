# M4 当前业务任务上下文与 Hosted CI 交接 TV

| 项目 | 结果 |
|---|---|
| 日期 | 2026-12-01 |
| 状态 | TV 完成；组件能力已验证，产品端到端上下文传递未通过源码与 RCA 核对 |
| Provider | OpenAI GPT-5.6 Luna (`gpt-5.6-luna`) |
| 环境 | 开发库 `odoo18e_llm`；仅使用合成对话及合成业务数据 |
| 代码 / SRS / TDD | 本轮未修改 |
| UI / HVR | 未执行；本轮不是业务验收 |

## 1. 结论摘要

1. **LLM 能力足够完成多轮有效任务整合。** 真实 Provider 在 3 个独立 Thread 中均保留了原始目标、澄清、后续纠正、确认及继续执行要求；另一个字段完整性试验也正确复述了所需列和行粒度。模型没有工具调用，也没有执行数据读写。
2. **当前 M3 生产调用链没有把该完整任务交给 Hosted CI。** HVR-06 RCA 已从实际调用和 Candidate 回执证明，Orchestrator 只把最后一条用户消息传给 Handoff。`继续完成……` 因而替代了此前的业务任务和澄清。这是现有调用契约的上下文丢失，不是模型无法理解历史对话，也不是 CI 文件通道缺失。
3. **任务摘要经现有 M3 文件通道传递给 Hosted CI 的可行性已通过合成组件集成验证。** 使用真实 GPT-5.6 Luna、当前 Handoff 构造器、Provider Adapter、`dataset.json` 文件输入和空白 XLSX，生成的三张表通过独立 Oracle 与 6 张合成订单、7 条明细逐项核对。该结果不代表真实 Agent UI、Candidate 生命周期或业务 HVR 通过。
4. **原生 25 条消息窗口会丢掉窗口外的任务上下文。** 窗口外的原始要求被移除后，模型正确报告业务范围为 UNKNOWN；将有效任务摘要留在当前窗口时，模型又能恢复已明确条件。这证明单靠当前消息窗口不能保证长任务上下文。一次性写入较早的摘要也可能随后被窗口淘汰；本 TV 没有验证其长期保存能力。
5. **M2 与 M3 共享“有效任务文本”输入的组件路径可行，但 M2 输出业务正确性未通过。** M2 的现有指令构造器和 Responses Adapter 确实接受该合成完整任务并返回工作簿；明细行正确，但月度汇总缺失所需数值且出现额外空分组。本次目标是上下文传递而不是 M2 计算能力，故不能把该工作簿算作业务任务 PASS。M2 Provider usage / CI 清理回执因 TV Harness 的事后异常未保留，未重复请求。
6. HVR-06 的数据关系计划遗漏是**另一项尚未关闭的 Agent 规划问题**。本次 Hosted CI 用的是已准备好的合成嵌套数据，没有让 Agent 从 Odoo 元数据重新发现关系；因此不声称本 TV 解决了关系探索或依赖规划缺口。

**总体判断：**“利用现有对话形成有效业务任务”及“将其交给 Hosted CI”的技术路径可行；当前产品代码未把它接入 M2/M3 任务交接。现有 25 条窗口还存在长对话边界。当前不应宣称 M4 上下文能力已验收通过。

## 2. 现有基线审查

### 2.1 需求与规划

- 当前 M4 Implementation Plan 已把“当前任务约束继承”列入范围；CC-M4-02 要求最新明确用户指令覆盖冲突项、部分修改保留其他条件、多轮工具调用不丢失任务，并以最终业务结果验证。计划没有定义摘要持久化、任务字段或具体交接接口。见 [M4 Implementation Plan v0.1](../implementation/IMPLEMENTATION_PLAN_office_engine_m4_v0.1.md#L58) 与 [CC-M4-02 计划要求](../implementation/IMPLEMENTATION_PLAN_office_engine_m4_v0.1.md#L150)。
- 冻结 [M4 TDD v0.2](../design/TDD_office_engine_m4_v0.2.md#L114) 已把保留用户约束、动态调整计划列为 Agent 职责，但未定义主 Agent 到 Office Orchestrator 的完整任务文本契约。本轮遵守用户要求，没有修订 TDD。
- 冻结 [SRS v1.1.0](../requirement/SRS_office_document_automation_v1.1.0.md) 的原始 M4 仍描述企业白名单与审计治理（例如 §1.3、FR-M4-001/002），与负责人后来确定的 M4 自主 Agent 范围不同。上下文能力目前明确存在于后续 M4 规划；本报告不把历史 SRS 与后续负责人决策混为同一口径，也不修改 SRS。

### 2.2 消息窗口和 Agent 上下文

- Odoo 原生 `get_llm_messages(limit=25)` 取最近 25 条非错误 LLM 消息并按时间升序提供上下文；参见 [`llm_assistant/models/llm_thread.py`](../../../odoo-llm/llm_assistant/models/llm_thread.py#L340)。主 Agent 的 `_generate_assistant_response()` 使用该方法装配 Provider 请求，参见同文件 [`_generate_assistant_response`](../../../odoo-llm/llm_assistant/models/llm_thread.py#L289)。工具往返消息具有 LLM role 时也进入该窗口。
- M3 已有 system guidance 表达“当前任务持续有效、最新用户明确指令优先”以及数据依赖规划原则，见 [`office_engine_m3/models/llm_thread.py`](../../office_engine_m3/models/llm_thread.py#L171) 和关系收集要求 [同文件](../../office_engine_m3/models/llm_thread.py#L380)。这证明指引已存在；它不证明窗口外旧消息仍能被模型看到。
- Office Tool Schema 接收数据计划、可选工作簿和可选表布局，但没有独立的完整业务任务参数；见 [`office_engine_m3/models/llm_tool.py`](../../office_engine_m3/models/llm_tool.py#L25)。`tables=null` 在现有 Collector 合约中合法，不是此次任务交接的阻断条件，见 [`dataset_collector.py`](../../office_engine_m3/services/dataset_collector.py#L204)。

### 2.3 HVR-06 RCA 对照

[Candidate 1524 RCA](../implementation/evidence/CC-M3-08/HVR-06/HVR06_Candidate1524_RCA_20261201.md#L139) 记录了 M3 Orchestrator 的实际来源：`_latest_user_message()` 只选最后一条用户消息，随后 `export_orchestrator.py` 将其传给 `build_provider_instruction()`。RCA 重建出的实际 `User task` 是“继续……如果刚才的查询错误可以自行纠正……”，而不是原始报表需求及后续澄清。其 Candidate 只有四张源数据表与这一短任务及当时提交的数据计划一致，见 [RCA §4](../implementation/evidence/CC-M3-08/HVR-06/HVR06_Candidate1524_RCA_20261201.md#L201)。

RCA 还记录：Agent 曾收到更深层关系元数据，但最终 `sources[].collections` 未声明该关系边；产品字段因此为空。任务文本丢失与关系计划遗漏是两个不同问题。本次仅验证前者的上下文整合和交接可行性，没有把后者归因于 Retriever、Collector 或 CI。

## 3. TV 方法与执行边界

1. 使用现有开发库创建合成 Thread / 消息，在同一事务中调用实际 `get_llm_messages()`、M3 `_prepare_chat_kwargs()` 和 GPT-5.6 Luna。每轮将 `tool_choice` 限定为不调用工具；线程和消息随事务回滚。
2. 对多轮上下文构造两类变化：澄清日期口径、状态和排除项；随后由助手提出错误的仓库拆分建议，再由用户明确纠正、确认、要求继续。独立 Thread 重复三次。
3. 另做一轮字段完整性试验，要求模型复述已明确列、行粒度和先前仍有效约束。
4. 对 25 条消息边界进行对照：A 组让早期任务和澄清退出上下文；B 组仅为测试，在窗口内放入主 Agent 已生成的有效任务摘要。B 组摘要注入是实验条件，**不是当前产品能力**。
5. 将有效任务摘要、合成多根嵌套 JSON、空白 XLSX 通过当前 M3 `build_provider_instruction()` 和真实 Provider Adapter 交给 Hosted CI；`input_files` 按生产 Orchestrator 调用方式传递。对结果使用 openpyxl 和合成 Oracle 核对。
6. 另将同一类完整合成业务任务通过 M2 `_provider_instruction()` 与当前 M2 Provider dependency gate / Adapter 发起一次工作簿调用，检查 Hosted CI 返回工作簿及明细、汇总结构。该调用在保存使用量回执时遇到 TV Harness 异常，未重试。
7. 未调用 Odoo RPC/ORM 修改业务记录；未执行 Retriever / Office 工具、Candidate Accept / Finalize、浏览器 UI 或 HVR。

执行对象为工作区当前代码。开始时工作树已有大量未提交修改；本轮未清理、覆盖或改写这些修改，仅新增本 TV 报告和隔离证据。

## 4. TV 结果

### 4.1 多轮业务任务形成与指令优先级

合成业务任务明确包含：Cedar 项目；2026 年 1–3 月；按订单日期；只含已确认记录；排除服务类订单和测试项目；产品单位数量、不按托盘数；不按仓库拆分；月度按月份/产品编码/产品名称汇总；入库和出库明细分别列示且按订单产品行；每月订单数；结余为入库减出库。用户后来纠正助手提出的“按仓库拆分”计划，并确认其他条件保持有效；最后要求继续且不要重问。

| 试验 | 结果 | Provider 用量 | 耗时 |
|---|---|---:|---:|
| 独立 Thread 1–3 | **3/3 PASS**：都保留显式业务范围、澄清、纠正、确认和继续执行要求；用户纠正优先于助手旧计划；未调用工具 | 20,423 tokens 合计（6,799 / 6,807 / 6,817） | 4.416 / 3.456 / 4.075 秒 |
| 明细字段补充试验 | **PASS**：额外字段、行粒度及原有条件均正确复述；未补造技术字段 | 6,896 tokens | 5.037 秒 |

模型对没有在对话中确定的 Registry 技术映射仍留作 UNKNOWN，没有把模型能力等同于已知 Odoo 字段。此次试验支持“模型可从可见多轮上下文形成有效自然语言任务”，但不验证查询结果或业务 Excel 正确性。

### 4.2 25 条窗口边界

| 对照 | 窗口状态 | 实际结果 | 结论 |
|---|---|---|---|
| A：未保留有效任务摘要 | 原始任务、澄清及确认均在最近 25 条之外；最近仅有无业务内容的往返及“继续” | 模型把项目、日期、对象、字段、筛选、计算均标为 UNKNOWN；没有臆造任务 | **FAIL（上下文可用性）**：原生窗口无法恢复已裁出的内容 |
| B：测试时在最近 25 条内注入主 Agent 已生成的任务摘要 | 主要显式条件摘要仍在窗口中 | 模型恢复 Cedar、日期/范围、状态、排除项、单位、工作簿结构和结余口径；未执行工具 | **PASS（摘要可用性）**：LLM 能理解摘要，但注入不是现有生产能力 |

两次调用分别使用 6,920 和 8,003 tokens，Provider 往返分别为 5.220 秒和 13.511 秒。实验表明应区分“LLM 是否会总结”（有正面证据）与“当前系统是否确保任务摘要仍可见”（没有；25 条窗口会淘汰内容）。

### 4.3 完整任务向 Hosted CI 交接

输入为 3 张合成入库订单/4 条产品明细和 3 张合成出库订单/3 条产品明细；共 6 张订单、7 条明细。业务任务摘要来自真实 GPT 主 Agent 的字段完整性试验。数据按 roots 嵌套 JSON 文件交付，`tables=null`、`verification_profile=null`。

| 检查点 | 实际证据 |
|---|---|
| 生产 M3 调用契约 | `export_orchestrator.py` 调用 `adapter.execute()` 时显式把 Handoff `dataset.json` 通过 `input_files` 传入；参见 [`export_orchestrator.py`](../../office_engine_m3/services/export_orchestrator.py#L404) 与 [`data_handoff.py`](../../office_engine_m3/services/data_handoff.py#L51)。TV 使用同一 Handoff Builder、Adapter 及文件输入契约。 |
| 数据文件 | 2,144 bytes；SHA-256 `a3282a836142dd9050c1b49d38b975115193976fcb6f9e1f141b6b449bbf81c0` |
| 空白 XLSX | SHA-256 `8765c9813e9a3917b518b7cdbd933dde62ed0215e44e5088e42f7b0e5d40bde6` |
| 完整任务 Handoff 指令 | 2,522 bytes；SHA-256 `79bf20c6fd164eef0c0543bb5ce96940eca6d66cef8aa4b6a7e3c4b9ba751a62` |
| Hosted CI | 返回 XLSX Candidate；5 次 CI 工具调用；输入/输出/总 tokens 为 5,356 / 1,941 / 7,297；耗时 40.819 秒；远端文件清理完成 |
| 工作簿 | 三张工作表：月度汇总、入库明细、出库明细；Candidate 文件 10,027 bytes；SHA-256 `44279043ff5f2680cf2fbad1f9050fec2d7342a8ec64f299de10e01f4fc6f4c0` |
| 独立 Oracle | 两张明细表分别为 4、3 行数据；逐行订单号、日期、产品编码、名称、数量一致。月度汇总 5 个产品/月组合、入/出库订单数、数量和结余均一致；示例 2026-01/P-A：入 10、出 2、结余 8。 |

此项证明**将完整自然语言任务文本与文件数据一起送入当前 M3 Hosted CI 组件链可行**。测试手工把模型生成的摘要传给现有 Handoff Builder；主 Agent 到 Office Tool 到 Orchestrator 的生产参数传递尚未实现、也未在此处端到端执行。

TV 脚本第一次调用曾漏传 `input_files`，只生成空表头。检查生产源码后发现正式 M3 Orchestrator 一直传入该文件；补正 TV Harness 后重新执行并完成上述 Oracle 核验。该次 Harness 用法错误不计作产品缺陷，也不作为通过证据。

### 4.4 M2 指令 Builder / Hosted CI 组件验证

使用 M2 当前 [`_provider_instruction()`](../../office_engine_m2/services/edit_orchestrator.py#L393)、受信任 Provider dispatch 依赖及其现有 `ResponsesAdapter`，把完整多轮任务文本和 4 条入库、3 条出库合成记录作为授权 Retriever 结果，编辑一份合成空白工作簿。Adapter 返回了 XLSX 字节；文件包含“月度汇总”“入库明细”“出库明细”，入库、出库明细的 4 / 3 条记录逐值匹配合成输入。没有创建 Odoo Candidate 或版本。Adapter 调用点及文件输出分别见 [M2 `execute_candidate_edit`](../../office_engine_m2/services/edit_orchestrator.py#L863) 和 [M3 Orchestrator 复用 M2 Provider dependency](../../office_engine_m3/services/export_orchestrator.py#L17)。

独立 Oracle 对该 M2 Provider 工作簿的月度汇总判定 **FAIL**：生成了 6 个产品/月组合（Oracle 为 5 个），其中包含多余的 2026-02/P-B 空组合，且汇总指标数据单元格没有写入。该失败不证明上下文摘要未交给 Adapter；它证明不能以“任务文本到达、工作簿返回或工作表存在”宣称 M2 业务任务正确。本次不是 M2 完整功能验收，不据此修改产品代码。

执行脚本在写入 XLSX 文件后、保存 Adapter usage / CI cleanup 回执前，因脚本漏导入 `os` 抛出 `NameError`。XLSX 和脚本已保留；相关 usage、工具调用数、耗时和清理回执 **UNKNOWN**，没有重新发起请求。该测试 Harness 错误不归类为 M2 产品缺陷。

### 4.5 M2 / M3 共用能力

- **源码兼容性：PASS。** M2 `_provider_instruction(user_instruction, retriever_context)` 会把传入的 `user_instruction` 原样写入 Provider 指令，见 [`edit_orchestrator.py`](../../office_engine_m2/services/edit_orchestrator.py#L393)。M3 `build_provider_instruction(user_instruction, ...)` 也使用传入任务字符串，见 [`data_handoff.py`](../../office_engine_m3/services/data_handoff.py#L51)。二者都可由主 Agent 已形成的同一有效任务文本提供内容；不需要新任务管理框架或新 Provider Adapter。
- **当前产品接线：FAIL。** M2 编辑和 fileless create 分别使用单条 `intent_message/context`；M3 导出则直接把 `_latest_user_message()` 的文本放入 `User task`。因此共有的是“接收任务字符串的下游扩展点”，不是已经实现的共享上下文能力。
- **运行时覆盖：PARTIAL。** M3 Hosted CI 用真实 Provider 和合成 Oracle；M2 指令 Builder / Adapter 真实调用返回工作簿，但汇总结果失败，且 Provider usage / cleanup 回执未保留。M2 Provider 运行不能标为业务 PASS。
- **确认/权限身份边界：** M2 的 Candidate、Accept 等现有绑定使用 `intent_message_id`、Candidate / 版本和确认回执；有效任务摘要不能替代这些原有身份与用户确认依据。M3 也应保持现有 Session、用户、版本和 SHA 绑定。

## 5. 缺陷分类与因果边界

| 项目 | 归类 | 证据判断 |
|---|---|---|
| 多轮指令理解 | 模型能力已验证 | 当前窗口内，GPT-5.6 Luna 可融合澄清、冲突修正、确认及继续要求，3/3 正确；未证明所有自然语言任务都稳定。 |
| HVR-06 任务交接 | M3 调用契约 / 实现缺陷 | 原始任务未作为 `User task` 传入，RCA 的长度和 SHA 与最新短消息重建值一致。Handoff Builder 本身忠实使用调用方给它的字符串。 |
| 长任务窗口 | Odoo 上下文边界 + 缺少当前任务续接输入 | `get_llm_messages(limit=25)` 是硬窗口；不在窗口内的消息模型不可见。本 TV 证明有摘要时可理解，但当前没有任务摘要持久输入契约。 |
| 业务关系探索 | Agent 数据计划能力缺口，原因仍未确定 | RCA 证明相关关系元数据已返回、Office collection 仍遗漏深层边；本次无 Agent 重新发现关系的实验，精确内部模型原因仍 UNKNOWN。 |
| Hosted CI 文件交付 | 当前 M3 通道可行 | 正式 Orchestrator 传入 `dataset.json`；修正 Harness 后真实 CI 输出通过合成 Oracle。此前未带 `input_files` 的空表结果是测试脚本错误。 |
| M2/M3 共用 | **输入传递 PARTIAL；整体业务能力未验证通过** | 两个现有 Provider 指令 Builder 接受任务字符串。M3 合成业务 Oracle 通过；M2 实际返回三表工作簿且明细行符合合成输入，但汇总失败。M2 调用的 usage / cleanup 回执缺失；无需盲目重发。M2 普通任务与 M3 导出生产 Orchestrator 仍未从主 Agent 当前上下文取得有效任务；M2 Accept 分支仍按原有 intent / confirmation binding 运作。 |

## 6. 建议的后续设计范围（本轮未实施）

1. **先只定义“当前有效业务任务”的传递契约。** 让主 Agent 基于可见 Thread 上下文整合原始指令、澄清、修改、确认与继续要求，再通过既有 Office 调用路径提供给 M2/M3。避免把最新一句“继续”当作完整业务任务。不要依赖一条可能被 25 条窗口淘汰的旧摘要。
2. **任务内容与执行授权分离。** 有效任务文本只描述业务意图和约束，不授予权限，不替代用户身份、原始意图消息、Confirmation receipt、ACL 或 Candidate 生命周期绑定。
3. **复用现有两个指令构造点及 Provider Adapter。** 不新增持久化任务模型、上下文管理器、公共 Tool、Retriever/Collector 规划器或重复的 Provider Adapter。是否通过可选 Tool 参数或现有请求内部传递，属于后续 TDD 应先评估的契约选择；本 TV 不替负责人冻结接口。
4. **分开处理关系计划缺口。** 当前 M3 guidance 已明确要求把输出字段依赖对应到查询和 collection edges。HVR-06 中 Agent 没有采用已有元数据；本 TV 没有证明再叠加 Prompt 能解决。先保留该 OPEN，后续若要改设计，应先用实际调用轨迹确定最小可行的验证场景。
5. **下一阶段自动化验证边界**：M2/M3 分别覆盖多轮、局部修改、确认与继续；在超过 25 条消息的情境下，验证 Office 请求仍获得完整有效任务；真实 Provider 组件测试验证 M2 编辑和 M3 导出都收到相同语义的有效任务；最终完整 UI/HVR 仍按原验收流程验证业务结果。测试不得以工具调用或文件生成单独判业务 PASS。

### 文档更新建议

- **本轮不改 SRS/TDD/Plan。** 现有 M4 Plan 已有上下文能力目标；本次新证据显示下一步需要具体的 Tool/Orchestrator 交接契约。负责人评审同意进入设计后，建议先修订 TDD/相应 CC；是否需要更新 SRS 应按负责人确认的当前 SRS 基线裁定，而不是回写历史版本。
- **本轮新增独立 TV 记录和原始合成证据。** 这不是冻结设计，也不是产品实现或 HVR 通过声明。

## 7. 原始证据与复现材料

证据目录：`office_engine/docs/verification/evidence/TV_M4_Current_Task_Context_20261201/`。原始 Provider 审计只包含合成内容，并排除了凭据及 Authorization Header；文件权限为 `0600`。

| 文件 | 内容 | SHA-256 |
|---|---|---|
| `provider_context_3_runs_audit.jsonl` | 三个独立多轮任务调用的请求与响应，119,499 bytes | `d02c88149ac0a0dca78172d0b5f28b20decbe42c224f8bcf1abbb58e4c894b73` |
| `provider_context_field_trial_audit.jsonl` | 字段完整性补充试验，40,136 bytes | `2053400c96720c94ffa3b519101233e7d15dd02e8a715207a867c3413da17014` |
| `provider_25_message_window_audit.jsonl` | 25 条窗口丢失 / 摘要在窗对照，85,505 bytes | `856f4ab52a2ec794edd9ea5560c521f866f5fbd13dea87a29bb41c159ccf2f42` |
| `hosted_ci_candidate_valid.xlsx` | 通过独立 Oracle 的合成工作簿，10,027 bytes | `44279043ff5f2680cf2fbad1f9050fec2d7342a8ec64f299de10e01f4fc6f4c0` |
| `m2_component_trial.py` | M2 指令构造器 / Adapter 合成调用脚本；事后回执保存前发生 Harness 异常，5,382 bytes | `122646bd12454f4f1a76994d49485841cf61672ef1c1ba733677038f99eccc02` |
| `hosted_ci_candidate_m2_component.xlsx` | M2 组件调用返回的合成工作簿；汇总未通过，12,362 bytes | `36fe54fa21ff0e3edb7dcf2327ff11c699e187f7c4b2648c609094d374f51cf3` |
| `m2_component_observation.json` | M2 工作簿独立检查及回执边界，945 bytes | `bb313cd445c37ffafb3f4ca2aeb63d7b3db7fd64503470dcff36faebf6da292e` |

这些 Thread / 消息均为临时合成数据，Odoo Shell 事务结束时回滚；未创建可供 HVR 使用的 Candidate，文件也不是用户交付文件。

## 8. 最终状态

- 多轮上下文理解：**已验证可行（限定样例，3/3 + 字段试验）**。
- 主 Agent 完整任务交给 M3 Hosted CI：**组件交接可行；生产调用链存在已证实的最新消息截断缺陷**。
- 25 条上下文窗口：**超过窗口且无有效任务摘要时无法恢复，缺口已复现**。
- M2/M3 共用：**现有指令构造器 / Adapter 接收完整任务文本已分别有 M2、M3 运行证据；M3 合成业务 Oracle 通过，M2 明细匹配但汇总 FAIL 且 Provider 回执不完整；主 Agent 到两个 Orchestrator 的生产接线仍未验证通过**。
- 关系探索：**仍 OPEN，本 TV 未验证**。
- SRS/TDD/产品代码：**未修改**。
- Git：**未提交**。

结论供负责人决定是否进入最小交接契约设计；本 TV 不授权实施。

## 9. 负责人评审结论

负责人于 2026-12-01 接受本 TV 结论并关闭本次技术可行性验证。该决定关闭的是本轮证据收集，不表示长 Thread 上下文保留机制已实现，也不表示 M2/M3 完整业务结果已通过验收。

后续技术设计进入 `TDD_office_engine_m4_v0.3_DRAFT.md` 和 `CC-M4-02_当前任务上下文范围扩展_v0.1_DRAFT.md` 评审。25 条窗口的生产解决机制及 Office Tool 任务参数仍待负责人评审；M2 合成汇总结果失败和 Agent 关系探索 OPEN 状态保持不变。本结论不授权代码修改或 HVR。
