# CC-CPST-01 — Create Private Skill from Thread v0.1 Draft

| 文档属性 | 内容 |
|---|---|
| 项目 | Create Private Skill from Thread |
| 状态 | Draft，待用户评审和实施批准 |
| 日期 | 2026-12-13 |
| 需求基线 | [SRS-BeeSmart-Agent v0.2 Draft](SRS-BeeSmart-Agent-v0.2-Draft.md) |
| 技术设计 | [TDD v0.1 Draft](TDD-Create-Private-Skill-from-Thread-v0.1-Draft.md) |
| 实施计划 | [Implementation Plan v0.1 Draft](Implementation-Plan-Create-Private-Skill-from-Thread-v0.1-Draft.md) |
| 建议 CC 范围 | 一次完成 Thread 起草、Private Skill Draft 编辑/保存/发布及新 Thread 实际复用闭环 |

> 本 CC 是设计草案，不构成产品代码修改、真实模型任务或业务数据传输授权。

## 1. 目的

用户当前可在 `wd_agent` 手工创建和维护 Private Skill，也能在 Thread 的 Composer 选择已发布 Skill；缺少将 Thread 中模型生成的知识内容直接接入该现有生命周期的轻量路径。本 CC 补齐此路径，使用户能用多轮 CMR 任务和澄清形成可复用知识，在现有 Catalog 中编辑、保存、发布，并在新 Thread 中实际使用。

## 2. 已有能力与源码审查

| 组件 | 已有实现/证据 | 本 CC 复用或补充 |
|---|---|---|
| Thread 与消息 | `agent_thread.py` 保存当前用户/公司、Thread 名称/状态、Messages 和 OpenAI Conversation ID。`agent_message.py` 保存角色/正文、附件、逐消息知识模式/选择及 Manifest。 | 保留 Thread 和消息模型，只增加从可访问 assistant Message 创建 Skill Draft 的服务端动作。 |
| Responses / Conversation | `agent_runtime.py::run_turn` 为 Thread 建立/继续 Responses Conversation，普通多轮用户消息进入同一 conversation；有现成流式响应和 Function Calling。 | 通过 Composer 填入用户可改的起草请求，正常发送；不调用第二个生成引擎或绕过原 Conversation。 |
| Knowledge Catalog | `knowledge_catalog.py` 有 `wd.agent.knowledge.document`、Public/Private Skill、owner/share、别名、model_hints、关联 Mapping/Public Skill、active 及 `wd.agent.knowledge.version`。 | 以当前用户创建私有 Document 和首个 Draft Version；不增加字段或新目录。 |
| 编辑、保存及发布 | `knowledge_catalog_views.xml` 已提供 Document Form、Version 列表、Markdown 草稿编辑表单，以及既有 Publish/Restore 生命周期。 | 打开现有 Document Form，允许用户维护元数据及打开生成的 Draft；复用普通保存和 Publish 操作。 |
| Private Skill 权限 | `wd_agent_rules.xml` 和 Catalog 模型约束限定 Private Skill owner/share 可见性与维护权；owner 可编辑/发布，shared user 只读。 | 创建与保存始终在当前用户 ORM 上下文中。无 sudo、ACL 扩展或跨用户读取。 |
| Composer/知识选择 | `wd_agent_action.js` 与 XML 已加载当前用户可见发布 Skill，支持 Auto、Manual、Auto + Manual、All；`main.py` 验证选择可见性。 | 在新 Thread 继续用既有 Composer；验收用 Manual 选择确保实际 Skill 版本可追溯。 |
| Knowledge Runtime/Manifest | `agent_runtime.py` 解析 active 且有当前发布版本的目录知识，注入本次 Responses Run，并记录 document/version/hash/source Manifest。 | 无 Runtime 改动；以新 Thread Manifest 证明实际调用的 Skill 版本。 |
| 已有相关测试 | `wd_agent/tests/test_private_knowledge.py` 覆盖 Private Skill owner/share 隔离、创建/发布及四种知识模式；`test_runtime_knowledge.py` 覆盖选择、Conversation 续调及 Manifest。 | 复用既有测试；只为新增 Message→Draft 行为补充最小定向用例。 |
| Agent Security | Security Policy v1.4 明确 Skill/Mapping/Prompt 不扩大授权，Object Access 与 Business API 是独立授权路径。 | 不修改 Agent Security；创建 Skill 仅触及 Agent 私有知识对象，后续业务任务照常受原授权约束。 |

主要源码及治理材料：[`agent_thread.py`](../../../wd_agent/models/agent_thread.py)、[`agent_message.py`](../../../wd_agent/models/agent_message.py)、[`agent_runtime.py`](../../../wd_agent/models/agent_runtime.py)、[`knowledge_catalog.py`](../../../wd_agent/models/knowledge_catalog.py)、[`main.py`](../../../wd_agent/controllers/main.py)、[`wd_agent_action.js`](../../../wd_agent/static/src/js/wd_agent_action.js)、[`knowledge_catalog_views.xml`](../../../wd_agent/views/knowledge_catalog_views.xml)、[`wd_agent_rules.xml`](../../../wd_agent/security/wd_agent_rules.xml)、[Security Policy v1.4](../ERP-Agent-Security-Policy-v1.4.md)。

## 3. 目标功能及调用链

1. 用户在源 Thread 中进行多轮 CMR 任务或澄清，在 Composer 选择“起草可复用 Skill”后可修改预填文本，再按普通 Send 提交。
2. 正常 `/wd_agent/send` 把消息传给当前 Thread 的 Responses Conversation。模型可依据现有多轮上下文生成知识草稿。系统不自动汇集或重传整个本地 Thread/附件。
3. 用户在选定的非空助手回复上点击“保存为 Private Skill”。动作仅接受当前用户可访问的 assistant Message，创建当前用户拥有的 Private Skill Document 和 Draft Version，将这条助手正文作为初始 Markdown。
4. Odoo 打开现有 Knowledge Document Form。用户编辑标题、范围、别名、模型提示、关联知识/分享对象，并从现有 Versions 列表打开 Draft，编辑 Markdown、保存。
5. 用户使用现有 Publish 操作发布；不自动发布，不新增质量判定或审批步骤。用户也可放弃草稿。
6. 用户创建独立新 Thread，通过现有 Composer 选择已发布 Skill。Runtime 按现有规则加载当前用户可见的实际版本并记录 Manifest；用户完成一项不同的 CMR 任务。

模型所生成内容仅为草稿；产品不判断知识是否正确、通用、安全或足以完成 CMR。用户决定是否保存、修改、发布和分享。业务结果由用户判断。

## 4. 明确包含与排除

### 包含

- Composer 轻量“起草可复用 Skill”快捷文本，用户确认后才通过现有 Send 调用模型。
- Assistant Message 上的保存动作、当前用户/Thread/角色/正文校验、创建 Document + Draft Version，以及跳转现有 Catalog Form。
- 重用 Odoo 原生 Skill/Version 编辑、保存、发布，使用现有 Skill selection/runtime/manifest。
- L1 定向自动化、L2 OWL/Catalog 集成，以及多轮 CMR L3 闭环报告。

### 排除

- 独立 Skill 生成引擎、业务规则/知识抽取器、知识验证器、模型评分、知识审批流或“任务成功后才能生成/发布”的运行时门禁。
- 新建 Skill 管理/版本管理平台，修改 Knowledge Catalog 数据模型或增加持久化版本状态。
- 自动从所有 Thread/附件/本地业务数据提取并重新发送知识；新增敏感信息检测、自动去敏或清洗器。
- 修改全局 Runtime Instructions、模型路由策略、业务 Mapping/Skill 内容、API Registry、Business API、ORM 工具或 Agent Security。
- 修改 OpenAI Conversation 生命周期，改变现有 Knowledge Manifest 格式，或把源 Thread 的知识选择自动带到新 Thread。
- 新增专用 Worker、RAG/向量数据库、MCP、多 Agent 或独立知识检索平台。

## 5. 最小实现提案

### 5.1 Composer 起草入口

沿用现有 OWL Component，在现有 Composer 增加一个快捷操作：填入“请根据本 Thread 中已确认且可复用的业务知识，起草一份 Markdown Business Skill；将未确认内容标为不确定，不将客户/单据一次性值写成通用规则”。文本可由用户修改；动作不自动发送。用户正常发送后复用既有 Controller、Responses API、Conversation、Runtime Instructions、知识解析、运行记录和错误处理。

### 5.2 保存回复为 Catalog Draft

对非空 assistant 消息显示动作。服务端在当前用户权限下验证 `message.role == assistant`、有正文、Message 可读、Thread 可访问并属于当前用户。不能由前端传入 owner/code/visibility。

模型动作按下列顺序使用现有 Catalog 方法：

1. 以当前用户创建 `kind=skill`、`visibility=private`、`owner_id=env.uid` 的 Document；使用系统现有 code 生成规则，Document 名称预填 Thread 名称或 `Private Skill from Thread <thread_id>`。
2. 调用既有 `action_create_draft()` 创建首个 Draft Version。
3. 将选定 assistant Message 的正文写入 Draft `markdown_body`，使用简短 `change_summary` 说明由 Thread 回复建立初稿；Content SHA-256 由既有模型计算。
4. 返回现有 Document Form Window Action。用户在现有表单中编辑 Document 元数据，从 Versions 页进入 Draft 编辑 Markdown，然后保存/发布。

以上必须由同一当前用户 Odoo ORM 事务完成；异常不得留下不完整 Document。不得 `sudo()`，不写入新授权记录，不创建 source relation 或 deduplication engine。用户再次显式保存视为一次新建动作，不建立隐藏去重状态。

### 5.3 新 Thread 复用

不新增运行时能力。Manual 方式通过当前 Composer 传入新 Thread 每条用户消息的知识选择；现有 Controller 验证可见性，Runtime 从 Catalog 读取实际发布版本及关联 Mapping/Public Skill，并在 Manifest 记录版本与哈希。测试报告核对这一实际链路，不能只依据界面勾选或 Publish 成功提示。

## 6. 安全、权限和数据边界

- Skill 是知识内容，不是授权。Agent Object Access 仍与当前 Odoo ACL/Record Rules 取交集；Business API 仍依注册、Enabled 和 API 自身授权。此 CC 不变更两条路径。
- 按当前用户权限读取自己的 Thread/Message，按现有 Private Skill 权限创建和维护 Catalog 对象。无管理员 sudo、无公共 Skill 或他人 owner 创建选项。
- shared users 仍只能按既有规则读取共享发布 Skill，不能维护或发布 owner 知识。无关用户不得通过创建动作获知他人的 Thread/Message/Skill。
- 模型起草遵循普通请求中的既有数据传输和 Conversation 生命周期。新动作不重传全部本地 Message、附件及业务记录，不新增外发渠道。
- 用户承担内容审核和分享选择；产品无自动内容质量判断、敏感信息拦截或不必要的技术阻断。
- 对任一后续 Business API/直接 Object Access，Skill 正文不得改变其原有授权决策。

## 7. 验收安排

### 7.1 L1 定向自动化

1. 仅 assistant、非空且由当前 Thread owner 可访问的消息可以创建；user message、空正文、不可访问/不存在 Thread 或他人消息被拒绝。
2. 正常用户调用创建 Document 和首个 Draft；owner/visibility/kind/code 均由当前用户模型逻辑设置；没有 sudo。
3. Draft 正文与选定 assistant 正文一致，状态为 `draft`，Hash 正确；Document 没有 current published version；动作本身不触发发布。
4. 保存/编辑/发布沿用现有 Catalog 规则；发布后原版本状态和历史行为沿用既有生命周期。
5. 对其他用户可见性、share read-only、owner edit/publish 与 revoke 行为不回归。
6. 创建动作不产生额外 OpenAI 请求；源 Thread 生成仍使用一轮普通 Responses Run。没有源任务成功状态门禁。
7. 新 Thread 解析出实际发布版本，Manifest 的 ID/version/hash/source 与该版本一致；历史 Manifest 不变。

### 7.2 L2 UI 与 Catalog 集成

- OWL 快捷动作仅填入请求，不自动发送；用户能修改请求后通过普通发送流程生成助手回复。
- 从一条助手回复触发保存，进入现有 Document 表单；完成元数据编辑、Draft 正文编辑、保存和现有 Publish。
- 新建全新 Thread，手工选取该 Skill；使用正常 Runtime 发送消息，实际 Knowledge Manifest 显示发布版本。
- 不新增独立 Wizard/知识管理平台/审批流程；若既有版本行在实际 Odoo UI 无法打开，先采用可用的原生 Window Action 导航，不增造管理组件。

### 7.3 L3 多轮 CMR 验收

需在实施获批后依据 AGENTS.md 确认非生产环境、任务及必要数据授权，然后执行：

1. 建立 **源 Thread A**，用实际 CMR 任务进行多轮交互：首轮完成用户给出的 CMR 任务，至少一轮澄清或修订，让可复用的业务方法在真实对话中形成。每次用户实际提交都分别记录结果与调用链路。
2. 用户在同一 Thread 请求模型起草可复用 Skill，从选定助手回复启动保存；用户在 Catalog 里实际修改标题/元数据或 Markdown，保存 Draft 并发布。
3. 新建 **Thread B**，在不同的 CMR 业务任务上 Manual 选择已发布 Skill 并真实运行一次。Manifest 必须显示预期 Skill 当前发布版本和 hash；实际调用输出可审查。
4. 保留 Thread/Message、Draft/Published version、UI 状态、Knowledge Manifest 和模型调用记录。不得把助手自述视为业务正确性证据。

L3 只验证技术链路和实际模型/工具行为；CMR 业务输出由用户判断。若结果失败，按模型能力、知识、工具、上下文、工程或环境分类；不新增任务成功门禁、不以单次失败自动扩大开发范围，也不擅自重复真实用户任务。

## 8. 交付与关闭条件

实施获批后的单 CC 交付：

- 最小 OWL/Message action 实现及受影响 Odoo 模块的必要升级（预期无新字段/迁移）。
- 与创建动作、现有权限和版本生命周期相关的定向自动化结果。
- Composer → Responses/Conversation → 保存 Draft → 用户编辑/保存 → Publish → 新 Thread 复用/Manifest 的集成记录。
- 每次 L3 CMR 的独立执行报告与调用链路分析，分别报告 Security、Technical Delivery、Business Acceptance。

技术通过条件：L1/L2 通过，L3 实际确认新 Thread 加载目标发布版本且全流程无授权越界；Business Acceptance 由用户单独决定。保留未完成业务验收或历史失败，不以工程状态覆盖。任何未批准的架构、Security、Prompt、Mapping/Skill 或组件范围变更均不属于本 CC。

## 9. 四份核心架构治理文件对照

审查依据为归档索引列出的版本：[架构设计思想 V1.2](../../archive/ERP-Agent-Architecture-Design-Philosophy-v1.2.md)、[建设与验证指南 V1.1](../../archive/ERP-Agent-Construction-and-Validation-Guide-v1.1.md)、[负向架构设计原则 V1.3](../../archive/ERP-Agent-Negative-Architecture-Principles-v1.3.md) 和当前 [Security Policy V1.4](../ERP-Agent-Security-Policy-v1.4.md)。负向原则为架构评审的最高优先级依据。以下逐项记录 NP-01 至 NP-33：

| 原则 | 结果 | CC 依据 |
|---|---|---|
| NP-01 不建替代 LLM 的任务规划器 | 符合 | LLM 在既有 Thread 自主生成，软件只存为目录草稿。 |
| NP-02 不预设未知任务的解决流程 | 符合 | 只提供用户可编辑的起草请求，不编排任务路径。 |
| NP-03 不以本地工程弥补全部模型不足 | 符合 | 不加抽取、质量评分或自我纠错引擎。 |
| NP-04 不让 LLM 重复探索已知知识 | 符合 | 复用 Business Skill Catalog 和 Runtime 的知识加载。 |
| NP-05 不以复杂 Prompt 替代业务知识 | 符合 | 不改全局 Instructions；快捷文本只是单次可编辑用户请求。 |
| NP-06 不为单一验证任务写专用 Skill | 符合 | Skill 是用户编辑的通用知识，避免固化一个 CMR 答案。 |
| NP-07 不过度建设知识管理平台 | 符合 | 复用现有 My Skills、Catalog、版本原生视图。 |
| NP-08 不提交完整业务数据集 | 符合 | 保存动作只使用选定 assistant 回复；不重新上传完整 Thread/附件/业务行集。普通 Conversation 按现状执行。 |
| NP-09 不以任意行数限制代替完整处理 | 不适用 | 不改变业务数据查询/数据集处理。 |
| NP-10 不重复建设 ORM/数据库能力 | 符合 | 复用 Odoo ORM、ACL、Record Rules。 |
| NP-11 不耦合临时数据与业务数据 | 不适用 | 无 Local Data Workspace 变更。 |
| NP-12 不建替代 Python 的数据引擎 | 不适用 | 无计算需求。 |
| NP-13 不让 LLM 执行大规模数据计算 | 符合 | 生成知识不把完整行集作为新请求输入。 |
| NP-14 不将复杂度转入中间层 | 符合 | 只增加 Composer 文本动作与一条 Catalog 创建方法。 |
| NP-15 不以验证器替代用户判断 | 符合 | 不检查 Skill 对错；用户编辑/发布和业务结果判断。 |
| NP-16 不混淆业务与技术风险 | 符合 | 强制保护访问权限，内容质量留在用户/LLM 责任。 |
| NP-17 不过度限制隔离区智能执行 | 不适用 | Worker/CI 不变。 |
| NP-18 不允许智能程序污染正式业务数据 | 符合 | 仅创建 Agent 知识记录，不执行正式业务写入。 |
| NP-19 不重复建设结果展示 | 符合 | 使用 OWL Thread 和 Odoo 原生 Window/Form Views。 |
| NP-20 不强制所有任务同一执行链路 | 符合 | 用户可不创建 Skill；任务照常执行。 |
| NP-21 不把单次失败直接转成开发需求 | 符合 | 功能依据是明确的 Thread→Catalog 链路需求。 |
| NP-22 不把开发验证转为 Runtime 门禁 | 符合 | L1/L2/L3 只用于本 CC 验收。 |
| NP-23 诊断写入失败不阻断任务 | 符合 | 继续采用既有 Manifest/日志语义，不新增阻断条件。 |
| NP-24 不重复已成立能力 | 符合 | 仅补最小链接，重用 Conversation、Catalog、版本、选择及 Manifest。 |
| NP-25 完整功能前不强制人工验收 | 符合 | 中间阶段以定向测试为主；L3 在完整 UI 闭环后执行。 |
| NP-26 不以架构先进性扩大范围 | 符合 | 不含 RAG、MCP、多 Agent、工作流或独立平台。 |
| NP-27 不将原则转成新审批门禁 | 符合 | 本表是设计说明，不增加产品审批流程。 |
| NP-28 不混淆复用代码和 Function 语义 | 符合 | 不增加/改变 Business Function。 |
| NP-29 不靠模型反复试错理解隐含规则 | 符合 | 明确保存动作要求 assistant Message 和现有 Odoo 编辑/发布过程。 |
| NP-30 不用通用错误掩盖技术问题 | 符合 | 使用现有 Odoo 错误语义，验证可定位失败条件。 |
| NP-31 不强制 Workspace 中转 | 不适用 | 不涉及结果集。 |
| NP-32 不在契约不明时归因模型 | 符合 | Manifest 核验发布版本的实际加载；分开模型生成与目录保存问题。 |
| NP-33 未理解原生平台前不建替代组件 | 符合 | 复用原生 Responses Conversation、Odoo ORM 及 Catalog 生命周期。 |

### 9.1 Security Policy v1.4 对照

1. **直接数据访问授权：** 此 CC 不改业务读取；之后的 CMR 任务仍受 Agent Object 与当前 Odoo 用户 ACL/Record Rules 共同约束。
2. **Business API 授权：** 此 CC 不增删 API；仍由注册/Enabled 入口和 Business API 自身调用者、操作、返回范围逻辑控制。
3. **Thread/Knowledge 对象：** 利用当前用户自身的 Thread、Message 与 Private Skill ORM 权限。无 sudo、无代替用户访问和越权分享。
4. **知识内容：** Skill/用户消息不得改变授权范围、API Enabled 或安全规则。编辑/发布是知识生命周期操作，不是业务数据授权。
5. **新增组件边界：** 不增加权限模型、ORM 拦截器、通用 sudo 开关、数据授权绑定或安全建设范围。

## 10. 版本记录

| 版本 | 日期 | 说明 | 状态 |
|---|---|---|---|
| v0.1 Draft | 2026-12-13 | 初稿：基于源码及核心架构治理文件，定义一个 CC 完成 Thread→Private Skill→新 Thread CMR 复用链路。 | 待评审 |

**评审决定：** ____________________________________
