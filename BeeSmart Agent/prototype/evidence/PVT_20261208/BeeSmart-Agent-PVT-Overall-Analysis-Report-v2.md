# BeeSmart Agent PVT 总体分析报告（第二份）

报告日期：2026-12-08  
范围：PVT-01 至 PVT-10 的历史执行证据、测试记录及用户验收决定。

## 1. 范围与判定口径

本报告仅汇总已存在的 PVT 报告、Runtime 日志、自动化测试记录、用户验收决定及架构决策。本轮没有重新提交 PVT 任务，也没有重新核对业务数据。

“视图已生成并可打开”只表示技术交付，不自动等于业务验收通过。仅在用户明确判定时记为业务 PASS。缓存输入 Token 是输入 Token 的子集；现有记录不能支持统一费用统计，也不宜把不同任务、模型上下文和代码基线的数字简单相加比较。

## 2. 十项任务的完成及验收状态

| PVT | 执行结果 | 业务验收状态 |
|---|---|---|
| PVT-01 产品档案 | 最终 List View 使用 7 次 Responses、6 次工具调用，耗时 37.736 秒，创建 Action 974。尽管 Mapping 已明确标准产品模型，Agent 仍调用 `discover_models` 四次。早期 Excel 任务属于旧范围的中断记录，不是此 List View 验收。 | 技术交付、浏览器可打开；无明确用户 PASS。122 条基线没有提供给 Agent，也没有开发侧核对。 |
| PVT-02 Hoymiles 产品档案 | 十轮包括早期中断/无视图轮次、Sol Medium 对照、Mapping/Skill 对照、本地结果模式轮次。第六轮 Action 976 被用户判为部分失败；第九轮创建 129 行 Action 978；第十轮无 Skill 时创建 1,023 行 Action 979。用户判定第十轮大部分数据不是 Hoymiles 项目的。 | **部分失败，未通过。** 第九轮只证明技术交付；第十轮是最后一次业务判定。 |
| PVT-03 入库订单 | 11 月运行返回 0 条，并暴露测试单识别、到货日期及排序字段问题。之后改为 9 月，工具报告 40 条；用户确认“40 条订单的业务范围正确”。到货日期及订单号第二排序仍未完整实现。 | **部分确认。** 用户确认范围，不代表所有字段和排序要求通过。 |
| PVT-04 出库订单 | 第一轮重复探索并多次遇到排序字段错误（21 Responses、22 次工具调用、约 103.837 秒）。第二轮使用重写 Skill 后，2 次 Responses、1 次 `create_view`，耗时 13.039 秒，Action 989 可打开。 | 技术交付；没有明确的用户业务 PASS 记录。两轮条件不同，不能把差异单独归因于 Skill。 |
| PVT-05 当前库存 | 早期轮次暴露 Skill 未加载、固定 100 行上限及 Sunrise 精确匹配问题。正式 CC-03 使用 `name ilike "Sunrise"`，本地生成 674 条结果，Action 1058 可打开；7 次 Responses、6 次工具调用，耗时 36.512 秒。 | **PASS，用户正式判定并关闭。** |
| PVT-06 入库订单产品明细 | 前六轮没有完整交付托盘组数量、单托数量及乘积。正式 CC-03 运行中，首次列类型错误被模型根据工具反馈改为 Float；本地生成 51 条、10 列，Action 1059 可打开。4 次 Responses、3 次工具调用，耗时 22.519 秒。 | **PASS，用户正式判定并关闭。** |
| PVT-07 出库订单产品明细 | 第一轮 `create_view` 失败，字段检查错误被误标为 `access_denied`。诊断后作最小错误分类修复；第二轮用本地投影生成 306 条并交付 Action 1067。 | **PASS，用户确认数据、列和排序正确并关闭。** |
| PVT-08 月度出入库统计 | 第一轮仅两次模型发现调用，无查询或视图。Prototype-02 改用本地 ORM 提取和 Python 脚本：本地处理 1,528 行，输出 285 行并交付 Action 1079。7 次 Responses、8 次工具调用，耗时 55.901 秒。 | **技术验收通过，PVT-08 正式关闭。** 浏览器及列展示已确认；业务数值由用户判断，报告未独立核对。 |
| PVT-09 历史库存货龄 | 两轮均生成并打开 List View。第二轮本地读取 4,005 行，脚本输出 674 行；9 次 Responses、13 次工具调用，耗时 79.163 秒。经历无效模型及脚本诊断错误。 | 技术交付；没有用户业务验收。历史余额、货龄及排序没有开发侧核对。 |
| PVT-10 同会话连续修改 | 同一 Thread 连续完成四项任务并打开四个 Action。共 15 次 Responses、11 次工具调用，输入 65,549、输出 2,295 Token；模型请求耗时合计 69.171 秒，首轮开始到末轮结束约 129.887 秒。每轮均重新创建视图，没有证据表明修改了既有 Action。 | 技术链路完成；没有用户业务验收。无独立归档报告目录，指标来自保留的 Odoo Runtime 日志。 |

严格按现有用户判定，PVT-05、06、07 明确业务 PASS；PVT-08 技术验收通过并正式关闭。PVT-02 明确部分失败；PVT-03 只确认范围。PVT-01、04、09、10 只有技术交付证据。

## 3. 轮次演进摘要

### PVT-01

早期 Excel 尝试因旧验证方向中断，不算 List View 验收。最终产品档案任务直接生成 Action 974，但四次 `discover_models` 未利用 Mapping 已提供的标准模型信息，且没有用户对业务记录作最终 PASS 的记录。

### PVT-02

第 1 轮中断；第 2 轮没有视图并询问测试单规则；第 3 轮经授权使用 GPT-6 Sol Medium，生成部分范围 Action 975；第 4、5 轮仍未交付；第 6 轮 Action 976 被用户判部分失败；第 7 轮无 Skill 且未建视图；第 8 轮补充项目 Owner 规则但未建视图；第 9 轮用 Mapping/Skill 与 Local Result 交付 Action 978、工具报告 129 行；第 10 轮去掉 Skill 后 Action 979 报告 1,023 行，用户判大部分数据不是 Hoymiles 项目。第九轮仍有 20 条 sample 进入模型；第十轮数据留在本地。两轮差异不能单独证明 Skill 的因果效果。

### PVT-03

11 月任务的运行曾返回 0 条，且没有可靠识别测试订单；另一轮有到货日期显示但排序未完全符合要求。9 月轮次得到用户确认的 40 条范围，但到货日期和次级排序仍有限制，因此是部分确认而非完整通过。

### PVT-04

第一轮进行了大量重复字段发现、样本查询及无效排序尝试。第二轮重写的 Outbound Skill 给出了真实模型、字段和关系，Agent 直接调用 `create_view`，链路缩短至 2 次 Responses 和 1 次 Function Calling。它证明该轮配置下实现了高效技术交付，但未确认业务数据正确性。

### PVT-05 与 PVT-06

PVT-05 早期验证发现 Skill 加载机制问题和不合适的固定行上限；在后续验证中确认包裹就是托盘、Owner 关系由 Project 提供，并改用 `ilike` 业务匹配。正式运行返回 674 行且用户 PASS。PVT-06 前六轮没有把托盘组数量与单托产品数量乘积落实到结果列；正式集成运行将其作为计算列，本地生成 51 行并由用户 PASS。

### PVT-07

第一轮错误标签称权限不足，但源码诊断显示字段检查/关联路径错误。最小修复增加直接字段、关联路径、排序和真实 ACL 的区分；第二轮 Agent 选择本地投影路径，用户确认业务结果、字段及排序通过。

### PVT-08 与 PVT-09

PVT-08 首轮失败，因为工具无法组合两类订单并按月聚合；Prototype-02 用本地结果集加 Python 脚本完成聚合，用户关闭 PVT-08。PVT-09 两轮都交付视图，但需要把当前库存与历史移动回溯以重建指定日期余额；脚本结果没有用户验收，不能把技术交付当作历史库存业务能力已通过。

### PVT-10

同一 Thread 中四轮连续查询均有新 Action，并覆盖条件修改、字段追加及排序调整。它验证了会话上下文延续和连续交付；未验证对原视图的原地修改，也没有用户业务验收。运行日志记录四轮数据：

| 轮次 | Responses / Function Calls | 输入 / 输出 Token | 端到端任务耗时 | 工具摘要 |
|---|---:|---:|---:|---|
| 1 | 5 / 4 | 11,946 / 920 | 26.661 秒 | 100 条；Action 1082 |
| 2 | 3 / 2 | 12,722 / 413 | 12.771 秒 | 15 条；Action 1083 |
| 3 | 4 / 3 | 21,108 / 510 | 15.783 秒 | 15 条；Action 1084 |
| 4 | 3 / 2 | 19,773 / 452 | 13.956 秒 | 168 条；Action 1085 |

PVT-10 的 Contact Mapping 进入上下文；现有 Skill 目录没有 Contact Skill，因此没有该 Skill 的加载记录。

## 4. 已验证的通用能力

### 临时结果集与本地 ORM 投影

CC-01 建立 Header + Typed Row，32 个逻辑列槽位；不建立数据库外键；Typed Row 直接存 `owner_id`；Record Rule 做用户隔离；设置 30 天有效期、资源登记和定期清理；验证 Null 与数值 0 可区分。CC-01 最终运行 9 个测试，0 失败、0 错误。

CC-02 扩展当前用户权限下的完整 ORM 分页、多层 Many2one 标量投影、稳定排序、四则计算、Null 传播、结果转换和原生 List View。保留 sample、直接模型 View 和既有 `result_refs` 行为。最终 Odoo 自动化运行 18 项测试，0 失败、0 错误；覆盖 1,105 条稳定分批处理、多视图及兼容性。

PVT-05、06、07、08 在真实 Agent Runtime 和浏览器中验证了本地引用到 View 的实际链路。完整业务行和 ID 列表通常留在 Odoo；模型收到引用、Schema、计数和技术摘要。例外是部分旧运行的 sample 查询，例如 PVT-02 第九轮有 20 行进入模型。

### Python 本地加工

Prototype-02 验证 `search_records(local) → result_ref → execute_local_script → 新 result_ref → create_view`。Worker 只加工当前任务的本地结果集，不持有 ORM Environment。PVT-08 用这一方式处理跨来源月度统计。PVT-09 也成功运行了本地脚本，但业务口径未验收。

### View Generator

`create_view` 能交付直接业务模型或临时结果集上的 Odoo 原生 List/Search View、Window Action 和访问链接。用户打开视图判断业务内容；产品 Runtime 不做 Oracle、二次查询核对或业务正确性门禁。

## 5. 失败原因分类

| 分类 | 已观察证据 | 处理结果 |
|---|---|---|
| 软件能力缺口 | 早期直接 View 无法展示某些关联路径；固定行数上限阻断完整结果；PVT-08 缺少多来源聚合与日期操作。 | Local Result、投影和 View Generator 扩展解决部分能力；通用脚本路线替代了为每种操作建设自定义协议的计划。 |
| 工程缺陷 | PVT-07 字段错误误映射权限拒绝；PVT-06 列类型定义错误；CC 测试发现 Json 空值写入和兼容性夹具问题。 | 最小修复并回归测试；PVT-07 第二轮通过，PVT-06 同一 Runtime Run 内修正后完成。 |
| 业务知识缺口 | PVT-02 客户归属要按项目 Owner；PVT-05 package 与托盘的业务定义；PVT-06 托盘组数量与单托数量计算；Skill 曾未加载。 | 基于源码补充 Mapping/Skill 并检查上下文加载。PVT-05/06 通过；PVT-02 范围问题仍未解决。 |
| 模型执行问题 | 已知 Mapping 时重复发现；精确匹配 Sunrise 返回 0 后才改用 `ilike`；PVT-09 多次空模型发现和脚本诊断。 | 错误可观察后，部分运行能自行修正；不据单次运行归纳为模型能力已稳定解决。 |

## 6. 调用成本与本地处理效率

- PVT-01：7 Responses / 6 FC，9,413 输入、582 输出 Token，37.736 秒。
- PVT-02 第九轮：6 / 16，52,038 / 3,047 Token，46.166 秒；第十轮 7 / 20，44,078 / 2,663 Token，53.466 秒。后者用户判范围部分失败。
- PVT-03 9 月轮：17 / 16，113,100 / 6,365 Token，97.438 秒；40 条范围获用户确认，但字段/排序未完整交付。
- PVT-04：第一轮 21 / 22，140,850 输入 Token、103.837 秒；第二轮 2 / 1，8,260 输入 Token、13.039 秒。两轮知识和调用路径不同，不能做单因素归因。
- PVT-05 正式轮：7 / 6，68,226 / 1,252 Token，36.512 秒；本地 674 行。
- PVT-06 正式轮：4 / 3，75,538 / 1,687 Token，22.519 秒；本地 51 行。
- PVT-08 Prototype-02：7 / 8，177,165 / 4,288 Token，55.901 秒；本地读取 1,528 行，脚本输出 285 行，成功脚本约 116 ms。
- PVT-09 第二轮：9 / 13，182,931 / 6,481 Token，79.163 秒；本地读取 4,005 行，脚本约 225 ms。
- PVT-10 四轮：15 / 11，65,549 输入、2,295 输出 Token；模型请求耗时合计 69.171 秒，跨四轮墙钟约 129.887 秒。

Local Result 避免完整记录集进入模型，但重复元数据探索、空发现、工具往返及失败后的修正仍会显著增加 Token 与耗时。当前证据没有统一费用数据，故不估算费用或汇总所有轮次的总 Token。

## 7. 架构建议

### 保留

- 当前用户权限下的 ORM 查询、完整分页和稳定排序。
- Agent Runtime、Thread/Message、Responses、Function Calling 及逐次诊断日志。
- 六套 Business Mapping 与任务相关 Business Skill。
- Header/Typed Row、本地结果引用、owner/run 隔离、TTL、资源登记和清理机制。
- `search_records` 的 sample/local 模式；`create_view` 的直接模型与临时结果集交付路径。
- 只处理本地结果集的 Python Worker；业务数据正确性由用户判断。

### 完善

- 解决 PVT-02 客户/项目归属判定与过滤范围问题。
- 让 Mapping/Skill 选择及实际加载状态可追溯，减少 Skill 未加载或上下文无关的情况。
- 继续提高字段发现和关联关系错误信息的准确性，区分字段、关联、排序、权限及技术错误。
- 统一保存每轮的运行日志、Token、耗时、用户任务、浏览器截图和验收状态；补齐 PVT-10 归档。
- 定义多轮修改时应重建还是更新已有查询资源。PVT-10 只证明新建视图的连续交付。

### 消减或不建设

- 已知模型时避免重复 `discover_models`，避免反复描述相同模型，以及不必要的业务样本回传。
- 不建设业务正确性 Oracle/验证器、任务规划器、独立报表引擎、复杂工作流或为每类数据操作各建一套协议。
- 不将单次模型失误转化成强制调用门禁。
- 在当前证据不足时，不扩大 Pivot、Graph、Excel/Office、MCP、多 Provider 或多 Agent 范围。

## 8. 正式 SRS 候选需求与优先级

| 优先级 | 候选项 | 依据 |
|---|---|---|
| P0 | 自然语言到原生 List View 的端到端交付；当前用户权限、完整分页、本地数据集、结果引用和可访问链接。 | CC-01/02 与 PVT-05/06/07。 |
| P0 | 临时结果集的用户隔离、只读访问、有效期、资源登记及清理。 | CC-01/02 测试和 PVT-05 技术检查。 |
| P0 | 完整业务行及 ID 列表留在 Odoo；返回 Schema、引用、计数和技术摘要。 | PVT-05 至 PVT-09 的 Local Result 链路。 |
| P1 | Mapping/Skill 相关性选择和加载证据；已知模型时允许直接使用，保留动态探索。 | PVT-01/02/05/10。 |
| P1 | 关联字段投影、计算列、多字段排序及准确工具错误反馈。 | CC-02、PVT-06/07。 |
| P1 | 多轮任务继承和修改查询定义，并明确资源是更新还是重建。 | PVT-10 证明连续会话可用，但没有原地修改证据。 |
| P1，需先验证 | Python Worker 输入/输出边界、隔离、超时和平台限制的正式部署要求。 | Prototype-01/02、PVT-08/09。 |
| 暂缓 | 历史库存分析的业务事实来源及支持边界。 | PVT-09 没有业务验收，历史库存重建口径未证实。 |
| 暂缓 | Pivot、Graph、Excel/Office 等交付方式。 | 不属当前已验收范围。 |

冻结的 SRS v0.5 仍包含扩展 `transform_result` 的多操作、Join/Union/聚合/日期运算方案；用户后来取消了原 CC-04/05 自定义数据处理协议，转为 Prototype-02 本地 Python 脚本路径。未来正式 SRS 应澄清这项设计决策；本报告不把 v0.5 所列全部候选能力视为已实现。

## 9. 已知限制与未完成事项

- PVT-02 的 Hoymiles 项目归属仍未通过业务验收。
- PVT-03 的到货日期和订单号次级排序没有完整实现。
- 直接模型 View 与 Local Result 投影能力不同；关联扇出路径不在 CC-02 投影能力范围内。
- 临时结果集逻辑列容量固定为 32 列。
- Python Worker 不持有 ORM Environment；macOS `sandbox-exec` 的资源限制和兼容性仍有平台限制，没有建设跨平台安全框架，也没有把原型验证等同于生产部署方案。
- PVT-09 的历史余额、入库日期和货龄结果未经用户核验。
- PVT-10 没有独立归档报告目录；证据目前来自 `/private/tmp/beesmart-pvt07-defect-fix-server.log`。
- 项目文档与证据当前在工作树中未跟踪；本报告没有提交 Git。

## 10. 代码、架构与证据索引

- [CC-01 实施历史](../../../docs/design/temporary-dataset-view-generator/IHR-CC-01.md)、[CC-01 测试记录](../../../docs/design/temporary-dataset-view-generator/ATR-CC-01.md)
- [CC-02 实施历史](../../../docs/design/temporary-dataset-view-generator/IHR-CC-02.md)、[CC-02 测试记录](../../../docs/design/temporary-dataset-view-generator/ATR-CC-02.md)
- [CC-03 最终验收](../../../docs/design/temporary-dataset-view-generator/09-FR-CC-03.md)
- [PVT-01 报告及执行证据](../PVT_20261204/PVT-01-Product-Archive-List/gpt-6-luna/report.md)
- [PVT-02 十轮汇总](../PVT_20261204/PVT-02-Hoymiles-Product-Archive/report.md)、[PVT-02 第十轮](../PVT_20261204/PVT-02-Hoymiles-Product-Archive/round-10-gpt-6-luna/report.md)
- [PVT-03 九月运行](../PVT_20261204/PVT-03-Inbound-Orders/round-02-2026-09-gpt-6-luna/report.md)
- [PVT-04 第二轮](../PVT_20261207/PVT-04-Outbound-Orders/gpt-6-luna/round-02/report.md)
- [PVT-05 正式验收](PVT-05-Current-Stock/gpt-6-luna/report.md)、[PVT-06 正式验收](PVT-06-Inbound-Order-Products/gpt-6-luna/cc03-run-01/report.md)
- [PVT-07 缺陷修复](PVT-07-Outbound-Order-Products/defect-fix-01/defect-fix-report.md)、[PVT-07 第二轮](PVT-07-Outbound-Order-Products/gpt-6-luna/cc03-run-02/report.md)
- [PVT-08 首轮失败](PVT-08-Monthly-Inbound-Outbound-Product-Stats/gpt-6-luna/cc03-run-01/report.md)、[Prototype-02/PVT-08 第二轮](PVT-08/Prototype-02-Round-2/execution-report.md)
- [PVT-09 第一轮](PVT-09-Historical-Stock-Aging/gpt-6-luna/round-01/report.md)、[第二轮](PVT-09-Historical-Stock-Aging/gpt-6-luna/round-02/report.md)
- [PVT 验证规范](../../../AGENTS.md)、[冻结 SRS v0.5](../../../docs/SRS-BeeSmart-Agent-v0.5.md)

PVT-10 原始 Odoo 服务日志位于 `/private/tmp/beesmart-pvt07-defect-fix-server.log`，目前不在项目证据目录中。

## 11. 总结

PVT 阶段证明 Agent 能够使用本地 ORM 结果集、计算加工及原生 List View 完成若干真实 ERP 任务；CC-01/02 组件测试、PVT-05/06/07 用户验收及 PVT-08 技术验收支撑了这项结论。它没有证明十项任务全部业务通过。PVT-02 与 PVT-09 尤其仍缺少可信的业务验收证据，PVT-10 也缺完整归档和业务判定。
