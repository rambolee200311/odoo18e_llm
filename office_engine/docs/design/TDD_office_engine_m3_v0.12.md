<!--
Template source: office_engine/docs/skill/odoo-project-workflow/references/templates/Designing/TDD模板.md
Template version/status: v1.0.0 Frozen; template-sync check: PASS (2026-11-13)
Engineering-guideline sync check: PASS (reviewed against docs/AGENTS.md and project workflow skill, 2026-11-13)
v0.10 是基于冻结 TDD v0.8、经负责人原则批准并按评审意见修订的多根嵌套 JSON 技术版本。v0.9 Draft 与更早版本均保留；本版冻结多根契约，不改写 CC-M3-05 历史。
-->

# Office Engine M3 技术详细设计 v0.12

| 项目 | 内容 |
|---|---|
| 文档编号 | TDD-OFFICE-ENGINE-M3 |
| 版本 | v0.12 |
| 状态 | FROZEN WITH OPEN ITEMS — 基于 v0.11；表级行粒度、审计与 indeterminate 设计已冻结；Agent 关系续探能力仍为 OPEN；CC-M4-08 上传来源增补已冻结并获授权 |
| 项目 | `odoo18e_llm` / `office_engine` |
| 编写日期 | 2026-12-01 |
| 技术负责人 | 项目负责人（本版增补记录：`TDD-M3-008`；历史记录见附录 C） |
| 上游业务基线 | M2 SRS v1.1.0 Frozen，仅作为 M2 兼容约束；M3 专属 SRS 已由负责人裁定 N/A（`DECISION-M3-SRS-NA-001`） |
| 上游技术基线 | M2 TDD v2.1.0 Frozen，连同有效的 v2.1.1 工具边界修订、v2.1.2 CC-09 as-built amendment；详见 §0.2 |
| 技术验证输入 | 继承 v0.8 基线、2026-11-27 多根嵌套 JSON TV，以及 2026-12-01 Agent 关系探索 A/B TV；边界见 §0.2 与 §22.7 |

> 本版保留 v0.11 §22 与之前冻结正文作为基线；新增 §23 记录 CC-M4-08 的原始上传来源契约。历史版本保持不变。v0.12 的实施授权仅限冻结 CC-M4-08，不构成其他 CC 授权。

> v0.8（TDD-M3-005）及 CC-M3-05 是已冻结、已关闭的单根历史基线。v0.9 Draft 保留评审过程；v0.10（TDD-M3-006）冻结经评审修订的多根契约。该冻结不代表实施测试已通过。CC-M3-06 v0.2 曾获实施授权且已关闭；其实施和验收事实以原 IHR/ATR/FR 为准，不重跑已接受的同路线 TV，保留 v0.8 与 CC-M3-05 历史记录。
---

## 0 文档说明

### 0.1 文档定位

本 TDD 定义 M3 的技术架构、工具契约、数据收集与交接完整性、Office 文件生命周期、消息可见性、安全、验证和后续实施边界。LLM 负责自然语言查询意图理解、模型 / 字段选择、关联范围确定及输出计划；本地 Collector 仅执行已确定且经当前用户权限校验的通用查询计划，完成确定性分页、批量收集和完整性检查，不实现业务规划器或模型专用规则。M3 保留 M2 Route B：LLM + Hosted Code Interpreter 负责 Excel 内容生成、复杂聚合和语义计算或修改；Odoo / Office Engine 确定性地负责权限、数据收集 / handoff、客观数据与文件 / 版本完整性、Candidate 及用户确认门禁。服务端不得取代模型生成工作簿内容，也不得实现本地报表或复杂计算引擎。

本 TDD 不替代或改写既有 SRS。负责人于 2026-11-13 明确裁定 M3 是现有 Office Engine 的优化，M3 专属 SRS 不适用；该适用性决定记录于 `docs/implementation/AUTHORIZATION_RECORDS.md` 的 `DECISION-M3-SRS-NA-001`。M2 SRS 继续约束原有业务语义；本 TDD 定义本次优化的技术契约。

### 0.2 上游基线与证据

| 输入 | 当前状态 | 本稿采用方式 / 边界 |
|---|---|---|
| `docs/requirement/SRS_office_engine_m2_ai_mapping_v1.1.0.md` | Frozen v1.1.0；仅覆盖 M2 | Candidate、用户决策、数据刷新、预览新鲜度等既有语义继续适用；不能充当 M3 全量导出需求基线 |
| `docs/design/TDD_office_engine_m2_v2.1.0_LLM_Native.md` | Frozen | 保留唯一 `office` 生命周期入口、Retriever 分离、当前用户权限、Candidate/Accept/Reject/Finalize 与现有版本门 |
| `docs/design/TDD_office_engine_m2_v2.1.1_CC07_ToolBoundary_Amendment.md` | 已批准的工具边界修订 | 保留 `odoo_record_retriever` 与 `office` 两个现有公开工具；不得新增第三个公开工具 |
| `docs/design/TDD_office_engine_m2_v2.1.2_CC09_Fileless_Create_AsBuilt_Amendment.md` | Frozen as-built amendment | 原有无源 `office(action="create")` 直达 V1 的窄例外保持原状；M3 数据导出不继承该直达 V1 例外 |
| Registry Discovery TV | Draft 报告；3 个隔离用例通过；无真实 Provider 回合 | 下游继承、单工具 Schema / dispatch、`discover/describe/search` 扩展点可行；没有证明模型会自主选对操作。元数据可见范围已由负责人本轮明确：discover/describe 返回 Registry Schema，不按业务 ACL、Record Rules 或字段组过滤；实施证据仍待取得 |
| Silent Retrieval TV | **NOT VERIFIED（完整目标）** | GPT-5 Office 非流式的 Mock 工具回合验证了 SSE / Discuss 隐藏和审计保留；Odoo Bus 显式订阅路径未验证；流式工具调用续接未通过 |
| Retriever 查询能力只读检查 | 源码及现有测试审查；未运行本次测试 | 已有 1–500 单页 limit、offset、可选分页；默认不返回分页信息；空 order 不保证 ID 稳定排序；domain Schema 未表达 `in` 列表；错误只有通用 status/error |
| M3 专属 SRS / DDD | M3 SRS 经负责人裁定 N/A；未发现 M3 DDD | M2 SRS 继续约束既有业务语义；M3 为现有 Office Engine 的优化，M3 专属 SRS 不适用；本次设计未引入新业务领域聚合。授权与适用性记录见 `DECISION-M3-SRS-NA-001` |

M2 Route B 的实际文件能力核查：

| 路径 / 证据 | 当前能力 | 对 M3 的影响 |
|---|---|---|
| `odoo-llm/llm_openai/services/responses_adapter.py` 的 `ResponsesAdapter.execute()` | 保留原 XLSX `input_file`、Hosted Code Interpreter 与 XLSX 输出；新增可选 `input_files` supplemental-file 输入，经 Files API 上传并以 `container.file_ids` 挂载；不传该参数时保留既有 M2 请求形状；响应仍下载真实 XLSX 字节并执行 bounded ZIP/OOXML、SHA 与结果分类 | M2 既有新建/编辑行为不变；M3 可通过同一 Adapter 交付独立 JSON 数据文件 |
| M2 通用 `office_engine_m2/services/edit_orchestrator.py` Retriever 上下文 | M2 现有小型编辑上下文仍可使用 JSON 文本嵌入 Responses `input_text`；此路径不用于 M3 完整数据集交付 | M2 兼容路径保持不变；M3 完整数据以文件挂载至 Hosted CI |
| `odoo/sql_db.py:254-296` | Odoo cursor 默认设置 PostgreSQL `REPEATABLE READ` 隔离级别 | 全部分页和关系 ORM 读取应由同一个 Odoo cursor / transaction 执行，以该事务读视图定义源集一致性；部署环境和实际调用边界仍须验证 |
| `TV_LLM_Native_Excel_Production.md` / M2 Route B TV | 简单 XLSX 的 Hosted Code Interpreter 输入→真实 XLSX 输出有实证；小型 Retriever 数据随 instruction 生成文件有有限实证 | 只证明小样本 / 简单工作簿；不证明 148 条、多页、任意交接载体或复杂工作簿完整性 |
| 交接载体结论 | **JSON 文件挂载已由 2026-11-25 A/B TV 证明可行** | `dataset.json` 经 Files API 上传并通过 Responses `container.file_ids` 挂载后，Hosted CI 可直接读取 228 行数据；`input_text` 路径在同一测试下生成 0 行。M3 完整数据统一采用 JSON 文件；TV 证据及边界见验证报告。该 TV 不替代产品 Collector、Candidate、用户确认及 HVR 验收。OPEN-01a（Domain Schema）三层兼容性属于已关闭 CC-M3-01 的验收证据 |

当前实现的主要扩展点（以下是基线定位，不代表 M3 已实施）：

| 能力 | 当前代码 / 测试位置 | M3 设计用途 |
|---|---|---|
| Retriever Tool Schema | `office_engine/office_engine_m2/models/llm_thread.py:835`；`odoo-llm/llm_tool/models/llm_tool.py:171` | 下游继承方法签名并扩展同一 Tool Schema；由真实 `.execute()` 校验测试覆盖 |
| Retriever ORM 查询与权限 | `odoo-llm/llm_tool/models/llm_tool_record_retriever.py:19` | `super()` 兼容旧 search；新版 search 与批量关系查询继续使用当前 ORM 权限上下文 |
| Tool 消息分发 | `odoo-llm/llm_tool/models/mail_message.py:226` | 复用现有 Tool 名称和执行链，不注册新工具 |
| Office Tool / Retriever 集成 | `office_engine/office_engine_m2/models/llm_thread.py:17`（Tool 名称集合）、`:663`（分发）；`office_engine/office_engine_m2/models/office_mapping_tools.py` | 扩展同一 Office 入口的 `export_records` action，并复用当前 Thread 已绑定 Retriever |
| Candidate / Version | `office_engine/office_engine_m2/services/workbook_version_service.py`；`office_engine/office_engine_m2/models/office_workbook_version.py` | 只在既有 Version / Candidate 门禁上绑定紧凑 receipt，不新增状态机 |
| Silent Retrieval 消息时序 | `odoo-llm/llm_thread/models/mail_message.py:258`；`odoo/addons/mail/models/mail_thread.py:2272` | `body_json` 当前在 `super().message_post()` 后写入，而通知可在返回前发出；下游分类必须提前 |
| M2 关联回归 | `office_engine/office_engine_m2/tests/test_office_retriever_integration.py`；`office_engine/office_engine_m2/tests/test_edit_orchestration.py` | 作为既有行为和 M2 生命周期回归入口；本轮未运行这些测试 |

### 0.3 本文回答与不回答的内容

| 本 TDD 回答 | 不在本稿内作出 |
|---|---|
| 下游扩展点、Schema、分页 / 关联 / 错误契约、全量数据交接、文件完整性与消息可见性方案 | 具体用户角色的业务授权；按 M2 既有 SRS / ACL 执行 |
| M2 Candidate、Current、Accept、Reject、Finalize 的 M3 接入方式 | 自然语言字段选择一定正确，或文件内容满足所有业务语义 |
| 只读 ORM 业务记录权限、限制、错误分类、资源上限策略 | 生产环境配置、真实 Provider 使用授权、具体上线 / 回滚执行命令 |
| 自动化测试与真实 Agent UI HVR 设计 | 本次执行 Provider、HVR、真实数据库读写、安装升级或发布 |

### 0.4 内容分类

| 类别 | 本稿用法 |
|---|---|
| ① 工程强制标准 | 不绕过 ACL / Record Rules / 字段权限；工具成功不等于文件完整；不完整文件不得标为完整结果；Candidate 未 Accept 不得推进 Current；静默不得删除审计或工具上下文 |
| ② 待基线化变量 | 当前部署 Python / PostgreSQL 精确版本、M3 总记录 / 关系行 / 字节预算、discover / describe 的分页上限、Odoo UI 验收环境和真实 Provider 配置 |
| ③ 项目决策 | 采用同步有界收集、只增加一个 `office` action、由 M2 Route B / Hosted CI 生成文件、以既有 `office.workbook.version` 存储紧凑完整性凭据；具体 TD 见附录 B |

所有待测假设、未选定上限和未验证路径均用 **OPEN / NOT VERIFIED** 标示。负责人已确定的元数据权限设计不再作为 OPEN 决策；相关实施测试仍按 NOT RUN 记录，不能写成通过。

### 0.5 冻结与变更规则

所有历史版本（包括 v0.7、v0.8、v0.10）均保留；v0.10 是本版的直接冻结基线，§22 为 v0.11 版本化增补。CC-M3-01/02/03 已按各自授权关闭；CC-M3-04 维持其 Final Report 所记录的状态，不能因本次版本修订自动变更。CC-M3-05 与 CC-M3-06 均已关闭。任何改变 M2 已冻结业务语义或用户确认机制的提案，仍须退回对应上游审批。

### 0.6 编号规则

本 TDD 使用 `M3-REQ-*` 标识负责人提供的优化需求输入；因 M3 SRS 经批准判定 N/A，这些标识不是 SRS 编号。使用 `T-*` 标识实现门禁，`API-*` 标识工具 / 内部报文，`ERR-*` 标识错误，`TEST-*` 标识拟议验证，`TD-*` 标识项目设计决策。冻结后编号永久保留，不回收或重排。

### 0.7 规范措辞

“必须 / 不得”表示本 TDD 的实现硬门；“应”表示原则要求；“OPEN”表示证据或适用阶段门禁仍未关闭。已由负责人决定的设计事项不因实施证据尚未取得而继续标为设计 OPEN。FROZEN WITH OPEN ITEMS 不等于测试通过；实施范围仍由各 CC 单独授权。

### 0.8 单一事实来源（SSOT）

| 事实 | 唯一定义章节 |
|---|---|
| Registry / Retriever JSON 与 Schema | §5 |
| 数据发现、收集、Route B 内容生成、完整性核验及 Candidate 流程 | §6 |
| 版本和导出技术状态 | §9 |
| 并发和数据变化边界 | §10 |
| 错误码 | §11 |
| ACL / Bus / 静默边界 | §12 |
| Candidate 数据完整性凭据 | §3、§5.2、§6、§15 |
| 实施门禁 | §18 |

---

## 1 技术上下文与基线

### 1.1 技术栈

| 层次 | 选型 | 版本 / 状态 | 说明 |
|---|---|---|---|
| Odoo / ORM | Odoo | 18.0（项目基线） | Registry 模型 / 字段定义及 ORM `search_read/search_count`；元数据不走业务记录读取 |
| 语言 | Python | 实施记录中的 Odoo 18 环境为 Python 3.11.9；当前运行实例未核验 | CC-05 记录不能替代 M3 部署环境核对 |
| 数据库 | PostgreSQL | 当前具体版本未核验 | 业务数据只经 ORM；不定义自建 SQL 查询 |
| 文件内容生成 | M2 Route B：Responses API + Hosted Code Interpreter | 已有真实小型 XLSX 输入 / 输出证据；多页大数据交接未验证 | LLM + Hosted Code Interpreter 生成或修改工作簿；本地不写入或修补 Excel 内容 |
| 文件核验 | 现有 Adapter ZIP/OOXML 检查、Candidate Validator / `office_verify` | 已实现；适用特性与规模受各自验证证据限制 | 只核验安全、字节、结构及任务声明的可判定完整性；不承担内容生成 |
| Agent / 消息 | 现有 `odoo-llm` + M2 `office` | 保持兼容 | M3 只在下游 addon 继承 / 扩展 |
| 队列 / 缓存 | 首版不引入 | 同步有界操作 | 超限时失败或请求用户重新确定范围；不静默截断，不新增 Partial Candidate 机制 |

### 1.2 模块依赖与扩展关系

拟新增 `office_engine_m3` Odoo addon，依赖 `office_engine_m2` 及其既有依赖；只扩展下游 `llm.tool`、既有 `office` action、`mail.message` 与 `office.workbook.version`，并复用 M2 Responses Adapter / Hosted Code Interpreter 内容生成能力。不注册公开 Registry / Batch Query Tool，不新增报表生成器或第二套 Candidate / Current / Version 服务。

M3 在同一 Route B Responses 请求中保留原始 XLSX `input_file`，并将 Collector 生成的规范 JSON 文件作为 supplemental file 上传；Adapter 将上传后取得的 file ID 放入 Hosted Code Interpreter `container.file_ids`。用户指令、文件引用及摘要等最小控制信息仍经 `input_text` 发送；完整业务 dataset 不得嵌入 `input_text`。M2 不传 supplemental file 时请求字段及行为保持兼容。适配器调用、上传、挂载、CI 读取、清理及文件 SHA 均需自动化和真实 Provider 组件集成证据。

### 1.3 非功能约束

| 项 | M3 TDD 设计 |
|---|---|
| 单页读取 | 复用 Retriever `limit` 1–500；自动 collector 每页最多 500 条 |
| 总量 / 字节 / 关系行 / 墙钟时间 | **OPEN-02**：实施前最小 Spike 证明至少存在可行的有界执行区间及测量方法；实施期基准测试再确定具体服务端限额，并覆盖限额内、临界与超限行为。未有具体限额前不得宣称支持无限或超限完整导出 |
| 全量完整性 | M3-REQ-03：服务端收齐所有页面 / 关系数据，并核对交接载体与任务适配的最终文件覆盖前不得声明完整 |
| 交接与 Provider | 仅将本任务最少授权数据序列化为 JSON 文件，经现有 Adapter 上传并用 `container.file_ids` 交给 Hosted Code Interpreter；完整数据不放在 `input_text` 或 Agent 历史上下文 |
| UX 等待时间 | 在经验证的输入字节 / 条数 / token / wall-clock 预算内执行；超限失败或请求用户收窄范围，不截断并伪装完整 |
| 数据完整性 / 新鲜度 | 完整性由单次收集 receipt、交接 digest 和任务对应的输出校验说明；新鲜度记录采集时间与权限范围，不默认 Accept 前重查全部记录，见 §10 |

---

## 2 模块目录结构

```text
office_engine_m3/
├── __manifest__.py                 # 依赖 office_engine_m2；无新公开工具注册
├── models/
│   ├── llm_tool.py                 # 同一 odoo_record_retriever 操作扩展
│   ├── office_action.py            # 既有 office Tool 新增 export_records action
│   ├── mail_message.py             # 静默分类、历史过滤、失败消息恢复可见
│   └── office_workbook_version.py  # Candidate 完整性凭据的受控不可变字段
├── services/
│   ├── registry_metadata.py        # 内部 Registry discover / describe
│   ├── dataset_collector.py        # 执行已确定的通用计划：分页、关系批量收集与完整性校验；不做业务规划
│   ├── data_handoff.py             # 格式无关数据集契约、manifest / digest、传递核对
│   ├── route_b_dispatch.py         # 复用 Responses / Hosted Code Interpreter 内容生成链
│   ├── export_verification.py      # 仅做客观数据、文件、版本 / SHA 完整性核验，不实现报表或计算引擎
│   └── retriever_visibility.py     # SSE / Bus / Discuss 可见性判定
├── security/                       # 仅在版本凭据字段需要时最小 ACL 扩展
└── tests/                          # TransactionCase、消息链路、集成与 HVR 支撑
```

目录是建议结构，不要求为每个函数保留单独服务层。上述服务不是新的公开 Tool；`dataset_collector` / `data_handoff` 只负责读取、确定性序列化 / 传递校验，不写 Excel 内容、不缓存 Odoo 数据、不允许任意模型代码执行。`route_b_dispatch` 是 Route B 的最小交接扩展，不是独立报表引擎；必须优先复用 M2 Adapter 并先验证下游扩展点。

---

## 3 ORM 模型与持久化设计

### 3.1 模型映射

| 对象 | 现有 / 提议 ORM 模型 | M3 用途 |
|---|---|---|
| Agent 工具记录 | `llm.tool` | 继续复用既有唯一 `odoo_record_retriever` 和 `office`；不创建 Registry / Batch 工具记录 |
| Discuss 消息 | `mail.message` | 增加静默成功 Retriever 消息标记；原始消息和 `body_json` 不删除 |
| Candidate / Version | `office.workbook.version` | 在现有版本 lineage 上记录紧凑的 data-integrity receipt；Candidate/Current 状态机不另建 |
| 导出数据集 / handoff | 不新增持久化模型 | 所有页及交接载体仅在一次有界 `office` 调用中处理；仅把摘要 receipt 绑定 Candidate，不保留完整源数据副本 |

### 3.2 字段契约

| 模型.字段 | 类型 | 用途 | 约束 |
|---|---|---|---|
| `mail.message.llm_silent_retrieval` | Boolean, default false | 标记成功 Retriever 消息，只用于 Discuss / Bus / SSE 用户可见性 | 创建消息时分类；错误时必须清除标记并发布可见错误；不参与 LLM 上下文过滤 |
| `office.workbook.version.data_integrity_receipt_json` | Text, readonly, copy=False, nullable | Candidate 关联的源集 / handoff / 输出覆盖与新鲜度摘要 | 只能由既有版本服务受控写入；不含完整业务记录值；字段格式在 §5.2 固定 |

不新增数据集缓存表、Snapshot、CDC、业务模型字段或与具体订单 / 产品模型绑定的字段。为两字段提供兼容默认值；老版本记录默认 false / null，不回填虚构凭据。

### 3.3 方法契约

| 方法 / 边界 | 行为 | 事务 / 权限 |
|---|---|---|
| 继承 `llm.tool.odoo_record_retriever_execute()` | 按 `operation` 分发；无 operation 的既有 `search` 调 `super()` 并保留旧成功返回形状 | 当前 `env`，ORM 权限；不使用 `sudo()` |
| 内部 `_collect_export_dataset()` / `_build_handoff()` | 通过当前 Thread 已绑定 Retriever 的 `.execute()` 自动取页、分组关联，生成源 handoff manifest 与 canonical `dataset.json`，并逐字节校验传递输入 | 无独立 ACL 绕过；限额由可信服务端配置；M3 物理交付采用 `hosted_ci_dataset_json_file_v1` |
| 既有 `office` 增加 `action="export_records"` | 解析新建或当前工作簿来源、执行完整采集 / handoff、调用 M2 Route B 生成实际 XLSX，再按任务验证契约登记 Candidate | 复用 M2 Session、Adapter、Candidate / Accept / Reject / Finalize；不本地生成 Excel |
| `mail.message.message_post/create/write` 可见性扩展 | 根据 `llm_role`、工具名、tool call id 和结果状态分类，不依据消息文字猜测 | 静默判定须发生在首次通知之前；错误需重新发布可见消息 |

---

## 4 数据约束与索引

M3 不新增 Odoo 业务记录，不新增唯一业务键或查询索引。`data_integrity_receipt_json` 随既有 version 记录存储，候选版本本身的 `version_uuid`、版本号、幂等键、request digest 和绑定约束继续由 M2 管理。

页内和页间记录唯一性由服务端使用 `(model, id)` 集合核验；One2many 明细用 `(relation_model, child_id)` 识别，关系完整性另以 `(parent_model, parent_id, child_model, child_id)` 对验证。重复 ID 不得静默去重后继续报完整：检测到重复即触发一致性错误；Dedup 只作为输出集合保护，重复事实必须导致失败 / 重取。

---

## 5 JSON / 报文 Schema

### 5.1 对外接口

不新增公开 Tool。对外仍为两个现有入口：`odoo_record_retriever` 与 `office`。M3 给 Retriever 加 operation 参数，给同一 `office` Tool 加一个 `export_records` action。

#### API-RET-001：`odoo_record_retriever`

方法签名的兼容语义：`operation` 默认 `null`。`operation` 未提供时表示既有调用，模型参数仍必需，执行原始 `search` 并保持原成功返回形状；显式 `operation="search"` 使用 M3 分页契约。Registry 操作允许省略 `model`。

| 参数 | 类型 / 约束 | 默认 / 说明 |
|---|---|---|
| `operation` | `null \| "search" \| "discover" \| "describe"` | `null` 代表旧 `search` 调用 |
| `model` | nullable string | `search` / `describe` 必须提供；`discover` 可省略 |
| `query` | nullable string, max 256 | `discover` 按技术名 / `_description` 子串匹配；不发起业务记录查询 |
| `domain` | Odoo Domain | `search` 使用；`in` / `not in` 的 value 可为 JSON 标量数组；支持 Odoo 标准叶子和前缀逻辑 token，具体 schema 见 §5.2 |
| `fields` | string array | `search` 指定业务字段；`describe` 可选指定要描述的字段子集 |
| `limit` | integer 1–500 | `search` 单页上限；`discover/describe` 的返回页上限按 §5.2 |
| `offset` | integer ≥ 0 | `search` 分页起点；`discover/describe` 元数据分页起点 |
| `order` | string ≤ 512 | 空值按 `id asc`；非空值经 ORM 校验并追加 ID tie-breaker |
| `include_pagination` | boolean | 旧调用默认 false；显式 `search` 默认为 true；internal collector 总是 true |

`discover` / `describe` 读取运行时 Odoo Registry 定义，向现有 Retriever 工具调用者提供模型与字段 Schema；这两种操作不检查当前用户的业务模型 ACL、Record Rules 或字段组，不读取业务记录，也不授予业务记录访问权。实现不得使用 `sudo()`。`search` 只读业务记录，并严格使用调用者当前 ORM 环境与权限。所有参数是不可信 Agent 输入。`operation` 缺失兼容只保证原有 `search` 请求；新增参数不得改变旧输入的业务数据授权语义。

#### API-OFFICE-EXPORT-001：既有 office Tool 的 export_records action

| 参数 | 契约 |
|---|---|
| action | 使用既有 office action，不新增 Tool |
| workbook_source | new 或 current；current 仍解析当前 Thread 的 Accepted Current 和 SHA |
| source_query | model、domain、fields、order；服务端完整分页 |
| collections | 有序关系边数组，含 key、可选 parent_key、relation_field、relation_model、inverse_field、fields、order |
| tables | source 是 root 或关系边 key；parent.<field> 只引用该边直接 parent 的已选字段；null source_field 只用于 semantic_transform 计算列 |
| verification_profile | 沿用 record_projection、grouped_aggregate、semantic_transform，不是本地业务计算指令 |

parent_key 缺省为 root；后续边只能引用此前声明的 root 或 edge key。关系计划有限并按拓扑顺序提交。Collector 从 Registry 校验父模型、字段类型、comodel、inverse 和字段。One2many inverse 必须匹配 Registry inverse_name；Many2one / Many2many 的 inverse_field 必须为空。x2many 关系字段仅通过单独 edge 表达。旧的一层调用省略 parent_key 时继续按 root 关系执行。

Agent 决定业务查询、关系范围和输出规划；Collector 仅校验并执行计划，不作业务推断，不增加业务门禁。

### 5.2 Schema 与成功响应

#### Domain JSON Schema 语义

```json
{
  "type": "array",
  "description": "Odoo 标准 domain：叶子条件、隐式 AND，以及 |、&、! 前缀逻辑 token",
  "items": {
    "oneOf": [
      {"type": "string", "enum": ["|", "&", "!"]},
      {
        "type": "array",
        "minItems": 3,
        "maxItems": 3,
        "prefixItems": [
          {"type": "string"},
          {"type": "string"},
          {
            "oneOf": [
              {"type": ["string", "integer", "number", "boolean", "null"]},
              {"type": "array", "items": {"type": ["string", "integer", "number", "boolean", "null"]}, "maxItems": 1000}
            ]
          }
        ]
      }
    ]
  }
}
```

`in` / `not in` 必须使用数组值；其他 operator 的实际合法性由 Odoo ORM 最终校验。M3 不自创 domain 语言、不执行 SQL。Domain 中列表最大长度暂定 1000；须在实施计划按 Provider 工具 Schema / Odoo 环境确认。

该 Schema 当前只是 TDD 候选契约。必须分别验证：Odoo 生成的工具 Schema 能被当前 Provider 接受；实际 `llm.tool.execute()` 能校验 / 分发嵌套数组；Retriever 传入 Odoo ORM 后按 Domain 语义返回授权结果。未完成三个边界的集成验证前，不把 `in` list 能力标为端到端 VERIFIED。

#### Registry `discover` 响应

```json
{
  "status": "success",
  "operation": "discover",
  "query": "outbound",
  "models": [
    {"model": "world.depot.outbound.order", "description": "Outbound Order", "rec_name": "billno"}
  ],
  "count": 1,
  "offset": 0,
  "limit": 100,
  "returned_count": 1,
  "has_more": false,
  "next_offset": null
}
```

匹配范围严格为当前数据库运行 Registry 中的 `_name` 与 `_description`；排序按技术模型名稳定排序。所有现有 Retriever 工具调用者均可通过 `discover` 发现符合条件的模型；不按当前用户的业务模型 ACL、Record Rules 或字段组过滤。只读 Registry Schema，不查询模型业务记录，不使用 `sudo()`。发现结果分页以避免大型 Registry 响应无界。

#### Registry `describe` 响应

```json
{
  "status": "success",
  "operation": "describe",
  "model": "world.depot.outbound.order",
  "description": "Outbound Order",
  "rec_name": "billno",
  "fields": [
    {"name": "project", "label": "Project", "type": "many2one", "relation": "project.project"},
    {"name": "outbound_order_product_ids", "label": "Products", "type": "one2many", "relation": "world.depot.outbound.order.product", "inverse_field": "outbound_order_id"},
    {"name": "state", "label": "Status", "type": "selection", "selection": [{"value": "draft", "label": "Draft"}]}
  ],
  "count": 3,
  "offset": 0,
  "limit": 200,
  "returned_count": 3,
  "has_more": false,
  "next_offset": null
}
```

字段条目来自运行时 Registry 的字段定义，覆盖模型声明的全部字段，不按调用者的模型 ACL、Record Rules 或字段组做过滤。返回技术名、标签、类型、关联模型、One2many 反向字段及 Selection 定义；Selection 的 key 与 label 分开返回。静态 Selection 返回声明的选项；动态 Selection 只描述其动态定义，不为生成选项而调用可能读取业务记录的函数。Many2many 返回 comodel 与可得的 relation metadata，不伪造反向字段。默认 `describe` 分页 200 个字段，最大单页 500；用户可请求字段子集。直接读取 Registry 定义，不调用 `sudo()`；不得通过业务记录查询生成 Schema。

#### 新版 `search` 分页响应

完整响应示例（共 3 条、每页 2 条；数组长度与 `returned_count` 一致）：

```json
{"status":"success","operation":"search","records":[{"id":1,"billno":"OUT-001"},{"id":2,"billno":"OUT-002"}],"count":3,"offset":0,"limit":2,"returned_count":2,"has_more":true,"next_offset":2}
```

末页：

```json
{"status":"success","operation":"search","records":[{"id":3,"billno":"OUT-003"}],"count":3,"offset":2,"limit":2,"returned_count":1,"has_more":false,"next_offset":null}
```

148 条 / page size 100 的验收按同一契约收到 `100 + 48` 条；示例不用省略号伪装成合法 JSON。

`count` 始终是该用户、该公司上下文、该 domain 下 ORM 可见的匹配记录数；不是全库数。`returned_count = len(records)`。`next_offset = offset + returned_count` 仅在 `has_more=true` 时提供，否则为 null。空排序解析为 `id asc`；显式排序末尾追加 `id`（若排序中已经包含 ID 则不重复）。旧 operation 缺失时，成功响应仍保持旧 list 或 `{records,count,offset,limit,has_more}` 结构，不添加 M3 键。

#### API-HANDOFF-001：单一根记录中心嵌套 JSON

**唯一写入者是 Dataset Collector。** Collector 在当前用户 ORM 环境中执行经 Agent 明确声明的 root 与关系边计划，分页、读取、核对身份和 parent-child pairs，之后只组装一次 canonical payload。Data Handoff 不查询 ORM、不解释关系计划、不变换或复制数据；它只核对 Collector 返回的 payload 字节数和 SHA，并把完全相同的字节包装为唯一 `ProviderDataFile(filename="dataset.json")`。Responses Adapter 继续通过既有 Files API 上传并将 file ID 放入 `container.file_ids`。`input_text` 只含任务指令、文件路径和必要摘要，不含完整业务记录。

关系计划沿用 `office` `export_records.collections[]`，不新增 Tool 或 action。每条 edge 的输入为：

| 字段 | 契约 |
|---|---|
| `key` | 必填、在本计划唯一的关系边标识 |
| `parent_key` | 可选；缺失、`null` 或空字符串按 `root` 处理。其他值必须引用已声明的 root 或先前 edge；布尔值等非字符串无效 |
| `relation_field` | 直接父模型上的 Many2one / One2many / Many2many 字段 |
| `relation_model` | 必须等于 Registry 中该 relation field 的 comodel |
| `inverse_field` | 仅 One2many 有效且必须等于 Registry 的 inverse；其他关系必须为空 |
| `fields`、`order` | 该 edge child 节点需读取的字段与 ORM 排序；后续 edge 所需关系字段由 Collector 内部加到查询字段，不因此新增输出字段 |

边按拓扑顺序声明，子边只可引用更早的父节点。计划是有限且显式的；Collector 不自行发现、扩展或推断关系。旧的一层调用省略 `parent_key` 时仍作为 root 子边执行。字段、关系、comodel 和 inverse 在任何业务读取前由运行时 Registry 校验；实际 root 与关系数据读取始终遵守当前用户 ORM ACL / Record Rules，不使用 `sudo()`。

`office.export.dataset.v2` 的 canonical JSON 结构如下。省略的字段值仅用于展示形状：

```json
{
  "schema_version": "office.export.dataset.v2",
  "root": {
    "model": "x.parent",
    "fields": ["name"],
    "record_count": 1,
    "records": [{
      "id": 10,
      "fields": {"name": "Parent"},
      "relations": {"children": [{
        "id": 20,
        "fields": {"name": "Child"},
        "relations": {"owner": {"id": 30, "fields": {"name": "Owner"}, "relations": {}}}
      }]}
    }]
  },
  "relations": [
    {"key": "children", "parent_key": "root", "relation_field": "child_ids", "relation_type": "one2many", "relation_model": "x.child", "inverse_field": "parent_id", "fields": ["name"], "record_count": 1, "pair_count": 1},
    {"key": "owner", "parent_key": "children", "relation_field": "user_id", "relation_type": "many2one", "relation_model": "res.users", "inverse_field": null, "fields": ["name"], "record_count": 1, "pair_count": 1}
  ],
  "tables": [],
  "verification_profile": "record_projection"
}
```

根节点与关系节点均为 `{id, fields, relations}`；身份 `id` 不重复放入 `fields`。Many2one 为单节点或 `null`；One2many / Many2many 为数组，空 x2many 为 `[]`。JSON 顶层 `relations` 是按计划顺序排列的 edge metadata 数组，不包含扁平 `records` 或 `pairs`。子节点只在其实际父节点的 `relations[key]` 下出现；一个 Many2many child 与多个 parent 相关时，各实际关系边都保留，不以全局 child ID 去重关系。序列化使用 UTF-8、稳定键序和紧凑分隔符；Collector 返回的 `payload` 就是文件内容本身。

**现有 receipt 契约：**沿用 `office.workbook.version.data_integrity_receipt_json`，schema version 为 `office.data-handoff-receipt.v4`，不新增模型、状态或业务判断。`source` 保存规范计划 SHA、root 可见 count / identity SHA、关系 pair count / relations SHA、权限范围摘要；每个 `source.relations[key]` 保存 `parent_key`、relation field/type/model、edge unique child `record_count`、unique `pair_count`、`identity_sha256`、`pair_sha256`。`handoff` 保存既有 workbook input SHA、payload bytes / SHA、文件名 `dataset.json`、Provider 文件 bytes / SHA、`payload_file_bytes_identical=true`、Provider input / instruction SHA 与字节数，以及汇总 `record_count = root_count + Σ(edge record_count)`。`workbook` 保存已有 verification profile、Candidate 输出 SHA、既有三态任务验证结果和验证范围；`collection_window`、`freshness` 沿用 v4 字段，不扩展其语义。

这些完整性字段只证明：在当前用户权限和 Agent 已声明计划范围内，实际读取并交付的 root identities、各 edge identities / pairs、payload / 文件字节及 Candidate 文件 SHA 与其回执相符。它们**不**证明用户业务范围选得正确、字段含义理解正确、聚合或语义计算正确，也不证明 Accept 时源数据仍是最新。输出验证器只使用这些客观来源事实和当前工作簿核对契约，不重新规划业务、不计算业务结果、不把文件完整性升格为业务正确性门禁。文件挂载、计数或摘要不符时沿用既有失败处理，不回退到 `input_text`，也不截断。

### 5.3 错误响应契约

Tool 失败必须保留既有 `tool_execution.status="error"`，并增加稳定 `error_code`；不得以成功的空 `records` 表示失败。

```json
{
  "type": "tool_execution",
  "tool_name": "odoo_record_retriever",
  "status": "error",
  "error_code": "INVALID_QUERY",
  "error": "The requested domain is invalid.",
  "diagnostic_id": "<opaque correlation id>"
}
```

成功空结果是 `status="completed"` 加 `records=[]`、`count=0`；Record Rule 隐藏的记录不报错、不推断全库为空。内部 stack / ORM 细节进入受控日志，不回传给用户或 LLM。

---

## 6 领域行为与数据导出流程

### 6.1 组件职责与调用链

| 阶段 | 职责边界 |
|---|---|
| Agent | 理解用户任务并决定 root、查询条件、字段、显式关系边、输出和计算 |
| Dataset Collector | 在当前用户 ORM 权限下分页、校验关系、批量读取并唯一组装 nested JSON；生成客观 counts / digests |
| Data Handoff | 核验 Collector payload SHA / bytes，并以相同原始字节提交唯一 dataset.json |
| Route B / Hosted CI | 复用既有文件 Adapter；Hosted CI 完成业务计算、分析和 Excel 生产 |
| 输出验证器 | 只检查客观身份、选定字段覆盖、行数、文件、SHA 和版本事实 |
| Candidate 生命周期 | 继续复用 M2 Candidate、用户 Accept / Reject、Current、Finalize |

Collector 不做业务规划、聚合或语义计算。Data Handoff 不重复遍历、组装、投影或复制业务数据。Candidate 和用户确认契约不变。

### 6.2 自动分页与完整性算法

Collector 先完整收集 root，再按关系计划拓扑顺序处理各 edge。同层 parent IDs 去重后分块查询，不按 parent 逐条发起 ORM 查询。所有查询复用当前用户 env、cursor、transaction、现有稳定排序、完整分页及资源上限。

每个 root / edge 核对 ORM 可见 count、唯一 identities、分页终止和实际关系集合。One2many 核对 inverse 返回 parent ID；Many2one / Many2many 核对关系 ID 与读取的 child identities / edges。缺失、不可读或 count 不符不能被解释成空关系。任一项失败沿用当前失败行为，不创建部分完整 handoff。

Collector 组装节点 {id, fields, relations}；edge metadata 保留 record_count / pair_count，Collector result 计算每 edge identity / pair digest。Data Handoff 只比对 payload 和 dataset.json 原字节的 SHA / 长度。完整性声明只覆盖当前用户权限和查询计划下客观的数据获取与传递，不说明业务查询范围正确、语义计算正确或 Accept 时数据仍最新。

### 6.3 多层关系计划与嵌套组装

每个 collection edge 含 key、可选 parent_key、relation_field、relation_model、inverse_field、fields、order。parent_key 缺省 root；子边只能指向先前声明的 root 或 edge，因此关系图有限且按拓扑顺序执行。Collector 不递归探索未声明的 Registry 关系。

| 关系 | 批量查询 | 数据结构 |
|---|---|---|
| Many2one | 从 parent ORM relation value 获取真实 ID，对同层唯一 IDs 分块读取 | 单 node 或 null |
| One2many | 按 Registry inverse_field in parent_ids 查询并核对返回 inverse | parent 下数组，空为 [] |
| Many2many | 批量读取 union child IDs，再按每个 parent 的 relation IDs 还原 edges | parent 下数组，共享 child 的每条边均保留 |

child 查询同时带上其所选字段及后续 edge 所需 relation fields。关联只按真实 ID，不按名称。每层继续使用稳定排序、当前用户 ACL / Record Rules、分页和 Domain chunk，不产生逐 parent N+1。

### 6.4 Route B 数据交接与 Candidate 生命周期

Collector 校验关系计划、完整分页并按真实 ID 组装 canonical nested JSON。Data Handoff 核验并原样传递 payload 字节为 dataset.json。现有 Adapter 通过 Files API 上传并用 container.file_ids 挂载；Hosted CI 读取 JSON、执行业务计算并生产 XLSX。现有验证器检查客观数据、文件和版本事实；M2 Candidate、Accept / Reject、Current、Finalize 保持原样。

### 6.5 验证 profile、上限和失败关闭

- `record_projection`：用于逐项列出源记录。LLM 决定字段和输出规划；Hosted CI 生成工作簿。本地 verifier 可客观读取输出 identity 与用户要求保持的字段，核对每个 source identity 恰好出现一次、字段值按允许类型规范化后相等；不得使用固定 sheet / cell 坐标，也不得生成或修补内容。无法读取必要 identity / 字段时不标为数据完整。
- `grouped_aggregate`：LLM 规划分组与输出要求，Hosted CI 执行聚合计算并生成文件。本地只核对 source / handoff 完整性、文件字节 / 结构 / SHA、Candidate 版本绑定及可客观读取的交付元数据；不得运行通用聚合重算器。合成集成测试可用预先确定的 fixture expected constants 检查真实 Hosted CI 输出，但这些常量断言只用于测试，不形成运行时计算引擎。生产任务的聚合语义未独立核对时，沿用 M2 的 `PARTIALLY_VERIFIED` / 用户审阅语义；不得声称数学结果已由本地独立证明。
- `semantic_transform`：LLM 规划内容，Hosted CI 执行转换并生成文件。本地只核对数据 / handoff 来源完整、真实文件可读、结构 / 字节 / SHA 及版本绑定；不得实现语义判定器。自然语言语义不伪称已被机器证明，按 M2 既有 `PARTIALLY_VERIFIED` / 用户审阅语义处理。若用户明确要求独立机器证明且当前没有客观验证契约，则先澄清 / 说明能力边界，不得伪称满足。
- Receipt 分开记录 source / handoff completeness、objective workbook integrity、M2 task validation level 和 source freshness。文件可打开不等于源数据完整；源 / handoff 完整也不等于复杂聚合或语义正确。
- 资源预算未配置、输入字节或 Provider / Hosted CI 上限超出、页缺失、count / identity / relation 不一致、交接摘要不符、Provider 失败或文件 / 版本核验失败时，返回 BLOCKED / FAILED / INDETERMINATE，不创建完整 Candidate、不静默截断。可以请用户缩小条件后新建请求；首版没有独立 Partial Candidate / partial Accept 特殊流程。M2 既有 `PARTIALLY_VERIFIED` 是验证等级，不是 M3 部分数据 Candidate。

---

## 7 外部服务 Adapter

M3 保留 M2 Route B 和同一 Responses Adapter / Hosted Code Interpreter 工作簿内容生成路径。Adapter 新增可选 `input_files` 参数，用于上传 supplemental files；上传取得的 file IDs 只加入当前 CI `container.file_ids`。既有 `input_xlsx` 及 `input_text` 语义不变，调用方不传 `input_files` 时沿用旧请求形状。M3 Office Engine 确定性组包 `dataset.json`，在请求前校验 byte count、record count、identity digest 和 payload SHA；完整 Odoo dataset 不经 LLM 对话上下文逐页记忆、粘贴或重新编码。

| Adapter | M3 用途 | Timeout / Retry / Failure |
|---|---|---|
| 现有 Responses Adapter / Hosted Code Interpreter | 接收当前工作簿（可选）、获批数据 handoff、用户要求；M3 handoff 作为 supplemental JSON file 上传并挂载到 `container.file_ids`；由 LLM+CI 生成或修改 XLSX | 保留 M2 模型、timeout、重试、网络、cleanup 与输出文件语义；所有上传文件及 CI container 均按现有清理策略回收；不得未授权调用 |
| Odoo ORM / Registry | 业务记录由当前用户 ORM 读取；Schema 元数据从运行时 Registry 读取 | 无外部网络调用；业务记录权限由 ORM 决定，Registry Schema 不做业务 ACL / Record Rule / 字段组筛选 |
| 本地 Office / Candidate Validator | data handoff completeness、真实输出字节 / SHA、现有文件安全检查及 task profile 的只读核验 | 不生成、改写或修补工作簿；失败不登记完整 Candidate |

不在 Odoo worker 执行 LLM 生成的 Python，不让 Hosted Code Interpreter 接触 Odoo 凭据、ORM、数据库或本地路径。M3 不新增文件生成引擎，也不改变 M2 通用 Route B 的新建 / 修改能力。


### 7.1 CC-M3-04 as-built 兼容说明（2026-11-25，待评审）

CC-M3-04 实际采用现有 Responses Adapter 的可选 `input_files` 输入：Office 以 Files API 上传规范 `dataset.json`，并将返回 file ID 加入本次 Hosted Code Interpreter `container.file_ids`。完整 Collector 数据不进入 `input_text`；Adapter 未收到 supplemental file 的既有调用维持原行为。上传、请求、输出与清理回执和 Candidate handoff 摘要记录于 `../implementation/IHR-CC-M3-04.md`、`../implementation/ATR-CC-M3-04.md`。

HVR-05 暴露了另一项最小兼容需求：用户可要求在父记录行增加由已收集关联明细推导的描述列。现有输出映射把每列都要求为源字段，Agent 因而错误地把用户要求的计算列当作 Odoo 字段或改成独立明细表。实现将既有 `source_field` 允许为 `null`，但仅在 `verification_profile="semantic_transform"` 且列无 `aggregate_operation` 时接受；此 null 表示用户明确请求、由 Hosted Code Interpreter 根据任务指令与 handoff 数据产生的输出列，不是查询字段、不改变 Collector 收集计划或 dataset 结构。禁止 Agent 把虚构的 Odoo 字段名当作有效计划。其语义结果本地不作通用重算，仍按既有 M2 `PARTIALLY_VERIFIED` 与用户审阅语义呈现；HVR 独立 Oracle 作为该次测试的外部验收证据。

这是一项针对既有 `office` 输入 Schema 的向后兼容增量，不增加 Tool、操作、模型、业务映射或本地 Excel 生成器。CC-M3-04 Draft 原验收契约写有“不修改公开 Tool Schema”；该实现与原句存在范围偏离，须在 CC 关闭评审中明确接受或要求后续处理。本 v0.6 只记录事实，不自行追认对冻结契约的豁免。详细差异、测试及已拒绝候选见 `../implementation/FR-CC-M3-04.md`、`../implementation/ATR-CC-M3-04.md`。

---

## 8 执行方式、Worker 与可靠投递

### 8.1 同步 / 异步评估

M3 采用同步、有界工具调用：完整收集、handoff 组包与核验、单次 Route B 请求和 Candidate 结果处理发生在一个 export action 中；全量结果不跨 Agent/Provider 对话轮次传递。无数据副本缓存或队列。该同步路径须按已验证输入规模、字节 / token / wall-clock 预算确认；JSON file transport 不改变资源上限及超限失败规则。

超出已测条数 / 关系行 / payload / token / 时间预算时立即失败或请用户收窄范围。不在失败后自动排队、悄悄截断或创建 Partial Candidate。若实测证明同步不能满足冻结 NFR，先修订 TDD 评估 Odoo 原生队列；本稿不预先引入。

### 8.2 Worker / Cron

不新增 Worker、Cron 或外部队列。M3 数据收集是只读；候选注册、Accept / Reject、Finalize 继续由现有 Office version service 管理。

### 8.3 可靠投递与幂等

Candidate 注册复用现有 version `idempotency_key` 与 `request_digest`；摘要必须覆盖 Thread / Session / user intent、query digest、字段、排序、关系计划、表计划和输入输出 SHA。重复 Tool call 可返回同一 Candidate 事实，不得生成重复 Current。Ambiguous Provider / 工具错误按 M2 status 处理，不盲目宣称已交付。

---

## 9 技术状态

业务流程状态沿用 M2；M3 只增加数据集验证事实，不将其混入 `office.workbook.version.state`。

| 数据与核验事实 | 条件 | Candidate / Current 影响 |
|---|---|---|
| Source collection | 当前用户同一 Odoo transaction read view 下的分页、identity 和关系数量核对完成 | 说明该事务读视图内所有可见匹配身份均已收集；不持久化 source snapshot，也不表示 Accept 时仍最新 |
| Handoff | 数据包 record count / identity digest / bytes / SHA 与 source dataset 一致，实际进入 Route B request | 不依赖 Agent memory；失败则不调用 Provider 或不继续登记 |
| Workbook task validation | 本地核验客观 identity / selected-field coverage、handoff、文件与版本完整性；聚合 / 语义由 LLM + Hosted CI 执行，不在生产运行时本地重算 | 结果是 `VERIFIED`、M2 `PARTIALLY_VERIFIED` 或 `FAILED`；不等价于 source completeness；无法独立验证的复杂计算如实使用 M2 审阅等级 |
| Blocked / Failed / Indeterminate | ACL、预算、handoff、Provider、文件或输出核验失败 | 不登记为完整 Candidate；Current 不变 |

`office.workbook.version.state` 继续使用 M2 的 Draft / Candidate / Accepted / Rejected / Finalized 实际映射，不新增另一套版本状态。技术收集状态记录在 receipt / result 中。

---

## 10 并发、事务与一致性

- Retriever 页和关系查询必须在一个 Office export 请求的同一个 Odoo `env.cr` transaction 中执行。项目当前 `odoo/sql_db.py` 为 cursor 设置 PostgreSQL `REPEATABLE READ`；实现与 HVR 必须确认查询没有跨 cursor / transaction、没有页间 commit，并验证目标环境保留该隔离语义。不锁业务源记录，也不修改 Odoo 业务记录。
- Query scope、count、排序、offset / `next_offset` 和 ordered identities 必须固定；以事务 read view 内匹配集作为本次 source dataset。count、身份及 parent-child relation 校验用于检测分页 / handoff 缺漏，不用“count 相同”替代单事务读视图保证。
- **数据完整性**指事务 read view 中当前用户 domain / 公司上下文的所有可见匹配身份均被收集、交接并按 task profile 验证；**新鲜度**指该 read view 在采集后、尤其 Accept 时是否仍代表最新源数据，二者分别记录。
- M3 不默认在 Accept 前重复查询全部记录。Receipt 记录 source transaction read view、采集开始 / 结束时间、用户 / 公司范围摘要、query digest、可见 count、身份及关系 digest。M2 的 workbook source version / SHA freshness checks 继续适用；这不等于 Odoo 业务源数据在 Accept 时 fresh。
- 用户显式要求“截至 Accept 时最新”或业务策略要求 freshness 时，通过新的用户授权查询刷新并创建新 Candidate；首版不得默默引入完整二次扫描、快照表或缓存。刷新结果仍需 Accept。
- Finalize 只交付已 Accept 的确切 Candidate/Current bytes，并按 M2 验证 SHA；Finalize 不再重新查 Odoo。
- OPEN-03：待验证当前部署与调用链是否保持单个 Odoo `REPEATABLE READ` transaction read view，并由 Implementation Plan / M3 HVR 确认 fresh-at-accept 任务语义；事务读视图不持久化，也不默认在 Accept 前再次查询全部记录。

### 10.2 事务与锁

数据读取、handoff 组包和 Route B Provider IO 期间不持有 Session / Version 行锁；分页 ORM 读取不可按页 commit。Candidate 登记前必须依据 M2 版本服务重新检查当前用户、Thread、Session revision、父版本和幂等键；Concurrent revision mismatch 时不注册旧结果。具体读事务与 Candidate 写事务如何衔接须沿用并验证现有 M2 request / version-service 边界，不能为了缩短事务而把数据分页拆到多个 read view。Accept 使用 M2 既有并发保护。

### 10.3 幂等

同一 Session、用户意图和相同规范化 query / table plan 的重复 export，以既有版本幂等约束判断是否复用 Candidate。数据 receipt / output SHA 不同则视为新鲜度变化，不能用旧 Candidate 覆盖或悄然复用。完整 idempotency key 字段策略沿用 M2，具体 digest canonicalization 在实施前测试冻结。

---

## 11 错误分类与告警

### 11.1 Retriever 错误码

| Error code | 触发 | Agent 处置 | 用户信息边界 |
|---|---|---|---|
| `MODEL_NOT_FOUND` | 当前 Registry 不存在该技术模型 | 可重新 `discover` / 澄清；禁止当作零结果 | 不提供 traceback |
| `FIELD_NOT_FOUND` | 请求的字段在模型定义中不存在 | 可重新 `describe` 并改正字段 | 不泄漏 SQL / 内部路径 |
| `ACCESS_DENIED` | `search` / 关联业务记录读取遭到 ORM 模型 ACL、字段访问、Record Rule 外的显式授权或公司上下文拒绝 | 不得改用 sudo 或报告无记录；必要时说明无权限 | 区别权限拒绝和零结果；不用于 `discover/describe` |
| `INVALID_QUERY` | 参数、domain 结构、operator、order、limit/offset 或字段组合不合法 | 可依据安全 message 修复 query | 脱敏具体敏感值 |
| `QUERY_FAILED` | ORM / Runtime 未归类异常或失败状态不确定 | 停止把它当成功；保留诊断 id | 用户只见可操作概述；内部日志保存受控异常 |
| `DATA_CHANGED_DURING_READ` | 分页期间可见 count / identity / relation 响应不一致 | 失败关闭，可重试或澄清 | 显示数据变化导致本次未能生成完整结果 |
| `DATA_HANDOFF_INCOMPLETE` | source receipt 与传输 payload 的 count / identity / bytes / SHA 不符 | 不调用 Provider 或阻断 Candidate | 显示数据交接完整性验证失败 |
| `INPUT_LIMIT_EXCEEDED` | 超过已批准的行、关系、payload、Provider token/bytes 或时间预算 | 请求用户缩小查询范围后新建请求 | 不生成 Partial Candidate |
| `OUTPUT_INCOMPLETE` | 文件缺失 / 不能读取，或客观可验证的记录身份、字段覆盖、关系、handoff、文件 / 版本完整性不通过 | 禁止按完整结果 Accept / Finalize | 报告实际核验项与失败类别；复杂计算未独立验证时沿用 M2 `PARTIALLY_VERIFIED` / 用户审阅语义，不伪称已证明 |

Registry `describe` 不按字段组隐藏字段；字段在 Registry 中存在即按 Schema 契约描述。`FIELD_NOT_FOUND` 仅用于 Registry 中不存在的字段。`ACCESS_DENIED` 用于 `search` 或关联业务读取实际遭到 ORM 权限拒绝的情形；错误分类不得把 Registry 元数据发现改成权限检查。

### 11.2 零结果与 Record Rule

成功查询零结果使用 success/completed、`records=[]`、`count=0`。ORM Record Rules 过滤行时 `records/count` 仅表示当前用户可见结果；不得用 Registry / 管理员环境补数，不得向 Agent / 用户泄露被过滤记录是否存在。权限不足与模型不存在分别走 `ACCESS_DENIED` / `MODEL_NOT_FOUND`，不得互报。

### 11.3 诊断与告警

每次请求按现有 `tool_call_id` / request id 关联日志；记录 model、operation、offset、limit、count、page result size、handoff profile / bytes / SHA、Response lineage、耗时、error code、diagnostic id 和 output SHA。不得记录完整 domain 值、全部 record payload、密钥或 Provider prompt。重复页、count drift、超限与完整性核验失败进入受控 error log；M3 不额外接入 APM。

---

## 12 安全与权限矩阵

| 动作 | 是否检查当前用户业务权限 | 数据来源 / 边界 | `sudo()` |
|---|---|---|---|
| `discover` 模型 Schema | 不检查业务模型 ACL、Record Rules 或字段组 | 运行时 Registry 的 `_name`、`_description`、`_rec_name`；不读取业务记录 | 禁止 |
| `describe` 字段 Schema | 不检查业务模型 ACL、Record Rules 或字段组 | 运行时 Registry 的全部字段定义、关系与 Selection 定义；不读取业务记录 | 禁止 |
| Retriever `search` | 必须检查并遵守调用者当前 ORM 的 model ACL、Record Rules、字段访问及公司上下文 | 通过 ORM 查询业务记录；Registry 描述不授予访问权 | 禁止 |
| Batch relation collection | 每次 related query 都走同一 Retriever / 当前 env | 关系 model / inverse 必须与 Registry 一致 | 禁止 |
| Office XLSX Candidate / Route B handoff | 仅传送当前用户 ORM 可读且本任务需要的数据；须通过现行外发授权；数据经当前 Route B 请求到 Hosted CI | handoff 不改变数据访问 ACL；候选文件由现有版本和附件服务检查 | 禁止 |
| Candidate / Accept / Reject / Finalize | M2 Thread、user、Session、revision、attachment 和 receipt 绑定保持 | 不适用 | 继续使用 M2 受控服务，不新增用户可直接写 version 的入口 |
| Silent Retrieval | 仅影响面向 Discuss 用户的消息投递与历史结果 | 不隐藏错误、澄清或 Office tool | 不适用 |

Registry Schema 对现有 Retriever 工具调用者可见，不代表业务数据可读。成功 `discover` / `describe` 不授予 `search` 权限；也不需要先检查当前用户的模型 ACL、Record Rules 或字段组。`search` 严格遵守当前用户 ORM 权限。全量 Odoo 数据将进入 Hosted CI，因此调用前必须满足 M2 既有外发授权及数据最小化要求；用户 Accept 不能补做 Provider 外发授权。

---

## 13 UI / 消息契约

### 13.1 Discuss 可见性边界

| 内容 / 事件 | 处理 |
|---|---|
| 成功的纯 Retriever assistant tool-call 消息 | Discuss / SSE 隐藏；保留原始 mail.message 和 LLM tool_calls 上下文 |
| 成功的 Retriever 参数、结果、requested / executing / completed 消息更新 | Discuss / SSE 隐藏；保留 `mail.message.body_json`、tool 状态、参数 / 结果和服务端诊断日志 |
| `tool_called/succeeded/failed` 内部事件 | 作为内部状态 / diagnostics 保留；现有 Store 对这些事件不渲染成聊天气泡 |
| Retriever error / failed tool result | 必须可见；如果初始 requested 消息被隐藏，失败时发出可创建可见消息的 SSE `message_create`，并从历史隐藏标记解除 |
| 最终 assistant 回答、必要澄清、普通错误说明 | 可见 |
| `office` tool、Candidate、Accept、Reject、Finalize、确认请求、用户确认 | 保持 M2 可见行为，不按 Retriever 规则过滤 |
| 混合 tool_calls assistant 消息 | 只要包含一个非 Retriever Tool，整条 assistant 消息可见；不得隐藏整条 assistant 消息；成功 Retriever result message 可单独隐藏 |

Silent Retrieval 不修改 `get_llm_messages()` 的现有历史范围；不删除 `mail.message`；不把成功工具记录从 Agent 下一轮上下文拿掉。分类依赖 `tool_name`、tool_call ID、状态和消息角色，不依赖模型自然语言文本。

### 13.2 SSE、Discuss 历史、Bus 通知

消息必须在 `message_post()` 通知前被分类。建议下游在原始 incoming `llm_role/body_json` 路径识别纯 Retriever assistant call 与 Retriever tool message，在记录创建阶段写入 `llm_silent_retrieval`，并在 Odoo `_notify_thread` / Bus recipient 路径抑制成功静默消息；不允许在 `message_post()` 返回后才补标志。

Discuss `_message_fetch()` 按标志过滤成功静默消息，LLM `get_llm_messages()` 不过滤。SSE 只抑制相应成功消息的 `message_create/update`；内部 tool events 仍保留。失败时解除标记并发布可见 create/update。Odoo 默认 / 显式订阅者的 Bus 通知都必须验证。TV 只验证了临时扩展的 SSE / history，显式 Bus fan-out 仍 **NOT VERIFIED**；本节是待实现和测试契约，不是通过声明。

### 13.3 GPT-5 与流式处理边界

- 已有 TV 在临时下游 addon、Mock tool calls 和真实 ORM 下验证了项目 GPT-5 Office 非流式路径：成功 Retriever assistant/tool 消息未进入 SSE / Discuss，mail.message、tool 参数 / 结果、LLM context、tool events、最终答案、error 与澄清保留；Candidate / Accept / Reject / Finalize 相关既有 4 项 ORM 测试通过。
- 该范围不是实际运行时路由核验，也不是真实 Provider / UI HVR，不验证 Bus 显式订阅；完整 Silent Retrieval 总结仍是 **NOT VERIFIED**。
- M2 普通流式分支已在 TV 发现 generator `yield from super()` 后未透传生成器 return value，导致 Provider assistant tool-call 未续接到工具执行。M3 不得宣称流式已通过。首版 Silent Retrieval 保证只覆盖经 M3 回归通过的 GPT-5 非流式 Office 路径；流式非 Office 路径继续可见，不做成功静默过滤，直到下游 return-value 透传和完整 SSE / UI 回归通过。不得修改上游 `odoo-llm`。
- 若 M3 评审要求所有流式模型也静默，该项先作为独立实施前置 CC / TV 关闭，再扩展保证范围；TV 失败不得靠隐藏 assistant call 掩盖。

---

## 14 测试设计

### 14.1 测试分层

| 层级 | 内容 | 工具 / 环境 |
|---|---|---|
| Schema / unit | Domain JSON Schema/provider serialization、operation 兼容、page loop 终止 / duplicate guard、handoff manifest 与 digest | Odoo unit / Python tests；不访问业务库 |
| Odoo ORM TransactionCase | Registry permission、当前用户 ACL / Record Rules / 字段限制、多个 page / 多个父子关系、Candidate version binding | 只使用现有开发数据库 `odoo18e_llm` 与 synthetic fixtures；事务回滚；不创建数据库、不访问生产 |
| Hosted CI JSON file handoff TV | A/B 对照验证完整 JSON 放入 `input_text` 与 `dataset.json` 经 `container.file_ids` 挂载；核对 Hosted CI 文件读取、输出行数/字段、digest、Provider 请求与响应、token 和 XLSX | 已于 2026-11-25 对 228 条已授权开发数据完成独立 Shell TV：A 输出 0 行且 17,467 tokens；B 228 行全量精确匹配且 5,390 tokens。该 TV 不验证产品 Adapter / Collector / Candidate 集成，实施 CC 仍须完成自动化、组件集成和 HVR |
| 消息集成 | `message_post` 时序、mail.message、LLM context、Discuss `_message_fetch`、SSE event 类型、Bus recipient、错误恢复可见 | 只使用现有开发数据库 `odoo18e_llm`；synthetic fixtures 与事务回滚 |
| Route B file integration | Hosted CI 真实输出候选；复用 M2 Candidate Validator / `office_verify`；客观核对 source identity / 字段覆盖、handoff、文件结构 / 字节 / SHA 与 receipt；复杂聚合 / 语义由 Hosted CI 计算 | Synthetic dataset；预先确定的 fixture 常量可验证测试输出；运行时不得实现本地聚合 / 语义计算器，也不得本地生成 / 修改 XLSX 内容 |
| M2 Regression | Candidate、Current、Accept、Reject、Finalize、version / confirmation / file security / old Retriever | M2 现存 TransactionCase 定向回归 |
| Real Agent UI HVR | 真实 Provider 与 Odoo UI，从自然语言到最终下载文件的完整链路 | 只用现有开发数据库 `odoo18e_llm` 与合成 / 明确授权数据；有效 Provider 外发授权及当前会话内置浏览器；本次未执行；不得创建数据库 |

### 14.2 追溯原则

每个 M3-REQ 与每个 TDD `T-*` 至少有一个可自动化的契约测试；真实 Agent 自主发现和用户可见消息行为另有 HVR。Mock Provider 不能证明自然语言模型会选对 query；Registry ORM 测试不能证明真实 Provider E2E；Candidate 文件存在不能证明 completeness；测试结论按实际层级分别报告。

### 14.3 测试矩阵

| TEST | 覆盖 | Given / When | Then |
|---|---|---|---|
| `TEST-RET-001` | Registry Schema / legacy compatibility | operation 缺失的旧 search 请求、显式 `discover/describe/search` | 旧成功 list / pagination shape 不变；新操作使用同一工具分发；未知 operation 是 INVALID_QUERY |
| `TEST-RET-002` | Registry Schema / 业务记录权限边界 | 无业务模型读 ACL 用户执行 discover / describe / search；模型含字段组受限字段 | discover / describe 返回 Registry 声明的全部模型与字段 Schema，不查询记录、不执行 ACL / Record Rule / 字段组过滤；search 由当前用户 ORM 权限允许或拒绝 |
| `TEST-RET-003` | 分页排序与输出 shape | 空 order、重复排序字段、limit=500 / 超界、offset | 空 order ID asc；显示 ID tie-breaker；1–500 正常、越界有 error；显式 search count/has_more/next_offset 正确；旧调用兼容 |
| `TEST-RET-004` | `in` Domain Schema 兼容性 | 对同一实际 schema 运行 Provider Schema、Tool `execute` 参数校验与 Odoo ORM Domain | 每层均接受标量和 list-valued `in`；ORM 结果遵守 ACL / Record Rules；这是 CC-M3-01 的实施验收条件，失败或未取得证据阻断 CC 验收，不作为编码前冻结门禁，也不以“本地 schema valid”推断 Provider 接受 |
| `TEST-RET-005` | 稳定错误 | unknown model、unknown field、search 请求中的 group-restricted field、bad domain/order、model ACL denied、Record Rule zero | 五个固定 code 覆盖；error 是 Tool status error；成功 zero 与 ACL / rule 语义可区别；不把 permission 当 model not found |
| `TEST-DATA-001` | 148 条端到端完整导出 | 148 条 synthetic root records、page size 100，经 Retriever→collector→handoff→Hosted CI→Candidate | 源 IDs=148；handoff parse / count / digest 与 source 一致；最终 workbook 的记录 identity 全量恰好一次且目标字段值匹配；无遗漏 / 重复；Candidate SHA / receipt 对应实际文件 |
| `TEST-DATA-002` | 更大多页数据 | 超过两页且处于实测预算内的合成集 | 同一机制完整传输；任何 payload / token / provider 限额均明确失败，不静默截断 |
| `TEST-DATA-003` | Parent-to-child batch | 多个 parent、有多条和零 child；关系 domain 用 `in` | 少量批次完成，无逐父 N+1；parent-child pairs 全量到 handoff，任务输出按 profile 验证 |
| `TEST-DATA-004` | Fail-closed | page exception、count drift、duplicate ID、missing inverse、handoff digest mismatch、Provider / output mismatch | 不创建完整 Candidate；Current / Last Valid / Document Revision 不变；诊断可追踪 |
| `TEST-DATA-005` | 资源超限 | root / relation rows、handoff bytes 或 Provider token/time 预算超限 | 失败并说明缩小范围；不产生 Partial Candidate、不截断后继续 |
| `TEST-DATA-006` | Transaction consistency and freshness | 用另一事务在分页期间提交 insert / update / delete；Accept 前不自动做第二遍完整查询 | 同一收集 transaction 的各页 / 关系仍对应一致 read view；receipt 记 source transaction read view；不称为 Accept 时最新；显式刷新创建新 Candidate |
| `TEST-XLSX-001` | Task-profile evidence and objective integrity | identity-preserving rows、Hosted CI aggregation、semantic transform，含重复值、null/false/0、Selection 和关联 | projection 客观核对全量 identity / 指定字段；Hosted CI 执行聚合 / 语义计算。测试可用预先确定的 fixture 常量断言已知输出；生产运行时不本地重算。不能独立验证的复杂计算使用 M2 `PARTIALLY_VERIFIED` / 用户审阅语义；文件、handoff、版本完整性仍须通过 |
| `TEST-LIFE-001` | Candidate lifecycle | 完整 export Candidate、Accept、Reject、Finalize | Candidate 之前 Current 未变；Accept 仅升级当前已核验 Candidate；Reject 不改 pointers；Finalize 交付同 SHA Accepted Current |
| `TEST-SILENT-001` | SSE / history / context | 多次成功 Retriever | Discuss 与 SSE 不出成功内部消息；原 mail.message、tool args/results/status、context、内部 tool events 保留 |
| `TEST-SILENT-002` | errors / clarifications | success 后 error、ACL failure、zero、assistant clarification | Error/clarification 可见；zero 不误报 error；失败消息不会继续静默 |
| `TEST-SILENT-003` | mixed calls | 同一 assistant message 包含 Retriever + Office Tool | 整条 assistant message 保持可见；只过滤成功 Retriever result |
| `TEST-SILENT-004` | Bus timing | 默认和显式订阅者，created / updated / failed message | 成功 silent 消息在首次 notify 前被阻止；错误转可见；无早发 Bus payload |
| `TEST-SILENT-005` | Streaming boundary | 流式 Tool call 与异常 generator return | 不得宣称已通过；在 generator return 透传修复和 SSE 回归前保持可见或明确不支持 silent |
| `TEST-HVR-001` | 真 Provider + Odoo UI | 自然语言只给业务名称；真实自定义模型；148 条 / 多 parent relation；点 Accept 后 Finalize | UI 实际工具卡 / 消息可见性正确；下载文件可重开；核对全量记录身份、数量、关系和 SHA；仅使用已授权的现有开发数据库 `odoo18e_llm`，不得创建数据库 |
| `TEST-REG-001` | M2 / old retriever regression | 旧 search schema、M1 mapping、Route B、versioning / security | 已有 M1/M2 tests 全部回归通过；不改变 M2 既有 Candidate、确认、版本、文件安全语义 |

`world.depot.outbound.order` 可作为隔离 fixture 的验收样例，检查 `billno`、`project`、`outbound_order_product_ids` 和 `outbound_order_id`；模型名仅出现在测试 fixture / assertions，不进入通用实现分支。M3 HVR 不得在生产库执行，也不得把 Registry TV 的 synthetic 记录发现当作实际 148 条数据证据。

---

## 15 可观测性与数据保留

保留既有 `mail.message`、Tool call/result、SSE 内部 tool events 和服务端诊断日志。静默仅改变 UI 投递，不删除或覆盖 `body_json`。每次完整导出把 §5.2 compact receipt 绑定到 Candidate version/output SHA，记录 source scope digest、根记录数、每个 relation 行数、handoff 摘要、profile 输出验证、耗时、完整状态及 `diagnostic_id`。

不保存整批业务记录副本作为缓存或 snapshot；不记录完整 payload / 私人 domain 常量到普通日志。Receipt 保存 source / handoff / output 的紧凑 digest、counts、profile、时间窗和 freshness 语义，继承 M2 版本历史保留策略；若当前存储策略不适配，Implementation Plan 再确认最小 schema migration。

---

## 16 部署、配置与升级

### 16.1 运行前置

| 前置 | 要求 |
|---|---|
| Odoo | 18.0；实际目标环境与 addons path 由 Implementation Plan 锁定 |
| 用户权限 | 当前用户已有的 model / field ACL、Record Rules 与公司上下文；不调整 ACL 来通过导出 |
| Agent Tools | 同一现有 `odoo_record_retriever` 与 `office` Tool 必须在对应 Thread 可用 |
| Provider | E2E 所用 Provider 只能在获得独立外发授权和负责人确认的开发环境范围后使用；本 TDD 冻结本身不授权 Provider 调用 |
| Runtime | 当前 Python / PostgreSQL 与 M2 `office_verify` 资源策略实施前核对；M3 不依赖本地 Excel Writer |

### 16.2 配置项

| 配置 | 默认 / 状态 | 生效 |
|---|---|---|
| `office_engine_m3.page_size` | 100；允许范围 1–500 | 每个新的 export action |
| `office_engine_m3.max_export_records` | **OPEN-02，须测量后给出有限正整数** | 每次 export；超过不截断 |
| `office_engine_m3.max_relation_rows` | **OPEN-02，须测量后给出有限正整数** | 每次 export 全 relation aggregate |
| `office_engine_m3.max_handoff_bytes` / `max_input_tokens` | **OPEN-02，需由 Provider / Hosted CI 实测** | 交接 payload 和完整 Responses request input |
| `office_engine_m3.max_output_bytes` | 复用现有 Adapter / Office ResourceBudget；若无可复用项则 OPEN-02 | Hosted CI XLSX Candidate 下载和验证 |
| `office_engine_m3.max_wall_seconds` | **OPEN-02，须按 Odoo runtime budget 给出** | 同步查询 / 单事务分页 / handoff / Provider 请求总预算 |

配置由管理员维护；模型参数不能提高上限。超过上限不生成 Partial Candidate，只失败或要求收窄用户查询。

### 16.3 数据迁移

升级新增 nullable Boolean / Text 字段，不改已有记录值和 version state；旧数据为 `llm_silent_retrieval=false`、receipt null。无全表回填、删除或业务行迁移。回滚代码后，新字段可保留为空字段；卸载是否移除列依 Odoo addon uninstall 语义与备份规则，实施 Plan 必须明确。不允许回滚时删除 M2 Candidate / Version / mail.message 历史。

---

## 17 技术风险与防护

| 风险 | 触发条件 | 防护 | 剩余限制 |
|---|---|---|---|
| 页循环未完成却报告完整 | Agent 停止分页、工具默认关闭 pagination | 全量导出仅由服务器 collector 循环；严格检查 has_more / offset / count | M3 上限数值需测试定标 |
| Route B 输入丢失或截断 | 旧路径将完整数据嵌入 `input_text`，本次 TV 实测未进入 CI 执行环境；新路径使用 supplemental JSON file | 使用 Adapter `input_files` → Files API → `container.file_ids`；核对 byte / record / identity digests；Provider 输入超限即失败 | 产品级集成须由 CC-M3-04 验证；不得静默退回 input_text |
| Offset 期间数据增删 | collector 跨 cursor / transaction 或隔离级别不符合预期 | 单一 Odoo cursor `REPEATABLE READ` 执行所有 page / relation ORM 查询；核对目标环境与 HVR；不做二遍全量读取 | 事务读视图是本次 source consistency 边界，不代表 Accept 时最新；跨事务完整性不得宣称 |
| 长事务保留旧读视图 | 同步 Route B 请求在 ORM 收集后耗时较长 | 对查询至 Provider / Candidate 的总时长设有限预算，不持 Session / Version 行锁；不按页 commit 或切换 read view | `max_wall_seconds` 需包含实际事务生命周期，目标环境要实测 |
| Parent/child 漏关联 | 只查询 root 或按 name 关联 | `in` 批量查询 + direct ID pairs + handoff relation digest + profile 核验 | 只执行 Agent 明确提交的有限关系图，不自动扩展未声明边 |
| Agent Schema 约束导致逐父 N+1 | domain value 不支持数组 | Schema 支持 `in`；collector 同一 export action 内 server-side batch | Provider / Tool Execute / ORM Schema 兼容须实测 |
| Permission/model confusion | 错误文字被 Agent 当成空结果 | 稳定 error_code + Tool status error；Record Rule 语义定义 | 文案 / locale 与错误分类要单独测试 |
| Registry 元数据可见范围 | 所有现有 Retriever 工具调用者均可发现 Registry 模型和字段结构 | 按负责人决策公开完整 Schema；不读取业务记录、不做业务权限过滤、不使用 `sudo()`；`search` 仍严格走当前用户 ORM | 元数据开放属于已决定的通用发现范围；不另设 OPEN-05 决策门禁 |
| Silent Bus 早到 | `message_post()` 通知发生在返回前 | create-time marker + `_notify_thread` 过滤，测默认 / 显式订阅 | TV 尚未验证 Bus fan-out |
| Streaming tool loop 被截断 | generator return 丢失 | M3 暂不对 streaming claim silent；先解决下游 return forwarding 并覆盖 | 不可修改上游；是否列 M3 实施范围待评审 |
| 文件内容由本地生成 | 在 M3 引入 deterministic XLSX writer | 全部 Excel 内容由 M2 Route B / LLM + Hosted CI 产出；本地只验证 | 不得在实现时回退成 local writer |
| 高内存 / 超时 | 全量采集、handoff、Provider request 无界 | 有界配置，超限失败或请求收窄，不截断、不使用 Partial Candidate | Provider bytes / token 与 Odoo wall-clock 数值待 TV |
| Freshness 与 completeness 混淆 | 将采集完整误作 Accept 时最新 | receipt 分开记录数据完整性和新鲜度；默认不二次查询 | 用户要求 fresh-at-accept 时需另行定义 refresh 流程 |

---

## 18 Implementation Guardrails / Coding Contract Baseline

| 编号 | 实现门禁 | 强度 / 验收 |
|---|---|---|
| `T-M3-SEC-001` | `discover/describe` 只读运行时 Registry Schema，不检查当前用户的业务 ACL、Record Rules 或字段组，也不查询业务记录；`search` 与关联业务读取严格遵守调用者当前 ORM 权限；禁止 `sudo()` | 必须；Schema 可见性与 ORM 业务读取分别验证 |
| `T-M3-RET-001` | 缺省排序 `id asc`；显式排序追加 ID；分页 count/has_more/next_offset 合法；旧 operation 缺失的成功 shape 兼容 | 必须；API tests |
| `T-M3-RET-002` | Domain Schema 经实际 `llm.tool.execute()` 接受 scalar 与 `in` 数组；只允许 Odoo 标准 domain | 必须；Schema + ORM tests，不能只直调 Python method |
| `T-M3-DATA-001` | 服务端页循环、identity / relation 收集和 canonical JSON file handoff；不得依赖 Agent context 拼页 | 必须；148、多页、交接 digest / limit 测试 |
| `T-M3-DATA-002` | Hosted CI 真实产出 XLSX；本地只核对客观 identity / 字段、handoff、文件 / 版本完整性；复杂聚合 / 语义由 Hosted CI 计算，无法独立验证时沿用 M2 `PARTIALLY_VERIFIED` / 用户审阅语义 | 必须；真实 Provider / Hosted CI integration、固定 synthetic fixture 预期值断言及只读客观核验；不得增加运行时本地计算引擎 |
| `T-M3-DATA-003` | 页、关系、handoff、Provider input 或输出完整性失败时，不得作为完整 Candidate；资源超限不创建 Partial Candidate | 必须；失败注入及资源边界测试 |
| `T-M3-DATA-004` | freshness 与 completeness 分开；Accept 前不默认二次全量查询；Fresh-at-accept 必须显式 refresh | 必须；采集窗口 / refresh 语义测试 |
| `T-M3-VERSION-001` | M3 export 一律走既有 Candidate → Accept/Reject → Current → Finalize；不得使用 M2 fileless-create direct V1 例外绕过 | 必须；version tests |
| `T-M3-MSG-001` | 仅成功纯 Retriever 消息可静默；失败、澄清、final、Office、确认必须可见；保留持久记录和上下文 | 必须；SSE/history/mixed call tests |
| `T-M3-MSG-002` | 静默标记在 Bus notify 前生效；未通过 Bus tests 不得声称全链路静默 | 必须；默认与显式订阅测试 |
| `T-M3-MSG-003` | 流式路径未修复 generator 返回值 / 未回归前不承诺静默且不隐藏工具续接消息 | 必须；防止误报通过 |
| `T-M3-PRIV-001` | 仅在 M2 外发政策允许后将最少但完整的 handoff 发给 Hosted CI；完整 payload 不写日志或持久缓存 | 必须；代码审查和外发策略审查 |
| `T-M3-COMP-001` | M2 M1 / Route B / confirmation / version / security tests 在最终基线回归 | 必须；ATR 覆盖 |

本章列出冻结设计要求；TDD 本身不替代每个 CC 的范围和实施授权。此处早期技术基线为 TDD v0.8 / Plan v0.4，属于历史状态。当前设计基线为 TDD v0.10 加本版 §22；CC-M3-05 与 CC-M3-06 已关闭，CC-M3-07 v0.2 冻结但未授权实施。其他 CC 状态按各自 ATR / FR 与授权登记册为准。

### 18.1 Implementation Plan / CC 边界

此段记录早期阶段的历史计划基线。当前直接技术基线为 TDD v0.10（TDD-M3-006）；CC-M3-05、CC-M3-06 均已关闭。CC-M3-07 v0.2 已定义后续范围，但本版冻结不授权实施。其他 OPEN 项按 §20 及原证据状态继承；本版不改变 M3 SRS N/A 决定。

| 阶段 | CC | 范围 / 前置 |
|---|---|---|
| 1 | `CC-M3-01 Retriever Enhancement` | Registry discover / describe / search、旧调用兼容、分页、稳定排序、`in` Domain、结构化错误及当前用户 ORM 业务权限；三层 Schema 集成测试已通过并记入 CC-M3-01 ATR |
| 2 | `CC-M3-02 Complete Data → Office` | 已按批准范围实施并关闭；测试与证据见 CC-M3-02 Final Report |
| 3 | `CC-M3-03 Silent Retrieval + Final HVR` | 已按批准范围实施并关闭；测试与证据见 CC-M3-03 Final Report |
| 4 | CC-M3-05 Nested JSON Data Handoff | CLOSED；单根关系图和嵌套 JSON 已验收，不重开历史结论 |
| 5 | CC-M3-06 Multiple Root Nested JSON Handoff | 已按 TDD v0.10 / Plan v0.6 / CC-M3-06 v0.2 冻结契约实施并关闭；HVR-06 真实 UI 留在 CC-M4-05 |
| 6 | CC-M3-07 表级行粒度与执行证据 | 按本版 §22 与 Plan v0.7 / CC-M3-07 v0.2 冻结范围；未获实施授权 |

技术冻结不要求预先指定实现、评审、测试人员或测试环境。CC-M3-01 只使用现有开发环境数据库 `odoo18e_llm`，不得新建数据库；实际执行测试前核实运行配置仍指向该库，测试使用合成数据并按 Odoo TransactionCase 回滚。

### 关系图与单份 handoff 测试

| Test | 覆盖 | 通过依据 |
|---|---|---|
| TEST-DATA-007 | 多层 M2O/O2M/M2M 混合图 | 各 edge identities、inverse、counts 与 nested values 匹配合成 ORM Oracle；无逐 parent N+1 |
| TEST-DATA-008 | 单份 canonical handoff | dataset.json bytes / SHA 等于 Collector payload；无 flat records / pairs / projection；input_text 无完整记录 |
| TEST-DATA-009 | 兼容性 | 旧单层计划缺省 parent_key 仍视为 root；M2 不带 supplemental file 的 Route B 不变 |

## 19 需求追溯矩阵

### 19.1 M3 请求输入 → TDD

| M3 优化需求输入 | 来源 | TDD 落地 | 状态 |
|---|---|---|---|
| `M3-REQ-01` 模型发现与字段关系说明 | 负责人指令；M3 SRS N/A 已批准 | API-RET-001、§5.2、`T-M3-SEC-001` | 元数据范围已决策；实施测试 Planned |
| `M3-REQ-02` 分页 / 排序 / batch `in` / 结构化错误 | 本轮负责人指令与 Retriever 只读检查 | §5.1–5.3、§6.2–6.3、`T-M3-RET-*` | Frozen with open items |
| `M3-REQ-03` 最终文件必须包含完整可交付匹配集 | 本轮负责人指令；M3 SRS N/A 由负责人批准 | §5.2、§6.2–6.5、API-EXPORT-RECEIPT-001、`T-M3-DATA-*` | Frozen with open items |
| `M3-REQ-04` Silent Retrieval 保留审计并处理 SSE / Discuss / Bus | 本轮负责人指令和 TV_Silent_Retrieval | §13、`T-M3-MSG-*` | Frozen with open items；Bus / streaming NOT VERIFIED |
| `M3-REQ-05` Candidate / Accept / Reject / Finalize 保持 | M2 Frozen TDD / SRS | §6.1、§9、§18 | 兼容约束 |
| `M3-REQ-06` 不新增工具、不改上游、不硬编码 WMS | 本轮负责人指令、Registry TV | §1.2、§2、§5、§18 | Frozen |

### 19.2 TDD → TEST

| 契约 | 测试覆盖 | 状态 |
|---|---|---|
| `T-M3-SEC-001` | `TEST-RET-002`, `TEST-RET-005`, `TEST-DATA-003` | Planned；尚无实施证据 |
| `T-M3-RET-001/002` | `TEST-RET-001`–`TEST-RET-005` | Planned |
| `T-M3-DATA-001/002/003/004` | `TEST-DATA-001`–`TEST-DATA-006`, `TEST-XLSX-001` | Planned |
| `T-M3-VERSION-001` | `TEST-LIFE-001`, `TEST-REG-001` | Planned |
| `T-M3-MSG-001/002/003` | `TEST-SILENT-001`–`TEST-SILENT-005` | Planned / existing TV gap disclosed |
| `T-M3-PRIV-001` | `TEST-HVR-001` + data-handling review | Planned; no Provider run in this task |
| `T-M3-COMP-001` | `TEST-REG-001` plus M2 selected regressions | Planned |

---

## 附录 A 术语表

| 术语 | 定义 |
|---|---|
| Full export / complete | 当前用户权限、已明确 query / 关系范围下，所有可见匹配 source identities 在实际 XLSX 中均有一份对应输出，且 receipt 核对通过 |
| Data Handoff | 本地 collector 所采集数据集到同一 Responses / Hosted CI 请求的完整传递；含数据计数、identity / relation digest 和 payload SHA，不等同于文件语义验证 |
| Registry metadata | Odoo 当前运行的 model / field description，不包含业务记录读取授权 |
| Data integrity receipt | 与 Candidate bytes SHA 绑定的计数、身份和关系验证摘要，不是整批数据 snapshot |
| Silent Retrieval | 只隐藏用户界面中的成功 Retriever 中间消息；不删除日志、消息或 LLM 工具上下文 |
| 父子身份 | `(parent_model,parent_id,child_model,child_id)`，不以显示名称或 Excel 行号为身份 |

---

## 附录 B 技术决策记录

| TD | 冻结决策 | 选择 / 备选 | 理由与待办 |
|---|---|---|---|
| `TD-001` | 复用现有 Retriever，新增 `operation` 可选参数 | 同工具扩展 / 新 Registry Tool | 选同工具扩展，兼容旧 `search`；Registry TV 已验证下游 Schema / dispatch 技术可行 |
| `TD-002` | Full export 页循环在 Office 服务端完成 | LLM page memory / local collector | 选 local collector；Agent 上下文不负责拼全量数据 |
| `TD-003` | Excel 内容继续由 M2 Route B / LLM + Hosted CI 生成或修改 | Hosted CI / local writer | 保留 M2 Route B；本地只承担 handoff、完整性和文件治理，不写内容 |
| `TD-004` | Handoff 内部 contract 与物理 payload format 分离 | 预选 JSON / CSV / XLSX / other | 暂不选格式；先通过 Hosted CI handoff compatibility TV，避免根据小样本或 API 想象定型 |
| `TD-005` | 首版同步、有界，不引入队列 / cache / snapshot model | Async / cache / snapshot / synchronous | 选 synchronous；总量与 wall-clock 上限需 benchmark；超限失败 / 收窄 |
| `TD-006` | receipt 持久化在现有 Candidate version | 新数据快照表 / mail message blob / version metadata | 只留 compact receipt，不留完整数据副本；字段 migration 最小化 |
| `TD-007` | Silent Retrieval mark 于消息首次 notify 前建立 | post-message 标记 / create-time 标记 | 选 create-time + Bus filter；TV 已证实 post-message 写 `body_json` 可能错过 Bus 时序 |
| `TD-008` | 首版静默范围遵循实际已验证路径 | 未验证 streaming 也视为通过 / 明示边界 | GPT-5 非流式仅是 isolated TV；Bus / real UI 未验证，streaming return-value 问题未解决，不写成整体通过 |
| `TD-009` | Registry Schema Discovery 的元数据权限范围 | 按业务 ACL / Record Rules / field groups 过滤 / 对所有现有 Retriever 调用者开放 Registry Schema | 采用后者：discover / describe 不读取业务记录、不核查当前用户业务权限、不使用 sudo；search 仍遵守当前用户 ORM。负责人于 2026-11-13 明确决定；实施验证由 TEST-RET-002 承担 |

---

## 附录 C 版本变更记录

| 版本 | 日期 | 状态 | 说明 |
|---|---|---|---|
| v0.1 | 2026-11-13 | Draft | 首次整合 M2 Frozen 设计、Registry / Silent Retrieval TV 和 Retriever 查询能力检查；未冻结、未授权实施 |
| v0.2 | 2026-11-13 | FROZEN WITH OPEN ITEMS | 保留 M2 Route B；格式无关 handoff、任务类型验证与 freshness 区分；按负责人裁定 M3 SRS N/A；OPEN-01 至 OPEN-06 维持原状态并登记授权，不代表已验证或授权实施 |
| v0.3 | 2026-11-13 | FROZEN WITH OPEN ITEMS | 按负责人决策开放 Registry Schema Discovery 元数据范围；关闭 OPEN-05 设计决策门禁；将 OPEN-01 Domain Schema 三层兼容测试归为 CC-M3-01 实施验收，并把 Hosted CI handoff Spike 保留为 CC-M3-02 前置；同步三 CC 边界与现有开发数据库限制。记录 `TDD-M3-002` |
| v0.4 | 2026-11-13 | FROZEN WITH OPEN ITEMS | 明确 LLM 业务规划与通用 Collector 执行边界；将本地核验限定为客观数据 / 文件 / 版本完整性，复杂计算由 Hosted CI 执行；拆分 OPEN-01b/02/03/04 最小前置 Spike 与实施验收；仅使用既有 `odoo18e_llm` 测试环境。记录 `TDD-M3-003`；未决状态及门禁不变 |
| v0.5 | 2026-11-25 | DRAFT — PENDING REVIEW | 根据 JSON 文件交付 A/B TV，修订 M3 完整 dataset 的物理交接：Adapter 可选 supplemental file → Files API → CI `container.file_ids`；精简 `input_text`；保留 v0.4 全部 Collector、权限、完整性、Candidate、版本及用户确认约束。 |
| v0.6 | 2026-11-25 | DRAFT — PENDING REVIEW | 追加 CC-M3-04 as-built：确认 `dataset.json` 文件挂载集成、M3/M2 回归与 HVR-04/HVR-05 证据；记录 `semantic_transform` 下可空 `source_field` 的兼容能力及 `PARTIALLY_VERIFIED` 边界。CC-M3-04 尚待负责人评审，不据此自行冻结。 |
| v0.7 | 2026-11-26 | FROZEN WITH OPEN ITEMS | 负责人批准嵌套 JSON 路线并冻结关系图、Collector / Data Handoff 边界及逐 edge 客观 receipt；冻结记录 `TDD-M3-004`。 |
| v0.8 | 2026-11-27 | FROZEN WITH OPEN ITEMS | 明确 Collector 独占 ORM 读取、完整分页、关系组装和 canonical payload；Data Handoff 只验证并原样传递 payload；固化 `parent_key`、`office.export.dataset.v2`、receipt v4 和客观完整性边界。CC-M3-05 单独授权实施，既有 OPEN 状态按原义继承；冻结记录 `TDD-M3-005`。 |
| v0.9 | 2026-11-27 | DRAFT — 负责人评审 | 依据获批多根路线及三次 Provider/Hosted CI TV 起草多根 Schema、envelope、receipt、来源身份、预算及 CC 边界；后由 v0.10 修订冻结。 |
| v0.10 | 2026-11-27 | FROZEN WITH OPEN ITEMS | 统一 Tool sources[] 与 envelope roots[]；明确 action 路由兼容和聚合行身份边界；冻结 CC-M3-06 契约（TDD-M3-006）。 |
| v0.12 | 2026-12-03 | FROZEN — CC-M4-08 | 增加 `workbook_source="upload"`：显式 `export_records` 可用当前 Thread 的原始私有 XLSX 作为输入，复用 M2 原始上传解析与 initial Candidate；统一 M2/M3 edit、export_records 与来源选择语义；单次真实 Provider + Hosted CI 组件验收。旧 `new/current`、Collector/roots[] 与 Candidate 生命周期不变。 |
| v0.11 | 2026-12-01 | FROZEN WITH OPEN ITEMS | 冻结 row_source、旧请求兼容、Handoff/Verifier 对齐、受限 Hosted CI 审计及 indeterminate 持久化设计（TDD-M3-007）。独立 A/B TV 未支持采纳候选 Agent 关系探索指引；该能力缺口保留 OPEN，不宣称解决；本冻结不授权实施。 |

---

## §20 门禁状态与后续证据（v0.8 历史快照；当前冻结契约见 §21）

本章区分设计决策和实施证据。v0.2、v0.3、v0.4、v0.7、v0.8 及授权记录均保留为历史冻结基线；v0.9 保留为评审 Draft；v0.10 是当前冻结基线。未执行的 CC-M3-06 测试保持 `NOT RUN / Missing`，不声称 Passed。只使用现有开发数据库 `odoo18e_llm`，不得新建数据库。

| ID | 事项 | v0.8 当前状态 | 关闭 / 验收条件及影响 |
|---|---|---|---|
| `OPEN-01a`（原 OPEN-01 Domain Schema facet） | Provider Tool Schema、实际 `llm.tool.execute()` 与 Odoo ORM 对标量及 `in` / `not in` 数组的兼容性 | **已通过并随 CC-M3-01 关闭；证据见其 ATR / Provider 记录** | 三层真实兼容性验证已完成；冻结设计要求仍作为回归约束保留。不能以本地 Schema 检查替代 Provider 证据 |
| `OPEN-01b`（Hosted CI handoff） | 完整 Collector 数据能否作为文件挂载到 CI 并被完整读取 | **挂载路线由两轮 A/B TV 支持；CC-M3-05 嵌套 Collector 产品集成待验收** | A/B TV 分别验证 input_text 与文件挂载路径。产品级 Collector→Adapter→Hosted CI→Candidate 证据按 CC-M3-04 / CC-M3-05 的原始 IHR、ATR、FR 状态记录。CC-M3-05 完成不自动证明 Agent UI HVR；业务验收仍归 CC-M4-05。 |
| `OPEN-02` | root rows、relation rows、handoff bytes、Provider tokens 与 wall-clock 有界值 | **CC-M3-02 `TEST-DATA-005` 按验收范围通过**；不宣称测试值是所有环境的普适性能承诺 | M3-02 自动化验证 root / relation / payload 临界值和超限失败关闭；148 / 251 条真实 Provider 运行及耗时记录见 CC-M3-02 ATR。超出当前资源上限时失败或请用户缩小范围，不创建 Partial Candidate。 |
| `OPEN-03` | 所有分页与关系查询共用同一 `REPEATABLE READ` transaction，freshness 语义可接受 | **CC-M3-02 `TEST-DATA-006` 按隔离事务验收通过** | 同一 Collector transaction 在另一 cursor 提交 insert / update / delete 后仍读到原始 identity 与值；receipt 标识 `single_odoo_transaction` / `repeatable_read`。Accept 前不默认全量重查。证据见 CC-M3-02 ATR `freshness-repeatable-read-orm.result.json`。 |
| `OPEN-04` | 输出的客观数据 / 文件 / 版本完整性检查可行，复杂计算的验证等级清晰 | **客观数据 / 文件 / Candidate 门禁有 CC-M3-02、CC-M4-04 与本 CC 证据；语义验证边界明确** | 记录投影 identity / 字段 / 关系、输出文件与 SHA / 版本绑定、聚合任务已验证范围见对应 ATR。不能独立证明的公式或语义转换仍返回 `INSUFFICIENT_EVIDENCE / PARTIALLY_VERIFIED`；本 CC HVR 外部 Oracle 结果不转写成通用运行时语义证明。 |
| `OPEN-05` | Registry 模型与字段 Schema 的公开范围 | **Closed — 负责人决策（本轮指令）**：所有现有 Retriever 工具调用者可发现 Registry Schema；不检查业务模型 ACL、Record Rules 或字段组；不读取业务记录、不使用 `sudo()`。`search` 仍严格遵守当前用户 ORM 权限 | 这是设计决策关闭，不代表 `TEST-RET-002` 已通过；`TEST-RET-002` 在 CC-M3-01 实施阶段验证并保留 ATR。无需在 CC-M3-01 前重复审批，不设元数据权限 OPEN 门禁 |
| `OPEN-06` | Silent Retrieval Bus 与流式路径能否从下游稳健满足 | **Mixed：Bus/UI Missing；stream continuation Failed**；冻结记录 `EXEMPTION-TDD-M3-V04-OPEN-06-BUS-001` / `EXEMPTION-TDD-M3-V04-OPEN-06-STREAM-001`；历史授权 `EXEMPTION-TDD-M3-OPEN-06-*` 保留 | CC-M3-03 验证 Bus、mixed calls 与 UI；未通过的路径保持可见，不宣称静默 |
| `OPEN-07` | M3 专属 SRS 是否适用 | **Closed — N/A**：负责人于 2026-11-13 裁定本期是现有 Office Engine 优化；`DECISION-M3-SRS-NA-001` | M2 SRS 继续约束既有业务语义 |

**v0.8 门禁汇总保留为该版本的历史状态快照。** CC-M3-05 已按 FR-CC-M3-05 于 2026-11-27 关闭；多根路线已批准并由 TDD-M3-006 / CC-M3-06 v0.2 冻结。CC-M3-06 的实现及测试状态以 ATR/IHR/FR 实际记录为准；未执行项不得记为 Passed。其他 OPEN 状态按既有证据继承。



## §21 CC-M3-06 多根嵌套 JSON 冻结设计（v0.10 历史冻结条款）

本节记录 TDD v0.10 冻结的设计。v0.8 与 CC-M3-05 v0.2 的原文、关闭状态和证据均保留；仅对 CC-M3-06 范围内的 Tool Schema、envelope、receipt、资源预算及来源身份问题，本节取代 v0.8 单根运行契约。该路线经 2026-11-27 TV 与负责人批准，CC-M3-06 v0.2 已实施并关闭，测试结果见其 ATR/IHR/FR。

### 21.1 证据与范围

独立 TV 报告为 docs/verification/TV_MultiRoot_Nested_JSON_HVR06_20261127.md。三次真实 GPT-5.6 Luna / Hosted CI 运行均使用相同的一份 multi-root JSON 和独立 Oracle，3/3 输出符合 TV 任务；输入包含 844 个根记录、1,528 条产品明细、两种独立关系图。该证据支持格式和文件通道的技术路线，不证明正式 Tool、receipt、输出验证器、Candidate 生命周期或真实 UI 已完成集成。TV-only 的 schema_version 为实验格式，不作为产品格式。

本增补目标是通过单一 export_records 调用收集多个独立业务根，并沿一份嵌套 JSON 文件进入现有 Route B。它不新增业务需求、公开 Tool、Odoo 模型、Excel 生产器或业务计算器。

### 21.2 统一查询计划与向后兼容

仍复用唯一 Office Tool 和 office.action=export_records，不新增 Tool 或 action。Tool 请求中的多根查询属性统一称为 sources[]；数据文件 envelope 内的根数组统一称为 roots[]。新增可空 sources 属性。action 是显式权威路由：仅 action=export_records 进入数据收集；action=edit 或其他既有 action 即使带有全部可空 M3 导出属性，也继续走原 M2 分发，不得触发 Collector、要求 tables 计划或改道。当前 Provider Tool Schema 将这些导出参数列为 required，因此 Tool Calling 请求需提供对应属性：旧格式用 source_query 对象、原 collections、sources=null；多根格式用 source_query=null、collections=[]、sources 数组。Tool Execute 对历史直调中缺失 sources 的调用按 null 兼容。请求只允许一种查询表示：

- 旧格式：source_query 加顶层 collections。继续接受原调用，不要求旧 Agent 补充多根参数。
- 多根格式：sources 至少含两个 root plan；每项包含唯一 key、source_query 和该根自己的 collections。每个 root 独立拥有 model、Domain、fields、order 及关系图。多根请求将 source_query 设为 null、顶层 collections 设为空数组；Provider Schema 将 sources 定义为必需但可空，旧请求发送 null。
- 两种格式不得混用。重复 root key、无效 source ref、缺字段或关系引用不成立时，在业务记录读取前使用现有 export 失败语义返回；不新增错误码。
- 旧格式进入同一 Collector 主流程前规范化为一个 root plan。之后不再保留旧 Collector、新 Collector 两套实现，也不为单根、多个根分别构造 Provider 文件。

多根表仍属于一个 workbook output plan。为在不让本地程序规划业务计算的前提下记录数据依赖，扩展 tables 项：

- 旧单根 source/source_field 继续接受。
- 多根表通过 source_nodes[] 声明使用的 root_key + node_key（root 或关系 edge）；此字段不替代 Tool 顶层的 sources[] 根查询计划。
- 多根列的 source_refs[] 使用 root_key + node_key + field 标明原始字段依赖；旧 source_field 与新 source_refs 不在同一列混用。
- Collector 只校验 source reference 指向已选择的根/edge/字段。Hosted CI 负责不同 roots 的关联、分组、汇总、分析和工作簿生产；Collector 不执行 join 或业务计算。

计划引用定义的数据依赖，不代表程序替 Agent 选模型、字段、业务范围或关系。每个 root 仍依据 discover/describe 和合法查询结果由 Agent 规划，关系边仍按 CC-M3-05 的 Registry 校验与拓扑规则执行。

### 21.3 一个 canonical 多根 envelope

产品 JSON schema_version 定为 office.export.multi_root_dataset.v1。Collector 将 roots、关系 metadata 和唯一 workbook tables plan 组装并只序列化一次：

    {
      "schema_version": "office.export.multi_root_dataset.v1",
      "roots": [
        {
          "key": "incoming",
          "root": {
            "model": "x.incoming",
            "fields": ["name"],
            "record_count": 1,
            "records": [{
              "id": 10,
              "fields": {"name": "A"},
              "relations": {"items": [{"id": 11, "fields": {"amount": 2}, "relations": {}}]}
            }]
          },
          "relations": [{
            "key": "items",
            "parent_key": "root",
            "relation_field": "item_ids",
            "relation_type": "one2many",
            "relation_model": "x.incoming.item",
            "inverse_field": "incoming_id",
            "fields": ["amount"],
            "record_count": 1,
            "pair_count": 1
          }]
        },
        {
          "key": "outgoing",
          "root": {"model": "x.outgoing", "fields": [], "record_count": 0, "records": []},
          "relations": []
        }
      ],
      "tables": [],
      "verification_profile": "grouped_aggregate"
    }

每个根按自己的 query 独立排序、分页和关系收集；所有查询继续共用当前用户 ORM 环境与同一 Odoo transaction/read view。每根 relation edge key 在该根内唯一，跨根引用使用 root_key + edge key。节点形状沿用 {id, fields, relations}，Many2one 为单节点或 null，x2many 为数组或空数组。每条业务记录及嵌套关系只存一份根中心结构；不得再输出 flat records、pairs、root payload 副本或 per-root 文件。旧单根调用也由 Collector 包装为 roots 数组的一项并生成同一产品格式。

Collector 是唯一数据读取、关系组装和 JSON 序列化者。Data Handoff 只核对整份 payload 的长度/SHA，并将完全相同的 bytes 放入唯一 dataset.json。Responses Adapter 继续走 input_files → Files API → container.file_ids。Adapter instruction 只描述任务和文件引用，不复制完整结构化业务数据。

### 21.4 Receipt v5、资源预算与来源身份

沿用现有 office.workbook.version.data_integrity_receipt_json 存储字段，不加模型或状态。新增导出写 office.data-handoff-receipt.v5；旧 v4 receipt 保持原文、无迁移，可继续读取。

v5 的 source 层记录整体规范计划 SHA、roots 数、根记录总数、关系记录/配对累计数及既有 security scope 摘要。逐根记录 root_key、model、root query/plan SHA、page count、可见 record_count、root identity digest；逐 edge 记录 key、parent_key、relation metadata、unique child count、pair count、identity digest 和 pair digest。handoff 只记录一份 envelope 的 schema、payload/file bytes 与 SHA、Provider input/instruction 摘要、累计记录数。workbook 保留现有输出 SHA、版本绑定、验证结果和验证范围字段，不新增验证类别。

来源身份采用复合 key，避免不同模型或 root 使用相同整数 ID 时误配：

- root identity: (root_key, model, record_id)
- relation identity: (root_key, edge_key, relation_model, child_id)
- parent-child pair: (root_key, edge_key, parent_model, parent_id, relation_model, child_id)
- record-projection workbook row: (root_key, node_key, model, record_id)，关系行还绑定直接 parent identity。

摘要输入使用以上复合身份的规范序列化及稳定排序。总 record_count 按每个 root 的记录数加每个 root/edge 的 unique child count 累加；pair_count 单独累计，shared child 的多条关系不可被合并抹去。

仅对可直接追溯到源记录的 record_projection 行，使用隐藏列 __office_root_key、__office_node_key、__office_record_id 和（关系行）__office_parent_id 表达复合来源身份；保留现有 record/parent identity 列语义。跨根 grouped_aggregate、semantic_transform 或其他无法逐行追溯的结果，不强制添加来源身份列，不构造虚假身份。单根历史投影工作簿缺少 root/node key 时，仅在 envelope 和 receipt 唯一确定一个来源时，允许将唯一来源作为隐式 key。多根绝不只按 record_id 匹配。输出验证器仅扩展现有来源身份解析及适用的客观投影核对，不重新规划业务、不计算跨根聚合或语义结果、不生成或编辑 Excel。跨根聚合由 Hosted CI 生成，测试期由独立 Oracle 核对；生产侧沿用既有验证语义与用户确认，不引入新门禁。

资源上限按一次完整 export 累计，不能对每个 root 重置或乘以 root 数。以当前代码的页长默认 100、最大页长 500、root 读取上限 25,000、relation 预算 50,000、每次 read pages 上限 1,000、单一 dataset handoff 1,000,000 bytes 作为核对基线。Collector 应保留每根/每 edge 的分页事实，同时在整个请求累计现有 root、relation、handoff、Provider input、wall-clock 及输出资源预算。超限使用现有失败行为，不静默截断、不转成零结果、不产生伪完整数据；不提高现有值、不增设多根专用配置或业务门禁。CC 实施开始时核对实际代码与部署配置；上列值如已有变化，以审阅后的当前实现为准并记录，不默默改变。

### 21.5 组件数据流及生命周期边界

Agent → office.export_records（单根或多根计划）→ Dataset Collector（每根独立 ORM 查询与完整分页、各自关系收集、聚合预算、复合身份）→ 一次 canonical roots envelope 序列化 → Data Handoff 校验并原样提供一个 dataset.json → 既有 Responses Adapter / Hosted CI → 既有 workbook verification 和 receipt → Candidate。

Collector 只做确定性读取和关系树结构组装；Hosted CI 完成跨根业务计算、汇总、分析及 Excel 生产。M2 Route B 的文件输入/输出和下载机制不变。Candidate、Accept/Reject、Current、Finalize、版本、附件、SHA 和用户确认门禁全部保持原样；M3 数据 export 不使用 M2 fileless create 的直接 Current 例外。

receipt 的 source completeness 表示已声明计划范围内的数据获取与文件传递事实，不表示 Agent 选对业务范围或跨根业务计算正确，也不承诺 Accept 时数据仍是最新。Freshness 继续沿用现有语义。

### 21.6 验收要求及 HVR 归属

CC-M3-06 自动化与组件测试须覆盖以下内容：

1. Tool Schema 接受多根并保持旧单根输入调用兼容；混合、重复 key、非法 source references 在 ORM 业务读取前拒绝。显式 action=edit 且含 sources=null 等可空导出属性仍走 M2 原路由；保留 HVR-04 路由回归。
2. 两个以上不同模型 roots，各自 Domain/order/page 独立正确；空根、跨页和 ID 重叠均不丢失、不串根。
3. 每根有不同的多层 Many2one、One2many、Many2many 组合；独立 ORM Oracle 核对每根、每 edge、child identities 与 parent-child pairs。
4. 所有根和唯一表计划只生成一份 canonical envelope、一个 dataset.json 和一次现有 CI 文件挂载；payload SHA/bytes 与 Provider 实际输入一致，无 flat duplicate、无完整 records in input_text。
5. receipt v5 逐根/逐 edge 和累计值可核对，source identity digest 使用复合 key；历史 receipt v4 不迁移并保持可读。
6. 验证器对可直接追溯的 projection 行识别重叠 numeric IDs 的复合来源，验证单根旧 identity 兼容；聚合行不强制身份列、不构造虚假身份，且不在运行时计算多根业务汇总。
7. 在单个 root 未超限而总 roots 超限的测试中，整个 export 按现有预算失败；权限、M2 Route B、单根 M3、Candidate 生命周期的受影响回归通过。
8. 使用合成业务记录，经正式 Office Tool、真实 Provider 和 Hosted CI 完成组件级文件读取/生成；保存请求、CI 调用、输入 SHA、输出、token、调用次数、耗时及独立 Oracle 证据。真实 Provider 组件集成不是 Agent HVR。

HVR-06 的完整自然语言、真实 UI、真实 Provider、业务结果 Oracle、Candidate → 用户 Accept/Reject → Current → Finalize 和下载验收归既有 CC-M4-05；CC-M3-06 不代跑 HVR、不关闭 CC-M4-05。多根 TV 已被负责人接受，不在 CC-M3-06 重做同路线 A/B 或 HVR-06 独立 TV。

### 21.7 设计状态与实施授权

本设计保留用户已批准的技术路线和 M2/M3 冻结行为。TDD-M3-006 已冻结 sources[] 请求、roots[] envelope、receipt v5、适用范围受限的复合来源身份、请求级预算累计及验收契约；CC-M3-06 已关闭。既有 OPEN 状态按原证据继承，不因本增补转为通过。本版 CC-M3-07 范围及授权边界见 §22 与 TDD-M3-007。




## §22 表级行粒度、执行证据与关系规划（v0.11 冻结增补）

本节是对 v0.10 冻结多根契约的版本化设计增补。v0.10 原文及 CC-M3-06 的关闭记录保留为历史基线。本节冻结输出表来源身份表达、Hosted CI 证据及 indeterminate 状态留存；Agent 关系探索候选未采纳，相关能力缺口保持 OPEN，不属于已确认实现方案。本节不改变 Collector、roots[] JSON envelope、Route B、Candidate/Accept/Reject/Current/Finalize 生命周期，不增加 Tool、模型、业务限制或验证器业务判断能力。

### 22.1 三种来源概念及表级行粒度

沿用现有字段并明确各自语义：

| 契约 | 含义 | 不表示 |
|---|---|---|
| table.source_nodes[] | 本表依赖的一个或多个根/关系节点，供数据依赖和范围描述使用 | 不单独决定输出行代表哪个来源记录 |
| column.source_refs[] | 输出列直接引用的来源字段及其根/节点 | 不决定表的行粒度，也不宣称业务计算正确 |
| table.row_source | 对可直接追溯投影表，声明定义每一输出行粒度的单个 root_key + node_key | 不替代数据依赖，不用于为聚合行构造伪来源身份 |

row_source 对象只引用本次已声明的根和关系节点。row_source=null 仅用于无法逐行追溯至单一来源记录的聚合或语义输出；不得将其解释为一个直接记录投影不需要来源身份。row_source 本身不增加本地 join、聚合、业务规则或输出生成能力。

### 22.2 Tool 请求与旧请求向后兼容

新请求表计划增加 row_source 属性，其值为来源引用对象或 null。若当前 Provider strict schema 要求所有属性出现在 required 中，则 Schema 中将 row_source 声明为必需但可空；新的 Agent 调用按新契约显式发送对象或 null。服务端解析必须区分属性缺失与显式 null。

兼容规则如下：

| 请求形态 | 解释和行为 |
|---|---|
| 旧请求缺少 row_source | 进入 v0.10 原投影/身份验证分支；旧单根和多根行为、身份列、数量、值及失败语义逐项保持，不推断 row_source，不把失败或证据不足转为成功 |
| 新请求含 row_source 对象 | 按对象指定的来源节点定义直接投影行粒度，并沿现有来源身份规则验证 |
| 新请求显式 row_source=null | 表示该输出没有单一来源行粒度，适用于不可逐行追溯的聚合/语义输出；不构造虚假记录身份 |

row_source 可空参数不得改变显式 action 路由；尤其 action=edit 继续由现有路由契约处理，不得被导出属性或其值改变。保留既有 HVR-04 action 路由回归测试。对任何旧调用，缺少 row_source 不等价于 null。

### 22.3 Handoff 的表级隐藏身份

Collector 继续生成唯一的 canonical roots[] JSON 和原有 receipt；Handoff 仍只校验并传递 Collector 生成的数据，不读取 ORM、不重组关系、不新增第二套文件路径。

对于新请求中 row_source 为对象的 record_projection 表，Handoff 指示 Hosted Code Interpreter 以该节点作为表的行粒度，并仅附加既有身份契约所需的隐藏来源身份列。多根继续使用既有 root/node/record 复合身份；关系节点投影继续保留现有 parent-child 身份语义。隐藏身份列不能作为可见业务列。

对于显式 row_source=null 的 grouped_aggregate、semantic_transform 或其他不可逐行追溯输出，不生成任何虚假来源身份。对于没有 row_source 属性的旧请求，Handoff 必须原样使用 v0.10 既有规则，包括旧单根/多根身份列适用条件；不得按新字段重新推断。

### 22.4 Verifier 边界及验证结果

Verifier 只使用声明的 row_source 和现有 Collector 数据，实施客观的来源身份与直接字段投影核对：

- 对可追溯投影，核对适用的来源记录数量、复合身份唯一性、缺失/多余/重复身份及直接字段值；对关系投影沿已声明关系边核对现有父子身份。
- 多列引用的来源可不同于 row_source；仅在已声明来源依赖边上为证明直接来源字段值所必需时读取其事实，不因此实现通用业务 join 规划。
- 对不可逐行追溯输出，不要求来源身份列，不虚构身份，不重新解释业务意图，不本地重算跨根聚合或 Excel 公式。
- 对旧请求缺少 row_source，调用现有 v0.10 投影/身份语义。不得降低旧请求的完整性标准，也不得以“兼容”为由豁免已有检查。
- 现有验证结果语义继续适用：证据足够且检查通过时为 VERIFIED；有客观差异时为 MISMATCH；缺少客观证据时为 INSUFFICIENT_EVIDENCE。该增补不新增公开状态或错误码。

### 22.5 Hosted Code Interpreter 执行审计

复用现有受限 Provider request audit / allowlist 机制，仅在批准的本地开发测试中记录一次调用链的关联标识和必要执行证据：Thread、Provider request/response、tool call、Files/Container 及 CI 执行标识、请求输入文件引用、执行状态、使用量/耗时、执行代码或受限代码摘要、输出文件引用及清理结果。审计记录须能确认执行了何种代码、是否成功以及输出是否返回。

不得记录 API Key、Authorization Header 或其他凭据；不得把完整业务 dataset.json 或 Candidate XLSX 字节复制进 audit。需要保存执行代码时，置于仅测试人员可读的受限证据文件，并限制权限。审计入口不向普通业务用户开放，不改变正常 Provider/Hosted CI 行为。已成功或失败的 CI 调用均可关联；不以当前无法复现的历史 v1474 执行状态替代实际审计证据。

### 22.6 indeterminate 结果的最小持久化

复用 M2 已有版本字段及写入服务，不增新状态、模型或表：已知时持久化 provider_response_id、provider_tool_call_id、provider_file_id、provider_usage_json、provider_cleanup_state 与 error_code。发生 indeterminate 时保留版本记录及已知的脱敏 Provider 元数据，记录 outcome unknown/cleanup 状态；不得生成 Candidate 附件或成功 SHA，不推进 Current，不自动重复 Provider 请求。

若某项标识或使用量在异常点尚未知，保存其实际不可得状态，不制造占位值冒充证据。事务/错误处理须确保已知字段不会仅因后续响应读取或清理异常而丢失。该设计不改变 Candidate 状态机、清理授权或用户确认。

### 22.7 Agent 关系探索候选评估与 OPEN 项

TV-M3-REL-EMPTY-01 的首轮和本次 A/B 盲测证据均保留原始结果。本次主实验以 A/B 各三个独立 Thread 进行，包含入库三层关系与出库直接关系两种结构。两组综合结果均为 1/3；入库样本字段为空后的相关关系续探均为 0/2。B 组一例未保持项目范围，故该次失败不满足有效数据计划要求。主实验没有 Provider 超时干扰。

结论：整合式数据依赖探索指引不采纳为正式 Agent 指引，不纳入 CC-M3-07，也不以追加同类 Prompt 文本作为已验证修复。该能力问题仍为 OPEN：Agent 有时在候选字段实际为空后未继续验证已描述的相关关系。现有证据证明了测试场景中的 Agent 规划失败，但不足以确定可行的通用修复方案。不得把失败归类为 Retriever/Collector 缺陷，亦不得宣称能力已解决。

A/B 主实验及 Oracle 证据见 `docs/verification/TV_M4_Relationship_Exploration_AB_20261201.md`；受限原始审计、Oracle 摘要与 manifest 位于 `docs/verification/evidence/TV_M4_Relationship_Exploration_AB_OracleClear_20261201/`。此前两个 Thread 的 TV-M3-REL-EMPTY-01 报告及失败状态不被本 A/B TV 覆盖。

该 OPEN 不改变当前已批准的数据工具职责：Retriever 负责发现、描述与有界只读样本探索；最终完整读取和关系组装仍由 Collector 按 Agent 提交的明确计划执行。它也不授权新增关系遍历、业务映射、服务端补全或新的阻断门禁。未来若有新的通用候选方案，应先单独提出并取得 TV 证据，再决定是否修订 Agent 指引或新增 CC。

### 22.8 CC-M3-07 设计验收范围与未解决事项

CC-M3-07 v0.2 的组件验收范围如下；本表是设计契约，不代表测试已经执行：

1. 新 Schema 支持 row_source 对象/null，执行层区分属性缺失；缺省旧请求沿用 v0.10 行为。
2. 直接根投影、关系节点投影、不可追溯聚合及显式 null 的 Handoff/Verifier 客观行为有自动化覆盖。
3. 新属性不改变 action=edit 路由，保留 HVR-04 路由回归。
4. 受限 Hosted CI audit 可关联 Provider/CI 调用、执行状态、使用量/耗时、代码或摘要和输出引用；不记录凭据或完整文件字节。
5. indeterminate 故障分支持久化当时可得元数据，不推进 Candidate/Current，不自动重放。
6. 执行受影响的 M2/M3 自动化和组件集成回归；真实 UI 业务验收仍属于 CC-M4-05。

以下事项不在本 CC 验收范围：Agent 空字段后的关系续探能力。该问题在本次 A/B TV 中未通过，候选指引未采纳，故不设置为 CC-M3-07 必须测试或实现内容；状态继续 OPEN，不代表功能通过或已豁免。该 OPEN 与表级 row_source、Handoff/Verifier 对齐、Hosted CI audit 和 indeterminate 设计相互独立。

所有 CC-M3-07 测试在实施前状态均为 NOT RUN。TDD v0.11 冻结不表示测试通过，也不构成实施授权。


### 22.9 Office Engine Design Constitution v1.1 检查

| 原则 | 本次设计检查 |
|---|---|
| P01 | 表级来源身份和执行证据服务于可追溯文件交付；Agent 关系探索 OPEN 如实保留，不以技术完成度代替用户任务结果。 |
| P02 | 不改变用户当前指令的优先级，不加入覆盖用户要求的默认行为。 |
| P03 | 保留既有 Accept/Reject/Finalize 用户决定权；验证结果和执行状态不替用户作业务选择。 |
| P04 | Verifier 仅核对客观来源身份与直接字段投影；CI audit 限定于受控开发测试，不叠加业务语义阻断。 |
| P05 | 不新增业务限制、模型或业务审批；旧调用保持原完整性结果语义。 |
| P06 | CI 调试证据仅进入受限工程记录，不作为业务答复内容。 |
| P07 | 本地执行确定性收集/身份核对，Hosted CI 负责工作簿内容及业务计算；未引入第二个 Excel 生产器。 |
| P08 | 关系指引候选先经真实 Provider A/B TV；因结果无改善且出现范围偏离而不采纳，未以未验证 Prompt 增量进入设计。 |
| P09 | 将失败判断为未解决的 Agent 规划能力问题，拒绝用无效的局部 Prompt 叠加维持方案；后续候选须先验证再决定。 |



## 23 原始上传模板与 Odoo 数据收集集成（CC-M4-08）

**状态：FROZEN — 负责人批准并授权实施，2026-12-03。** 本节是 v0.11 冻结基线的最小增补；不改写前序条款或历史验收记录。

### 23.1 工作簿来源契约

现有单一 `office` Tool 的显式 `action` 决定路由。`action=export_records` 的 `workbook_source` 支持 `new`、`current` 和新增的 `upload`：

- `new` 沿用空白载体/fileless 入口；`current` 仍要求当前 Thread 中已接受且版本化的 Current。
- `upload` 复用 M2 `_resolve_initial_source()` / `_initial_session()` 解析当前 Thread、当前用户可读的最新有效私有 XLSX 原始上传。它不要求先把模板另行 Accept 为 Current，也不建立附件选择机制。
- `action=edit` 继续表示 M2 上传或 Accepted Current 工作簿编辑；可消费现有同轮 Retriever 上下文，但不执行 M3 完整 Collector 数据集收集。需要完整 Odoo 数据集计划时，Agent 选择 `action=export_records` 并显式选择来源。
- 只有显式 `action=export_records` 才进入 Collector。可空 export 属性不得改变 `edit` 或其他 action；M2 旧 Tool 调用、M3 `new/current` 调用保持兼容。

### 23.2 数据交付与 Candidate

Collector 仍按既定计划获取完整授权数据并输出单份嵌套 `dataset.json`。Hosted CI 同时读取原始 XLSX 模板和该数据文件；业务计算及工作簿内容生产仍由 Hosted CI 完成。本地不把完整 JSON 复制到 `input_text`，不生成或修改 Excel 内容。

对于 `upload` 输出，M3 复用 M2 uploaded Session 与 `register_initial_candidate()` 语义：`version_kind=initial`、无 Accepted Parent，Candidate 的输入附件和输入 SHA 指向原始上传，输出附件及 SHA 指向实际 Provider 输出。候选生成不改变 Accept/Reject、Current、Finalize 时机或权限门禁；不登记为 fileless create，也不自动 Accept。

### 23.3 Tool Schema / Prompt 语义

M2 与 M3 的 Office Tool 描述及 Agent 指引统一以下语义：

1. 空白工作簿且无数据收集：`create`。
2. 对已上传模板或 Accepted Current 进行无需完整 Odoo 数据集收集的编辑：`edit`；同轮 Retriever 小结果可继续按已有能力附加。
3. 需要 Collector 完整收集 Odoo 数据并生成工作簿：`export_records`；根据任务使用 `new`、`current` 或 `upload`。用户上传模板并要求 Odoo 全量/计划数据时，明确使用 `export_records + workbook_source="upload"`。

Tool Schema 将 `upload` 限定为 export 来源值；执行分发只看 `action`。不存在新增本地路由器、依赖可空参数的隐式改道或用户未请求的来源变更。

### 23.4 验收边界

CC-M4-08 通过自动化回归及一次真实 Provider + Hosted CI 组件集成，覆盖 Schema、上传模板解析、真实 Collector、模板与 dataset 文件 handoff、Hosted CI 输出、initial Candidate 及 SHA。随后在 CC-M4-05 中继续原始 HVR-07 UI 验收；组件集成不得替代业务 Oracle、Candidate 审核、Accept/Finalize 或真实文件下载验收。
