# ATR-CC-AUBM-03 — Analytics, Budgets & Final HVR 验收报告

| 属性 | 内容 |
|---|---|
| 日期 | 2026-12-14 |
| 范围 | 本地非生产 Docker Odoo；CC-AUBM-03 L1/L2、真实运行链路集成与最终 HVR |
| 状态 | 已接受并关闭 2026-12-14；原始失败、成本更正及提醒偏差均保留 |
| 代码版本 | `wd_agent 18.0.1.0.39` |
| 最新定向运行 | [ATR-RUN-015](evidence/ATR-RUN-015-pricing-aubm-regression.log) |
| HVR 台账证据 | [真实任务 ledger extract](evidence/HVR-RUN-001-ledger-extract.json) |

## 1. 环境与验证边界

- 本地 Docker Odoo：`127.0.0.1:8070`，数据库 `odoo18e_llm`。
- 每次 one-shot 模块升级或测试前短暂停止常驻 Odoo，完成后恢复 8070；没有并行运行另一套 Odoo 服务。
- L1/L2 使用合成 Usage、价格、预算、用户与通知数据；HVR 唯一真实模型调用使用本地合成 CSV。
- 没有调用真实模型完成自动化用例；没有调用 Provider Usage/Costs API；没有操作 AWS、8091、8069 或生产数据库。

## 2. 最终 L1/L2 结果

[ATR-RUN-015 完整日志](evidence/ATR-RUN-015-pricing-aubm-regression.log) 进程退出码为 0，启动 18 个定向用例：7 个 `TestWdAgentAubm`、11 个 `TestWdAgentPricing`。未出现用例级 `FAIL` 或 `ERROR`。

| 验收点 | 结果 | 证据/说明 |
|---|---|---|
| 唯一最新快照和精确聚合 | PASS | 同一 Response 的历史代次保留，但 Analytics/Budget 只取 latest snapshot；Decimal 字符串聚合。 |
| 缓存 Token 防重复计费 | PASS | 新增非零 cache-write 与缺失 cache-write 定向用例；拆分总数不得超过 Input。 |
| 预算策略 | PASS | 无预算与未知费用不阻断；超额拒绝新任务；negative remaining 保留；管理员追加后正余额恢复。 |
| 提醒去重和阈值 | PASS | 每个用户/月/阈值唯一；80% 与 100% 单次发送；跨公司预算不重复通知。 |
| 历史补价归属 | PASS | 补算沿用原始 Response 消费月，过去月份不发实时提醒。 |
| 普通用户/管理员数据域 | PASS（ORM 与自动化）；UI 仅普通用户 | 普通用户跨用户筛选被拒绝、只读自己的 Run/Budget；`base.group_system` 管理员的 Analytics scope 为 `All users`。持久化权限核验见 [access scope evidence](evidence/HVR-RUN-001-access-scope.json)。 |
| OWL/ORM/原生视图集成 | PASS | 8070 UI 加载 Analytics；Usage、Spend、Budgets、Usage List、Native Graph、Native Pivot 可访问；刷新后显示修正费用与预算。 |
| 真实 Hosted CI Usage | PASS，费用 partial | 真实 Response 记录 3 次 CI 调用和 1 个唯一 container session；无已批准价格时保留 `rate_missing`。 |

## 3. 保留的运行历史

| 运行 | 结果 | 分类与处理 |
|---|---|---|
| [ATR-RUN-010](evidence/ATR-RUN-010-targeted-l1.log) | 7 个用例，1 个失败 | 隐私用例在本地 legacy `res_partner.autopost_bills` 非空约束上失败；修复仅限测试夹具默认值。原始失败保留。 |
| [ATR-RUN-011](evidence/ATR-RUN-011-targeted-l1.log) | 7 个用例，无用例失败 | 测试夹具修正后的中间验证。 |
| [ATR-RUN-012](evidence/ATR-RUN-012-full-l1.log) | 全套 136 个用例中 3 Fail、9 Error | 失败均在本 CC 范围外（Object Access、Knowledge Catalog、Local Script/Worker/View/Projection 等）。保留原始日志；没有扩大范围处理。 |
| [ATR-RUN-013](evidence/ATR-RUN-013-targeted-l1.log) | 7 个用例，4 个失败 | 用例将数据库中既有用户月消费误当成零；不代表产品行为退化。测试改为按基线差值断言，并固定 run_id 过滤。 |
| [ATR-RUN-014](evidence/ATR-RUN-014-targeted-l1.log) | 7 个 AUBM 用例，无失败 | 基线感知测试修正后通过。 |
| [ATR-RUN-015](evidence/ATR-RUN-015-pricing-aubm-regression.log) | 18 个定向用例，退出码 0 | 同时验证 AUBM 与新增 cache-write 拆分边界；无测试失败。 |

每次 Odoo preload/shutdown 仍出现环境既有 `Model column.filter.field.info has no table` 日志行及现有 `worlddepot` 装饰器弃用告警；它们不是本 CC 用例失败，没有修改无关代码。

## 3.1 用户关闭决定

用户于 2026-12-14 批准关闭 CC-AUBM-03，接受本报告的 18/18 定向测试结果和真实模型 HVR；同时接受并要求保留错误计价的原始快照、修正快照及已发送的历史提醒，接受 Hosted CI 目前为 `rate_missing`，不虚构费用。无需追加独立 HVR。Hosted CI 有效价格维护/历史补算、管理员实际 UI、ATR-RUN-012 全套 3 Fail / 9 Error 分类，以及历史 PVT/TV/HVR 产品级评审均转入 BeeSmart Agent v1.0 产品发布验收。

## 4. 实际 UI 结果

普通用户 `tv-private-skill-b` 在本地 8070 登录后读取 Analytics 页面。HVR Response 完成后，刷新页面可见：Tasks 1、Responses 1、Input 18,110、Cached Input 0、Output 441、Function Calls 0、Hosted CI calls/sessions `3 / 1`；Local Estimate `$0.002446975 USD`，费用状态 `Partial`、rate missing 1；月预算 limit `$0.014108875`、known consumed `$0.002446975`、remaining `$0.0116619`。图表总额也为 `$0.002446975`。UI 操作状态详见 [HVR](HVR-CC-AUBM-03.md)。

管理员价格和预算建立/调整由本地 ORM shell 在 `base.group_system` 管理员身份下执行并核对持久化记录；另以管理员身份调用 Analytics ORM 并读取全体 Usage/Budget 记录。普通用户 UI 显示本人范围。管理员独立登录后的跨用户 OWL UI 未验证，不将此项写成 UI 证据。

## 5. 成本计算发现和修正记录

真实 Response 记录 `input_tokens=18110`、`cached_tokens=0`、`cache_write_tokens=16619`。OpenAI 文档明确 Input 分类应拆成普通、缓存读取及缓存写入；最初实现把 18,110 全算普通输入，又把 16,619 Cache Write 另计，产生错误 Generation 2 `$0.004108875`。按官方 GPT-6 Luna Standard 价格校正后：

| 分项 | 数量 | 单价 | 本地费用 |
|---|---:|---:|---:|
| Uncached Input | 1,491 | `$0.10 / 1M` | `$0.0001491` |
| Cached Input | 0 | `$0.01 / 1M` | `$0` |
| 30m Cache Write | 16,619 | `$0.125 / 1M` | `$0.002077375` |
| Output | 441 | `$0.50 / 1M` | `$0.0002205` |
| Hosted CI Session | 1 | 目录缺价 | `rate_missing` |
| **已知费用小计** | | | **`$0.002446975`，partial** |

最新 Generation 3 (`calculation_correction`) 已在不覆盖旧快照的前提下更正 Run 汇总、Analytics 和预算消费。普通用户页面复核通过。错误 Generation 2 和已发送的 80%/100% 告警均保留；告警没有撤回。此历史偏差是本次 HVR 的重要限制，不隐去、不重写。

## 6. 未验证和不在范围内

- 未执行 Provider Usage/Costs 实际对账；Hosted CI 费用保持 `rate_missing`，不虚构金额。
- 管理员独立 UI 登录/全流程点击未执行；管理员读写通过系统管理员身份 ORM 和安全测试覆盖。
- 不修复 ATR-RUN-012 的非本 CC 历史问题；不重复完整套件。
- 用户业务接受及 false alert 对产品运营的可接受性由用户决定。

