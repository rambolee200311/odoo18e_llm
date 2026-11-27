# CC-M3-06 — 通用多根嵌套 JSON 数据交付 v0.2

| 字段 | 值 |
|---|---|
| 状态 | CLOSED — 负责人批准关闭（2026-11-27） |
| 项目 | odoo18e_llm / office_engine |
| 基线 | M3 TDD v0.10 Frozen（TDD-M3-006）；Implementation Plan v0.6 Frozen（PLAN-M3-005）；M2 冻结基线继续有效 |
| 冻结 / 实施记录 | CC-M3-06-001；CC-M3-05 已 CLOSED，历史契约和证据不重开 |
| 日期 | 2026-11-27 |
| 技术路线证据 | TV_MultiRoot_Nested_JSON_HVR06_20261127.md；负责人已接受 TV 结果并批准多根嵌套 JSON 路线，不重做同路线 TV |
| 业务验收归属 | HVR-06 真实 UI 验收继续由 CC-M4-05 承担 |

本 CC v0.2 已按负责人指示冻结并授权实施，现已完成验收并获负责人批准关闭。授权限于本 CC 列明的代码、自动化回归、真实 Provider / Hosted CI 组件集成及 IHR / ATR / Final Report；不含 Git 提交/推送或生产操作。HVR-06 仍由 CC-M4-05 负责，本 CC 组件验收未替代该 HVR。

## 1. 目标

扩展现有 office.export_records，使一次任务能提交多个彼此独立的 Odoo 根查询，并为每个根执行独立分页和已声明的多层关系收集。全部数据通过一个 canonical 多根嵌套 JSON 文件交给现有 Hosted Code Interpreter / Route B。

复用现有 Dataset Collector、Data Handoff、Responses Adapter、Office Tool 和 M2 文件生命周期。旧单根 source_query/collections 输入继续兼容，并先规范化为单根计划后进入同一 Collector、Handoff 和 Provider 文件流程。不保留两套处理机制。

## 2. 用户决策与技术依据

负责人批准采用多根嵌套 JSON 路线并接受三次独立真实 Provider / Hosted CI TV 结果，不再开展同路线 TV。

TV 的 Tool 外测试脚本将两个不同 ORM 根数据集与多层关系图封装进一份 roots[] 数据 envelope 文件；三轮 Hosted CI 输出均经独立 Oracle 核对通过。TV 证明文件结构与模型输入通道对该样本可行，但不证明正式 Office Tool、Collector envelope、receipt、验证器或 UI 生命周期已经集成。TV-only schema 不是产品 Schema；本 CC 按本文件评审后定义产品契约。

## 3. 架构与职责

| 组件 | 负责事项 | 不负责事项 |
|---|---|---|
| Agent | 依据用户任务和 discover/describe 结果，为每个根决定模型、业务条件、字段、显式关系边和输出/计算依赖 | 本地代码不得补业务条件、挑选关联或执行跨根业务规划 |
| Dataset Collector | 使用当前用户 ORM 权限逐根查询、稳定分页、收集声明关系、核对对象身份与 parent-child pairs，并唯一组装 canonical roots envelope 和来源摘要 | 不做跨根 join、业务汇总、公式计算或 Excel 生产 |
| Data Handoff | 校验完整 Collector payload 的 bytes/SHA，把同一 bytes 放入一份 dataset.json | 不重查 ORM、不重组 envelope、不产出 flat mirror 或根级文件副本 |
| Responses Adapter / Hosted CI | 沿用 input_files、Files API、container.file_ids；CI 读取多根文件并完成业务计算和 XLSX 生产 | 不读取 Odoo ORM、数据库或凭据 |
| 现有输出验证器 | 以复合来源身份支持现有客观投影核对，继续现有文件、字段、版本与 SHA 语义 | 不重算跨根业务汇总，不引入业务正确性门禁 |

## 4. 请求与 Tool Schema 契约

继续只公开同一个 office 工具和 export_records action，不新增 Tool、action、模型或服务入口。

### 4.1 单根兼容

现有请求格式 source_query + 顶层 collections 保持可调用。进入 Collector 前规范化为一项 root plan，之后走统一多根处理路径。旧请求的业务语义、用户权限、Candidate 路径不变。

### 4.2 多根请求

在既有 Office Tool Schema 中新增 sources 属性，不增加 Tool 或 action。当前 Provider Tool Schema 将这些导出参数列为 required，因此 Tool Calling 请求需提供对应属性，sources 定义为必需但可空：旧格式用 source_query 对象、原 collections、sources=null；多根格式用 source_query=null、collections=[]、sources 数组。Tool Execute 对缺失 sources 的历史直接调用按 null 兼容。每个非空 sources[] 项含：

- key：请求内稳定唯一的 root key。
- source_query：该根独立的 model、domain、fields、order。
- collections：该根自己的显式关系边数组，保持 CC-M3-05 的 key、parent_key、relation_field、relation_model、inverse_field、fields、order 语义。

非空 sources[] 至少含两项。两种请求形式互斥：旧格式要求 source_query 为对象且 sources 为 null；多根格式要求 source_query 为 null、顶层 collections 为空数组且 sources 非空。所有关系边归属于各自 root。任何根在读取业务记录前均须校验计划形状、Registry 字段、关系类型、comodel、inverse 和字段引用；沿用现有 export 错误响应，不新增错误码。

### 4.3 单一 Tables 计划与来源引用

Tables 是整份 Workbook 的一个计划，不能复制到每个根。单根原 source/source_field 格式保持兼容。多根 table 用 source_nodes[] 列出输入节点，每项由 root_key + node_key（root 或 edge key）标识；列用 source_refs[] 声明其依赖的 root_key、node_key 和已选择原始字段。Tool 请求顶层 sources[] 专用于根查询计划，数据 envelope 的根数组统一使用 roots[]。

source_field 与 source_refs 在同一列不混用。source_refs 仅提供数据依赖追溯，不构成 join 指令、业务计算步骤或本地验证器规则。Hosted CI 按用户任务决定跨根计算并生成 Excel。

来源引用与 collections 中的 key 对应；Collector 仅验证其引用存在且字段已经被声明。不得根据输出表自动扩大模型、字段、Domain 或关系计划。

## 5. Canonical envelope 与交接

产品 schema_version 为 office.export.multi_root_dataset.v1。Collector 统一输出如下结构：

    {
      "schema_version": "office.export.multi_root_dataset.v1",
      "roots": [
        {
          "key": "root_a",
          "root": {
            "model": "x.model_a",
            "fields": ["name"],
            "record_count": 1,
            "records": [{
              "id": 10,
              "fields": {"name": "A"},
              "relations": {"children": [{"id": 11, "fields": {"value": 2}, "relations": {}}]}
            }]
          },
          "relations": [{
            "key": "children",
            "parent_key": "root",
            "relation_field": "child_ids",
            "relation_type": "one2many",
            "relation_model": "x.model_a.child",
            "inverse_field": "parent_id",
            "fields": ["value"],
            "record_count": 1,
            "pair_count": 1
          }]
        },
        {
          "key": "root_b",
          "root": {"model": "x.model_b", "fields": [], "record_count": 0, "records": []},
          "relations": []
        }
      ],
      "tables": [],
      "verification_profile": "grouped_aggregate"
    }

一个旧单根请求也输出同版本 envelope 中的单一 root。Edge key 在 root 内唯一；所有跨根引用使用 root_key + edge key。嵌套节点仍使用 id、fields、relations；Many2one 为节点/null，x2many 为数组。不要复制完整 JSON 到 input_text，不输出 flat records / pairs，不生成多份 dataset 文件。

Collector 唯一执行读取、关系组装和一次 canonical JSON 序列化。Handoff 只核验 payload bytes/SHA 并提供唯一 dataset.json；Responses Adapter 仍通过原文件挂载能力交给 Hosted CI。CI instruction 保持轻量，说明每个 root 的 key、文件位置、数据结构及用户任务，不重述业务 rows。

## 6. Receipt、预算和来源身份

沿用既有 version.data_integrity_receipt_json 字段。新导出 receipt schema 使用 office.data-handoff-receipt.v5；历史 v4 不重写、迁移或丢弃，并保持读取兼容。

- source 总览记录整体 query-plan SHA、roots 数、aggregate root count、aggregate relation record/pair counts 和既有 security scope 摘要。
- 每个 root 保存 root_key、model、root query/plan SHA、page count、可见 record_count、root identity SHA。
- 每个 edge 保存 edge key、parent_key、relation metadata、唯一 child record_count、pair_count、identity SHA、pair SHA。
- handoff 保存一个 dataset envelope 的 schema、payload/file bytes 与 SHA、payload/file bytes 相同证明、Provider request/instruction 摘要；总 record_count 按各 root 与各 root edge 的唯一 child count 累加，pair_count 单列。
- workbook 保存现有 Candidate output SHA、版本绑定、verification profile 和验证范围，不新增状态或验证类别。

来源身份采用复合身份：
- 根：root_key + model + record_id。
- 关系节点：root_key + edge_key + relation_model + child_id。
- 父子边：root_key + edge_key + parent_model + parent_id + relation_model + child_id。
- 工作簿逐行投影：root_key + node_key + model + record_id；关系行另含直接 parent identity。

复合来源身份及隐藏身份列只适用于可直接追溯至源记录的 record_projection 行：使用 __office_root_key、__office_node_key、__office_record_id 和（关系行）__office_parent_id，保留现有 record/parent identity 列语义。跨根 grouped_aggregate、semantic_transform 或其他不可逐行追溯结果不强制身份列、不构造虚假身份。单根旧投影缺少 root/node key 时，仅当 receipt 和输入 envelope 唯一确定来源时按隐式 key 兼容。验证器只扩展现有身份映射和客观投影核对，不重算业务汇总、不解释语义、不扩大职责。

总预算按一次 export 汇总，不能因 roots 数量重置或倍增。复用现有限额和 Route B 资源预算；root、relation、总 handoff bytes、Provider request、wall-clock、输出文件均按整个请求累计。以当前实现为审查基线的数值：page size 默认100、最大500；root rows 25,000；relation budget 50,000；单个 _read_pages 最大1,000页；dataset handoff 1,000,000 bytes。实施启动前核对实际代码/配置，发现已有变化只记录并按负责人已冻结边界落实，不擅自提高上限或增加多根专用配置。

## 7. 安全、完整性及生命周期

仅使用现有开发数据库 `odoo18e_llm`，不得创建数据库或访问其他业务数据库、生产环境。真实 Provider / Hosted CI 组件集成只发送合成测试数据。所有 root 和关系读取均在调用用户 ORM 环境中执行，遵守 ACL、Record Rules、公司上下文和已有字段访问机制；不使用 sudo。每根独立查询，且所有 roots 使用同一个 Odoo cursor/transaction 视图。失败、超限、count/digest 不一致沿用现有失败路径，不作为零结果、不静默截断、不创建伪完整输出；不增加 Partial Candidate 或其他状态。

数据 source receipt 只说明 Agent 所提交计划内的数据获取与交接事实，不保证业务范围选择正确、计算结果正确或数据在 Accept 时新鲜。此设计不扩大验证器业务判断职责。

所有 export 仍创建既有 Candidate。M2 Candidate、Accept/Reject、Current、Finalize、附件、SHA、版本并发和确认方式均不改变；不使用 fileless create 的直接 Current 例外。

## 8. CC-M3-06 验收清单

| ID | 验收 | 通过证据 |
|---|---|---|
| TEST-001 | Tool Schema 与旧单根兼容 | 对旧请求真实 tool schema/execute 验证；旧调用映射为一个 root；无混用 |
| TEST-002 | 多根独立查询、分页和身份 | 不同模型、domain、排序、空 root、跨页及重复整数 ID；普通 ORM Oracle 逐根比对 |
| TEST-003 | 每根多层混合关系 | 合成 Many2one/One2many/Many2many 和至少两层嵌套；Oracle 核对 edge identities/pairs 和字段 |
| TEST-004 | 一份 handoff 文件 | Collector/Handoff/Adapter 一个 JSON 文件；原始 payload、挂载输入的 bytes/SHA 一致；无投影副本 |
| TEST-005 | receipt v5 与 v4 | v5 的逐根/逐边及累计摘要可复算；旧 v4 可读且内容不变 |
| TEST-006 | 投影来源身份边界 | 可直接追溯的 record_projection 行用复合 key 区分重叠 IDs，单根旧 identity 兼容；聚合行不强制身份、不构造虚假身份，也不运行跨根本地计算 |
| TEST-007 | 多根资源总量 | 构造每个 root 单独未超、合计超限；使用既有预算及失败语义，无截断、无 Current 变化 |
| TEST-008 | 权限与一致性 | 普通用户多个 root/关系混合 ACL 和 Record Rules；同一 transaction；不 sudo |
| TEST-009 | 真实 Provider 组件集成 | 合成双根输入经正式 Tool 与 Hosted CI；保留实际 request/CI/usage/output SHA；独立 Oracle 核对任务结果 |
| TEST-010 | 影响回归 | 受影响 M2 Route B、CC-M3-05 单根、Candidate 生命周期与文件传输回归；必须保留并扩展 HVR-04 显式 action 路由回归：即使 nullable export 参数（含 sources=null）齐备，action=edit 仍只走 M2 edit，不触发 Collector/export_records；显式 action=export_records 才进入数据导出 |

单项失败不阻断独立可执行验收；仅修复 CC 范围内确认的缺陷并复测。Provider 组件集成不等于 Agent UI HVR。

## 9. 后续 UI 验收

HVR-06 完整真实 UI 验收归 CC-M4-05，需由 Agent 自主理解原自然语言任务、发现并选择多个模型/字段/关系、执行多根查询及 Excel 业务计算；以独立 Oracle 核对三张表；经过现有 Candidate → 用户确认 → Finalize → 下载。CC-M3-06 不重跑路线 TV，也不声明 HVR-06 通过。

## 10. 冻结实施范围

冻结后建议范围限定为：
- office_engine_m3/models/llm_tool.py、office_action.py：扩展同一个 Office action Schema/参数转发。
- office_engine_m3/models/llm_thread.py：补充多根输入和source_refs的通用指引。
- office_engine_m3/services/dataset_collector.py：统一计划规范化、多个独立root查询与预算累计、单 envelope。
- office_engine_m3/services/data_handoff.py：Instruction 引用多根 envelope；仍原样传 payload bytes。
- office_engine_m3/services/export_orchestrator.py：receipt v5、逐 root 和聚合回执。
- office_engine_m3/services/export_verification.py：来源复合 identity 与单根旧格式兼容。
- 现有 Office Engine 自动化测试文件与 CC-M3-06 IHR/ATR/FR/evidence。
不得覆盖、格式化或整理无关文件；执行时按冻结 CC 定义的具体文件清单控制变更。

## 11. 不在本 CC 范围

新 Tool、新业务模型、本地 Excel Writer、业务规划器、业务计算/报表引擎、业务专用规则、额外验证类别/门禁、Collector/Handoff 并行路线、第二份 JSON 传输、变化 M2 Candidate 生命周期、修改 Retriever 权限/查询语义、重做 A/B TV、CC-M4-05 UI HVR、修改上游公共接口、生产环境、Git 提交/推送。

## 12. 设计宪法自检

P01-P03：按负责人批准路线达成多根数据交付；Agent 和用户保留业务规划及最终决定权。P04-P05：只沿用现有安全/客观技术边界，不新增业务限制。P06：不把内部调试过程当业务答复。P07：本地收集/组装原始结构数据；Hosted CI 执行业务计算和 Excel 生产。P08-P09：复用已通过 TV 的最简路线，不重复同路线 TV；正式产品集成仍用自动化和真实 Provider 组件证据验收。

## 13. 实施与验收边界

冻结契约统一使用 Tool 请求 sources[]、数据 envelope roots[]、表 source_nodes[] / 列 source_refs[]、product schema office.export.multi_root_dataset.v1、receipt v5、仅投影行使用的复合身份及总预算。仅使用现有开发数据库 odoo18e_llm，不创建数据库或访问其他业务数据库；真实 Provider / Hosted CI 集成只发送合成测试数据。已授权按本 CC 实施；完成自动化回归、真实 Provider / Hosted CI 组件集成及 IHR / ATR / Final Report 后提交负责人验收。HVR-06 真实 UI 仍归 CC-M4-05，不提前执行或关闭。

## 14. 版本记录

| 版本 | 日期 | 状态 | 说明 |
|---|---|---|---|
| v0.1 | 2026-11-27 | DRAFT — 负责人评审 | 初始评审稿；负责人原则批准后按三项意见形成 v0.2。 |
| v0.2 | 2026-11-27 | FROZEN — 实施中 | 统一 sources[] / roots[]，保留 action 路由回归，限制复合身份至逐行可追溯投影；负责人授权自动化、真实 Provider 组件集成和 CC 报告。 |

### 负责人关闭记录

2026-11-27，负责人接受 CC-M3-06 实施成果并批准正式关闭。关闭范围为冻结 v0.2 所列代码、94 项自动化回归、真实 Provider / Hosted CI 组件集成、独立 Oracle 及 IHR / ATR / Final Report。HVR-06 未在本 CC 执行或验收，继续由 CC-M4-05 跟进。
