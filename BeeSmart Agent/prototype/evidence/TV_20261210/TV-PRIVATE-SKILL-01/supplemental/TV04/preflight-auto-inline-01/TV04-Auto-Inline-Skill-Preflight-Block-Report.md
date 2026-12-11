# TV04 — 用户指令与 Private Skill 对照验证：提交前阻断报告

**日期：** 2026-12-10  
**状态：** **BLOCKED BEFORE RUN**  
**任务提交：** 0 次  
**新 Thread：** 未创建  
**Responses / Function / Hosted CI：** 均未调用  
**原因：** 当前 Runtime 的 Auto 选择机制会依据用户指令中的 `CMR` 别名自动加载 My CMR Private Skill，与“Auto 模式且不加载 My CMR Private Skill”的验收条件冲突。

## 1. 结论

我没有创建新 Thread、上传模板或提交用户任务。提交前的只读检查确认：Auto 模式、完整写入 My CMR v2 要求、同时禁止加载 My CMR，这三项在现有 Runtime 选择规则下无法同时满足。

用户指令需要明确输出英文 CMR，而 My CMR 当前发布版本的自动选择别名正是 `CMR`。我以用户 B 身份调用现有知识选择器，对拟提交的完整任务文本执行只读预演，结果将 My CMR v2 以 `Catalog alias matched: CMR` 自动加入。Composer 在 Auto 模式没有排除某个可读知识文档的机制；运行时只在 Manual / Auto + Manual 模式使用明确勾选列表，Auto 模式按可读 Catalog 文档的 alias 自动匹配。

若现在提交，My CMR 会进入实际 Manifest，直接违反本轮“不加载 My CMR”的要求，也无法验证“把 Private Skill 完整要求移入用户指令后、模型在不加载它时是否仍能完成文件任务”。因此我在发送 Responses 请求前停止。

## 2. 提交前环境核验

| 核验项 | 结果 |
|---|---|
| Docker Odoo | 容器 `bee-smart-ipcc03-l2-odoo-1` Up；`127.0.0.1:8070/web/login` 返回 HTTP 200 |
| 模型参数 | 数据库 `wd_agent.model_id = gpt-6-luna`；常驻服务已在恢复 Luna 配置后重启 |
| 用户 B | UID 1345，登录 `tv-private-skill-b`；浏览器仍为已认证会话 |
| 业务读取权限 | 以 UID 1345 无 sudo 读取目标订单成功；3 条出库产品行、1 条包装记录以及 Warehouse 和地址均可读 |
| 权限探针说明 | 首次只读探针误带了业务模型不存在的 `company_id` 字段，触发字段 `ValueError`，不是权限拒绝；使用 Registry 有效字段重做后全部通过 |
| 原模板 | `/Users/lijianqiang/Downloads/CMR_A4_Template.xlsx` 存在；SHA-256 `11e92c52473685759555ecf8830547ee12e3e18943e2e6cb20a5e2718fd82ed1`，与此前 TV04 上传内容一致 |
| 产品及知识资产 | 未修改 |

本轮没有上传该文件，因为知识选择条件尚未满足；前述哈希只验证本地原始模板内容。

## 3. 当前发布 My CMR 与拟提交指令

通过用户 B 的可读权限查询到：

- Document：`My CMR`，Private，所有者 UID 1344，共享给 UID 1345。
- Current Published Version：v2，Version ID `921`，状态 `published`。
- 正文 SHA-256：`4b430d1f5e437b5a0e3ea987703972cb0c54ed935b45b57dbbb1d2f9d0af2af6`。
- Auto alias：`CMR`。
- 完整发布要求已逐条写入 [拟提交的用户指令（未提交）](proposed-user-task-not-submitted.txt)，包括订单数据来源、发货人与仓库地址、收货人与承运人职责、空缺信息处理、Instructions 与二维码、工作簿模板保留要求和下载交付。

拟提交指令含有术语“英文 CMR”。它与当前 Private Skill 的 alias 完全匹配。

## 4. Auto 选择器只读预演及上一轮对照

预演使用用户 B（UID 1345）、模式 `auto` 及拟提交的完整指令，调用当前产品 `_resolve_knowledge_documents`，没有创建 Message / Thread，没有写数据库，也没有调用模型。返回：

| Document | 版本 | 选择来源 |
|---|---:|---|
| `private.skill.1344.0a17c6052a5d4e0998bd251530b06de3` / My CMR | v2 | Auto alias `CMR` |
| `skill.outbound_order` | v1 | Auto alias `出库`，以及 Private Skill 引用 |
| `skill.stock` | v1 | Auto alias `包装`、`warehouse`，以及 Private Skill 引用 |
| `mapping.contact` | v1 | 自动匹配货主/收货人，并由关联知识加载 |
| `mapping.outbound_order` | v1 | Outbound Order Skill 关联 |
| `mapping.project` | v1 | My CMR 关联 |
| `mapping.stock` | v1 | Stock Skill 关联 |

对照上一轮有效 TV04 Run（`auto_plus_manual`）的真实 Manifest：Public Mapping 与 Public Skill 的 Document/Version 组合相同，且 My CMR v2 当时也已有 Auto alias 来源，另有 Manual 选择来源。因此当前条件不会移除 Private Skill，也没有形成预期的知识变量差异。

此处是现有选择器的**只读预演结果**，不是 Responses 请求产生的真实 Knowledge Manifest。由于没有提交任务，本轮没有实际 Manifest，也不能把预演写成模型实际收到的知识清单。

证据来源：上一轮 [真实 Knowledge Manifest](../new-run-01/knowledge-manifest.json)、[真实执行报告](../new-run-01/TV04-Supplemental-Execution-Report.md)；当前选择规则见 `wd_agent/models/agent_runtime.py` 的 `_resolve_knowledge_documents`，其中 Auto 遍历当前用户可读的已发布 Catalog 文档并检查 aliases。

## 5. 调用链路与差异结论

- 真实 Responses 请求：0。
- Odoo Runtime Function Calling：0。
- Hosted Code Interpreter 调用及 outputs：0。
- Token、Responses 耗时、Function 耗时：不适用。
- 用户任务成功或失败：未执行。
- 与此前 Luna Run 的效果对照：不适用；本轮无模型输出。
- Hosted CI 文件发现、工作簿读取、CMR 编辑和 Excel 交付：均未验证。

停止位置在新建 Thread / 上传附件 / 发送任务之前。这既避免了产生一个已知不符合条件的 Run，也没有消耗模型请求或留下新附件。

## 6. 后续需要用户决定的实验条件

在不修改当前代码和 Skill 元数据时，现有 Composer / Runtime 不能在 Auto 模式排除一个 alias 命中的 Private Skill。需要用户调整至少一项条件后，才有可执行的对照：

1. 允许 Auto 自动加载 My CMR（则不再是“未加载 Private Skill”的实验）；或
2. 改用能够明确只选 Public Skill 的知识模式（则不再是 Auto）；或
3. 重新授权修改实验设计，使完整任务文本避开 `CMR` alias 并重新确认这是否仍满足 TV04 目标；或
4. 单独批准增加/调整一个明确的知识排除机制（超出本轮“不得修改产品代码或 Skill”的范围）。

本报告不替用户选择方案，不修改 alias、共享关系、知识模式、Runtime 或任务文本，也不自动继续验证。等待评审及新指令。
