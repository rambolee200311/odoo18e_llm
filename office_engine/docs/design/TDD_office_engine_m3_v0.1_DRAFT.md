<!--
Template source: office_engine/docs/skill/odoo-project-workflow/references/templates/Designing/TDD模板.md
Template version/status: v1.0.0 Frozen; template-sync check PASS on 2026-11-13
Engineering-guideline sync check: PASS on 2026-11-13
This document is a project TDD draft, not the frozen organization template.
-->

# Office Engine M3 技术详细设计（TDD Draft）

| 项目 | 内容 |
|---|---|
| 文档编号 | TDD-OFFICE-ENGINE-M3 |
| 版本 | v0.1 Draft |
| 状态 | **DRAFT — 待评审；未冻结；不授权编码、数据库操作、Provider 调用、部署或发布** |
| 项目 | `odoo18e_llm` / `office_engine` |
| 编写日期 | 2026-11-13 |
| 技术负责人 | 待负责人评审时确认 |
| 上游业务基线 | M2 SRS v1.1.0 Frozen，仅作为 M2 兼容约束；M3 专属 SRS 尚未提供 |
| 上游技术基线 | M2 TDD v2.1.0 Frozen，连同有效的 v2.1.1 工具边界修订、v2.1.2 CC-09 as-built amendment；详见 §0.2 |
| 技术验证输入 | Registry Discovery TV、Silent Retrieval TV、Retriever 查询能力只读检查；状态和限制见 §0.2 |

> 本稿只定义建议的 M3 技术契约。负责人评审、M3 SRS 对齐和本稿冻结之前，任何条款都不能被下游 CC 当作已批准实现基线。

---

## 0 文档说明

### 0.1 文档定位

本 TDD Draft 定义 M3 的技术架构、工具契约、数据收集完整性、Office 文件生命周期、消息可见性、安全、验证和后续实施边界。M3 的核心技术目标是：Agent 理解用户意图并决定模型、字段、domain 和表结构；服务端确定性收集其有权读取的完整结果、验证身份及写入行数，再沿用 Office Candidate 生命周期生成和交付 XLSX。

本稿依据负责人本轮指令起草，不替代或改写既有 SRS。特别是“全部匹配记录必须完整导出”属于本轮明确提出的 M3 需求输入，但尚无独立、冻结的 M3 SRS 条目；M3 SRS 基线是冻结前置条件。

### 0.2 上游基线与证据

| 输入 | 当前状态 | 本稿采用方式 / 边界 |
|---|---|---|
| `docs/requirement/SRS_office_engine_m2_ai_mapping_v1.1.0.md` | Frozen v1.1.0；仅覆盖 M2 | Candidate、用户决策、数据刷新、预览新鲜度等既有语义继续适用；不能充当 M3 全量导出需求基线 |
| `docs/design/TDD_office_engine_m2_v2.1.0_LLM_Native.md` | Frozen | 保留唯一 `office` 生命周期入口、Retriever 分离、当前用户权限、Candidate/Accept/Reject/Finalize 与现有版本门 |
| `docs/design/TDD_office_engine_m2_v2.1.1_CC07_ToolBoundary_Amendment.md` | 已批准的工具边界修订 | 保留 `odoo_record_retriever` 与 `office` 两个现有公开工具；不得新增第三个公开工具 |
| `docs/design/TDD_office_engine_m2_v2.1.2_CC09_Fileless_Create_AsBuilt_Amendment.md` | Frozen as-built amendment | 原有无源 `office(action="create")` 直达 V1 的窄例外保持原状；M3 数据导出不继承该直达 V1 例外 |
| Registry Discovery TV | Draft 报告；3 个隔离用例通过；无真实 Provider 回合 | 下游继承、单工具 Schema / dispatch、`discover/describe/search` 和权限边界可行；没有证明模型会自主选对操作；暴露模型元数据范围仍是 TDD 决策 |
| Silent Retrieval TV | **NOT VERIFIED（完整目标）** | GPT-5 Office 非流式的 Mock 工具回合验证了 SSE / Discuss 隐藏和审计保留；Odoo Bus 显式订阅路径未验证；流式工具调用续接未通过 |
| Retriever 查询能力只读检查 | 源码及现有测试审查；未运行本次测试 | 已有 1–500 单页 limit、offset、可选分页；默认不返回分页信息；空 order 不保证 ID 稳定排序；domain Schema 未表达 `in` 列表；错误只有通用 status/error |
| M3 专属 SRS / DDD | 未在项目中找到 | SRS 缺失是 TDD 冻结和首个 CC 的阻断项；目前不为 M3 虚构 DDD 聚合或 SRS 编号 |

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

| 本 TDD Draft 回答 | 不在本稿内作出 |
|---|---|
| 下游扩展点、Schema、分页 / 关联 / 错误契约、全量数据交接、文件完整性与消息可见性方案 | M3 业务需求是否获批、全量范围的业务定义和用户角色授权；由 M3 SRS 明确 |
| M2 Candidate、Current、Accept、Reject、Finalize 的 M3 接入方式 | 自然语言字段选择一定正确，或文件内容满足所有业务语义 |
| 只读 ORM 权限、限制、错误分类、资源上限策略 | 生产环境配置、真实 Provider 使用授权、具体上线 / 回滚执行命令 |
| 自动化测试与真实 Agent UI HVR 设计 | 本次执行 Provider、HVR、真实数据库读写、安装升级或发布 |

### 0.4 内容分类

| 类别 | 本稿用法 |
|---|---|
| ① 工程强制标准 | 不绕过 ACL / Record Rules / 字段权限；工具成功不等于文件完整；不完整文件不得标为完整结果；Candidate 未 Accept 不得推进 Current；静默不得删除审计或工具上下文 |
| ② 待基线化变量 | 当前部署 Python / PostgreSQL 精确版本、M3 总记录 / 关系行 / 字节预算、discover / describe 的分页上限、Odoo UI 验收环境和真实 Provider 配置 |
| ③ 项目决策 | 采用同步确定性收集、只增加一个 `office` action、M3 数据导出采用本地 XLSX writer、以既有 `office.workbook.version` 存储紧凑完整性凭据；具体 TD 见附录 B |

所有待测假设、未选定上限和未验证路径均用 **OPEN / NOT VERIFIED** 标示，不把 Draft 决策写成已获批或已通过。

### 0.5 冻结与变更规则

当前状态是 Draft。冻结前必须：取得 M3 SRS 基线或负责人批准的业务基线裁定；关闭 §20 的冻结阻断项；完成人工评审并按项目流程批准；建立并基线化 Implementation Plan。冻结前不创建 CC、不编码。冻结后不覆盖历史版本；技术变化升级 TDD 版本。任何改变 M2 已冻结业务语义或用户确认门禁的提案，必须退回对应上游审批。

### 0.6 编号规则

本稿使用 `M3-REQ-*` 标识本轮负责人提供的 Draft 需求输入；这不是 SRS 编号。使用 `T-*` 标识实现门禁，`API-*` 标识工具 / 内部报文，`ERR-*` 标识错误，`TEST-*` 标识拟议验证，`TD-*` 标识项目设计决策。冻结前由 SRS 负责人建立正式追溯编号。

### 0.7 规范措辞

“必须 / 不得”表示本稿建议的实现硬门；“应”表示原则要求；“必须评估 / OPEN”表示仍需负责人在冻结前作出可追溯决策。Draft 的规范语句在冻结前不授权实施。

### 0.8 单一事实来源（SSOT）

| 事实 | 唯一定义章节 |
|---|---|
| Registry / Retriever JSON 与 Schema | §5 |
| 数据发现、收集、写表及 Candidate 流程 | §6 |
| 版本和导出技术状态 | §9 |
| 并发和数据变化边界 | §10 |
| 错误码 | §11 |
| ACL / Bus / 静默边界 | §12 |
| Candidate 数据完整性凭据 | §3、§5.3、§6、§15 |
| 实施门禁 | §18 |

---

## 1 技术上下文与基线

### 1.1 技术栈

| 层次 | 选型 | 版本 / 状态 | 说明 |
|---|---|---|---|
| Odoo / ORM | Odoo | 18.0（项目基线） | Odoo Registry、`fields_get()`、ORM `search_read/search_count` |
| 语言 | Python | 实施记录中的 Odoo 18 环境为 Python 3.11.9；当前运行实例未核验 | CC-05 记录不能替代 M3 部署环境核对 |
| 数据库 | PostgreSQL | 当前具体版本未核验 | 业务数据只经 ORM；不定义自建 SQL 查询 |
| XLSX | Python `openpyxl`，已由 `office_core` 使用 | 项目依赖锁版本待 Implementation Plan 确认 | 仅用于确定性写表与回读验证；不执行模型生成 Python |
| Agent / 消息 | 现有 `odoo-llm` + M2 `office` | 保持兼容 | M3 只在下游 addon 继承 / 扩展 |
| 队列 / 缓存 | 不引入 | 同步有界操作 | 超限时失败关闭或走明确的部分结果决策，不静默截断 |

### 1.2 模块依赖与扩展关系

拟新增 `office_engine_m3` Odoo addon，依赖 `office_engine_m2` 及其既有依赖；实现只扩展下游 `llm.tool`、`office` action、`mail.message` 与 `office.workbook.version`。不编辑 `odoo-llm` 上游，不注册公开 Registry / Batch Query Tool，不新增第二套 Candidate / Current / Version 服务。

`office_engine_m3` 是否应单独 addon 仍需在 Implementation Plan 核对 addon 载入顺序、已有 module dependencies 和升级路径。若同一效果必须修改 M2 核心才能完成，须先回到 TDD 做偏移评审；不得在 CC 中静默改写 M2。

### 1.3 非功能约束

| 项 | M3 Draft 设计 |
|---|---|
| 单页读取 | 复用 Retriever `limit` 1–500；自动 collector 每页最多 500 条 |
| 总量 / 字节 / 关系行 / 墙钟时间 | **OPEN-01**：冻结前通过隔离运行基准测试确定配置名与上限；没有实测前不得声称支持无限数据规模 |
| 全量完整性 | M3-REQ-03：页循环由服务端执行；完成计数、ID、父子关联、输出行数核对前不得创建“完整” Candidate |
| 外部数据传输 | 导出完整数据集只在本地 ORM / writer 流动，不把完整结果拼进 LLM 上下文或 Provider prompt；遵循现有 Agent 使用及数据外发授权 |
| UX 等待时间 | 同步在 §1.3 有界预算内执行；预算外不截断、不后台悄悄继续，明确返回阻断 / 超限结果 |
| 并发变化 | 分页不是 DB snapshot；检测到 count / identity / value digest 漂移时不得按完整结果交付；边界见 §10 |

---

## 2 模块目录结构（提案）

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
│   ├── dataset_collector.py        # 调用绑定 Retriever、分页和关系分组
│   ├── xlsx_export.py              # 有界、确定性表格写入及回读验证
│   └── retriever_visibility.py     # SSE / Bus / Discuss 可见性判定
├── security/                       # 仅在版本凭据字段需要时最小 ACL 扩展
└── tests/                          # TransactionCase、消息链路、集成与 HVR 支撑
```

目录是建议结构，不要求为每个函数保留单独服务层。上述服务不是新的公开 Tool；`dataset_collector` 只负责可靠页收集，不缓存 Odoo 数据、不允许任意模型代码执行。若 M2 已有方法提供同等能力，实施优先复用，不复制实现。

---

## 3 ORM 模型与持久化设计

### 3.1 模型映射

| 对象 | 现有 / 提议 ORM 模型 | M3 用途 |
|---|---|---|
| Agent 工具记录 | `llm.tool` | 继续复用既有唯一 `odoo_record_retriever` 和 `office`；不创建 Registry / Batch 工具记录 |
| Discuss 消息 | `mail.message` | 增加静默成功 Retriever 消息标记；原始消息和 `body_json` 不删除 |
| Candidate / Version | `office.workbook.version` | 在现有版本 lineage 上记录紧凑的 data-integrity receipt；Candidate/Current 状态机不另建 |
| 导出数据集 | 不新增持久化模型 | 所有页只在一次 `office(action="export_records")` 服务调用的有界内存中收集；请求结束不保留完整记录副本 |

### 3.2 字段契约

| 模型.字段 | 类型 | 用途 | 约束 |
|---|---|---|---|
| `mail.message.llm_silent_retrieval` | Boolean, default false | 标记成功 Retriever 消息，只用于 Discuss / Bus / SSE 用户可见性 | 创建消息时分类；错误时必须清除标记并发布可见错误；不参与 LLM 上下文过滤 |
| `office.workbook.version.data_integrity_receipt_json` | Text, readonly, copy=False, nullable | Candidate 关联的完整性摘要 | 只能由既有版本服务受控写入；不含完整业务记录值；字段格式在 §5.3 固定 |

不新增数据集缓存表、Snapshot、CDC、业务模型字段或与具体订单 / 产品模型绑定的字段。为两字段提供兼容默认值；老版本记录默认 false / null，不回填虚构凭据。

### 3.3 方法契约

| 方法 / 边界 | 行为 | 事务 / 权限 |
|---|---|---|
| 继承 `llm.tool.odoo_record_retriever_execute()` | 按 `operation` 分发；无 operation 的既有 `search` 调 `super()` 并保留旧成功返回形状 | 当前 `env`，ORM 权限；不使用 `sudo()` |
| 内部 `_collect_export_dataset()` | 通过当前 Thread 已绑定 Retriever 的 `.execute()` 自动取页，分组关联行并返回内存数据与摘要 | 无独立 ACL 绕过；执行时逐页仍走 ORM 和既有 Tool 参数验证 |
| 既有 `office` 增加 `action="export_records"` | 接收 Agent 的 query / table plan，内部完成收集、确定性生成、回读与 Candidate 注册 | 复用 M2 Session、版本服务、Candidate / Accept / Reject / Finalize |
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

`discover` / `describe` 只暴露 Odoo Registry 元数据；`search` 只读业务记录。所有参数是不可信 Agent 输入。`operation` 缺失兼容只保证原有 `search` 请求；新增参数不得改变旧输入的授权语义。

#### API-OFFICE-EXPORT-001：既有 `office` Tool 的 `export_records` action

| 参数 | Schema / 语义 |
|---|---|
| `action` | 既有 `office` action 枚举新增 `export_records`；不得创建 `office_export` 等新 Tool |
| `source_query` | `{model, domain, fields, order?}`；不接收 Agent 控制的 `offset` / `limit` 循环；服务端负责完整分页 |
| `collections` | 可选数组，每项 `{key, relation_field, relation_model, inverse_field?, fields, order?}`；服务端使用 Registry 元数据校验关系类型 / comodel / inverse，并按父 ID 批量收集 |
| `tables` | 非空数组，每项 `{name, source: "root" \| collection_key, columns:[{label, source_field}]}`；列使用技术字段名和用户可见标题，不含 Excel 坐标、模板路径或业务模型分支 |
| `partial` | 默认 false；如用户明确选择部分结果，包含确定性边界及原因；参数本身不能代替绑定到用户消息的授权校验 |

服务端自动加上 `id` 与用于关联的父 ID 字段，不要求 LLM 记忆或拼接行数据。缺字段、非法关系、未授权字段或超限查询失败时，不创建“完整”Candidate。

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

匹配范围严格为运行 Registry 的 `_name` 与 `_description`；排序按技术模型名稳定排序。模型发现不检查业务模型 ACL，按已批准 TV 结论设计；字段描述使用当前用户 `fields_get()`，保留字段组过滤。发现结果分页以避免大型 Registry 响应无界。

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

字段条目只包含 `fields_get()` 对当前用户可见的字段，并按 Odoo 元数据输出技术名、`string` 标签、type、可用的 required / readonly / selection 值、关联模型；One2many 另返回可见的 `relation_field` 作为 `inverse_field`。Many2many 返回 comodel 与可得的 relation metadata；不伪造反向字段。Selection 的 key 与 label 分开返回。默认 `describe` 分页 200 个字段，最大单页 500；用户可请求字段子集。

#### 新版 `search` 分页响应

```json
{
  "status": "success",
  "operation": "search",
  "records": [{"id": 101, "billno": "OUT-101"}],
  "count": 148,
  "offset": 100,
  "limit": 100,
  "returned_count": 48,
  "has_more": false,
  "next_offset": null
}
```

`count` 始终是该用户、该公司上下文、该 domain 下 ORM 可见的匹配记录数；不是全库数。`returned_count = len(records)`。`next_offset = offset + returned_count` 仅在 `has_more=true` 时提供，否则为 null。空排序解析为 `id asc`；显式排序末尾追加 `id`（若排序中已经包含 ID 则不重复）。旧 operation 缺失时，成功响应仍保持旧 list 或 `{records,count,offset,limit,has_more}` 结构，不添加 M3 键。

#### API-EXPORT-RECEIPT-001：Candidate 完整性摘要

```json
{
  "schema_version": "office.data-integrity-receipt.v1",
  "completeness": "complete",
  "source_query_sha256": "<64 hex>",
  "root": {"model": "<technical model>", "expected_count": 148, "collected_count": 148, "identity_sha256": "<64 hex>"},
  "collections": [{"key": "<request alias>", "model": "<relation model>", "expected_count": 312, "collected_count": 312, "parent_child_sha256": "<64 hex>"}],
  "tables": [{"name": "<sheet>", "expected_rows": 148, "written_rows": 148, "identity_sha256": "<64 hex>"}],
  "duplicate_identity_count": 0,
  "missing_identity_count": 0,
  "query_started_at": "<UTC>",
  "query_completed_at": "<UTC>",
  "consistency": "rechecked",
  "output_sha256": "<64 hex>"
}
```

Receipt 只保存 query digest、字段 / 模型标识、行数、身份哈希、时间和验证状态；不得保存整份源数据、原始敏感 domain 值、密钥、Provider prompt 或完整业务记录。Partial Candidate 的 `completeness` 为 `partial`，并附 `expected_count`、`included_count`、边界和明确原因；不得标成 `complete`。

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

| 阶段 | 组件与行为 | 用户 / Agent 可见结果 |
|---|---|---|
| 业务理解 | Agent 从自然语言抽取筛选意图、选择字段、提出 domain、关系表和列标题 | 可澄清歧义；不得假装全库权限或字段权限 |
| 模型发现 | 现有 Retriever `discover` / `describe`；用 `_name` / `_description` 与 Registry 字段元数据 | 成功内部调用静默；错误可见 |
| 样本 / 精确查询 | 现有 Retriever `search`，按新 Schema 可分页并返回 count | LLM 可据限量结果确认字段含义；不得把 sample 当完整输出数据 |
| 完整导出入口 | Agent 调同一个 `office` Tool 的 `export_records`，提交 query plan 和 table plan，不提交多页行数据 | Tool 结果给出 Candidate、完整性摘要及需要的决策 |
| 确定性收集 | `dataset_collector` 通过 Thread 绑定 Retriever 的 `.execute()` 自动遍历所有页；对 root 和各关系独立收集 | 原始页不进入 Agent 的逐页拼接流程；每页作为内部 Tool execution evidence 记录在日志 / 调用链中，不发新公开 Tool |
| 关系分组 | `in` Domain 一次或有限分块取多父子记录；Many2one / One2many / Many2many 按父 ID 分组并校验 | 保留 `(parent_model,parent_id,child_model,child_id)`；无关联父行不丢失 |
| XLSX 输出 | 本地确定性 writer 根据 `tables` 和 source paths 创建表头和行，不调用模型生成 Python、不让 Provider 重排完整数据 | 返回真实 XLSX Candidate；数据集本身不回传 Provider |
| Candidate 核验 | 回读实际 XLSX，逐表核对标题、行数、源值规范化、身份与父子关系；写入 `data_integrity_receipt_json` 并绑定 output SHA | 只有完整性门通过才标 `complete`；业务语义仍由用户审阅 |
| 用户决策 | 复用 Candidate → Accept / Reject；Accept 前重读 source fingerprint，变化则阻止旧 Candidate 成 Current | Reject 不推进 Current；完整性验证不替代用户接受 |
| Finalize | 复用 M2 Finalize 交付 Accepted Current 的精确字节 | 不重跑查询或改变内容；只在附件实际交付后报告成功 |

M2 `office(action="create")` 的 CC-09 fileless direct-V1 例外只适用于其既有范围。`export_records` 必须产生可审阅 Candidate，不得通过 direct V1 绕过 Accept。

### 6.2 自动分页与完整性算法

服务端收集器输入是 Agent 提交且通过 Schema / ORM 再验证的 query plan。每个 root / relation plan 独立执行以下步骤：

1. 规范化查询；显式指定 order，缺省使用 `id asc`；把 `id` 和关系分组所需字段加入 projection。
2. 请求 `limit=min(configured_page_size,500)`、`offset=0`、`include_pagination=true`。
3. 固定第一响应的 `count`、model、domain digest、fields、order、limit。每页必须与请求 offset 一致，count / limit / scope digest 必须一致，returned_count 必须等于记录数组长度。
4. 以 `(model,id)` 保存顺序身份并建立 `seen` 集；跨页重复 ID 标记 drift / duplicate 并使本次 complete 验证失败，不只去重后假装成功。
5. 若 `has_more=true`，必须 `returned_count>0`、`next_offset=offset+returned_count` 且 offset 严格递增；否则终止并返回完整性错误，防止死循环。只有 `has_more=false` 才结束。
6. 结束时检查 `collected_count == first_page.count == last_page.count == unique_identity_count`。页间 count 改变、缺页、重复页、权限错误或异常都禁止创建完整 Candidate。
7. 对 root/relations 再执行一个只读核验 pass，计算 ordered identity 与规范化 source value digest；需与第一 pass 相同。此检查用于发现分页期间可观察到的数据变化，不构成数据库点时快照。
8. 确定性 writer 输出每个表。服务端回读文件后核对每个 sheet 的预期 / 实际行数、各行身份映射、Many2one 值和父子连接；所有缺失 / 重复身份均为失败。
9. 生成并绑定 receipt、Candidate output SHA 和版本幂等键。Candidate 写入成功不代表已 Accept；Finalize 只能取 Accepted Current。

新旧 `search` 调用兼容只影响单次返回形状；M3 全量导出强制走服务器端页循环。LLM 不负责分页 loop、拼接行数组、去重、判定 `has_more`、手动把 148 条记录传入 Office，也不能从一次 sample 调用声称已完整导出。

### 6.3 关联批量查询

关联处理只支持用户明确选择的直接关系字段，第一版单跳，不递归展开任意图：

| Odoo 关系 | 批量策略 | 身份 / 分组规则 |
|---|---|---|
| Many2one | Root 页保留关系 ID；对所有不同的 related IDs 使用 `id in [...]` 批量读取被选字段，若 ID 集超过单个 Domain operand 上限则按有界 chunk 批量读取 | 每条 root 映射到其 Many2one ID；不以 display label 作为唯一键 |
| One2many | 从可见 Registry metadata 获取 relation model / inverse field；用 `inverse_field in parent_ids` 批量查子行 | 子行必须返回 inverse Many2one ID；按 parent ID 分组；子行本身继续遵守 ACL / Record Rules |
| Many2many | Root 读取关系 ID 集并去重；一次或有限分块查询 union related IDs；按各 parent 原始关系 ID 集恢复关联 | 一条 related 记录可链接多个 parent；保留所有 parent-child pair，不仅按 child ID 去重 |

所有业务读取仍复用 Retriever 当前用户 ORM。列表值只用于标准 Odoo `in` domain；不新增公开 Batch Query Tool、不复制 ORM ACL 逻辑。执行批量查询的 chunk 数必须受 §1.3 上限约束；超过上限按超限 / 明确 partial 决策处理。

### 6.4 XLSX 写入及 Candidate 判定伪代码

```python
def export_records(thread, message, query_plan, table_plan, partial_authorization=None):
    session = require_current_owner_session(thread, message)
    plan = validate_against_retriever_schema_and_registry(query_plan, table_plan)
    dataset_a = collect_all_pages_via_bound_retriever(plan, max_page_size=500)
    dataset_b = collect_and_hash_again_via_bound_retriever(plan)
    if dataset_a.scope != dataset_b.scope or dataset_a.content_digest != dataset_b.content_digest:
        return blocked("DATA_CHANGED_DURING_READ")
    if dataset_a.exceeds_configured_budget:
        return partial_candidate_only_if_user_authorized_exact_scope(
            dataset_a, partial_authorization
        )
    workbook_bytes, row_identity_map = deterministic_xlsx_writer(dataset_a, table_plan)
    readback = verify_xlsx_rows_and_relations(workbook_bytes, dataset_a, row_identity_map)
    if not readback.complete or not readback.identity_match:
        return failed_without_candidate("OUTPUT_INCOMPLETE")
    candidate = register_initial_candidate_using_m2_version_service(
        session, workbook_bytes, receipt=readback.receipt
    )
    return candidate_result(candidate, readback.receipt)
```

此伪代码只描述边界，不批准具体版本服务调用；实施时须复用现有 `office.workbook.version` 受控入口及当前 Session 版本门。

### 6.5 部分结果、上限和失败关闭

- 若 collector 能准确知道总量且只因批准的总行 / 字节预算超过而无法全量处理，可以提供标为 `PARTIAL` 的 Candidate；其 receipt 必须列出可见总数、已纳入数、边界、未纳入数 / 未知数和原因。
- Agent 必须先向用户说明精确部分范围；用户须明确选择接受该部分结果。服务端把此用户消息、Thread、用户、query digest、included boundary、receipt 与 Candidate 绑定；普通 Accept 不可在用户未确认 partial 时推进其 Current。
- 如果因页缺失、计数漂移、关系查询失败、字段拒绝或输出回读失败导致 completeness 不确定，不能提供 `PARTIAL` Candidate；必须失败关闭并允许缩小 query / 重试。
- Partial Candidate 验证等级最多 `PARTIALLY_VERIFIED`；不得在聊天、文件名、sheet 标题、version metadata 或 Finalize 结果中称作完整导出。
- 配置项和值由 OPEN-01 确定；不得用 `limit=500` 作为总量上限，也不得把单页上限当作总结果量。所有超限均显式返回结果，不能只返回前 N 行。

---

## 7 外部服务 Adapter

M3 不新增 Provider Adapter。LLM 通过项目已配置的 Provider 理解用户、提出 query / table plan 并调用现有工具；Agent 的 Provider / Responses 路径仍受 M2 授权与当前开关控制。完整 ORM 数据集及其页数组不发送给 Provider；业务记录值只在 Agent 的独立 Retriever 结果中按当前 M2 外发规则处理，M3 export action 内部数据不注入 LLM。

| Adapter | M3 用途 | Timeout / Retry / Failure |
|---|---|---|
| 现有 LLM Provider / Responses Adapter | 自然语言解释及 Tool call；不是数据收集或 Excel 写入的可信执行器 | 复用 M2 timeout、授权、cleanup 与失败语义；不在本稿更改。未授权调用不触发 |
| Odoo ORM / Registry | 当前用户数据和元数据读取 | 无外部网络调用；ORM 异常按 §11 分类，业务权限由 ORM 决定 |
| 本地 XLSX writer / verifier | 确定性写入及实际文件回读 | 不访问外网；Office resource budget 控制；失败不注册可接受 Candidate |

不在 Odoo worker 中执行 LLM 生成的 Python，不让 Code Interpreter 接触 Odoo 凭据、ORM、数据库或本地路径。M3 Writer 是窄范围数据表写入，不取代 M2 通用 Route B 文件编辑能力。

---

## 8 执行方式、Worker 与可靠投递

### 8.1 同步 / 异步评估

M3 Draft 选择同步、有界工具调用：完整收集、两遍 drift 检查、XLSX 写入和回读都发生在一次 Office export action 中；全量结果不跨 Provider 轮次传递。理由是当前首次目标为受控办公数据导出、无 M3 性能基准、增加 Worker 会扩大状态与恢复面；此选择须按 OPEN-01 验证 Odoo 请求墙钟 / 内存上限。

超出已测总量 / 时间预算时立即失败关闭或走明确的部分结果确认。不在失败后自动排队、悄悄分批写多个候选或创建后台任务。若实测证明同步不能满足冻结 NFR，先修订 TDD 评估 Odoo 原生队列；本稿不预先引入。

### 8.2 Worker / Cron

不新增 Worker、Cron 或外部队列。M3 数据收集是只读；候选注册、Accept / Reject、Finalize 继续由现有 Office version service 管理。

### 8.3 可靠投递与幂等

Candidate 注册复用现有 version `idempotency_key` 与 `request_digest`；摘要必须覆盖 Thread / Session / user intent、query digest、字段、排序、关系计划、表计划和输入输出 SHA。重复 Tool call 可返回同一 Candidate 事实，不得生成重复 Current。Ambiguous Provider / 工具错误按 M2 status 处理，不盲目宣称已交付。

---

## 9 技术状态

业务流程状态沿用 M2；M3 只增加数据集验证事实，不将其混入 `office.workbook.version.state`。

| 数据完整性状态 | 条件 | Candidate / Current 影响 |
|---|---|---|
| `COLLECTING` | 页循环进行 | 不存在可下载 Candidate |
| `COMPLETE` | 所有页结束且 count / identity / relation / output 回读一致 | 可登记候选；仍等待用户 Accept |
| `PARTIAL` | 用户明确授权的受限结果；边界与遗漏信息可核对 | Candidate 标为 `PARTIALLY_VERIFIED`；须先有 partial 确认再 Accept |
| `BLOCKED` | ACL、字段组、Record Rule / 资源政策或技术预算禁止 | 不生成可接受 Candidate |
| `FAILED` | 数据漂移、查询异常、重复 / 缺失 ID、Writer / readback 不一致 | 不注册可接受 Candidate；Current 不变 |

`office.workbook.version.state` 继续使用 M2 的 Draft / Candidate / Accepted / Rejected / Finalized 实际映射，不新增另一套版本状态。技术收集状态记录在 receipt / result 中。

---

## 10 并发、事务与一致性

### 10.1 并发策略

- Retriever 页是独立 ORM 查询；M3 不承诺 PostgreSQL 点时快照，不锁业务源记录，也不修改 Odoo 业务记录。
- Query count、排序、每页 offset 和 ordered identity 必须固定；所有页 count 或 identity 发生可观察变化，或 double-pass 的值 digest 不同，则本轮不出完整 Candidate。
- Double-pass 是 drift 检测，不是隔离级别承诺；在检测完成之后仍可能发生数据变化。用户在 Accept 前，M3 按 M2 SRS 数据新鲜度要求重新检索并比对 receipt；变化时旧 Candidate 不得推进 Current，须刷新 Candidate / 再确认。
- Finalize 只交付已 Accept 的确切 Candidate/Current bytes，并按 M2 验证 SHA；Finalize 不再重新查 Odoo。
- OPEN-02：Double-pass 与 Accept 前完整重读的成本是否能满足最终规模 NFR；若不能，须由负责人决定允许的读取窗口语义或单独授权一致性机制。当前不擅自增加快照系统。

### 10.2 事务与锁

数据读取和 XLSX build 不持有 Session / Version 行锁。Candidate 登记前短事务重新检查当前用户、Thread、Session revision、父版本和幂等键；Concurrent revision mismatch 时不注册旧结果。Accept 使用 M2 既有短事务并发保护。外部 Provider IO 不在数据库锁或事务临界区内；M3 export action 本身不调用 Provider。

### 10.3 幂等

同一 Session、用户意图和相同规范化 query / table plan 的重复 export，以既有版本幂等约束判断是否复用 Candidate。数据 receipt / output SHA 不同则视为新鲜度变化，不能用旧 Candidate 覆盖或悄然复用。完整 idempotency key 字段策略沿用 M2，具体 digest canonicalization 在实施前测试冻结。

---

## 11 错误分类与告警

### 11.1 Retriever 错误码

| Error code | 触发 | Agent 处置 | 用户信息边界 |
|---|---|---|---|
| `MODEL_NOT_FOUND` | 当前 Registry 不存在该技术模型 | 可重新 `discover` / 澄清；禁止当作零结果 | 不提供 traceback |
| `FIELD_NOT_FOUND` | 请求的字段在模型定义中不存在 | 可重新 `describe` 并改正字段 | 不泄漏 SQL / 内部路径 |
| `ACCESS_DENIED` | 模型 ACL、字段组 / 字段访问或附加授权拒绝 | 不得猜字段、改用 sudo 或报告无记录；必要时说明无权限 | 区别权限拒绝和零结果 |
| `INVALID_QUERY` | 参数、domain 结构、operator、order、limit/offset 或字段组合不合法 | 可依据安全 message 修复 query | 脱敏具体敏感值 |
| `QUERY_FAILED` | ORM / Runtime 未归类异常或失败状态不确定 | 停止把它当成功；保留诊断 id | 用户只见可操作概述；内部日志保存受控异常 |
| `DATA_CHANGED_DURING_READ` | 分页 / 第二次核验的 count、ID 或值摘要变化 | 重新查询 / 澄清，不生成完整 Candidate | 显示需要刷新；不推断已删除 |
| `RESULT_LIMIT_EXCEEDED` | 超过配置总记录、关系行、字节或时间预算 | 请求缩小范围；若用户明确部分结果则走 partial | 显示可确定的总数、纳入数和限制 |
| `OUTPUT_INCOMPLETE` | Writer / readback 数量、身份、关联不一致 | 禁止 Accept / Finalize | 报告文件未完成 |

字段存在但被 `fields_get()` 组过滤时按 `ACCESS_DENIED` / `FIELD_UNAVAILABLE` 边界处理，不通过返回隐藏字段结构泄漏字段组元数据。若安全审查认为 `FIELD_NOT_FOUND` 本身会泄漏存在性，冻结前把用户可见文本统一成 unavailable，同时保留内部稳定 code。

### 11.2 零结果与 Record Rule

成功查询零结果使用 success/completed、`records=[]`、`count=0`。ORM Record Rules 过滤行时 `records/count` 仅表示当前用户可见结果；不得用 Registry / 管理员环境补数，不得向 Agent / 用户泄露被过滤记录是否存在。权限不足与模型不存在分别走 `ACCESS_DENIED` / `MODEL_NOT_FOUND`，不得互报。

### 11.3 诊断与告警

每次请求按现有 `tool_call_id` / request id 关联日志；记录 model、operation、offset、limit、count、page result size、耗时、error code、diagnostic id 和 output SHA。不得记录完整 domain 值、全部 record payload、密钥或 Provider prompt。重复页、count drift、超限与 Writer mismatch 进入受控 error log；阈值告警配置仍 OPEN-01，M3 不额外接入 APM。

---

## 12 安全与权限矩阵

| 动作 | ACL / Record Rules / 字段权限 | Registry / fields_get | `sudo()` |
|---|---|---|---|
| `discover` 模型元数据 | 不读业务记录，不以业务 ACL 过滤模型名 | `_name/_description/_rec_name` 按本轮要求允许发现 | 禁止 |
| `describe` 字段结构 | 不读取业务记录 | 必须通过当前用户 `fields_get()`；保留字段组过滤 | 禁止 |
| Retriever `search` | 由当前用户 ORM 严格执行 model ACL、Record Rules、字段访问和公司上下文 | 不借 Registry 返回值替代运行时 ORM 检查 | 禁止 |
| Batch relation collection | 每次 related query 都走同一 Retriever / 当前 env | 关系 model / inverse 必须与 Registry 一致 | 禁止 |
| Office XLSX Candidate | 只能读取 Agent 请求中且当前 Retriever 可读的字段 / 行 | 不因文件写入放宽读取 | 禁止 |
| Candidate / Accept / Reject / Finalize | M2 Thread、user、Session、revision、attachment 和 receipt 绑定保持 | 不适用 | 继续使用 M2 受控服务，不新增用户可直接写 version 的入口 |
| Silent Retrieval | 仅影响面向 Discuss 用户的消息投递与历史结果 | 不隐藏错误、澄清或 Office tool | 不适用 |

任何 Registry 可见模型都不代表业务数据可读。成功 `discover` / `describe` 不得自动授予 `search` 权限。数据外发授权保持 M2 当前门禁；完整数据集由本地 export collector / writer 消费，不默认发送到 Provider。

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
| Schema / unit | Domain JSON schema、operation 兼容、page loop 终止 / duplicate guard、digest、table plan | Odoo unit / Python tests；不访问业务库 |
| Odoo ORM TransactionCase | Registry permission、当前用户 ACL / Record Rules / 字段限制、多个 page / 多个父子关系、Candidate version binding | 独立测试库与 synthetic fixtures；非生产 |
| 消息集成 | `message_post` 时序、mail.message、LLM context、Discuss `_message_fetch`、SSE event 类型、Bus recipient、错误恢复可见 | 独立测试库；标准 Bus 订阅 fixture |
| File integration | 真实 `openpyxl` 输出、实际 XLSX reopen/readback、headers / typed values / row identity / relation pairs、SHA 与 Receipt | 本地合成数据和实际 Odoo Candidate flow |
| M2 Regression | Candidate、Current、Accept、Reject、Finalize、version / confirmation / file security / old Retriever | M2 现存 TransactionCase 定向回归 |
| Real Agent UI HVR | 真实 Provider 与 Odoo UI，从自然语言到最终下载文件的完整链路 | 另行明确授权的非生产库、有效 Provider 外发授权、当前会话内置浏览器；本次未执行 |

### 14.2 追溯原则

每个 M3-REQ 与每个 TDD `T-*` 至少有一个可自动化的契约测试；真实 Agent 自主发现和用户可见消息行为另有 HVR。Mock Provider 不能证明自然语言模型会选对 query；Registry ORM 测试不能证明真实 Provider E2E；Candidate 文件存在不能证明 completeness；测试结论按实际层级分别报告。

### 14.3 测试矩阵

| TEST | 覆盖 | Given / When | Then |
|---|---|---|---|
| `TEST-RET-001` | Registry Schema / legacy compatibility | operation 缺失的旧 search 请求、显式 `discover/describe/search` | 旧成功 list / pagination shape 不变；新操作使用同一工具分发；未知 operation 是 INVALID_QUERY |
| `TEST-RET-002` | Registry permission | 无业务模型读 ACL 用户执行 discover / describe / search | discover 可见 `_name/_description/_rec_name`；`fields_get()` 隐藏 field group；业务 search 由 ACL 拒绝 |
| `TEST-RET-003` | 分页排序与输出 shape | 空 order、重复排序字段、limit=500 / 超界、offset | 空 order ID asc；显示 ID tie-breaker；1–500 正常、越界有 error；显式 search count/has_more/next_offset 正确；旧调用兼容 |
| `TEST-RET-004` | `in` Domain Schema | 经实际 `llm.tool.execute()` / Provider Schema 传多个父 ID | Schema 接受列表值并由 ORM 返回所有授权匹配；未知 field / invalid operator 分类 |
| `TEST-RET-005` | 稳定错误 | unknown model、unknown field、group-restricted field、bad domain/order、model ACL denied、Record Rule zero | 五个固定 code 覆盖；error 是 Tool status error；成功 zero 与 ACL / rule 语义可区别；不把 permission 当 model not found |
| `TEST-DATA-001` | 148 条分页 completeness | 148 条 synthetic records，page size 100 | 两页收齐 148 个 ordered IDs，0 缺失 / 重复；XLSX visible rows、receipt expected / written 均为 148 |
| `TEST-DATA-002` | 大于单页 / 更大集 | 多页 synthetic set，数量在配置预算内 | 同一 loop 完整收集，不以 500 为总量；记录身份、父子关系、行数一致 |
| `TEST-DATA-003` | Parent-to-child batch | 至少多个 parent，每个有多条 / 0 条 child；relation domain 用 `in` | 少量批次完成，无逐父 N+1；每条 child 正确归父；One2many / Many2many pair 无漏无重 |
| `TEST-DATA-004` | Fail-closed | page 2 exception、count drift、duplicate ID、missing child inverse、writer/readback mismatch | 没有 complete Candidate；Current / Last Valid / Document Revision 不变；诊断可追踪 |
| `TEST-DATA-005` | Partial confirmation | total rows 超资源上限，显式部分范围已展示 | 默认阻断完整交付；用户未明确接受前不推进 Current / Finalize；部分结果标 PARTIAL，精确计数与边界可见 |
| `TEST-DATA-006` | Data drift | 两遍 page 数据 / Candidate Accept 前源值或 ID 改变 | 中止或刷新 Candidate 并要求新的用户 Accept；旧 Candidate 不被静默提升 |
| `TEST-XLSX-001` | Deterministic content / identity | duplicate business values、null/false/0、selection、many2one、关联表 | 使用 ID 身份而非值唯一性；所有输出单元格回读值和行 map 与 source dataset 一致 |
| `TEST-LIFE-001` | Candidate lifecycle | 完整 export Candidate、Accept、Reject、Finalize | Candidate 之前 Current 未变；Accept 仅升级当前已核验 Candidate；Reject 不改 pointers；Finalize 交付同 SHA Accepted Current |
| `TEST-SILENT-001` | SSE / history / context | 多次成功 Retriever | Discuss 与 SSE 不出成功内部消息；原 mail.message、tool args/results/status、context、内部 tool events 保留 |
| `TEST-SILENT-002` | errors / clarifications | success 后 error、ACL failure、zero、assistant clarification | Error/clarification 可见；zero 不误报 error；失败消息不会继续静默 |
| `TEST-SILENT-003` | mixed calls | 同一 assistant message 包含 Retriever + Office Tool | 整条 assistant message 保持可见；只过滤成功 Retriever result |
| `TEST-SILENT-004` | Bus timing | 默认和显式订阅者，created / updated / failed message | 成功 silent 消息在首次 notify 前被阻止；错误转可见；无早发 Bus payload |
| `TEST-SILENT-005` | Streaming boundary | 流式 Tool call 与异常 generator return | 不得宣称已通过；在 generator return 透传修复和 SSE 回归前保持可见或明确不支持 silent |
| `TEST-HVR-001` | 真 Provider + Odoo UI | 自然语言只给业务名称；真实自定义模型；148 条 / 多 parent relation；点 Accept 后 Finalize | UI 实际工具卡 / 消息可见性正确；下载文件可重开；核对全量记录身份、数量、关系和 SHA；Provider / DB / Browser 均为授权非生产环境 |
| `TEST-REG-001` | M2 / old retriever regression | 旧 search schema、M1 mapping、Route B、versioning / security | 已有 M1/M2 tests 全部回归通过；不改变 M2 既有 Candidate、确认、版本、文件安全语义 |

`world.depot.outbound.order` 可作为隔离 fixture 的验收样例，检查 `billno`、`project`、`outbound_order_product_ids` 和 `outbound_order_id`；模型名仅出现在测试 fixture / assertions，不进入通用实现分支。M3 HVR 不得在生产库执行，也不得把 Registry TV 的 synthetic 记录发现当作实际 148 条数据证据。

---

## 15 可观测性与数据保留

保留既有 `mail.message`、Tool call/result、SSE 内部 tool events 和服务端诊断日志。静默仅改变 UI 投递，不删除或覆盖 `body_json`。每次完整导出把 §5.3 compact receipt 绑定到 Candidate version/output SHA，记录 source scope digest、根记录数、每个 relation 行数、身份摘要、输出行数、耗时、完整状态及 `diagnostic_id`。

不保存整批业务记录副本作为缓存或 snapshot；不记录完整 payload / 私人 domain 常量到普通日志。Receipt 的 retention 继承 M2 版本历史保留策略；若 M2 当前存储策略无法支持 M3 receipt，列为升级 / privacy review 冻结项。

---

## 16 部署、配置与升级

### 16.1 运行前置

| 前置 | 要求 |
|---|---|
| Odoo | 18.0；实际目标环境与 addons path 由 Implementation Plan 锁定 |
| 用户权限 | 当前用户已有的 model / field ACL、Record Rules 与公司上下文；不调整 ACL 来通过导出 |
| Agent Tools | 同一现有 `odoo_record_retriever` 与 `office` Tool 必须在对应 Thread 可用 |
| Provider | E2E 所用 Provider 只能在获得独立外发授权和非生产环境授权后使用；本次 Draft 无调用权 |
| Runtime | 当前 Python / PostgreSQL / `openpyxl` 锁定版本实施前核对 |

### 16.2 配置项

| 配置 | 默认 / 状态 | 生效 |
|---|---|---|
| `office_engine_m3.page_size` | 100；允许范围 1–500 | 每个新的 export action |
| `office_engine_m3.max_export_records` | **OPEN-01，须测量后给出有限正整数** | 每次 export；超过不截断 |
| `office_engine_m3.max_relation_rows` | **OPEN-01，须测量后给出有限正整数** | 每次 export 全 relation aggregate |
| `office_engine_m3.max_output_bytes` | 复用现有 Office ResourceBudget；若无可复用项则 OPEN-01 | XLSX Candidate 生成 |
| `office_engine_m3.max_wall_seconds` | **OPEN-01，须按 Odoo runtime budget 给出** | 同步查询 / writer 总预算 |

配置由管理员维护；模型参数不能提高上限。配置上限本身不构成 partial 授权。

### 16.3 数据迁移

升级新增 nullable Boolean / Text 字段，不改已有记录值和 version state；旧数据为 `llm_silent_retrieval=false`、receipt null。无全表回填、删除或业务行迁移。回滚代码后，新字段可保留为空字段；卸载是否移除列依 Odoo addon uninstall 语义与备份规则，实施 Plan 必须明确。不允许回滚时删除 M2 Candidate / Version / mail.message 历史。

---

## 17 技术风险与防护

| 风险 | 触发条件 | 防护 | 剩余限制 |
|---|---|---|---|
| 页循环未完成却报告完整 | Agent 停止分页、工具默认关闭 pagination | 全量导出仅由服务器 collector 循环；严格检查 has_more / offset / count | M3 上限数值需测试定标 |
| Offset 期间数据增删 | 多个独立 ORM page | 默认 ID 排序、逐页一致性校验、第二遍 digest、Accept 前刷新 | 不提供 DB point-in-time snapshot；残余竞态需负责人接受 |
| Parent/child 漏关联 | 只查询 root 或按 name 关联 | `in` 批量查询 + direct ID pair + identity receipt/readback | 仅第一版单跳关系；深层链延期 |
| Agent Schema 约束导致逐父 N+1 | domain value 不支持数组 | Schema 支持 `in`；collector 同一 export action 内 server-side batch | 关系数量受 chunk / resource budget 限制 |
| Permission/model confusion | 错误文字被 Agent 当成空结果 | 稳定 error_code + Tool status error；Record Rule 语义定义 | 文案 / locale 与错误分类要单独测试 |
| Metadata 泄露 | 全 registry 与描述对所有用户可发现 | 按本轮授权公开技术名 / 描述；字段仍走 group-filtered fields_get | 是否需通用 exclusion policy 需安全评审 |
| Silent Bus 早到 | `message_post()` 通知发生在返回前 | create-time marker + `_notify_thread` 过滤，测默认 / 显式订阅 | TV 尚未验证 Bus fan-out |
| Streaming tool loop 被截断 | generator return 丢失 | M3 暂不对 streaming claim silent；先解决下游 return forwarding 并覆盖 | 不可修改上游；是否列 M3 实施范围待评审 |
| 高内存 / 超时 | 总量无界、双遍查询、XLSX build | 有界配置、超限 fail-closed、流式/分块 writer 可作为实现优化但不能跳过校验 | 数值预算没有证据，TDD freeze blocker |
| Partial 被误称完整 | 限制后导出前 N 条 | PARTIAL 状态、明确遗漏范围、绑定用户授权、独立 Accept / Finalize | partial UX 的精确按钮 / 用户语句待 UI 设计验证 |

---

## 18 Implementation Guardrails / Coding Contract Baseline

| 编号 | 实现门禁 | 强度 / 验收 |
|---|---|---|
| `T-M3-SEC-001` | 所有业务行读取通过绑定 Retriever / 当前 ORM；Registry metadata 不能授权读取；禁止 `sudo()` | 必须；ACL / Rule / field tests |
| `T-M3-RET-001` | 缺省排序 `id asc`；显式排序追加 ID；分页 count/has_more/next_offset 合法；旧 operation 缺失的成功 shape 兼容 | 必须；API tests |
| `T-M3-RET-002` | Domain Schema 经实际 `llm.tool.execute()` 接受 scalar 与 `in` 数组；只允许 Odoo 标准 domain | 必须；Schema + ORM tests，不能只直调 Python method |
| `T-M3-DATA-001` | 完整性由服务端页循环、身份 / 关系核对和实际 XLSX readback 判定；Agent memory 不是数据传输 | 必须；148、多页、大数据测试 |
| `T-M3-DATA-002` | 缺页、重复 ID、权限 / 查询失败、漂移、超资源或写入数量不符时不得产出“完整”结果 | 必须；失败注入测试 |
| `T-M3-DATA-003` | 任意 partial 必须绑定清楚展示的完整/部分范围和用户明确决策；禁止自动截断 | 必须；Candidate/Accept/Reject/Finalize 回归 |
| `T-M3-VERSION-001` | M3 export 一律走既有 Candidate → Accept/Reject → Current → Finalize；不得使用 M2 fileless-create direct V1 例外绕过 | 必须；version tests |
| `T-M3-MSG-001` | 仅成功纯 Retriever 消息可静默；失败、澄清、final、Office、确认必须可见；保留持久记录和上下文 | 必须；SSE/history/mixed call tests |
| `T-M3-MSG-002` | 静默标记在 Bus notify 前生效；未通过 Bus tests 不得声称全链路静默 | 必须；默认与显式订阅测试 |
| `T-M3-MSG-003` | 流式路径未修复 generator 返回值 / 未回归前不承诺静默且不隐藏工具续接消息 | 必须；防止误报通过 |
| `T-M3-PRIV-001` | 完整导出结果不得无必要发送到 Provider、上下文、日志或持久缓存 | 必须；代码审查和外发策略审查 |
| `T-M3-COMP-001` | M2 M1 / Route B / confirmation / version / security tests 在最终基线回归 | 必须；ATR 覆盖 |

本章只定义上游门禁，不创建 CC，也不授权开始实现。单次 CC 必须在已冻结 TDD 和已基线化 Implementation Plan 下裁剪条目。

### 18.1 建议的 Implementation Plan / CC 边界

以下是 TDD 评审通过后拟建的工作拆分建议，不是 CC：

| 建议阶段 | 拟建 CC | 范围 / 前置 |
|---|---|---|
| A | `CC-M3-01 Retriever Registry Contract` | 同一 Retriever 的 operation Schema、discover / describe / search、legacy shape、metadata permissions；依赖 M3 SRS 与 Registry TV 评审 |
| B | `CC-M3-02 Query Semantics` | `in` Domain Schema、排序、分页 envelope、错误码及 ACL / Record Rule；需运行实际 `.execute()` schema tests |
| C | `CC-M3-03 Deterministic Collection & Relations` | server-side page loop、root / related batching、integrity receipt canonicalization、limits / drift fail-close |
| D | `CC-M3-04 XLSX Export Candidate` | 同一个 `office` Tool 增加 action、确定性 writer、回读和 M2 Candidate / Accept / Reject / Finalize 接入 |
| E | `CC-M3-05 Silent Retrieval` | create-time classification、SSE / Discuss history / Bus、error/mixed/Office message boundaries；GPT-5 nonstream only until streaming gate passes |
| F | `CC-M3-06 Integrated HVR & Regression` | 真实 Provider + Odoo UI E2E、148 和多关系文件回读、M2 full selected regression；独立环境与外发授权另行记录 |

TDD 冻结后、首个 CC 前必须先创建并评审 Implementation Plan，逐阶段映射拟建 CC 与验证门禁；不得直接拿本表开工。

---

## 19 需求追溯矩阵

### 19.1 M3 请求输入 → TDD Draft

| Draft 需求输入 | 来源 | TDD 落地 | 状态 |
|---|---|---|---|
| `M3-REQ-01` 模型发现与字段关系说明 | 本轮负责人指令；待 M3 SRS 编号 | API-RET-001、§5.2、`T-M3-SEC-001` | Draft |
| `M3-REQ-02` 分页 / 排序 / batch `in` / 结构化错误 | 本轮负责人指令与 Retriever 只读检查 | §5.1–5.3、§6.2–6.3、`T-M3-RET-*` | Draft |
| `M3-REQ-03` 最终文件必须包含完整可交付匹配集 | 本轮负责人指令；待 M3 SRS 编号 | §5.3、§6.2–6.5、API-EXPORT-RECEIPT-001、`T-M3-DATA-*` | Draft；业务基线待补 |
| `M3-REQ-04` Silent Retrieval 保留审计并处理 SSE / Discuss / Bus | 本轮负责人指令和 TV_Silent_Retrieval | §13、`T-M3-MSG-*` | Draft；Bus / streaming NOT VERIFIED |
| `M3-REQ-05` Candidate / Accept / Reject / Finalize 保持 | M2 Frozen TDD / SRS | §6.1、§9、§18 | 兼容约束 |
| `M3-REQ-06` 不新增工具、不改上游、不硬编码 WMS | 本轮负责人指令、Registry TV | §1.2、§2、§5、§18 | Draft |

### 19.2 TDD → TEST

| 契约 | 测试覆盖 | 状态 |
|---|---|---|
| `T-M3-SEC-001` | `TEST-RET-002`, `TEST-RET-005`, `TEST-DATA-003` | Planned |
| `T-M3-RET-001/002` | `TEST-RET-001`–`TEST-RET-005` | Planned |
| `T-M3-DATA-001/002/003` | `TEST-DATA-001`–`TEST-DATA-006`, `TEST-XLSX-001` | Planned |
| `T-M3-VERSION-001` | `TEST-LIFE-001`, `TEST-REG-001` | Planned |
| `T-M3-MSG-001/002/003` | `TEST-SILENT-001`–`TEST-SILENT-005` | Planned / existing TV gap disclosed |
| `T-M3-PRIV-001` | `TEST-HVR-001` + data-handling review | Planned; no Provider run in this task |
| `T-M3-COMP-001` | `TEST-REG-001` plus M2 selected regressions | Planned |

---

## 附录 A 术语表

| 术语 | 定义 |
|---|---|
| Full export / complete | 当前用户权限、已明确 query / 关系范围下，所有可见匹配 source identities 在实际 XLSX 中均有一份对应输出，且 receipt 核对通过 |
| Partial | 用户已知并明确接受的子集；文件、Candidate 和 Finalize 状态必须显式显示不是 complete |
| Registry metadata | Odoo 当前运行的 model / field description，不包含业务记录读取授权 |
| Data integrity receipt | 与 Candidate bytes SHA 绑定的计数、身份和关系验证摘要，不是整批数据 snapshot |
| Silent Retrieval | 只隐藏用户界面中的成功 Retriever 中间消息；不删除日志、消息或 LLM 工具上下文 |
| 父子身份 | `(parent_model,parent_id,child_model,child_id)`，不以显示名称或 Excel 行号为身份 |

---

## 附录 B 技术决策记录

| TD | Draft 决策 | 选择 / 备选 | 理由与待办 |
|---|---|---|---|
| `TD-001` | 复用现有 Retriever，新增 `operation` 可选参数 | 同工具扩展 / 新 Registry Tool | 选同工具扩展，兼容旧 `search`；Registry TV 已验证下游 Schema / dispatch 技术可行 |
| `TD-002` | Full export 页循环在 Office 服务端完成 | LLM page memory / local collector | 选 local collector，LLM 上下文不负责拼全量数据 |
| `TD-003` | M3 新数据 XLSX 由本地确定性 writer 写入 | Provider Code Interpreter / 本地 writer | 选本地 writer以确保行数和身份；不改变 M2 通用编辑路线；需确认现有 Office Core 复用边界 |
| `TD-004` | 首版同步、有界，不引入队列 / cache / snapshot model | Async / cache / snapshot / synchronous | 选 synchronous；总量与墙钟上限需 benchmark，数据漂移超门即 fail closed |
| `TD-005` | receipt 持久化在现有 Candidate version | 新数据快照表 / mail message blob / version metadata | 选仅保留 compact receipt，避免整批数据复制；字段 migration 需最小化 |
| `TD-006` | Silent Retrieval mark 于消息首次 notify 前建立 | post-message 标记 / create-time 标记 | 选 create-time + Bus filter；TV 已证实 post-message 写 `body_json` 可能错过 Bus 时序 |
| `TD-007` | 首版静默承诺限定在通过验证的非流式 Office 工具路由 | 所有 streaming 直接视为通过 / 明示未验证 | 选显式有限承诺；先修 downstream generator return 问题并完成测试再扩面 |

---

## 附录 C 版本变更记录

| 版本 | 日期 | 状态 | 说明 |
|---|---|---|---|
| v0.1 | 2026-11-13 | Draft | 首次整合 M2 Frozen 设计、Registry / Silent Retrieval TV 和 Retriever 查询能力检查；未冻结、未授权实施 |

---

## §20 待决问题与冻结门禁

| ID | 问题 | 当前 Draft 处理 | 冻结前需要 |
|---|---|---|---|
| `OPEN-01` | M3 实际总记录、relation rows、output bytes、同步墙钟预算是多少？ | 限制必须有限；具体值未填，不能声称任意规模 | 在隔离环境对 148、多页及更大 synthetic dataset 基准测量并选择配置；大于阈值 fail closed / partial 流程明示 |
| `OPEN-02` | 多遍 ORM 读取没有 snapshot；允许的并发一致性语义是什么？ | 本稿只保证检测可观察漂移，不承诺 point-in-time snapshot | M3 SRS / 负责人决定是否接受 bounded read window；若需强一致，另作技术验证 / 变更批准 |
| `OPEN-03` | M3 用户 / 角色业务权限和 Registry 技术元数据公开边界是否与当前 TV 判断一致？ | discover 不按业务模型 ACL；`fields_get()` 仍过滤字段组 | M3 SRS / Security review 对所有用户公开模型名、描述和字段标签作出批准 |
| `OPEN-04` | Partial confirmation 的精确 UI / chat 文本如何绑定现有 Accept？ | Candidate 显示 PARTIAL + 精确缺失 / 纳入范围；用户需明确确认后 Accept | UI HVR 确认用户确实看见并确认部分范围；不能把普通自动 Accept 当授权 |
| `OPEN-05` | Silent Retrieval 的 Odoo Bus hook / stream generator 扩展能否由下游稳健完成？ | Bus 未验证；streaming 不宣称 silent | 下游隔离 TV 先验证 notify 顺序、显式订阅、失败恢复可见、stream return forwarding |
| `OPEN-06` | M3 export 是否调用 Provider 处理完整记录？ | Draft 禁止；只把完整数据送本地 writer | M3 SRS / Privacy review 确认数据最小化；real Provider HVR 仅用于 Agent tool decision，不发送完整导出数据 |
| `OPEN-07` | M3 专属 SRS 是否覆盖 148 / 多 parent 明细 / Partial / 用户 Accept / receipt / E2E 业务含义？ | 当前没有 M3 SRS；本轮指令作为 Draft 输入 | 冻结前建立和批准 M3 SRS，建立准确编号和追溯矩阵 |
| `OPEN-08` | `office_engine_m3` 单独 addon 与 M2 复用服务接口是否匹配实际依赖顺序？ | 按下游独立 addon 设计 | Implementation Plan 阶段只读核实 manifest / import / migration；若改 M2 须先进行 TDD impact review |
| `OPEN-09` | 输出 `VERIFIED` 与 `PARTIALLY_VERIFIED` 级别如何表示“数据完整但业务映射语义仍由用户判断”？ | 数据完整性单独放 receipt；M2 Validation grade 不升级自然语言语义验证 | 评审确认状态文字与 Candidate 面向用户文案一致，不把完整数量等同于业务正确 |

冻结门禁：上述 OPEN 项中所有标为冻结必需项必须有明确负责人决议和证据；SRS、M3 预算、一致性语义、partial confirmation、Bus / streaming 路径边界缺失时，不冻结，不创建 CC，不进入编码。
