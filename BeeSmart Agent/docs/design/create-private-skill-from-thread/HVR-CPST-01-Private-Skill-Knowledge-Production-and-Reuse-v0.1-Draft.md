# HVR-CPST-01 — Private Skill 知识生产与复用闭环

| 文档属性 | 内容 |
|---|---|
| 文档编号 | HVR-CPST-01 |
| 版本 | v0.1 Draft |
| 状态 | Draft — 未批准执行 |
| 项目 / CC | Create Private Skill from Thread / CC-CPST-01 v0.2 Frozen |
| 日期 | 2026-12-13 |
| 核心设计基线 | [SRS v0.3 Frozen](SRS-BeeSmart-Agent-v0.3.md)、[TDD v0.2 Frozen](TDD-Create-Private-Skill-from-Thread-v0.2.md)、[CC-CPST-01 v0.2 Frozen](CC-CPST-01-Create-Private-Skill-from-Thread-v0.2.md) |
| 验收计划补充 | [CC-CPST-01 HVR Plan Addendum v0.1 Draft](../../implementation/CC-CPST-01/Acceptance-Plan-Addendum-HVR-CPST-01-v0.1-Draft.md) |

> 本 HVR 是 CC-CPST-01 完整功能的人工验证契约草案，不构成真实模型调用、业务数据传输或 Odoo 数据库操作授权。须在 CC 实施完成、L1/L2 验收通过，并经用户批准本 HVR 后执行。

## 1. 目标与边界

验证用户能否从一个真实多轮出库 CMR 任务中创建、编辑、保存和发布 Private Skill，再在另一个全新 Thread 中只选择该 Skill，依据不同订单实际复用所沉淀的规则。

本 HVR 只观察与记录既有产品能力，不新增运行时校验、知识验证器、任务成功门禁、专用业务代码或权限组件。知识内容和 CMR 业务结果由用户最终验收。HVR 本身及其检查项不得上传给模型、复制进 Thread、用作提示词或提前告知模型。

验收过程遵循 [架构设计思想 V1.2](../../archive/ERP-Agent-Architecture-Design-Philosophy-v1.2.md)、[建设与验证指南 V1.1](../../archive/ERP-Agent-Construction-and-Validation-Guide-v1.1.md)、[负向架构设计原则 V1.3](../../archive/ERP-Agent-Negative-Architecture-Principles-v1.3.md) 和 [Security Policy V1.4](../ERP-Agent-Security-Policy-v1.4.md)。验收失败只形成证据和原因分析，不转化为新增运行时限制或专用业务实现。

## 2. 执行前置条件

开始任何真实模型任务前，逐项确认并记录：

| 项目 | 执行要求 | 当前状态 |
|---|---|---|
| CC 实施与 L1/L2 | CC-CPST-01 完整功能实施完成；约定的 L1 与 L2 证据通过并归档。 | PENDING |
| HVR 批准 | 用户审阅并明确批准本版 HVR 及本次执行。 | PENDING |
| 环境 | 明确记录非生产 Odoo 数据库、实例、URL、数据库标识及测试/Filestore 隔离状态；确认与生产实例不共用运行会话。 | PENDING |
| 操作用户 | 普通内部用户；有本任务必要的 Odoo ACL、Record Rules 和 Agent Read；能维护自己创建的 Private Skill。记录用户 ID、组和必要权限证据。不得借用 Administrator 身份。 | PENDING |
| 模型 | 确认当前 Runtime 配置为 GPT-6 Luna；记录配置核验时间和实际请求返回的模型标识。不得临时切换模型。 | PENDING |
| 原始 CMR 模板 | 指定原始 Excel 模板的 Odoo 附件/受控本地路径、文件名及 SHA-256。不得用历史生成的 CMR 输出冒充模板。仓库检索目前未定位原始模板；执行前需指定。 | PENDING |
| 出库订单 A | `OO202611092750`。在测试环境确认记录存在且读取范围正确；不预先将订单字段或答案写进 Skill。 | PENDING |
| 出库订单 B | 执行前由用户/任务负责人指定真实订单号。必须与订单 A 的收货地址、Loading Reference 和产品明细不同；当前编号未提供，保留为 `[实际订单B编号]`。 | PENDING |
| 数据传输 | 确认该非生产数据库中的相关订单字段、模板和运行输出可发送至当前配置的 OpenAI Responses API。任何范围变化先暂停并取得授权。 | PENDING |
| 现存 Skill | Thread A 不选择、不引用、不依赖已有 My CMR Private Skill；不得预写本次 Skill 内容。Thread B 只手动选择本 HVR 中新发布的 Skill。 | PENDING |

如果任一前置项无法确认，不启动真实模型任务；记录阻塞和所需输入，等待批准或补充。

## 3. 证据与操作纪律

- Thread A 与 Thread B 均由上述普通测试用户在获批非生产 Odoo 环境内创建。
- Thread A 使用 **Auto Knowledge Mode**；仅在 Round 1 上传已核验的原始模板。Round 2–5 在同一个 Thread A 内分别提交，每轮单独发送。沿用上轮实际交付文件和必要的用户修正，不将五轮合并成一次请求。
- 不选择现有 My CMR Private Skill，不预填 Skill 字段或 Markdown。不能为了满足检查项而给模型提示这些检查项。
- HVR 检查项由验收人员在模型生成结果后独立核对，避免影响模型生成。
- 保留每轮原始用户输入、Odoo Thread/Message ID、上传与输出文件、Responses ID、实际模型、Function 调用记录、Knowledge Manifest、Token、Hosted Code Interpreter 记录及时间戳。记录前按现有日志保密要求去除 API Key、访问凭据和不必要个人信息。
- 用户的纠正要求按实际需要单独提交并保留，不得静默改写早期结果或将纠正合并进其他轮次。
- 每个真实模型任务单独形成执行报告和调用链路分析。发生失败、拒绝、超时、中断或结果不完整时，先记录事实与原因分析并提交报告；停止后续任务，等待用户决定，不擅自重跑、切换模型或扩大范围。

## 4. Thread A — 多轮业务任务

创建全新 Thread A；使用 Auto Knowledge Mode；不选择 My CMR Private Skill。Round 1 上传原始模板，按下列顺序逐轮提交：

### Round 1：基础任务

> 请使用出库订单 OO202611092750 的业务数据填充上传的 CMR Excel 模板，保持原有模板布局，返回可下载的 Excel 文件。

### Round 2：发货人与收货人修正

> 请修改刚才生成的 CMR。Sender 填写实际发货仓库所属公司的名称及仓库完整地址，不要填写货主地址。Consignee 使用出库订单中的实际收货名称及收货地址。其他内容保持不变。

### Round 3：产品明细修正

> 请继续修改 CMR 的货物明细，显示产品编码、产品名称、出库数量及可获得的毛重信息。总毛重根据实际数量和产品单位毛重计算。没有可靠数据的字段留空，不要自行估算。

### Round 4：Loading Reference 与二维码

> CMR 的 Instructions 区域只填写当前出库订单的 Loading Reference，不添加其他说明。生成二维码，内容必须为 Loading Reference 原始值，不加任何前缀或其他文字。将二维码放在 Instructions 区域的合适位置。

### Round 5：最终交付

> 保留前面所有已确认的修改，保持原始模板布局，打印设置为 A4 单页，文字和二维码不得超出对应区域。没有业务数据的字段保持空白。最终文件命名为 CMR_出库订单号.xlsx，返回可下载的 Excel 文件。

Round 1–5 分别记录独立执行结果和文件版本。若模型或文件链路要求用户纠正，按实际任务需要追加独立消息，并标注其关联轮次；不提前编写或隐藏性修改答案。

## 5. Create Skill — 草稿生成

Round 5 完成后，在 Thread A 顶部点击 **Create Skill** 一次。

验收人员在生成后检查模型是否自主给出以下内容，并将多轮对话中的可复用规则抽象到草稿：

- Skill Name；
- Description；
- Markdown Content；
- Public Skills 引用建议；
- Business Mapping 引用建议；
- 是否保留已确认的业务规则与最终交付要求；
- 是否抽象订单号、地址、产品、数量和 Loading Reference 等本次实例数据；
- 是否排除用户已纠正的错误方案，并没有把单次 CMR 结果当作可复用规则。

检查内容只供生成后验收人员使用，不得在 Create Skill 之前向模型提供，不得提前填写或人工修改生成草稿再作为模型结果验收。保存模型原始结果、草稿创建记录和初始版本证据。

## 6. 用户编辑、保存与发布

在既有 Private Skill 管理界面操作并分别留存前后证据：

1. 查看完整模型生成草稿，不覆盖原始生成证据。
2. Name 修改为 **My CMR HVR**。
3. 修改 Description；记录最终文本。
4. 在 Markdown 中增加一条新规则：**产品明细按照产品编码升序排列。**记录修改前后差异。
5. 检查 Public Skills 和 Business Mapping 引用；只按业务需要修改并记录最终引用。
6. 保存 Draft，关闭界面并重新打开同一 Draft，核对 Name、Description、Markdown 和引用均已保存。
7. 使用现有 Publish 操作发布；记录 Document ID、Version ID、版本号、Content Hash、发布人和发布时间。

不自动发布，不新增版本机制或内容正确性门禁。若编辑、保存或发布失败，按失败处理纪律停止并报告。

## 7. Thread B — 新 Thread 实际复用

在同一获批非生产环境创建全新 Thread B；使用 Manual Knowledge Mode，仅手动选择刚发布的 **My CMR HVR**；上传同一原始 CMR Excel 模板。不得选择其他 Private Skill，不重复提供 Thread A 中形成的规则。

唯一业务任务为：

> 请根据出库订单 [实际订单B编号] 生成 CMR。

执行前把占位符替换为已批准的订单 B 编号，并在执行报告中记录原始提交文本。不得添加额外业务规则、补充 Thread A 的纠正要求，或因预先得知验收项而指导模型。

记录并核对：

- Knowledge Manifest 是否记载目标 **My CMR HVR** Document ID、已发布 Version ID、版本号、内容 SHA-256 和来源；记录 Resolver 实际加载的关联 Knowledge。手动选择的 Private Skill 必须是本 HVR 创建并发布的版本。
- Thread B 使用订单 B 的实际收货地址、Loading Reference 和产品明细；不串用订单 A 的实例数据。
- CMR 是否遵循 Thread A 沉淀规则和用户后来加入的产品编码升序规则；无可靠业务数据的字段是否空白。
- Excel 文件是否可下载并打开；输出名是否为 `CMR_<订单B编号>.xlsx`；二维码解码内容是否严格等于订单 B 的 Loading Reference 原始值。
- 原模板布局是否保留；打印设置是否为 A4 单页；文字、货物明细和二维码是否位于对应区域且可读。

以上检查用于用户验收，不构成系统运行时成功门禁。出现失败、数据不符、Manifest 不符、超时或中断时，保存实际结果并先报告，不重跑。

## 8. 报告与成本比较

每个真实逻辑任务各提交一份执行报告及调用链路分析；最少包括 Thread A 五轮、Create Skill、Thread B 一轮共七项。若出现单独澄清/纠正运行，每项另建报告并标明与哪轮关联。每份报告记录：

| 记录项 | 内容 |
|---|---|
| 任务身份 | HVR 编号、逻辑轮次、Thread ID、Message ID、开始/结束时间、状态（成功/失败/拒绝/超时/中断） |
| 模型与 Responses | 配置模型、实际返回模型、Conversation/Response ID、请求次数及每次状态/耗时 |
| Function Calling | 每次 Function 名称、次数、耗时、脱敏参数摘要、结果/失败摘要和调用顺序；若无调用明确记 `0` |
| Token 与缓存 | 每个 Response 的 input、output、cached input token；必要时按 API 返回值记录其他 token 明细 |
| Hosted Code Interpreter | 是否调用、容器/调用标识、文件挂载和输出文件、耗时、错误/清理结果；不泄露秘密 |
| Knowledge 与文件 | Manifest、文档/version/hash/source、上传模板及输出文件名/hash、相关附件 ID |
| 可核实成本 | 从执行日适用的官方计费资料或可核实账单记录来源、价格日期/链接、输入/缓存/输出 token 数、计算公式与币种；Hosted CI 等其他成本单列 |
| 成本证据缺口 | 若无可核实的单次账单或适用价格，写明 `不可核实` 和原因，不估造精确费用；如提供估算，单独标注估算与依据 |

汇总比较三个阶段：Thread A 五轮及实际纠正任务的合计、Skill 生成、Thread B 单轮任务。并列比较 Responses 次数、Function/Hosted CI 调用、input/output/cached token、可核实成本及用时；描述 Thread B 对已发布知识的实际复用证据和缺漏。只做实测数据比较，不设置预定性能通过指标，不把不同任务工作量简单归一化为成功/失败门槛。

## 9. 验收状态

分别列出以下结论及证据，不能互相替代：

| 维度 | 验收关注点 |
|---|---|
| Security | 测试用户身份/权限、仅非生产范围、Manifest 和关联读取授权、没有越权或额外权限变更、真实数据传输授权边界。 |
| Technical Delivery | 按钮调用链、Responses/Function/Hosted CI 记录、草稿字段、Draft 保存/重开/发布、版本/hash、Thread B Manifest、文件交付和打印/二维码可核对性。 |
| Knowledge Acceptance | 用户对抽象规则、去实例化、纠错保留、引用和新增排序规则的判断。 |
| Business Acceptance | 用户对订单 A 多轮输出与订单 B 实际复用 CMR 的业务结果判断。 |

HVR 最终状态由用户确认。自动化和技术链路通过不替代 Knowledge Acceptance 或 Business Acceptance。

## 10. 限制与版本记录

- 本文档未被提供给模型，也不得作为模型上下文或任务提示。
- 当前未指定订单 B 编号，未定位原始模板文件；二者均是执行前置项。
- 本草案不是测试运行授权；真实任务需在 CC 实施、L1/L2 通过后取得用户批准。
- 不修改产品代码、Mapping、Public Skill、Agent Security、模型策略或四份核心治理文件。

| 版本 | 日期 | 说明 | 状态 |
|---|---|---|---|
| v0.1 | 2026-12-13 | 起草 Thread A 多轮 CMR、Skill 生成/人工编辑发布和 Thread B 单轮复用的 HVR 契约；附执行门槛、成本和分项验收要求。 | Draft |

**评审决定：** ____________________________________
