# HVR — CC-02 Local Data Workspace 与动态 List View

| 项目 | 记录 |
|---|---|
| 日期 | 主记录 2026-12-16；补充验收 2026-12-17（Asia/Shanghai） |
| 环境 | L1/L2 与首轮 HVR：本地非生产 Docker Odoo，数据库 odoo18e_llm，http://127.0.0.1:8070；用户修订 TV03 提示词后，在 3.79.7.8 上的隔离克隆库 cc02_hvr_20261216 执行补充任务 |
| 模块 | 首轮及 12-16 重跑为 `18.0.1.0.45`；12-17 修复及补充 HVR 为 `18.0.1.0.46` |
| 模型 | 实际路由及 Usage Ledger 均记录为 gpt-6-luna，未切换 |
| 执行用户 | 首轮 tv-private-skill-b；12-16 重跑由 tv-private-skill-a（UID 1344）执行；12-17 使用普通业务用户 `CC-02 Business Read HVR`（UID 1629，非系统管理员且无 TV-PRIVATE-SKILL-01 限制组）执行 TV01/TV02 |
| Knowledge Mode | 所有实际任务均为 Auto |
| 更新日期 | 2026-12-17 |
| 状态 | 首轮及 12-16 失败记录保留。12-17 新 Run 已完成 TV01/TV02 的技术交付；业务日期/数量口径仍未验收。CC-02 于 2026-12-17 按用户指示 CLOSED，未把延期业务口径改写为通过 |

## 任务结果

| 任务 | 技术结果 | 业务结果 |
|---|---|---|
| TV01 出库单单模型 Dataset | Action 1489，Dataset Header 与结果行各 248 条，普通用户浏览器打开成功。 | 部分：包含订单号、订单日期、Reference、订单字段 o_date；缺少关联出库单号。不能把 o_date 视为关联 picking 日期。 |
| TV02 Sunrise 库存关联投影 | Action 1490，Header 与行表各 41 条；浏览器显示 1–41 / 41。 | 部分：产品编码/名称、仓库、库位、现存/预留数量已显示；批次缺失。stock.lot 读取被拒，实际入库托盘模型也没有 active Agent Read grant，因此无法确认库存范围完整。 |
| TV03 Sunrise 分组汇总 | 本地首轮 41 行明细因 Worker 未配置而失败；AWS 隔离克隆库中的项目关联范围任务因实际读取权限不足未交付。按用户指示改为“产品分类名称包含 Sunrise”后，独立新 Thread 完整物化 1,317 行、计算并生成 218 行结果 Dataset，创建只读 Action 1217。 | 按用户修订后的分类筛选提示词已技术交付；先前两次失败均保留于独立报告，不改写历史。业务数值由用户最终验收。 |
| TV04 | 未执行。 | CC-02 v0.2 标注的非阻断探索项。 |

独立报告：[TV01](TV01-HVR-Execution-Report.md)、[TV02](TV02-HVR-Execution-Report.md)、[TV03 本地首轮失败](TV03-HVR-Execution-Report.md)、[TV03A 项目关联范围失败](TV03A-AWS-Project-Association-Execution-Report.md)、[TV03B 用户修订分类范围成功](TV03B-AWS-Category-Revision-Execution-Report.md)。完整脱敏调用链：[首轮 Runtime 事件 JSONL](evidence/cc02-hvr-runtime-events.jsonl)、[补充 AWS Runtime 事件 JSONL](evidence/cc02-aws-hvr-runtime-events.jsonl)、[Function 失败诊断 JSONL](evidence/cc02-hvr-function-failures.jsonl)、[浏览器证据记录](evidence/hvr-agent-dataset-ui.md)。

## 用户明确要求的 TV01 / TV02 重跑（2026-12-16）

本次使用普通用户 A、Auto Knowledge Mode，在原授权的本地非生产库各新建一个 Thread，严格分开提交原 TV01 和 TV02 提示词。首轮记录不覆盖，也未修改权限、源码、Mapping、Worker 或模型策略。

| 任务 | 新 Run | 实际结果 | Usage |
|---|---|---|---|
| TV01 | `3ed6c3528de7436cb82b33252734ab5b`，Thread 41501 / Message 1729 | Action 1491；完整物化 Header 1248 和结果行各 248 条；列表已在真实浏览器打开。`picking_Out` 本地投影仍触发 `business_data_access_denied` / `AgentObjectAccessError`；独立 `stock.picking` 查询生成 0 行 Header 1250。结果只有四列，关联出库单号仍缺失。 | 9 Responses / 8 Functions；Input 93,033、Cached 80,543、Output 3,045；58.858 s；Function 303 ms；本地费用快照完整 USD 0.003888505；Hosted CI 0 次调用/0 会话。 |
| TV02 | `9b8b337935444f1da11b48cfc3d018f4`，Thread 41502 / Message 1731 | 首次 Responses HTTP 流返回 `RemoteProtocolError: peer closed connection without sending complete message body (incomplete chunked read)`。无 Response ID、无 Usage、无 Function 调用、无 Dataset 或 Action；库存权限和字段链本次未进入验收。 | 1 次请求，Response 未取得；Usage `pending_verification`，Tokens 与最终费用未知；Run elapsed 33.499 s；请求记载 32.480 s。 |

独立报告：[TV01 重跑](TV01-Rerun-20261216-Execution-Report.md)、[TV02 重跑](TV02-Rerun-20261216-Execution-Report.md)。UI 截图：[TV01 Thread](evidence/cc02-tv01-rerun-20261216-thread.png)、[TV01 Action 1491](evidence/cc02-tv01-rerun-20261216-action-1491.png)、[TV02 UserError](evidence/cc02-tv02-rerun-20261216-error.png)。Runtime 日志中的 UTC `logged_at` 跨越约 13 分钟，而 Ledger 单调时钟约 33.5 秒；未确认时间差原因，保留两种记录，不据此猜测。

## 普通用户隔离和原生菜单

- A 用户直接访问 B 的 Action 1490 时，页面标题为 Odoo，AX 树无结果行或业务数据；前端显示为空白页，没有明确拒绝提示。
- 只读 Odoo Shell 以 A 检查同一 Action：Dataset 搜索计数为 0；直接读取 B 的 Dataset Header 和 Row 均抛 AgentInternalAccessError；Agent Action owner gate 抛 AgentInternalAccessError；原生 ir.actions.act_window.read 抛 AccessError。未返回数据。
- 同一 A 会话打开原生出库菜单 Action 686，显示 Outbound Orders、标准业务列及 1–80 / 2785。普通业务菜单未被 Agent View 取代。
- B 打开 Agent Dataset Action 1490，浏览器显示只读列表和 41 行分页；无新建、编辑或删除业务记录入口。Dataset UI/RPC 写保护亦有 L1/L2 自动化证据。

## Usage 与费用

费用是本地 Pricing 按 Response Usage 和有效价目形成的精确内部快照，不是 Provider 账单对账。三项均未启用 Hosted CI，0 次调用、0 会话。Usage task_status=completed 表示模型回合完成，不代表交付验收通过。

| 任务 | Run | Responses / Functions | Input / Cached / Output | Runtime | Function 耗时 | 内部费用 USD |
|---|---|---:|---:|---:|---:|---:|
| TV01 | f06897eee9bf449282f50cfa149d2b4c | 7 / 7 | 67,846 / 56,929 / 1,861 | 38.907 s | 383 ms | 0.00286389 |
| TV02 | 81abd51e441f4e609acb59b23b2214d6 | 6 / 8 | 84,842 / 68,966 / 3,468 | 50.682 s | 262 ms | 0.00440771 |
| TV03 本地首轮 | 18154f805b044a728d7286dc24e05874 | 6 / 8 | 79,914 / 76,456 / 2,990 | 47.062 s | 585 ms | 0.00269136 |
| TV03A AWS 项目关联失败 | 54dd0378966d437c983abc6d46761a6b | 7 / 8 | 89,551 / 75,691 / 1,691 | 36.554 s | 225 ms | rate_missing |
| TV03B AWS 用户修订分类范围 | 403bfc15ad014a739d1283bb701ec052 | 5 / 4 | 53,654 / 41,536 / 2,346 | 33.767 s | 4,275 ms | rate_missing |
| TV01 用户请求重跑 | 3ed6c3528de7436cb82b33252734ab5b | 9 / 8 | 93,033 / 80,543 / 3,045 | 58.858 s | 303 ms | 0.003888505 |
| TV02 用户请求重跑 | 9b8b337935444f1da11b48cfc3d018f4 | 1 请求 / 0 | Usage 未取得 | 33.499 s Ledger / 请求 32.480 s | 0 ms / 未知 | pending；不报告为零费用 |
| 原本地 TV01/TV02/TV03 合计 | — | 19 / 23 | 232,602 / 202,351 / 8,319 | 136.651 s | 1,230 ms | 0.00996296 |

TV03A/TV03B 的费用状态为 partial，`rate_missing`；已知小计 0 不能解读为零成本。TV02 重跑未取得最终 Usage，费用未知。原本地 TV01/02/03 汇总保持历史值，不混入后续 AWS 补充任务及本次重跑。

逐 Response ID、Token、缓存、耗时和费用见各任务报告；Function 序列、参数摘要、返回摘要、异常与 call_id 见脱敏 JSONL。

## 2026-12-17 本地三模型规则清理后的 TV01

本地数据库按用户要求清除 `stock.picking`、`stock.move`、`stock.move.line` 的全部 Record Rules 后，由用户 A（UID 1344）使用 Auto Knowledge Mode 在 Thread 41505 执行 TV01，创建 248 行完整 Dataset 和 Action 1495；页面以真实浏览器打开，五个要求列均已显示。此结果是独立的新执行，不覆盖 12-16 及先前 12-17 的失败/补充运行。

Usage：5 Responses / 4 Functions，Input 46,385、Cached 44,841、Output 957；Run 30.653 秒、Function 271 毫秒；USD 0.001119535；Hosted CI 0 次/0 会话。详细 Responses 和价格快照见 [独立执行报告](TV01-Post-Record-Rule-Cleanup-20261217-Execution-Report.md)。成功 Function 的逐个 ID/名称未在 Usage Ledger 持久化，日志级别为 ERROR，故不补造调用标识。

同线程随后有一轮用户追问，模型另用 6 Responses / 10 Functions 生成 Action 1496。它指出 248 是订单筛选总量，只有 3 条订单关联 `picking_Out` outgoing/done Picking；`stock.picking.outbound_order_id` 查到的 174 条均为 internal Picking。此追问单列作数据解释，不重复计作 TV01 验收，也未核实其 10 条出库状态的模型答复。UI、权限身份 caveat、数据字段边界和删除前配置快照的落盘偏差见独立报告。

## 最终验收状态

- Security：PASS（L1/L2、迁移和本次普通用户服务端跨 owner 拒绝均通过）。直接 URL 未呈现数据；明确的前端拒绝提示未验证。
- Technical Delivery：12-16 历史重跑为 PARTIAL；12-17 普通用户新 Run 的 TV01、TV02 技术链路均 PASS。TV01 关系字段已投影；TV02 关联字段完整投影。TV03 修订筛选范围已技术交付。
- Knowledge Acceptance：NOT ASSESSED。
- Business Acceptance：DEFERRED。12-17 TV01 的 `o_date` 是否满足用户的出库日期口径、TV02 未经提示词明确的 `quantity > 0` 范围，均待用户确认；TV03 业务数值也待用户验收。
- CC-02：CLOSED（2026-12-17，按用户明确指示）。12-17 补充执行已完成技术交付；业务范围/日期语义继续标记为 DEFERRED，不视为通过。之前 TV02 传输失败及 TV01 关系字段拒绝不重试、不覆盖。

## 2026-12-17 权限路径核查及 TV01/TV02 补充验收

### Record Rules 源码与自动化结果

具备 Odoo ACL Read 和 Agent Object Access Read、且没有适用 Read Record Rules 时，Agent 可正常查询和投影记录。Runtime 用当前用户 ORM 查询；Object Access 检查模型 grant/ACL，并对关系记录调用原生 Odoo `check_access("read")`。Agent 不会因“无 Read Rule”自行 deny，不解析规则，也不要求显式每记录 grant。两项定向测试通过：

- 显式规则拒绝目标 Many2one 记录时，拒绝上下文准确保留源模型/关系字段/目标模型/实际层级，不留下部分 Dataset。
- 无 active Read Record Rules 的 `res.country` 可直接查询，也可从 `res.partner.country_id.name` 成功 Many2one 物化。

实现依据与测试细节见 [ATR 补充结果](ATR-CC-02.md#2026-12-17-补充权限路径回归与-tv01tv02)；自动化日志见 [定向用例日志](evidence/cc02-projection-access-context-l1.log)。既有测试容器的 `Model column.filter.field.info has no table` registry ERROR 保留为环境日志，与本次用例无关。

### 普通业务读取用户新 Run

| 任务 | Run / Thread / Message | Dataset 与 Action | Function 链 | Usage / 成本 | 技术结果与限制 |
|---|---|---|---|---|---|
| TV01 | `e98db834467b460da284a7726ce4665c` / 41503 / 1733 | Header 1255、248 行；Action 1492、View 4053、Search View 4054 | `describe_model` → `search_records`（含 `picking_Out.name`）→ `create_dataset_view` | 4 Responses / 3 Functions；Input 37,023，Cached 27,096，Output 826；27.619 s / Function 257 ms；USD 0.001924535 | UI 五列列表打开成功；关联 Picking 单号实际可见。日期列来源是订单 `o_date`，未证明是 Picking `date_done`。 |
| TV02 | `d84d5aa04b7441ed82236e1672c8312a` / 41504 / 1736 | Header 1257、968 行；Action 1493、View 4055、Search View 4056 | `describe_model` → `search_records`（产品/仓库/库位/批次关系投影）→ `create_dataset_view` | 4 Responses / 3 Functions；Input 40,326，Cached 29,400，Output 1,434；29.592 s / Function 2,937 ms；USD 0.00237645 | UI 七列只读列表打开成功。模型回答筛选 `quantity > 0`，提示词未包含该下限。 |

两项均为真实 `gpt-6-luna` 路由，Auto Knowledge Manifest 解析完整，Hosted CI 0 调用、0 会话。费用来自本地逐 Response 价目快照，不代表 Provider 账单。各 Response ID、每项 Token、Function Call ID、Manifest 哈希和浏览器页面见独立报告：[TV01](TV01-Rerun-20261217-Execution-Report.md)、[TV02](TV02-Rerun-20261217-Execution-Report.md)、[UI 记录](evidence/cc02-tv01-tv02-rerun-20261217-ui.md)。
