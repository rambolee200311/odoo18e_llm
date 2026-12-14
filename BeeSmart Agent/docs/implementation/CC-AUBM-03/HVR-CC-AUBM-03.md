# HVR-CC-AUBM-03 — Analytics, Budgets & 完整业务验收

| 属性 | 内容 |
|---|---|
| 状态 | 已执行；2026-12-14 用户接受结果及所列限制并批准关闭 |
| 执行日期 | 2026-12-14 |
| 环境 | 本地 Docker Odoo 8070；数据库 `odoo18e_llm` |
| 相关报告 | [ATR](ATR-CC-AUBM-03.md)、[IHR](IHR-CC-AUBM-03.md)、[真实模型任务报告](HVR-Real-Model-Task-01.md) |

## 1. 准备与数据

- 以本地已登录普通内部用户 `tv-private-skill-b` 在 UI 操作。该账号查看的是自身范围；没有临时授予权限组。
- 通过现有系统管理员路径维护 GPT-6 Luna 的有效价格并创建/调整测试用户的 2026-12 月预算。管理员操作由本地 ORM shell 完成；不声称已用管理员独立浏览器会话验证 UI。
- 结束核对时，普通用户 `tv-private-skill-b` 的 Analytics scope 为 `My data`，可读 1 条自己的 Usage Run/1 条 Budget；跨用户筛选被拒绝。现有系统管理员 `info.nl@panexwd.eu` 持有 `base.group_system`，Analytics scope 为 `All users`，可读 12 条 Usage Run、1 条 Budget 和 38 个用户筛选项。完整只读结果见 [access scope evidence](evidence/HVR-RUN-001-access-scope.json)。
- 为验证真实 Hosted Code Interpreter，使用 [合成 CSV](evidence/aubm_synthetic_ci.csv)：三行数字值 `1.25`、`2.50`、`2.25`；无客户数据。
- 只有一个真实模型任务，无重试、无切换模型。每项 L1/L2 测试不调用模型。

## 2. 普通用户：真实 Runtime 到 Usage/Spend

用户从 UI 在新 Thread 中请求 Code Interpreter 读取 CSV 并返回行数和数值合计。GPT-6 Luna 返回已完成响应；模型给出 3 行、合计 6.00。完整 Responses/Tool/Token/缓存/成本调用链见[独立任务报告](HVR-Real-Model-Task-01.md)。

| HVR 检查 | 结果 | 实际证据 |
|---|---|---|
| Thread、Message、Run、Response 持久化 | PASS | Thread 36774、Message 1436、Run record 196 / `560a46fb31724852aa944371699fc007`、Response record 208。 |
| 任务状态、Usage 完整度 | PASS | Run/Response 均为 `completed`；usage_status 为 `complete`；一条 Responses。 |
| Hosted CI 用量采集及容器去重 | PASS | 3 次 Hosted CI tool calls、1 个 container session；记录 SHA-256 claim，原始 ref 未放入报告。 |
| 用量到 OWL Analytics | PASS | 普通用户刷新后 UI 显示 Requests、Token、CI、运行耗时和筛选结果。 |
| 精确已知费用 | PASS（Known subtotal） | 最新快照 `$0.002446975 USD`；Analytics 图表、Run 和 Budget 使用相同精确数值。 |
| 总费用完整 | **PARTIAL** | Hosted CI session 缺有效价格，保留 `rate_missing`，不按 3 次调用推算费用。 |
| 原生视图 | PASS | Usage List、Native Graph、Native Pivot、Usage/Spend/Budgets 页面入口已在 8070 普通用户会话验证；费用详情可见。 |

## 3. 管理员与预算操作

- Odoo 系统管理员建立当前月预算，额度起始值 `$0.004108875`（当时读取的 Generation 2 小计），用于命中已知消费等于额度时的暂停检查。
- 本地系统管理员身份调用预算提交检查，已知消费达到额度时得到 `BudgetSubmissionBlocked`；其后追加 `$0.01`，余额大于零时检查放行。
- 更正费用后，预算初始额度和追加历史按不可变规则保留；现额度 `$0.014108875`，修正已知消费 `$0.002446975`，剩余 `$0.0116619`。因此 Gate 结果符合 PD-AUBM-01。
- L1 自动化覆盖 80%/100% 唯一提醒、阈值和历史补价月份；ACL 测试覆盖普通用户不能查看他人范围。系统管理员全局查看/写入通过 Odoo ORM 权限路径核验。
- 管理员独立浏览器 UI 登录没有执行；这是当前 HVR 的 UI 范围限制，相关管理操作仅有系统管理员 ORM 证据。

## 4. 费用更正及提醒偏差

官方 Responses Usage 显示 `input_tokens=18,110`、`cached_tokens=0`、`cache_write_tokens=16,619`。Generation 2 错把完整 Input 记为 uncached，又叠加 cache-write，故错误小计 `$0.004108875`。在同一 CC 的精确 Spend 集成审查中修正为 `uncached=1,491`、cache-write `16,619`，用不可变 Generation 3 覆盖最新引用，得到 `$0.002446975`。旧快照未修改且 Analytics/预算只汇总最新 Generation 一次。

预算建立时的旧小计跨过 80% 和 100%，两条站内告警在 `2026-12-14 03:41:49 UTC` 已送达。更正后消费低于两个阈值。由于告警是审计记录且每月每阈值只允许一次，已发通知保留，未撤回；重新计算没有发送重复提醒。该告警历史是已知业务偏差，需由用户决定其接受性。

## 5. 结果分项

| 验收维度 | 状态 | 说明 |
|---|---|---|
| Security | **PASS（自动化及普通用户 UI 范围）** | 本人范围在真实普通用户会话显示；非本人过滤由自动化验证拒绝；系统管理员复用 `base.group_system`。管理员独立 UI 未验证。 |
| Technical Delivery | **PASS** | 模块 `18.0.1.0.39`；最新 18 个定向测试退出码 0；端到端 Usage/费用/预算记录和 OWL UI 已核对。 |
| Usage/Cost Accuracy | **PASS（已知分项）/ PARTIAL（总费用）** | 模型费用精确；Hosted CI 费用为 `rate_missing`；更正历史及告警偏差如实保留。 |
| Business Acceptance | **ACCEPTED WITH LIMITATIONS** | 用户接受真实 HVR、Hosted CI `rate_missing`、历史错误费用快照及已送达的 80%/100% 通知记录，并批准关闭。 |

用户批准关闭 CC-AUBM-03 后，不追加 HVR。Hosted CI 有效价格及补算、管理员 UI、全量回归 3 Fail / 9 Error 分类、历史 PVT/TV/HVR 产品级评审转入 BeeSmart Agent v1.0 产品发布验收；不改变本次执行记录与 HVR 结果。

