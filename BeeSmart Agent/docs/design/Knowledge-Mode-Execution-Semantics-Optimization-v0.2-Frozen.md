# BeeSmart Agent — Knowledge Mode 执行语义优化实施契约

**文档状态：** v0.2 Frozen，实施基线  
**范围：** 仅调整 Knowledge block 的呈现标记及 Runtime Instructions。  
**依据：** `Action-1502-1503-Manual-Knowledge-Comparison-2026-12-17.md`、v0.1 评审通过意见及当前 `wd_agent/models/agent_runtime.py`。

## v0.2 冻结补充

1. Manual 与 Auto + Manual 共用同一个用户指定 Skill 执行指令常量。
2. 多个用户指定 Skill 存在实质业务冲突，且当前用户指令未消除冲突时，Instructions 要求 LLM 询问用户决定口径；不按 Skill 顺序自行裁决，不新增程序化冲突检测。
3. 真实 Manual 验证使用相同模型、用户、Private Skill v1 和原始 TV01 提示词，在三个独立 Thread 各执行一次。不得自动重试或提供人工纠正；完整保留三次结果。

## 1. 问题与目标

Action 1502/1503 调查确认，同一 Manual 请求中用户选择的 Private Skill v1 已完整加载；但 Responses API 收到的 Instructions 没有声明该 Skill 是用户为本任务指定的业务执行指导。Manual 来源只记录在 Knowledge Manifest 的 `selection_mode` / `documents[].sources`，Knowledge block 仅用 Skill 编码和版本作标题。模型因此可能把用户选中的 Skill 当成与 Auto 加载知识同等的一般上下文，并未按其步骤执行。

本方案使 Runtime 明确区分用户主动指定的 Skill 与自动加载的知识，并要求模型在交付前核对方法和结果是否符合指定 Skill。保持用户对业务决策的最终决定权，并保留现有权限、安全和技术约束。

## 2. 最小方案

1. 继续由现有 Resolver 生成 Knowledge Manifest，不改变其候选选择、引用解析、权限、过滤和版本解析逻辑。
2. 复用 Manifest 已有字段 `selection_mode` 和每个文档的 `sources`，将现有文档区块分为：
   - **用户指定的任务指导**：`sources` 中包含 `source == "manual"` 的 Skill。
   - **自动加载/关联参考**：其他来源的 Skill 和 Mapping，包括 Auto 匹配、All、Public Skill 引用及 Skill 关联 Mapping。
3. 在 Runtime Instructions 中按模式加入短指令，明确上述两类的语义。
4. 在通用 Instructions 中加入交付前的模型自查：核对本次查询方法、关系路径、记录粒度、字段和日期口径是否遵循用户指定 Skill；如用户明确提出不同做法，则按用户最终业务指示处理，并如实说明差异；如无法遵循，说明具体限制，不声称已符合。
5. 不添加 Python 侧业务结果校验、阻断、自动重试或新的完成门禁。自查是给 LLM 的执行指令，不是新的 Runtime 验证器。

若同一文档同时有 `manual` 与其他来源，按用户主动选择分类一次，不重复注入。Manual Skill 引用的 Public Skill 和关联 Mapping 仍属于参考区块，不继承用户指定的指导等级；只有直接由 Composer 选择的 Skill 标为任务指导。

## 3. 指令优先级与用户决策权

Instructions 明确以下通用优先级：

1. 安全、权限和产品技术约束始终有效，Skill 或用户指令都不能绕过。
2. 用户在当前任务中明确表达的业务决定优先于所选 Skill 中可由用户决定的业务方法。若两者不一致，应执行用户当前的明确要求，并说明与所选 Skill 的差异。
3. 没有相冲突的明确用户决定时，Manual/Auto + Manual 中用户指定的 Skill 是本次任务必须采用的业务方法基线，而不只是可选参考。
4. 多个用户指定 Skill 对同一实质业务决定给出互不兼容的方法，且当前用户请求没有说明采用哪一个时，向用户询问业务口径；不按顺序、发布日期或内容长度自行选胜者。
5. Auto、All 及 Manual Skill 关联加载的其他内容作为业务背景和模型/关系参考，不取得用户指定任务指导的优先级。

不得由此引入新的用户审批步骤或限制用户作出不同业务决定的能力。

## 4. Knowledge block 标记

建议将当前按文档排序的单一列表改为两个区块。内容正文不改，不追加硬编码模型名、业务字段或 TV 专用规则。

```text
## User-selected task Skills — execution guidance
[USER-SELECTED SKILL | vN]
<Skill Markdown>

## Automatically loaded business knowledge — reference
[SKILL REFERENCE | code | vN]
<Public/Private Skill Markdown>

[BUSINESS MAPPING REFERENCE | code | vN]
<Mapping Markdown>
```

实际呈现规则：

| Manifest 条件 | 注入位置与标记 |
|---|---|
| 文档 kind 为 `skill` 且 `sources` 含 `manual` | `User-selected task Skills` 区块；标题显式标记 `USER-SELECTED SKILL — EXECUTION GUIDANCE` |
| 其他 Skill 文档 | `Automatically loaded business knowledge` 区块；标题标记 `SKILL REFERENCE` |
| Mapping 文档 | `Automatically loaded business knowledge` 区块；标题标记 `BUSINESS MAPPING REFERENCE` |

空区块不输出。每个文档只渲染一次。对用户未选择的关联 Public Skill 和 Mapping 保留各自知识正文及版本标题。

## 5. Runtime Instructions 建议文本

保留现有 Instructions 其余内容，根据当前 mode 和 Manifest 来源加入以下固定指令之一。Manual 没有手选 Skill 时使用参考语义，不声称存在用户指定指导：

```python
_USER_SELECTED_SKILL_INSTRUCTION = """The USER-SELECTED SKILL section contains Skills the user deliberately chose for this task. Follow their applicable business method as task guidance, not as optional reference. Before delivery, check that the chosen models, relations, record grain, filters, fields, date meanings, and output match them where applicable. If multiple user-selected Skills materially conflict on a business method and the current user request does not resolve the conflict, ask the user which business approach to use; do not choose based on Skill order. Do not silently substitute a different method or claim compliance when you could not check it. The user's explicit current business decision takes precedence over a Skill's business method; state any difference. Never bypass security, permission, or technical constraints; explain when one prevents following a Skill."""
_REFERENCE_KNOWLEDGE_INSTRUCTION = """Supplied knowledge is business reference context. Use it as the first source for known models and relations, but do not present it as a user-selected task instruction or let it override an explicit user decision or security, permission, or technical constraint."""

mode = knowledge_manifest.get("selection_mode") or "auto"
if mode in {"manual", "auto_plus_manual"} and has_manual_selected_skill:
    mode_instruction = _USER_SELECTED_SKILL_INSTRUCTION
else:  # auto, all, or manual without a selected Skill
    mode_instruction = _REFERENCE_KNOWLEDGE_INSTRUCTION
```

`has_manual_selected_skill` 仅从现有 Manifest 的 Skill 文档及 `sources` 派生；不查询额外模型、不新增 Manifest 字段或 Resolver 分支。此分支只选择发给 LLM 的 Instructions 文本，不检查或阻止任务结果。

## 6. 拟修改关键代码

### 6.1 使用已有 Manifest 来源分类区块

在当前生成 `block_segments` 的位置，使用已有 `item["sources"]` 判断该 Skill 是否由用户直接选择。不新增 Manifest 字段，不改 Resolver。以下为呈现逻辑示例：

```python
guidance_segments = []
reference_segments = []
has_manual_selected_skill = False
for item in documents:
    document = item["document"]
    version = item.get("version") or document.current_published_version_id
    version_no = version.version_no
    body = version.markdown_body or ""
    manual_selected = any(
        source.get("source") == "manual"
        for source in item.get("sources", [])
    )
    if document.kind == "skill" and manual_selected:
        has_manual_selected_skill = True
        label = "USER-SELECTED SKILL — EXECUTION GUIDANCE"
        destination = guidance_segments
    elif document.kind == "mapping":
        label = "BUSINESS MAPPING REFERENCE"
        destination = reference_segments
    else:
        label = "SKILL REFERENCE"
        destination = reference_segments
    segment = f"[{label}: {document.code} | v{version_no}]\n{body}"
    destination.append(segment)
    block_segment_sha256 = hashlib.sha256(segment.encode("utf-8")).hexdigest()

block_sections = []
if guidance_segments:
    block_sections.append(
        "User-selected task Skills — execution guidance:\n\n"
        + "\n\n---\n\n".join(guidance_segments)
    )
if reference_segments:
    block_sections.append(
        "Automatically loaded business knowledge — reference:\n\n"
        + "\n\n---\n\n".join(reference_segments)
    )
knowledge_block = "\n\n---\n\n".join(block_sections)
knowledge_block_sha256 = hashlib.sha256(knowledge_block.encode("utf-8")).hexdigest()
```

为确保现有追溯含义不变，将新 `block_segment_sha256` 写入原 Manifest document entry，并在计算最终 `manifest_sha256` 前设置新的 `knowledge_block_sha256`。`content_sha256` 仍只代表知识版本正文 Hash；Manifest schema 不变。由于标记和区块次序变化，新运行的区块及 Manifest Hash 会随之变化，历史 Manifest 不回写。

### 6.2 按模式组装 Instructions

```python
instructions = _INSTRUCTIONS
if knowledge_block:
    instructions = f"{instructions}\n\n{knowledge_block}"
if mode in {"manual", "auto_plus_manual"} and has_manual_selected_skill:
    mode_instruction = _USER_SELECTED_SKILL_INSTRUCTION
else:
    mode_instruction = _REFERENCE_KNOWLEDGE_INSTRUCTION
instructions = f"{instructions}\n\n{mode_instruction}"
if create_skill:
    instructions = f"{instructions}\n\n{_CREATE_SKILL_INSTRUCTION}..."
if title_eligible:
    instructions = f"{instructions}\n\n{_THREAD_TITLE_INSTRUCTION}"
```

实现时应避免 Manual 专属指令被后续 Create Skill、标题或工具组装分支意外覆盖；保留当前请求载荷、Conversation、Function 定义及工具调用过程。

## 7. 明确不改动的内容

- Knowledge Resolver 的候选规则、目录访问权限、所有权/共享检查、引用深度、Mapping 关联、发布版本解析。
- Knowledge Manifest schema、数据模型、用户输入字段及 Conversation 生命周期。
- Security Policy、Odoo ACL/Record Rules、Agent Object Access、Business API Access、当前用户 ORM 身份。
- Function、数据查询、Local Data Workspace、业务视图、结果数据或业务权限策略。
- 任何现有 Private/Public Skill、Business Mapping、模型配置、Prompt 策略（除本方案规定的通用 Runtime Instructions 增补）、业务数据。
- 新知识模型、业务规则硬编码、结果正确性校验器、运行时成功门禁、自动重试或用户审批。

## 8. 验证计划

### 8.1 定向 L1 自动化

以纯 Resolver Manifest fixture 和 Instructions/block rendering 为输入，不调用真实模型，覆盖：

1. Manual 直接选择的 Skill 被放入指导区，Manifest `manual` 来源不丢失。
2. 同一 Skill 兼有 manual 与 auto 来源时只出现一次并仍为指导区。
3. 与用户选择 Skill 关联的 Public Skill 和 Mapping 仍在参考区，不继承指导标记。
4. Auto 文档、All 文档和公共引用均使用参考标记。
5. Auto + Manual 能同时分开呈现指导区和参考区。
6. 空 Manual 选择不产生虚假的已选择 Skill 指令；无知识时可正常运行。
7. 区块 Hash、每段 Hash 与 Manifest Hash 按实际输出重新计算；Manifest schema 保持不变。
8. 用户显式业务决定、权限/技术限制的优先级文案存在；不产生业务结果 gate、重试或权限变化。

### 8.2 L2 组件集成

检查提交给 Responses API 的请求捕获件：

- Manual 下包含“用户指定任务指导”标记、手选 Skill 完整正文和交付前自查指令。
- Auto + Manual 能分别呈现手选 Skill 与自动文档。
- Auto/All 无用户指定 Skill 标记，知识仍作为参考。
- Manifest 的 selection_mode、sources、版本及正文 Hash 与实际渲染完全对应。
- 三种模式工具列表和权限检查路径一致；无新增 Resolver、ORM、安全或技术门禁。

### 8.3 三个独立 Thread 的真实 Manual 验证

- 环境：本地非生产 `odoo18e_llm`。
- 用户：UID 1344，TV-PRIVATE-SKILL-A。
- 模型：沿用当时管理员配置的 `gpt-6-luna`，不切换模型。
- Skill：现有 Private Skill v1（文档 2027 / 版本 2133），不修改内容。
- Thread：建立 3 个互相独立的新 Thread，不复用 Action 1502/1503 Thread；三个 Thread 使用相同用户、模型、Private Skill v1 和提示词。
- 原始 TV01 提示词：

  > 请列出项目名称包含 Hoymiles、订单日期为 2026 年 9 月的出库订单，生成可打开的列表视图，包含订单号、订单日期、Reference、关联出库单号和出库日期。

- 操作：每个 Thread 的 Knowledge Mode 均选 Manual、仅选该 Skill，每个 Thread 各提交一次原始提示词。禁止自动重试或在运行间提供人工纠正。保留全部三次 Manifest、Instructions Hash、Responses/Function 调用链、Usage、Dataset 粒度、Action/UI 结果及任何失败/部分结果。
- 核查：模型是否将 `stock.picking.outbound_order_id` 关系查询作为所选 Skill 的指导、是否在交付前按所选 Skill 检查路径及日期口径，并如实处理仓库单行粒度与作业类型。
- 不预设记录数，不增加运行时正确性门禁。业务结果由用户判断；如真实任务偏离 Skill 或执行失败，保留原始结果，不提供修正提示、不重试。

三个真实任务各自独立记录其实际开始、完成/失败时间和全链路证据。模型在同一 Run 内通过 Function Calling 继续 Responses 属于该次执行，不视为再次提交用户任务。

## 9. 冻结实施标准

1. Manual 与 Auto + Manual 的用户指定 Skill 执行 Instructions 必须复用同一常量；二者由区块标记区分直接指定 Skill 和自动/关联参考知识。
2. 用户明确业务决定优先于 Skill；安全、权限及技术约束不受该变化影响。
3. 多个用户指定 Skill 的未决实质冲突应由用户选择；不进行自动优先级裁决。
4. 交付前检查由 LLM Instructions 引导完成，不做程序化校验、阻断或完成门禁。
5. Auto、All 及关联/引用知识维持参考语义。
6. 仅修改 Knowledge block 标记及 Runtime Instructions；复用 Manifest `selection_mode`/`sources`。不改 Resolver、Manifest schema、权限、Workspace、Skill、Mapping 或模型配置。
7. 完成定向 L1/L2，并在三个独立 Thread 各执行一次真实 Manual 任务；不重试，不人工纠正。
8. 输出实施报告、自动化测试报告、真实任务对比报告及最终验收报告；不修改 CC-02。

## 10. 当前实现审查依据

- `BeeSmart Agent/wd_agent/models/agent_runtime.py:110`：当前基础 `_INSTRUCTIONS`。
- `BeeSmart Agent/wd_agent/models/agent_runtime.py:449`：基础 Instructions 与知识区块组装。
- `BeeSmart Agent/wd_agent/models/agent_runtime.py:2150`、`:2167`：知识版本标题、正文区块及整体区块 Hash。
- `BeeSmart Agent/wd_agent/models/agent_runtime.py:2190`：发给模型的 user input 组装；没有 `knowledge_mode` 或 Manifest 来源字段。
- `BeeSmart Agent/wd_agent/models/agent_runtime.py:2274`–`:2387`：Auto/Manual/Auto + Manual/All 的知识解析及引用/Mapping 扩展。
- `BeeSmart Agent/wd_agent/models/agent_message.py:12`：现有四种 `knowledge_mode` 枚举。
- `BeeSmart Agent/docs/diagnostics/Action-1502-1503-Manual-Knowledge-Comparison-2026-12-17.md`：Action 1502/1503 Manifest、实际 Instructions Hash 与 Function 链路证据。
