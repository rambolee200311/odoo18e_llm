# Create Private Skill from Thread — Implementation Plan v0.2 Frozen

| 文档属性 | 内容 |
|---|---|
| 文档 | CC-CPST-01 Implementation Plan |
| 版本 | v0.2 |
| 状态 | Frozen |
| Baseline validity | VALID |
| 项目 | Create Private Skill from Thread |
| 模块 | BeeSmart Agent / wd_agent |
| 需求基线 | [SRS v0.3 Frozen](../../design/create-private-skill-from-thread/SRS-BeeSmart-Agent-v0.3.md) |
| 技术设计 | [TDD v0.2 Frozen](../../design/create-private-skill-from-thread/TDD-Create-Private-Skill-from-Thread-v0.2.md) |
| CC | [CC-CPST-01 v0.2 Frozen](../../design/create-private-skill-from-thread/CC-CPST-01-Create-Private-Skill-from-Thread-v0.2.md) |
| 日期 | 2026-12-13 |
| 批准/基线记录 | [Baseline Record](Baseline-Record.md) |
| 前一版本 | [Implementation Plan v0.1 Draft](../../design/create-private-skill-from-thread/Implementation-Plan-Create-Private-Skill-from-Thread-v0.1-Draft.md) |
| 实施单元 | 一个完整 CC：CC-CPST-01 |

## 0. 冻结与首个 CC 门禁

用户于 2026-12-13 明确指示“冻结文档，进入实施”；批准记录见 [Baseline Record](Baseline-Record.md)。

| 门禁项 | 结果与依据 |
|---|---|
| SRS | PASS — v0.3 Frozen；需求含义见 FR-42 至 FR-50。 |
| DDD | N/A — 本 CC 仅集成现有 Thread、Responses Conversation、Message Manifest、Attachment 和 Knowledge Catalog；不引入新领域实体、状态机或业务不变量。 |
| Technical Verification | N/A — 复用现有 Responses Conversation、Runtime、ORM 和 Catalog；源码审查已确认上下文与持久化边界。专用操作的 Odoo 集成行为由本 CC 定向测试验证。 |
| TDD | PASS — v0.2 Frozen，引用同一 SRS 基线。 |
| Implementation Plan | PASS — 本版 Frozen，追溯阶段和拟建 CC 完整。 |
| 计划阶段与 CC 映射 | PASS — CC-CPST-01 是唯一拟建 CC，覆盖本计划全部阶段。 |
| 本 CC 已有失败测试项 | NONE — 此功能尚未实施/执行；不把其他 CC 的历史失败结果归并或改写。 |

**门禁结论：** READY FOR IMPLEMENTATION。自动化测试/模块升级须先完成本地 Docker 数据库与服务核对；真实模型/CMR 业务数据传输需单独确认任务和授权。

### 0.1 上游与条件项基线

| 权威/输入 | 版本 | 状态 | 位置/决定 |
|---|---|---|---|
| SRS | v0.3 | Frozen | docs/design/create-private-skill-from-thread/SRS-BeeSmart-Agent-v0.3.md |
| DDD | N/A | 不触发 | 无新增领域模型/不变量；理由见本节门禁表。 |
| Technical Verification | N/A | 不触发 | 只复用当前 Odoo/Responses/Catalog 能力；源代码行为已审查，集成行为纳入 CC 测试。 |
| TDD | v0.2 | Frozen | docs/design/create-private-skill-from-thread/TDD-Create-Private-Skill-from-Thread-v0.2.md |
| CC | CC-CPST-01 v0.2 | Frozen | docs/design/create-private-skill-from-thread/CC-CPST-01-Create-Private-Skill-from-Thread-v0.2.md |

### 0.2 实施前置条件

| 前置项 | 要求/证据 | 状态 |
|---|---|---|
| 源码与设计基线 | 使用上述 Frozen SRS/TDD/CC；无额外安全或业务规则变更。 | READY |
| 本地 Odoo/Docker 环境 | 按项目 dev-env/ipcc03-l2 手册确认 Compose、服务、挂载、端口、数据库、Filestore 及并发访问约束。 | 待核对后运行 |
| 测试数据库 | 确认非生产用途和测试写入范围；不从凭据或配置输出秘密。 | 待核对后运行 |
| 模型数据授权 | 真实模型/CMR 任务仅在具体输入及数据传输授权明确后运行。 | 运行前另核 |

### 0.3 阶段与拟建 CC 映射

| 阶段 | 范围 | 拟建 CC | 依赖/阶段门禁 |
|---|---|---|---|
| Phase 1 — Dedicated operation and context | Thread 顶部按钮、专用 create_skill 操作、Conversation + Manifest/Attachment/Catalog 上下文。 | CC-CPST-01 — 本版完整范围 | Frozen baselines；输入/访问权限定向测试通过后进入表单集成。 |
| Phase 2 — Draft prefill and reuse | 五类字段映射、现有 Form 编辑/保存/发布、新 Thread Manifest 复用及获授权的真实任务验收。 | CC-CPST-01 — 同一 CC | Phase 1；自动化/集成完成；真实任务另需授权。 |

**依赖：** Phase 1 → Phase 2。两个阶段均属于一个 CC，不拆分额外架构组件。

## 1. 目标与实施单元

一个 CC 完成 Thread 顶部 Create Skill 按钮、专用生成操作、现有 Responses Conversation 上下文使用、完整 Skill Draft 生成、预填现有 Private Skill Form、编辑/保存/发布及新 Thread 实际复用。

复用已有 OWL Thread、Controller/SSE、Runtime/Responses Conversation、Message Manifest、Odoo Attachment、Knowledge Catalog、Draft/Publish/Version/Sharing 和 Resolver。不得将功能实现为 Composer 提示词快捷键或普通回复转存。

不建设独立生成引擎、规则抽取器、知识验证器、独立 Wizard、版本机制、任务成功门禁、权限模型或 Agent Security 组件；不改产品代码中无关部分、全局 Prompt、模型策略、Mapping/Skill 内容或现有知识生命周期。

## 2. 源码审查结论与上下文准备

- `wd.agent.thread.openai_conversation_id` 和现有 Runtime 延续多轮 Responses Conversation，可复用对话和持久化工具交互历史。
- 分轮 Knowledge Block 通过 Responses `instructions` 注入；本地 Message Manifest 指向该轮实际知识版本。执行 Create Skill 时按 Manifest 与当前用户权限重读必要 Catalog 正文。
- Thread 附件在 Odoo 本地保存；上传到 Provider 的文件在 Run 结束后清理。仅对本次 Skill 生成必需且当前用户可读的附件按需重新挂载。
- 生成引用建议所需候选来自当前用户可见、active 且已发布的 Public Skill 与 Business Mapping；只取必要目录元数据。
- 上述是复用 Thread/Message/Manifest/Attachment/Catalog 组装单次请求。它不建立新的检索、索引、抽取或全量数据转发组件。
- Catalog 现有 `scope` 表示 Description，Version `markdown_body` 保存内容，`public_skill_ids` 与 `mapping_ids` 保存可编辑引用。

## 3. 范围追踪

| SRS | 工作包 | 交付 |
|---|---|---|
| FR-42 | WP-1 | 每个可访问 Thread 顶部有 Create Skill；点击直接启动专用生成操作。 |
| FR-43、FR-46、FR-47 | WP-2 | 同一 Conversation 加本地 Manifest 知识、必要附件和目录候选；均按当前用户权限取用。 |
| FR-44、FR-45 | WP-3 | LLM 生成 Name、Description、Markdown Content、Public Skill 和 Mapping 引用建议；映射到现有 Document/Draft 字段并打开现有表单。 |
| FR-48 | WP-3 | 用户编辑全部生成字段与引用、保存 Draft 并按既有 Publish 发布；无质量/任务成功门禁。 |
| FR-49 | WP-4 | 新 Thread 复用既有选择、Resolver 和 Manifest 验证已发布版本。 |
| FR-50 | WP-1 至 WP-4 | 沿用 Catalog 权限，不扩大 Object/Business API 权限。 |

## 4. 工作包

### WP-0：冻结 CC 边界

- 实施依据为评审批准后的 SRS v0.3、TDD v0.2 和 CC-CPST-01 v0.2。
- 保持单 CC；无关功能与架构治理文件不纳入改动。
- 真实任务须在完整功能交付后依批准的非生产环境、用户及数据授权执行。

### WP-1：Thread 顶部按钮和专用操作

- 在 Thread 标题/顶部区域加入 **Create Skill** 按钮。
- 点击直接触发明确的 `create_skill` 操作并沿用现有 Controller/SSE 与 Runtime 调用设施。
- 不填入 Composer，不要求手动发送提示词，不依赖用户选择一条普通 Assistant Message。
- 不改变普通 Send、Conversation 生命周期、全局 Runtime Instructions、工具或模型策略。
- UI 正常显示进行中、成功打开表单或可定位的错误状态；不添加重试平台或执行成功门禁。

### WP-2：同 Conversation 上下文拼装

- 继续该 Thread 的现有 Responses Conversation，使用其多轮消息和工具交互历史。
- 从 Thread Messages 的 Knowledge Manifest 定位本任务已使用的 Catalog 知识，当前用户可读时重新加载必要版本正文。
- 按需重新挂载本地 Thread 中对该任务必要且当前用户可读的附件。
- 从当前用户可见、active 且已发布的 Public Skill/Business Mapping 中提供建议所需最少元数据。
- Conversation、Manifest、附件、候选各有明确来源；不将全部本地消息、附件或 ERP 行集合并上传。

### WP-3：生成完整草稿并预填 Catalog

- 专用生成操作令模型返回 Name、Description、Markdown Content、Public Skill codes 和 Mapping codes。
- 对响应做必要 JSON 解码并用 code 对齐本次请求中提供且当前用户可读的候选；这是现有记录绑定，不是知识正确性验证。
- 以当前用户 ORM 创建 Private Skill Document：name、scope、现有关系字段按模型输出预填；调用现有 Draft 生命周期将正文写入首个 Draft Version。
- 一次事务中建立完整 Document/Draft，失败回滚，不产生半成品。新 Document 默认私有、owner 当前用户，无 sudo。
- 创建后打开现有 Private Skill Form。用户可编辑所有字段和引用、保存 Draft、使用既有 Publish/Version/Sharing。
- 不新增字段、模型、Wizard、索引、去重状态或发布门禁。

### WP-4：新 Thread 复用与验收

- 在新 Thread 通过原 Composer 选择已发布 Private Skill。
- Runtime 按现有 Resolver/权限读取并在 Manifest 记录实际 Document、Version、Hash、Source。
- 对应 L1/L2 验证覆盖直接按钮操作、上下文来源、五类字段/引用映射、表单编辑发布及新 Thread 实际加载。
- 完整功能交付后，获批执行多轮 CMR 实际闭环；记录技术链路和用户业务判断，二者分开。

## 5. 预计代码触点

| 文件/组件 | 预期用途 | 限制 |
|---|---|---|
| `wd_agent/static/src/xml/wd_agent_action.xml` | Thread 顶部 Create Skill 按钮。 | 不把入口放在 Composer 快捷文本中代替。 |
| `wd_agent/static/src/js/wd_agent_action.js` | 调用 `create_skill`、显示状态并打开现有 Odoo Window Action。 | 沿用现有 OWL/Action，不新增 Wizard。 |
| `wd_agent/controllers/main.py` | 接入当前用户授权的专用操作与 SSE/响应。 | 不新增通用模型方法或访问授权通路。 |
| `wd_agent/models/agent_runtime.py` | 同 Conversation 执行生成；读取 Manifest、必要附件及候选上下文。 | 不改全局策略、普通 Run 语义或业务 Function。 |
| `wd_agent/models/knowledge_catalog.py` / 相关模型方法 | 以当前用户建立现有 Document/Draft 并映射字段/引用。 | 不 sudo、不新增 schema/ACL。 |
| `wd_agent/tests/test_runtime_knowledge.py`、`test_private_knowledge.py` 及 OWL 集成测试 | 定向覆盖新操作、上下文、字段和闭环。 | 不重跑与此需求无关的完整历史验收。 |

若实现需要新增数据库字段、知识引擎、模型策略、权限组件或超出单 CC 的架构修改，应停在最小可交付边界并提交评审。

## 6. 实施与验收顺序

1. SRS/TDD/计划/CC 冻结并完成门禁记录。（已完成）
2. WP-1/WP-2 实现专用入口并验证 Conversation、本地 Manifest、附件、目录候选各自的来源和权限。
3. WP-3 生成完整字段，预填现有 Document/Draft，并验证用户可编辑及保存/发布。
4. WP-4 进行定向自动化、OWL/Catalog 集成与新 Thread Manifest 验证。
5. 获得真实任务授权后再执行多轮 CMR 闭环；每个真实任务单独形成执行报告及调用链路分析。
6. 汇总 CC 实施报告，分别记录 Security、Technical Delivery、Business Acceptance。

用户已授权进入实现。本轮执行限于本 CC 代码、定向自动化及获准的本地集成验证；未经单独确认不运行真实 CMR/LLM 业务任务。

## 7. 验收与退出条件

- Thread 顶部按钮直接启动一次专用 Create Skill 操作；不得要求 Composer 填词、Send 或手选普通助手回复。
- 模型生成 Name、Description、Markdown Content、Public Skill 引用建议、Business Mapping 引用建议，且五类结果预填到现有 Catalog 对应字段/关系。
- 源任务上下文使用同一 Conversation，并按需结合当前用户可访问的本地 Manifest、附件和目录候选。
- 用户能在现有 Private Skill Form/Version UI 编辑全部字段及引用、保存 Draft、发布并使用现有 Sharing。
- 全新 Thread 可实际加载发布版本，Manifest 与目标版本及内容 hash 一致。
- 创建操作无 sudo、无权限扩大、无不完整持久化记录；无知识质量门禁或源任务成功条件。
- 无新增独立引擎、验证器、Wizard、版本机制、任务成功门禁、权限模型或 Agent Security 组件。

Technical Delivery 验收仅覆盖功能调用、数据映射、权限、现有生命周期和新 Thread 实际复用。CMR 内容质量与业务是否接受由用户单独判断。

## 8. 架构治理原则逐项对照

审查依据：[架构设计思想 V1.2](../../archive/ERP-Agent-Architecture-Design-Philosophy-v1.2.md)、[建设与验证指南 V1.1](../../archive/ERP-Agent-Construction-and-Validation-Guide-v1.1.md)、[负向架构设计原则 V1.3](../../archive/ERP-Agent-Negative-Architecture-Principles-v1.3.md)、[Security Policy V1.4](../ERP-Agent-Security-Policy-v1.4.md)。

| 原则 | 判断与依据 |
|---|---|
| NP-01 | 符合：无替代 LLM 的本地规划器。 |
| NP-02 | 符合：不预设未知业务任务解决流程。 |
| NP-03 | 符合：不新增补偿生成/验证引擎。 |
| NP-04 | 符合：重用已用知识 Manifest 与现有 Catalog。 |
| NP-05 | 符合：请求指令不替代领域知识、不改全局 Prompt。 |
| NP-06 | 符合：用户编辑可复用知识，不固化单次 CMR 答案。 |
| NP-07 | 符合：复用 My Skills、Catalog、Version 和 Form。 |
| NP-08 | 符合：只传必要上下文，不上传完整业务集。 |
| NP-09 | 不适用：不变更查询结果完整性策略。 |
| NP-10 | 符合：复用 Odoo ORM。 |
| NP-11 | 不适用：不涉及临时数据工作区。 |
| NP-12 | 不适用：不新增计算引擎。 |
| NP-13 | 符合：不让模型处理全量业务行集。 |
| NP-14 | 符合：薄 UI/调用拼装，不在中间层实现推理。 |
| NP-15 | 符合：无知识验证器，用户判断。 |
| NP-16 | 符合：安全责任与知识质量责任分别处理。 |
| NP-17 | 不适用：不改 Worker/隔离执行。 |
| NP-18 | 符合：仅写 Agent 知识资产，不操作 ERP 业务数据。 |
| NP-19 | 符合：复用现有 UI/表单。 |
| NP-20 | 符合：普通任务不依赖 Create Skill。 |
| NP-21 | 符合：由明确需求驱动，不由一次失败扩项。 |
| NP-22 | 符合：测试结果不成为运行时门禁。 |
| NP-23 | 符合：诊断缺失不阻止普通任务。 |
| NP-24 | 符合：只连接已存在 Thread 与 Catalog 能力。 |
| NP-25 | 符合：完整功能后执行获批真实闭环。 |
| NP-26 | 符合：不增加 RAG、MCP、多 Agent 或独立平台。 |
| NP-27 | 符合：原则审查不新增产品审批机制。 |
| NP-28 | 符合：不更改 Business Function 语义。 |
| NP-29 | 符合：专用操作及其上下文来源明确。 |
| NP-30 | 符合：解析、权限和生成失败需可定位。 |
| NP-31 | 不适用：不改变 Workspace。 |
| NP-32 | 符合：明确 Conversation、Manifest、Attachment、Catalog 的边界。 |
| NP-33 | 符合：先复用 Responses、ORM 和 Catalog 原生能力。 |

## 9. 评审状态

本计划基于源码审查和 v0.3 SRS / v0.2 TDD，按用户指示冻结。产品代码实施与定向自动化已获授权；真实 CMR/业务数据发送另行确认。

| 版本 | 日期 | 说明 | 状态 |
|---|---|---|---|
| v0.1 Draft | 2026-12-13 | Composer 快捷文本及普通回复转存的初稿。 | 已保留历史 |
| v0.2 | 2026-12-13 | 改为顶部按钮直启专用生成，完整五类输出及上下文重组；用户指示冻结并进入实施。 | Frozen |
