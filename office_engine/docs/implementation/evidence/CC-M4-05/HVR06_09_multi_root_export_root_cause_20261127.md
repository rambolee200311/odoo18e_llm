# HVR-06 多根数据导出失败 RCA（2026-11-27）

## 1. 范围与判定

本报告复核 HVR-06 Thread 3786 的真实 Odoo UI、持久化 Retriever / Office 调用回执、开发库只读 ORM 结果及现有 M2/M3 路由契约。没有修改产品代码、Prompt、Schema、业务数据或 Candidate 状态；没有新建数据库，也没有调用外部 Provider 的独立 Shell 测试。

**结果：HVR-06 FAIL / 未完成。** 225 张入库订单和619张出库订单的根记录查询成功，但没有完成明细数据收集、没有得到三张工作表、没有 Candidate、Accept、Finalize 或最终文件。上一轮 Thread 3784 的 v1325 已被 UI 拒绝；本轮没有新文件可核验。

## 2. 真实 UI 执行链

Thread 3786 使用 Administrator、OpenAI GPT-5.6 Luna (`gpt-5.6-luna`) 和 `odoo_record_retriever`、`office` 两个工具。用户要求 HOYMILES 主项目、2026年6—9月、已确认的入库与出库订单，按产品数量制作月度产品汇总及两个订单明细表。业务澄清只确认订单本身类别、日期、状态、项目范围；执行人员没有提供技术模型、字段或关系路径。Agent 在可见回复中自行暴露了技术名称。

### 2.1 数据发现与范围查询

- Retriever `discover` 消息534651 返回100个候选并提示仍有后续页；Agent 随后对发现的订单和明细对象执行 `describe`（534654、534656、534662、534664、534666）。
- 按项目名称检索返回唯一主项目记录（534660）。
- 入库根查询（534670）返回225/225；出库根查询（534672、534674）以稳定顺序分页返回500 + 119 = 619/619。两者均带项目、2026-06-01至2026-10-01、已确认和订单类别条件。
- 独立 ORM Oracle 同范围：入库产品明细354行，出库产品明细1,174行。此前 HVR-06 Oracle 记录见 `HVR06_05_scope_oracle_20261127.md`。

### 2.2 Office 计划失败

第一次 Office 调用（消息534676）以入库订单为唯一根，工作表计划却引用未选择的点路径字段、把出库表声明为未提供的数据源，且未提交合法的出库关系边。工具在生成候选前返回 `export_plan_or_integrity_invalid`，具体提示输出列必须引用已选择的源字段，只有 `semantic_transform` 可将计算列的 `source_field` 置空。没有执行文件生成。

之后 Agent 重新取得了正确的根查询结果（534692、534694、534696），再次提交 Office 调用（534698）。此计划仍以入库订单为根，并把技术名 `outbound_order_ids` 伪装成根模型关系字段。Collector/Plan 校验返回：`The selected collection field is not a supported relation on its parent model.` 此错误拒绝了无效关系计划；未生成 Candidate。

最后用户要求 Agent 检查新建工作簿能力。消息534702只有 Registry `discover`，没有该用户轮次中的完整订单 `search`，也没有 Office 调用；助手消息534704声称“本轮重新取得两类数据”不受该轮持久化工具轨迹支持。最终 UI 页面仍显示未生成 Candidate。

## 3. 根因区分

### 已确认：Office 导出契约只接受单一根查询

`export_records` 的 `source_query` 只描述一个 ORM 根模型，`collections` 只能是该根或先前关系节点上真实存在、经 Registry 校验的关系边。所有输出表必须来自该根和声明的关系图。这个接口没有并列的第二个根查询集合。Thread 3786 的两个 Office 计划分别因输出字段/数据源未在计划中、以及不存在的关系边而在文件生成前被拒绝。

本次 Registry 扫描发现有少数同时关联两类订单的模型，但只读 ORM 覆盖率表明没有适合本数据范围的完整共同根：`statement.period` 对目标订单的关联覆盖为0；`stock.picking` 覆盖入库224/225、出库616/619；其他扫描到的共同关系对象对本范围目标记录覆盖为0。覆盖证据见 `HVR06_08_common_root_coverage_20261127.json`。因此不能通过把任意模型指定为单根来保证225/619全部订单及其明细完整。

### 已确认：两种 Agent 计划各有独立规划错误

1. 534676 的输出列来源没有与采集计划匹配，月度表也尚未把两个方向的数据绑定到有效数据源。
2. 534698 声明了 Registry 不存在的关联字段；系统正确拒绝。
3. 在最终“改用空白工作簿”用户轮次，持久化轨迹没有支持 Agent 所述的完整重查。Agent 对已有能力的解释同样不准确：当前服务代码会把本轮成功 Retriever 回执附到 fileless create 的 Provider 指令（`edit_orchestrator.py` `_authorized_retriever_context` / `_fileless_creation_instruction`），所以“create 没有任何数据输入通道”不是源码事实。

### 关键边界：不能用直接 create 绕过 M3 Candidate

M2 fileless `action=create` 会直接建立初始 V1/Current，不产生 Candidate→Accept 确认步骤。M3 TDD v0.8 的 `T-M3-VERSION-001` 明确规定 Odoo 数据导出必须走现有 Candidate→Accept/Reject→Current→Finalize，不能使用此 direct-V1 例外。M3 Agent 指引也明确禁止把 Odoo 记录导出路由到 `create`，要求 `export_records`。所以虽然底层 create 函数能接收同轮 Retriever 结果，把它用作本次 Odoo 导出 workaround 会绕过冻结生命周期；本轮没有这样做。

## 4. 责任归类

| 层次 | 结论 | 证据边界 |
|---|---|---|
| 用户意图与查询范围 | 已正确落实到根记录 Domain；225/619 根查询与 Oracle 一致 | 仅证明根记录集合，不证明输出正确 |
| Agent 规划 | 已确认出现无效列来源、未声明第二根、虚构关系边；最终轮次重查声明不受当轮调用轨迹支持 | 深层内部原因/推理过程 UNKNOWN |
| Retriever | 本 Thread 的根订单搜索及分页返回225/619，符合本轮 Oracle | 没有成功的产品明细 Retriever 查询，因此明细收集能力未验证 |
| Collector / Office 校验 | 按单根且真实关系边的契约拒绝不合法计划，属于正确失败关闭 | 没有证据表明校验器误拒绝合法计划 |
| 文件生产与完整性 | 没有进入 Hosted CI 文件生成，没有可核对 Candidate | 不是已证实的 Provider 文件生成缺陷 |
| M2 fileless create | 实现能附加本轮 Retriever 结果，但 direct V1 语义与 M3 导出确认契约冲突 | 未调用，不把代码可达性误报为 HVR 通过 |

## 5. 最小处理建议

不建议把 Odoo 数据任务改路由到 direct `create`，也不建议伪造共同关系、用未过滤根数据后交给 CI 猜筛选，或降低 Candidate 生命周期。

若负责人要求这类跨模型的单工作簿任务成为正式支持能力，需要先评审一个通用的多根数据计划及其 handoff/receipt/完整性契约，并保持既有 Candidate→Accept→Finalize。该设计超出本次 HVR 的现有单根 `export_records` 契约，未在本报告中实施；应由负责人决定另立 CC 或纳入后续工作。若不扩展能力，本次 HVR-06 保持未完成。

## 6. 证据索引

- UI 全线程 DOM 快照：`HVR06_07_thread3786_final_snapshot_20261127.txt`，SHA-256 `ce65df0b54d34aaa41a8a6b7766af735c143b716aea8498ac7e246b6c7085a4c`。
- UI 最终页面截图：`HVR06_07_thread3786_final_ui_20261127.png`，SHA-256 `f8a6ca33fb39c96321e736a348573c7963dcee98b6ffd78078883b4c1fe7382e`。
- 持久化用户/assistant/工具序列及实际参数摘要：`HVR06_07_thread3786_tool_trace_20261127.json`，SHA-256 `ea668a61bae6dcd537729ef48d0d16d05a334be567c8ca0f96e6910177469b12`。
- 只读 ORM 共同根覆盖：`HVR06_08_common_root_coverage_20261127.json`，SHA-256 `82eba9ad47f0797a54d5fa8a42567e762ec4931b2167250662cf3b7ed363667f`。
- 原始 HVR-06 订单范围 Oracle：`HVR06_05_scope_oracle_20261127.md`。
- 实现边界：`office_engine_m3/models/llm_thread.py:334-344`；`office_engine_m2/services/edit_orchestrator.py:353-426,487-529`；`office_engine_m2/models/office_mapping_tools.py:1584-1590`；M3 TDD v0.8 §3 和 §7.3 `T-M3-VERSION-001`。
