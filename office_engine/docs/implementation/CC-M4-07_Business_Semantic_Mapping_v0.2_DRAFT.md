# CC-M4-07 — Business Semantic Mapping v0.2

**状态：** Draft — 待负责人冻结
**阶段：** M4 业务语义提示资产与任务交接
**依据：** Office Engine Design Constitution v1.1；冻结 M4 TDD v0.4；冻结 M4 Implementation Plan v0.3；CC-M4-06 实施记录；HVR-06 Thread 5286 失败证据
**本轮授权：** 仅修订契约 Draft，不修改产品代码、不执行 TV/HVR、不调用 Provider、不提交 Git。

| 版本 | 状态 | 变更 |
|---|---|---|
| v0.1 | 历史 Draft | 初稿，包含详细字段目录及较多重复验收项。 |
| v0.2 | Draft | 收窄 Mapping 到业务对象/别名、模型角色与关系、粒度及必要特殊语义；普通字段交由 Retriever `describe`；取消每次强制重核；精简 Provider/Oracle 验收并保留 HVR-06。 |

## 1. 目标

建立可维护、Agent 可直接执行的业务语义 Mapping 提示词，提供本项目已知的业务对象及别名、主模型、关联模型、模型业务角色、模型间关系字段、数据粒度，以及必要且有源码依据的特殊业务语义和计算口径。

首期 Mapping 资产仍严格限定为五份 Markdown 可执行提示词：Inbound Order、Outbound Order、Stock、Project、Contact。它们是可版本维护的业务配置提示资产，不是示例，也不是 HVR 专用答案。

Mapping 提供已知业务结构，帮助 Agent 减少重复发现；Agent 保留当前任务理解、数据需求判断、查询范围、输出粒度、数据规划、计算交接及澄清职责。普通字段标签、类型、Selection、Help、Related/Computed 等元数据继续由现有 Retriever `describe` 按需返回；Mapping 不重复建设 Odoo 数据字典。

## 2. 证据基线与问题归属

### 2.1 已有能力

- M4 TDD v0.4 附录 D 已定义 Agent 负责业务任务、字段来源、输出粒度及计算依赖规划；Retriever 提供 Registry 与有权限的只读查询；Collector 按已声明计划收集；Hosted Code Interpreter 负责计算和 Excel 生产。
- CC-M4-06 已在 `describe` 中增加可用的 `help`、`computed`、`stored`、`related_path` 和 `declared_dependencies` 元数据，并补充 Agent 的数据依赖规划指引。CC-M4-06 的真实 Provider 集成结果为 **2 PASS / 1 FAIL**，不代表重复稳定性已通过；详细状态见 `ATR-CC-M4-06.md` 与 `FR-CC-M4-06.md`。
- HVR-06 Thread 5286 的 `describe` 已返回入库父产品行的 `inbound_order_product_pallet_ids` One2many 关系。Agent 最终只把 `root → inbound_order_product_ids → product_id` 纳入 Office 收集计划，未继续选择该子级产品关系；Oracle 显示 354 条父行的 `product_id` 均为空，而下级产品记录持有产品关联。Candidate 1735 的入库产品编码、名称及月度产品汇总因此不正确，HVR-06 为 FAIL。证据见 `docs/verification/evidence/HVR06_DomainFix_20261203/Retriever_Domain_兼容性与HVR06验收报告_20261203.md`、`thread_5286_messages.json`、`oracle_source.json` 和 `candidate_comparison.json`。

### 2.2 本 CC 要验证的改进假设

有来源依据、面向业务语言的可执行提示词，能否帮助 Agent 更稳定地识别正确模型、字段、关系深度和数据粒度，减少重复 Retriever 探索，并正确将所有输出依赖交给 Collector。

HVR-06 失败的直接事实是 Agent 没有利用已返回的关系元数据。该失败并不能证明 Mapping 一定能解决问题；Mapping 效果必须以 Provider 实际调用、数据计划和独立 Oracle 结果验证，不能以增加提示文字或工具调用成功作为结论。

**主要源码与证据定位：** `TDD_office_engine_m4_v0.4.md` §1、§2、§5、§14 和附录 D；`IMPLEMENTATION_PLAN_office_engine_m4_v0.3.md` §CC-M4-06；`CC-M4-06_Agent业务数据语义理解与数据依赖规划_v0.2.md`；`IHR-CC-M4-06.md`；`ATR-CC-M4-06.md`；`FR-CC-M4-06.md`；`addons/worlddepot/models/inbound_order.py:10-105,592-675,737-814`；`addons/worlddepot/models/outbound_order.py:19-151,1557-1617`；`addons/worlddepot/models/outbound_order_pack_info.py:5-90,171-188`；`addons/worlddepot/models/my_stock.py:28-94`；`addons/wd_project_profile/models/project_project.py:7-25`；`addons/worlddepot/models/my_partner.py:4-12`；`addons/worlddepot/models/outbound_order_delivery_address.py:116-190`；Odoo 标准 Stock/Contact/Product 源码见第 5 节模型名及 HVR-06 证据目录。

## 3. 范围和设计边界

### 3.1 本 CC 包含

1. 编制五份 Markdown 可执行提示词，覆盖第 5 节定义的领域对象、别名、主模型与关联模型、模型角色、关系字段、数据粒度及必要的特殊业务口径。
2. 复用现有 Agent 上下文装配机制，按当前任务加载相关提示词；确有必要时，只在现有调用处增加最小、通用的资产读取和选择逻辑，不另建服务。
3. 以少量自动化、定向回归和真实 Provider 组件集成验证提示词内容、按任务加载、动态探索回退及数据准备交接。
4. 在原 CC-M4-05 HVR-06 任务和 Oracle 标准不变的前提下，完成一次完整真实 UI HVR-06；将执行证据关联到 CC-M4-05，不覆盖历史失败结果。
5. 记录 Mapping 引入前后的业务任务达成情况、工具调用次数、Token 消耗和耗时；报告实际差异，不设置性能硬门槛。

### 3.2 本 CC 不包含

- 不新增 ORM Mapping 模型、配置界面、公开 Tool、独立服务、关系图/本地业务规划器、业务规则或计算引擎、业务结果验证器、业务门禁或自动重试。
- 不新增普通业务字段映射，不复制 Retriever `describe` 已能提供的字段字典。Mapping 中仅保留识别模型关系所需的关系字段名，以及解释特殊业务粒度/计算确有必要的字段或口径。
- 不要求 Agent 每次查询前重新核对所有 Mapping 模型、路径和字段。明确且适用的 Mapping 可直接作为已知业务知识使用；出现本节列明的必要探索条件时再调用现有 Retriever。
- 不把五份提示词全部注入每次 Provider 请求；不匹配时不加载领域内容，复合任务只加载相关提示词。
- 不让 Mapping 覆盖用户当前明确指令、澄清或已确认口径；不得从 Mapping 添加任务未提出的业务范围条件。
- 不恢复 Excel 表头/列/坐标 Mapping 执行机制，不修改 M2 Candidate/Accept/Reject/Current/Finalize 生命周期及现有用户确认机制。
- 不改变 M5 Skill 生成与调用、M6 用户意图管理既定目标；只复用已实现的当前任务上下文和 `effective_task`。

### 3.3 设计宪法检查

| 原则 | 本 CC 约束 |
|---|---|
| P01 / P02 / P03 | 以完成用户当前任务为目标；用户当前明确指令和确认口径优先于 Mapping；业务歧义由用户决定。 |
| P04 / P05 | Mapping 是知识提示，不得新增业务过滤或硬性阻断；仅保留既有权限、安全及客观技术约束。 |
| P06 | Mapping 加载、模型探索和工具调用属于内部过程；面向业务用户仅呈现必要进度、澄清、结果和无法完成说明。 |
| P07 | Registry 查询、完整分页与数据组装继续由现有 Retriever/Collector 执行；Hosted CI 继续负责业务计算及 Excel 生产。 |
| P08 / P09 | 不重复路线 TV；以真实 Provider 和 HVR-06 结果检查 Mapping 是否实质改善任务完成，不以提示词长度或实现复杂度作为成功指标。 |

## 4. 最小技术设计

### 4.1 Mapping 资产格式与维护

- 每个领域一份独立、中文可读、可执行的 Markdown 提示词；模型名、关系字段名和 Odoo 技术术语保留英文。
- 提示词可有简短 front matter，限定为 `id`、版本、业务对象别名/适用表达及源码引用，用于维护和按任务加载；不另建 JSON/YAML 字段字典、ORM 模型或管理界面。
- 五份提示词是首期唯一的 Mapping 内容交付；适用关系和特殊语义写在提示词正文，不构造第二套 Odoo 普通字段目录。
- 版本化提示词由项目源代码维护。本文档不设在线编辑、审批或其他治理流程。

### 4.2 Agent 使用与动态探索边界

1. 适用 Mapping 已明确给出业务对象、模型及关系路径时，Agent 可以直接使用，不要求先对 Mapping 中每一个节点逐项再调用 `describe`。
2. Agent 仍根据用户的完整 `effective_task` 决定所需数据、查询条件、关联深度和输出粒度；Mapping 不代替该判断，也不提供默认业务过滤条件。
3. 普通字段名、标签、类型、Selection、Help 和字段来源属性由 Retriever `describe` 按任务需要读取。查询所需字段尚不清楚、Mapping 没覆盖必要关系、调用报错、实际结果与 Mapping 不一致时，Agent 再进行必要的 `describe`/只读查询探索。
4. 当前 Registry 实际结构与 Mapping 冲突时，以实际 Registry 和现有工具执行结果为准，继续动态探索；不要因静态提示词失配而阻断任务。
5. Agent 通过现有 Office `sources[]` / `collections` 提交完整数据需求；Retriever 负责发现和必要的有界核实，Collector 负责完整分页和关系收集，Hosted CI 负责业务计算及 Excel 生产。
6. 模型推断没有源码、字段元数据或用户确认支持的单位/公式时，不将推断写作已知业务事实；只有当不确定口径会改变结果时，按现有行为用业务语言澄清。

选择器仅负责从当前任务上下文匹配提示词内的业务对象别名并注入对应提示；不规划查询、不挑字段、不计算业务结果。选择器无匹配或加载失败时，沿现有 Discovery 路径继续，不设阻断条件。

## 5. 首期五份业务提示词的内容验收范围

Mapping 内容只记录业务对象、别名、主模型与关联模型、模型角色、关系字段、输出数据粒度，以及有源码依据且对任务理解必要的特殊语义/计算口径。不要将常见的 `name`、`date`、`state`、`quantity`、地址等普通字段逐项做成业务字段映射表；任务需要这些字段时，由现有 Retriever `describe` 返回元数据。关系字段名可列出，因为它表达模型之间的连接。

下表限定五份提示词必须覆盖的源模型与关系骨架。实现时继续按源码及 Registry 核实模型存在和关系声明，不要求每次 Agent 调用时重查全部图谱。

| Mapping 提示词 | 业务对象、主/关联模型及关系字段 | 模型角色、粒度及必须解释的特殊语义 |
|---|---|---|
| `SEM-MAP-INBOUND-01` | 根 `world.depot.inbound.order`；`inbound_order_product_ids` → `world.depot.inbound.order.product`；父行 `inbound_order_product_pallet_ids` → `world.depot.inbound.order.products.pallet`；`product_serial_number_ids` → `world.depot.inbound.order.product.serial.number`；根 `stock_picking_id` → `stock.picking` → `stock.move` → `stock.move.line` → 产品、批次、库位、包装；关联 `product.product`、`product.template`、`uom.uom`。 | 订单、父产品/托盘行、托盘子产品、序列号行和库存移动是不同粒度。父行 `product_id` 可能为空，产品可能在 `inbound_order_product_pallet_ids` 子行；不得据空父字段判定订单无产品。源码明确父行 `quantity` 是子产品数量×父行 pallets 的汇总；未提供业务 UoM 时不擅自定义单位。计划到货与实际入库是不同事件口径。 |
| `SEM-MAP-OUTBOUND-01` | 根 `world.depot.outbound.order`；`outbound_order_product_ids` → `world.depot.outbound.order.product`；`outbound_order_pack_ids` → `world.depot.outbound.order.pack.info` → `pack_product_ids` → `world.depot.outbound.order.pack.product` → 产品/批次；`outbound_order_product_serial_numbers` → 序列号模型；`picking_PICK` / `picking_Out` → `stock.picking` → moves/move lines → 批次、库位、包装。 | 订单、订单产品行、包装产品、序列号行和实际移动是不同粒度；同一产品存在于订单行与包装层时不能自动重复累计。订单/计划/实际出库日期含义不同。产品数量、托盘数量及重量为不同指标。包装行 `lot_id` 源码声明 comodel `stock.production.lot`，应保留该源码事实；如需使用该关系，以当前 Registry 为准，不假设它与别名的关系。 |
| `SEM-MAP-STOCK-01` | `stock.quant`、`stock.move`、`stock.move.line`、`stock.picking`、`stock.location`、`stock.warehouse`、`stock.lot`、`stock.quant.package`、产品与 UoM；项目扩展 `my_stock.py`。关系主干：quant→产品/库位/批次/包装/货主；move→picking/产品/move lines/源与目的库位；move line→picking/move/产品/批次/源与目的库位/源与目标包装；location→父子库位/warehouse；warehouse→位置与 picking types。 | `stock.quant` 表达当前位置的库存量；moves/move lines 表达调拨/库存移动，不能互相替代。quant 数量使用产品默认 UoM，move line 存在操作 UoM 与产品 UoM 换算。Odoo package 是包装容器，不等同于自定义订单托盘产品行。自定义 Stock 扩展含批次附加字段、库位扩展类型/保税标记及 Integer 回引；Integer 回引不是 ORM 关系，不应当作关系边。 |
| `SEM-MAP-PROJECT-01` | 主模型 `project.project`；关联 `category` → `product.category`、`owner` → `res.partner`、`warehouse` → `stock.warehouse`、入/出库 picking type；Inbound/Outbound Order 根模型通过 `project` 关联 Project。 | Project、analytic account、产品类别、仓库是不同对象。项目配置（如托盘结构、包装生成和库存报告日期模式）是项目语义/业务口径线索，不自动成为用户的查询条件。订单与项目的关联不等于由名称相似推断关联。 |
| `SEM-MAP-CONTACT-01` | 主模型 `res.partner`；`parent_id` / `child_ids` 表达公司与联系人/地址层级；`category_id` 连接 `res.partner.category`；地址关联国家/州；项目 `owner`、出库 `unload_company` / `delivery_company` / `delivery_partner_id` 连接 Contact。 | 公司、个人、联系人子项、发票/送货地址及业务角色不是可按同名自动合并的同一粒度。出库地址可能取自 `delivery_partner_id` 后复制为订单快照，Contact 与快照是不同来源。项目特定 Partner 角色标识仅为此部署可用线索，不是所有 Odoo Contact 都具备的必填字段或默认筛选条件。 |

### 5.1 源码已确认且有必要保留的特殊口径

- Inbound 父产品行的 `quantity` 源码按子托盘产品 `quantity × parent.pallets` 汇总；Mapping 说明其父子粒度与空父 `product_id` 的边界，不重复列出普通字段字典。
- Outbound 产品行 `weight_subtotal` 源码按产品重量×数量计算；出库数量与托盘数分开。
- Stock 的 current quant 与 movement 分属现存量和期间流量；相关 UoM 来源按 Registry/标准模型区分。
- 项目配置、联系人角色、产品批次/包装/库位的语义仅在源码或 Registry 能确认时记入提示词；其他公司规则、公式和单位不猜测。

所有普通字段含义、Selection 具体值、Help、stored/computed/related 等详情仍从 Retriever `describe` 按需获得。

## 6. 提示词选择与回退契约

1. 选择器根据当前任务上下文与五份提示词自身声明的业务对象/别名，加载命中的提示词；一项任务可加载多个相关领域，但不加载无关提示词或五份全集。
2. 用户局部修改约束时，复用 CC-M4-02 已建立的当前任务上下文和指令优先级；Mapping 不新增/重置业务条件。
3. Agent 可直接使用 Mapping 给出的已知主模型及关系路径。只有需要具体普通字段、Mapping 未覆盖当前任务所需信息、查询出错或实际 Registry/查询回执显示不一致时，才按需使用 Retriever `describe`/`search`。
4. Mapping 没匹配、缺失、不可读或内容过时均不阻断任务，Agent 继续原有动态 Discovery；不要求先补 Mapping 才能使用 Retriever。
5. 审计只需记录实际注入的 Mapping 标识/版本与 Provider 请求关联；不采集隐藏推理过程、不将提示词全文展示给业务用户。

## 7. 验收矩阵

### 7.1 精简验收矩阵

| 验收项 | 判定要求 | 主要证据 |
|---|---|---|
| Mapping 内容 | 五份提示词覆盖五域对象/别名、模型角色、关联模型与关系字段、粒度及特殊口径；无普通字段字典重复；每项特殊事实能追溯源码/Registry。 | 五份提示资产、来源对照表、静态内容回顾。 |
| 按任务加载 | 单域只加载相关提示词；复合任务加载必要的多个 Mapping；无关任务不加载五域全集。 | 轻量选择器自动测试及 Provider 请求中的 Mapping 标识。 |
| 动态探索回退 | 普通字段由 `describe` 按需取得；无 Mapping、Mapping 不完整、查询报错或发现不一致时 Agent 可继续探索。 | 少量自动化覆盖及必要的真实 Provider 组件调用/Tool 轨迹。 |
| 兼容回归 | M2/M3/M4 的有效任务上下文、Retriever/Collector、现有权限与文件生命周期无新增回归。 | 受影响的定向自动化和组件回归。 |
| 真实 Provider 集成 | 选择代表性多领域任务检查提示词实际送达、计划执行、数据进入 Collector/Handoff；不要求每个模型/关系重复多轮 Provider 测试。 | Provider/Tool 请求、Mapping 选择记录、handoff 与 Oracle 核验。 |
| 前后效果记录 | 对照可比任务记录任务是否达成、工具调用数、Agent/Hosted CI Token 和耗时；失败逐项保留。 | 有效配对运行。无法严格配对或旧数据缺失标记 `UNKNOWN`；不设最低节省比例或性能硬门槛。 |
| 原始 HVR-06 | 依 §7.2 使用真实 UI 完成原始业务任务并通过独立 Oracle 与 Candidate 生命周期验收。 | 完整 UI 轨迹、下载文件、Oracle、版本和 SHA 证据。 |

不开展大量重复性验证，不将同一正确关系在多个结构相同场景中反复跑 Provider；自动化覆盖别名选择和非阻断回退，真实 Provider 测试集中于能代表实际 Mapping 交接的最少场景。

### 7.2 原始 HVR-06 完整 UI 验收

HVR-06 是本 CC 最终业务结果验收，需在真实 Odoo UI、真实 Provider（按现有验收配置）、真实 Odoo 工具链完成。使用原始用户任务与负责人确认的独立 Oracle。测试人员不得在对话中向 Agent 提供模型/字段/关系路径、查询 Domain、目标汇总值或 Hosted CI 计算答案；按当前任务选中的 Mapping 提示词是本 CC 正式验证输入，允许包含业务对象、模型角色及关联字段信息。普通字段仍由 Agent 按需通过 Retriever `describe` 获取。隐藏 Oracle 与其结果不得发送给 Provider 或 Hosted CI。

用户任务保持原始口径：统计 HOYMILES 主项目 2026 年 6 月至 9 月仓储业务，按照订单日期处理已确认入库/出库订单，不包含服务类订单及测试项目；生成“月度汇总”“入库订单明细”“出库订单明细”三张工作表；按月份和产品列入库量、出库量、结余量并按月份/产品编码排序；另列各月入/出库订单数；所有数量是产品数量，不是托盘数量。

验收确认：

- Agent 使用当前业务 Mapping（若任务选择器命中）完成已知模型与关联路径的规划；只在需要普通字段元数据、遇到错误或发现结构不一致时调用现有 Retriever 探索。测试人员不提供技术答案。
- 两根订单数据、产品层关系、单位、订单数及月度汇总符合原始用户范围；产品明细不得因一对多关系错误展开或重复计数。
- Hosted CI 执行业务计算并生成 Excel；以独立 Oracle 逐项核对业务结果和文件内容。
- 按冻结 M2 生命周期完成 Candidate、必要的用户确认、Accept、Finalize、Current 和实际下载/文件核验。若数据/工作簿业务结果不正确，HVR 为 FAIL；不以提示词已加载或 CI 调用成功代替业务验收。
- 发现缺陷只按证据定位及 CC 授权范围处理；任何需扩大的架构或业务口径决定提交负责人，不在本 Draft 授权实施。
- 结果与证据仍关联至 CC-M4-05 的 HVR-06；CC-M4-07 不改写历史 Thread、原候选或既有失败状态。

## 8. 兼容性和安全

- 业务记录查询继续遵守当前用户 ORM ACL、Record Rules 和现有字段访问限制。静态提示词只提供结构知识，不授予任何业务数据访问权。
- 按需 `describe` 仍由现有 Retriever 执行；本 CC 不建立复制 Registry 的字段元数据存储，也不强制每次访问都核验 Mapping。
- Mapping 缺失、加载失败或结构不匹配时不增加运行时硬错误/拒绝；Agent 可继续原有动态发现。原有安全、文件完整性和版本/确认机制不变。
- 沿用 `effective_task`、sources/collections、Collector、nested JSON、Hosted CI 和 Route B；不另建数据、计算或文件处理路径。
- 不修改 M2 Candidate、Accept/Reject、Current、Finalize、SHA 和用户确认边界；Mapping 不能代替用户授权或自动确认。

## 9. 交付物

实施后交付：

1. 五份源控维护的可执行 Markdown 提示词及精简的源码/Registry 依据清单。
2. 如现有上下文装配不能满足选择要求，交付该调用点内最小通用选择/注入改动和自动化测试；不得新增独立服务。
3. 轻量自动化、定向回归、必要的 Provider 组件集成和独立 Oracle 结果。
4. Mapping 前后任务达成、调用次数、Token 和耗时对比；证据无法配对时明确标 `UNKNOWN`。
5. 原始 HVR-06 的完整 Odoo UI 记录、Candidate/Accept/Finalize、实际下载文件 Oracle 与 SHA 证据；更新 CC-M4-05 对应 HVR 记录，不覆盖历史失败。
6. IHR、ATR、Final Report 和关闭评审申请。不自行宣布关闭。

## 10. 文档同步建议

本 Draft 不直接修改冻结 TDD、Plan 或其他历史文档。冻结本 CC 前建议分别形成版本化更新稿：

### 10.1 M4 TDD

建议基于冻结 TDD v0.4 起草下一个版本或增量附录，限于：

- 定义五份 Markdown 提示词是首期 Mapping 资产，内容范围仅为业务对象/别名、主/关联模型、模型角色、关系字段、粒度和必要特殊口径。
- 将 v0.4 中排除业务对象映射/别名知识的表述修订为：本期仅允许五份提示词资产，不建设独立 Mapping 数据库、普通字段字典或知识库。
- 明确普通字段仍由 Retriever `describe` 按需提供，Agent 可直接使用明确 Mapping；只有信息不足、需要普通字段元数据、查询报错或发现不一致时才动态探索。
- 明确按任务加载、用户当前指令优先、无/不完整 Mapping 动态回退；不建模型/配置 UI/公开 Tool/服务，不加业务验证门禁。
- 新增简洁的资产内容、选择/回退、必要 Provider 集成与 HVR-06 追溯验收；不把 M4-06 2/3 历史结果改为全通过。

### 10.2 M4 Implementation Plan

建议在 Plan v0.3 后起草 v0.4，仅新增 CC-M4-07 阶段及其依赖/交付：五提示词、最小上下文加载（如需要）、定向回归、必要 Provider 组件集成及原始 HVR-06 完整 UI 验收。安排在 CC-M4-06 当前评审结果之后、原 HVR-06 恢复/最终关闭之前；HVR 记录仍关联 CC-M4-05 并沿用其冻结验收标准。M5/M6 规划不变。

## 11. 风险、限制与待决事项

| 项目 | 状态 / 处理 |
|---|---|
| Mapping 对 HVR-06 关系遗漏的改善效果 | 未知，必须由实际计划、数据收集和 Oracle 判断；提示词加载本身不算通过。 |
| 别名相似或多领域任务的提示词选择 | 以最小选择测试和实际 Provider 证据检查；歧义影响业务含义时按既有行为澄清。 |
| 普通字段口径及 Selection | 不复制进 Mapping；由 Retriever `describe` 按需返回。 |
| Odoo 源码与运行时 Registry 差异 | Agent 直接使用 Mapping 已知结构；确实发现不匹配时按需动态探索，不设强制全量预检和阻断。 |
| 单位/公式没有源码依据 | 不写成已知口径；若会改变用户结果，沿用现有业务澄清方式。 |
| 前后 Token/耗时是否可严格配对 | 基线可比性不足时标 `UNKNOWN`；只记录实际数据，不设置性能门槛。 |
| “可配置”的范围 | 本期是源控维护五份提示词，不提供管理员界面/数据库配置；若以后需非开发者在线维护，另行评审，不扩展本 CC。 |
| CC-M4-06 与 HVR-06 历史 | 继续保留原 Provider 2 PASS / 1 FAIL 和 HVR-06 失败记录；本 CC 不改写历史状态。 |

## 12. 冻结前检查项

- [ ] 五份 Mapping 提示词限定为领域对象/别名、模型角色/关系、粒度及必要特殊口径，不包含重复的普通字段字典。
- [ ] 确认普通字段元数据继续按需由 Retriever `describe` 提供，Agent 使用已知关系不需强制每次重核。
- [ ] 按任务只加载相关提示词；无匹配/缺失/不一致时保留现有 Discovery 回退且不阻断。
- [ ] 自动化/Provider 验收数量已收敛，覆盖必要内容与路径而无重复场景。
- [ ] HVR-06 原业务要求、Oracle、用户确认及 CC-M4-05 历史记录完整保留。
- [ ] TDD/Plan 更新建议保持上述职责边界，不改变 M5/M6 既定目标。
- [ ] 本文件保持 Draft；冻结前不实施、不执行 Provider 或 HVR。

## 13. 本次评审请求

请负责人评审本 v0.2 Draft 并决定是否冻结：

1. 是否批准首期只以五份可执行提示词作为 Mapping 资产，按任务复用现有上下文装配选择并注入。
2. 是否接受 Mapping 限于业务对象/别名、模型角色与关系、粒度及必要特殊口径；普通字段继续由 Retriever `describe` 提供。
3. 是否批准第 10 节所述的 TDD 与 Implementation Plan 更新方向，并在本 CC 实施验收中执行原始 HVR-06 完整 UI 验收。

本轮仅修订契约。负责人冻结前，CC-M4-07 保持 Draft，不授权实施或执行验收。
