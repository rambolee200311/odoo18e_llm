# SPK-M4-AGGREGATION-01：公式与聚合输出验证

| 项目 | 内容 |
|---|---|
| 状态 | 验证契约方向已取得证据；产品集成与支持范围 OPEN |
| 环境 | 开发库 odoo18e_llm；既有 OpenAI GPT-5.6 Luna / Hosted Code Interpreter E02 输出；合成数据 |
| 证据 | evidence/spikes/aggregation_e02_artifact_inspection_20261118.json、aggregation_e02_orm_recalculation_20261118.json、aggregation_formula_recalc_20261118.json；M4_Targeted_TV_Execution_Report_v0.1.md §E02 |

## 1. 问题与当前边界

现有 [export_verification.py](../../../office_engine_m3/services/export_verification.py#L69-L173) 使用 openpyxl 读取 XLSX。record_projection 要求计划明细工作表包含唯一 __office_record_id、关系表包含父 ID、行和值与已收集源记录相符，并拒绝任何公式单元格。对于 grouped_aggregate 或 semantic_transform，当前实现只检查 XLSX 可读性与工作表存在，返回 identity_verified=None；它没有验证分组键、聚合值、公式引用或输出范围。

E02 三次真实 Provider / Hosted CI 运行均失败关闭，没有 Candidate，也没有 Accept / Finalize。缺口在验证契约无法表达“明细投影 + 汇总公式”的混合工作簿，不代表当前公式的业务结果已不正确。

## 2. 实际产物、源记录与独立 Oracle

从失败版本 468–470 的附件只读读取原始输出，SHA 与 M4 TV 报告一致：

| 版本 | 附件 SHA-256 | 明细身份 | 汇总公式 | 原附件缓存公式值 |
|---|---|---:|---:|---|
| 468 / A | 283963de09ae55a54f2ecefe9554188fa2a3b8464e399dc37c4468a46eacd2ee | 6 个唯一产品 ID 5117–5122 | 4 个 COUNTIF/SUM 公式 | 0 |
| 469 / B | b704d060edec072b425240e08bdf26ce4b4401c4d4b19584eae6ec10ed092db1 | 6 个唯一产品 ID 5123–5128 | 4 个 COUNTIF/SUM 公式；COUNTIF 覆盖到第 1,048,576 行 | 0 |
| 470 / C | cc10e26eaae1d355968723b09bcc0d4e9787b5823ab351450bbd2cccc598c1b6 | 明细 6 个唯一产品 ID 5129–5134；汇总行另带辅助 ID | 4 个 COUNTIF/SUM 公式 | 0 |

使用 Odoo ORM 只读核对 product.template 的这 18 条合成源记录，均已停用。独立 Oracle 按类别统计为：

- A：1 / 2 / 3，合计 6。
- B：3 / 1 / 2，合计 6。
- C：2 / 3 / 1，合计 6。

原 Provider 输出的汇总工作表各公式缓存均为 null；因此单靠 openpyxl 读取原附件不能得到数值结果，也不能仅凭公式文本声明计算正确。

随后在临时目录复制三份原始 Hosted CI 输出，对副本使用 LibreOffice headless 重算，再用 openpyxl data_only 读取缓存值。三份副本分别得到 1/2/3、3/1/2、2/3/1 和合计 6，与独立 ORM Oracle 一致。原始附件、失败版本、SHA、Candidate / Current 状态均未更改。重算实验仅证明所测 COUNTIF / SUM 公式可通过该校验路径取得可比较结果；不证明 LibreOffice 与所有 Excel 函数、外部链接或复杂公式等价。

本轮使用已有 E02 的明细 + 汇总输出；没有另行生成纯聚合 Hosted CI 文件。因此纯聚合输出的验收契约是基于 source receipt 与独立 Oracle 的设计建议，尚未通过 Provider 集成验证。

## 3. 比较的验证方式

| 方式 | 能验证 | 限制 |
|---|---|---|
| 只检查公式文本 | 工作簿含公式、引用结构可读 | 不能证明公式计算值正确；缺少缓存时没有输出值 |
| 要求 Provider 返回计算缓存 | 可从原始文件只读比较结果 | E02 三份输出都没有缓存；缓存值也可能过期，仍须对照 Oracle |
| 校验副本重算 + 独立 Oracle | 可验证受支持公式在所选计算器下的实际值，同时保留原附件 SHA | 需限制支持的公式/函数；不同引擎语义、外链、宏、易变公式仍可能有差异 |
| 本地重算后替换 Candidate 文件 | 可交付重算副本 | 会改变 Provider 输出与 Candidate SHA，也把本地程序带入文件改写；本轮不推荐 |

## 4. 推荐的任务适配契约

建议 TDD 采用“明细完整性”和“汇总业务正确性”两个独立检查面，而不是要求每个工作表都采用明细行身份列，也不是放宽已核验的明细要求。

### 4.1 明细 + 汇总工作簿

- 明细/关系投影表继续逐记录核对源 ID、唯一性、行数、选择字段值及父子关系；公式不能替代明细源值。
- 汇总表按 Agent 对用户目标的可观察输出规划定义分组键及聚合指标。测试/验证器从 Collector receipt 和已授权源集计算独立预期值，比较输出分组键和结果。
- 汇总行不要求伪装成 Odoo 源记录，也不强制添加 __office_record_id；若输出带额外辅助身份列，不得误认作聚合行的源记录身份。
- 对公式型汇总，优先读原文件公式和缓存值；缓存缺失或过期时，只在隔离副本中用经批准的通用计算器重算，再把结果与独立 Oracle 比较。验证器不修改、替换或生成交付工作簿内容。

### 4.2 纯聚合输出

- 输出工作簿不必包含逐行源记录 ID；源集完整性由 Collector 的 count、身份摘要、关联摘要、数据交接摘要和采集窗口证明。
- 对可客观表达的聚合，验证器使用已收集的授权数据按指定分组键与基础聚合操作独立求值，并比较 XLSX 的分组键/结果。
- 若任务是复杂语义计算，或无法以独立方式确定公式/计算边界，标为未充分验证；Agent 不得宣称结果已完全验证。不得用模型自评代替独立 Oracle，也不得静默把结果认作完整交付。

### 4.3 计算器边界

LibreOffice Spike 是验证可行性的证据，不授权把它部署为 Office Writer 或产品计算引擎。若实施选择验证副本重算，需先确定公式兼容子集、沙箱资源限制、外链/宏禁用、引擎版本及与 Hosted CI/Excel 的一致性测试。不支持或有差异的公式按验证失败/未验证处理。只读验证器不得为通过任务而更写 Candidate 文件或改变其 SHA。

## 5. 建议与未决事项

建议采用“Collector receipt + 输出类型契约 + 独立 Oracle + 原件 SHA 保留”的总体验证边界；明细表严格身份校验、汇总表任务适配核验。生成仍由 LLM + Hosted Code Interpreter 通过 M2 Route B 完成；不新增本地 Excel Writer、报表生成器或复杂业务计算服务。

尚未决定：
1. v1 支持的聚合算子、公式语法与输出层级。
2. 缓存缺失时最终采用经验证的副本重算器，还是要求 Hosted CI 提供有效缓存并对缺缓存结果 fail-closed。
3. 公式缓存与实际目标 Excel 客户端的语义一致性门槛。
4. 分组/公式验证计划由 Agent 哪些结构化可观察信息表达；不能增加模型专用配置或把隐藏思维链当依据。

本 Spike 解决的是验证路径可行性，不代表 E02 已通过、失败版本可 Accept 或产品已支持公式聚合。

