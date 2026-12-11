# BeeSmart Agent 最小技术验证方案：List、Pivot 与 Graph

**日期：** 2026-12-04
**状态：** 待评审；本稿不启动新验证或产品开发
**适用 SRS：** BeeSmart Agent SRS v0.2
**验证顺序：** 原生 List View → 原生 Pivot View → 原生 Graph View

## 1. 目的与边界

验证 Odoo 18 原生视图能否承接 Agent 形成的查询描述，使 Agent 负责理解任务，Odoo 负责读取、分页、排序和展示。第一轮只验证动态 List View；只有 List 通过后，才依序验证 Pivot 和 Graph。

沿用现有 `wd_agent` Runtime、Thread、业务上下文、ORM 工具及六套 Business Mapping。使用已存在的 `odoo18e_llm` 数据库和 Odoo ORM，不新建数据库，不重写 Runtime。

暂停并保留 Excel、模板填报、Hosted Code Interpreter 和 Office 文件编辑源码及既有验证成果。本方案不运行当前或其余 Excel PVT，不实现自定义 Table View、跨模型统计引擎、本地规划器、业务验证器或额外保护门禁。

## 2. Odoo 原生能力与待证问题

Odoo 18 文档明确说明，Window Action 可作为字典直接返回；`views` 中的 `(False, "list")` 会由客户端加载该模型的默认 List View。Window Action 还可携带 `res_model`、`domain`、`context` 和默认列表数量。[Actions](https://www.odoo.com/documentation/18.0/developer/reference/backend/actions.html)

Odoo ORM 提供按 Domain 搜索、字段读取、排序、分页及分组聚合能力；`read_group` / `_read_group` 可用 Domain 和 Group By/aggregates 执行模型聚合。[ORM API](https://www.odoo.com/documentation/18.0/developer/reference/backend/orm.html)

Odoo Web Client 支持由 Action Service 执行 Window Action，也支持 OWL Client Action 和组件注册。[JavaScript Reference](https://www.odoo.com/documentation/18.0/developer/reference/frontend/javascript_reference.html)、[Create a Client Action](https://www.odoo.com/documentation/18.0/developer/howtos/javascript_client_action.html)

**关键待证：** 官方 Window Action 描述的是 `view_id`、View Type、Domain 和 Context，并未说明 Action 字典可直接携带任意动态 List 字段架构或任意排序参数。因此，Domain 可由 Window Action 承载；Fields 与 Order 如何进入原生 List 的 View/搜索模型且不建立持久化 `ir.ui.view`，仍需实测。若默认视图不满足要求，不假定可以通过 Action 参数解决。

本地 Odoo 18 源码核对点：Action 解析位于 `odoo/addons/web/controllers/action.py`；Web ORM 服务 `odoo/addons/web/static/src/core/orm_service.js` 提供 `searchRead`、`readGroup` 和 `webReadGroup`；List、Pivot、Graph 分别注册于 `views/list/list_view.js`、`views/pivot/pivot_view.js`、`views/graph/graph_view.js`，实际组件包括对应的 controller、model、renderer 与 arch parser。验证应以当前 Registry/视图加载结果及真实浏览器为准。

## 3. 第一轮：动态 List View

### 3.1 任务

使用 GPT-6 Luna 和真实 Odoo 用户会话执行 Hoymiles 客户产品档案查询。复用原 PVT-01 业务任务及其已澄清的业务范围，但只把交付形式改为 Odoo 原生 List View；不生成 Excel。Agent 仅接收正常用户任务及已有页面上下文，不接收独立 Oracle、预期行数或技术实现答案。

独立验收 Oracle 保留在 Agent 运行链路之外。测试方在视图成功打开后，再比对完整记录 ID 集合、关键展示值及重复情况；**预期 122 条仅存在于 Oracle 和测试报告，不得写入 Prompt、Mapping、代码、Function 参数或运行时条件。**

### 3.2 技术步骤

1. 不调用新 Runtime；用现有模型发现、字段/关系描述和 ORM 工具完成 Agent 所需的动态探索。
2. 验证最小 Window Action 字典能否打开目标 `res_model` 的原生 List View，并在 Odoo 客户端按 Domain 展示数据。
3. 独立验证用户指定的 Order 如何传入 List：Window Action 标准属性不包含任意 `order` 参数；检查 List View 架构、搜索模型和原生组件是否能无持久化 View 地接收排序设置，并记录实际用于 ORM 的排序。
4. 验证用户指定 Fields 是否能由该模型默认 List View 满足。检查 Action 与 View 加载路径能否动态选列；记录实际载入的 View ID/架构及页面列，不新增持久化 View。
5. 若动态 Fields 或 Order 无法由现有原生视图路径表达，单独评估能否通过原生 List View 的非持久化 OWL/客户端扩展传入 View/Search Model 配置，并继续复用其 ORM 分页、排序、选择和记录操作。此评估只做最小可行性验证；不实现自定义 Table View。
6. Agent 将查询意图转为轻量视图请求（Model、Domain、Fields、Order）；向模型返回 Action 结果/状态，不把完整业务记录集放入 Function 输出或后续模型请求。
7. Odoo 以当前用户会话调用 ORM 完成展示。用浏览器实际检查列、排序、分页和访问控制，不能用 shell 返回结果替代 UI 通过。
8. 在同一 Thread 连续追加修改：调整查询条件，再调整显示字段及排序；每轮打开或更新 List View，验证动作与当前有效对话要求一致。

### 3.3 外部通过标准

- 原生 Odoo List View 成功展示与 Oracle 完全相同的产品记录集合；Oracle 的 122 行基线不进入模型输入或产品运行时。
- 任务所需展示字段、升序/降序和业务条件符合用户任务；筛选和排序由 Odoo List View/ORM 执行。
- 多轮条件、Fields、Order 修改能更新查询视图，无需开发人员提示模型字段名或改写工具请求。
- Function Calling 中不出现完整业务记录集；模型 Token 用量主要包含用户任务、必要 Mapping、元数据/少量抽样和轻量工具结果。
- 以当前用户权限查询；验证期间不使用 `sudo()` 读取业务记录，不写入业务数据。

若任意一项失败，记录失败事实及所需最小能力，不添加固定 122 条门禁或 Hoymiles 专项查询逻辑。若原生 Action/List 不能在不创建持久化视图的条件下提供动态 Fields，先提交备选方案，不自动扩展为自定义 Table View。

## 4. 指标与 Excel 基线对照

记录每次响应和整项任务两级数据：

| 指标 | 记录方式 |
|---|---|
| 正确性 | PASS/PARTIAL/FAIL；Oracle 对比的缺失、额外、重复记录及字段值差异 |
| Token | Responses `input_tokens`、`output_tokens` 按请求明细及总和记录 |
| 工具调用 | 分别记录 Function Calling 名称和总数；Responses API 请求次数另列 |
| 耗时 | 用户发送任务至首个列表显示、每次调整完成、最终正确视图稳定显示的墙钟秒数 |
| 数据传输 | Function 输出、对话及 API 输入中是否包含完整业务记录；记录是否只传轻量 Action 描述 |
| 视图行为 | List View 类型、实际 View ID/列、domain、排序、分页及 Odoo 用户身份 |

Excel 基线使用已保存的 Luna PVT-01 [澄清后记录](../../prototype/evidence/PVT_20261204/PVT-01/gpt-6-luna/turn-24.json)：129 行，Input 1,548,413 tokens，Output 14,373 tokens，19 个 Responses 请求，34 次 Function Calling，293.68 秒；对照 Oracle 122 行，结果 FAIL。该基线包含 Hosted Code Interpreter 与 Excel 导出，新 List 任务不包含这些步骤，因此报告会注明媒介和工作量不同，不宣称严格等价。另保留 Luna 首轮及 GPT-6 Sol 证据供查阅，不与新 List 结果混合。

Mapping 建设后的 Luna Excel 对照曾启动但被用户要求终止。该轮仅从 HTTP 日志确认 19 次 Responses 请求；完整 Token、Function Calling 次数及正确性均未成功落盘，耗时约 196 秒。它不是有效的 PVT 结果，不纳入正式前后对照；部分证据见 `prototype/evidence/PVT_20261204/PVT-01/gpt-6-luna/mapping-run-interrupted.json`。

## 5. 后续原生视图验证（仅在 List 通过后）

### Pivot View

- 验证是否可通过原生 `pivot` Window Action 在不新增业务数据模型和持久化 View 的条件下，动态设置用户请求的分组字段及聚合字段。
- 使用 ORM 原生分组聚合能力；确认访问权限、字段是否支持聚合、分页/分组总计和客户端展示。
- 在同一 Thread 修改分组维度和聚合指标，确认 Pivot 视图随多轮要求更新。
- 如需求需要跨模型统计引擎或自定义 Table View，停止并单独评审；不在该验证中建设。

### Graph View

- 验证原生 `graph` View 是否能以用户选择的分组、时间粒度和聚合字段呈现正确图表。
- 检查动态图表所需 View 架构是否可以不创建不必要的持久化 View；不以静态 XML 视图冒充动态生成通过。
- 在同一 Thread 修改图表维度/指标，复核其与 Odoo ORM 分组结果一致。

Pivot 与 Graph 各自独立记录正确性、Token、工具调用、耗时、Action/View 载入方式及持久化依赖，不与 List 的结论合并。

## 6. 交付与决策

本阶段交付物为：原生 List 技术验证记录、真实浏览器截图/动作证据、外部 Oracle 对照、Token/调用/耗时报告、动态列可行性结论及最小缺口清单。List 通过后提交 Pivot 验证安排；Pivot 通过后再提交 Graph 验证安排。

本稿及修订 SRS 提交评审前，不运行新 GPT-6 Luna List 验证，不启动 Pivot/Graph 或规模化开发。

