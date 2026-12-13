# My CMR Private Skill 真实任务回归执行报告

日期：2026-12-12（Asia/Shanghai）  
验收状态：**INCOMPLETE — SINGLE RUN FAILED; NO RETRY**  
数据库：`odoo18e_llm`  
用户：`TV-PRIVATE-SKILL-A`（UID 1344）  
模型：GPT-6 Luna

## 1. 任务与结果

按 CC-04 v1.1 获准执行一次 My CMR 私有 Skill 真实 CMR 任务。Agent Chat 中选择 `Auto + Manual`，只显式选择 `My CMR`；该次任务运行于 Skill 所有者 A 的本地账号。原任务文本为：`帮我生成出库订单 OO202611092750 的 CMR。`

本地 8070 Odoo 容器 `bee-smart-ipcc03-l2-odoo-1` 的挂载配置明确为 `db_name=odoo18e_llm`，容器 filestore 也挂载 `odoo18e_llm`。本次只在该数据库执行；没有在 8069 / `ginlong` 实例执行。

UI 返回该出库订单读取遭到 ERP 权限拒绝，并表示没有检测到 CMR 模板。Odoo 已保存这次任务，不再次提交。UI/数据库可见用户消息有附件，但没有生成 CMR 文件或下载卡片。技术交付未通过，本次结果不支持业务内容验收。

## 2. Run 与输入证据

| 字段 | 值 |
|---|---|
| Thread / Message | `34296` / `1155` |
| Run ID | `c672473248694547a719a38b3607001d` |
| 首个 Responses 起始 | `2026-12-12T11:30:35.387Z` |
| Runtime 终态 | `task_completed`，34.340 秒 |
| Knowledge mode | `auto_plus_manual` |
| 显式选中 | `My CMR`，Document ID `681` |
| 上传附件 | `CMR_A4_Template.xlsx`，Attachment ID `18172`，9,167 bytes，Odoo SHA-1 `eef11a4eee69f7c9263dc174eb821e181d745754` |
| 原模板 SHA-256 | `11e92c52473685759555ecf8830547ee12e3e18943e2e6cb20a5e2718fd82ed1` |

知识 Manifest 状态为 `complete`、0 warnings，Manifest SHA-256 `a77bbf9c33de549e656bbed3f5e5719782e70b89570d8b07d7df4fd4debf6d4f`，Knowledge Block SHA-256 `ac03b2baa6da395f6e446c5640fd79fcf0b0501fa85f90b6dfc4e1517a5b07c8`。实际解析到：

- Private `My CMR` v2（Version ID 921，owner UID 1344）；
- `mapping.contact` v1、`mapping.outbound_order` v1、`mapping.project` v1、`mapping.stock` v1；
- 被 Skill 关联的 `skill.outbound_order` v1 与 `skill.stock` v1。

## 3. 调用链路

1. 用户消息和 Excel 附件通过本地真实 Agent Chat UI 保存为 Message 1155。
2. `wd.agent.runtime.run_turn` 创建 Run `c672473248694547a719a38b3607001d`，使用 GPT-6 Luna。
3. `wd.agent.runtime._input_attachments` 选中附件；第一条 Responses 请求的运行日志显示 Hosted Code Interpreter 已启用、容器带有 `file_ids`，输入也包含“User-provided files are mounted”标记。第一条 Responses 输出含 6 次已完成 Hosted CI 调用；脱敏 CI 事件中出现模板文件名。调用包含文件列表检查和两次 `artifact_tool.import_xlsx` 尝试。此证据证明附件进入本轮 Hosted CI 文件链，但不能证明模型成功解析了工作簿内容。
4. GPT-6 Luna 自主发出两次 Odoo Function：

   | 次序 | Function | 模型 | 结果 |
   |---:|---|---|---|
   | 1 | `describe_model` | `world.depot.outbound.order` | `AgentObjectAccessError`：Agent Object Access 拒绝 Read |
   | 2 | `search_records` | `world.depot.outbound.order` | `AgentObjectAccessError`：Agent Object Access 拒绝 Read |

5. Runtime 继续第 2 条 Responses 请求并以普通拒绝文本结束。没有生成或交付 XLSX。

脱敏事件摘要见 [runtime-trace.jsonl](evidence/runtime-trace.jsonl)，UI 可见结果见 [ui-result.txt](evidence/ui-result.txt)。

## 4. 安全与根因分类

- **Agent Object Access：** 两个直接读取工具均在 Agent Object Read 检查处被拒绝。当前任务前没有按用户先前批准的范围为本任务启用最小临时 Read grants；这是本次准备遗漏，故不能把本次视作有效的正向 CMR 交付验收，也没有证据证明业务 ACL/Record Rules 被调用。
- **业务数据：** Function 调用未返回订单记录或其他业务行；没有 Business API 调用，也没有新增数据写入证据。
- **模板状态：** Odoo Message 1155 挂有原始模板，附件大小与 SHA-1 与既有模板证据一致。运行日志显示文件挂载到 Hosted CI，且 CI 轨迹出现模板文件名；因此助手最终声称“未检测到上传模板”与本次可见附件/运行证据不一致。当前证据不能判定工作簿是否被成功解析。
- **分类：** 对订单的拒绝符合当时没有 Agent Read grant 的安全配置；这是本次测试前置授权未实施导致的任务失败，不是已证实的代码回归。文件识别表述与附件链证据不符，记录为模型/工具协同问题，尚无证据归因于 Runtime 缺陷。
- 本次没有新增、撤销或扩大权限；没有修改 ACL、Record Rules、Mapping、Skill、Prompt 或模型策略。

## 5. 性能与终态

| 指标 | 本次 |
|---|---:|
| Responses | 2 |
| 输入 / 输出 / 缓存输入 tokens | 37,730 / 971 / 15,609 |
| Function calls | 2，均因 Agent Object Read 被拒 |
| Hosted Code Interpreter | 6 次，全部 `completed` |
| Runtime 时间 | 34.340 秒 |
| 任务终态 | `task_completed`，不是文件交付成功 |
| 输出附件 | 无 |

本 Run 已消费本次真实任务的单次提交额度，**不得重试**。业务结果无文件可供用户核验；My CMR 真实任务回归记为 INCOMPLETE，CC-04 保持 OPEN。
