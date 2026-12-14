# HVR-CPST-01 — 执行前置核查记录

| 属性 | 内容 |
|---|---|
| HVR | HVR-CPST-01 v0.1 Draft |
| 日期 | 2026-12-13 |
| 结果 | 首次模型任务前阻塞 |
| 范围 | 本次 HVR 执行前只读核查；未修改产品代码或权限 |

## 摘要

已找到用户指定的模板文件及候选业务订单。本次没有提交任何 HVR 模型任务，因为当前验收计划要求先通过 CC L2 UI/Catalog 集成验收，而现有实施记录仍将该阶段标记为待验收。当前会话也无法核实 BeeSmart Agent 的实际模型路由，以及环境和用户身份的必要前置条件。此时启动 Round 1 会绕过规定的执行顺序，并可能使用未经确认的模型或身份。

没有向 Odoo 上传文件，也没有向模型发送数据。没有 Responses 请求、Function 调用、Hosted Code Interpreter 运行、Token 消耗或模型费用。未更改权限、模型、Mapping、Skill、Prompt 或产品代码。

## 已核实的准备情况

### 模板

- 本地文件：`/Users/lijianqiang/Downloads/CMR_A4_Template.xlsx`
- 文件可读，大小 9,167 字节。
- SHA-256：`11e92c52473685759555ecf8830547ee12e3e18943e2e6cb20a5e2718fd82ed1`
- 工作簿检查记录：一个 `CMR` 工作表，48 行、24 列；打印区域为 `A1:X48`；A4 纵向，适配为单页。
- 未修改本地源文件。

### Odoo 访问与订单

- 现有 `127.0.0.1:8070` 浏览器会话显示 **Odoo Session Expired**。没有尝试登录。
- 现有 `127.0.0.1:8091` Account A 会话仍可使用，并能打开出库订单记录。但未核实当前登录用户的 Odoo 用户 ID 和所属组，因此不能确认其满足 HVR 对普通用户、ACL、Record Rules、Agent Read 及 Private Skill 管理权限的要求。
- 界面中可查看源订单 `OO202611092750`。候选复用订单 `OO202508180006` 的收货方、Loading Reference 和产品明细均与源订单不同。本记录仅将其列为候选；模型任务没有使用任何一张订单。
- 尚未通过当前会话独立核实 8091 数据库的非生产属性、数据库标识及 Filestore 隔离情况。

### CC 实施与模型路由

- [实施报告](Implementation-Report.md)记录定向 L1 测试集通过，共 30 个测试方法。完整 `/wd_agent` 测试首次运行有 4 项失败、9 项错误；修正一个测试后未重跑完整测试集。
- [验收与测试记录](ATR.md)将浏览器按钮到 SSE/Responses 的交互、真实界面编辑和发布，以及新 Thread 加载 Skill 的证据标记为**待验收**。这些属于 [HVR 验收计划补充件](Acceptance-Plan-Addendum-HVR-CPST-01-v0.1-Draft.md)中的 L2 UI/Catalog 集成条件。
- 通用 LLM 模型列表显示 `gpt-6-luna` 已启用，但不是默认模型；列表显示的默认模型为 `gpt-5.6-luna`。BeeSmart Agent 对话界面没有显示实际运行时模型绑定或 Responses 返回的模型标识。未修改模型设置，因此 GPT-6 Luna 路由仍未核实。

## 本次会话操作

- 在现有 Account A 浏览器会话中打开 BeeSmart Agent，并进入一个空白的 `New Agent Thread`；未发送消息或附加文件。这不构成 HVR 任务结果，也不构成 L2 通过证据。
- 通过只读界面检查确认可访问源订单和候选订单。为避免记录不必要的业务数据，本报告不列出地址、Loading Reference 或产品详情。
- 本次核查没有将任何 HVR 验收项标记为通过。

## 分项状态

| 维度 | 状态 | 证据范围 |
|---|---|---|
| Security | 未执行 | 未发送数据、未改权限；环境隔离和普通用户授权仍未核实。 |
| Technical Delivery | 阻塞，L2 待验收 | 定向 L1 通过，但真实 UI/Catalog 集成证据仍待完成。 |
| Knowledge Acceptance | 未执行 | 未生成 Skill 草稿。 |
| Business Acceptance | 未执行 | 未生成 CMR 任务或输出。 |

## 恢复执行条件

在继续 HVR 前，需完成并记录 L2 UI/Catalog 集成验收；确认所用 Odoo 实例、数据库和 Filestore 为隔离的非生产环境；核实当前用户是具备 HVR 所需权限的普通用户；并确认 BeeSmart Agent 实际使用 GPT-6 Luna，且无需改变模型策略。之后记录执行授权基线，再使用已核实的本地模板启动 HVR Round 1。

本次前置核查不需要用户重新登录或手动上传文件：现有 Account A 会话和本地模板均可访问。

## 调用与费用记录

| 指标 | 结果 |
|---|---|
| Responses 请求 | 0 |
| Function 调用 | 0 |
| Hosted Code Interpreter | 0 |
| Input / Output / Cached Token | 0 / 0 / 0 |
| 模型执行费用 | 无 |
| 输出工作簿 | 无 |
