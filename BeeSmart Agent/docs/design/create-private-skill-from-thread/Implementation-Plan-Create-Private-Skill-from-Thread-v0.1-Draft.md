# Create Private Skill from Thread — Implementation Plan v0.1 Draft

| 文档属性 | 内容 |
|---|---|
| 项目 | Create Private Skill from Thread |
| 需求基线 | [SRS v0.2 Draft](SRS-BeeSmart-Agent-v0.2-Draft.md) |
| 设计基线 | [TDD v0.1 Draft](TDD-Create-Private-Skill-from-Thread-v0.1-Draft.md) |
| 日期 | 2026-12-13 |
| 状态 | 待用户评审；本轮未授权实施 |
| 建议工作项 | 一个完整 CC：CC-CPST-01 |

## 1. 目标与实施单元

在单个 CC 中完成 Thread 内的 Skill 起草入口、助手回复保存为 Private Skill Draft、现有 Catalog 编辑/发布衔接、新 Thread 实际复用及完整验证。复用既有 Thread、Responses Conversation、Private Skill、Knowledge Catalog、OWl Composer、知识解析和 Manifest。

不拆出独立 Skill 生成项目/引擎、规则抽取器、内容验证器、发布审批流、版本管理、Agent Security、独立授权、数据库迁移或后台任务。除本 CC 的最小 UI/模型方法及定向测试外，不改其他产品行为。

## 2. 范围追踪

| SRS | 工作包 | 预期实现/验证 |
|---|---|---|
| FR-42 | WP-1 | 用户可通过普通 Thread 对话请求知识草稿；快捷动作仅填充 Composer，不自动发送。 |
| FR-43–44 | WP-2 | 选定 assistant Message 后创建 Private Skill Document + 首个 Draft Version；打开现有 Catalog 表单，用户编辑正文/元数据并保存。 |
| FR-45–46 | WP-2/WP-3 | 复用原 Publish/版本恢复；不自动发布、不要求任务成功、不新增质量判断。 |
| FR-47–48 | WP-3 | 新 Thread 复用原 Composer 和 Knowledge Resolver；Manifest 显示预期版本与 hash。 |
| FR-49 | WP-2/WP-4 | 使用已有 Private Skill owner/share 规则；验证创建动作不提升权限。 |
| FR-50 | WP-2/WP-3 | 不重传本地全量 Thread/附件；知识生成属于现有 Conversation 的普通 Run。 |

## 3. 工作包

### WP-0：冻结单 CC 范围

- 实施基线为用户评审并批准后的 SRS v0.2、TDD v0.1 和 CC-CPST-01。
- 复核源 Thread、Responses Conversation、Knowledge Catalog 与 Security Policy 的源码状态；复用当前实现，不将本设计变为 Agent Security 变更。
- 明确 CMR 验收任务、数据、模板、模型配置、用户与环境的必要授权。每个真实用户任务单独留报告和调用链路。

### WP-1：Composer 中的知识起草请求

- 在现有 OWL Composer 添加轻量操作，将一段供用户修改的“基于本 Thread 起草可复用 Business Skill”请求填入文本框。
- 不直接调用 OpenAI，不自动提交消息，不构造新的 Responses 输入历史，不新增 Function/API/Conversation。
- 用户点击现有 Send 后仍由 `/wd_agent/send`、`wd.agent.runtime.run_turn` 使用当前 Thread 的 OpenAI Conversation 正常执行。
- 不改全局 Runtime Instructions、Business Skill/Mapping 内容、模型选择或当前 Knowledge Mode 语义。

### WP-2：保存助手回复为 Private Skill 草稿

- 对可保存的非空 assistant Message 展示“保存为 Private Skill”；复用现有 OWL/ORM 服务，传入当前 `message_id`。
- 在 `wd.agent.message` 的新动作方法中进行单记录检查，要求 `role=assistant`、Message 可读、关联 Thread 可访问且属于当前用户、正文非空。
- 使用当前用户 ORM 创建 `wd.agent.knowledge.document`：`kind=skill`、`visibility=private`、owner 为当前用户、系统生成 code；不允许客户端指定 code、owner 或 visibility。
- 调用现有 `action_create_draft()` 生成首个版本，再把选定 assistant 正文及简短来源说明写入 Draft。由既有模型计算内容 SHA-256。
- 返回既有 Knowledge Document Form Window Action。用户从 Versions 页打开 Draft，编辑 Markdown、保存；需要时改 Document 名称/aliases/model_hints/关联/分享，最后调用现有 Publish。
- 不调用 `sudo()`，不将消息全文自动映射到新关系字段，不修改源 Thread/Message/Manifest。

### WP-3：新 Thread 实际复用

- 使用既有 Composer，在新建 Thread Manual 选择已发布 Private Skill；不设置新 Thread 选择的隐式继承。
- 继续走 Controller 现有可见性验证和 Runtime `_resolve_knowledge_documents`，加载当时对当前用户可访问的当前发布版本。
- 验证该次 Run Knowledge Manifest 记录 document ID、version ID、version number、content hash 和来源；不引入新的追踪平台或成功门禁。
- Auto 目录匹配可作为补充验证，但完成技术闭环的主要验收以明确 Manual 选择为准。

### WP-4：定向测试与真实任务验收

- L1 定向自动化覆盖动作权限、assistant/user 角色、不可访问对象、空正文、当前用户 owner、草稿内容与 Hash、草稿状态、不自动发布、分享权限和原有版本不变。
- L2 OWL/ORM/Catalog 集成覆盖快捷请求填入、普通 Responses Run、保存为 Draft、在现有界面编辑/保存/发布、创建全新 Thread 并复用版本。
- L3 真实多轮 CMR：来源 Thread 至少执行两轮 CMR 任务/澄清，生成知识草稿、用户实际编辑、保存、发布；新 Thread 对不同 CMR 任务实际加载并使用该版本一次。
- 实际调用任务逐项形成独立报告与调用链路分析。保留模型、知识/Manifest、Responses/Function、使用量、耗时、异常和交付状态证据。
- 技术验收与业务验收分开。技术组检查权限、Draft/Publish 和复用链；CMR 业务内容及单据质量由用户判断。不创建业务 Oracle、知识验证器或模型任务成功判定门禁。

## 4. 预计代码触点

| 文件/组件 | 变更目的 | 不变内容 |
|---|---|---|
| `wd_agent/static/src/js/wd_agent_action.js` | Composer 快捷请求填入；调用 assistant 消息保存动作并打开 Odoo Action。 | 现有 Thread、发送、知识选择及流式机制。 |
| `wd_agent/static/src/xml/wd_agent_action.xml` | 增加轻量按钮和消息动作。 | 现有消息展示、附件与 Composer 结构。 |
| `wd_agent/models/agent_message.py` | 新增当前用户的 Skill Draft 创建动作。 | Message 数据模型，不增加 Thread 关系/状态字段。 |
| `wd_agent/tests/test_private_knowledge.py` 或独立同目录测试 | 覆盖动作与既有 Private Skill 生命周期/隔离。 | 不要求全模块无关回归作为此功能通过条件。 |
| OWL 现有测试目录 | 验证快捷请求未自动发送及动作可见/调用。 | 不新增前端框架。 |

若源码审查或 L1/L2 暴露必须新增字段/迁移、权限模型、独立 API 或其他组件才能满足 SRS，应停止该扩大项并提交用户评审；不可在本 CC 内自行扩范围。

## 5. 顺序与交付

1. 用户评审并批准 SRS/TDD/CC 基线。
2. WP-1、WP-2 最小实现及 L1 自动化测试。
3. WP-3 UI/Catalog 集成检查，按需修正本 CC 代码缺陷。
4. WP-4 执行已批准的多轮 CMR L3；不得擅自重跑已实际执行的任务。
5. 输出 CC 独立实施报告、定向自动化记录、CMR 任务报告和调用链路分析；报告各列 Technical Delivery、Security、Business Acceptance。

交付物：一个 CC 的产品实现、所需的定向自动化测试与集成结果、真实 CMR 执行报告和本次项目关闭/遗留项记录。此阶段不更新四份核心治理文件，不增加独立架构组件。

## 6. 验收与退出条件

CC 技术交付通过需同时满足：

1. 普通多轮 Thread 请求生成的 assistant 回复可由用户选择并保存为本人 Private Skill Draft。
2. 用户能在现有 Odoo 界面编辑 Skill Markdown 与元数据、保存并通过既有版本动作发布。
3. 新 Thread 可手选并实际加载该发布版本；Knowledge Manifest 与本次版本 ID/hash 相符。
4. 源 Thread/Message/Conversation、既有知识版本及现有授权行为未被意外改写；没有新增 sudo、通用授权或业务方法入口。
5. L1/L2 定向验证通过；真实 CMR 完整链路的执行状态、技术交付与用户业务判断均有据可查。
6. 没有新增独立 Skill 引擎、规则提取器、知识验证器、任务成功门禁、管理平台、版本机制或 Agent Security 工程。

CMR 内容或任务结果由用户评审；Business Acceptance 可独立于 Technical Delivery 记录，不能为了项目关单而由系统推定。

## 7. 风险与处置

| 风险 | 处置 |
|---|---|
| 助手回复包含一次性客户/单据数据而不适合作为复用知识 | 草稿在发布前由用户编辑；系统不自动去敏/验证。验收提醒使用不包含私人业务值的可复用规则；由用户决定披露范围。 |
| Thread 上下文可能很长或含附件 | 不另行导出或重新传输本地历史；起草请求遵循现有 OpenAI Conversation 行为及用户现有数据传输授权。 |
| Skill 发布后未被新 Thread 加载 | 以实际 Manifest 核实发布状态、当前用户可见性和版本，不以界面选中或 Publish 点击代替实际加载证据。该检查只用于验收报告。 |
| 名称/Auto 元数据不足导致无法自动命中 | Manual 选择是现有确定性路径；用户可在现有 Document Form 补充别名和提示，Auto 不作为强制前置条件。 |
| 用户重复保存同一回复 | 每次显式保存动作按现有 Create 语义产生新 Skill。用户可在进入 Catalog 前取消；除非实施证据显示重复创建是实际阻塞，不新增来源关联或去重组件。 |

## 8. 架构治理原则逐项检查

| 原则 | 判断 | 实施处理 |
|---|---|---|
| NP-01 | 符合 | 不建规划器。 |
| NP-02 | 符合 | 用户可编辑普通起草请求。 |
| NP-03 | 符合 | 不以失败无限加组件。 |
| NP-04 | 符合 | 重用知识目录与 Manifest。 |
| NP-05 | 符合 | 不修改全局 Prompt；快捷文本为普通用户请求。 |
| NP-06 | 符合 | 强调可复用知识，用户编辑，避免 CMR 固定答案。 |
| NP-07 | 符合 | 使用现有 My Skills/Catalog/原生表单。 |
| NP-08 | 符合 | 不重传完整本地历史/业务数据。 |
| NP-09 | 不适用 | 无数据集处理改变。 |
| NP-10 | 符合 | 使用 ORM/Record Rules。 |
| NP-11 | 不适用 | 不涉及临时数据集。 |
| NP-12 | 不适用 | 不涉及计算引擎。 |
| NP-13 | 符合 | 不向模型提交完整数据集做计算。 |
| NP-14 | 符合 | 最小 OWL 动作和 ORM 方法。 |
| NP-15 | 符合 | 无知识验证器或业务 Oracle。 |
| NP-16 | 符合 | 安全授权由 ERP 控制，内容判断由用户负责。 |
| NP-17 | 不适用 | Worker 保持不变。 |
| NP-18 | 符合 | 不执行正式业务写入。 |
| NP-19 | 符合 | 复用原生 Odoo UI。 |
| NP-20 | 符合 | 保存 Skill 可选，不改变任务路径。 |
| NP-21 | 符合 | 需求来自明确产品请求。 |
| NP-22 | 符合 | L1–L3 不成为 Runtime 门禁。 |
| NP-23 | 符合 | 诊断沿用现有非阻断语义。 |
| NP-24 | 符合 | Thread、Conversation、Catalog、Manifest 验证复用。 |
| NP-25 | 符合 | 中间阶段以定向自动化/集成为主。 |
| NP-26 | 符合 | 不扩大到 RAG/MCP/多 Agent。 |
| NP-27 | 符合 | 治理表不形成新的产品/审批门禁。 |
| NP-28 | 符合 | 不改变 Function 语义。 |
| NP-29 | 符合 | 操作与失败条件明示。 |
| NP-30 | 符合 | 复用可操作 Odoo 权限/输入错误。 |
| NP-31 | 不适用 | 不改变 Workspace。 |
| NP-32 | 符合 | 实际 Manifest 证明知识加载。 |
| NP-33 | 符合 | 先复用 Responses Conversation 和 ORM。 |

## 9. 评审状态

本计划由源码审查和已存在能力整理形成。只有用户批准后才能据此修改产品代码或运行真实 CMR 任务。本轮仅提交设计文档评审。
