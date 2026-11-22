# CC-M4-04 实施记录（IHR）

## 0. 执行元数据

| 项目 | 内容 |
|---|---|
| Intent ID | CC-M4-04 |
| CC 基线 | `CC-M4-04_Excel结果验证_v0.2.md`，FROZEN，2026-11-22 |
| 模块 | `office_engine_m3` / M2 Route B 验证路径 |
| 工作类型 | 任务适配验证、公式结果核验及回归 |
| 数据库 | 仅现有开发库 `odoo18e_llm` |
| Provider | CC-TEST-006 使用 OpenAI GPT-5.6 Luna (`gpt-5.6-luna`)；仅合成回执 |
| 开始日期 | 2026-11-22 |
| 当前状态 | CLOSED；负责人于 2026-11-22 批准关闭 |
| Git 基线 | `370ad028ed3c9dcb02ffad47d4551a14a227d172`（共享工作区；CC 实施不提交） |

## 1. Coding Contract 基线

范围及必需行为引用冻结 CC：§3、§4、CC-CHANGE-001～003、CC-PRESERVE-001～006、CC-TEST-001～008。本文不重定义测试或确认门禁。

## 2. 当前实施摘要

| 项 | 状态 |
|---|---|
| CC-CHANGE | 已实施；明细投影保留、分组聚合核验、三态回执和隔离副本重算均有当前测试覆盖 |
| Preservation Impact | Impacted：M3 Tool Schema、Collector 和 Candidate 回执；须以自动化回归证明 |
| Deviation | None |
| Stop Condition | No |
| Open Issues | 无；完整真实 UI HVR 按 CC-M4-05 范围处理 |
| 当前状态 | CLOSED；负责人于 2026-11-22 批准关闭 |

## 3. 实施历史条目（Append-only）

### IHR-001 — 源码与现有契约核对

| 字段 | 内容 |
|---|---|
| 时间 | 2026-11-22 |
| 阶段 | Implementation |
| Action | 核对冻结 CC、现有 `office` Schema、Collector、handoff、验证器和 Candidate receipt。发现列计划仅含 `label/source_field`，无法客观区分聚合分组键和指标。 |
| Reason | 判断现有契约是否足以表达可独立验证的聚合输出，避免从自然语言或工作表布局猜测。 |
| Files / Components | `office_engine_m3/models/llm_tool.py`、`services/dataset_collector.py`、`services/data_handoff.py`、`services/export_verification.py`、`services/export_orchestrator.py` |
| Contract Reference | CC-CHANGE-001～003、CC-PRESERVE-005 |
| Result | Completed |
| Deviation | None |

### IHR-002 — 明示聚合列角色

| 字段 | 内容 |
|---|---|
| 时间 | 2026-11-22 |
| 阶段 | Implementation |
| Action | 在同一 `office` Tool 的表格列描述中增加可选 `aggregate_operation`；未将其加入必填项。仅对 `grouped_aggregate` 计划校验、规范化该值，并拒绝重复输出列标签。 |
| Reason | 汇总核验必须知道哪些列是分组键、哪些列是指标；旧调用省略该字段时保持兼容。 |
| Files / Components | `models/llm_tool.py`、`services/dataset_collector.py`、`tests/test_export.py` |
| Contract Reference | CC-CHANGE-001、CC-PRESERVE-002、CC-PRESERVE-005 |
| Result | Completed |
| Deviation | None |

### IHR-003 — 任务适配验证与回执

| 字段 | 内容 |
|---|---|
| 时间 | 2026-11-22 |
| 阶段 | Implementation |
| Action | 保持 `record_projection` 原逐行身份、字段值和关系检查；为显式 `sum` / `count` 分组结果构造有限独立期望值；对差异返回 `MISMATCH`，对不支持或歧义输入返回 `INSUFFICIENT_EVIDENCE`。在现有 receipt 和 Office 响应中传递三态及验证范围，不改变 Candidate 生命周期。 |
| Reason | 分别表达有反证与证据不足，避免“文件可读”或 Agent 自述被当作正确性证明。 |
| Files / Components | `services/export_verification.py`、`services/export_orchestrator.py`、`services/data_handoff.py` |
| Contract Reference | CC-CHANGE-001～003、CC-PRESERVE-001～004 |
| Result | Completed; automated/provider evidence pending |
| Deviation | None |

### IHR-004 — 隔离公式重算

| 字段 | 内容 |
|---|---|
| 时间 | 2026-11-22 |
| 阶段 | Implementation |
| Action | 对明确计划的聚合结果公式，仅在临时副本中调用可选重算器；不改写原始 Candidate 字节。验证器限制公式位置、外链和不安全公式，并对无法重算返回证据不足。 |
| Reason | 只有任务结果依赖公式且缓存不足时才需要计算；普通明细不依赖 LibreOffice。 |
| Files / Components | `services/export_verification.py`、`tests/test_export.py` |
| Contract Reference | CC-CHANGE-002、CC-PRESERVE-003、CC-TEST-004 |
| Result | Automated evidence pending |
| Deviation | None |

### IHR-005 — 未知公式不进入重算器

| 字段 | 内容 |
|---|---|
| 时间 | 2026-11-22 |
| 阶段 | Fix |
| Action | 最终安全复核发现仅使用危险函数拒绝表不足以证明未知函数不会被执行。将可选重算器限制为经当前测试覆盖的纯本地函数；未知函数返回 `INSUFFICIENT_EVIDENCE`，且不启动重算器。新增未知函数注入回归。 |
| Reason | 冻结 CC 明确要求未知或不安全公式不能通过执行来验证；该限制只作用于可选本地重算，不限制 Hosted Code Interpreter 生成、保存或交付公式工作簿。 |
| Files / Components | `services/export_verification.py`、`tests/test_export.py` |
| Contract Reference | CC-CHANGE-002、CC-TEST-004、CC-TEST-007 |
| Result | Retest pending |
| Deviation | None |

### IHR-006 — Office 导出候选路径集成覆盖

| 字段 | 内容 |
|---|---|
| 时间 | 2026-11-22 |
| 阶段 | Implementation |
| Action | 增加仅用于自动化测试的 Hosted CI 文件工厂，经现有 `office` Tool、普通用户 Collector、handoff、Candidate 注册和任务验证完整执行“明细 + 公式汇总”及“纯聚合”合成任务。 |
| Reason | 单独调用验证函数不足以证明 Office receipt / Candidate 路径正确消费核验结果；需覆盖现有组件编排边界，不依赖 LLM 或 Hosted CI 随机输出。 |
| Files / Components | `office_engine_m3/tests/test_export.py` |
| Contract Reference | CC-TEST-002、CC-TEST-003、CC-TEST-007、CC-PRESERVE-002～004 |
| Result | Targeted integration retest PASS |
| Deviation | None |

### IHR-007 — 安全边界和最终回归复测

| 字段 | 内容 |
|---|---|
| 时间 | 2026-11-22 |
| 阶段 | Fix |
| Action | 未知公式不启动重算器的定向测试通过；M3 全模块在最终实现上 73 项通过，新增 Office 路由聚合集成用例 2 项通过；M2 Candidate/版本/fileless create 定向回归 28 项通过。最终 GPT-5.6 Luna 三态回执 Thread 均取得 1/1 Provider 请求与响应。 |
| Reason | 关闭前验证安全修复、跨层集成和 M2/M3 兼容边界。 |
| Files / Components | `services/export_verification.py`、`tests/test_export.py`、实施证据与 ATR |
| Contract Reference | CC-TEST-001～008、CC-PRESERVE-001～006 |
| Result | Completed; detailed evidence in ATR |
| Deviation | None |

## 4. 实际变更清单（当前快照）

| 文件 | 动作 | 变更概要 | CC 来源 |
|---|---|---|---|
| `office_engine_m3/models/llm_tool.py` | Modified | 可选聚合操作字段，旧调用仍不要求此字段 | CC-CHANGE-001、CC-PRESERVE-005 |
| `office_engine_m3/services/dataset_collector.py` | Modified | 验证并规范化聚合计划字段 | CC-CHANGE-001 |
| `office_engine_m3/services/data_handoff.py` | Modified | 明确将计划中的分组键/指标交给 Hosted Code Interpreter | CC-PRESERVE-002 |
| `office_engine_m3/services/export_verification.py` | Modified | 记录投影兼容、聚合核验、公式隔离重算及三态回执 | CC-CHANGE-001～003 |
| `office_engine_m3/services/export_orchestrator.py` | Modified | 现有 Candidate receipt/响应传递验证状态及范围 | CC-CHANGE-003、CC-PRESERVE-003～004 |
| `office_engine_m3/tests/test_export.py` | Modified | Oracle、差异、公式、回执和兼容性测试 | CC-TEST-001～008 |
| `office_engine_m3/__manifest__.py` | Modified | 模块版本递增以加载变更 | CC-TEST-008 |

## 5. 验收状态

CC-TEST-001～008 的执行事实、精确结果及命令见 `ATR-CC-M4-04.md`。本 CC 无未执行的强制验收项。UI HVR 按冻结 CC 不适用，由 CC-M4-05 负责；实施方不自行宣布 CC CLOSED。

### IHR-008 — 最终回归、Provider 清理和交付证据

| 字段 | 内容 |
|---|---|
| 时间 | 2026-11-22 |
| 阶段 | Final Verification |
| Action | 最终 `office_engine_m3` 全模块 75 项、直接相关 `office_engine_m2` 28 项均为 0 failure / 0 error；真实 GPT-5.6 Luna 三态回执各 1 次请求与响应。使用 Odoo ORM 只读复核模块安装版本、Provider 合成 Thread / 版本 / 附件清理、用户停用及 allowlist。补齐 ATR、FR 和证据清单。 |
| Reason | 确认最终代码基线及本 CC 强制测试状态，保留可复核的 Provider、回归与清理证据。 |
| Files / Components | `office_engine_m3`；`ATR-CC-M4-04.md`、`FR-CC-M4-04.md`、`evidence/CC-M4-04/` |
| Contract Reference | CC-TEST-001～008、CC-PRESERVE-001～006 |
| Result | PASS；提交负责人关闭评审，未自行关闭 |
| Deviation | None |

## 6. 偏离与阻断事件

截至当前无超出冻结范围的偏离，无手工数据库写入或 Provider 生产逻辑改动。若后续出现失败、临时技术阻断或清理异常，将在本节追加原始事实，不覆盖历史。

## 7. 交接摘要

CC-TEST-001～008、直接影响的 M2/M3 回归及 ORM 清理复核均有证据。负责人于 2026-11-22 审阅 IHR、ATR、FR 后批准 CC-M4-04 CLOSED。真实用户 UI HVR 留给 CC-M4-05；本 CC 未提交 Git。

### IHR-009 — 负责人批准关闭

| 字段 | 内容 |
|---|---|
| 时间 | 2026-11-22 |
| 阶段 | Owner Closure Review |
| Action | 按负责人评审决定将 CC 状态更新为 CLOSED，并在 CC、ATR、FR 记录关闭日期及验收范围；保留 Provider 三态理解测试的限定范围和 CC-M4-05 UI HVR 边界。 |
| Reason | 负责人确认冻结 CC 的 8 项强制验收均有通过证据，接受 M3 75/75 和 M2 定向 28/28 的报告结果；未独立重跑测试。 |
| Files / Components | CC-M4-04 v0.2、IHR、ATR、FR |
| Contract Reference | CC-TEST-001～008 |
| Result | CLOSED — approved by project owner |
| Deviation | None |
