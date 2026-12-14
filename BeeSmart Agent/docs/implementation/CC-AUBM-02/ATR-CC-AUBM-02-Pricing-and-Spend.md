# ATR-CC-AUBM-02 — Pricing & Spend 验收与测试报告

| 属性 | 内容 |
|---|---|
| 日期 | 2026-12-14 |
| 范围 | 本地非生产 Odoo Docker；CC-AUBM-02 L1/L2 定向验证 |
| 状态 | Technical Delivery 验证通过；ATR-RUN-008 已由用户接受，CC 已关闭 |
| 代码基线 | `wd_agent` 版本 `18.0.1.0.36` |
| 最终执行 | [ATR-RUN-008 最终完整日志](evidence/ATR-RUN-008-Pricing-Spend-L1-L2-Final.log) |

## 1. 环境与调用边界

- 数据库：`odoo18e_llm`，仓库定义的本地非生产 Docker 环境。
- Odoo：`127.0.0.1:8070`；测试前 HTTP 200，测试完成恢复服务后 HTTP 200。
- 通过 `docker compose run --rm --no-deps odoo` 执行模块升级及测试；常驻 Odoo 在 one-shot 期间停止，退出处理恢复 `odoo` 服务。
- 测试只使用 Odoo 合成 Usage/价格夹具；未连接 Responses API、未调用真实模型、未访问 Provider Usage/Costs API。

## 2. 最终 L1/L2 结果

最终运行 `ATR-RUN-008` 启动 9 个 `TestWdAgentPricing` 用例，one-shot 模块升级/测试退出码为 0，没有测试失败或错误。完整 Odoo 日志和服务恢复记录见证据文件。

| 验收点 | 验证内容 | 结果 |
|---|---|---|
| 有效价格与历史版本 | 依据 Response 实际返回模型选价；新有效日优先；旧价格未被修改；价格记录拒绝编辑。 | PASS |
| 有效期结束日 | `valid_to` 当日仍生效；之后过期且不回退旧价格；新增未来版本选择正确。 | PASS |
| Amsterdam 时间 | UTC 跨本地日期与夏令时边界转换。 | PASS |
| Cached Input | 按 `Input - Cached Input` 和 Cached Input 分开计价，没有重复计算。 | PASS |
| 计算精度 | 逐 Response 精确十进制金额聚合；未先舍入到 USD 展示位数。 | PASS |
| partial 与补价 | 已知金额保留；缺价标记 `rate_missing`；补价追加新快照且旧快照不变。 | PASS |
| Usage 与费用故障隔离 | 注入费用计算异常后，Response Usage 仍持久化，错误按非阻断事件记录。 | PASS |
| Hosted CI 去重 | 同一 container 引用跨两个 Run 只收费一次；第二个 Response 即使报告的 CI 调用数为零，已观察到的重复引用仍标记 `duplicate_session`。 | PASS |
| 普通用户访问范围 | 测试用户只能查自己的费用快照，不能创建价格。 | PASS |
| Odoo 集成 | 新模型、ACL、Record Rules、Price Catalog List/Form、管理菜单随模块升级载入。 | PASS |

## 3. 执行历史与真实失败记录

| 证据 | 结果 | 分类 |
|---|---|---|
| [ATR-RUN-001](evidence/ATR-RUN-001-Pricing-Spend-L1-L2.log) | 7 个用例中 1 个 error，进程退出码 1。 | 测试辅助方法将 Response 摘要当作快照对象读取，产生 `KeyError: subtotal`；不是产品实现缺陷。完整失败记录保留。 |
| [ATR-RUN-002](evidence/ATR-RUN-002-Pricing-Spend-L1-L2-Corrected.log) | 修正测试索引后，7 个用例进程退出码 0。 | 测试夹具修正后的中间验证；后续版本检查继续进行。 |
| [ATR-RUN-003](evidence/ATR-RUN-003-Pricing-Spend-L1-L2-Final.log) | 8 个用例进程退出码 0。 | 增加非阻断故障用例后的中间验证；后续仍有权限字段审查。 |
| [ATR-RUN-004](evidence/ATR-RUN-004-Pricing-Spend-L1-L2-Final.log) | 8 个用例进程退出码 0。 | 价格目录手动补算入口集成后的中间验证；之后限制 Hosted CI claim 字段读取范围。 |
| [ATR-RUN-005](evidence/ATR-RUN-005-Pricing-Spend-L1-L2-Final.log) | 8 个用例进程退出码 0。 | 最后一次 ACL 字段权限复核后的中间验证。 |
| [ATR-RUN-006](evidence/ATR-RUN-006-Pricing-Spend-L1-L2-Final.log) | 8 个用例进程退出码 0。 | CI container evidence 独立于 call count 后的中间验证。 |
| [ATR-RUN-007](evidence/ATR-RUN-007-Pricing-Spend-L1-L2-Final.log) | 8 个用例进程退出码 0。 | 最终权限字段收敛后的中间验证。 |
| [ATR-RUN-008](evidence/ATR-RUN-008-Pricing-Spend-L1-L2-Final.log) | 9 个用例进程退出码 0；恢复 Odoo 后 HTTP 200。 | 最终源代码、价格有效期与 ACL 状态的验收证据。 |

## 4. 环境日志观察

各次 Odoo preload/shutdown 日志均出现 `Model column.filter.field.info has no table`；还包含现有 `worlddepot` `@api.model` 创建方法弃用告警。最终定向用例均启动并运行，最终进程退出码 0。未把这些环境日志归因于 CC-AUBM-02，也未扩大范围排查或更改无关模块。

最终执行后 `bee-smart-ipcc03-l2-odoo-1` 保持 Up，`127.0.0.1:8070/web/login` 返回 HTTP 200。

## 5. 未执行项目

- 没有真实模型/UI 业务 HVR；按冻结计划完整业务 HVR 归 CC-AUBM-03。
- 没有预算门禁、预算余额/提醒、Provider 对账或 Analytics 工作台测试；这些不属于 CC-AUBM-02。
- 没有 AWS、生产实例、8069 或其他环境操作。
