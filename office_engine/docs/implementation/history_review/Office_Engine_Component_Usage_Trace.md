# Office Engine M1–M4 组件实际使用追踪

**状态：** 历史复盘辅助稿，供负责人审阅  
**证据口径：** 只凭 IHR/ATR/HVR/FR、Provider/CI/浏览器/ORM 运行记录判定组件“实际使用”；代码仍存在、Addon 仍安装或测试通过，不单独构成复用证据。  
**范围：** M1 至 2026-11-25 可见记录；不推断此日期以后生产使用。

## 分类定义

- **实际复用（主流程）**：有业务或组件集成运行记录证明后续阶段真正调用该能力。
- **兼容保留**：有版本/兼容性契约或用户明确要求保留，但未证明其持续处于主要业务路径。
- **退出主流程**：早期使用有证据，路线变化后主要业务流程不再依赖它；不能据此认定已从代码删除。
- **辅助路径**：只在专门验证、特定任务或故障情形使用，不能称为所有业务的必经组件。
- **后续使用 UNKNOWN**：当前文件/代码存在，但没有足够执行记录证明之后仍被调用。
- **废弃/删除**：只有明确删除、停用或替代记录才使用此词。本次材料未发现多数旧组件有正式废弃记录，因此不把“退出主流程”写成“已废弃”。

## 跨阶段使用矩阵

| 组件/能力 | M1 实际使用 | M2 实际使用 | M3 实际使用 | M4 实际使用 | 截至复盘日的归类 | 证据及限制 |
|---|---|---|---|---|---|---|
| `office_core` 本地文件处理/受限 Mapping Plan 写入 | CC-001 纯 Python 测试通过；Spawn remediation 以 Odoo 当前用户实际走 Core→Verify→附件；另有单个复杂 XLSX 聊天下载样本。 | Route A 设计和早期局部能力使用；Route B ADR 后，Excel 内容主生产转为 LLM + Hosted CI。 | M3 148/251 行及 228 行真实 Provider/Hosted CI 文件由 CI 生成；没有证据显示这些导出通过本地 Core 写 Excel。 | M4-05 的 CI 文件编辑/生成由 Hosted CI 路径完成；未见本地 Core 生成验收文件的证据。 | **曾实际使用；Route B 之后退出通用文件生产主流程；仍有代码不代表复用** | M1 CC-001/Spawn IHR/ATR/HVR、[M1 XLSX HVR](../../verification/Complex_Excel_Chat_Render_E2E_20261022.md)；[M2 ADR](../../design/ADR-OFFICE-20261110-001_v1.0.md)；M3/M4 HVR 与 ATR。非主路径上的局部辅助/校验调用不改变这一归类。 |
| `office_verify` 与候选验证基础 | CC-002 独立纯 Python 回读验证通过，后来在实际文件路径有受限验证证据。 | CB-03 明确在其上扩展 Candidate Expected Effect / typed receipt；多轮 Candidate 与文件结果实际通过验证。 | M3 导出将 Collector 来源、数量、身份、字段与最终 XLSX 核对；CC-M3-02、M3-04 有实际 Oracle/候选文件验证。 | M4-04 任务适配验证组件区分明细/聚合和三态回执；M4-05 使用结果核验，HVR-02 缺陷也由 Oracle 分析。 | **实际复用并持续扩展；角色由纯文件读回扩为任务适配核验** | M1 CC-002，M2 CB-03 IHR/ATR/HVR，M3-02/04，M4-04/05。此处“复用”不表示同一规则能验证所有业务语义；Oracle 仍是独立依据。 |
| Odoo `ir.attachment` / ORM 当前用户权限与附件交付 | CC-003 事务/ACL/回滚 Spike，Spawn remediation 真实 ORM 文件附件；验证延迟 filestore GC。 | CB-02 版本 Artifact 与附件/SHA 绑定、CB-06/07/09 候选/当前/下载真实使用。 | 空白 XLSX carrier、dataset 文件、Candidate/Current、下载 SHA 使用同一 Odoo 附件和版本生命周期。 | HVR 01–03/05 测试附件、Candidate 和真实下载；会话/CSRF 事故也在此边界处理。 | **实际复用** | M1 CC-003/Spawn；M2 CB-02/06/07/09；M3 HVR；M4 HVR/FR。数据库引用与 filestore 物理回收时间不同，不能夸大成同步物理删除。 |
| M2 `office.mapping.session`、Mapping Card、动态行 Mapping | M1 不适用。 | Route A 中有 Session/Card/RPC/HVR/动态行能力实际运行，但全链 HVR 多项未通过；它们确属早期主设计的一部分。 | M3 用单一 `office` 工具、Collector、M2 版本服务；没有证据表明 Registry/数据导出继续依赖 Mapping Card 或映射模板。 | M4 核心 Agent Discovery/规划/Excel Route B HVR 不依赖 Mapping Card 来规划 Odoo 查询。 | **早期真实使用；Route B 后退出通用文件生产主流程；历史代码是否仍被独立用户使用 UNKNOWN** | M2-003/004/005 IHR/ATR/HVR 与 Route B ADR、CB-07/09；M3/M4 HVR 轨迹。没有正式删除记录，不称废弃。 |
| M2 私有 Export Skill | M1 不适用。 | M2-006 对映射复用/匹配做过单独测试和 HVR，范围限于合成/临时 Provider 数据与批准条件。 | 未找到 M3 Collector/业务导出必须调用该 Skill 的运行轨迹。 | 未找到 M4 HVR/Provider 工具轨迹证明私有 Export Skill 被调用。 | **M2 有限范围实际使用；M3/M4 后续使用 UNKNOWN** | M2-006 IHR/ATR/HVR/FR；后续 CC/M4 HVR 证据不能仅因模块存在就推定 Skill 活跃。 |
| Responses Provider Adapter / Hosted Code Interpreter | M1 CC-005 真实 HTTP Provider handoff 未完成；只有局部 mock/拒绝证据。 | CB-01 Adapter 与真实 Provider 样本通过；CB-07/09 有 Route B 真实 UI、Hosted CI、Candidate/Accept/Finalize/下载证据。 | M3-02 的 148/251 文件和 M3-04 `container.file_ids` JSON handoff/Hosted CI 生成实际运行。 | M4-01 真实 Provider、M4-02 工具链、M4-04 回执理解、M4-05 CI/真实 HVR 多次运行。 | **实际复用（M2 Route B 至 M4 主文件路径）** | M2 CB-01/07/09；M3-02/04；M4-01 至 M4-05 IHR/ATR/HVR。实际 API 请求证据有范围边界；不等于所有输出类型均支持。 |
| M2 Candidate / Current / Accept / Finalize / Version Service | M1 只有 Odoo Request/附件状态，不是 M2 工作簿版本服务。 | CB-02/03/04/06/07/09 经真实 UI 与 ORM/测试多次使用。 | M3-02 的空白 XLSX carrier、导出 Candidate、Accept、Finalize 复用该生命周期；无需 source-less Candidate。 | M4-04/05 多轮 Candidate、Current、Accept/Finalize 和下载实测。 | **实际复用** | M2 CB-02/07/09、M3-02/04、M4-04/05。版本状态定义以冻结 M2 契约为准，不将本复盘另写成生命周期规范。 |
| M2 `office(action="create")` fileless V1 路径 | M1 不适用。 | CB-09 v0.2 经负责人豁免 TDD/SRS/Plan 对齐门槛后引入；真实 HVR 先从无输入创建 V1，之后的 edit 才走 Candidate→Accept/Reject。合成两轮和 Thread 19915 产品档案各有实际调用。 | M3 空白 XLSX carrier 的记录走普通导出 Candidate 生命周期，不等同于 fileless create；未找到证据说明 M3 使用此 action。 | 有 Route B/Office 真实任务运行证据；是否调用相同 `create` action、还是使用 M4/M3 专用导出 action，需以具体 HVR Tool call 为准，当前不据代码存在推断。 | **M2 fileless 场景实际使用；后续阶段该 action 的复用 UNKNOWN** | CC-09 v0.1/v0.2、IHR/ATR/HVR/FR、HVR-products-discuss；M3-02/M3-04 报告。此初始直接 V1 语义是 CB-09 范围裁决，不改变已有文件编辑的 Candidate/Accept。 |
| CB-07 `office(action="plan")` / `ResponsesAdapter.inspect_workbook()` 检查路径 | M1 不适用。 | Route B 草案/早期契约曾要求先 Inspect/Plan，并把 Inspection ID、Expected Effect、digest 等交给 Office edit；首次 UI Agent 用占位 Expected Effect 被拒。代码中有检查 Adapter 路径，但真实普通 Office 调用链未实际使用。 | CB-07 Route B 简化后，从普通 edit 工具路径删除 `plan` 和未使用的 `inspect_workbook()` helper/Schema/测试；服务端绑定文件、SHA、Revision，改记录实际效果。 | M3/M4 的主链使用实际查询/Office 处理及各自验证；未找到后续将这套独立 Inspection 路径重新投入主流程的证据。 | **历史上契约化/实现过；因未进入有效主流程而删除/退出** | CB-07 v0.2、Route B 简化 HVR §检查项、IHR/ATR/FR；代码删除记录见简化 HVR。不可将其写成“始终被生产复用”或“验证器本身被删”。 |
| `odoo_record_retriever` | M1 无业务记录 Retriever。 | CB-05 v0.2.2 确实实现并在 Automated User Simulation 中执行 `office.retrieve` 薄路由，底层复用同 Thread Retriever `.execute()`；同一 Thread 两段联系人读取/正式接受服务有证据。随后 M2 v2.1.1 Tool Boundary Amendment 将 Route B 契约改为 Agent 可见两个既有工具，由 Retriever 独立查询、`office` 只管文件；不能把 CB-05 的 wrapper 设计当成后续主入口。 | M3-01 扩展现有工具 `discover/describe/search`；M3-02/M3-03 真实导出链执行查询和多页收集。 | M4-01 模型发现重排后 describe；M4-02 条件/关系规划；M4-05 HVR 实际业务查询。 | **实际复用；M2 内部包装入口后退出 Route B 工具边界；Retriever 本体持续复用** | M2 CB-05 IHR/ATR/HVR/FR、v2.1.1 amendment；M3-01/02/03；M4-01/02/05。CB-05 的真实 Provider/UI 不在该 CC 验收范围。 |
| M3 Collector（分页、关联收集、完整性计数） | 无。 | M2 CB-05 复用 Retriever 取文件数据，但没有 M3 Collector 完整集收集契约。 | 148/251 订单/明细、后来的 228/382 数据集通过 Collector 与 Oracle 记录；空辅助列/关系投影问题曾被真实暴露。 | HVR-02 父子投影和 M4 业务 HVR 继续用 Collector 输入；输出错并不自动说明 Collector 丢数。 | **M3 起实际复用，是数据导出专属确定性组件** | M3-02 IHR/ATR/HVR、M4-05 IHR/ATR/HVR。 |
| M3 数据 handoff：JSON `input_text` → 文件 `dataset.json` + `container.file_ids` | 无。 | Route B 支持 `input_text` 任务说明与 XLSX 文件输入，但没有 M3 大型业务 JSON handoff。 | 旧路径确实将完整 JSON 放 `input_text`，A/B TV 得到 A=0 行、B=228 行；M3-04 实施后通过文件挂载，Thread 3031 HVR 228 行/382 关联明细通过。 | M4-05 后续文件交接在 HVR-02 也实际运行；版本 1113 225→205 的内部精确过滤原因仍 UNKNOWN。 | **文件式 handoff 为当前已验证路径；`input_text` 搬运完整业务数据退出该主路径** | [2026-11-25 A/B TV](../../verification/m3_tv/TV_Hosted_Code_Interpreter_JSON_File_Handoff_20261125.md)、M3-04 IHR/ATR/HVR、M4-05 版本1113 RCA/TV。此结论限当前实现和验证样本，不证明任意数据规模。 |
| Silent Retrieval（Discuss、SSE/Bus、Thread 消息） | M1 有聊天错误反馈和附件路由，不是 Silent Retrieval。 | M2 native chat/thread/tool-loop 是宿主消息机制；未见 M2 静默检索要求。 | M3-03 实际静默成功 Retriever 内部消息，保留最终答复/错误；真 HVR 证明真实导出 Thread。提交 `2719bceb` 曾误把原生 GET route 限成 POST，自动化通过、真实 UI 失败，M4-05 才协议级复测修复。 | M4-03 复用非流式消息修复/静默边界，真实 Provider 受控失败测试；最终消息历史 Thread 866 根因仍 UNKNOWN。 | **实际复用，但协议兼容缺陷曾回归；历史根因与当前覆盖分开记录** | M3-03 IHR/ATR/HVR/FR、commit `2719bceb`；M4-03 IHR/ATR/FR；M4-05 SSE 路由与 HVR。 |
| LibreOffice 重算/旧格式转换 | M1 TV 对 LibreOffice Alpha 合成 `.xls`、公式缓存和渲染做实验；M1 产品支持范围受限。 | 未作为 Route B 文件生成器；Hosted CI 负责内容执行。 | M3 主数据导出未依赖 LibreOffice。 | M4-04 只在必要时对隔离副本做公式缓存重算；普通编辑没有必经依赖。 | **辅助验证路径；非业务主写入器** | M1 TV、M4-04 CC/IHR/ATR/FR。不能声称已通用支持任意函数或旧格式。 |
| Odoo 原生 `mail.message`/Bus/EventSource/Discuss | M1 聊天入口和错误反馈利用 Odoo-LLM/Discuss。 | M2 路由与 Candidate 卡片使用原生线程/消息。 | M3 Silent Retrieval 扩展原生消息可见性。 | M4 真 UI 暴露原生 GET/POST 契约回归；M4-03 验证事务与最终消息。 | **原生能力被持续复用，且扩展曾破坏 GET 契约** | M1/M2/M3/M4 HVR 与 M3 commit/M4 SSE ATR。 |

## 解释与未证实项

1. **“兼容保留”不等于正在使用。** Mapping Card、动态 Mapping、私有 Skill 等能在仓库看到，但跨 M3/M4 的活跃使用须有 Thread/HVR 或执行日志证据；本表对没有此证据的部分标 UNKNOWN。
2. **“退出主流程”不等于删除。** Route A 资产从通用 Office 内容生产路线退出，是否仍被某个特定用户/内部工具调用，当前阶段证据不足。
3. **Hosted CI 与本地确定性服务职责不同。** Python 在 CI 内读写文件是确定性代码执行；本地 Collector 交付数据、系统验证器核对结果。它们不等于本地另建 Excel 内容生成器，也不等于把结构化数据逐项交给模型转述。
4. **真实复用证据仍有限定。** 一次或数次合成/真实 UI HVR 证明该记录所指场景有调用，不证明生产长期使用、全格式兼容或所有用户权限都已覆盖。

## 关键证据索引

- [M1 历史复盘](Office_Engine_M1_Historical_Review.md)；[M1 归档报告](../office-engine-m1/M1-FINAL-DELIVERY-REPORT.md)
- [M2 历史复盘](Office_Engine_M2_Historical_Review.md)；[Route B ADR](../../design/ADR-OFFICE-20261110-001_v1.0.md)
- [M3 历史复盘](Office_Engine_M3_Historical_Review.md)；[M3 JSON handoff TV](../../verification/m3_tv/TV_Hosted_Code_Interpreter_JSON_File_Handoff_20261125.md)
- [M4 历史复盘](Office_Engine_M4_Historical_Review.md)；[CC-M4-05 HVR](../HVR-CC-M4-05.md)
