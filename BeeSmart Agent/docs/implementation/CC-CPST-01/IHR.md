# CC-CPST-01 — Implementation History Record

| 属性 | 内容 |
|---|---|
| Baseline | SRS v0.3 Frozen; TDD v0.2 Frozen; Implementation Plan v0.2 Frozen; CC-CPST-01 v0.2 Frozen |
| 模块 | `wd_agent` |
| 数据库/环境 | Docker Odoo；配置数据库 `odoo18e_llm`；容器服务映射到宿主 `127.0.0.1:8070` |
| 日期 | 2026-12-14 更新 |
| 当前状态 | **CC-CPST-01 已经用户批准正式关闭**；Thread B Office 文件交付失败保留为独立遗留 |
| 批准记录 | [Baseline Record](Baseline-Record.md) |

## 目标

依冻结 CC 增加 Thread 顶部 **Create Skill** 专用操作，使用当前 Thread 的 Responses Conversation 与必要的当前用户可访问知识上下文，生成完整 Private Skill Draft 并交给现有 Catalog 编辑、发布和 Resolver 生命周期。

## 实施记录

1. 在 Thread 标题区加入 Create Skill 按钮和独立进行中状态。按钮提交 `operation=create_skill` 到现有 `/wd_agent/send` SSE 链路，不使用 Composer 快捷提示词或普通消息转存。
2. Controller 校验当前用户对 Thread 的写权限和公司范围；成功、失败和不完整响应均保留 Thread Message 记录。Draft 与 Document 在同一数据库事务中建立，保存失败不留半成品。
3. Runtime 继续使用 Thread 已存的 Responses Conversation ID。Create Skill 单次指令要求返回严格的五字段 JSON；普通业务 Function 被过滤，生成 JSON 不流入聊天正文；有附件时只保留现有 Code Interpreter 路径。
4. 每轮 Knowledge Manifest 的文档与版本按当前用户 ORM 重新读取；不可读或不存在的引用被排除并记录告警。已归档版本只在现有 Record Rules 允许时恢复。目录建议候选限于当前用户可读、公开、active 且已发布的 Public Skill/Business Mapping 元数据。
5. Thread 中用户上传的附件沿既有 `ir.attachment` 读取权限重新挂载到本次 Run；Provider 上传文件使用既有 Runtime 清理机制。没有查询或上传 ERP 全量行数据。
6. Catalog 用当前用户权限创建 owner 为当前用户的 Private Skill Document 和首个 Draft Version。Name、Description（既有 `scope`）、Markdown、Public Skill 和 Mapping code 分别映射到现有字段/关系；只有当前用户当前可读的有效候选 code 会关联。
7. 成功后打开既有 Private Skill Document Form；Document 元数据和关系在该表单编辑，Markdown 通过其 Draft Version Form 编辑，之后沿现有保存、Publish、Version、Sharing 路径。Catalog 表单将既有 `scope` 字段标签显示为 Description。
8. 增加四项 Create Skill TransactionCase：严格输入契约、字段/关系映射与普通用户隔离、同 Thread Manifest 的当前用户历史版本读取、Mock Responses 复用原 Conversation 和隐藏 JSON 聊天流。新 Thread 通过现有 Resolver 加载发布 Skill 的覆盖也在字段映射测试中验证。

## 未引入的内容

没有添加数据库模型/字段、生成引擎、抽取器、知识验证器、Wizard、版本机制、权限模型、通用 ORM/Sudo、任务成功门禁或 Agent Security 组件。没有修改 Mapping/Skill 内容、全局 Runtime Instructions、普通 Send 语义或模型策略。没有运行真实 CMR，也没有调用真实 LLM。

## 环境与数据库操作

本地 Docker Odoo 状态按项目指南核对。为避免两个 Odoo 实例并发访问数据库和 Filestore，测试前短暂停止常驻 Odoo，执行 one-shot `-u wd_agent` 定向测试后恢复服务。模块升级更新了 `odoo18e_llm` 中的 `wd_agent` 元数据。Docker `ps` 显示服务 Up；宿主沙箱无法直接连接 8070，但容器内 `127.0.0.1:8069/web/login` 返回 HTTP 200。

数据库名称和 Compose 目标均已核实；测试期间使用 Odoo `TransactionCase` 夹具。该数据库的生产/非生产分类未通过数据库元数据独立确认；本次未将任何业务记录发送给模型或外部服务。

## 证据

- [Acceptance and Test Record](ATR.md)
- [Implementation Report](Implementation-Report.md)
- [Frozen SRS](../../design/create-private-skill-from-thread/SRS-BeeSmart-Agent-v0.3.md)
- [Frozen TDD](../../design/create-private-skill-from-thread/TDD-Create-Private-Skill-from-Thread-v0.2.md)
- [Frozen Implementation Plan](Implementation-Plan-Create-Private-Skill-from-Thread-v0.2.md)
- [Frozen CC](../../design/create-private-skill-from-thread/CC-CPST-01-Create-Private-Skill-from-Thread-v0.2.md)

## 验收及关闭记录 — 2026-12-14

- 本地 8070 真实 HVR 和 Thread B 文件链路复核完成。Thread B 模板版式交付失败且根因未定位；该项单独登记为 Office 文件交付遗留，不归因为 CC-CPST-01 实现缺陷。
- Create Skill 持久化后 UI 误报已在前端修正，并完成针对性 Node 行为验证。未重复真实模型调用、Thread A 流程、安全权限验收或 AWS 检查。
- CC 最终报告列明 Security PASS（复用既有通过证据）、Technical Delivery PASS（CC 功能范围）、Knowledge Acceptance PASS（知识管理生命周期）及 Business Acceptance DEFERRED。
- 用户于 2026-12-14 批准关闭 CC-CPST-01。Thread B 输出异常、Office 文件遗留和历史全量测试 4 Fail / 9 Error 继续保留。
- 详见 [最终验收报告](CC-CPST-01-Final-Acceptance-Report-2026-12-14.md)、[ATR](ATR.md) 和 [Office 文件交付遗留登记](Office-File-Delivery-Residual-CC-CPST-01-Thread-B-2026-12-14.md)。
