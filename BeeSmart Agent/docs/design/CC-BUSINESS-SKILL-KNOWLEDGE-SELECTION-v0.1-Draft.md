# CC-BUSINESS-SKILL-KNOWLEDGE-SELECTION v0.1 Draft

| 文档属性 | 内容 |
|---|---|
| 项目 | BeeSmart Agent (`wd_agent`) |
| 状态 | 用户验收通过；CC 已关闭。受影响知识解析 L1 与 UI L2 通过；模块全量回归保留 3 FAIL / 7 ERROR（非本 CC 变更） |
| 日期 | 2026-12-10 |
| 需求基线 | 冻结 SRS v1.0；本地局部修订：[SRS-BeeSmart-Agent-v1.0-Knowledge-Selection-Revision-Draft.md](../SRS-BeeSmart-Agent-v1.0-Knowledge-Selection-Revision-Draft.md) |
| 实施授权 | 用户于 2026-12-10 明确批准实施本 CC |

> 本文曾作为 Draft 提交；用户现已授权实施。本次执行不改变产品 Runtime 门禁。

## 1. 目标

将普通用户的知识选择入口从 Mapping/Skill 混合选择改为 Skill-only：

**用户选择 Business Skill，Runtime 按现有 Skill—Mapping 关系加载必要的 Mapping。**

保留 Auto、Manual、Auto + Manual、All 四种模式，保留现有知识目录、版本、关联、权限、Runtime、Knowledge Manifest 和 Odoo Conversation。对未关联 Skill 的 Mapping，保留现有 Auto 模式的独立发现路径，避免现有 Auto 任务能力退化。

## 2. 源码审查与当前行为

本审查依据当前 `wd_agent` 源码，以及 [IP-CC-02 Runtime Knowledge Selection v1.0](IP-CC-02-Runtime-Knowledge-Selection-Association-and-Manifest-v1.0.md) 和 IP-CC-02 的 IHR/ATR 证据。

| 组件 | 当前实现 | 本次相关差异 |
|---|---|---|
| Agent Composer：`static/src/js/wd_agent_action.js::_loadKnowledgeDocuments` | ORM `searchRead` 读取所有 active 且有已发布版本的 Knowledge Document，未按 `kind` 限制。 | Composer 的手选候选集同时含 Mapping 和 Skill。 |
| Agent Composer：`_loadMessages`、`sendMessage` | 从最近的用户 Message 恢复 `knowledge_selection_ids`；在 Manual / Auto + Manual 下随请求提交这些 IDs。 | 历史 Mapping ID 可能被恢复并重新提交；界面要投影为可选 Skill IDs，但不得改写历史 Message。 |
| Composer XML | 对候选 Document 渲染复选框，并显示 Mapping 或 Skill 类型标签。 | 需移除普通用户的 Mapping 选项，四种模式保留。 |
| `/wd_agent/send` Controller | 检查模式和 ID 类型；对手选项验证存在性、active、已发布及当前用户可读性，然后保存到现有 Message Many2many。 | 验证没有按 `kind` 限定。当前表结构可继续承载历史数据，不要求新增字段。 |
| `agent_runtime.py::_resolve_knowledge_documents` | Auto 按别名及 `model_hints` 独立匹配 Catalog Mapping/Skill；保留泛订单/复合出入库兼容规则；手选模式可直接选两种 kind；All 选所有可用文档；已选 Skill 的 `mapping_ids` 随后加入，并按 Document ID 去重。 | Auto 要改为优先选择 Skill，并只对未关联 Skill 的 Mapping 保留独立匹配；手选只接受 Skill；All 明确为 Skill 加关联 Mapping。 |
| Knowledge Catalog | `wd.agent.knowledge.document.kind` 区分 Mapping/Skill；Skill 用既有 Many2many `mapping_ids` 关联一个或多个 Mapping。管理员目录、版本与关联维护使用现有 Odoo 原生视图。 | 管理员仍须独立维护 Mapping、Skill、版本及关联关系；不改目录模型。 |
| Knowledge Manifest | 每个 Run 记录实际加载的 Document kind/code/version/hash、选择来源及模式；同一 Run 的 Responses 使用该知识清单。 | 保持字段、哈希算法及持久化路径不变，只验证清单反映新的解析结果。 |

## 3. 拟议模式语义

| 模式 | 拟议语义 |
|---|---|
| **Auto** | 按既有 Catalog aliases、`model_hints`、页面上下文选择相关 Skill；所选 Skill 自动带入其可用关联 Mapping。若某个 Mapping 没有任何当前用户可读、启用且有已发布版本的关联 Skill（包括仅关联到停用、未发布或不可读 Skill 的情况），且 Mapping 自身 active、已发布并可读，则继续按自身 Catalog 元数据独立发现。保留泛订单及复合出入库兼容规则，不从某个 Mapping 泛化反向加载其全部关联 Skill。 |
| **Manual** | UI 只显示可用 Skill，用户手工选择一个或多个。Runtime 不自动执行 Auto 发现；每个所选 Skill 加载其 active、已发布且当前用户可读的关联 Mapping。 |
| **Auto + Manual** | 既有 Auto 结果与用户手选 Skill 合并。手选 Skill 不被 Auto 相关性规则二次过滤；随后加载其关联 Mapping。按 Document 身份去重，保留来源信息。Auto 命中的独立发现 Mapping（未关联可用 Skill）仍包含在本次结果中。 |
| **All** | 加载当前用户可读、active 且有已发布版本的全部 Skill，并由 Skill 关联加载可用 Mapping，统一去重。**按本稿对用户原文的解释，未关联任何 Skill 的 Mapping 不属于 All 的关联知识集合；它仍可由 Auto 独立发现。** |

四种模式均按当前 Run 生效；不把选择状态提升为 Thread 级知识状态。完整会话上下文仍遵循现有 OpenAI Conversation 行为。

## 4. 最小技术方案

### 4.1 普通用户选择界面

- 复用现有 Composer、Knowledge Document 查询、选择控件和四种模式，不新增组件。
- 候选查询增加 `kind = skill` 条件，并继续受现有用户 ACL/Record Rule、active 及 current published 过滤。
- Manual 和 Auto + Manual 只呈现 Skill 名称/必要的 Skill 类型标识，不显示或提供 Mapping checkbox。Auto、All 的模式选择仍保留。
- 从旧 Thread 恢复 Composer 选择时，只恢复仍存在于当前 Skill 候选集的 ID。旧 Message 的 Mapping IDs 和 Manifest 原样保留，不执行迁移或重写。
- 新 UI 提交的 `knowledge_selection_ids` 只含用户所选 Skill IDs；其他表单字段及模式编码不变。

### 4.2 Runtime 解析

- Manual / Auto + Manual 的显式选择只将 `kind=skill` 的可用文档作为手选知识。若旧记录或非 UI 调用传入 Mapping ID，Runtime 不将该 Mapping 当作手选内容；在现有 Manifest warnings 中记录非阻断诊断，继续执行任务。
- 选中 Skill 后，沿用现有 `mapping_ids` 关联读取、当前用户权限、active/published 检查和去重逻辑。不反向从 Mapping 推导所有关联 Skill。
- Auto 的 Skill aliases/model_hints 选择及 Skill→Mapping 关联沿用现有目录元数据。Runtime 在当前用户可读、active 且有当前已发布版本的 Skill 范围内建立关联集合：Mapping 只要关联到至少一个此类 Skill，就不作为独立 Auto 候选，由被选 Skill 加载；Mapping 若没有此类关联（包括其关联 Skill 全部停用、未发布或当前用户不可读），并且 Mapping 自身 active、已发布且当前用户可读，则继续按自身 metadata 独立发现。该 fallback 不加载不可用 Skill，也不绕过 Mapping 自身权限。
- 保留现有泛订单/复合出入库兼容分支。由于关联 Mapping 不再独立加入 Auto 候选，`has_specific_order` 的判断同时识别已命中的具体 Inbound/Outbound Skill；否则具体订单请求可能错误触发“泛订单”双 Skill 回退。泛订单无具体 Skill 命中时仍按现有规则同时选择两类订单知识，复合出入库仍同时选择二者。若兼容路由所对应的 Skill 不可用但其 Mapping 可用，保留既有 Mapping fallback。
- 不新增别名、关键词、Skill 内容或根据 Mapping 反向加载全部 Skill 的规则。Catalog 已有 `_backfill_legacy_skill_selection_metadata` 将四组既有 Skill 路由所需的 Mapping aliases/model_hints 并入对应 Skill；复用已完成的兼容数据，不重跑或扩展迁移。
- All 的初始候选改为全部可用 Skill；之后复用现有 Skill→Mapping 解析和去重。孤立 Mapping 不因 All 被直接加入。
- Manifest schema、Conversation ID、Run 边界、Instructions/input 位置、Runtime 日志及工具调用保持不变。Manifest 继续完整列出实际注入的 Skill 和 Mapping 版本及来源。

### 4.3 明确不改

- 不新增模型、关联表、选择引擎、依赖解析引擎或意图识别组件。
- 不修改 Mapping/Skill 正文、Catalog aliases/model_hints、既有 Skill—Mapping 关系、静态 Runtime Instructions 或 Prompt。
- 不改 `knowledge_mode` 的四个枚举值、Message 字段、Manifest 格式/哈希、知识版本、OpenAI Conversation、多轮继承、用户权限和业务 ORM 工具。
- 不建设运行时业务验证器、任务规划器或额外门禁；非 Skill 手选项的诊断不阻断 Run。

## 5. 兼容性及影响

1. **数据库兼容：** `wd.agent.message.knowledge_selection_ids` 继续保留现有 Many2many，不建迁移脚本；`knowledge_mode`、Knowledge Catalog 及 `mapping_ids` 关系均不变。
2. **历史会话：** 过往 Message、Manifest、Thread 和 OpenAI Conversation 不修改。重新打开 Thread 时，UI 只把 Skill ID 显示为当前手选项；历史 Mapping 选择不再自动变成后续 Run 的用户 Skill 选择。
3. **Manual API 兼容：** 旧客户端若继续提交 Mapping ID，该 ID 不作为 Manual 知识注入；Runtime 记录诊断并继续运行。调用方需要改为选择关联 Skill；Auto 仅会独立发现没有可用关联 Skill 的 Mapping。没有现存外部客户端的源码证据，本项作为预期的契约收紧记录。
4. **Auto 兼容：** 保留已迁移到 Skill 的既有 aliases/model_hints 及泛订单/复合订单路由。关联 Mapping 由命中的可用 Skill 带入；只有没有可用关联 Skill 的 Mapping 才保留独立 metadata 发现，包括其 Skill 停用、未发布或当前用户不可读的情况。Mapping 自身仍须 active、已发布且当前用户可读。不从 Mapping 反向扩展全部 Skill。
5. **All 语义调整：** 当前 All 会加载全部可用 Mapping 和 Skill；新语义仅通过全部 Skill 及其关联 Mapping 形成集合。未关联 Skill 的 Mapping 从 All 移除。这是本次明确的行为变更，历史 All Manifest 不改。
6. **权限与 Manifest：** 所有加载仍通过当前用户可读的 active/published Catalog；无权或不可用知识不会因关联被提升访问权限。Manifest 只记录当前 Run 实际加载项，不代表模型无法从 Conversation 历史获得旧消息内容。

## 6. 架构原则逐项对照

已核对归档索引及最新方法论文档：

- 《ERP Agent 架构设计思想 V1.2》：核心为智能与确定性分离、复用成熟能力、业务知识支撑动态探索、由模型自主编排。
- 《ERP Agent 建设与验证指南 V1.1》：按明确需求及实际实现差距渐进实施，复用 ERP 原生能力，针对变更影响做验证。
- 《ERP Agent 负向架构设计原则 V1.3》：最高优先级评审依据。以下逐条记录本提案的适用性和依据。

| 原则 | 判断 | 本 CC 依据 |
|---|---|---|
| NP-01 不建设替代 LLM 的本地任务规划器 | 符合 | 仅改变知识选择单位和已定义的解析语义，不规划用户业务任务。 |
| NP-02 不预先设计未知任务的解决方案 | 符合 | 不增加任务场景规则；Auto 只调整现有 Skill/Mapping 关系的处理语义。 |
| NP-03 不以本地工程补偿所有模型能力不足 | 符合 | 依据用户明确的 Skill 选择要求和源码差异，不针对模型失败增建能力。 |
| NP-04 不让 LLM 反复探索企业已掌握的知识 | 符合 | Auto 先选相关 Skill 并加载关联 Mapping；未关联 Skill 的 Mapping 保留独立 Auto 发现。 |
| NP-05 不用复杂 Prompt 替代业务知识 | 符合 | 不改 Prompt 或知识正文。 |
| NP-06 不针对单一验证任务编写专用 Skill | 不适用 | 不创建或修改 Skill 内容。 |
| NP-07 不过度建设知识管理平台 | 符合 | 复用现有 Catalog、Many2many 关联和管理 UI。 |
| NP-08 不将完整业务数据集提交给 LLM | 不适用 | 不改数据读取和数据传输路径。 |
| NP-09 不以任意行数限制替代完整数据处理 | 不适用 | 不改数据查询上限或分页。 |
| NP-10 不重复建设 ERP ORM 和数据库能力 | 符合 | 复用现有 ORM Catalog 读取及权限控制。 |
| NP-11 不将临时数据处理与正式业务数据耦合 | 不适用 | 不涉及数据集或业务模型变更。 |
| NP-12 不建设替代 Python 的数据处理引擎 | 不适用 | 不新增任何数据处理能力。 |
| NP-13 不让 LLM 承担大规模数据计算执行 | 不适用 | 不改 Python Worker 或计算路径。 |
| NP-14 不将复杂度转移到中间层 | 符合 | 只复用已存在的 `mapping_ids` 解析，不建解析引擎。 |
| NP-15 不建设替代用户判断的业务验证器 | 符合 | 不核验业务结果或增加结果门禁。 |
| NP-16 不将业务风险与技术风险混为一谈 | 符合 | 保留 Catalog ACL 和已发布版本检查，只收敛知识选择含义。 |
| NP-17 不过度限制隔离区内的智能执行 | 不适用 | 不改 Worker 或执行环境。 |
| NP-18 不允许智能程序直接污染正式业务数据 | 不适用 | 不涉及业务写入。 |
| NP-19 不重复建设 ERP 结果展示能力 | 不适用 | 不改 View Generator 或展示功能。 |
| NP-20 不强制所有任务采用同一执行链路 | 符合 | 只调整知识来源，ORM/Recordset/Dataset 等任务路径不变。 |
| NP-21 不将单次任务失败直接转化为开发需求 | 符合 | 本需求来自明确用户决策并由实际源代码确认当前差异。 |
| NP-22 不将开发验证要求转化为生产 Runtime 门禁 | 符合 | 测试只用于验收，不在 Runtime 增加业务结果检查。 |
| NP-23 不因诊断记录失败阻断用户任务 | 符合 | 既有 Manifest best-effort 写入及错误处理不变。 |
| NP-24 不重复建设和验证已经成立的能力 | 符合 | 复用四种模式、关联加载、去重和 Manifest；只测受影响的选择语义及订单兼容分支。 |
| NP-25 不在完整业务功能形成前强制人工验收 | 符合 | 采用自动化及必要 UI/Runtime 组件集成测试，不要求业务用户核对中间组件。 |
| NP-26 不以架构先进性为由扩大产品范围 | 符合 | 不引入新平台、检索或意图识别技术。 |
| NP-27 不将架构设计原则转化为新的工程门禁 | 符合 | 架构表是设计依据，不增加产品审批或运行时门禁。 |
| NP-28 不以底层代码复用为理由混淆 Function 语义 | 不适用 | 不改 Function 或 Schema。 |
| NP-29 不让 LLM 反复试错理解隐含工具规则 | 符合 | Manual / All 的模式语义及 Selection 清晰写入 SRS 和 CC；工具接口不变。 |
| NP-30 不用通用错误掩盖可操作技术错误 | 符合 | 旧 Mapping 手选仅产生准确、非阻断的诊断，不改变工具错误处理。 |
| NP-31 不将 Local Data Workspace 变成强制中转层 | 不适用 | 不改本地数据工作区。 |
| NP-32 不在工具契约未经确认时归因于模型 | 符合 | 调整来自源码审查和用户要求，不归因于模型能力。 |
| NP-33 不在未正确使用原生能力前建设替代组件 | 符合 | 复用 Odoo 原生 Composer、Catalog、ORM、关系与现有 Runtime Resolver。 |

**评审结论：** 未发现与负向架构原则冲突的新增组件。本方案是现有 UI 和 Resolver 的最小语义调整；All 不再包括孤立 Mapping 是明确需求语义变化，已在第 5 节说明，不构成隐式兼容。

## 7. 验收设计

本 CC 验收聚焦被修改的 Composer、Resolver 和 Manifest 集成。无需新模型、全量 PVT 或真实 LLM 调用；不以模型任务结果正确性作为产品门禁。

### 7.1 L1 自动化测试

1. Composer 候选查询只返回 Skill；Manual / Auto + Manual 选择 Skill IDs；打开旧 Thread 时映射 ID 被过滤出当前 UI 状态，但数据库中的历史 Message/Manifest 不变。
2. Manual 选择 Skill A 后只加载 A 及其可用关联 Mapping；不触发 Auto；对传入的 Mapping ID 不直接加载，并在 Manifest warnings 中给出非阻断诊断。
3. Auto + Manual 合并 Auto 选中项和手选 Skill；手选 Skill 不被 Auto 规则过滤；自动匹配与关联 Mapping 重合时按 Document ID 去重。
4. Auto 对已关联且可用 Skill 的 Mapping 通过命中的 Skill 加载，不从 Mapping 反向展开 Skill；对未关联可用 Skill 的 Mapping（包括只关联停用、未发布或当前用户不可读 Skill 的情况）按现有 metadata 继续独立选择，同时要求 Mapping 自身 active、已发布且可读。
5. Auto 命中具体 Inbound/Outbound Skill 时，不因请求文本含泛订单词而额外加载另一方向 Skill；没有具体订单 Skill 命中时，原泛订单兼容规则仍选择双方向；复合出入库仍加载双方向。
6. All 加载所有可读、active、已发布 Skill 及其关联 Mapping；同一 Mapping 只出现一次；未关联 Skill 的 Mapping 不出现；Draft、停用、不可读文档不注入。
7. Manifest 的模式、文档 kind/code/version/hash/来源与实际知识块一致，Manifest schema、哈希与持久化字段不变。
8. 用户权限边界不变；关联 Mapping 不提升权限。无匹配 Auto 知识时沿用当前空知识继续任务行为。
9. 对仍可用的 Mapping，其关联 Skill 停用、无当前已发布版本或当前用户不可读时，Auto fallback 仍可通过 Mapping 自身 metadata 选中 Mapping；不可用 Skill 不注入。若 Mapping 自身停用、未发布或不可读，则不注入。

### 7.2 L2 组件集成验证

1. 使用项目现有 Odoo Docker 环境与 `odoo18e_llm` 升级 `wd_agent`，通过真实 Odoo UI 检查四种模式及 Manual 候选列表；普通用户看不到 Mapping 选择项，管理员现有 Mapping/Skill 管理界面不变。
2. 在测试记录上通过当前 ORM、Runtime Resolver 和 Manifest 组装路径分别验证四种模式，不调用 Responses API；检查当前用户可读性、关联关系、去重、来源记录和旧 Thread 恢复行为。
3. 不执行 PVT、业务核对、真实 LLM 用户任务或 TV-OFFICE-01；不清理或改写历史知识选择与 Conversation。

## 8. 验收标准

- 新 Composer 的手工选择项全部且仅为可用 Skill；Mapping 不再是普通用户可直接选择项。
- 四种模式的解析结果符合第 3 节；尤其 Auto 对无可用关联 Skill 的 Mapping 继续独立发现（包括相关 Skill 停用、未发布或当前用户不可读），All 的无关联 Mapping 被排除。
- Skill 的已发布关联 Mapping 依当前用户权限自动加载，按稳定 Document 身份去重。
- 实际 Knowledge Manifest 准确记录本 Run 的 Skill、Mapping、版本、哈希、来源及模式；Manifest 与原生 Conversation 上下文的职责边界不变。
- 现有 Message、Catalog、版本、关联表无数据库迁移；旧会话历史保留。
- 自动化测试与 L2 组件集成验证通过；未运行真实模型或业务数据正确性核验。
- 管理员仍可独立创建、编辑、发布、停用及维护 Mapping/Skill 和关联关系。

## 9. 实施结果与验收状态

- 最终交付模块版本 `18.0.1.0.21`。普通 Composer 仅查询和展示 Skill；四种模式、历史 Message 投影、Skill 关联 Mapping 自动加入、按 Document ID 去重、Auto 对无可用关联 Skill 的 Mapping fallback、All 不含孤立 Mapping 均已实现。
- 受影响 Runtime Knowledge L1 组件测试 **14 项通过**；Docker Odoo `odoo18e_llm` 模块升级与真实 UI/Resolver 集成验证已完成。UI 中 Manual 和 Auto + Manual 仅显示五个现有 Skill，All 不显示 Mapping 选项；管理员 Catalog 的 Mapping、Skill 关联与版本界面保持可用。
- 附加执行的整个 `wd_agent` 测试集为 75 项，其中 **3 FAIL、7 ERROR**。失败集中于既有静态迁移数据冲突、Docker 环境缺少 Worker 沙箱、测试数据库 `res.partner.autopost_bills` 非空约束夹具及依赖该夹具的 View ACL 测试；未修改这些非本 CC 问题。详情见[实施验收报告](../implementation/CC-BUSINESS-SKILL-KNOWLEDGE-SELECTION-Implementation-Report.md)。
- 未调用 LLM、未提交用户任务、未执行 PVT；没有更改 Mapping/Skill 正文、Catalog 关联或历史 Message/Manifest。
- 后续收尾已移除 Agent Composer 中 Skill 名称后的重复类型标签；定向 UI 检查确认只显示 Skill 名称。最终截图和状态见[实施验收报告](../implementation/CC-BUSINESS-SKILL-KNOWLEDGE-SELECTION-Implementation-Report.md)。
- 用户已确认验收通过，本 CC 正式关闭。全量回归中的 3 FAIL / 7 ERROR 作为历史记录保留，不据此扩大或阻止本 CC 关闭。
- 技术交付待用户验收；不自动进入其他验证任务。
