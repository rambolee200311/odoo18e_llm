# BeeSmart Agent IP-CC-04 — PVT-10 连续修改 List View 总体报告

## 总体结果

PVT-10 四项任务均在同一个新 Thread (`23395`) 内依次提交，使用 GPT-6 Luna、All 知识模式。每项完成后都从 Agent UI 打开返回的原生 List View，再提交下一项。没有附加技术提示、人工更改参数、修改系统或重试。

- **用户最终判定：** All 知识选择、Knowledge Manifest、多轮上下文继承均 PASS；用户任务整体 PARTIAL。四个 View 链接均由真实浏览器成功打开。Task 1 未展示用户要求的国家代码列；Task 2–4 沿用 Task 1 字段集合，因此该列持续缺失。Task 3 新增电话、电子邮件、上级公司字段；Task 4 将国家改为德国、去除城市条件并按城市/名称升序。
- 未独立核对业务记录或字段值。业务数据正确性由用户判断。
- PVT-07 已根据用户确认的业务数据正确正式关闭为 PASS，记录见 [PVT-07 验收记录](../PVT-07-Outbound-Order-Products-Auto/acceptance.md)。

## 执行环境与固定条件

- 日期：2026-12-09（Asia/Shanghai）；数据库：`odoo18e_llm`。
- 真实 Agent Runtime：本地 Docker Desktop / Ubuntu 24.04 / Python 3.11 / Odoo 18 CE，容器 `bee-smart-ipcc03-l2-odoo-1`，Agent UI `http://127.0.0.1:8070/odoo/action-969`。
- 模型：`gpt-6-luna`；知识选择：`all`。
- 源码版本 `.16`，数据库模块 `latest_version=.15`；未升级模块、未修改代码。该登记差异作为本次运行环境限制保留。
- Thread `23395`，用户消息 230、232、234、236。运行参数与预检记录见 [`preflight.json`](preflight.json)。

## 四项任务结果

| 项 | Run / Message | 任务修改 | Action | 实际 UI 检查 | 状态 |
|---|---|---|---|---|---|
| 1 | `cfc330a0…` / 230 | 有效 + Netherlands，Name 升序 | [Action 1203](http://127.0.0.1:8070/odoo/action-1203) | Name、Street、Street2、City、Zip、Country；100 条。缺少 Country Code，Agent 明确说明。 | 部分完成 |
| 2 | `1285f3ab…` / 232 | 保留荷兰条件，增加 City = Rotterdam | [Action 1204](http://127.0.0.1:8070/odoo/action-1204) | 保留六列，Name 升序；15 条。 | 技术交付完成，继承首轮缺列 |
| 3 | `f416914a…` / 234 | 增加电话、电子邮件、上级公司 | [Action 1205](http://127.0.0.1:8070/odoo/action-1205) | 九列，包括 Phone、Email、Related Company；Name 升序；15 条。 | 技术交付完成，继承首轮缺列 |
| 4 | `671b8da7…` / 236 | Netherlands→Germany，取消 City，City/Name 升序 | [Action 1206](http://127.0.0.1:8070/odoo/action-1206) | 保留九列；City 显示升序指示；168 条。 | 技术交付完成，继承首轮缺列 |

每项独立报告：[`task-01/report.md`](task-01/report.md)、[`task-02/report.md`](task-02/report.md)、[`task-03/report.md`](task-03/report.md)、[`task-04/report.md`](task-04/report.md)。

## Knowledge 选择、Manifest 与上下文

四个 Run 的 Manifest 均完整、可追溯且写入成功。每轮实际加载同一组六套 Mapping 和五项 Skill：`mapping.contact`、`mapping.inbound_order`、`mapping.outbound_order`、`mapping.product`、`mapping.project`、`mapping.stock`、`skill.inbound_order`、`skill.outbound_order`、`skill.package`、`skill.project`、`skill.stock`。四轮 `knowledge_block_sha256` 均为 `3856bef6c3c65515bb7584a7f95b2af2da08e8b442488302fd8f35ff2eb781a4`；Manifest SHA-256 按 Run/Message 不同。

同一 Thread 的原生 Conversation 上下文被后续 Run 继承：每轮从既有视图定义继续修改。Task 2 直接调用 `create_view`，Task 3 只描述新增字段再修改视图，Task 4 直接修改筛选和排序，无需重新发现 `res.partner`。输入 Token 体现了历史上下文增长：Task 1/2/3/4 的 Run 输入总量分别为 123,558 / 121,384 / 271,171 / 240,238；各轮首个请求约为 30k、60k、90k、120k。Manifest 只说明当前 Run 注入的知识，不代表模型无法利用历史消息。

用户确认需要保留的第二项问题证据：四个 Run 的首个 `responses_request_started` 均携带约 63.3k 字符的用户输入，其中包含当前 Knowledge Catalog 知识块；`knowledge_block_sha256` 四轮相同（`3856bef6c3c65515bb7584a7f95b2af2da08e8b442488302fd8f35ff2eb781a4`）。首个请求输入 Token 从 30,616 增至 60,608、90,240、120,030。逐请求输入体量、标记、哈希及原始 trace 路径见 [`knowledge-repetition-evidence.json`](knowledge-repetition-evidence.json)。增长与同一 Thread 历史累计及重复知识注入同时存在；本证据不将全部增量归因于单一因素。

## 四轮逐次链路摘要

- **Task 1：** 4 次 Responses、3 次 Function Calling。`describe_model(res.partner)` → `describe_model(res.country: name,code)` → `create_view` → 最终答复。模型发现 `code`，但创建视图时只传 `country_id`，因此这次发现没有进入结果列。
- **Task 2：** 2 次 Responses、1 次 Function Calling。直接 `create_view`，复用现有 Model、字段、荷兰筛选及 Name 排序，并加入 `city = Rotterdam`。
- **Task 3：** 3 次 Responses、2 次 Function Calling。`describe_model(res.partner: phone,email,parent_id)` → `create_view`；保留既有过滤、字段及 Name 排序。
- **Task 4：** 2 次 Responses、1 次 Function Calling。直接 `create_view`；Domain 为有效联系人且国家 Germany，无城市条件；Order 为 `city asc, name asc`。

逐请求实际输入/可见输出、Token、耗时、工具参数/结果及每轮 Manifest 均存入各任务的 [`runtime-trace.json`](task-01/runtime-trace.json)（每个 task 子目录各自保存）。没有调用 `discover_models`、`search_records`、Local Data Workspace 或 Python Worker；没有向模型传入完整业务数据集。

## 资源消耗

| 任务 | Responses | Function Calls | 输入 Token | 输出 Token | 缓存输入 Token | Runtime | API request |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4 | 3 | 123,558 | 202 | 93,598 | 17.337 s | 15.253 s |
| 2 | 2 | 1 | 121,384 | 129 | 91,727 | 7.731 s | 7.567 s |
| 3 | 3 | 2 | 271,171 | 167 | 241,378 | 12.097 s | 11.978 s |
| 4 | 2 | 1 | 240,238 | 134 | 210,584 | 8.102 s | 7.997 s |
| **总计** | **11** | **7** | **756,351** | **632** | **637,287** | **45.267 s** | **42.795 s** |

缓存输入约占总输入 84.26%，为输入 Token 子集。Runtime 任务耗时合计 45.267 秒；第一轮开始到第四轮完成为 **133.869 秒**（11:42:44.109–11:44:57.978 Asia/Shanghai），包含浏览器检查和任务切换。Function 本地执行总计 222 ms，主要耗时来自 Responses 请求。实际费用未记录，不估算。

## 链路效率与瓶颈

- Task 2、4 是最短路径，各只有一次 `create_view`，说明当前 Conversation 支持连续复用查询定义。
- Task 3 的字段发现仅针对新增字段，后续直接修改视图，没有重读所有元数据。
- Task 1 的 `res.country` 查询找到了 Country Code，但最终 `create_view.fields` 未纳入国家代码。该次元数据探索没有转化为用户要求的输出列。本轮未尝试第二种技术路径或补充提示；任何基于本地投影的替代方式都需单独验证。
- All 模式每轮加载 11 项知识，知识块保持一致。原生 Conversation 历史使后续输入逐轮增长；缓存降低了重复输入的未缓存部分，但并未消除总输入增长。
- Function 本地执行均在 62 ms 内完成，性能瓶颈为模型请求等待，不是 ORM 查询或 View 创建。

## 验收状态

- **PVT-07：** 用户确认业务结果正确，正式 PASS 并关闭。
- **PVT-10：** 用户接受执行报告；知识选择、Manifest 和多轮上下文继承 PASS；用户任务整体 PARTIAL（首轮缺国家代码）。没有替用户核验业务记录。接受记录见 [`acceptance.md`](acceptance.md)。
- IP-CC-04 整体尚未完成：PVT-02 用户任务 INCOMPLETE；PVT-08 真实 Linux Worker 用户任务尚待 AWS Ubuntu 环境执行。

## 证据

- [`preflight.json`](preflight.json)
- [`browser-summary.json`](browser-summary.json)
- [`knowledge-repetition-evidence.json`](knowledge-repetition-evidence.json)
- [`acceptance.md`](acceptance.md)
- [`thread-final-responses.png`](thread-final-responses.png)
- 四项独立报告、用户 Prompt、Runtime Trace、Manifest、Execution Summary 和截图位于 `task-01/`–`task-04/`。
