# CC-M3-05 实施历史记录（IHR）

**日期：** 2026-11-27  
**状态：** CLOSED；负责人已通过关闭评审。  
**数据库：** 仅现有开发库 `odoo18e_llm`；未创建数据库，未访问生产环境。  
**基线：** 冻结 M3 TDD v0.8、Implementation Plan v0.4、CC-M3-05 v0.2。

## 1. 目标及范围

按已批准的嵌套 JSON 路线，在现有 `office` / M3 Collector / Data Handoff / Responses Adapter / Candidate 路径内实现多层关系数据交付。Collector 执行 ORM 读取、分页、关系组装和 canonical JSON 序列化；Data Handoff 只核对摘要并原样交付 payload；Hosted Code Interpreter 读取文件并生成 XLSX。客观完整性回执只记录可证明的数据身份、关系、计数、字节、SHA 和版本事实，不扩展业务语义判断。

本 CC 不新增 Tool、模型、Collector 平行实现、业务规划器、本地 Excel Writer、业务门禁或第二套交付路线；不执行 UI HVR、Git 提交或推送。

## 2. 实施变更

| 文件 / 扩展点 | 实际变更 |
|---|---|
| `office_engine/office_engine_m3/models/llm_tool.py` | 在现有 `office` Tool 的 `export_records.collections` 中表达 `parent_key`，补充关系计划及嵌套数据用途说明；仍是单一公开 Tool。 |
| `office_engine/office_engine_m3/models/llm_thread.py` | 补充通用关系依赖规划指引，说明下游输出字段所需关系数据需在查询计划中声明；不包含业务模型或字段硬编码。 |
| `office_engine/office_engine_m3/services/dataset_collector.py` | 复用 Collector 执行显式、有序关系边，支持多层 Many2one、One2many、Many2many 混合图；批量读取、稳定排序、按 root/edge 身份及 parent-child pair 组装 `office.export.dataset.v2`，生成单份 canonical payload 与摘要。 |
| `office_engine/office_engine_m3/services/data_handoff.py` | 校验 Collector payload 的字节数与 SHA，并把同一 payload bytes 作为 `dataset.json` 交付；不再次 ORM 读取、解析关系、组装 envelope 或生成 flat records/pairs 副本。 |
| `office_engine/office_engine_m3/services/export_orchestrator.py` | 维持既有 Collector → Handoff → Adapter → Candidate 接线，并在既有 `office.data-handoff-receipt.v4` 中记录每条关系边的客观摘要。 |
| `office_engine/office_engine_m3/services/export_verification.py` | 适配嵌套数据供既有输出投影检查读取；本 CC 未增加业务范围判断、聚合重算或语义验证责任。 |
| `office_engine/office_engine_m3/tests/test_export.py` | 补充多层混合图、共享关系、分页批量、canonical JSON、原样交付、失败关闭及旧调用兼容测试，并将过时的扁平 payload 测试断言更新为冻结契约。 |
| `office_engine/office_engine_m3/__manifest__.py` | 当前模块版本为 `18.0.7.0.22`。 |

### 2.1 实施中确认的边界

- `collections` 是按拓扑顺序排列的关系 edge。未提供或为空的 `parent_key` 规范为 root；非空值只能指向 root 或先前声明的 edge。实际关系类型、comodel、inverse 由 Registry 元数据核对。
- Collector 是唯一 ORM 数据读取者和 nested payload 组装者。Handoff 只验证并传递，不创建第二份数据表示。
- 节点使用 `{id, fields, relations}`；Many2one 为节点或 `null`，x2many 为数组。共享 Many2many child 在每个实际父节点下保留对应关系。
- `dataset.json` 内容使用 `office.export.dataset.v2`；既有 Candidate receipt 使用 `office.data-handoff-receipt.v4`。receipt 中 root/edge identity、parent-child pair、payload/file/output 摘要只证明数据获取与交付事实，不证明 Agent 选择的业务范围正确。
- M2 Route B、Candidate 生命周期、当前用户 ORM 权限、版本 / SHA 门禁未改变。

## 3. 执行顺序与故障处理

1. 修复 / 对齐 nested payload 相关自动化测试夹具和断言，保持冻结契约不变。
2. 以 Odoo 测试进程运行 M3 `TestM3Export`，使用受影响的 M2 定向套件验证 Route B 与 Candidate 兼容。新增 `CC-TEST-001` 和 `CC-TEST-002` 的负向关系图 / 空 Many2one 自动化后，使用显式 `-d odoo18e_llm` 再运行 M3 套件。
3. 使用现有开发库中的配置执行一次真实 Provider + Hosted CI 组件集成。首个 Odoo Shell harness 在访问数据库或 Provider 前因管道执行下 `__file__` 不存在而退出；修正证据目录解析后才执行真实 Provider 请求。该 harness 启动错误不是产品缺陷，也未产生外发请求。
4. 组件集成的独立 Oracle 核对 nested 数据中 2 root、2 child、2 grandchild、4 条关系 pair，并逐表核对 XLSX 的身份、字段值和父子关联。
5. 对测试事务执行只读持久化检查：确认 6 个合成联系人、测试 Thread 和 Provider Candidate Version 均未留存。

Provider 测试只发送合成数据。原始 Provider 请求不含凭据；保存的响应证据已脱敏并排除 reasoning 内容。没有修改或清理既有真实业务记录。

## 4. 验证结果摘要

| 验证 | 结果 |
|---|---|
| M3 `TestM3Export` | PASS：最终补测后 Odoo 汇总 `0 failed, 0 error(s) of 43 tests`。同一日志的 stats 行记录 45 tests；两种计数均原样保留，差异未归因。 |
| M2 受影响定向回归 | PASS：最终 Odoo 汇总 `0 failed, 0 error(s) of 19 tests`；stats 行记录 25 tests，差异未归因。 |
| Responses Adapter 离线回归 | PASS：`38 passed in 0.53s`；SDK Mock，不是 Provider 验证。 |
| 真实 Provider / Hosted CI | PASS（组件集成范围）：真实 GPT-5.6 Luna 读取 `dataset.json` 并生成 XLSX；6 次 CI 调用均完成；独立 Oracle 通过。 |
| UI HVR / Agent 自主规划 | NOT RUN（按 CC 边界排除）；业务 UI HVR 仍属于 CC-M4-05。 |
| Git | 未执行提交或推送。 |

一次补测命令曾漏写 `-d`，Odoo 进入空数据库初始化路径，数据库连接在沙箱中失败；没有数据库连接或创建成功。随后命令显式指定现有 `odoo18e_llm` 并通过。原始命令和纠正过程记录于 [DatabaseSelection 记录](evidence/CC-M3-05/ATR-M3-05-DatabaseSelection-20261127.txt)。完整测试计数、边界和证据链接见 [ATR-CC-M3-05](ATR-CC-M3-05.md)。

## 5. 遗留记录

两份 Odoo 最终测试日志启动阶段均出现 `Model column.filter.field.info has no table` 的 Registry ERROR 级记录；测试运行随后完成，M3 与 M2 的最终测试汇总均为 0 failures / 0 errors。该问题不是本 CC 的修改目标，本 CC 未修复，也未据此判断为环境问题。较早和最终 M3 测试日志均保留，未删除历史证据。

实现及验收证据已整理。是否接受 CC 范围并关闭，由负责人评审决定。

## 6. 工作区与变更归属

本轮开始时工作区已有多项 M1～M4 代码和文档未提交变更。相关 Odoo 源文件本轮只按 CC-M3-05 描述的扩展点实施或补测；没有把这些文件的完整 Git diff 统计为 CC-M3-05 的新增量，也没有重置、暂存或提交其他修改。Git 状态仅作只读检查，未执行 Git 写操作。
