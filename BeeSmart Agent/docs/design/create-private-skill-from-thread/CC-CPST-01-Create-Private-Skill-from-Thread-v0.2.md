# CC-CPST-01 — Create Private Skill from Thread v0.2 Frozen

| 文档属性 | 内容 |
|---|---|
| 项目 | Create Private Skill from Thread |
| 状态 | Frozen — implementation authorized |
| 日期 | 2026-12-13 |
| 需求基线 | [SRS-BeeSmart-Agent v0.3 Frozen](SRS-BeeSmart-Agent-v0.3.md) |
| 技术设计 | [TDD v0.2 Frozen](TDD-Create-Private-Skill-from-Thread-v0.2.md) |
| 实施计划 | [Implementation Plan v0.2 Frozen](../../implementation/CC-CPST-01/Implementation-Plan-Create-Private-Skill-from-Thread-v0.2.md) |
| 前一版本 | [CC-CPST-01 v0.1 Draft](CC-CPST-01-Create-Private-Skill-from-Thread-v0.1-Draft.md) |
| 实施范围 | 一个 CC 完成 Create Skill → 用户编辑/保存/发布 → 新 Thread 实际复用 |

**冻结记录：** 用户于 2026-12-13 明确指示“冻结文档，进入实施”。此 CC 授权本文件列出的产品代码与定向自动化测试范围。真实 CMR/LLM 任务及业务数据传输须在具体测试前另行核对授权。

## 1. 目的

用户应能在 Thread 顶部点击 **Create Skill**，直接让该 Thread 的 LLM 生成完整 Skill Draft，并在现有 Private Skill Form 中继续编辑、保存和发布。生成内容包括 Name、Description、Markdown Content、Public Skill 引用建议及 Business Mapping 引用建议。发布后，用户能在新的 Thread 中使用该 Skill。

本版本纠正 v0.1 中把产品能力缩减为 Composer 提示词和普通回复转存的问题。Thread 按钮是产品入口；Composer 快捷文本或人工选择助手消息均不能替代它。

## 2. 源码审查与 Conversation 确认

| 现有能力 | 已确认的实际行为 | 本 CC 的处理 |
|---|---|---|
| Thread/Conversation | Thread 保存 `openai_conversation_id`；现有 Runtime 用同一 Responses Conversation 延续多轮任务文本与持久化的工具交互/结果。 | 这是 Create Skill 的主要任务上下文，继续复用同一 Conversation，不新建会话。 |
| 每轮 Knowledge Block | 既有知识正文可由 Runtime 每轮单独放进 Responses `instructions`，不保证成为 Conversation 持久消息。 | 从该 Thread 每轮 Message 的 Knowledge Manifest 恢复任务实际用过的必要版本正文。 |
| 文件附件 | Thread 原始文件在 Odoo Attachment；Provider 上临时文件会在一次 Run 结束后清理。 | 按需重新挂载相关且当前用户可读的源 Thread 附件。 |
| Knowledge Catalog | 当前模型记录可读的 Knowledge Document/Version、名称、scope、code、类型、别名/提示、关系和发布状态；现有权限规则决定用户可见范围。 | 给模型必要的候选元数据，供它建议引用现有 Public Skill/Mapping。 |
| Private Skill Form/生命周期 | 现有 Document Form、Draft Version、Markdown 编辑、Publish、Version 和 Sharing 已可用。 | 直接复用；Description 对应 `scope`，正文对应 Draft `markdown_body`，引用对应 `public_skill_ids` 与 `mapping_ids`。 |

**确认结论：** 现有 Conversation 能提供多轮对话及已持久化工具交互的任务上下文，并作为完整任务上下文的主干；它本身不含所有由 `instructions` 单独注入的知识正文、历史附件二进制或完整目录候选信息。为了让模型获得完整且与当前权限一致的生成输入，专用操作应在复用该 Conversation 的同时，通过本地 Messages/Manifest/Attachment/Catalog 补齐必要信息。此做法仅重用已有数据和权限机制，不增加生成/知识检索组件。

## 3. 一条 CC 的目标调用链

1. Thread 顶部显示 **Create Skill**。用户点击后立即触发该 Thread 的专用 Create Skill 操作。
2. OWL 沿用现有 Controller/SSE 和 Runtime 调用设施，但提交明确的 `create_skill` 操作；不把提示词填入 Composer，不等待用户再次点击 Send，也不要求手选普通 Assistant 回复。
3. 服务端确认当前用户有权访问该 Thread，并以同一 Responses Conversation 加载多轮及工具交互历史。
4. 按当前用户权限，从 Thread Messages/Manifests 重新读取必要的历史知识正文；按需重挂载必要本地附件；向模型提供当前用户可读的 active、published Public Skill 与 Business Mapping 候选元数据。
5. 模型输出完整 Skill Draft 数据：`name`、`description`、`markdown_content`、`public_skill_codes[]`、`mapping_codes[]`。
6. 服务端将字段映射到现有 Private Skill Document 和首个 Draft Version，解析可用引用并打开现有 Private Skill Form。生成结果不自动发布。
7. 用户可在现有表单编辑所有内容及引用、保存 Draft、使用现有 Publish/Version/Sharing 操作。
8. 用户创建新 Thread，通过现有 Composer 选择发布的 Skill；既有 Resolver 实际装载并由 Knowledge Manifest 记录版本、哈希和来源。

```mermaid
sequenceDiagram
    actor U as 用户
    participant UI as Thread 顶部按钮
    participant C as Controller/SSE
    participant R as 现有 Runtime/Conversation
    participant D as 本地 Manifest/Attachment/Catalog
    participant K as 现有 Private Skill Form/Catalog
    participant N as 新 Thread

    U->>UI: 点击 Create Skill
    UI->>C: create_skill(thread_id)
    C->>D: 按当前用户权限取得必要补充上下文
    C->>R: 同一 Responses Conversation + 专用操作
    R->>D: Manifest 知识/附件/引用候选
    R-->>C: 五类完整 Skill Draft 字段
    C->>K: 创建 Document + Draft Version 并打开表单
    U->>K: 编辑所有字段与引用、保存、发布
    U->>N: 新 Thread 选择 Skill 并执行任务
    N->>K: 现有 Resolver 加载当前发布版本
    N-->>U: 既有 Manifest 记录 ID/version/hash/source
```

## 4. 明确包含与排除

### 包含

- Thread 顶部 Create Skill 按钮直启专用生成操作。
- 同一 Responses Conversation 与必要的本地 Manifest 知识、附件及候选目录元数据。
- LLM 生成 Name、Description、Markdown Content、Public Skill 和 Business Mapping 引用建议。
- 生成字段及可识别引用预填至现有 Private Skill Document/Draft。
- 用户通过现有表单编辑全部生成字段/引用、保存、发布及分享。
- 新 Thread 选择发布 Skill、实际运行并核实 Manifest。
- 定向自动化、UI/Catalog 集成和经授权的多轮 CMR 产品闭环。

### 排除

- Composer 快捷提示词作为 Create Skill 功能实现、助手普通回复转存流程。
- 独立 Skill 生成引擎、抽取器、知识验证器、独立 Wizard、版本管理机制、任务成功门禁或自动发布。
- 新的知识索引/目录、权限模型、ACL/Record Rule、安全组件、数据库字段或迁移。
- 全量 Thread/附件导出、完整 ERP 业务数据集重传、自动去敏或内容扫描。
- 修改全局 Prompt、模型策略、Mapping/Skill 内容、Business API、Agent Security 或其他无关功能。

## 5. 最小实施提案

### 5.1 UI 与调用

- 复用现有 OWL Thread 标题区，在顶部加入按钮；在忙碌或不可访问状态下按现有 UI 方式禁用/显示错误。
- 点击按钮调用现有 Controller/SSE 的专用 `create_skill` 操作，继续调用现有 Runtime 和 Responses API。
- 操作提示属于单次功能输入，不修改全局 Instructions。按钮触发后直接生成；不要求用户输入或发送 Composer 提示词。

### 5.2 上下文准备

- 复用同一个 Conversation 的多轮用户/助手消息和持久化工具交互结果。
- 从本地逐消息 Manifest 取本 Thread 实际使用过的知识版本，按当前用户访问规则加载必要正文。
- 按任务需要从本地 Thread 重新读取并上传当前用户可读的原始附件。
- 读取当前用户可见且 active、已发布的 Public Skill 和 Business Mapping 候选，仅提供生成建议所需的 code/name/scope/别名/模型提示等元数据。
- 不把所有历史文件或完整业务记录集发给模型；不绕过撤权或访问范围。

### 5.3 生成、映射及既有表单

| 模型输出 | 现有目标 |
|---|---|
| Name | Document `name` |
| Description | Document `scope` |
| Markdown Content | 首个 Draft Version 的 `markdown_body` |
| Public Skill codes | Document `public_skill_ids` |
| Mapping codes | Document `mapping_ids` |

通过现有 Responses 请求返回结构化字段。实现只做必要响应解码、模型字段到 Catalog 字段映射、按候选 code 解析现有可读记录；这不是知识验证。无效或撤权候选不关联，向用户提示后可通过现有表单编辑。按当前用户 ORM 创建私有 Document 和 Draft Version，原子写入；出错回滚，不留半成品。随后打开现有表单，用户可修改所有生成字段及关联关系。

Description 沿用现有 `scope`，不新增独立描述字段。版本、分享、发布、哈希和运行时解析沿用当前 Catalog 机制。

## 6. 安全及数据边界

- Thread、Message、Manifest 知识、附件和目录候选均按当前用户现有权限读取。
- 新 Skill 默认 Private 且 owner 为当前用户；创建不使用 sudo，不提升 ACL。
- Object Access 继续与当前 Odoo ACL/Record Rules 取交集；Business API 授权仍由注册 API 及 API 自身负责。Skill 文字和关联建议不产生授权。
- 模型生成数据需按现有数据传输授权使用；本轮设计不构成实际数据发送授权。
- 完成操作需写入完整 Draft 字段；无法解码或无法创建时报告错误并回滚，不判断草稿业务正确性。
- 用户自行决定编辑、保存、发布和分享；系统不加内容质量/任务成功判定或自动发布门禁。

## 7. 验收安排

### 7.1 L1 定向自动化

- Thread 顶部按钮正确显示并调用专用操作；不通过 Composer 填词/普通 Send 完成功能。
- 操作续用同一 Conversation；确认本地 Manifest 知识、必要附件和目录候选各按当前用户权限读取。
- 五类字段正确生成/映射；候选 code 仅关联当前请求可见且可用的目录记录。
- 当前用户创建的 Document 为私有且 owner 正确；Version 是 Draft；没有 sudo、半成品或自动发布。
- 用户可在现有窗体修改五类字段/引用、保存和发布。
- 未授权 Thread/知识/附件/候选无法通过该功能访问；失败保持可诊断。
- 新 Thread 实际加载指定发布版本且 Manifest 与 ID/version/hash/source 一致。

### 7.2 L2 UI 与 Catalog 集成

- 从真实 Thread 顶部点击按钮开始流程并通过现有 SSE/Responses Runtime 完成。
- 核实完整草稿五类字段及引用在现有 Private Skill Form 预填。
- 用户从该窗体改动 Name、Description、Markdown、Public Skill 和 Mapping，保存 Draft 并发布。
- 新建独立 Thread 选择发布版本，实际发起 Responses/Function 链路，核查运行 Manifest。

### 7.3 L3 多轮 CMR 闭环

完整功能交付并获得真实任务及数据传输授权后，在非生产测试环境进行一次多轮 CMR 任务/澄清；点击 Create Skill 生成完整草稿，用户编辑、保存和发布；之后在不同的新 Thread 中使用该版本完成另一个已批准的 CMR 任务。逐次记录模型、工具、Manifest、文档/version/hash、技术交付和业务判定。

业务质量由用户判断。验收不得因输出内容/CMR 业务失败新增成功门禁或扩展生成组件；不得未经授权重复任务。此安排是未来实施验收，不是本轮执行授权。

## 8. 单 CC 交付与关闭条件

CC 实施后需提交：产品实现、定向自动化结果、UI/Catalog 集成证据、新 Thread 实际复用 Manifest，以及每项真实 CMR 的独立执行报告和调用链路分析。报告分别列明 Security、Technical Delivery、Business Acceptance。

Technical Delivery 通过条件：按钮直启、上下文可追溯、模型生成完整五类字段、现有表单编辑/保存/发布、新 Thread 实际加载，以及权限和事务行为符合设计。Business Acceptance 独立记录用户判断。未通过项保留执行事实，不改写历史记录。

## 9. 四份核心架构治理文件对照

审查依据为 [架构设计思想 V1.2](../../archive/ERP-Agent-Architecture-Design-Philosophy-v1.2.md)、[建设与验证指南 V1.1](../../archive/ERP-Agent-Construction-and-Validation-Guide-v1.1.md)、[负向架构设计原则 V1.3](../../archive/ERP-Agent-Negative-Architecture-Principles-v1.3.md) 与 [Security Policy V1.4](../ERP-Agent-Security-Policy-v1.4.md)。

| 原则 | 判断与依据 |
|---|---|
| NP-01 | 符合：不建替代 LLM 规划器。 |
| NP-02 | 符合：不预设未知业务流程。 |
| NP-03 | 符合：不新增模型不足补偿引擎。 |
| NP-04 | 符合：复用既有 Knowledge Catalog/Manifest。 |
| NP-05 | 符合：单次操作提示不替代业务知识、不改全局 Prompt。 |
| NP-06 | 符合：生成可复用知识而非固定任务答案。 |
| NP-07 | 符合：使用现有 Form、Draft、Publish 和 Sharing。 |
| NP-08 | 符合：仅传必要上下文，不传完整业务集。 |
| NP-09 | 不适用：无查询完整性变化。 |
| NP-10 | 符合：使用 Odoo ORM 和现有授权。 |
| NP-11 | 不适用：不涉及临时业务数据。 |
| NP-12 | 不适用：不建设计算引擎。 |
| NP-13 | 符合：不向 LLM 提交全量业务行集。 |
| NP-14 | 符合：中间层只编排既有组件，不推理。 |
| NP-15 | 符合：无知识验证器，用户判断。 |
| NP-16 | 符合：技术安全与业务内容判断分离。 |
| NP-17 | 不适用：不变更隔离环境。 |
| NP-18 | 符合：写 Agent Knowledge，不写 ERP 业务对象。 |
| NP-19 | 符合：复用 Thread UI 和 Catalog Form。 |
| NP-20 | 符合：普通任务可不创建 Skill。 |
| NP-21 | 符合：由明示需求驱动，不按单次失败扩建。 |
| NP-22 | 符合：验收不成为 Runtime 门禁。 |
| NP-23 | 符合：诊断缺失不阻断普通任务。 |
| NP-24 | 符合：仅连接现有 Conversation 和 Catalog。 |
| NP-25 | 符合：完整功能后进行获批闭环。 |
| NP-26 | 符合：不增 RAG、MCP、多 Agent 或新平台。 |
| NP-27 | 符合：治理检查不形成产品审批流。 |
| NP-28 | 符合：不改变 Business Function 语义。 |
| NP-29 | 符合：操作契约和上下文来源明确。 |
| NP-30 | 符合：错误需保留可定位信息。 |
| NP-31 | 不适用：不变更 Workspace。 |
| NP-32 | 符合：明确 Conversation/Manifest/Attachment/Catalog 边界。 |
| NP-33 | 符合：复用 Responses、ORM 和 Catalog 原生 API。 |

### 9.1 Security Policy v1.4 对照

1. 直接对象访问仍与当前 Odoo 用户 ACL/Record Rules 取交集。
2. Business API 仍依注册/Enabled 与 API 自身调用者授权和数据范围执行。
3. Thread、Message、Knowledge Catalog 仅通过当前用户授权上下文读取/写入，不 sudo。
4. Skill/Mapping/Prompt 仅是知识内容，不授予数据访问权限。
5. 本 CC 不新增权限模型、通用 sudo 开关、ORM 拦截器或其他 Security 组件。

## 10. 版本记录

| 版本 | 日期 | 说明 | 状态 |
|---|---|---|---|
| v0.1 Draft | 2026-12-13 | 初稿将功能简化为 Composer 快捷文本及普通回复转存。 | 历史版本保留 |
| v0.2 | 2026-12-13 | 恢复顶部按钮直接生成完整字段/引用的原始需求；明确同 Conversation 与本地知识上下文组合，并复用现有表单生命周期。用户指示冻结并开始实施。 | Frozen |

**评审决定：** ____________________________________
