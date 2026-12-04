# M4 Agent 业务数据语义与数据依赖规划：现有能力与缺口分析 v0.1

| 项目 | 内容 |
|---|---|
| 状态 | Draft 分析，供 CC / TDD 评审；不授权实施 |
| 日期 | 2026-12-02 |
| 范围 | HVR-06 RCA、CC-M4-02 当前任务上下文扩展、M4 TDD v0.3、Plan v0.2、Retriever / Collector / Office 实际源码及入库订单模型源码 |
| 执行边界 | 只读审查；未运行 Provider、未执行 HVR、未修改源码或历史记录 |

## 1. 结论摘要

目前已具备完整有效任务形成、Registry 模型发现、字段和关系描述、当前用户 ORM 只读查询、Agent 声明多层关系计划、Collector 分页与关系组装、嵌套 JSON handoff 等组件能力。HVR-06 失败证据显示，Collector 能按声明计划完整执行；关键缺口在于 Agent 未把所需的深层关系及正确数据粒度落实到最终计划。

当前 Retriever 的 describe 输出没有字段 Help、是否计算/存储、Related 路径及 Odoo 声明依赖等信息。因而，Agent 能看见关系结构，但无法从工具回执直接区分同名同类型字段的来源与计算属性。另一方面，Thread 4179 和 v1474 的 Agent 指引已经包含关系探索及逐项数据依赖要求；只增加重复提示语没有足够证据证明能解决问题。

最小方案不是在本地重建业务规划，而是：
1. 在现有 describe 响应中补充通用、只读、可选兼容的字段来源元数据；
2. 整理现有 Agent 指引，使其围绕用户输出需求、字段来源/粒度、必要关系和完整 Office 计划组织动态探索，不再叠加一套平行规划器；
3. 通过真实 Provider、现有 Retriever / Office / Collector 和隐藏 Oracle 验证 Agent 是否实际使用新增信息并形成可执行的完整数据计划。
业务公式和计量口径若并未写在字段说明或可靠数据中，模型不能凭字段名或 Odoo 依赖声明猜出；实质影响结果时应向用户作业务澄清。运行时不增加“业务数据充分性”拦截器。

## 2. 证据和事实边界

| 类别 | 已确认事实 | 来源 |
|---|---|---|
| 当前任务上下文 | CC-M4-02 扩展已建立 Thread 用户消息 + 近期交互保留，并让 Office Tool 可接收可选 effective_task；完整任务文本与身份、权限、确认绑定分离 | CC-M4-02 范围扩展 v0.2；IHR / ATR / FR 的 CTX-TEST 记录；用户本轮明确以该扩展为已关闭能力基线 |
| Retriever 发现 | discover 返回模型技术名、描述、rec_name；describe 返回字段技术名、标签、类型、关联模型/反向字段、Selection；search 由当前用户 ORM 执行业务读取 | office_engine_m3/models/llm_tool.py，discover / describe / search 实现 |
| 字段元数据缺口 | _retriever_field_schema 当前只形成 name、label、type，并按类型补 relation / inverse_field / Selection；没有返回 field.help、computed、store、related、声明依赖 | office_engine_m3/models/llm_tool.py:_retriever_field_schema |
| Agent 指引现状 | 已要求每个输出字段和计算回溯到原始数据，相关字段缺失时检查关系，目标属性必须纳入 collections；已明确 Retriever 用于有限探索、Collector 负责完整分页 | office_engine_m3/models/llm_thread.py 的 export_records 指引 |
| Thread 4179 | describe 已返回入库父行上的 One2many 子关系与关联模型；Agent 未继续子模型 describe/search，也未调用 Office export_records，反而手工搬运 ID 分页 | HVR06_13_thread4179_RCA_20261127.md |
| v1474 | Agent 已调用 Office，但计划在入库父行读取空 product_id 后停止，没有包含父行下的产品子行；Collector 和 JSON handoff 按该计划完整执行，未发现传输截断 | HVR06_14_new_thread/RCA_v1474_20261130.md |
| Candidate 1524 | 原始用户任务在有效任务交接之前被最后一条“继续/修正”消息替代；同时产品关系仅收集到父级。后续 CC-M4-02 扩展处理任务上下文问题，不能据此认为关系规划问题也已解决 | HVR06_Candidate1524_RCA_20261201.md；CC-M4-02 扩展实施记录 |
| Collector | sources[] / collections 可声明多个独立根及有序的多层关系边；Collector 只收集 Agent 声明的数据、自动分页和嵌套组装，不替 Agent 发现遗漏关系 | office_engine_m3/services/dataset_collector.py；CC-M3-06 组件验收记录 |
| Handoff | Collector 生成结构化数据文件，交由 Hosted CI；Provider 依据 effective_task 和收到的数据工作 | office_engine_m3/services/data_handoff.py、export_orchestrator.py |

“已确认”仅表示有对应源码或执行记录；不表示 Agent 在未覆盖的其他模型上已具备通用稳定能力。RCA 中 Agent 的动机、模型内部推理不作为事实；本报告只依据实际 Tool Call、工具结果、ORM Oracle 与源码职责作判断。

## 3. 入库模型源码揭示的数据语义

入库订单仅作为字段元数据能力审查样例，不作为任何产品逻辑或固定映射依据。实际定义见 addons/worlddepot/models/inbound_order.py：

| 层级 | 源码定义 | 数据意义及 Agent 需辨别之处 |
|---|---|---|
| 订单根 | world.depot.inbound.order；包含 type、state、date、project、inbound_order_product_ids | 订单类型、状态、日期、项目是根级筛选条件；One2many 指向父级产品/托盘行 |
| 父级产品行 | world.depot.inbound.order.product；有 product_id、pallets、quantity，以及 inbound_order_product_pallet_ids | 父级 product_id 在本次 HVR 相关样例中为空；quantity 为计算并存储的 Float，不等同于原始子行 quantity |
| 产品子行 | world.depot.inbound.order.products.pallet；有 product_id、quantity、weight 等 | 产品标识和行级数量位于更深一层；每行产品明细与父级行相关联 |
| 计算实现 | 父级 _compute_quantity 使用 sum(child.quantity * parent.pallets)；父级 product_description 遍历子行的产品名称和数量 | 需要按产品分组时，仅取父级汇总 quantity 不能证明产品级数值来源；名称为 Quantity 的字段可能具有不同层级和口径 |

字段代码位置：root 的模型和关键字段约在第 10–103 行；父级行字段约第 592–635 行，计算实现约第 644–668 行；子级产品行约第 737–764 行。thread4179 RCA 的只读 ORM Oracle 记录了本次范围中父级 product_id 为空而产品子行存在的事实；v1474 RCA 记录了同类层级遗漏。

### 3.1 Registry 元数据可回答和不能回答的事项

当前 describe 可回答字段叫什么、标签、类型、Selection 值、关联至何模型及 O2M 反向字段。其输出不足以直接回答字段是否为 computed / related、Help 的业务说明、存储属性、声明依赖和指标计算公式。

Odoo Field.get_depends 可读取字段声明的依赖路径，但它表达的是依赖声明，不是完整业务定义或方法计算公式。实际入库父级 _compute_quantity 的 @api.depends 声明没有列出计算代码使用的 pallets 字段，这表明即使增加声明依赖元数据，也不能把它当作完整且必然正确的业务数据依赖清单。Registry 不包含、Help 未说明、实际样本也无法判别的业务规则不能要求 LLM 凭空推断。

## 4. 缺口归因

| 能力 | 现有能力 | 已确认缺口 / 失败层 | 不应误归因 |
|---|---|---|---|
| 用户意图完整性 | effective_task 和 Thread 上下文扩展有真实 Provider、M2/M3 组件证据；用户本轮将其作为已关闭基线 | 不属于本次新 CC 的重做范围 | 不把已解决的 last-message 问题再当作关系发现缺陷 |
| Retriever discover / describe | 能发现模型和字段；字段关系已在多次 RCA 中返回 | 输出元数据没有 Help 和来源/计算属性；但 Thread 4179、v1474 的具体深层边已被 describe 返回 | 不能把已返回的边说成 Retriever 不支持 |
| 多层关系查询 | Retriever 可读取模型字段，Office collections 可声明混合关系和多层路径 | Agent 有时不沿已发现边继续探索，最终 sources/collections 少边 | Thread 4179 未调用 Collector，v1474 Collector 只执行了 Agent 声明的计划，不能归因 Collector 丢数 |
| 数据粒度和字段同名 | Registry 给字段类型、标签；真实读取可提供实际值 | 缺少 computed/related/store/help/declared-depends 标记，且字段描述本身未必有业务公式和单位 | 不以模型名或字段名相似推断两字段等价 |
| 数据充分性 | Collector 可证明其声明计划的源记录和关系收集/传输状况 | Agent 未检查结果是否覆盖最终输出所需字段和粒度，或在字段值为空后过早停止 | 不新增本地语义完整性 Gate；Oracle 只属于开发验收 |
| Office 计划交接 | Office Tool 有 sources[] / collections / effective_task，嵌套 JSON 可表达多根多层数据 | Agent 的最终工具参数曾遗漏深层关系或独立根 | 不改变现有 Tool 路由、Collector 数据结构或 Hosted CI 生产路线 |

## 5. 最小技术设计建议

### 5.1 在既有 describe 上补来源元数据

建议在现有字段描述对象上作向后兼容的附加信息，不新增 Tool：

- help：来自 Registry 字段的 Help 文本，无值时不提供或为空，沿用当前 describe 分页。
- computed / stored：标明字段是计算字段以及是否存储。
- related_path：字段为 Related 时提供其声明路径。
- declared_dependencies：仅当 Odoo Registry 能稳定、安全地读取时，提供字符串路径列表，并明确它只是模型声明线索，不保证等于完整业务公式或所有原始计算输入。
- 继续提供 type、label、relation、inverse_field、Selection；不暴露 Python compute 方法源码、凭据或业务记录值。
- 保持 discover / describe 权限边界：此为 Registry 结构，不读取记录；search / Collector 仍按当前用户 ORM 权限。新增字段为响应附加项，旧消费者忽略即可。

在真实 Provider Schema / Execute 兼容测试之前，不宣称 LLM 已能利用这些元数据。

### 5.2 整理 Agent 数据规划引导，不建立新规划器

复用现有 Thread 指引、effective_task 和 Tool Call 序列，把已存在但分散的规则组织为一条清晰、短的工作路径：

1. 从 effective_task 识别用户要求的输出字段、行粒度、分组维度、指标及业务范围。
2. 以 describe 的 label、Help、type、关系、计算/Related 和声明依赖信息理解候选字段；这些信息不能证明的业务公式、单位和口径不得猜。
3. 对候选关系和字段通过必要的只读 search 核对实际数据；父/直接字段为空时检查语义相关的下级关系，不广泛遍历无关模型。
4. 依据关系基数和输出粒度确定所需源字段与关系边；对每个输出/指标所依赖的数据，写入现有 Office sources[] / collections。
5. Retriever 只做模型/字段/关系探索及有限核实；Collector 接收最终完整计划并负责全量分页、关系收集和嵌套交付。禁止 Agent 手工拼接全量 ID 或自行分页收集最终工作簿数据。
6. 若元数据和实际授权数据仍不能确定会改变业务结果的口径，向用户用业务语言澄清；不把技术模型/字段问题交给普通用户。

这条路径是 Agent 的任务指引，不新增本地计划状态、关系图、业务词映射、数据充分性验证服务或执行前硬拦截。

### 5.3 Collector / Hosted CI 职责保持

Collector 继续执行 Agent 声明的 sources[] / collections。它只负责 Odoo ACL / Record Rules、分页、稳定排序、关联收集、嵌套 JSON 关系组装、数据传输完整性和 receipt；不补充未声明的关系，不根据业务词推导公式。Hosted CI 继续负责根据完整 effective_task 和数据集生成 Excel、分组、汇总和计算。

## 6. 设计宪法核对

| 原则 | 本方案落实 |
|---|---|
| P01 / P02 / P03 | 以完成当前用户任务为目标；最新有效用户指令优先；业务口径不确定由用户决定 |
| P04 / P05 | 只增加 Agent 可用信息和测试覆盖，不增加产品运行时业务数据完整性 Gate |
| P06 | 业务用户只收到必要的澄清/结果，技术元数据和诊断留在内部 Tool / 工程证据 |
| P07 | 本地只做 Registry 元数据读取、ORM 查询、Collector 分页和传输；Excel 业务计算仍由 Hosted CI 执行 |
| P08 / P09 | 不重复开展已充分的独立路线 TV；不继续只堆提示，直接在新 CC 的真实 Provider 组件集成中验证新增信息是否改善计划；若不改善，停止继续加规则并重新评估路线 |

## 7. 未决事项

1. 负责人是否批准 describe 的附加元数据字段及其具体命名。
2. Odoo declared_dependencies 的序列化是否在目标 Registry 上稳定、可跨模型使用；由 CC 内兼容测试实证，不预先标记通过。
3. Agent 使用丰富字段元数据后是否改善多层依赖计划，是实施验收问题，不可由源码分析预先断言。
4. 未被 Help、声明依赖或授权实际数据说明的业务计算公式仍可能需要用户澄清；不通过模型“自信度”或本地业务判断器伪造确定性。

## 8. 证据索引

- office_engine/docs/implementation/evidence/CC-M4-05/HVR06/HVR06_13_thread4179_RCA_20261127.md
- office_engine/docs/implementation/evidence/CC-M3-08/HVR-06/HVR06_Candidate1524_RCA_20261201.md
- office_engine/docs/implementation/evidence/CC-M4-05/HVR06/HVR06_14_new_thread/RCA_v1474_20261130.md
- office_engine/docs/implementation/CC-M4-02_当前任务上下文范围扩展_v0.2.md 及对应 IHR / ATR / FR
- `office_engine/office_engine_m3/models/llm_tool.py:863-903`（describe 读取与分页）、`996-1022`（字段 descriptor 现有键）；`llm_thread.py:338-394`（自然语言任务、关系探索及 Collector 分工指引）。
- `addons/worlddepot/models/inbound_order.py:592-635`（父级产品行及子关系）、`:644-668`（计算描述与数量）、`:737-764`（产品子行字段）。
- odoo/fields.py:557-586

本报告只为 CC-M4-06 Draft 和 TDD/Plan 修订提案提供证据，不修改任何冻结工程记录。
