# CC-M4-07 — Business Semantic Mapping v0.1

**状态：** Draft — 待负责人评审及冻结
**阶段：** M4 业务语义提示资产与任务交接
**依据：** Office Engine Design Constitution v1.1；冻结 M4 TDD v0.4；冻结 M4 Implementation Plan v0.3；CC-M4-06 实施记录；HVR-06 Thread 5286 失败证据
**本轮授权：** 仅起草 CC 与文档更新建议。不修改产品代码、不执行 TV/HVR、不调用 Provider、不提交 Git。

## 1. 目标

建立一组通用、可维护、可由 Agent 直接执行的业务语义 Mapping 提示词，为 Agent 提供本项目已知的业务对象、术语、模型、字段、关系、数据粒度、单位和已由源码明确的计算语义，减少重复探索并提高数据准备效率。

本 CC 的首期 Mapping 交付物**限定为五份可执行提示词**：Inbound Order、Outbound Order、Stock、Project、Contact。它们是版本化的业务知识提示资产，不是样例，也不是针对 HVR-06 的任务答案。

提示词适用时，Agent 仍自行理解当前用户目标、判断需要哪些数据、选择查询范围和输出粒度、形成 Collector 计划并决定是否澄清。没有匹配 Mapping、Mapping 内容不完整或与当前 Registry 不符时，Agent 继续使用现有 `discover / describe / search` 动态探索。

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

1. 编制五份独立可执行提示词，覆盖第 5 节列出的业务对象、来源模型、关系、粒度、字段语义及有源码依据的单位/计算口径。
2. 在现有 Agent 上下文构建路径中按当前任务选择并注入相关提示词；仅当现有调用路径无法支持有针对性的加载时，实施最小通用的提示资产读取/选择/注入代码。选择器只负责按提示词自身声明的适用业务表达检索提示资产，不决定查询模型、字段、业务规则或输出方案。
3. 使用自动化、真实 Provider 组件集成与独立 Oracle 验证五份提示词的覆盖、选择、动态探索回退、数据准备及 Hosted CI 输出。
4. 按本 CC 末尾定义的业务口径执行原始 HVR-06 完整真实 UI 验收，并与现有 CC-M4-05 的 HVR-06 记录关联；不改写原任务、Oracle 或用户确认契约。
5. 记录匹配 Mapping 前后的工具调用数、Provider Token、Hosted CI Token、耗时及业务结果。

### 3.2 本 CC 不包含

- 不新增 Mapping ORM 模型、公开 Tool、独立服务、关系图/关系规划器、本地业务规则引擎、计算引擎、业务结果验证器或自动重试机制。
- 不新增用户侧 Mapping 编辑器或审批工作流；本期通过版本化提示词维护 Mapping 内容。提示词别名/适用表达是选择元数据，不形成另一套业务映射表。
- 不恢复 Excel 表头/列/坐标 Mapping 执行机制；不得将本 CC 与 M2 的 `office.mapping.session` 混为一谈。
- 不把五份提示词全量塞入每次 Provider 请求。没有相关业务匹配时不注入五域知识；复合任务只加入相关提示词。
- 不让 Mapping 覆盖当前用户明确指令、澄清或已确认的业务口径；不从 Mapping 推导当前任务没有提出的项目、日期、状态、客户、订单类型或记录范围。
- 不把 Odoo 字段名/关系路径当成业务事实的替代；不根据单个字段名臆造业务计算公式、计量单位或数据含义。
- 不修改或弱化 ACL、Record Rules、当前用户字段访问、文件安全、数据传递完整性、M2 Candidate/Accept/Reject/Current/Finalize 生命周期及已有用户确认机制。
- 不改变 M5 Skill 生成与调用、M6 跨任务上下文管理目标；本 CC 只复用已实现的当前任务上下文与 `effective_task`。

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

- 每个领域交付一份独立、中文可读、面向 Agent 直接执行的 Markdown 提示词。技术模型名、字段名、Selection 值及路径保留英文。
- 提示词可带有简短机器可读 front matter（`id`、版本、适用业务术语/别名、来源文件清单），只供通用选择器确定是否加载。业务语义知识、模型字段目录和关系说明均写在同一份提示词内，不另建 JSON/YAML Mapping Schema、数据库或映射表。
- 提示资产纳入代码版本控制；每项技术映射注明对应源码路径/字段定义及核对日期。更新源码后可通过评审更新提示词。运行时不因提示词版本或元数据差异拒绝用户任务。
- 允许本 CC 在现有 `_prepare_chat_kwargs` / `prepend_messages` 上下文装配处添加最小通用加载逻辑。它只读取提示词元数据并按当前任务中的显式业务术语选择一份或多份提示词，不编码具体模型、字段、别名、关系或计算规则。业务词汇只存在于相应提示资产中。
- 选择器以当前 Agent 已有的任务上下文为输入，复用 CC-M4-02 的 Thread 上下文保留及用户意图优先级；不得另造摘要、任务模型或完整 Thread 上下文系统。
- 若无匹配提示词、提示词无法读取或资产未配置，正常走现有动态 Discovery，不阻断任务、不自动改写业务范围。若一个任务匹配多个领域，合并注入相关提示词；若业务含义歧义会改变结果，Agent 仍按现有行为向用户澄清。

### 4.2 可执行提示词共同契约

五份提示词均需直接约束 Agent 执行以下行为：

1. 先从完整 `effective_task` 识别用户表达的对象、范围、输出字段、输出行粒度、分组维度、指标、日期事件、单位及计算要求；不补入用户未提出的过滤条件。
2. 将提示中的模型和字段视为有来源的候选知识。执行前用现有 `describe` 核对实时 `_name`、字段、标签、类型、Selection 和关系；`describe` 不匹配、字段缺失或别名无法确定时，继续动态发现，不猜测、不停止任务。
3. 区分模型主记录、业务明细、库存快照、实际库存移动、包装层和联系人地址层；显式保持用户要求的输出粒度，不把一对多关系无意展开成多行，也不把不同计量口径相加。
4. 若字段值为空、字段为 Related/Computed、粒度不符或描述指出它仅为引用/汇总，依据实际关系元数据和只读查询证据继续探索与任务相关的下一层关系；不得无目的遍历关系图。
5. 将需要的根、关联路径、字段和筛选条件完整放入现有 Office `sources[]` / `collections` 计划。Retriever 用于发现和必要的有界核实；完整分页、关系收集由 Collector 执行；大批记录和 ID 不由 Agent 手工搬运。
6. 对代码、Ref、条码、序列号、批次号、订单编号等标识符与名称描述字段采用不同匹配语义；对日期要区分订单日、计划日、到货/入库日、拣货日和实际库存移动日。具体检索仍听从用户表达，不硬编码默认范围。
7. 只有源代码、`describe`、字段帮助及授权的实际数据能够证明的单位、换算或公式，才可作为已知口径；否则标记未知并用业务语言询问用户。`declared_dependencies` 仅是线索，不等于完整业务规则。
8. 根据 `effective_task` 和收集数据，让 Hosted Code Interpreter 执行业务计算、汇总、分析和 Excel 生产；不在本地生成报表、不做本地业务计算。

提示词提供已知知识，不替 Agent 决定用户任务；Agent 选择何种路径、是否需要更多数据及最终呈现方式仍属 Agent 责任。任何下游文件或结果回执均不得覆盖用户当前明确指令。

## 5. 首期五份业务提示词的内容验收范围

以下为根据当前源码盘点出的**最低覆盖面**。最终提示词必须逐个核对字段定义与关系，不得把清单当作查询模板，也不得假设所有部署/记录都具有全部关系。字段及路径必须在实现时与实时 Registry 对照。

| 提示词 ID | 业务对象及源模型范围 | 必须覆盖的业务字段与关系 | 粒度、计量和口径边界 |
|---|---|---|---|
| `SEM-MAP-INBOUND-01` | `world.depot.inbound.order`、`world.depot.inbound.order.product`、`world.depot.inbound.order.products.pallet`、`world.depot.inbound.order.product.serial.number`、`stock.picking`、`stock.move`、`stock.move.line`、`stock.lot`、`stock.quant.package`、`product.product`、`product.template`、`uom.uom`。 | 根订单至少覆盖 `billno`、`reference`、`date`、`a_date`、`i_date`、`i_datetime`、`type`、`state`、`status`、`project`、`owner`、`warehouse`、`pick_type`、`pallets`、`weight_total`、`stock_picking_id` 和 `inbound_order_product_ids`。父行覆盖 `inbound_order_id`、`product_id`、`pallets`、`pallet_no`、`pallet_type`、`quantity`、`weight_total`、`product_description`、`product_serial_number_ids`、`inbound_order_product_pallet_ids`；子行覆盖 `product_id`、`quantity`、`weight`、`weight_subtotal`、`adr`、`un_number`、`is_serial_tracked`；产品路径至少说明名称、`default_code`、`barcode`、`uom_id` 及有来源的自定义产品编码。 | 根订单→`inbound_order_product_ids`→父产品/托盘行→`inbound_order_product_pallet_ids`→子级产品；父行 `product_id` 可以为空，不能因此认定订单没有产品。并列说明 serial 关系及根 `stock_picking_id`→`stock.picking`→move/move line→批次、库位、包装路径。区分 `date` 订单日、`a_date` 计划到货日、`i_date` 实际入库日及 `i_datetime`；`state` 与 `status` 是不同 Selection。源码 `_compute_quantity` 明确父行数量为子托盘产品 `quantity × pallets` 的求和；托盘数、子产品数和订单数量不可混用。没有行级 UoM 来源时不擅自称为件数。 |
| `SEM-MAP-OUTBOUND-01` | `world.depot.outbound.order`、`world.depot.outbound.order.product`、`world.depot.outbound.order.pack.info`、`world.depot.outbound.order.pack.product`、`world.depot.outbound.order.product.serial.number`、`stock.picking`、`stock.move`、`stock.move.line`、`stock.lot`、`stock.quant.package`、产品及 UoM 模型。 | 根订单覆盖 `billno`、`reference`、`date`、`p_date`、`o_date`、`actual_outbound_datetime`、`type`、`state`、`status`、`project`、`owner`、`warehouse`、`pick_type`、`unload_company`、`delivery_company`、`delivery_partner_id`、`delivery_street/city/zip/country/phone/email`、`pallets`、`picking_PICK`、`picking_Out` 和 `outbound_order_product_ids`。产品行覆盖 `product_id`、`quantity`、`pallets`、`pallet_no`、`pallet_type`、`default_code`、`barcode`、`weight`、`weight_subtotal`、`locations` 及序列号关系。包装层覆盖包号/类型/count/尺寸/重量/volume/total_quantity 与 `pack_product_ids` 下的 `product_id`、`quantity`、`lot_id`、`uom_id`、`total_weight`。`outbound_order_pack.product.lot_id` 的源码 comodel 声明为 `stock.production.lot`；提示词须记录该声明并用 Registry 核实，不得假设别名或静态替换。 | 根→`outbound_order_product_ids`→产品；包装路径 `outbound_order_pack_ids`→`pack_product_ids`→产品/批次；履约路径 `picking_PICK` / `picking_Out`→`stock.picking`→move/move line。订单行、箱/托包装产品、批次、库存移动不是同一粒度，同一产品在多层出现时不得重复累加。区分订单日期 `date`、计划日 `p_date`、出库日 `o_date`、拣货/出库单据日期及实际日期。`quantity`、`pallets`、重量和包装数量含义各异；订单行重量小计源码为产品单位重量×数量。 |
| `SEM-MAP-STOCK-01` | 原生 `stock.quant`、`stock.move`、`stock.move.line`、`stock.picking`、`stock.location`、`stock.warehouse`、`stock.lot`、`stock.quant.package`、`stock.package.type`、`product.product`、`product.template`、`uom.uom`；项目扩展 `addons/worlddepot/models/my_stock.py`。 | `stock.quant` 覆盖 `product_id`、`product_uom_id`、`location_id`、`warehouse_id`、`lot_id`、`package_id`、`owner_id`、`quantity`、`reserved_quantity`、`available_quantity`、`in_date`、`tracking`；`stock.move` / `stock.move.line` 覆盖产品、需求量/实际量、`product_uom` / `product_uom_id`、状态、日期、`picking_id`、`move_line_ids`、批次、源/目的库位和 package/result package。`stock.location` 覆盖 `usage`、`location_id`、`child_ids`、`complete_name`、`warehouse_id`；`stock.warehouse` 覆盖库位及入/出/内部 picking type；`stock.picking` 覆盖 `picking_type_id`、状态、日期、locations 和项目单据关联。记录扩展 `stock.lot.bill_of_lading/cntrno`、`stock.location.location_type/is_bonded` 及 `stock.move` 的 integer backreferences。 | 首先区分“当前库存/现存量”与“期间发生的入库/出库/调拨”。当前库存由 `stock.quant` 表达；期间移动由 picking/move/move line 及状态、日期、源/目的库位表达。quant 的量以产品默认 UoM 表示；move line 的 `quantity` 与 `quantity_product_uom` 有显式 UoM 换算。`stock.quant.package` 是包装容器，不等同于项目自定义入库托盘产品行。integer 回引不能当作 ORM Many2one 关系使用。 |
| `SEM-MAP-PROJECT-01` | 原生 `project.project`、`world.depot.inbound.order`、`world.depot.outbound.order`、`stock.warehouse`、`stock.picking.type`、`product.category`、`res.partner`。 | 原生项目字段按 Registry 动态描述；项目扩展至少包含 `category`、`owner`、`warehouse`、`inbound_pick_type`、`outbound_pick_type`、`package_generation_mode`、`pallet_structure_mode`、`stock_report_date_mode`、`barcode_scan_mode`、`allowed_user_ids`。入/出库订单根字段 `project` 指向 `project.project`；项目 `owner` 指向 `res.partner`。 | 区分项目记录、analytic account、产品类别和仓库。项目扩展配置描述作业/报告口径线索，不自动代替用户筛选条件。项目 owner 联系人与订单 recipient/owner 不默认等同。订单上的 Related 项目名不是独立项目对象。 |
| `SEM-MAP-CONTACT-01` | 原生 `res.partner`、`res.partner.category`、`res.country`、`res.country.state`、`project.project`，以及出库订单的 `unload_company`、`delivery_company`、`delivery_partner_id` 和地址快照字段。 | 原生 `res.partner` 覆盖 `name`、`complete_name`、`is_company`、`parent_id`、`child_ids`、`type`、`ref`、`active`、地址、country/state、phone/email、`category_id`；角色关联覆盖项目 `owner`、出库 `unload_company`、`delivery_company`、`delivery_partner_id` 及 `delivery_street/city/zip/country/phone/mobile/email`。项目内该 Partner 扩展还存在 `shipping_line`、`truck`、`agency`、`warehouse`、`terminal`。 | 公司、个人、联系人子项和 invoice/delivery/other 地址角色由父子关系、`type`、`is_company` 及地址字段表达；不能只按同名字符串合并。项目 owner、收货/卸货公司、运输公司和送货地址是不同角色。地址可能直接保存在订单快照字段，也可能由 `delivery_partner_id` 复制；按用户所需业务字段和实际来源选择。自定义角色标识仅是该实例存在的线索，不视为每个 Contact 都有，也不可擅自加作过滤条件。 |

### 5.1 已知计量/公式必须准确表述

提示词只能陈述代码或 Odoo 标准模型明确表达的事实。例如：

- 入库 `world.depot.inbound.order.product.quantity`：源码实现为该父行各子级托盘产品数量乘以父行 `pallets` 后求和；同一父行产品为空时，产品需从 `inbound_order_product_pallet_ids.product_id` 获取。
- 出库 `world.depot.outbound.order.product.weight_subtotal`：源码实现为产品 `weight × quantity`；`pallets` 是另一个数量指标。
- 出库包装体积 `volume`：长×宽×高，字段注释和代码按厘米输入并除以 1,000,000 转为 m³；包装 `total_quantity` 为包装产品数量求和。
- Odoo `stock.quant.quantity` 和 `reserved_quantity` 使用产品默认 UoM；`available_quantity` 是未预留的现存量；`stock.move.line.quantity` 与 `quantity_product_uom` 的 UoM/换算不可混为一谈。

除源码明确的计算外，不写“业务惯例”公式。业务需要统计可用库存、净流量、结余、订单状态或期间口径时，由用户任务、live metadata 和实际数据确定；关键定义不充分时 Agent 澄清。

## 6. 提示词选择与回退契约

1. 选择器读取由业务提示词自身声明的别名/适用业务表达，并仅在当前任务文本匹配时加载对应提示词；匹配逻辑与领域知识分离，通用代码不包含任何具体模型、字段、业务词、关系路径或计算式。
2. 复合任务可以加载多个相关提示词，但只加载实际命中的项；不得把所有五类内容默认加入每次主 Agent / Hosted CI 请求。
3. 跟进消息只修改局部条件时，沿用当前 Thread 的有效任务；通过当前 `effective_task` 或已存在的 Thread 用户消息上下文选择 Mapping，遵守 M4-02 的指令优先级。提示词中已知知识不把用户未提及的条件加入任务。
4. 没有匹配、提示词缺失/不可读、映射字段已不存在或 Registry 描述与提示词冲突时，不添加业务硬错误、不阻断工具调用；Agent 通过现有动态发现继续处理，并按当前用户指令确认实质性歧义。
5. 记录提示词 ID/版本、是否匹配及注入的 Provider 请求证据，不要求记录隐藏推理过程。用户界面不输出提示词全文或内部模型/路径探索。

## 7. 验收矩阵

### 7.1 自动化与提示词内容验收

| ID | 验收目标 | 必须证据 |
|---|---|---|
| MAP-001 | 五份提示词文件完整、可被 Agent 上下文加载，含声明版本、适用术语、源文件引用及共同执行契约。 | 静态资产校验、源码覆盖清单、缺字段/未知口径标注。 |
| MAP-002 | 五个领域资产均覆盖第 5 节主模型、关联模型、层级关系、输出粒度、重要业务字段及计算/单位事实；字段事实与对应源码/live `describe` 一致。 | 每条模型/字段/公式到源码行及 `describe` 证据的追溯表。 |
| MAP-003 | 用户明确匹配一个领域时只加载相关提示词；混合任务加载必要的多个提示词；无匹配/缺失资产时不加载全量内容且动态 Discovery 继续。 | 选择器单元测试及实际 `prepend_messages` 内容；未命中回退记录。 |
| MAP-004 | 提示词中的模型、字段或关系不再存在/不受当前 Registry 支持时，Agent 以 live Registry 与现有权限结果为准并回退动态发现。 | mock descriptor 变化、字段缺失、映射内容过时及权限拒绝测试。 |
| MAP-005 | 用户当前明确的项目/客户/日期/状态/订单方向、名称匹配语义及输出粒度不被 Mapping 默认值覆盖；部分修改时未冲突约束继续保留。 | 指令优先级自动化及真实 Provider Tool 参数检查。 |
| MAP-006 | 对空直接字段、Related/Computed 字段及不同输出粒度，Agent 能沿与任务有关的路径继续发现并形成完整数据计划；不进行无目的关系遍历、不手工分页搬运全量记录。 | 隐藏 Oracle 对 sources/collections、关系边、粒度、Collector handoff 的独立核对。 |
| MAP-007 | 无 Mapping 与 Mapping 不完整两个场景仍能按现有 Retriever 动态 Discovery 完成可执行计划；Mapping 不能成为运行前置条件。 | 两个受控真实 Provider 组件场景；没有产品逻辑或业务答案预注入。 |
| MAP-008 | 对五类 Mapping 各至少执行一项真实 Provider 组件任务，核对提示词选择、Agent 模型/字段/关系/粒度计划与隐藏 Oracle；每类至少完成一次 Collector 数据收集。 | 每域 Provider 请求、Tool 调用序列、计划和 handoff 数据、提示词 ID/版本、独立 Oracle；逐次判定，不用平均成功率覆盖失败。 |
| MAP-009 | 至少一项跨关系任务实际走通现有 Collector/Handoff、Hosted CI 业务计算及 Excel 交付，并经 Oracle 核对；无 Mapping 与不完整 Mapping 两种场景仍可动态发现。 | Provider 请求、nested JSON、Hosted CI 文件/代码输出、隐藏 Oracle；无 Mapping / 不完整 Mapping 回退记录。 |
| MAP-010 | 在同一任务/数据/Provider 条件下比较 Mapping 前后效果，分别报告正确率、Retriever/Office/Hosted CI 调用次数、Agent 和 Hosted CI Token、端到端耗时及失败类型。 | 可配对运行记录；基线无法严格复现或旧 Token 未记录时标 `UNKNOWN`，不虚构节省比例，不以平均成功率掩盖失败。 |
| MAP-011 | 现有 M2/M3/M4 工具契约、ACL/Record Rules、`effective_task`、sources/collections、嵌套 JSON、Route B 和 Candidate 生命周期定向回归通过。 | 定向自动化日志和旧调用兼容记录。 |

### 7.2 原始 HVR-06 完整 UI 验收

HVR-06 是本 CC 最终业务结果验收，需在真实 Odoo UI、真实 Provider（按现有验收配置）、真实 Odoo 工具链完成。使用原始用户任务与负责人确认的独立 Oracle。测试人员不得在对话中向 Agent 提供模型/字段/关系路径、查询 Domain、目标汇总值或 Hosted CI 计算答案；按当前任务选中的源码 Mapping 提示词是本 CC 要验证的正式输入，允许其中包含可追溯的模型/字段/关系知识，不算测试人员注入答案。隐藏 Oracle 与其结果不得发送给 Provider 或 Hosted CI。

用户任务保持原始口径：统计 HOYMILES 主项目 2026 年 6 月至 9 月仓储业务，按照订单日期处理已确认入库/出库订单，不包含服务类订单及测试项目；生成“月度汇总”“入库订单明细”“出库订单明细”三张工作表；按月份和产品列入库量、出库量、结余量并按月份/产品编码排序；另列各月入/出库订单数；所有数量是产品数量，不是托盘数量。

验收确认：

- Agent 使用当前业务 Mapping（若任务选择器命中），同时按 live Registry 核实模型、字段和关系，完成全部数据依赖计划；不由用户或测试人员提供技术答案。
- 两根订单数据、产品层关系、单位、订单数及月度汇总符合原始用户范围；产品明细不得因一对多关系错误展开或重复计数。
- Hosted CI 执行业务计算并生成 Excel；以独立 Oracle 逐项核对业务结果和文件内容。
- 按冻结 M2 生命周期完成 Candidate、必要的用户确认、Accept、Finalize、Current 和实际下载/文件核验。若数据/工作簿业务结果不正确，HVR 为 FAIL；不以提示词已加载或 CI 调用成功代替业务验收。
- 发现缺陷只按证据定位及 CC 授权范围处理；任何需扩大的架构或业务口径决定提交负责人，不在本 Draft 授权实施。
- 结果与证据仍关联至 CC-M4-05 的 HVR-06；CC-M4-07 不改写历史 Thread、原候选或既有失败状态。

## 8. 兼容性和安全

- Retriever Discovery/Describe 的 Registry 元数据权限规则与业务记录的当前用户 ORM ACL、Record Rules 不变；静态 Mapping 不授予读记录、读字段或跨公司访问权限。
- Metadata/Mapping 只是知识提示，任何业务数据仍由 `odoo_record_retriever` / Collector 当前用户路径读取。Agent 不得通过 Mapping 调用 sudo 或绕过字段访问限制。
- 新增提示词参数/内部上下文缺省时应兼容旧 Thread 和非匹配任务；加载失败应按第 6 节无 Mapping 回退，不损害普通 Office 编辑或非 Odoo Excel 工作流。
- Hosted CI 接收的仍是现有 `effective_task`、dataset.json 和 Route B 文件输入；不引入第二套 Excel 生成/计算或交付链。
- 不修改 Candidate、Accept/Reject、Current、Finalize、版本号、SHA 或用户确认边界；Mapping 不能自动 Accept/Finalize。

## 9. 交付物

实施后交付：

1. 五份源控可维护的领域提示词资产及其模型/字段/关系/计算来源清单。
2. 复用既有 prompt assembly 的最小 Mapping 选择/加载代码及自动化测试（如实现阶段确认现有机制能直接满足选择，则不重复新增代码）。
3. 自动化和真实 Provider 组件集成记录、独立隐藏 Oracle、Mapping 命中/回退与 Token/调用/耗时对照。
4. 原始 HVR-06 UI 记录及实际下载文件核验，并更新 CC-M4-05 HVR-06 对应 ATR/HVR/Final Report；记录候选/最终 SHA。
5. CC-M4-07 的 IHR、ATR、Final Report、源码和提示词变更清单、定向回归报告及关闭评审申请。不得自行宣布关闭。

## 10. 文档同步建议

本 Draft 不直接修改冻结 TDD、Plan 或其他历史文档。冻结本 CC 前建议分别形成版本化更新稿：

### 10.1 M4 TDD

建议基于冻结 TDD v0.4 起草下一个版本/增量附录，并补充：

- “业务语义 Mapping 提示资产”职责、front matter/适用表达、提示词加载与动态 Discovery 回退契约。
- 五个首期领域及源码追溯范围；Mapping 与 live Registry、用户指令、权限之间的优先关系。
- 业务计算语义仅采用源码可证事实；未知公式/单位澄清；提示词不增加业务验证门禁。
- M4-TEST 新增提示词资产覆盖、选择/不注入、过期 Mapping 回退、Provider 计划、Hosted CI 输出和原始 HVR-06 验收；保留 M4-06 真实 Provider 2/3 的历史结果。
- 与 M2 Spreadsheet Mapping、CC-M4-02 当前任务上下文、M5 Skill/M6 用户意图规划边界。

### 10.2 M4 Implementation Plan

建议在 Plan v0.3 后起草 v0.4，新增 CC-M4-07 阶段，置于 CC-M4-06 实施/评审结果之后，并在原 HVR-06 恢复/关闭前执行。本 CC 的 HVR-06 结果与 CC-M4-05 的责任和历史状态关联，不改写原验收标准；M5、M6 原规划不变。

## 11. 风险、限制与待决事项

| 项目 | 状态 / 处理 |
|---|---|
| Mapping 能否纠正 HVR-06 中“已 describe 但未采用关系”的 Agent 行为 | 未知，必须用真实 Provider 计划和 Oracle 验证；不因提示词写入路径就视为通过。 |
| 业务别名匹配率与别名冲突 | 需由五份提示词内容及测试集覆盖；冲突时不猜测，必要时使用业务澄清。 |
| Odoo 源码描述与当前 Registry 不一致 | 以当前 Registry 为准，走动态发现；不作硬阻断。 |
| 字段单位、computed 业务口径或公司定制公式在源码里不明确 | 标记未知并澄清，不由 Mapping 或 LLM 臆造。 |
| 旧的性能基线不含完整 Agent Token 或不可严格复现 | 对照报告如实记 `UNKNOWN`，可给出新增配对组件运行数据；不得声称节省比例已证实。 |
| “可配置”的范围 | 本期指可通过源控的可执行提示词维护，不含管理员 UI、数据库配置或在线编辑；如负责人要求非开发者 UI 配置，须另行裁定而非本 CC 默默扩建。 |
| CC-M4-06 历史结果 | 保留 2/3 Provider 组件运行及原始 FAIL；本 CC 不追溯改记 CC-M4-06 结果，也不把 HVR-06 失败改写为它的组件缺陷。 |

## 12. 冻结前检查项

- [ ] 五域映射均按实际业务源码完成过模型、字段、关联和计算口径盘点；尚未知的口径显式标注。
- [ ] 确认首期映射的唯一业务资产形式为五份可执行提示词（可带轻量选择元数据），不新建业务配置模型/知识库。
- [ ] 确认现有 prompt assembly 可按任务只加载相关提示词；如不能，负责人评审最小加载机制及失效回退。
- [ ] 确认 CC-M4-05 的 HVR-06 历史状态不被覆盖，最终 UI HVR 与 CC-M4-05 验收责任关联清晰。
- [ ] TDD/Plan 版本更新建议与冻结契约、M5/M6 目标和 Design Constitution 一致。
- [ ] 本文件保持 Draft；负责人评审前不得实施、执行 Provider 或启动 HVR。

## 13. 本次评审请求

请负责人评审并裁定：

1. 是否批准首期仅以五份可执行提示词作为业务 Mapping 资产，并允许在现有上下文装配处增加最小通用选择/注入逻辑。
2. 是否接受本 CC 的五域模型、关系、粒度和计算口径最低盘点范围。
3. 是否按第 10 节起草 TDD 与 Implementation Plan 版本更新稿，并在批准后将原始 HVR-06 作为本 CC 最终业务验收执行。

在负责人冻结前，CC-M4-07 仍为 Draft，不授权实施或执行验收。
