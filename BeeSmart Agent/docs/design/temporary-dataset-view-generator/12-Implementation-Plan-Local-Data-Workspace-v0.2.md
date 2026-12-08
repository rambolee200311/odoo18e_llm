# Implementation Plan：Local Data Workspace 组合变换

| 项目 | 内容 |
|---|---|
| 状态 | 已取消，不再实施（2026-12-08）；本文仅保留为历史方案 |
| 版本 | v0.2 |
| 基线 | SRS v0.5、总体技术方案 v0.2、TDD v0.2；均已批准并冻结 |
| 原计划最终验证 | PVT-08 第二轮；已由 Prototype-02 单独完成并关闭 |

## 取消决定（2026-12-08）

用户确认 Prototype-02 技术验收通过并正式关闭 PVT-08。原 CC-04、CC-05 中扩展 `transform_result` 的组合操作协议，以及日期计算、Union、Join、分组聚合等自定义数据处理协议不再实施。原计划中的 CC-06 不再执行；PVT-08 的完成依据为 Prototype-02 执行报告。SRS v0.5、TDD v0.2、架构方案及以下 CC 细节保留为历史设计记录，不表示仍有实施授权。

## 实施原则

- 继续使用既有 Header/Typed Row、Runtime、`search_records`、`transform_result`、`create_view` 和清理机制。
- 按 CC 分成可审查的最小增量；每个中间 CC 使用自动化组件测试及 Odoo 集成测试验收。
- 每个 `transform_result` 调用按 LLM 给出的操作序列执行，最终只创建一个结果集。
- 采用单一工作集线性顺序，不增加分支、命名中间集或依赖管理机制；Group 优先使用适用的 ORM `read_group/_read_group`，否则直接使用 Python 聚合，不建设优化器。
- 不设固定记录数上限，不把行值/ID 清单发给模型；不增加业务正确性门禁。
- 只有中间 CC 通过及实现授权后，最后一个集成 CC 才运行真实 PVT-08 第二轮。当前仅为计划，不运行 PVT。

## CC-04：组合操作骨架与日期/基础变换

**范围**

- 扩展 `transform_result` schema/dispatcher，增加 `input_refs` 和 ordered `operations` 模式；保留旧参数分支。
- 执行工作集、Schema 传递、顺序语义、一次最终 Header/Rows 原子物化及结构化错误。
- 将现有 filter、calculate、sort 接入多操作模式；添加日期派生/计算。
- 在现有 calculate 中加入显式 coalesce 和类型化常量列；未明确请求 coalesce 时保留 Null 传播。
- 不实施 Union、Join、Group/Aggregate。

**CC-04 自动化及集成验收**

1. 单操作/多操作按序、前序计算列被后续计算引用、输入不变；coalesce、类型化常量及默认 Null 传播符合 TDD。
2. N 步单次调用只新增一个 Header；中间没有 Result Set/Row 写入；失败 savepoint 清空最终半成品。
3. 日期 Date/Datetime、时区、DST、Null、IANA 错误符合 TDD；既有四则、filter、sort 兼容。
4. 超过单页的数据全部处理，无固定总行数限制；工具回包只有 ref/Schema/count/技术摘要。
5. 旧 `transform_result`、`search_records`、direct model View 与旧 `result_refs` 回归通过。

## CC-05：Union、Join 与分组聚合

**范围**

- 为同一 `transform_result` operation 数组增加 Union、inner/left/right/full equijoin、分组及 count/sum/min/max/avg 聚合。
- 原始 Typed Row 上适用的分组使用 ORM `read_group/_read_group`；包含前置变换或多源组合时使用 Python 聚合状态。
- 多源输入引用逐个校验 owner/run/company/TTL；最终仍只物化一个输出集。

**CC-05 自动化及集成验收**

1. Union 的 Schema 对齐、all/distinct、Null distinct 及类型错误。
2. 四类 Join、复合等值键、Null key 不匹配、重复键 N×M、Outer Null 补列及稳定顺序。
3. 分组 Null、全部聚合、空集/全 Null 规则、Integer 越界及 Float 精度。
4. 适用时调用 ORM `_read_group`，其他情况直接用 Python 聚合；无聚合优化器、原始 SQL或外部数据引擎。
5. 多输入跨 owner/run/company/TTL 被拒绝；错误和结果不泄露完整数据；失败时输入未改、输出已回滚。
6. 多操作的 Join/Union/Group/Calculate/Filter/Sort 组合验证按给定顺序运行且单次最终物化。

## CC-06：PVT-08 第二轮最终集成验证

**前置条件**

- CC-04 和 CC-05 的组件自动化及 Odoo 集成测试通过。
- 设计获评审通过，实施变更获授权；使用当前 `odoo18e_llm` 环境。

**执行条件**

- 使用 GPT-6 Luna、真实 Agent Runtime、现有 Mapping/Skill 和真实 Odoo UI/浏览器。
- 执行 PVT-08 第二轮原始用户任务，仅提交一次；不追加技术提示、不人工干预、不重试、不切换模型。
- 逐次保留 Responses 输入/输出、Token/缓存 Token、Function 名称/参数/结果、读写数据量摘要、模型/工具耗时及最终链接。
- 不将 PVT 记录集合或答案写为产品运行时核对逻辑；业务数据正确性由用户判断。

**CC-06 验收记录**

- 任务是否生成可直接打开的原生 List View；记录最终 Schema、显示列和排序技术定义。
- 记录 LLM 是否使用多个本地输入、日期处理、集合运算、分组聚合、计算及过滤；只依据实际调用链陈述。
- 记录结果量、函数调用数、Responses 请求数、Token、耗时、失败/结束原因。
- 用户检查业务结果后记录用户给出的最终判定；不得由 Runtime 自动 Oracle 判定 PASS。

## 完成与停止

CC-06 完成后输出 IHR/ATR（如项目流程要求）及 PVT-08 第二轮执行报告，等待用户评审。不自动进入 PVT-09，不自动创建后续 CC，不扩展 Pivot、Graph、Excel、Office 或独立报表能力。
