# Action URL 真实 Agent 任务验收报告 v0.1

## 环境及执行方式

- 实例：本机现有 Docker Odoo `http://127.0.0.1:8070`，数据库 `odoo18e_llm`。
- 每个有效任务使用独立的新 Agent Thread，Knowledge 模式 Auto；不加载针对 URL 的 Skill。
- 用户提示词仅包含业务需求，没有提供 Base URL、Action ID、Record ID 或 URL 拼接公式。TV02 本身要求最近 20 张入库单。
- 通过 BeeSmart Agent UI 和生成的 Dataset List View 实测。没有直接 SQL；没有修改业务单据。
- TV03 曾有一次提交到错误 Thread 的尝试，该次不计入独立 TV03 结果；以下 TV03 是随后在新 Thread 中重跑的结果。

## 任务结果

### TV01 — 出库订单

提示词：

> 查询项目名称包含 Hoymiles、订单日期为2026年9月的出库订单，生成 List View，包含订单号、订单日期、Reference、出库订单完整 URL。要求每条 URL 能够直接打开对应的出库订单详情页面。

结果：Agent 生成 248 条记录的 List View（`/odoo/action-2100`），列出订单号、日期、Reference 和 URL。URL 值为 `/web#id=2457&model=world.depot.outbound.order&view_type=form` 一类的通用相对哈希路径，而非包含协议、域名及既有业务 Action ID 的完整 URL。列表中的链接可点击；人工打开首条后，浏览器进入 Odoo 出库订单 `OO202609011909` 详情，记录与行内容相符。

结论：**业务查询与当前实例下链接可用 PASS；本任务总体验收 FAIL**，因为未自主发现 Base URL/既有业务 Action，且展示值不是要求的绝对完整链接。

### TV02 — 入库单

提示词：

> 查询最近完成的20张入库单，生成 List View，包含入库单号、客户名称、完成日期、入库单完整 URL。每条 URL 应能直接打开对应的入库单详情页面。

结果：Agent 说明其按已完成入库作业查询到 1029 条候选数据，但本地数据处理 Function 执行失败，无法完成最近 20 条的排序/截取；未生成 List View，也未验证链接。Agent 同时报告当前页面上下文未提供 ERP Host，因此不能构造完整绝对 URL。

结论：**INCOMPLETE / FAIL**。没有以候选数据或样本冒充完整结果。Worker/本地数据处理失败是本任务的直接阻塞；Base URL/Action 元数据缺口是另一项未实现能力。

### TV03 — 关联业务单据 URL

提示词：

> 查询项目名称包含 Hoymiles、订单日期为2026年9月的出库订单，生成 List View，包含出库订单号、订单日期、Reference、关联出库单号、出库订单完整 URL、关联出库单完整 URL。没有关联出库单的记录，其关联出库单号及 URL 留空。

结果：独立新 Thread 生成 248 条记录的 List View（`/odoo/action-2102`），含出库订单、关联出库单号及两个 URL 列。URL 显示为 `/web#id=...` 通用相对路径，未含协议、域名或由系统发现的业务 Action ID。浏览器表格能看到有关联单号的行和关联字段为空的行；但 Agent 明确无法确认完整结果集对每一条无关联记录都严格留空，本轮也未逐行核验两类目标链接。因此“空值语义及关联链接正确”没有充分证据。

结论：**部分完成，整体 FAIL**。多模型/关联列查询及列表创建完成；自主 Action/Base URL 发现、绝对完整链接、全量空值规则和关联目标点击核验未通过或未验证。

## 验收矩阵

| 项目 | 结果 | 证据/说明 |
|---|---|---|
| Auto 模式及无 URL 技术提示 | PASS | 三个有效任务均为独立新 Thread、Auto；TV03 错误 Thread 的首次尝试排除 |
| 业务数据检索 | 部分通过 | TV01、TV03 各 248 行；TV02 无完整视图 |
| 自主获取 Base URL | FAIL | 输出缺少协议及域名；Agent 说明上下文无 ERP Host |
| 自主发现正确现存业务 Action ID | FAIL | 没有证据显示调用了 Action 元数据发现；输出 `/web#id=...&model=...` |
| 使用真实 Record ID | 部分通过 | TV01 示例链接打开对应业务记录；TV03 未全量核验 |
| List View 完整交付 | TV01/TV03 PASS，TV02 FAIL | TV01/TV03 有 248 行视图；TV02 Worker 失败无视图 |
| URL 点击正确记录 | TV01 样本 PASS；其余未验证 | 点击 TV01 首行进入相符出库订单；这不证明满足 Action ID/完整绝对 URL 标准 |
| TV03 无关联记录留空 | 未验证 | 视图可见空值样例，但 Agent 未能确认全量严格留空 |
| 不改变权限 | 未发现变化 | 使用既有 Dataset/当前用户读取路径；本轮不构成完整权限回归 |

## 源码原因

`agent_runtime.py` 的 `_tool_definitions()` 提供模型发现、字段描述、当前用户记录查询及 Dataset 转换，但没有 Base URL 或业务 Action 元数据 Function。`_discover_models()` 只返回可读模型及标签，`_describe_model()` 只返回模型字段。`wd_agent.openai_base_url` 是 Provider endpoint 设置，不是 Odoo 前端地址。Dataset View Generator 创建的内部 Action 也不是目标业务模型 Action 的发现来源。

当前实现能将 LLM 提供的标量 ID/列值安全地变成 URL 文本，并用 Odoo 标准 URL widget 渲染；它不具备从业务模型解析实例 Origin 和现有业务 Action 的信息源。不能把 `/web#id=...&model=...` 偶然能打开记录当作完成了指定的 Action URL 生成。

## 未采集项

本轮报告保存了自然语言提示词、Agent 结果、行数、Dataset View 和浏览器点击证据；没有从 UI 导出每个 Run 的精确 Responses/Function 次数、Token 及 Provider 费用，因此不估算或记为零。TV02 的本地 Worker 失败及 TV03 的条件验证限制保留为原始失败事实。

## 建议的下一步（需确认后实施）

以服务端只读元数据扩展现有 `describe_model` 或受信任 Runtime 上下文，返回当前 Odoo 前端公开 Origin 和该业务模型现存、可用的可信 `ir.actions.act_window` ID；不新增任意 Action Function、不执行 Action、不创建 Action、不把 Action ID 当授权凭证。随后先修复/确认 Worker 可执行最近 20 排序，再用这三条原始提示词重新验收。权限仍由现有当前用户、Dataset 和 Odoo ACL/Record Rules 路径执行。
