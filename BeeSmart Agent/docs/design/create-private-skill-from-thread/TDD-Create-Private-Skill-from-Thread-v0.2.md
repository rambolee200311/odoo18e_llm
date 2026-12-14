# Create Private Skill from Thread — TDD v0.2 Frozen

| 文档属性 | 内容 |
|---|---|
| 项目 | Create Private Skill from Thread |
| 需求基线 | [SRS-BeeSmart-Agent v0.3 Frozen](SRS-BeeSmart-Agent-v0.3.md) |
| 技术基线 | 当前 `wd_agent` 源码；本 TDD v0.2 已按用户指示冻结并批准进入实施 |
| 日期 | 2026-12-13 |
| 状态 | Frozen |
| 前一版本 | [TDD v0.1 Draft](TDD-Create-Private-Skill-from-Thread-v0.1-Draft.md) |

**冻结记录：** 用户于 2026-12-13 明确指示“冻结文档，进入实施”。此 TDD 锁定 Thread 顶部专用操作、同一 Conversation 与本地上下文重组、现有 Catalog 字段映射及现有 Draft/Publish 生命周期；任何偏离先更新并批准新 TDD 版本。

## 1. 设计目标与边界

在每个 Thread 顶部提供 **Create Skill** 操作。点击后直接启动本 Thread 的知识生成流程，并通过同一 Responses Conversation 生成完整 Skill Draft：Name、Description、Markdown Content、Public Skill 引用建议和 Business Mapping 引用建议。服务端将结果预填到现有 Private Skill Document 和 Draft Version，随后打开现有表单，用户可编辑所有生成字段与引用、保存并按既有流程发布。

Composer 快捷提示词和将普通助手回复转存都不能替代此产品功能。实现可以复用现有 OWL Action、Controller/SSE、Responses Runtime、Conversation 和 Knowledge Catalog，但 Create Skill 必须是按钮直接触发的专用操作，不要求用户先在 Composer 拼写提示词或另行选择普通回复。

不增加独立 Skill 生成引擎、规则提取器、知识验证器、独立 Wizard、版本系统、任务成功门禁、权限模型或 Agent Security 组件。不改全局 Runtime Instructions、模型策略、Business Mapping/Skill 内容或其他业务功能。

## 2. 源码审查与能力复用

| 能力 | 当前源码与行为 | 设计处理 |
|---|---|---|
| Thread 与 Conversation | `wd.agent.thread` 保存 owner/company、消息关系及 `openai_conversation_id`。Runtime 用该 ID 延续同一 Responses Conversation，其中包括多轮对话和工具交互结果。 | KEEP。Create Skill 使用该 Thread 与同一 Conversation，不创建第二个模型会话。 |
| 每轮知识上下文 | Knowledge Block 在每次 Responses 请求中经 `instructions` 单独注入；不保证作为 Conversation 历史持久保存。每条 `wd.agent.message` 的 `knowledge_manifest_json` 保存已用知识的文档、版本、hash、来源等指针。 | Create Skill 从目标 Thread 的 Manifest 重新解析必要知识正文，并遵守当前用户对 Catalog 的访问权限。 |
| 附件 | Odoo Message/Attachment 保留本地附件。Runtime 上传到 Provider 的附件会在 Run 完成后清理；Conversation 不保证长期持有历史二进制文件。 | 仅对该 Thread 的相关、当前用户可读附件按需重新挂载到这次生成 Run；不提交完整业务数据集。 |
| 知识目录 | `wd.agent.knowledge.document` 有 name、scope、kind、visibility、关联 Public Skills/Mappings、owner/share、active 及已发布版本；候选需遵从现有当前用户可见范围。 | 把必要候选元数据传给模型供引用建议；服务端将返回的候选 code 解析为现有关系记录。 |
| Thread UI 与发送链路 | `wd_agent_action.js` 和 XML 提供 Thread 标题区域、Composer、普通 Send 与流式状态。 | 在 Thread 顶部增加 Create Skill 按钮；按钮直接调用现有传输/Runtime 链路的专用操作，不使用 Composer 快捷提示词作为实现。 |
| Draft 与现有表单 | Catalog 提供 Private Skill Document、Draft Version、可编辑 Markdown、Publish、Version 和 Sharing。Document 的 `scope` 可承载 Description；`public_skill_ids`、`mapping_ids` 承载引用。 | 使用现有模型和表单写入/编辑/保存/发布，不增加知识目录字段、Wizard 或版本机制。 |
| 当前用户权限 | Thread/Message/Catalog 现有 Record Rules 与模型方法执行用户隔离和 owner/share 约束。 | 全部读取、候选解析及 Draft 创建以当前用户权限运行；不使用 sudo、不扩 ACL/Record Rules。 |
| 已有测试 | `test_private_knowledge.py` 覆盖私有知识隔离、版本及发布；`test_runtime_knowledge.py` 覆盖 Resolver、Conversation 和 Manifest。 | 增补 Create Skill 专用操作、字段映射、引用解析、UI 与新 Thread 复用的定向覆盖。 |

主要源码：[Thread](../../../wd_agent/models/agent_thread.py)、[Message](../../../wd_agent/models/agent_message.py)、[Runtime](../../../wd_agent/models/agent_runtime.py)、[Knowledge Catalog](../../../wd_agent/models/knowledge_catalog.py)、[Controller](../../../wd_agent/controllers/main.py)、[OWL](../../../wd_agent/static/src/js/wd_agent_action.js)、[Knowledge views](../../../wd_agent/views/knowledge_catalog_views.xml)、[权限规则](../../../wd_agent/security/wd_agent_rules.xml)。

### 2.1 Conversation 上下文边界

现有 Conversation 能提供知识生成所需的多轮任务文本和持久化的工具交互历史，是生成的主上下文。它本身不能保证包含分轮通过 `instructions` 注入的 Knowledge Block、历史附件二进制或目录中所有可引用项的元数据。因此生成调用按以下来源拼装必要输入：

1. 复用该 Thread 的 Responses Conversation 历史及工具结果。
2. 从本地 Thread Message 的 Knowledge Manifest 找到该任务实际使用的知识版本；按当前用户权限从现有 Catalog 读取必要正文。
3. 按需读取该 Thread 中相关且当前用户可读的本地附件，再通过现有附件上传路径用于这一次 Run。
4. 从当前用户可见、active 且已发布的 Public Skill/Business Mapping 中取最少必要候选元数据，用于生成引用建议。

这只是复用现有 Message、Manifest、Attachment、Catalog 和权限规则组装一次请求，不建立新索引、检索引擎或全量 Thread 导出器。若某个历史对象已不再对当前用户可读，不绕过权限重新取得它。

## 3. 操作流程与调用链

1. 用户在 Thread 顶部点击 **Create Skill**。按钮仅在 Thread idle 且该用户有权访问该 Thread 时可用。
2. OWL 通过现有 Controller/SSE 调用一个明确的 `create_skill` 操作，携带 Thread ID；不填充 Composer，不要求手动 Send，也不接受客户端提交 owner、code、visibility 或 Knowledge Document ID。
3. 服务端检查 Thread 当前用户访问权，读取同一 Conversation ID、本地 Message Manifest、必要附件和当前用户可见的目录候选；将本次操作指令和必要上下文交给现有 Runtime。
4. Runtime 沿用同一个 OpenAI Responses Conversation。单次操作提示要求模型返回一个 Skill Draft 数据对象，至少包含：

   - `name`
   - `description`
   - `markdown_content`
   - `public_skill_codes`（可为空）
   - `mapping_codes`（可为空）

   候选引用以现有 Catalog code 对齐，模型不能提交任意数据库 ID。Responses API 请求和流式处理沿用现有实现；不引入第二套模型调用或生成组件。

5. 服务端将模型字段映射到既有模型：创建 `kind=skill`、`visibility=private`、owner 为当前用户的 Document；将 name 写入 `name`，description 写入 `scope`，引用建议解析到 `public_skill_ids` 和 `mapping_ids`；通过现有 `action_create_draft()` 建立首个 Draft 并写入 `markdown_content`。
6. 该操作完成后，UI 打开现有 Private Skill Document Form。用户可修改 name、description/scope、正文和全部引用关系，保存 Draft；之后用现有 Publish、Version 和 Sharing 操作。
7. 在新 Thread 选择并使用已发布 Skill，继续使用当前 Resolver、Responses 请求及 Knowledge Manifest。

```mermaid
sequenceDiagram
    actor U as 用户
    participant UI as Thread 顶部 Create Skill
    participant C as 现有 Controller/SSE
    participant R as 现有 Runtime/Responses Conversation
    participant L as 本地 Message/Manifest/Attachment/Catalog
    participant K as 现有 Private Skill Catalog
    participant N as 新 Thread Runtime

    U->>UI: 点击 Create Skill
    UI->>C: create_skill(thread_id)
    C->>L: 按当前用户权限组装必要上下文
    C->>R: 同一 Conversation + 专用生成操作
    R->>L: 读取本次生成所需的 Manifest 知识、附件、候选元数据
    R-->>C: 完整 Skill Draft 字段与引用 code
    C->>K: 创建 Document + Draft Version
    K-->>UI: 打开现有 Private Skill Form
    U->>K: 编辑全部字段/引用、保存、发布
    U->>N: 新 Thread 选择发布 Skill 并执行任务
    N->>K: 现有 Resolver 加载可访问发布版本
    N-->>U: 现有 Manifest 记录版本/hash/source
```

## 4. 生成结果映射与失败处理

| 生成字段 | 现有 Catalog 字段 | 用户可编辑位置 |
|---|---|---|
| Name | `wd.agent.knowledge.document.name` | 现有 Document Form |
| Description | `wd.agent.knowledge.document.scope` | 现有 Document Form |
| Markdown Content | Draft `wd.agent.knowledge.version.markdown_body` | 现有 Version Form |
| Public Skill 建议 | Document `public_skill_ids` | 现有 Document Form |
| Business Mapping 建议 | Document `mapping_ids` | 现有 Document Form |

API 数据传输需从本次操作响应中取得完整字段后再创建记录。服务端只做 JSON 解码、字段到既有模型的映射及按 code 查找当前可访问候选，这是传输/关联处理，不构成知识验证器。不存在的、不可访问的或不属于提供候选集的 code 不会变成关系；UI 应显示未解析引用提示，用户仍可在现有表单自行选择。不得静默绑定任意 ID。

若模型结果无法解码或缺少建立现有 Draft 必需的数据，操作失败并清楚提示；不创建半成品 Document/Version。此为持久化所需的数据完整性处理，不评估 Skill 正确性、质量、通用性或业务任务成败。成功生成的草稿不自动发布。

## 5. 数据、事务与安全

| 对象 | 路径 | 约束 |
|---|---|---|
| Thread/Message/Conversation | 现有 Thread、当前用户 ORM 与 Runtime | 对话继续原 Conversation；本操作不重写旧消息或 Manifest。 |
| 历史知识 | Message Manifest → Catalog | 重新加载与任务相关的已用知识；执行当前 ACL/Record Rules。 |
| 附件 | 当前用户可读的本地 Thread Attachment → 现有上传流程 | 只上传本次生成必要附件；尊重既有外部传输授权和清理行为。 |
| 候选目录 | 当前用户可读的 active、已发布 Public Skill/Mapping | 向模型提供建议所需的最小元数据；目录候选不授权业务数据访问。 |
| 新 Private Skill | 当前用户 ORM 创建 Document + Version | owner 为当前用户、私有可见性、既有 code/版本方法；无 sudo。 |
| ERP 正式业务模型 | 本功能不新增写路径 | Object Access 和 Business API Access 不变；Skill 引用不能扩大权限。 |

读取、生成及 Document/Draft 创建的异常按现有 Odoo 请求与 Runtime 错误处理反馈。Document 与 Draft 创建在同一事务内；失败整体回滚。发布由用户在现有表单另行触发，沿用现有事务与版本不变规则。没有新 ACL、Record Rule、权限组、模型字段、访问门禁或后台任务。

## 6. 兼容性

- 不新增数据库列、迁移、Catalog 模型、ACL/Record Rule 或 Runtime Function。
- 不改变 Conversation ID 生命周期、普通 Send 行为、全局 Instructions、模型策略、Knowledge Manifest 格式或四种 Knowledge Mode。
- 新建 Draft 的 Name/Description/Content/引用建议使用现有字段及表单；既有 Draft/Published/Version/Sharing 行为保持原样。
- 用户可跳过 Create Skill，继续普通 Thread、手工创建 Skill 和使用现有 Catalog。

## 7. 验证设计

### 7.1 L1 定向自动化

- Thread 顶部操作授权、Thread ownership/access、busy/idle 和错误状态正确；点击直接调用 `create_skill`，没有 Composer 快捷填词或二次普通 Send 前置条件。
- 专用操作使用同一 Conversation ID；输入具备多轮消息/工具交互、逐消息 Manifest 知识、必要本地附件及候选元数据。
- 五类生成字段分别映射到现有 Name、scope、Draft markdown、Public Skill 和 Mapping 关联；code 解析只允许候选中当前可读记录。
- 用户可用现有 UI 编辑五类字段，保存 Draft 并以既有动作发布；创建时不自动发布、不调用 sudo。
- Thread 不可访问、候选被撤权、附件不再可读、生成输出不能用于建立记录时，保留清楚错误且不留下不完整 Document/Version。
- 新 Thread 以现有机制加载目标发布版本，Manifest 的 ID/version/hash/source 正确；既有 Security/Knowledge tests 不重复建设。

### 7.2 L2 OWL/Catalog 集成

用 Odoo 集成测试验证 Thread 顶部按钮、专用操作与现有 SSE/Responses Conversation、表单跳转；检查字段和引用预填；在现有表单改动所有生成值、保存、发布；再在全新 Thread 实际选择已发布 Skill 并确认 Manifest。不得以 mock 单元测试代替整个交互链路。

### 7.3 L3 多轮 CMR 产品闭环

实施获批后，按用户授权在非生产环境用多轮 CMR 任务形成源 Thread 上下文。点击 Create Skill 后实际生成完整字段，用户编辑、保存、发布；使用不同的新 Thread 实际调用该 Skill 一次。分别记录技术链路、实际加载 Manifest 和用户业务判断。生成错误内容不构成新的技术门禁，CMR 业务正确性由用户判断。

## 8. 架构治理对照

依据 [ARCHIVE-INDEX](../../archive/ARCHIVE-INDEX.md)、[架构设计思想 V1.2](../../archive/ERP-Agent-Architecture-Design-Philosophy-v1.2.md)、[建设与验证指南 V1.1](../../archive/ERP-Agent-Construction-and-Validation-Guide-v1.1.md)、[负向架构设计原则 V1.3](../../archive/ERP-Agent-Negative-Architecture-Principles-v1.3.md) 和 [Security Policy V1.4](../ERP-Agent-Security-Policy-v1.4.md)，逐项检查 NP-01 至 NP-33：

| 原则 | 判断与落实 |
|---|---|
| NP-01 | 符合：使用 LLM 生成，不增加本地规划器。 |
| NP-02 | 符合：不预设未知业务任务流程。 |
| NP-03 | 符合：不为模型能力增加补偿引擎。 |
| NP-04 | 符合：复用已用知识 Manifest 与 Catalog。 |
| NP-05 | 符合：请求指令仅限单次操作，不修改全局 Prompt 或以其替代业务知识。 |
| NP-06 | 符合：保存可复用知识，不生成单次任务专用结果。 |
| NP-07 | 符合：使用现有 Catalog、Draft、Publish 和原生表单。 |
| NP-08 | 符合：只重组必要上下文与附件，不上传完整业务数据集。 |
| NP-09 | 不适用：不改变业务查询完整性。 |
| NP-10 | 符合：使用现有 Odoo ORM。 |
| NP-11 | 不适用：不引入临时数据 Workspace。 |
| NP-12 | 不适用：无数据计算。 |
| NP-13 | 符合：不把完整业务行集作为新生成输入。 |
| NP-14 | 符合：控制器编排仅复用数据源和传输，不承担知识推理。 |
| NP-15 | 符合：无知识验证器，用户判断并发布。 |
| NP-16 | 符合：权限与内容质量责任分开。 |
| NP-17 | 不适用：不变更 Worker/隔离区。 |
| NP-18 | 符合：只创建 Agent 知识资产，不写 ERP 业务数据。 |
| NP-19 | 符合：复用现有 Thread 和 Catalog 表单。 |
| NP-20 | 符合：不要求普通任务必须创建 Skill。 |
| NP-21 | 符合：基于明确产品需求，不由单次任务失败扩项。 |
| NP-22 | 符合：验证不形成 Runtime 门禁。 |
| NP-23 | 符合：诊断/Manifest 缺失不阻止正常任务。 |
| NP-24 | 符合：仅增加原生 UI 到现有目录的生成连接。 |
| NP-25 | 符合：完整功能后执行一次获批的真实闭环。 |
| NP-26 | 符合：不引入向量库、RAG、MCP 或多 Agent。 |
| NP-27 | 符合：原则检查不构成用户审批流程。 |
| NP-28 | 符合：不增改业务 Function 语义。 |
| NP-29 | 符合：按钮动作、输入和数据源清晰，不让模型试错隐式规则。 |
| NP-30 | 符合：错误可定位，不以通用成功状态掩盖解析/权限失败。 |
| NP-31 | 不适用：不改变 Workspace。 |
| NP-32 | 符合：区分 Conversation、Manifest、Attachment 与目录候选的数据来源。 |
| NP-33 | 符合：复用 Responses API、Odoo ORM 和 Catalog 原生生命周期。 |

### 8.1 Security Policy 对照

- 直接对象访问继续与当前用户 Odoo ACL/Record Rules 取交集；Business API 继续检查自身注册/授权并负责业务数据范围。此功能不改授权路径。
- Thread、Message、Manifest 引用、附件及目录候选均按当前用户权限读取；不使用 sudo。
- 生成引用建议只是知识关联，不得扩大 Object Access、Business API Access 或用户数据范围。
- 不新增权限模型、通用 sudo、ORM 拦截、ACL/Record Rule 或其他 Security 组件。

## 9. 评审结论

本版将产品功能界定为 Thread 顶部按钮触发的完整 Skill Draft 生成和现有表单预填。Conversation 是多轮任务及工具历史的主上下文，但本地附件、每轮知识正文和目录候选需按当前用户权限由既有 Odoo 数据重组。已按 CC-CPST-01 v0.2 的实施授权进入代码实现；真实 CMR 运行和业务数据传输仍须另行确认具体任务和授权。

| 版本 | 日期 | 说明 | 状态 |
|---|---|---|---|
| v0.1 Draft | 2026-12-13 | 最初提出 Composer 提示词和普通助手回复转存的方案。 | 已保留历史 |
| v0.2 | 2026-12-13 | 恢复顶部 Create Skill 原始需求；生成完整字段及引用建议；定义 Conversation 上下文补充、现有表单映射和新 Thread 复用；用户指示冻结，用作 CC-CPST-01 v0.2 实施基线。 | Frozen |
