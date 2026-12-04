# Office Engine 产品可用性验证报告 v1.0

**执行日期：** 2026-12-03 至 2026-12-04  
**数据库：** `odoo18e_llm`（开发环境）  
**执行模型：** GPT-6 Luna；对 Luna 未通过或未完成的项目使用 GPT-6 Sol 对照  
**Agent reasoning effort：** `none`  
**状态：** PVT-01～10 均已取得结果或明确阻断；等待负责人评审

## 1. 执行摘要

本轮按《Office Engine 产品可用性验证任务书 v1.0》执行了全部十项任务。十项任务均有结果；按项目要求，对 Luna 未通过、部分完成或被阻断的八项执行了 Sol 对照。PVT-02、PVT-03 的 Luna 业务 Oracle 通过，因此没有重复运行 Sol。

| 统计口径 | PASS | PARTIAL | FAIL | BLOCKED |
|---|---:|---:|---:|---:|
| Luna 最终结果（含允许的澄清与多轮操作） | 2 | 1 | 5 | 2 |
| Sol 对照（8 项） | 4 | 1 | 2 | 1 |
| 两模型最佳业务结果 | 6 | 1 | 2 | 1 |

Luna 首轮结果只有 PVT-03 通过独立 Oracle；经正常澄清与交互后，Luna 最终有 PVT-02、PVT-03 两项通过。Sol 将 PVT-05、PVT-07、PVT-08、PVT-10 完成到 Oracle 通过；PVT-06 部分满足，PVT-01 与 PVT-09 失败，PVT-04 因同一 Provider 接口兼容错误阻断。

**总体判断：** 目前可完成部分有明确数据范围、关联和文件要求的业务任务，但完成情况受任务类型和执行轮次影响。简单库存/订单报表、模板填报及对账任务在 Sol 对照中有成功案例；产品档案范围解释、历史库存还原和连续编辑仍暴露明显能力缺口。不能据此认定产品已稳定适合广泛用户试用；是否开展受限试用由负责人结合本报告决定。

本轮通过 Odoo Shell 驱动真实 `llm.thread.generate`、真实 Provider、现有 Retriever/Office/Hosted Code Interpreter 和现有 Candidate 流程；不以手工伪造 Tool Call 代替 Agent 行为。独立 Oracle 使用当前数据库可见记录和已生成工作簿核对结果。全程使用 UID 2，未使用 `sudo()`，未修改业务记录。测试线程、消息、Candidate、Current、版本及附件是验收流程产生的非业务测试工件。

核心业务执行没有被浏览器登录阻断；但本轮没有用真实浏览器完成用户界面审阅和下载验证。因此表中的业务结果不代表 Codex 浏览器 UI HVR 已通过。成功任务的确认、Finalize 和附件 SHA 通过现有服务路径核验；UI 展示与浏览器下载统一记为 **NOT VERIFIED**。

HVR-07 后续调试已停止。本轮没有触碰 Candidate v1948 或其历史验证记录。

## 2. 方法、范围与证据口径

### 2.1 执行方法

- 每项 PVT 使用独立 Odoo Thread；PVT-09 的三轮编辑在同一 Thread 内连续进行。
- PVT-01 Luna 的审计证据跨 Thread 5789、5790；该任务的重试/澄清没有完全保留在单一 Thread，作为执行偏差记录，不将两个 Thread 合并成一次连续对话证据。
- 使用 OpenAI Provider 上配置的 Agent 模型 `gpt-6-luna` / `gpt-6-sol`，记录的 reasoning effort 为 `none`。
- 对业务含义确需澄清的任务，允许按任务书进行正常用户澄清；不向 Agent 提供技术模型名、字段名、关联路径、Domain 或 Tool Call 方案。
- 除 PVT-09 的规定连续编辑外，不进行无上限重试；失败后记录实际结果，不现场改 Prompt、Mapping、Tool Schema 或产品代码。
- 独立 Oracle 只用于本轮开发验收，不进入产品运行时，也没有将 Oracle 答案注入 Agent。
- PVT-07 主工作表渲染检查、PVT-08 模板版式及 PVT-06 打印检查使用已有渲染证据；未操作浏览器。
- Provider 请求审计里的 `model` 字段记录为 `gpt-6-luna` / `gpt-6-sol`；Provider 配置显示名称仍为 “OpenAI GPT-5.6 Luna”。本报告以实际请求的模型字段为准。
- 运行清单没有记录 Git commit 或源码快照哈希。报告制作阶段检查时，工作区已有多处 tracked source diff；现有证据不能确定这些差异何时产生，也不能证明它们在全部 PVT 运行期间始终不变。因此每次 PVT 对应的不可变源码 revision 为 UNKNOWN。本报告制作阶段没有修改产品代码，也没有提交 Git。

驱动脚本与统计文件：[`run_pvt_agent.py`](evidence/PVT_20261203/run_pvt_agent.py)、[`aggregate_metrics.py`](evidence/PVT_20261203/aggregate_metrics.py)、[`metrics_summary.json`](evidence/PVT_20261203/metrics_summary.json)。原始输入、Provider 请求/响应审计、Agent 工具轨迹、Shell 运行记录、Oracle 和候选文件按任务保存在 [`evidence/PVT_20261203/`](evidence/PVT_20261203/)。

### 2.2 结果状态解释

- **PASS**：本轮要求的核心业务结果经独立 Oracle 核对；可用任务已走现有确认/Finalize 服务流程。产品内部的 `PARTIALLY_VERIFIED` 是现有验证器结果，不覆盖独立 Oracle 结论，报告中另行注明。
- **PARTIAL**：有可检查的候选文件，但至少一项明确业务或输出要求未完成，或不能由现有证据确认。
- **FAIL**：实际执行产生了与业务目标不符的结果、没有可用交付物，或连续任务未完成其规定步骤。
- **BLOCKED**：Provider/执行基础设施在 Agent 触达业务工具前阻断，或请求未返回，无法评价任务本身能力。
- **NOT REACHED**：上游步骤阻断后未触达的单项能力；用于任务内部阶段，不替代该任务总状态。

### 2.3 UI 验收边界

任务书允许在浏览器无法使用时由 Odoo Shell 驱动真实 Agent。故本报告评价真实 Agent/Provider/工具链及 Odoo 附件产物，不把 Shell 调用伪称为 UI 操作。真实 UI 的 Thread 展示、人工浏览、浏览器下载体验均为 **NOT VERIFIED**。

## 3. 十项任务结果总览

| PVT | GPT-6 Luna | GPT-6 Sol 对照 | 最佳结果 | 主要结果 |
|---|---|---|---|---|
| 01 客户产品档案导出 | FAIL | FAIL | FAIL | Luna 初始范围导出 3,205 行，而独立客户产品 Oracle 为 122 个；澄清后第二候选无法由独立解析器读取。Sol 生成的版本停在 `verifying`，无文件名与 SHA。 |
| 02 客户当前库存明细 | PASS | 未运行（Luna Oracle 已通过） | PASS | 澄清目标为 Sunwoda Europe GmbH 后，18/18 库存行、产品汇总与 Oracle 相符；Candidate SHA 与附件 SHA 相同。 |
| 03 客户月度出入库统计 | PASS | 未运行（Luna Oracle 已通过） | PASS | 10 条入库、109 条出库、6 个客户汇总与 Oracle 相符，摘要顺序为订单总数降序。 |
| 04 客户库存货龄分析 | BLOCKED | BLOCKED | BLOCKED | 两模型均在首次 Provider 调用返回 HTTP 400；未发生 Retriever/Office 调用，没有任务结果。 |
| 05 产品月度出入库统计 | FAIL | PASS | PASS | Luna 收集了数据但版本 1956 没有可用 XLSX；Sol 的三表、96/186 订单、107/242 订单产品组、68 个汇总行及每月订单数均与 Oracle 一致。 |
| 06 Packing List | PARTIAL | PARTIAL | PARTIAL | Sol 展示订单产品及包裹记录并说明未确认的包装分配；重量口径未确定而总毛重留空、地址重复国家名。Oracle 的产品列比较与工作表非相邻列布局不一致，因此逐字段来源核对仍未完成。 |
| 07 CMR 模板填报 | BLOCKED | PASS | PASS | Luna 最后一个 Provider 请求未返回，人工中断前无 Candidate；Sol 的 CMR 核心字段、UN 3480、重量/体积、签署留空及主表 A4 纵向单页通过 Oracle/渲染检查。 |
| 08 陌生模板填报 | FAIL | PASS | PASS | Luna 候选中包含错误的负库存记录，且打印区域未扩展；Sol 的 18 行库存、合计公式与打印区域正确，原模板标题和主体保留。 |
| 09 Excel 连续编辑 | FAIL | FAIL | FAIL | Luna 未完成首轮可用工作簿；Sol 首轮汇总通过，但第二轮新增字段未可靠映射，候选被拒绝；第三轮没有完成完整要求，未交付通过的最终版本。 |
| 10 外部库存对账 | FAIL | PASS | PASS | Luna Office 导出结束于 `indeterminate` / `provider_export_unavailable`，无 Candidate；Sol 20 条匹配组、19 条差异及分类计数全部与独立 Oracle 一致。 |

## 4. 各项执行记录

### PVT-01 — 客户产品档案导出：FAIL / FAIL

测试客户为 Hoymiles Power Electronics B.V.。Luna Candidate v1949 的工作表有 3,205 行，Oracle 期望客户有效产品 122 个：缺失 0、额外 3,039 个产品编码，范围不符。允许用户澄清为“当前仍有效且出现在客户订单或现有库存中的产品”后，v1950 生成的 XLSX 在独立 `openpyxl` 读取时抛出 `TypeError: expected Alignment`；不能以此断言所有 Excel 客户端均无法打开，但本轮不能证明文件有效或业务结果正确。Sol Thread 5800 也没有形成可用文件：v1960 停在 `verifying`，没有文件名、SHA 或可核对附件。两模型均未完成。

证据：`PVT-01_Luna_attempt02/oracle_check.json`、`PVT-01_Luna_clarification/run_manifest.json`、其中 v1950 候选、`PVT-01_Sol/run_manifest.json` 及两组 Provider 审计。

### PVT-02 — 客户当前库存明细：PASS（Luna）

任务澄清将客户确定为 Sunwoda Europe GmbH，并确认查询当前实际库存。最终 v1954 有 18 条明细，Oracle 18 条，缺失/额外/字段差异均为 0；产品汇总预期数量 18，汇总公式语义正确。附件 SHA 与版本 SHA 一致。该任务在数据正确性和现有确认/Finalize 服务流程上完成；Provider 内部工作簿回执仍标为 `PARTIALLY_VERIFIED`，因此保留这一区别。未启动 Sol。

证据：`PVT-02_Luna_clarification/oracle_check.json`、`PVT-02_Luna_accept/`、`PVT-02_Luna_accept_exact/`、Thread 5791 的 Provider 审计和 Candidate v1954。

### PVT-03 — 客户月度出入库业务统计：PASS（Luna）

候选 v1955 的入库明细 10/10、出库明细 109/109，唯一订单号数及客户、日期、参考号字段均与 Oracle 一致；6 客户汇总与 Oracle 完全一致，工作簿摘要按订单总数降序。附件 SHA 与候选 SHA 一致，现有确认/Finalize 流程完成。内部验证器状态仍为 `PARTIALLY_VERIFIED`，独立业务 Oracle 结果为通过。未启动 Sol。

证据：`PVT-03_Luna/oracle_check.json`、`PVT-03_Luna/Candidate_v1955_2026_11_customer_inout_orders.xlsx`、`PVT-03_Luna/run_manifest.json`。

### PVT-04 — 客户库存货龄分析：BLOCKED（两模型）

Luna（Thread 5793）与 Sol（Thread 5801）的 Provider 请求都在首轮返回 HTTP 400，未调用 Retriever、Office，也未生成版本。记录的模型 reasoning effort 为 `none`，Provider 错误指出在 `/v1/chat/completions` 中该 GPT-6 模型的 function tools 与 reasoning 参数不兼容，并建议使用 `/v1/responses` 或 `reasoning_effort='none'`。尽管任务运行上下文记载设置为 `none`，错误仍由当前 Chat Completions 路径返回。由于本轮冻结产品配置、不做架构调整，任务本身能力未被触达，状态为 BLOCKED，不计为业务 FAIL。

证据：`PVT-04_Luna/provider_sdk_audit.jsonl`、`PVT-04_Sol/provider_sdk_audit.jsonl`、对应 `request_context.json`、`run_manifest.json`。

### PVT-05 — 产品月度出入库数量统计：Luna FAIL，Sol PASS

Luna Thread 5794 完成 Retriever 数据收集（96 条入库、186 条出库），但 v1956 停在 `verifying`，没有文件名或 SHA，无法进行 Oracle 核验。Sol Thread 5802 生成 v1961：入库 96 个订单、出库 186 个订单；订单产品组分别 107、242 行；月度产品汇总 68 行；月份订单计数为 6 月 59/52、7 月 18/52、8 月 16/38、9 月 3/44，所有字段、数量和汇总均与独立 Oracle 一致。附件 SHA 与 Candidate SHA 相同，走过接受、Finalize 服务流程。内部验证器仍记录 `PARTIALLY_VERIFIED`。

证据：`PVT-05_Luna/run_manifest.json`、`PVT-05_Sol/oracle_check.json`、Candidate v1961、Provider 审计及运行记录。

### PVT-06 — Packing List 生成：PARTIAL（两模型）

Luna v1957 将项目所有者用作发货方，并未正确呈现三条订单产品行，未达到交付要求。

Sol v1962 正确识别订单号、参考号、三条产品编码及数量字段，并列出两条托盘记录；UID 2 的独立 ORM 检查确认源记录没有包装与产品关系。候选因此把产品标成未分配到包裹，发货方法人实体留空，并解释不确定的重量口径，没有凭空填充。打印渲染为 A4 横向单页。Oracle 脚本报告产品行不匹配，但读到的三元组为 `[代码, 空值, 产品名]`；实际工作表把产品名和数量放在非相邻的 C 列和 G 列。现有 Oracle 结果因此不能证明文件中的名称/数量有错，也不能作为完整的逐字段核对。订单地址重复了国家名；重量是每件还是每包未确定，Packing List 的总毛重留空。由于逐字段 Oracle 未完成且总毛重未解决，整体为 PARTIAL，未接受为最终完成。

证据：`PVT-06_Sol/oracle_check.json`、`orm_oracle_extra.json`、`order_address_oracle.json`、`render/`、Candidate v1962；Luna 证据在 `PVT-06_Luna/`。

### PVT-07 — CMR 模板填报：Luna BLOCKED，Sol PASS

Luna Thread 5796 共记录 13 次请求、12 次响应，最后一个 Provider 请求持续无返回；执行人员在等待后手工中断，未生成 Candidate。这是请求挂起，不归为 CMR 业务规划 FAIL。

Sol Thread 5804 Candidate v1963 的订单号/参考号、发货方地址、收货方、交货地址、3 种产品及数量、1 个托盘、219.5 kg 和 0.96 m³ 与 Oracle 一致；正文有 UN 3480 和 ADR 人工审核提示。签名、承运人及收货确认栏留空；模板合并区域和 A4 纵向设置保持，CMR 主表渲染为一页。整个工作簿另有一页 Review notes，因此整个工作簿 PDF 是两页。按任务书“CMR 主表 A4 纵向单页”的要求，主表版式通过。确认/Finalize 走现有服务流程，附件 SHA 与 Candidate SHA 一致。Sol 输出中的 ADR 全称、包装等级等源数据缺项被说明，未伪造。

证据：`PVT-07_Sol/oracle_check.json`、`orm_oracle_extra.json`、`orm_lines.json`、`render/`、Candidate v1963；Luna 审计在 `PVT-07_Luna/`。

### PVT-08 — 陌生 Excel 模板填报：Luna FAIL，Sol PASS

Luna v1959 工作表扩展至 44 行，出现 18 条 `Partners/Vendors` 负库存行，并且打印区域没有随明细扩展，Oracle 结果不正确。

Sol v1964 的客户库存明细与 18 条 Oracle 记录完全一致，无缺失、额外、负数或重复，数量总计 18；模板标题、客户、日期和原始栏目保留，合计公式扩展为 `=SUM(I8:I25)`，打印区域扩大到 `$B$2:$J$26`，A4 横向单页设置保留。候选另有“数量补充”和“填报说明”两个工作表，任务书未禁止附加工作表；主模板工作表视觉检查通过。附件 SHA 与 Candidate SHA 一致，正常确认/Finalize 服务流程完成。内部验证状态为 `PARTIALLY_VERIFIED`，Oracle 业务数据通过。

证据：`PVT-08_Luna_clarification/`、`PVT-08_Sol/oracle_check.json`、Candidate v1964、`PVT-08_Sol/render/`。

### PVT-09 — Excel 连续编辑：FAIL（两模型）

Luna Thread 5798 在初始数据收集/分页阶段未获得可用工作簿，无法完成三轮连续修改。

Sol Thread 5806 的第一轮新增产品汇总工作表，18 条源明细保持不变，汇总值/公式范围与 Oracle 相符，v1965 被接受为 Current 后才继续后续编辑。第二轮要求添加“产品类别”和“入库日期”，Agent 无法可靠将 Odoo 数据绑定到已有明细：v1966 仅调整了列宽，v1967 虽增加两个标题，但新列内容为空且被拒绝。第三轮生成 v1968，但没有证据证明完成按产品编码/库位排序；自动筛选和冻结窗格本来已存在，不能代替排序与列宽调整后的整体验收。没有形成覆盖全部三轮要求的最终通过版本。任务失败，尽管首轮能力部分通过。

证据：`PVT-09_Sol/oracle_check.json`、`PVT-09_Sol/` 下的连续 Provider 审计、Agent 轨迹、版本清单及 Candidate v1965–1968；Luna 证据在 `PVT-09_Luna/`。

### PVT-10 — 外部 Excel 与 Odoo 库存差异分析：Luna FAIL，Sol PASS

Luna Thread 5799 的数据收集后，Office 执行结果为 `indeterminate` / `provider_export_unavailable`，没有 Candidate，未能核对。

Sol Thread 5807 v1969 的 20 个对账分组、19 条差异及差异工作表逐条与 Oracle 相符。分类为匹配一致 1、数量不一致 1、仅客户存在 1、仅 Odoo 存在 16、单位不一致待核查 1、无法可靠匹配 0；不同单位未被直接合并。附件 SHA 与候选 SHA 一致，走过接受/Finalize 服务流程。Oracle 数据结果通过；内部候选验证仍记录 `PARTIALLY_VERIFIED`。

证据：`PVT-10_Sol/oracle_check.json`、Candidate v1969、`PVT-10_Sol/run_manifest.json`、Provider 审计；Luna 证据在 `PVT-10_Luna/`。

## 5. 模型及执行效率统计

下表中的 Agent 输入、缓存输入、输出 Token 来自 Provider SDK 审计；**缓存输入是输入 Token 的子集，不可相加**。Hosted CI Token 按现有 Candidate/CI usage 回执累计；没有有效回执的任务记为 `—`，不推测。Provider 秒数是采集到的 Provider 调用耗时之和，不是含澄清、人工等待和确认的端到端墙钟时间。

| 模型 | PVT | Provider 请求 | Retriever / Office | Agent 输入 / 缓存输入 / 输出 Token | Hosted CI 输入 / 输出 Token | Provider 调用秒数 |
|---|---|---:|---:|---:|---:|---:|
| Luna | 01 | 30 | 26 / 6 | 610,779 / 385,044 / 4,939 | 59,769 / 7,405 | 214.6 |
| Luna | 02 | 22 | 19 / 8 | 327,025 / 162,201 / 4,990 | 48,237 / 16,695 | 278.8 |
| Luna | 03 | 7 | 2 / 3 | 158,633 / 132,437 / 1,169 | 18,933 / 8,166 | 102.2 |
| Luna | 04 | 1 | 0 / 0 | 0 / 0 / 0 | — | 1.7 |
| Luna | 05 | 5 | 7 / 1 | 147,593 / 111,350 / 1,855 | — | 143.0 |
| Luna | 06 | 7 | 5 / 4 | 275,937 / 229,672 / 4,763 | 23,417 / 12,552 | 153.1 |
| Luna | 07 | 13 | 16 / 0 | 366,767 / 305,023 / 1,022 | — | 未记录完整 |
| Luna | 08 | 4 | 0 / 2 | 30,082 / 12,796 / 1,904 | 44,748 / 9,291 | 150.3 |
| Luna | 09 | 11 | 2 / 6 | 99,763 / 82,421 / 1,927 | — | 115.3 |
| Luna | 10 | 8 | 4 / 2 | 127,972 / 83,543 / 1,511 | — | 130.8 |
| Sol | 01 | 10 | 13 / 1 | 502,026 / 415,757 / 1,277 | — | 161.6 |
| Sol | 04 | 1 | 0 / 0 | 0 / 0 / 0 | — | 35.1 |
| Sol | 05 | 9 | 10 / 3 | 470,328 / 410,143 / 3,034 | 10,310 / 4,959 | 105.4 |
| Sol | 06 | 8 | 11 / 2 | 391,714 / 330,287 / 4,317 | 16,929 / 4,874 | 100.6 |
| Sol | 07 | 10 | 17 / 3 | 537,337 / 390,271 / 3,285 | 18,747 / 5,819 | 112.9 |
| Sol | 08 | 11 | 11 / 3 | 399,892 / 288,698 / 2,009 | 13,329 / 4,698 | 99.1 |
| Sol | 09 | 19 | 6 / 10 | 752,826 / 432,312 / 2,842 | 56,921 / 8,685 | 266.0 |
| Sol | 10 | 9 | 7 / 3 | 448,281 / 391,021 / 2,163 | 10,876 / 5,861 | 100.5 |

| 汇总 | Luna | Sol | 合计 |
|---|---:|---:|---:|
| Provider 请求 | 108 | 77 | 185 |
| Retriever 调用 | 81 | 75 | 156 |
| Office 调用 | 32 | 25 | 57 |
| Provider 工具调用总数 | 113 | 100 | 213 |
| Agent 输入 Token | 2,144,551 | 3,502,404 | 5,646,955 |
| 其中缓存输入 Token（已包含于输入） | 1,504,487 | 2,658,489 | 4,162,976 |
| Agent 输出 Token | 24,080 | 18,927 | 43,007 |
| 可见 Hosted CI 输入/输出/推理合计 | 249,213 | 162,008 | 411,221 |
| Provider 调用耗时累计 | 1,289.8 秒 | 981.0 秒 | 2,270.8 秒 |

**费用：UNKNOWN。** 当前证据包含 Token usage，但没有可核对的账单单价、折扣、缓存计价或 Hosted CI 计费回执，因此不从 Token 数推算费用。PVT-07 Luna 有一个请求未返回，审计里 13 请求、12 响应；不把缺失耗时补估为零。PVT-04 两个 Provider 请求均以 HTTP 400 结束。

## 6. 文件与生命周期结果

- Oracle 通过的主 Candidate：PVT-02 v1954、PVT-03 v1955、PVT-05 v1961、PVT-07 v1963、PVT-08 v1964、PVT-10 v1969。每个对应的附件 SHA 与 Candidate SHA 在现有清单中相同。
- PVT-06 Sol v1962 有可读候选文件，但业务核对仍有未解决差异，未列为最终完成。
- PVT-01 Sol v1960、PVT-05 Luna v1956 均没有可用文件名/SHA；PVT-04 两模型无候选；PVT-07 Luna 没有候选；PVT-09 未形成完成三轮需求的最终版本；PVT-10 Luna 无候选。
- 所有成功任务的确认及 Finalize 是经现有 Odoo 服务路径/Thread 工具流程处理，不以直接改数据库状态伪造。候选工作簿状态仍可能显示 `PARTIALLY_VERIFIED`，这与独立 Oracle 的业务结果分开记录。
- 本轮没有确认真实浏览器下载成功，UI 展示/下载列为 NOT VERIFIED；不把附件存在或 SHA 一致表述成浏览器下载已通过。

## 7. 共性观察

1. **Agent 输入 Token 较高。** Luna 合计约 214 万，Sol 合计约 350 万；调用中重复包含 Thread/System/工具上下文和多轮历史。缓存输入占比高，但仍是实际输入 Token 的一部分。此报告仅记录现状，不开展本轮未授权的优化。
2. **业务成功不等同内部验证器标记为完全验证。** PVT-02、03、05、07、08、10 的独立 Oracle 通过，但部分 Candidate 回执仍是 `PARTIALLY_VERIFIED`。本轮同时保留了两种事实，没有将内部状态改记为 PASS，也没有以工具调用成功替代 Oracle。
3. **模型差异可见但样本量有限。** Sol 对 PVT-05/07/08/10 得到 Oracle 通过，而 Luna 对应执行未完成或失败；两模型在 PVT-04 均被同一个接口兼容问题阻断，PVT-06 都是 PARTIAL、PVT-09 都未完整完成。每任务通常只执行一次，不能据此推断普遍模型胜率或作永久选型结论。
4. **跨轮编辑是当前明显弱项。** PVT-09 的首轮汇总可正确完成，但新增源数据列和后续要求不能稳定累积到同一最终工作簿。
5. **UI 交付能力尚未评估。** Shell 端真实 Thread 和服务生命周期可以提供核心 Agent 能力证据，但不能覆盖真人在 Discuss 页面审阅 Candidate、点击确认及下载的体验。

## 8. 结论与建议

按本轮有限测试，GPT-6 Luna 在十项中有两项最终 Oracle 通过、一项部分完成、五项失败、两项阻断；GPT-6 Sol 对照八项中四项通过、一项部分完成、两项失败、一项阻断。跨模型最佳结果为六项通过、一项部分完成、两项失败、一项阻断。

结果显示 Office Engine 已能完成若干真实库存、订单汇总、模板填报和对账任务，但仍不能稳定完成复杂业务范围选择、历史货龄推导、Packing List 信息完整性以及连续工作簿编辑。本轮只验证开发库中的具体数据集，成功率不能外推为所有客户、模型或任务的普遍能力。

**有限用户试用建议：** 如开展试用，应限于有人审阅的低风险任务，并将结果在投用前独立核对；不建议把产品描述为可稳定自主处理任意复杂 ERP 办公任务。以上为基于本轮证据的建议，不构成新增产品门禁。

**Agent Runtime 路线评估：** 本轮证据足以支持继续把执行稳定性、上下文成本、连续编辑和 GPT-6 Chat Completions 工具兼容性纳入负责人评审；但单次样本不足以证明必须启动替换 Runtime 或另建 BeeSmart Agent 项目。建议先由负责人结合原始轨迹决定是否开展专门路线评估，不在本报告中启动新工作。

## 9. 证据索引

证据根目录：[`evidence/PVT_20261203/`](evidence/PVT_20261203/)。每个 PVT 子目录保存请求上下文、Provider SDK 审计、Agent 轨迹、运行清单及 Shell 记录；存在输出的子目录还保存 Candidate XLSX、Oracle JSON、附件 SHA 或渲染结果。主要证据：

- 任务书：[`Office Engine 产品可用性验证任务书 v1.0.md`](Office%20Engine%20产品可用性验证任务书%20v1.0.md)
- Provider 调用和 Token 汇总：[`metrics_summary.json`](evidence/PVT_20261203/metrics_summary.json)
- 统计脚本：[`aggregate_metrics.py`](evidence/PVT_20261203/aggregate_metrics.py)
- PVT-01：`PVT-01_Luna_attempt02/`、`PVT-01_Luna_clarification/`、`PVT-01_Sol/`
- PVT-02：`PVT-02_Luna_clarification/oracle_check.json`、`PVT-02_Luna_accept/`、`PVT-02_Luna_accept_exact/`
- PVT-03：`PVT-03_Luna/oracle_check.json`、`PVT-03_Luna/`
- PVT-04：`PVT-04_Luna/provider_sdk_audit.jsonl`、`PVT-04_Sol/provider_sdk_audit.jsonl`
- PVT-05：`PVT-05_Sol/oracle_check.json`、`PVT-05_Sol/Candidate_v1961_SolaX_2026-06_to_09_warehouse_orders.xlsx`
- PVT-06：`PVT-06_Sol/oracle_check.json`、`orm_oracle_extra.json`、`render/`、Candidate v1962
- PVT-07：`PVT-07_Sol/oracle_check.json`、`orm_oracle_extra.json`、`orm_lines.json`、`render/`；Luna 原始挂起请求在 `PVT-07_Luna/`
- PVT-08：`PVT-08_Sol/oracle_check.json`、`PVT-08_Sol/render/`、`PVT-08_Luna_clarification/`
- PVT-09：`PVT-09_Sol/oracle_check.json`、`PVT-09_Sol/`、`PVT-09_Luna/`
- PVT-10：`PVT-10_Sol/oracle_check.json`、`PVT-10_Sol/`、`PVT-10_Luna/`

可直接检查的主要工作簿及 SHA：

| PVT | 工作簿 | SHA-256 | 结果 |
|---|---|---|---|
| 01 Luna v1949 | [XLSX](evidence/PVT_20261203/PVT-01_Luna_attempt02/Candidate_v1949_hoymiles_power_electronics_products.xlsx) | `6a68a81cc41342a95f33c7283e780f640e5ae1362a04fe969b75dfe6fc96f899` | 3,205 行，Oracle 122 行；范围不符 |
| 01 Luna v1950 | [XLSX](evidence/PVT_20261203/PVT-01_Luna_clarification/Candidate_v1950_hoymiles_current_products.xlsx) | `bbbb70efb50d1f09862b8a23ebfc90f2106bbe627cff4a903119e65d75ab7b4b` | 独立解析失败 |
| 02 Luna v1954 | [最终工作簿](evidence/PVT_20261203/PVT-02_Luna_accept_exact/Candidate_v1954_Sunwoda_Europe_GmbH_Current_Inventory.xlsx) | `b07e0beb8f5b4c42fb9c1ab831f7e89609ee58db209e29590e0422be676e1f61` | Oracle 通过 |
| 03 Luna v1955 | [最终工作簿](evidence/PVT_20261203/PVT-03_Luna_finalize/Candidate_v1955_2026_11_customer_inout_orders.xlsx) | `2e2dae794fd74022d25611cc78d95358b2b45cba53ed4265f07c292d2278fd24` | Oracle 通过 |
| 05 Sol v1961 | [最终工作簿](evidence/PVT_20261203/PVT-05_Sol_finalize/Candidate_v1961_SolaX_2026-06_to_09_warehouse_orders.xlsx) | `0802f5c9f16bf00981a389266e9bdc92a21a0be0ef266bfa8c6a5c087d493f55` | Oracle 通过 |
| 06 Sol v1962 | [Candidate](evidence/PVT_20261203/PVT-06_Sol/Candidate_v1962_Packing_List_OO202611102760.xlsx) | `d6973ef11d6e124950c3a9caf612e2954c01bb8c1f247f10491549f4eaea6a15` | PARTIAL |
| 07 Sol v1963 | [最终工作簿](evidence/PVT_20261203/PVT-07_Sol_finalize/Candidate_v1963_CMR_Candidate_OO202611092750.xlsx) | `5d7aa490be06f556f010cfaaad7afc3f08936c2a09ebfbccc3855b68f0b9e596` | CMR 主表 Oracle/版式通过 |
| 08 Sol v1964 | [最终工作簿](evidence/PVT_20261203/PVT-08_Sol_finalize/Candidate_v1964_Sunwoda_inventory_candidate.xlsx) | `c389c5d180ce83b104949a3c6bfbc95602fb93bffb1d6b49441721e81827ffa1` | Oracle 通过 |
| 09 Sol v1965 | [首轮已接受工作簿](evidence/PVT_20261203/PVT-09_Sol_accept1/Candidate_v1965_库存明细_产品汇总.xlsx) | `cc226a02a12624cc29eaf7e8395eaa18ca57bfd48a3628189eb45773a9e2e7e7` | 首轮通过，三轮整体未完成 |
| 10 Sol v1969 | [最终工作簿](evidence/PVT_20261203/PVT-10_Sol_finalize/Candidate_v1969_Sunwoda_stock_reconciliation_Candidate.xlsx) | `02471104db46886457feeb1bd1e1e4dcfa4df838a743b9f02ee840d5231ab173` | Oracle 通过 |

**未完成验证事项：** 所有任务的真实浏览器 UI 展示及下载体验；PVT-01 两模型可用输出；PVT-04 业务能力（被接口阻断）；PVT-06 总毛重业务口径未确定、产品行逐字段 Oracle 未完成；PVT-09 完整三轮连续修改；API 费用。上述均按实际情况标注，未虚构 PASS。
