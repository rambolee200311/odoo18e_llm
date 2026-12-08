# IP-CC-02 — Runtime Knowledge Selection, Association and Manifest v1.0

| 文档属性 | 内容 |
|---|---|
| 项目 | BeeSmart Agent (`wd_agent`) |
| 文档编号 | IP-CC-02 |
| 版本 | v1.0 |
| 状态 | 正式冻结；尚未授权实施 |
| 日期 | 2026-12-08 |
| 需求基线 | [BeeSmart Agent SRS v1.0](../SRS-BeeSmart-Agent-v1.0.md) |
| 技术基线 | [BeeSmart Agent TDD v1.0](BeeSmart-Agent-TDD-v1.0.md) |
| 实施基线 | [Implementation Plan v1.0](BeeSmart-Agent-Implementation-Plan-v1.0.md) |
| 前置交付 | IP-CC-01 Knowledge Catalog and Version Management，已验收关闭；`wd_agent` 18.0.1.0.12 |
| 上位指导 | ERP Agent 架构设计思想 V1.1；ERP Agent 建设与验证指南 V1.0；ERP Agent 负向架构设计原则 V1.1 |

## 1. 建设目标

在现有 Agent UI、`wd.agent.message`、Runtime、Knowledge Catalog 和 OpenAI Conversation 流程中，接入四种知识选择模式，按 Catalog 中已发布版本加载 Mapping/Skill，按 Skill—Mapping 关系补充和去重，并记录每个 Run 实际选择、读取并注入模型输入的知识版本。

本 CC 是 Runtime 知识加载路径从模块 Markdown 文件转到 IP-CC-01 Catalog 的最小连接工作。它不改变现有工具、数据查询能力、Thread/Conversation 上下文语义或业务权限。

## 2. 范围与架构边界

### 2.1 纳入范围

- 在现有 Agent Composer 中提供 Auto、Manual、Auto + Manual、All 四种模式，并在每次提交前明确显示当前模式及适用的手工选择项。
- 由现有 Controller 将选择模式和手工选择的 Catalog Document IDs 保存到本次用户 Message；在同一 Message 保存本 Run Knowledge Manifest。
- 使用当前用户可读的 Knowledge Catalog、已发布版本指针、别名/模型线索及 Skill—Mapping 关联完成选择、关联加载和去重。
- 将所选版本的原始 Markdown 正文注入本次 Responses 输入；不让旧文件路由覆盖或绕过 Catalog 当前已发布版本。
- 首个 Responses 请求前尽可能写入 Message Manifest，并调用现有事务外 Runtime logger 记录同一 Manifest 元数据；诊断记录失败不得阻断任务。
- 使当前 Run 的 Responses/Function 诊断事件在可用时携带 `run_id`、Message ID 及 Manifest 摘要哈希。
- 添加 L1 自动化测试、L2 Runtime/Responses 组件集成测试及本 CC 实施记录。

### 2.2 明确不纳入

- 不建设语义检索、向量数据库、意图分类器、任务规划器、知识图谱、知识管理平台或独立上下文引擎。
- 不新增业务结果核对、Oracle、运行时验证门禁或额外权限层；知识不能提升任何工具或用户权限。
- 不修改 Mapping/Skill 正文、Knowledge Document/Version 的目录与发布设计，不自动更新源 Markdown 文件。
- 不修改 Tool Schema、ORM 工具、Local Data Workspace、Python Worker、View Generator、Provider Conversation API 或业务模型。
- 不清空、裁剪、解析或重建 OpenAI Conversation 历史；不声称 Manifest 穷尽模型从同一 Conversation 可获得的知识。
- 不要求真实业务任务或 PVT，不在本 CC 自动进入 IP-CC-03/04。

## 3. 基线核对及复用组件

### 3.1 IP-CC-01 已交付能力

当前数据库已有 `wd.agent.knowledge.document` 和 `wd.agent.knowledge.version`。目录提供稳定 `code`、`kind`、`name`、`active`、`aliases`、`model_hints`、`current_published_version_id` 及 Skill 的 `mapping_ids`；版本提供 `version_no`、`state`、`markdown_body`、`content_sha256`。普通运行用户只读有权使用的 active Document 和 current published Version；管理员维护、发布和恢复权限仍由现有 ACL、Record Rule 和服务端方法控制。

IP-CC-01 保留六份 Mapping、五份 Skill 的正文和版本。当前记录的 Skill—Mapping 关联限于迁移时已有明确证据的关系；本 CC 运行时只读取已维护的关系，不从名称、正文或业务任务推断新关系。

### 3.2 当前 Runtime 边界

当前 Runtime 的 `_business_mappings_for()` 使用 `agent_runtime.py` 中静态 Mapping 规则按任务文本别名或页面 `active_model` 选择 Mapping；`_prepare_user_input()` 再按 `_BUSINESS_SKILL_FILES` 的四条显式路由读取 Inbound、Outbound、Project、Stock Skill 正文。当前 `wd.agent.message` 仅记录正文、上下文、附件、模型、Usage 和 Action URL，未保存知识选择或 Manifest。Agent UI 通过现有 `/wd_agent/send` Controller 提交文本和 Odoo 页面上下文；Thread 保存原生 `openai_conversation_id`。

IP-CC-02 复用上述 UI、Controller、Thread/Message、Runtime、`runtime_logging.py`、Catalog ACL 和 Responses 调用链。CC 完成后本次 Run 的知识正文来源为 Catalog 中解析出的已发布 Version；静态 Mapping/Skill 正文文件路径不再作为 Runtime 注入来源。源 Markdown 仍保留在代码库，供管理员维护流程和后续版本更新使用。

### 3.3 现有 Skill 自动选择规则与 Catalog 元数据核查

在现有 `odoo18e_llm` 数据库以 Odoo ORM 只读核对，并对照 `agent_runtime.py`：

| 现状 | 实际核查结果 | 对 Catalog 切换的影响 |
|---|---|---|
| Mapping Auto 元数据 | 六条 Mapping 均 active、当前 v1 为 published；`aliases` 与 `model_hints` 已按 `_BUSINESS_MAPPING_RULES` 填充，模型名/别名与代码规则相符。 | 这部分无需再迁移；新 Resolver 应直接读取现有 Catalog 值，不再以静态列表覆盖。 |
| Skill Auto 元数据 | 五条 Skill 均 active、当前 v1 为 published，但五条记录的 `aliases` 和 `model_hints` 均为空。 | 若 Auto 只按各 Document 自身 Catalog 元数据匹配，所有 Skill 都会失去直接自动选择能力。需要最小元数据回填。 |
| Skill—Mapping 关系 | `skill.inbound_order → mapping.inbound_order`、`skill.outbound_order → mapping.outbound_order`、`skill.project → mapping.project`、`skill.stock → mapping.stock` 四条关系与现有 `_BUSINESS_SKILL_FILES` 路由一致；`skill.package` 无关联。 | 关系用于“已选 Skill 加载关联 Mapping”，不把关系反向解释为“任何已选 Mapping 都加载所有关联 Skill”。 |
| 现有任务文本特例 | 若没有选中具体入库/出库 Mapping，而任务包含“订单/单据/order/orders”，当前 Runtime 会同时加入入库和出库 Mapping；包含现有复合出入库术语时也会加入二者。之后原有四条路由加载对应 Skill。 | 该既有确定性 Auto 规则须在 Resolver 中保持原语义；不是通用关系反向展开，也不新增语义匹配引擎。 |
| Package Skill | 没有既有 `_BUSINESS_SKILL_FILES` 自动路由、别名/模型提示或 Skill—Mapping 关系。 | 不伪造 Package 的自动选择规则；通过 Manual、All，或管理员以后维护的明确目录元数据选择。 |

**必要且有界的元数据迁移：** 在 Runtime 切换到 Catalog 前，对四组已有显式路由的 Skill，将对应 Mapping 当前的 `aliases` 和 `model_hints` 并入 Skill 自身同名字段。当前五个 Skill 字段均为空，因此初次回填会补齐四个既有 Auto Skill；若实施时某字段已由管理员维护，则采用稳定去重并集，保留原有顺序/值，只追加缺少的旧路由值。迁移必须幂等，不改 Markdown 正文、版本哈希、已确认的关系或 Mapping 元数据；不为 Package Skill 添加推测值。

| 目标 Skill | 元数据来源 Mapping | 处理 |
|---|---|---|
| `skill.inbound_order` | `mapping.inbound_order` | 合并其现有 `aliases`、`model_hints` |
| `skill.outbound_order` | `mapping.outbound_order` | 合并其现有 `aliases`、`model_hints` |
| `skill.project` | `mapping.project` | 合并其现有 `aliases`、`model_hints` |
| `skill.stock` | `mapping.stock` | 合并其现有 `aliases`、`model_hints` |
| `skill.package` | 无 | 保持未配置；不从其它类别复制元数据 |

泛订单及复合出入库条件仍按当前 `_business_mappings_for()` 的明确条件处理，作为 Resolver 中保留的最小兼容分支：泛订单条件只在未命中具体入库/出库 Mapping 时同时选择 Inbound 与 Outbound Mapping 及其各自既有 Skill；复合入/出库条件同时选择这两组文档。该分支仅保留这两个经现有路由证明的文档组合，不展开任意 Mapping 的全部关联 Skills。其余 Skill 由自身迁移/维护的别名及模型提示直接命中；选中 Skill 后沿既定方向加载其关联 Mapping。

## 4. 选择记录与 Manifest 承载

沿用 TDD §5.1、§5.4 的单一 Message 承载原则，不新建 Run、Workflow 或知识选择模型。在 `wd.agent.message` 增加：

| 字段 | 类型 | 用途 |
|---|---|---|
| `knowledge_mode` | `Selection` | 本条用户 Message 对应 Run 的模式：`auto`、`manual`、`auto_plus_manual`、`all`；默认为 `auto`。 |
| `knowledge_selection_ids` | `Many2many` 到 `wd.agent.knowledge.document` | 用户本次显式勾选的 Mapping/Skill；只对 Manual、Auto + Manual 生效。它记录选择，不授予访问权限。 |
| `knowledge_manifest_json` | `Text`，运行时写入、只读呈现 | 当前 Run 实际选择并注入的知识版本、模式、来源、摘要哈希和可诊断警告。不得写入完整业务结果或完整知识正文。 |

以上字段名、类型和承载位置为本 CC 的冻结契约。客户端传来的 ID 只作为本条 Message 的手工选择记录；服务端还须按现有 Catalog 权限规则逐项确认有效性后才可注入。

每条新用户 Message 保存该次提交的模式和手工选择；它们是逐 Run 的输入，不自动变成 Thread 级知识状态。界面可以为下一条消息保留上次控件值以方便操作，但下一次提交必须把当次实际值写入其 Message。Conversation 历史仍由现有 Provider 会话承载。

## 5. 四种模式的确定语义

| 模式 | 基础选择 | 关联加载 | 去重与过滤 |
|---|---|---|---|
| **Auto** | 根据本条用户任务、当前 Odoo 页面上下文及 Catalog 的 `aliases`、`model_hints` 和相关目录元数据，选择可解释地匹配的 Mapping/Skill；允许复合请求命中多份知识。 | 每份被选中的 Skill 自动加入其 `mapping_ids` 中 active、published 且当前用户可读的 Mapping。 | 按 Document 稳定 `code` 和当前 Version 身份去重。没有命中时允许以空知识清单继续 Runtime 的动态模型探索。 |
| **Manual** | 保留用户在 Composer 明确勾选的有效 Mapping/Skill；不再用 Auto 相关性规则二次过滤。 | 每份手选 Skill 自动加入其有效关联 Mapping。 | 去重；仅注入当前用户可读、active 且有 current published Version 的 Document。无效项产生准确诊断，不扩大权限。 |
| **Auto + Manual** | 取 Auto 结果与用户明确手选项的并集。 | 对并集中的每份 Skill 自动加入有效关联 Mapping。 | 按稳定身份去重；保留各项选择来源信息。Auto 结果不覆盖或删除有效手选项。 |
| **All** | 读取当前用户可读的全部 active Document 的 current published Version。 | Skill 的关联结果自然并入全集；若关联 Mapping 已在全集中，只保留一份。 | 只加载可用已发布版本；不加载 Draft、History、停用或当前用户不可读的资料。稳定排序用于可复现输入。 |

### 5.1 Auto 元数据选择与现有能力保留

- 选择 Mapping 和 Skill 时都读取该 Document 自身 Catalog 元数据。别名使用不区分大小写的现有文本匹配；`model_hints` 与当前 `active_model` 对照；结合本条任务文本及页面上下文。允许多份独立知识同时命中，不以单一关键词或单一模型线索作为唯一判断。
- IP-CC-02 数据迁移须先把 §3.3 所列四个 Skill 的历史自动选择别名/模型提示写入 Catalog。六个 Mapping 已有的同类元数据保持原样。迁移报告应逐条记录源 Skill、来源 Mapping、补入值和最终值。
- 原有泛订单及复合出入库条件按 §3.3 保持为窄范围确定性分支；分支只选择既有 Inbound/Outbound 映射对及对应 Skills。静态 Mapping/Skill 文件不再是 Runtime 知识正文或一般选择元数据的第二真相源；这些既有兼容分支不得扩大为通用“Mapping 命中→反向加载所有关联 Skill”。
- Document 名称/业务范围可作为已有目录元数据的辅助线索；Resolver 不创建额外的向量索引、模型意图调用或自学习规则。
- Auto 不命中时返回空知识集合和正常 Manifest，Runtime 保留原有动态探索能力；不得为了避免空集合默认加载所有知识。
- Auto 选择的每份资料应带可读的确定性理由，例如命中的 Catalog 别名或页面 `active_model`；不输出隐含的模型推理结论。

### 5.2 用户选择有效性

客户端提交的模式和 Document IDs 均不可信。服务端使用当前用户的 Odoo ORM 权限确认每份 Document 可读，且为 active 并有有效 current published Version。不可读 ID 不得借助 `sudo()` 加载或泄漏对应正文；缺失、停用、无 current published Version、无权和无法读取均以具体技术原因记录。对仍可用的其他知识继续构造输入，不因知识诊断失败增设 Runtime 门禁。

## 6. Skill—Mapping 关联及输入构造

1. Resolver 先按所选模式确定候选 Document；Manual 的有效显式选择不得再经过 Auto 匹配过滤。
2. 对每份候选 Skill 读取其 Catalog `mapping_ids`。只把关联中当前用户可读、active 且有 current published Version 的 Mapping 加入候选；关联缺失、停用、未发布或不可读项写入诊断，不伪装成已加载。
3. Mapping 可被多个 Skill 关联，也可同时被用户手选或 Auto 命中。合并时按稳定 `code` 与 resolved Version ID/hash 去重，并保留选择来源（Auto、Manual、Skill association 或 All）。
4. 解析完成后读取各 Document 的 current published Version ID 和正文。每条输入使用同一份解析出的内容快照；在同一 Run 内发布新版本不改写已经构造的输入。
5. 使用稳定顺序组装 Mapping 与 Skill 片段，附上其知识类型和稳定标识；仅把正文放入正常 Responses 输入。Manifest 和诊断事件只保存必要元数据/哈希，不新增知识副本存储。
6. 不向模型额外回传完整 ORM 业务结果，不变更既有工具定义与数据处理链路。

## 7. Knowledge Manifest

### 7.1 必要内容

每条用户 Message 的 Manifest 应描述该 Run 实际解析并注入的知识，而不是候选项或计划加载项。至少包括：

- schema/version 标识、`run_id`、Thread ID、Message ID、解析时间、选择模式；
- 实际注入的每份 Document 的稳定 `code`、`kind`、Version ID/版本号及版本正文 `content_sha256`；
- 每份知识的选择来源和简短确定性理由；一份资料有多个来源时保留来源集合；
- 各知识内容片段的哈希及按确定性顺序拼接后的注入 Knowledge Block SHA-256；
- 未加载项的 warning/error 类型和必要标识；已成功注入项与未加载项必须区分；
- 知识解析状态（完整解析、含未加载警告、部分解析等）；此状态仅描述 Resolver 结果，不描述日志写入成功与否。

Manifest 不包含 Markdown 正文、完整业务记录、记录 ID 清单、API 凭据或不必要的个人数据。以下三个 SHA-256 用途不同，不得互相替代：

| 哈希 | 输入字节及计算口径 | 用途 |
|---|---|---|
| `content_sha256` | IP-CC-01 已存储的单份 Markdown 正文原始 UTF-8 字节：`sha256(markdown_body.encode("utf-8"))`；不 trim、不换行标准化。 | 标识单个已发布 Version 的正文内容。 |
| `knowledge_block_sha256` | 本 Run 实际注入的完整 Knowledge Block 字符串之 UTF-8 字节。字符串包含最终发给模型的知识块标题/标识、文档顺序、分隔符及正文，逐字对应 Responses `input` 中的知识片段；不包含用户任务、页面上下文、附件提示或 JSON 请求封装。 | 对照本 Run 实际构造并发送的知识区块。 |
| `manifest_sha256` | 对完整 Manifest 对象做规范 JSON 序列化后计算：UTF-8 编码、`ensure_ascii=False`、`sort_keys=True`、分隔符为 `(',', ':')`。先从对象中排除 `manifest_sha256` 本身及独立的写日志状态，再计算并把结果写回该字段。清单文档顺序保持实际注入顺序。 | 当前 Run 的稳定诊断关联值。相同 Run 的请求/工具事件复用同一 `run_id` 与该 hash。 |

Manifest 字段、解析警告和文档顺序在首次请求前解析完成后冻结。`resolved_at`、Thread/Message/Run 标识及最终注入 Knowledge Block 哈希均纳入同一份清单；Message 写入结果、事务外日志写入结果和 fallback 状态作为独立诊断事件字段，不放入 Manifest、不回写清单、不重算 `manifest_sha256`。因此 Message Savepoint 失败、外部 logger fallback 或后续 Responses/Function 调用都不会改变当前 Run 的关联标识。请求日志在可用时携带相同 `run_id`、`manifest_sha256` 和 `knowledge_block_sha256`。

`knowledge_manifest_resolved` 事件只记录 Manifest 元数据和哈希，不重复记录完整知识正文。Responses 请求本身的实际输入仍按冻结 SRS/TDD 的既有 Runtime 诊断要求记录，并继续受原有敏感信息脱敏及日志配置约束。

### 7.2 记录时机与失败语义

- 完成知识解析及输入构造后、首个 `client.responses.create()` 前，尽可能先将 Manifest 写入当前用户 Message 的 `knowledge_manifest_json`，再调用现有 `runtime_logging.py` 的事务外 `log_runtime_event()` 记录 `knowledge_manifest_resolved`。正常路径下两个写入均早于首个 Responses 请求。
- Message Manifest 的数据库写入必须单独包在 Odoo `env.cr.savepoint()` 中，使用会在保存点范围内完成 ORM flush 的默认保存点语义。`message.write()`/flush 异常必须先逸出该 Savepoint，让 Odoo 回滚本次诊断写入并清理相应 ORM 状态；在 Savepoint 外捕获错误后记录可用的失败诊断并继续 Runtime。不得将异常留在已失败的 Savepoint 内部吞掉，也不得对整个请求事务执行 rollback/commit。
- 该 Savepoint 只保护 Manifest 字段的诊断性写入，不包围用户消息、附件、业务查询、模型请求或整段 Runtime；其目的仅是诊断写入失败时不污染当前数据库事务。
- 应用内 Message 写入失败时仍尝试事务外日志；事务外日志失败时使用现有 logger fallback。任何单纯的诊断日志写入失败都不得终止 Runtime、阻断首个/后续 Responses 请求或丢弃有效用户任务。
- 两处记录均失败时，使用仍可用的诊断通道如实标记证据缺失；若已无可用通道，不得谎报成功留痕，且不得为此新增阻断门禁。
- 若知识解析本身失败，按实际错误写入 `knowledge_manifest_resolution_failed`（如日志通道可用），不得将失败资料放进 Manifest 的“已注入”集合。其他可正常读取的知识仍按既定模式处理。
- 复用既有 Runtime 事务外日志和 fallback；不建设新日志模型、监控平台、异步队列或重试平台。

### 7.3 与 Conversation 历史的边界

Manifest 只记录当前 Message/Run 解析并注入的 Mapping/Skill。OpenAI Conversation 仍可让模型看到同一 Thread 更早轮次的内容及历史知识；Manifest 不表示这些历史内容不存在，也不追踪或清除它们。此 CC 不新增上下文管理、摘要、裁剪或历史知识版本解析机制。

## 8. 权限与数据安全

- Knowledge Resolver 使用当前 Odoo 用户的 ACL、Record Rule 和字段权限读取 Catalog；不使用 `sudo()`、不扩大现有普通用户的目录权限。
- 手工选择 IDs 是用户输入，不作为权限凭据。所有被拒绝或无效的项均不得注入；只将用户本来可读取的已发布正文发给模型。
- Prompt 中的 Mapping/Skill 只属于知识上下文，不能改变 ORM、Worker、文件、网络、View 或其他工具的访问权限。
- Manifest 是诊断/追溯元数据，不存业务数据集或完整知识正文；继续适用现有敏感信息日志脱敏机制。
- 管理员的 Catalog 编辑/发布界面、目录访问组及 Skill 关联维护不在本 CC 重新实现。

## 9. 执行链路

```mermaid
sequenceDiagram
    participant U as User
    participant UI as Existing Agent Composer
    participant C as /wd_agent/send
    participant R as Agent Runtime
    participant K as Knowledge Catalog
    participant M as Message Manifest
    participant L as Existing Runtime Logger
    participant P as OpenAI Responses/Conversation

    U->>UI: Select mode/optional Mapping and Skill; submit task
    UI->>C: task + page context + mode + selected document IDs
    C->>R: persist user Message and invoke run_turn
    R->>K: resolve active published documents as current user
    K-->>R: versions, relationships, metadata and Markdown bodies
    R->>R: apply mode; load Skill mappings; deduplicate; build exact input
    R->>M: Savepoint-wrapped best-effort Message write
    R->>L: write transaction-external manifest event
    R->>P: first Responses request using existing Conversation
    P-->>R: response / function calls
    R->>L: correlate request and function diagnostics with Run/manifest hash
    R-->>UI: stream existing response and final message
```

## 10. 修改范围与交付物

只修改与现有 UI、消息接收和知识输入构造直接相关的最小组件：

- `wd.agent.message`：保存每次提交的知识模式、手工选择 ID 和 Manifest；不加 Run 管理模型。
- 现有 Agent Composer/OWL：显示四种模式，提供所需的 Mapping/Skill 手工多选，并将当前值随任务提交。
- 现有 `/wd_agent/send` Controller：接收并写入用户本次选择，保持已有 Thread 所有权、附件、公司和 CSRF 处理。
- 现有 `agent_runtime.py`：Catalog Resolver、模式合并、Skill—Mapping 自动加载、版本内容构造及 Manifest 写入尝试；移除静态 Markdown 文件作为运行时注入真相源。
- 现有 `runtime_logging.py` 及 Responses/Function 事件上下文：增加 Manifest 哈希关联与非阻断写入行为，不另建日志设施。
- 与上述字段、选择规则、关系加载、Manifest 和日志故障行为直接相关的 L1/L2 测试及实施记录。

交付物为源代码差异、数据库升级、测试/集成证据、运行输入与 Manifest 关联报告、已知限制记录。现有 Catalog 正文、版本和 IP-CC-01 ACL 不做内容迁移或语义变更。

## 11. L1 自动化与 L2 组件集成验收

测试只使用合成知识记录、模拟 Responses 捕获器和现有 Odoo ACL 测试用户；不调用真实模型、不将 Oracle 或 PVT 答案注入 Runtime，不核对业务数据结果。

| 层次 | 验证项 | 验收标准 |
|---|---|---|
| L1 | 四种模式 | Auto、Manual、Auto + Manual、All 各自按本文件语义解析；Manual 有效手选不被 Auto 再过滤；Auto 可得到多份 Mapping/Skill；All 仅覆盖当前用户可读的 active/published 资料。 |
| L1 | Auto 元数据迁移与旧能力保留 | 以现有 Catalog 数据和静态规则夹具验证：六个 Mapping 值不变；四个历史 Auto Skill 的别名/模型提示按对应 Mapping 回填，已有值不覆盖、缺值合并去重且迁移可重复；Package 保持无推测元数据。入库/出库/Project/Stock 任务仍可直接命中既有 Skill。 |
| L1 | Auto 上下文选择 | 使用合成别名、模型提示和当前 Odoo 页面模型验证任务词与上下文可以共同命中多份知识；选择理由可追溯；不命中时为空集合，不退化成全量加载。 |
| L1 | 既有泛订单/复合出入库行为 | 回归当前条件：无具体方向命中时的泛订单条件及既有复合入/出库条件保留，对应 Inbound/Outbound Skill 均进入输入；具体入库/出库命中时不因泛词无条件加入相反方向。普通 Mapping 命中不反向加载全部关系 Skill；新增仅有关系、无自身匹配元数据的 Skill 不会被 Auto 自动加载。 |
| L1 | Skill—Mapping | 一个 Skill 多 Mapping、多个 Skill 共享 Mapping、手选/自动来源重复等情形只向输入加入一份版本；未关联的文档不被推断关联。 |
| L1 | 状态及权限 | Draft、History、inactive、无 current published Version、无权记录不进入输入；能区分有效选择与未加载诊断；不使用 sudo。普通用户不能通过新字段获得 Catalog 写权限。 |
| L1 | 版本快照与内容哈希 | 实际注入正文逐字来自解析时 current published Version；单文档哈希及最终 Knowledge Block 哈希与捕获输入匹配；运行中发布新版本不改动已构造快照。 |
| L1 | Message 持久选择 | 每条用户 Message 保存当次 mode/IDs；缺省 Auto；不同消息的选择彼此独立；不创建 Thread 级或 Run 管理模型。 |
| L1 | Manifest 内容 | Manifest 仅列出实际注入项及其 code/kind/version/hash/source/reason，未加载项在 warnings 中区分；无完整知识正文和业务数据。Manifest 明确当前 Run，不声称包含 Conversation 历史。 |
| L1 | Message Savepoint 回滚 | 在 Manifest `message.write()`/flush 中注入数据库错误及写入后异常；确认异常穿过 Odoo Savepoint 后被外层捕获、局部写入回滚、当前事务仍可查询和继续写入、ORM 缓存状态可继续使用。只回滚 Manifest 写入，不回滚整条用户任务事务。 |
| L1 | 日志失败回退 | 分别注入 Message 写入失败、事务外 logger 写入失败、两者同时失败；确认 Savepoint 回滚后调用现有 fallback、如实保留可用的证据缺失记录；不能因此阻断首个模型请求。 |
| L1 | 三类 SHA-256 口径 | 使用合成正文和确定输入验证 `content_sha256` 是原正文哈希、`knowledge_block_sha256` 是精确注入知识段哈希、`manifest_sha256` 是不含自身和写入状态的规范 JSON 哈希。改变字典键插入顺序不改变 Manifest 哈希；改变模式、版本、内容或 Run 标识应按清单内容影响哈希。日志失败状态变化不改变已生成的 Manifest 哈希。 |
| L2 | Agent UI/Controller/Message | 在真实 Odoo 组件测试中操作四种模式及多选，提交后确认实际用户 Message 保存值；手工输入 IDs 经服务端 ACL/current state 验证。 |
| L2 | Catalog → Runtime → Responses 输入 | 用 Responses 捕获器检查首个请求前解析过程、读取版本、最终注入正文及三类哈希口径均一致；所有请求和 Function 事件复用同一稳定 `run_id`/`manifest_sha256`，Savepoint 或日志写入失败不改变关联值。 |
| L2 | Provider Conversation | 同一 Thread 连续两条 Message 使用已有 Conversation ID；历史上下文由 Provider 机制继承；新 Message 独立记载当次模式/Manifest；不增加历史裁剪或新上下文状态。 |
| L2 | Savepoint、日志及请求事务边界 | 在真实 Odoo cursor/Message 流程中分别注入 Message Manifest 数据库写入失败、事务外 logger 失败及两者同时失败，并由 Responses 捕获器确认首个模型请求仍被调用；当前 cursor/transaction 可继续使用，Savepoint 仅回滚 Manifest 诊断写入；若事务外 logger 成功，应用事务回滚不删除已写的 Manifest 事件。 |
| L2 | 能力边界回归 | 既有工具 Schema、ORM 权限、Thread/Conversation、Runtime Function Calling 和直接 List View 路径保持可用；知识正文不授予权限。 |

### 11.1 退出条件

- 所有适用 L1/L2 项通过；无未解释的知识误注入、越权或 Manifest 与当前 Run 输入不一致。
- 四种模式、Skill 关联 Mapping 自动加载与去重按本 CC 明确语义工作。
- 切换 Runtime 至 Catalog 前完成四个历史 Auto Skill 的元数据迁移；既有具体 Inbound/Outbound/Project/Stock Skill 选择及泛订单/复合入出库行为有回归证据，Package 无推测 Auto 规则，普通 Mapping 命中不展开全部关联 Skill。
- 失败、超时、回滚和日志不可用时按已批准的非阻断语义运行，并把可用证据及缺失清楚记录。
- Runtime 从 Catalog 读取已发布版本；既有 Thread/Conversation 和工具 Schema 未被重建。
- 提交实施与测试报告后结束本 CC。完整用户业务任务及 L3/L4 产品验收保留在 IP-CC-04；不自动启动。

## 12. 风险与已确认边界

1. **Auto 选择受目录元数据质量影响。** 本 CC 使用 Catalog 可维护别名/模型提示、任务文本和当前页面上下文；管理员可继续通过既有 Catalog 维护选择元数据。资料未命中时不默认全量加载，不建设语义检索引擎。
2. **自动关联方向有意单向。** Auto 直接按 Skill 自身选择元数据选择 Skill；被选中的 Skill 加载关联 Mapping。一般 Mapping 命中不反向加载全部关联 Skill。只有 §3.3 明确列出的旧泛订单/复合出入库兼容条件保留为窄范围例外。
3. **Manifest 双写不是跨系统原子事务。** Message Savepoint 和事务外日志各自尽力；二者可能一处成功、一处失败。设计接受该边界，不加事务协调服务或任务门禁。
4. **Conversation 历史不属于本次 Manifest。** 报告不得把本轮清单表述成模型完整知识来源清单。
5. **普通用户权限不变。** 手工选择项受当前 Catalog ACL/Record Rule 约束；不可读、停用或未发布的资料不注入，也不因日志或知识缺失升级用户权限。

## 13. 修订记录

| 版本 | 日期 | 修订内容 | 状态 |
|---|---|---|---|
| v0.1 Draft | 2026-12-08 | 基于冻结 SRS/TDD/Implementation Plan 与已关闭 IP-CC-01，定义四种模式、Catalog Resolver、Skill—Mapping 自动关联、Message Manifest、非阻断日志及 L1/L2 验收 | 评审基本通过 |
| v1.0 | 2026-12-08 | 核查静态 Skill Auto 规则与实际 Catalog 数据，明确四个 Skill 的元数据回填、泛订单兼容分支和单向关系加载；补充 Message Savepoint、三类 SHA-256 口径及 L1/L2 故障验证 | 正式冻结 |
