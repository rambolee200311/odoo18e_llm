# Office Engine 项目授权登记册（M2 / M3）

本文件记录负责人明确批准的工作流授权及未通过项处置，不改变原始测试、HVR 或上游阶段 Gate 状态。

## EXEMPTION-CC-M2-004-001

| 字段 | 记录 |
|---|---|
| 豁免项 | Odoo `HttpCase.browser_js` 自动浏览器测试（ATR-ISSUE-001；CC-TEST-002/010 的自动化浏览器子项） |
| 状态 | `Skipped` |
| 原因 | 本机缺少 `websocket-client`，未安装额外依赖；负责人已通过内置浏览器确认卡片显示、合法字段选择、保存及确认，并明确批准关闭 CC-M2-004。 |
| 影响 | 人工核心路径有证据，但没有自动浏览器回归；普通消息隔离、控制台错误等仍依靠非浏览器自动化证据或未验证。原 ATR 状态保持 `SKIPPED/PARTIAL`。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 当前任务中负责人于 2026-10-23 明确指示“cc-004允许关闭，提交推送git”；并于 2026-10-23 确认“人工验证通过”。 |

## EXEMPTION-CC-M2-004-002

| 字段 | 记录 |
|---|---|
| 豁免项 | HVR-SCN-003 未由人类完整验证的取消/不完整映射子场景；HVR-SCN-004 普通聊天发送与浏览器 console 检查 |
| 状态 | `Missing` |
| 原因 | 负责人确认了卡片展示、字段选择、保存和确认；其余子场景未在内置浏览器中完整执行。负责人随后明确批准关闭 CC-M2-004。 |
| 影响 | 不声称取消、澄清补项及错误后普通聊天发送均通过；残余交互回归风险被接受。HVR 保持 PARTIAL，场景状态保持 NOT RUN。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 当前任务中负责人于 2026-10-23 明确指示“cc-004允许关闭，提交推送git”。 |

## EXEMPTION-CC-M2-004-003

| 字段 | 记录 |
|---|---|
| 豁免项 | Implementation Plan 阶段 3 XML-RPC 安装/升级 Gate 的证据缺口（CC-M2-004-OPEN-001） |
| 状态 | `Missing` |
| 原因 | CC-M2-003 ATR 有 CLI 升级与 TransactionCase 证据，但没有 Plan 明定的 XML-RPC 安装/升级记录；负责人已批准 CC-M2-004 带该缺口关闭。 |
| 影响 | 仅接受本次 CC 的行政关闭处置；阶段 3 Gate 仍为 OPEN，计划阶段不标记 PASS，M2 阶段与后续阶段 Gate 仍需独立评估。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 当前任务中负责人于 2026-10-23 明确指示“cc-004允许关闭，提交推送git”。 |

## EXEMPTION-CC-M2-005-001

| 字段 | 记录 |
|---|---|
| 豁免项 | 全 Addon 回归：`TestOfficeMappingSession.test_cc_test_003_attachment_must_be_attached_to_the_same_thread_message` 的共享数据库全表 Session 数断言 |
| 状态 | `Failed`（原始失败保持不变） |
| 原因 | 测试断言开发数据库中全表 Session 数必须为 0；既有历史记录导致断言失败。负责人认定这是测试基建缺陷，不作为 CC-M2-005 条件关闭的阻塞。 |
| 影响 | 不证明该测试通过，不证明全 Addon 全绿。只接受该失败不阻断 CC-M2-005 的条件关闭；脆弱断言的修复作为独立测试基建债务跟踪。其他需求缺口和 PARTIAL 证据继续按各自状态保留。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 当前任务中负责人明确裁定：“测试代码写了‘全表 Session 必须为 0’这种脆弱的断言，遭遇了开发库的历史残留数据。这属于测试基建缺陷，不作为阻塞本 CC 关闭的理由”，并批准将 CC-M2-005 状态更新为 `CONDITIONALLY CLOSED`。 |

## EXEMPTION-CC-M2-005-001

| 字段 | 记录 |
|---|---|
| 豁免项 | 全 Addon 回归：`TestOfficeMappingSession.test_cc_test_003_attachment_must_be_attached_to_the_same_thread_message` 的共享数据库全表 Session 数断言 |
| 状态 | `Failed`（原始失败保持不变） |
| 原因 | 该测试断言开发数据库中全表 Session 数必须为 0；既有历史记录导致断言失败。负责人认定这是测试基建缺陷，不作为 CC-M2-005 条件关闭的阻塞。 |
| 影响 | 不证明该测试通过，也不证明全 Addon 全绿。只接受该失败不阻断 CC-M2-005 条件关闭；脆弱断言修复作为独立测试基建债务跟踪。其他需求缺口和 PARTIAL 证据继续按各自状态保留。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 当前任务中负责人明确裁定：“测试代码写了‘全表 Session 必须为 0’这种脆弱的断言，遭遇了开发库的历史残留数据。这属于测试基建缺陷，不作为阻塞本 CC 关闭的理由”，并批准将 CC-M2-005 状态更新为 `CONDITIONALLY CLOSED`。 |

## 处置约束

- 上述授权只接受列明的未通过项；不把任何原生 `SKIPPED`、`NOT RUN`、`PARTIAL` 或 `OPEN` 改写为 PASS/RESOLVED。
- CC-M2-004 的处置为 `FROZEN WITH OPEN ITEMS`。对应 FR 的 Closure Status 仍按证据判断；豁免不自动使 Closure Status 成为 SATISFIED。
- CC-M2-005 的单项授权只接受列明的测试失败不阻塞其条件关闭；测试原生 FAIL 和 FR NOT SATISFIED 状态不变，其他未完成路径不在此授权范围内。
- CC-M2-005 的单项授权只接受列明的测试失败不阻塞其条件关闭；测试原生 FAIL 和 FR NOT SATISFIED 状态不变，其他未完成路径不在此授权范围内。
- 本登记不批准合并、发布、M2 阶段完成或变更 Implementation Plan 基线。

## M3 TDD v0.2 冻结授权与适用性裁定

### DECISION-M3-SRS-NA-001

| 字段 | 记录 |
|---|---|
| 决定 | M3 专属 SRS 不适用；M3 属于现有 Office Engine 的优化。M2 SRS 继续约束既有业务语义。 |
| 理由 | 负责人明确表示“这是优化，不需要 SRS”。 |
| 影响 | 本决定仅处理 M3 SRS 适用性；不豁免 TDD、Retriever、Hosted Code Interpreter、Silent Retrieval 或 HVR 的技术验证。若后续新增独立业务需求，须先修订 / 新建 SRS。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 当前任务中负责人于 2026-11-13 回答 SRS 门禁：“2，这是优化，不需要srs”。 |
| 经办人确认 | 已依据负责人明确授权记录；M3 SRS 状态为 N/A，不伪称存在已冻结 M3 SRS。 |

### EXEMPTION-TDD-M3-OPEN-01-001

| 字段 | 记录 |
|---|---|
| 豁免项 | TDD v0.2 `OPEN-01`：完整数据 handoff 的 Hosted CI 文件输入兼容性，以及 Provider Tool Schema / Tool Execute / ORM Domain JSON Schema 三层兼容性未验证。 |
| 状态 | `Missing` |
| 原因 | 当前 Responses Adapter 仅有单 XLSX 输入与 instruction；多页数据 handoff 尚无真实 Hosted CI 载体验证。负责人批准 TDD 带此未通过项冻结。 |
| 影响 | 不代表 handoff 或 Domain Schema 通过。CC-M3-03 / CC-M3-04 及依赖其结果的完整导出实现保持阻断，直至适用兼容验证通过或 TDD 经版本化修订。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 当前任务中负责人于 2026-11-13 指示“批准冻结tdd，起草implement plan”；此前已收到本 TDD 七项 OPEN 状态摘要。 |
| 经办人确认 | 已获负责人明确授权按 `FROZEN WITH OPEN ITEMS` 冻结 TDD；底层状态仍为 Missing。 |

### EXEMPTION-TDD-M3-OPEN-02-001

| 字段 | 记录 |
|---|---|
| 豁免项 | TDD v0.2 `OPEN-02`：root / relation rows、handoff bytes、Provider tokens 与 wall-clock 有界资源预算尚无基准测试结果。 |
| 状态 | `Missing` |
| 原因 | 本轮只处理设计冻结；未执行合成规模基准。负责人批准 TDD 带此未通过项冻结。 |
| 影响 | 不声称支持无限数据规模。相关容量 CC 在确定有限预算前不得进入实现或完整性验收。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 当前任务中负责人于 2026-11-13 指示“批准冻结tdd，起草implement plan”，此前已收到 OPEN-02 未决项摘要。 |
| 经办人确认 | 已获负责人明确授权按 `FROZEN WITH OPEN ITEMS` 冻结 TDD；底层状态仍为 Missing。 |

### EXEMPTION-TDD-M3-OPEN-03-001

| 字段 | 记录 |
|---|---|
| 豁免项 | TDD v0.2 `OPEN-03`：目标运行环境 / 调用链是否能保持单个 Odoo `REPEATABLE READ` transaction read view，以及 Accept 时 freshness 语义尚未验证 / 裁定。 |
| 状态 | `Missing` |
| 原因 | 源码确认 Odoo cursor 默认隔离级别，但目标运行链测试和 M3 freshness 决议未完成。负责人批准 TDD 带此未通过项冻结。 |
| 影响 | 不声称目标环境已提供单事务完整性。分页 / 关系收集实现前须完成隔离验证；不默认 Accept 前重复完整查询。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 当前任务中负责人于 2026-11-13 指示“批准冻结tdd，起草implement plan”，此前已收到 OPEN-03 未决项摘要。 |
| 经办人确认 | 已获负责人明确授权按 `FROZEN WITH OPEN ITEMS` 冻结 TDD；底层状态仍为 Missing。 |

### EXEMPTION-TDD-M3-OPEN-04-001

| 字段 | 记录 |
|---|---|
| 豁免项 | TDD v0.2 `OPEN-04`：record projection、aggregation、semantic transform 的任务级输出核验边界未完成 TV。 |
| 状态 | `Missing` |
| 原因 | 任务类型的完整性 / 语义验证证据尚未按通用 fixture 验证。负责人批准 TDD 带此未通过项冻结。 |
| 影响 | 不降低任何完整交付要求；用户要求完整而文件输出不能证明满足任务契约时，禁止标记完整或作为完整结果交付。CC-M3-04 前需关闭。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 当前任务中负责人于 2026-11-13 指示“批准冻结tdd，起草implement plan”，此前已收到 OPEN-04 未决项摘要。 |
| 经办人确认 | 已获负责人明确授权按 `FROZEN WITH OPEN ITEMS` 冻结 TDD；底层状态仍为 Missing。 |

### EXEMPTION-TDD-M3-OPEN-05-001

| 字段 | 记录 |
|---|---|
| 豁免项 | TDD v0.2 `OPEN-05`：Registry model / field metadata 面向哪些角色可见的安全决议未完成。 |
| 状态 | `Missing` |
| 原因 | 已有 TV 确认 Registry / `fields_get()` 的技术边界，但角色范围的正式安全决议未完成。负责人批准 TDD 带此未通过项冻结。 |
| 影响 | 不扩大业务记录权限；`fields_get()` 过滤、ACL、Record Rules 和字段访问仍不可绕过。Registry 扩展在 metadata 范围决议前阻断。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 当前任务中负责人于 2026-11-13 指示“批准冻结tdd，起草implement plan”，此前已收到 OPEN-05 未决项摘要。 |
| 经办人确认 | 已获负责人明确授权按 `FROZEN WITH OPEN ITEMS` 冻结 TDD；底层状态仍为 Missing。 |

### EXEMPTION-TDD-M3-OPEN-06-BUS-001

| 字段 | 记录 |
|---|---|
| 豁免项 | TDD v0.2 `OPEN-06`：Odoo Bus 默认 / 显式订阅路径首次通知时序与 UI 可见性未验证。 |
| 状态 | `Missing` |
| 原因 | Silent Retrieval TV 未验证 Bus fan-out 和真实 UI。负责人批准 TDD 带此未通过项冻结。 |
| 影响 | 不宣称全链路 Silent Retrieval 通过；依赖该路径的静默实现须先通过 Bus / Discuss / SSE 验证。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 当前任务中负责人于 2026-11-13 指示“批准冻结tdd，起草implement plan”，此前已收到 OPEN-06 未决项摘要。 |
| 经办人确认 | 已获负责人明确授权按 `FROZEN WITH OPEN ITEMS` 冻结 TDD；底层状态仍为 Missing。 |

### EXEMPTION-TDD-M3-OPEN-06-STREAM-001

| 字段 | 记录 |
|---|---|
| 豁免项 | TDD v0.2 `OPEN-06`：流式工具续接试验失败，generator return value 未继续到工具执行链。 |
| 状态 | `Failed`（原 TV 结论保持不变） |
| 原因 | Silent Retrieval TV 实际观察到 Provider 仅调用一次，未产生 Retriever 执行记录；下游不得宣称流式静默通过。负责人批准保留该失败并冻结 TDD。 |
| 影响 | 不覆盖或隐藏流式 assistant tool-call 消息；流式 Silent Retrieval 不作为当前可交付能力。是否修复须走下游方案并验证，不能修改上游 `odoo-llm`。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 当前任务中负责人于 2026-11-13 指示“批准冻结tdd，起草implement plan”，此前已收到 OPEN-06 的 NOT VERIFIED 状态与流式失败结果。 |
| 经办人确认 | 已获负责人明确授权按 `FROZEN WITH OPEN ITEMS` 冻结 TDD；原始 Failed 状态保持不变。 |

## M3 Implementation Plan v0.1 冻结与适用性裁定

### PLAN-M3-001

| 字段 | 记录 |
|---|---|
| 批准事项 | Office Engine M3 Implementation Plan v0.1（修订后的三 CC 版本） |
| 冻结结果 | `Frozen`; baseline validity `VALID`; baseline date `2026-11-13` |
| DDD 适用性 | N/A。M3 为现有 Office Engine 优化，不引入新业务 aggregate 或 domain state；M2 SRS 与 M3 TDD 继续作为对应权威基线。 |
| 批准范围 | 批准计划中的三 CC 划分、依赖次序、范围、验收和按 CC 划分的 OPEN 门禁；本记录不关闭任何 TDD OPEN，也不改变其原始 `Missing` / `Failed` 状态。 |
| 未授权事项 | 不授权创建/冻结正式 CC、编码、Provider 调用或外发、数据库操作、模块升级、部署或发布。各 CC 仍须满足自己的入口门禁并另行获得 Coding Authorization。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 当前任务中负责人明确指示：“冻结计划，起草cc-01契约”。该指令批准当前三 CC 计划基线；计划中列明的 OPEN-01 Domain Schema facet、OPEN-05 metadata scope、环境和角色门禁仍未解决。 |
| 经办人确认 | 计划状态已更新为 Frozen / VALID；CC-M3-01 仍因其专属技术及环境门禁处于 BLOCKED。 |

## M3 TDD v0.3 / Plan v0.2 / CC-M3-01 v0.2 — 批准与实施授权

### DECISION-M3-SEC-001

| 字段 | 记录 |
|---|---|
| 决定 | `discover` 和 `describe` 是通用 Registry Schema Discovery：对现有 Retriever 工具调用者开放模型与字段定义，不检查当前用户业务模型 ACL、Record Rules 或字段组；不读取业务记录、不使用 `sudo()`。`search` 严格遵守调用者当前 ORM 权限。 |
| 关闭项 | 关闭 TDD `OPEN-05` 的设计决策门禁。实施行为仍由 `TEST-RET-002` 验收；该测试尚未运行，不代表 Passed。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 当前任务中负责人明确决定：“discover 和 describe 是通用 Schema Discovery 能力，不受业务模型 ACL、Record Rules 限制……search 必须严格遵守当前用户的 ORM 权限，不允许 sudo 或权限绕过。” |

### TDD-M3-002

| 字段 | 记录 |
|---|---|
| 批准事项 | `docs/design/TDD_office_engine_m3_v0.3.md` |
| 冻结结果 | `FROZEN WITH OPEN ITEMS`；版本 v0.2 原样保留为历史基线 |
| 本轮设计调整 | Registry metadata 权限按 `DECISION-M3-SEC-001`；关闭 OPEN-05 设计门禁；原 OPEN-01 拆为 OPEN-01a（Domain Schema 三层兼容性，CC-M3-01 实施验收）及 OPEN-01b（Hosted CI handoff，CC-M3-02 前置 Spike）；对齐三 CC 边界与既有开发数据库限制。 |
| 未通过项 | OPEN-01b、OPEN-02、OPEN-03、OPEN-04、OPEN-06 仍按原状态保留并由 v0.2 对应授权记录追溯；不宣称 Passed。OPEN-01a 的三层测试必须在 CC-M3-01 关闭前通过；OPEN-05 不再作为未决项。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 负责人已审阅修订稿并指示：“批准冻结cc，进入实施”；该指令被执行为冻结 CC-M3-01 所需的 TDD / Plan 版本化前置基线，并授权后续进入 CC-M3-01 实施。 |
| 经办人确认 | TDD v0.3 已发布为独立冻结版本；v0.2 未覆盖。未运行测试仍为 NOT RUN / Missing。TDD 冻结本身不授权超出 CC 的操作。 |

### PLAN-M3-002

| 字段 | 记录 |
|---|---|
| 批准事项 | `docs/implementation/IMPLEMENTATION_PLAN_office_engine_m3_v0.2.md` |
| 冻结结果 | `Frozen`; baseline validity `VALID`; baseline date `2026-11-13` |
| 基线 | M3 TDD v0.3（`TDD-M3-002`）、M2 SRS v1.1.0 及 `DECISION-M3-SRS-NA-001` |
| 门禁变更 | OPEN-05 已按负责人决策关闭；OPEN-01a 三层 Schema 兼容验证属于 CC-M3-01 实施验收，不是开工门禁；OPEN-01b handoff Spike 仍是 CC-M3-02 前置；测试环境在实际执行前核实，不要求在技术冻结前指定环境或人员。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 负责人指示“批准冻结cc，进入实施”；据此批准与冻结 CC-M3-01 所需的计划修订，并完成基线对齐。 |
| 经办人确认 | 使用三 CC 计划；本计划不授权 CC-M3-02/03。 |

### CC-M3-01-001

| 字段 | 记录 |
|---|---|
| 批准事项 | `docs/implementation/CC-M3-01_Retriever_Enhancement_v0.2.md` |
| 冻结结果 | `Frozen`; CC-M3-01 开始实施 |
| 授权范围 | 仅实施 CC-M3-01 范围内的下游 `office_engine_m3` addon 与相应测试；不修改上游 `odoo-llm`、M2 addon 或其他 CC。 |
| 数据库边界 | 只允许使用现有开发数据库 `odoo18e_llm`。禁止创建新数据库、连接生产数据库或修改既有业务记录 / ACL。合成测试通过 Odoo 测试事务回滚。 |
| Provider 边界 | 本记录授权 CC 范围内编码与本地 / Odoo 测试；真实 Provider 调用仍须满足 CC 的专项授权要求。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 当前任务中负责人明确指示：“批准冻结cc，进入实施”，并补充：“我们现在是开发环境，不批准新建数据库，只允许使用odoo18e_llm数据库，继续实施。” |
| 经办人确认 | 负责人命令作为本 CC 的 Coding Authorization；不授权生产操作、外部数据外发、其他 CC 或发布。 |

## M3 v0.4 / Plan v0.3 / CC-M3-02 v0.2 — 带未决项冻结授权

### EXEMPTION-TDD-M3-V04-OPEN-01B-001

| 字段 | 记录 |
|---|---|
| 豁免项 | TDD v0.4 / Plan v0.3 / CC-M3-02 v0.2 的 `OPEN-01b`：Hosted Code Interpreter handoff 最小可行性 Spike 尚未执行。 |
| 状态 | `Missing`（前置 Spike）；完整 148 条及更大有界数据集验收为 `NOT RUN`。 |
| 原因 | 本次授权仅冻结设计、计划和 CC 文档；Spike 与完整导出测试留在获准的后续阶段执行。 |
| 影响 | 本记录只授权三个文档按 `FROZEN WITH OPEN ITEMS` 冻结，不宣称 handoff 可行，不豁免最终验收。OPEN-01b Spike 通过前，CC-M3-02 不得实施；148 条、更大数据集和 Hosted CI 实读验收仍为强制要求。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 负责人已获知 OPEN-01b Spike Missing 及实施仍受门禁限制后，于 2026-11-13 明确指示：“批准冻结3份文档”。 |
| 经办人确认 | 仅按带未决项方式冻结文档；Spike 状态保持 Missing，CC-M3-02 实施仍被阻断，另需 Coding Authorization。 |

### EXEMPTION-TDD-M3-V04-OPEN-02-001

| 字段 | 记录 |
|---|---|
| 豁免项 | TDD v0.4 / Plan v0.3 / CC-M3-02 v0.2 的 `OPEN-02`：有界资源可行性 Spike 未执行；有限预算及限额验收尚未取得。 |
| 状态 | `Missing`（前置 Spike）；限额及实施验收为 `NOT RUN`。 |
| 原因 | 本次授权仅冻结文档；资源区间和信号测量 Spike 留在后续 CC-M3-02 门禁内。 |
| 影响 | 只允许文档带 OPEN 状态冻结，不代表可无界处理数据。OPEN-02 Spike 通过前不得开始 CC-M3-02 实施；实施时仍须测定有限预算，并通过限额内、边界和超限测试。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 负责人已获知 OPEN-02 Spike Missing 及实施仍受门禁限制后，于 2026-11-13 明确指示：“批准冻结3份文档”。 |
| 经办人确认 | 仅按带未决项方式冻结文档；OPEN-02 仍是 CC-M3-02 实施前置门禁。 |

### EXEMPTION-TDD-M3-V04-OPEN-03-001

| 字段 | 记录 |
|---|---|
| 豁免项 | TDD v0.4 / Plan v0.3 / CC-M3-02 v0.2 的 `OPEN-03`：同一 cursor / transaction 读视图的最小可行性 Spike 未执行。 |
| 状态 | `Missing`（前置 Spike）；读视图和并发变化实施验收为 `NOT RUN`。 |
| 原因 | 本次授权仅冻结文档；目标调用边界验证留在后续 CC-M3-02 门禁内。 |
| 影响 | 只允许文档带 OPEN 状态冻结，不证明目标运行路径已有同一读视图保证。OPEN-03 Spike 通过前不得开始 CC-M3-02 实施；实现验收仍须核验跨页及关联查询的一致性和 freshness 边界。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 负责人已获知 OPEN-03 Spike Missing 及实施仍受门禁限制后，于 2026-11-13 明确指示：“批准冻结3份文档”。 |
| 经办人确认 | 仅按带未决项方式冻结文档；OPEN-03 仍是 CC-M3-02 实施前置门禁。 |

### EXEMPTION-TDD-M3-V04-OPEN-04-001

| 字段 | 记录 |
|---|---|
| 豁免项 | TDD v0.4 / Plan v0.3 / CC-M3-02 v0.2 的 `OPEN-04`：现有 Candidate / 文件路径的客观输出核验可行性 Spike 未执行。 |
| 状态 | `Missing`（前置 Spike）；投影、Hosted CI 输出及版本完整性实施验收为 `NOT RUN`。 |
| 原因 | 本次授权仅冻结文档；最小文件 / identity 核验 Spike 留在后续 CC-M3-02 门禁内。 |
| 影响 | 只允许文档带 OPEN 状态冻结，不降低完整性交付门槛。OPEN-04 Spike 通过前不得开始 CC-M3-02 实施；客观完整性检查及任务级验证等级仍须满足冻结 TDD。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 负责人已获知 OPEN-04 Spike Missing 及实施仍受门禁限制后，于 2026-11-13 明确指示：“批准冻结3份文档”。 |
| 经办人确认 | 仅按带未决项方式冻结文档；OPEN-04 仍是 CC-M3-02 实施前置门禁。 |

### EXEMPTION-TDD-M3-V04-OPEN-06-BUS-001

| 字段 | 记录 |
|---|---|
| 豁免项 | TDD v0.4 / Plan v0.3 的 `OPEN-06` Bus / Discuss 首次通知时序和真实 UI 可见性未验证。 |
| 状态 | `Missing`。 |
| 原因 | 本次授权仅冻结三份文档；Bus fan-out / 真实 UI 验证属于后续 CC-M3-03。 |
| 影响 | 只允许 TDD 和计划按 `FROZEN WITH OPEN ITEMS` 冻结，不宣称全链路 Silent Retrieval 通过。CC-M3-03 对任何声称静默的路径仍须先取得相应证据。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 负责人已获知 Bus/UI 证据 Missing 后，于 2026-11-13 明确指示：“批准冻结3份文档”。 |
| 经办人确认 | Bus/UI 状态保持 Missing；此授权不豁免 CC-M3-03 对所交付静默路径的验收。 |

### EXEMPTION-TDD-M3-V04-OPEN-06-STREAM-001

| 字段 | 记录 |
|---|---|
| 豁免项 | TDD v0.4 / Plan v0.3 的流式工具续接路径未能将 generator return value 传至后续工具执行。 |
| 状态 | `Failed`（原 TV 结果保持不变）。 |
| 原因 | Silent Retrieval TV 实际流式工具续接失败；本次只冻结文档，不修复或重测。 |
| 影响 | 只允许 TDD 和计划以 `FROZEN WITH OPEN ITEMS` 发布，不代表流式路径可用或静默通过。不得隐藏未验证流式工具消息；若该路径纳入后续交付，须先修复并验证，且不得修改上游 `odoo-llm`。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 负责人已获知流式续接 Failed 后，于 2026-11-13 明确指示：“批准冻结3份文档”。 |
| 经办人确认 | 原始 Failed 状态保持不变；本授权不宣称通过，也不授权实施。 |

### TDD-M3-003

| 字段 | 记录 |
|---|---|
| 批准事项 | `docs/design/TDD_office_engine_m3_v0.4.md`（Office Engine M3 技术详细设计 v0.4） |
| 冻结结果 | `FROZEN WITH OPEN ITEMS`；当前技术基线；版本 v0.3 保留为历史基线 |
| 豁免记录 ID | `EXEMPTION-TDD-M3-V04-OPEN-01B-001`、`EXEMPTION-TDD-M3-V04-OPEN-02-001`、`EXEMPTION-TDD-M3-V04-OPEN-03-001`、`EXEMPTION-TDD-M3-V04-OPEN-04-001`、`EXEMPTION-TDD-M3-V04-OPEN-06-BUS-001`、`EXEMPTION-TDD-M3-V04-OPEN-06-STREAM-001` |
| 批准范围 | 冻结 TDD v0.4 作为后续设计 / CC 的技术基线；所有 OPEN、Missing、Failed 和 NOT RUN 状态按原义保留。 |
| 未授权事项 | 不授权 CC 实施、Provider 调用或外发、数据库操作 / 模块升级、部署、发布，亦不改变 CC-M3-02 的前置 Spike 门禁。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 负责人已获知三份文档的 OPEN 状态及 CC-M3-02 实施门禁仍阻断后，于 2026-11-13 明确指示：“批准冻结3份文档”。 |
| 经办人确认 | 仅按 FWOI 冻结，不把任何未执行验证标记为 Passed，不放行实现。 |

### PLAN-M3-003

| 字段 | 记录 |
|---|---|
| 批准事项 | `docs/implementation/IMPLEMENTATION_PLAN_office_engine_m3_v0.3.md`（Office Engine M3 Implementation Plan v0.3） |
| 冻结结果 | `Frozen with open items`；baseline validity `VALID`；当前计划基线 |
| 豁免记录 ID | 同 `TDD-M3-003` 列出的六项 `EXEMPTION-TDD-M3-V04-*` 记录；底层状态保持 Missing / Failed |
| 批准范围 | 冻结三 CC 次序、范围和门禁映射；CC-M3-02 已冻结但 OPEN-01b/02/03/04 未完成且无 Coding Authorization，不能实施。 |
| 未授权事项 | 不授权任何 CC-M3-02/03 实施、Provider 调用或外发、数据库操作 / 模块升级、部署或发布。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 负责人于 2026-11-13 明确指示：“批准冻结3份文档”；该指示只批准基线冻结。 |
| 经办人确认 | 计划已更新为 v0.3 / `VALID`；OPEN 门禁状态未更改，任何实现仍须独立授权。 |

### CC-M3-02-001

| 字段 | 记录 |
|---|---|
| 批准事项 | `docs/implementation/CC-M3-02_完整数据至Office_v0.2.md`（CC-M3-02 v0.2） |
| 冻结结果 | `FROZEN WITH OPEN GATES`；CC 范围与验收契约冻结，未授权实施 |
| 豁免记录 ID | `EXEMPTION-TDD-M3-V04-OPEN-01B-001`、`EXEMPTION-TDD-M3-V04-OPEN-02-001`、`EXEMPTION-TDD-M3-V04-OPEN-03-001`、`EXEMPTION-TDD-M3-V04-OPEN-04-001` |
| 批准范围 | 冻结 CC 的范围、入口 Spike、实施验收和完成定义；四项最小前置 Spike 仍为 Missing，最终实施测试仍为 NOT RUN。 |
| Coding Authorization | **未批准。** 本记录不准许开始编码或 Provider / Hosted CI 外发。四项 Spike 通过后仍须单独取得 Coding Authorization。 |
| 数据库边界 | 任何后续获准测试仅使用现有开发数据库 `odoo18e_llm`；禁止新建数据库或访问生产环境。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 负责人于 2026-11-13 明确指示：“批准冻结3份文档”；本指示不包含 CC-M3-02 实施授权。 |
| 经办人确认 | 仅冻结文档；未调用 Provider、未访问数据库、未修改代码、未运行实施测试、未提交或推送 Git。 |

`Freeze disposition: FROZEN WITH OPEN ITEMS` 仅适用于本次获批的文档冻结。以上未决证据状态、实施前 Spike、最终验收要求和独立 Coding Authorization 门禁均保持有效。

### CC-M3-02-002

| 字段 | 记录 |
|---|---|
| 批准事项 | `docs/implementation/CC-M3-02_完整数据至Office_v0.2.md`（CC-M3-02 v0.2） |
| 授权范围 | 按冻结 CC-M3-02 实施范围开展下游 `office_engine_m3` 编码与自动化 / ORM / 集成测试；不得修改 `odoo-llm`、`office_engine_m2`、其他 addon 或扩大 CC。 |
| 前置门禁 | OPEN-01b / 02 / 03 / 04 最小可行性 Spike 均通过；证据见 `docs/implementation/ATR-M3-02_Preimplementation_Spikes.md` 与 `docs/verification/TV_CC_M3_02_Preimplementation_Spikes_20261115.md`。完整实施验收仍为 NOT RUN。 |
| 数据库边界 | 只允许使用现有开发数据库 `odoo18e_llm`；禁止创建数据库、访问生产库或修改既有业务记录。测试使用合成数据和回滚事务；任何模块安装 / 升级先核对目标库。 |
| Provider 边界 | Coding Authorization 不构成新的 Provider / Hosted Code Interpreter 外发授权；真实 Provider 调用仍须按 CC 在每次请求前取得专项授权，且只可发送合成数据。 |
| 其他未授权事项 | 不授权部署、发布、真实业务数据外发、CC-M3-03、Git 提交或推送。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 负责人于 2026-11-15 明确指示：“授权进入cc-02实施”。 |
| 经办人确认 | 仅按 CC-M3-02 v0.2 实施；TDD v0.4 / Plan v0.3 保持冻结基线；实现与验收证据持续写入本 CC 的 IHR / ATR。 |

### CC-M3-02-003

| 字段 | 记录 |
|---|---|
| 批准事项 | 继续实施 CC-M3-02；解决 M3 新建工作簿与现有 M2 Candidate 生命周期的兼容性 |
| 授权范围 | 负责人于 2026-11-16 明确授权优先复用 Candidate → Accept → Finalize；允许为此作必要的下游 M2 兼容性修改，须保留 M2 原有行为和用户确认门禁。授权完成 CC-M3-02 代码、自动化测试、真实 Provider 集成验证，并更新兼容性设计补充、IHR 与 ATR。 |
| Provider 边界 | 允许使用已配置的真实 Provider / Hosted Code Interpreter 验证；只使用合成数据。`OpenAI GPT-5.6 Luna` 的测试 token 上限仅为进程级覆盖，不持久化修改 Provider 配置。 |
| 数据库边界 | 仅现有开发数据库 `odoo18e_llm`；不创建数据库、不访问生产库或其他数据库；业务测试数据使用合成记录和回滚事务。 |
| 保留约束 | 不修改 `odoo-llm`；M2 `action="create"` legacy direct-V1 行为保持；M3 不绕过 Candidate、Accept、Reject、Finalize；不生成本地 Excel 业务内容；不部署、不发布。 |
| Git 边界 | 本次未授权 Git commit / push；不得提交或推送。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`） |
| 授权证据 | 负责人于 2026-11-16 明确指示：“继续实施 CC-M3-02……已授权解决 M3 新建工作簿与 M2 Candidate 生命周期的兼容性问题……完成代码修改、自动化测试及真实 Provider 集成验证……不要因正常的接口兼容性问题反复停止开发或申请授权。” |
| 经办人确认 | 此项授权仅扩展 CC-M3-02 的兼容性实施和 Provider 测试边界；实际结果按 ATR 记录。真实 Provider 输出验证未通过，CC 不关闭。 |

### CC-M3-03-001

| 字段 | 记录 |
|---|---|
| 批准事项 | `docs/implementation/CC-M3-03_静默检索与最终HVR_v0.2.md`（CC-M3-03 v0.2） |
| 冻结结果 | `FROZEN WITH OPEN ITEMS`；范围与验收契约冻结，按本记录进入实施 |
| 一次性 Coding Authorization | 授权按 CC-M3-03 v0.2 在下游 `office_engine_m3` 实施 Silent Retrieval、自动化 / 集成测试和回归；仅在该 CC 范围内编码、修复、升级开发环境和维护实施证据。不得修改上游 `odoo-llm`、M2 addon 或其他 CC。 |
| 数据库边界 | 仅现有开发数据库 `odoo18e_llm`；授权使用 Odoo ORM 准备和清理 148 条合成出库订单 / 关联产品明细并运行本 CC 测试；不得创建数据库、访问生产或其他数据库。不得以 SQL / RPC 操作业务数据。 |
| Provider / Hosted CI 边界 | 授权在遵守既有 M2 数据外发政策前提下，使用当前配置的真实 Provider / Hosted Code Interpreter 完成本 CC 非流式 HVR；只允许发送本 CC 的合成数据和必要任务指令。不得使用真实客户数据或泄露密钥，不改变持久 Provider 配置。该授权不豁免或改变 M2 外发政策。 |
| HVR 边界 | 授权通过当前会话可用的 Odoo 内置浏览器 / 已登录开发 UI，运行自然语言 Agent → Retriever → Office → Candidate → 明确 Accept → Finalize → 下载及独立 XLSX 核验。测试不得预注入模型 / 字段技术参数、Domain、Query Plan 或工具调用。 |
| Git 边界 | 授权按项目流程提交并推送精确属于 CC-M3-03 的代码、测试、HVR 与关闭证据；不得混入其他工作区文件。 |
| 其他未授权事项 | 不授权创建数据库、生产操作、修改上游或不相关模块、改变冻结 TDD / Plan、合并、部署或发布。流式路径只验证安全可见边界，不授权修复上游 generator。 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；Git 身份 `rambolee200311 <rambolee200311@hotmail.com>`） |
| 授权证据 | 负责人于 2026-11-16 明确指示：“冻结cc-03,进入实施”。结合此前 CC-M3-03 v0.2 要求将开发、Provider、Hosted CI 与 HVR 合并为一次授权，该指示批准冻结本 CC 并一次性授权上述完整范围。 |
| 经办人确认 | 同一授权记录覆盖本 CC 规定的编码、现有开发库合成 fixture、Provider / Hosted CI、内置浏览器 HVR、定向回归、证据维护及范围内 Git 提交推送；不逐次请求同一授权。测试结果依实际证据记录，授权不代表任何测试已通过。 |

## M3 根记录中心嵌套 JSON — v0.7 / v0.8 / Plan v0.4 / CC-M3-05 v0.2

### TDD-M3-004

| 字段 | 记录 |
|---|---|
| 批准事项 | M3 TDD v0.7；负责人批准以通用根记录中心嵌套 JSON 作为 Provider 数据交付结构 |
| 冻结结果 | FROZEN WITH OPEN ITEMS；历史版本保留，未决状态按文档原义保留 |
| 批准范围 | 冻结路线决策及其关系图、Collector / Data Handoff 边界和逐 edge 客观 receipt 原则；详细 payload 契约在 v0.8 中版本化补齐 |
| 授权证据 | 负责人已批准两轮 A/B TV 结论并指示以根记录中心嵌套 JSON 为 Provider 数据交付结构。 |

### TDD-M3-005

| 字段 | 记录 |
|---|---|
| 批准事项 | office_engine/docs/design/TDD_office_engine_m3_v0.8.md |
| 冻结结果 | FROZEN WITH OPEN ITEMS；直接基线为 v0.7 / TDD-M3-004 |
| 修订范围 | 明确 Collector 独占 ORM 读取、分页、批量关联、嵌套组装及 canonical payload；Data Handoff 仅校验字节数 / SHA 并原样传递；明确 parent_key、office.export.dataset.v2、receipt v4 及客观完整性范围。保留其余 TDD 能力与 OPEN 状态。 |
| 批准证据 | 负责人当前指示要求版本化修订 M3 TDD、Implementation Plan 和 CC，冻结文档并修改产品代码。 |
| 经办人确认 | v0.7 保留不变；v0.8 是当前冻结技术基线。文档冻结不代表实施验收通过。 |

### PLAN-M3-004

| 字段 | 记录 |
|---|---|
| 批准事项 | office_engine/docs/implementation/IMPLEMENTATION_PLAN_office_engine_m3_v0.4.md |
| 冻结结果 | FROZEN WITH OPEN ITEMS；基线为 TDD v0.8 / TDD-M3-005 |
| 批准范围 | 记录 M3-05 新增实施范围、组件职责、关系图和 receipt 契约、测试策略及当前 CC 状态；不改写已关闭 CC 状态，不扩大 HVR 范围。 |
| 实施授权 | 仅 CC-M3-05 按 CC-M3-05-001 实施。 |
| 批准证据 | 负责人当前指示要求版本化修订并冻结 Implementation Plan。 |

### CC-M3-05-001

| 字段 | 记录 |
|---|---|
| 批准事项 | office_engine/docs/implementation/CC-M3-05_业务根记录嵌套JSON数据交付_v0.2.md |
| 冻结结果 | FROZEN；基线为 TDD v0.8 / Plan v0.4 |
| 一次性 Coding Authorization | 授权按 CC-M3-05 v0.2 修改 office_engine_m3 中列明的 Tool Schema、Agent 规划指引、Collector、Data Handoff、receipt 接线和对应测试；完成自动化、受影响回归、真实 Provider / Hosted CI 合成数据组件集成，更新 IHR / ATR / Final Report 并提交负责人关闭评审。 |
| 数据库边界 | 仅使用现有开发数据库 odoo18e_llm；不得创建数据库或访问生产。测试数据为合成数据，按事务回滚或有证据地清理。 |
| Provider 边界 | 授权本 CC 所需的真实 Provider / Hosted Code Interpreter 组件测试，仅发送合成数据；不修改持久 Provider 设置，不发送真实业务记录或凭据。 |
| 验收边界 | 不进行 HVR 或浏览器 UI 验收；完整业务 UI HVR 归 CC-M4-05。保留现有 Candidate、用户确认、版本、安全和验证契约，不新增业务门禁。 |
| Git 边界 | 未授权 Git 提交、推送、部署或发布。 |
| 授权证据 | 负责人当前指示：“修订TDD、Implementation Plan 和 CC后，冻结文档和修改产品代码。” |
| 经办人确认 | 授权只覆盖冻结 CC v0.2 列明的实施、测试与证据更新；实际测试状态以 ATR / 原始证据为准，不预先代表通过或关闭。 |

### CC-M3-05-002

| 字段 | 记录 |
|---|---|
| 批准事项 | CC-M3-05 v0.2 正式关闭 |
| 负责人决定 | 关闭评审通过；确认 `office_engine_m3/services/export_verification.py` 为适配嵌套数据结构所作的必要修改，纳入本 CC 实施范围。 |
| 范围边界 | 保留已披露遗留事项及测试边界；不得扩大 CC-M3-05 的实施或测试范围。 |
| 后续授权 | 返回 CC-M4-05，先完成 HVR-05 第三轮，再进行 HVR-04 补测；真实 Provider、真实 Odoo UI、独立 Oracle。 |
| 日期 | 2026-11-27 |

## M3 多根嵌套 JSON — TDD-M3-006 / PLAN-M3-005 / CC-M3-06-001

### TDD-M3-006

| 字段 | 记录 |
|---|---|
| 批准事项 | `office_engine/docs/design/TDD_office_engine_m3_v0.10.md` |
| 冻结结果 | FROZEN WITH OPEN ITEMS；基线为 TDD v0.8 / TDD-M3-005，保留 v0.8 与 CC-M3-05 历史事实 |
| 修订与冻结范围 | 冻结 CC-M3-06 多根 Tool 请求 `sources[]`、数据 envelope `roots[]`、receipt v5、累计现有资源预算、单根兼容、投影行复合身份边界及自动化 / Provider 组件验收要求；聚合结果不伪造源身份；Candidate 生命周期不变 |
| 授权证据 | 负责人于 2026-11-27 指示：“原则批准 CC-M3-06 v0.1……统一术语……确保新增可空参数不影响显式 action 路由……复合来源身份及隐藏身份列仅适用于可直接追溯原始记录的投影行……同步修订 TDD、Implementation Plan 和 CC-M3-06，冻结 v0.2。” |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；对应负责人既有记录） |

### PLAN-M3-005

| 字段 | 记录 |
|---|---|
| 批准事项 | `office_engine/docs/implementation/IMPLEMENTATION_PLAN_office_engine_m3_v0.6.md` |
| 冻结结果 | FROZEN WITH OPEN ITEMS；基线为 TDD v0.10 / TDD-M3-006；历史 Plan v0.4 保留 |
| 批准范围 | 将 CC-M3-06 纳入实施计划，统一 `sources[]` 请求与 `roots[]` envelope 术语；HVR-06 保留在 CC-M4-05 |
| 批准证据 | 同一负责人指令批准同步修订并冻结 Implementation Plan；没有授权 Git 提交 / 推送 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；对应负责人既有记录） |

### CC-M3-06-001

| 字段 | 记录 |
|---|---|
| 批准事项 | `office_engine/docs/implementation/CC-M3-06_通用多根嵌套JSON数据交付_v0.2.md` |
| 冻结结果 | FROZEN；实施按冻结 CC v0.2 执行；关闭须另交负责人验收 |
| 一次性实施授权 | 修改 CC 范围内现有 Office Tool Schema / dispatch、Collector、Handoff、receipt、验证器及测试；完成自动化回归、真实 Provider / Hosted CI 组件集成、IHR / ATR / Final Report。Tool action 显式路由回归与投影身份范围属于强制验收。 |
| 技术 / 业务边界 | 仅复用现有 Tool、Collector、Handoff、Route B 和 Candidate 生命周期；不新增业务模型、公开 Tool、业务门禁或并行机制；不执行或关闭 HVR-06。 |
| 数据库与 Provider | 仅使用现有开发数据库 `odoo18e_llm`；不得创建数据库或访问其他业务数据库/生产环境。真实 Provider 组件集成只使用 CC 测试所需的合成数据。 |
| Git 边界 | 不授权 Git 提交或推送。 |
| 授权证据 | 负责人于 2026-11-27 指示：“授权按冻结契约实施，完成自动化回归、真实 Provider 组件集成及 CC 交付报告，提交负责人验收。” |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；对应负责人既有记录） |
| 经办人确认 | 仅在 v0.2 列明的范围内修改。授权不预示任何测试通过或 CC 关闭。 |


## M3 表级行粒度与关系探索 A/B TV — TDD-M3-007 / PLAN-M3-006 / CC-M3-07-FREEZE-001

### TDD-M3-007

| 字段 | 记录 |
|---|---|
| 批准事项 | `office_engine/docs/design/TDD_office_engine_m3_v0.11.md` |
| 冻结结果 | FROZEN WITH OPEN ITEMS；以 TDD v0.10 / TDD-M3-006 为直接冻结基线；历史版本保留 |
| 冻结范围 | row_source 表级行粒度、旧请求缺属性兼容、Handoff/Verifier 对齐、受限 Hosted CI 执行证据、indeterminate 现有字段持久化；Agent 关系探索候选不采纳，能力缺口保持 OPEN |
| 评审证据 | `office_engine/docs/verification/TV_M4_Relationship_Exploration_AB_20261201.md`；A/B 各 3 个独立 Thread，均 1/3 综合 PASS，入库关系续探均 0/2，B 组一例范围偏离；无 Provider timeout |
| 授权证据 | 负责人于 2026-12-01 指示：“根据 TV 结果决定是否采纳新指引，再完成 TDD v0.11、Plan v0.7 和 CC-M3-07 的评审冻结。” |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；对应负责人既有记录） |
| 实施授权 | 未授权；本记录只冻结设计基线 |

### PLAN-M3-006

| 字段 | 记录 |
|---|---|
| 批准事项 | `office_engine/docs/implementation/IMPLEMENTATION_PLAN_office_engine_m3_v0.7.md` |
| 冻结结果 | FROZEN WITH OPEN ITEMS；基线为 TDD v0.11 / TDD-M3-007；历史 Plan v0.6 / PLAN-M3-005 保留 |
| 冻结范围 | 建立 CC-M3-07 的实施范围和验收顺序；排除 A/B TV 不支持的 Agent 指引修改与关系探索回归；Agent 关系探索能力仍为 OPEN |
| 授权证据 | 与 TDD-M3-007 同一负责人指示；明确要求根据 TV 结果决定指引采纳并完成 Plan v0.7 评审冻结 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；对应负责人既有记录） |
| 实施授权 | 未授权；后续须取得 CC 实施授权 |

### CC-M3-07-FREEZE-001

| 字段 | 记录 |
|---|---|
| 批准事项 | `office_engine/docs/implementation/CC-M3-07_表级行粒度与执行证据_v0.2.md` |
| 冻结结果 | FROZEN；TDD v0.11 / TDD-M3-007 与 Plan v0.7 / PLAN-M3-006 为基线 |
| 冻结范围 | row_source、旧请求兼容、Handoff/Verifier 对齐、HVR-04 action 路由回归、受限 Hosted CI audit、indeterminate 现有字段持久化及受影响回归。排除 Agent 关系指引/策略修改及其能力验收；相关 OPEN 未豁免、未宣称通过 |
| 授权证据 | 与 TDD-M3-007 同一负责人指示；明确要求完成 CC-M3-07 评审冻结 |
| 授权人 | Li Jianqiang（项目工作区账号 `lijianqiang`；对应负责人既有记录） |
| 实施授权 | 未授权；CC 冻结不构成开工、Provider 测试或 Git 授权 |

### HVR07-ACL-20261203-001

| 字段 | 记录 |
|---|---|
| 批准事项 | 在本地开发数据库 `odoo18e_llm` 为 `world.depot.outbound.order.pack.product` 增加 `stock.group_stock_manager` 只读 ACL |
| 权限范围 | read=1，write/create/unlink=0；不使用 `sudo()`，不修改现有用户密码 |
| 授权证据 | 负责人于 2026-12-03 明确回复“批准这一授权范围”，对应此前提交的最小只读 ACL 方案 |
| 实施证据 | `office_engine/docs/implementation/evidence/CC-M4-08/ACL_UPGRADE_20261203/worlddepot_upgrade.log`；升级后 uid 2 read=True，其余三项 False |
| 关联验收 | CC-M4-05 下 HVR-07；不改变 CC-M4-08 已关闭状态，也不降低 HVR 验收标准 |
| Git | 未提交、未推送 |
