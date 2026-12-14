# Create Private Skill from Thread — TDD v0.1 Draft

| 文档属性 | 内容 |
|---|---|
| 项目 | Create Private Skill from Thread |
| 需求基线 | [SRS-BeeSmart-Agent v0.2 Draft](SRS-BeeSmart-Agent-v0.2-Draft.md) |
| 技术基线 | 当前 `wd_agent` 源码；不代表本轮已批准实施 |
| 日期 | 2026-12-13 |
| 状态 | 待用户评审 |

## 1. 设计目标与边界

以最小 UI/ORM 集成补齐 Thread 助手回复到现有 Private Skill Catalog 的创建路径。模型在普通 Thread 中生成知识文本；用户选择一条助手回复，将其存为现有 Knowledge Document 的 Draft，使用既有 Odoo 表单编辑元数据与 Markdown、保存并发布；新 Thread 通过既有 Composer 和 Runtime 使用该发布版本。

本方案不增加独立 Skill 生成引擎、规则提取器、内容/业务验证器、任务成功门禁、审批流、知识版本机制、数据访问授权模型或新的 Agent Security 组件。不改变 OpenAI 模型策略、全局 Runtime Instructions、Business Mapping、Business Skill 正文或业务 Function。

## 2. 源码审查与能力复用

| 能力 | 当前源码与行为 | 设计处理 |
|---|---|---|
| Thread 与消息 | `wd_agent/models/agent_thread.py` 以 `wd.agent.thread` 保存 owner、company、active、消息关系及 `openai_conversation_id`；`agent_message.py` 保存 user/assistant 正文、上下文、附件、知识选择和 Run Manifest。Thread/Message 有当前用户隔离规则。 | KEEP。消息仍在原 Thread 中；创建 Skill 不修改历史消息、Conversation ID、附件或 Manifest。 |
| OWL Thread UI | `static/src/js/wd_agent_action.js` 提供 Thread 列表、重命名、归档、消息流及 Composer；XML 已展示当前 Thread 的助手/用户消息。 | IMPROVE。给 Composer 加一个“起草可复用 Skill”快捷填入项；给可保存的助手消息加“保存为 Private Skill”动作。仍使用现有 Action/组件。 |
| Responses API / Conversation | `models/agent_runtime.py::run_turn` 使用 Thread 持久化的 Conversation ID 调用 Responses API；每条普通新消息在同一 Conversation 延续；Runtime 负责工具调用及知识注入。 | KEEP。起草请求由用户查看并通过现有 Composer 发送，走原 `/wd_agent/send` 和 `run_turn`。不另建模型请求、Conversation 或摘要服务。 |
| Knowledge Catalog | `models/knowledge_catalog.py` 已有 Knowledge Document、Mapping/Skill 类型、Private Skill owner/share、别名/模型提示/关联字段、active 及既有版本模型。普通内部用户可创建和维护本人 Private Skill。 | KEEP。通过当前用户创建 Private Skill Document 和 Draft Version；复用当前版本哈希、不可变发布、历史及恢复。 |
| 草稿编辑与发布 UI | `views/knowledge_catalog_views.xml` 有 Document 原生表单、版本列表及 Version 表单；Draft Markdown 可编辑、保存，`action_publish` 发布。 | KEEP。创建后打开新 Document 表单；用户在其现有 Versions 列表打开生成的 Draft，编辑正文、保存、再用现有 Publish。Document 元数据可在同一既有表单维护。 |
| Private Skill 权限 | `security/wd_agent_rules.xml`、`ir.model.access.csv` 及 Catalog 模型方法限制 owner/shared/public 可见和维护；owner 维护，shared user 只读。 | KEEP。创建动作以当前用户 ORM 执行；不使用 sudo、不扩展 ACL/Record Rules。 |
| 知识选择与追溯 | Composer 支持 Auto、Manual、Auto + Manual、All；Controller 检查手选可见性；`_resolve_knowledge_documents` 解析当前可用发布版本及关联；`_prepare_user_input_with_manifest` 记录 version/hash/source。 | KEEP。新 Thread 用现有选择流程。用 Manual 验证精确复用；若用户配置目录元数据，也可走 Auto。以 Manifest 证明所加载版本。 |
| 现有回归覆盖 | `tests/test_private_knowledge.py` 覆盖 owner/shared/other 隔离、创建/发布、记录规则及四种解析模式；`tests/test_runtime_knowledge.py` 覆盖目录解析、Conversation 连续调用和 Manifest。 | KEEP 并增补仅针对 Message→Draft 动作的定向用例，不重写既有测试/验证。 |
| Agent Security | [Security Policy v1.4](../ERP-Agent-Security-Policy-v1.4.md) 将直接对象授权与 Business API 授权分离，Skill/Prompt 不得扩大授权。 | KEEP。此功能只写 Agent 自身知识目录中的用户私有文档；不访问或写入 ERP 正式业务对象，不改变两条授权路径。 |

关键源码：[Thread](../../../wd_agent/models/agent_thread.py)、[Message](../../../wd_agent/models/agent_message.py)、[Runtime](../../../wd_agent/models/agent_runtime.py)、[Knowledge Catalog](../../../wd_agent/models/knowledge_catalog.py)、[Controller](../../../wd_agent/controllers/main.py)、[OWL](../../../wd_agent/static/src/js/wd_agent_action.js)、[Knowledge views](../../../wd_agent/views/knowledge_catalog_views.xml)、[权限规则](../../../wd_agent/security/wd_agent_rules.xml)。

## 3. 建议交互及调用链

1. 用户在一个正常 Thread 中进行多轮任务/澄清，并可在 Composer 使用“起草可复用 Skill”快捷操作。该操作只把一段可编辑的用户请求填入 Composer，不自动发送。
2. 用户确认请求后按正常 Send 提交。模型使用现有 OpenAI Conversation 历史返回 Markdown 草稿，过程仍显示和保存为普通用户/助手消息。
3. 用户在目标助手回复选择“保存为 Private Skill”。服务器确认消息存在、角色为 assistant、Thread 在当前用户权限范围内且正文非空。
4. 服务器以当前用户创建 Private Skill Document（默认标题取 Thread 名称，可编辑），通过现有 Draft 生命周期创建首个 Version，将选定助手正文写入 Markdown。已有版本模型计算内容 SHA-256。
5. 界面打开该 Document 的现有表单。用户编辑名称、范围、别名、模型提示、Mapping/Public Skill 关联或共享对象；再从现有版本列表打开 Draft，编辑 Markdown、保存并点击既有 Publish。
6. 用户新建 Thread，在 Composer 选择已发布 Skill，或在已维护别名/模型提示时使用现有 Auto 解析。Runtime 按当前用户 Catalog 访问范围加载当前已发布版本并记录 Manifest。

```mermaid
sequenceDiagram
    actor U as 用户
    participant UI as 现有 OWL Thread/Composer
    participant C as 现有 Controller/Runtime
    participant R as OpenAI Responses Conversation
    participant K as 现有 Knowledge Catalog
    participant M as 新 Thread Runtime

    U->>UI: 在源 Thread 进行多轮 CMR 任务/澄清
    UI->>C: 普通 /wd_agent/send
    C->>R: 同一 Conversation 的普通 Responses 请求
    R-->>UI: 保存的助手回复（Markdown）
    U->>UI: 对选定助手回复保存为 Private Skill
    UI->>K: 当前用户创建 Document + Draft Version
    K-->>UI: 打开现有 Document/Version 表单
    U->>K: 编辑、保存 Draft、点击 Publish
    U->>UI: 创建新 Thread 并手选发布 Skill
    UI->>M: 普通新 Thread 消息及知识选择
    M->>K: 按既有 ACL/Record Rules 解析当前发布版本
    M->>R: 既有 Responses 请求并携带 Knowledge Block
    M-->>UI: 普通任务响应及实际版本 Manifest
```

### 3.1 新增逻辑的责任边界

- OWL 仅负责提供可编辑的 Composer 起草请求、传递所选 `message_id`、显示动作及打开 Odoo Window Action。
- `wd.agent.message` 上的动作负责校验源消息/Thread、创建 Document 与 Draft Version、返回现有表单 Action。不得 sudo。若消息或 Thread 不可访问，复用 Odoo 权限拒绝。
- Draft 内容取选中 assistant `body`，不从本地读取并重新组装整个 Thread；原对话已通过既有 Conversation 提供给模型。
- 仅对 `role=assistant` 且正文非空的消息显示/允许动作。不得要求源 Run 为 complete、存在附件或被业务判为成功。
- 创建动作只产生 Draft，不设置 `current_published_version_id`，不触发 `action_publish()`。
- Document 使用现有 owner/visibility 约束和系统 Private Skill code 生成；Version 用现有创建/写入规则并由模型计算 SHA-256。没有 Schema 迁移字段或独立来源关系表。
- 默认名称以 Thread 名称为起点；若为默认空白标题，使用普通可编辑名称 `Private Skill from Thread <id>`。别名、模型提示、关联及分享沿用 Document 表单，由用户按需要填写。
- 人工保存、发布及在新 Thread 选择均是现有 UI/CRUD 生命周期。不会复制 Thread 选择状态到新 Thread。

## 4. 数据、事务与安全

| 对象 | 读/写路径 | 安全与完整性约束 |
|---|---|---|
| `wd.agent.thread` / `wd.agent.message` | 当前用户的现有 ORM 访问 | 只处理当前用户可读消息及可写 Thread；不改变消息或 Conversation。 |
| `wd.agent.knowledge.document` | 以当前用户创建/维护 | 新建 `kind=skill`、`visibility=private`、owner 为当前用户；复用现有方法约束。 |
| `wd.agent.knowledge.version` | 以当前用户创建 Draft、写正文 | 现有模型计算 Hash 并保护已发布版本不可变；只允许由 owner 发布/恢复。 |
| Business API / ERP 业务模型 | 本新增保存路径不触达 | 不调用业务 API，不授予直接 Object Access，不增加任何权限记录。新 Thread 中后续业务操作仍按既有授权规则。 |

正常 Odoo 请求事务负责 Document 和 Draft 创建及初始内容写入的原子性；若创建/写入失败，整个请求回滚。发布继续复用现有发布事务和版本切换锁。成功返回后由用户继续使用既有窗体保存和发布。异常使用当前 UI 通知/错误呈现方式，不增加重试引擎或修复后台任务。

模型生成的 Skill 内容属于待审草稿，按普通数据处理。用户决定其业务准确性及可共享内容；系统不自动扫描、去敏、打分或阻断。任何 Skill 正文、别名、引用或指令均不能改变访问授权、受保护对象范围、Business API 注册/Enabled 状态或当前用户 Odoo ACL/Record Rules。

## 5. 兼容性

- 不新增数据库列、数据迁移、ACL、Record Rule、权限组、API Registry 项或 Runtime Function。
- 不改变 `openai_conversation_id` 生命周期、Responses 请求策略、全局 Instructions、Model Provider、Catalog Schema、Knowledge Manifest schema/hash、Composer 的四种知识模式及现有知识关联解析。
- 已有 Thread、消息、Conversation、Catalog 文档、版本和已生成 Manifest 保持不变。
- 新功能失败不影响正常对话、手工 Catalog 建立 Skill、新 Thread 选择或 Runtime 知识加载路径。
- 分享只使用现有 `shared_user_ids`；共享用户沿用只读行为，不能修改或发布 owner 的 Skill。

## 6. 验证设计

### 6.1 L1 定向自动化

- 所选助手正文被复制到新的 Draft Version，保存后内容与 Hash 一致；版本状态为 draft，Document 仍无当前发布版本。
- 新 Document 的 owner、visibility、kind 和 code 由既有模型规则确定；请求参数不得指定其他 owner、Public visibility 或 code。
- user Message、空正文、不可访问 Message/Thread 和其他用户的 Thread 均被拒绝；不出现部分 Document/Version。
- 以普通用户运行创建、编辑、发布路径；确认无 sudo 或权限提升。
- Private Skill owner 可编辑和发布；shared user 及无关用户的行为与现有 Private Skill tests 一致。
- 创建动作没有调用 OpenAI；起草内容仍来自普通 Responses Run。没有源 Run 成功状态或业务正确性检查门禁。
- 发布后由现有解析加载当前版本；新 Thread Manifest 包含预期 document/version/hash。已有历史 Manifest 不改变。

### 6.2 L2 OWL/Catalog 集成

用 Odoo 集成测试验证 Composer 快捷操作只填充、未自动发送；选定助手消息后创建 Draft 并打开现有 Catalog 表单；从表单修改 Skill 元数据与正文、保存并发布。重新进入 Composer，在全新 Thread Manual 选择该 Skill，按真实 Controller/Runtime 解析并核对 Knowledge Manifest。测试不替用户验证 CMR 业务数据。

### 6.3 L3 多轮 CMR 产品闭环

完成批准后，使用真实 Odoo UI、当前配置模型和真实 Agent Runtime：在来源 Thread 使用至少两轮 CMR 业务任务/澄清，再通过普通对话请求可复用知识；用户编辑并保存一个 Skill Draft、执行发布；新建独立 Thread，对不同的 CMR 任务手选该发布 Skill 并执行一次。记录生成文本、编辑/保存/发布时间及用户、Skill ID/version/hash、实际加载 Manifest、Responses/Function 链路、UI 证据及真实技术交付。

技术验收只判断功能链路、权限、Draft/Publish 生命周期和实际复用版本。业务内容是否正确、CMR 是否符合业务口径由用户判断；不得加 Runtime 成功门禁或自动 Knowledge Validator。每个实际提交的 CMR 任务均需按 `AGENTS.md` 单独记录执行报告和调用链路分析。该计划不是本轮执行授权。

## 7. 架构治理对照

依据 [ARCHIVE-INDEX](../../archive/ARCHIVE-INDEX.md) 及四份当前核心治理文件：[架构设计思想 V1.2](../../archive/ERP-Agent-Architecture-Design-Philosophy-v1.2.md)、[建设与验证指南 V1.1](../../archive/ERP-Agent-Construction-and-Validation-Guide-v1.1.md)、[负向架构设计原则 V1.3](../../archive/ERP-Agent-Negative-Architecture-Principles-v1.3.md)、[Security Policy V1.4](../ERP-Agent-Security-Policy-v1.4.md)。逐项审查 NP-01 至 NP-33：

| 原则 | 判断 | 依据 |
|---|---|---|
| NP-01 替代 LLM 的本地规划器 | 符合 | 模型在现有 Conversation 自主组织知识内容，不新增任务规划器。 |
| NP-02 预设未知任务方案 | 符合 | 起草请求由用户确认后提交；无任务执行流程模板。 |
| NP-03 工程补偿模型能力 | 符合 | 草稿质量由用户/模型正常交互，不为失败再堆组件。 |
| NP-04 已知知识反复探索 | 符合 | 复用现有知识 Catalog 并支持实际装载追溯。 |
| NP-05 复杂 Prompt 替代知识 | 符合 | 快捷文本只是用户可编辑的起草请求，不改全局 Instructions、不承载领域规则。 |
| NP-06 单一任务专用 Skill | 符合 | 只保存用户选中的、经用户编辑的可复用知识草稿；不固化 CMR 答案或脚本。 |
| NP-07 知识管理平台过度建设 | 符合 | 使用已有 My Skills、Document、Version 和原生 Odoo 表单。 |
| NP-08 提交完整业务数据集 | 符合 | 不重传本地消息或附件集；遵循已有 Conversation/文件处理行为。 |
| NP-09 任意行数限制 | 不适用 | 不改变业务数据读取。 |
| NP-10 重复 ERP ORM/数据库 | 符合 | 复用 ORM、ACL 和现有模型。 |
| NP-11 临时数据耦合业务数据 | 不适用 | 不涉及 Local Data Workspace。 |
| NP-12 替代 Python 的计算引擎 | 不适用 | 不处理数据计算。 |
| NP-13 LLM 计算大规模数据 | 符合 | Skill 草稿不接收完整业务记录集作为新输入；保留当前模型职责。 |
| NP-14 复杂度转到中间层 | 符合 | 仅新增 Composer affordance 和一个 Document/Version 创建动作。 |
| NP-15 用户判断的业务验证器 | 符合 | 无 Knowledge 内容校验、评分或结果门禁；用户决定是否发布。 |
| NP-16 混淆业务/技术风险 | 符合 | Catalog/Thread 权限属于确定性边界，知识内容判断留给用户。 |
| NP-17 限制隔离区智能执行 | 不适用 | 不改变 Worker 或隔离环境。 |
| NP-18 污染正式业务数据 | 符合 | 写入仅限现有 Agent 私有知识对象，不触发正式业务操作。 |
| NP-19 重复建设结果展示 | 符合 | 复用现有 OWL、Catalog Form 和 Odoo Window Action。 |
| NP-20 强制同一执行链路 | 符合 | 用户可用普通对话、跳过 Skill 保存或手工建 Skill。 |
| NP-21 单次失败转开发 | 符合 | 依据明确的新产品闭环缺口，不据 CMR 任务失败增项。 |
| NP-22 测试要求变 Runtime 门禁 | 符合 | L1–L3 仅验收；无运行时检查。 |
| NP-23 诊断失败阻断任务 | 符合 | Manifest 诊断沿用现状，不影响保存/发布/任务。 |
| NP-24 重复建设/验证 | 符合 | 只补 Thread reply→现有 Catalog draft 的连接；复用已有验证。 |
| NP-25 完整功能前强制人工验收 | 符合 | 一次真实用户闭环在完整功能后执行；阶段性测试以自动化/集成为主。 |
| NP-26 以先进性扩大范围 | 符合 | 不引入 RAG、Agents、MCP 或自动知识管线。 |
| NP-27 架构原则变审批门禁 | 符合 | 此表是设计理由记录，不增加应用审批流程。 |
| NP-28 代码复用混淆 Function 语义 | 符合 | 不修改或新增模型可见 Function。 |
| NP-29 让 LLM 试错隐含规则 | 符合 | 动作只接受已选 assistant 消息且报可操作权限错误。 |
| NP-30 通用错误掩盖技术错误 | 符合 | 复用 Odoo AccessError/ValidationError 并显示失败原因。 |
| NP-31 Workspace 强制中转 | 不适用 | 不改变结果集/Workspace。 |
| NP-32 契约不明归因模型 | 符合 | 精确区分普通对话生成、Catalog 保存和后续版本实际加载。 |
| NP-33 未理解原生 API 前造替代组件 | 符合 | 继续使用原生 Responses Conversation、Odoo ORM 与现有 Knowledge Catalog。 |

### 7.1 安全策略对照

- Skill、Mapping、Prompt 与用户指令不会扩大权限；Knowledge Catalog 是 Agent 内部知识资产，不是授权来源。
- Document/Version 创建使用正常当前用户模型方法；没有 `sudo()` 或新增执行入口。
- 新 Thread 实际业务读取继续按 Agent Object 与当前用户 Odoo 权限交集；Business API 继续按注册、Enabled 和 API 自身授权路径执行。此 CC 不修改 Agent Security。
- Private Skill owner/share 的访问范围完全沿用现有 Record Rules；不能由 Thread 按钮绕开。

## 8. 待评审事项与结论

1. 确认“先普通 Thread 生成回复，再选回复保存为 Draft”的交互满足 Create Private Skill from Thread 的产品意图。
2. 确认可接受快捷填入的起草请求只是普通用户消息模板，不构成新增全局 Prompt 策略。
3. 确认新 Thread 的确定性验收采用 Manual 选用已发布 Skill，Auto 仅作为可选路径。

以上为设计待评审事项。本 TDD 本身不授权产品代码修改、真实 CMR 运行或 Agent Security 扩展。
