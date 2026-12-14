# IHR-CC-AUBM-02 — Pricing & Spend 实施历史报告

| 属性 | 内容 |
|---|---|
| CC | CC-AUBM-02 Pricing & Spend |
| 日期 | 2026-12-14 |
| 状态 | 实施完成；CC-AUBM-02 已于 2026-12-14 批准关闭 |
| 决策依据 | [已批准产品决策记录](Decision-Record.md) |
| 验证依据 | [ATR](ATR-CC-AUBM-02-Pricing-and-Spend.md) |

## 1. 实施结果

在现有 `wd_agent` Usage Ledger 内实现本地逐 Response 计价及费用留痕。逐 Response Usage、任务事务和费用计算继续由既有独立游标台账承载；没有新增 Runtime 服务、队列或计费引擎。模块版本更新为 `18.0.1.0.36`。

## 2. 交付内容

- **有效价格目录：** 新增 `wd.agent.price`。按 Provider、实际模型/工具、计价条件、Usage 指标、USD 单价、单位除数和有效日维护价格版本；记录来源、核价时间、核价人及版本序号。价格版本不能编辑或删除，新 `valid_from` 版本只追加并按生效日取代旧版本；未录入任何未经核实的实际价格。
- **管理员维护：** Price Catalog 使用现有 `base.group_system`。普通内部用户可读价格，但不能创建；系统管理员可新增版本。目录表单提供手动“Recalculate Missing Rates”操作，不增加权限组、爬价服务或 Cron。
- **费用证据：** 新增逐 Response `wd.agent.usage.cost.snapshot` 与 `wd.agent.usage.cost.line`。请求开始先写 pending 快照，Response 完成后追加计算代次；快照和费用行只追加、不修改。每条已计价行复制费率、版本、数量、来源、有效日和精确金额，后续价格补录不会改写旧快照。
- **USD 与精度：** 用 Python `Decimal` 计算，精确十进制字符串是金额及汇总的权威值；浮点字段只作为视图/查询投影。逐 Response 不按美元展示位数舍入后再汇总。没有汇率转换。
- **日期口径：** 将 Odoo UTC Response 时间转换为 `Europe/Amsterdam` 日期后选价；数据库时间仍按 Odoo UTC 规范存储。价格有效起止日均按包含边界处理；较新生效版本优先，过期价格不会回退到更旧版本。
- **Token 费用：** Input 从 Cached Input 中拆分为 uncached 与 cached 两行，不对完整 Input 再加收 Cached Input。Cache Write 与 Output 分别处理。Function Calls 仅保留既有 Usage 统计，不按调用数收费。
- **Hosted CI：** 仅对实际观察到的 container 引用计一次 session 费用。新增数据库唯一键 `(provider, container_ref_sha256)` 跨 Run 去重，首个持久化的 Response 负责该 session 费用；复用引用产生 `duplicate_session` 零费用行。没有引用或费率时保留 pending/rate_missing。
- **部分费用和补价：** 已知费用继续累加到 Run 已知小计；未知 Usage 标 `pending_usage`，缺价标 `rate_missing`，费用完整度单独标记。管理员补录适用历史价格后可以手动追加重算代次，旧缺价快照保留。费用持久化失败只在现有 ledger 写入边界内记录诊断，不回滚已取得的 Usage，也不影响 Agent 任务。
- **数据访问：** Cost Snapshot/Line 复用既有 Usage Run 所有者 Record Rule；Hosted CI claim 细节仅系统管理员字段可读；价格维护沿用现有管理员组。

## 3. 执行范围

符合获批的 PD-AUBM-02/03/04/05。没有实现预算金额、预算门禁或提醒；没有实现 Provider Usage/Costs 对账或 Analytics 工作台；没有改动模型路由、Prompt、业务 Mapping、Skill 或 Agent Security 授权路径；未调用真实模型。

## 4. 主要文件

- [Pricing 模型和计算服务](../../../wd_agent/models/pricing.py)
- [Usage Ledger 接线](../../../wd_agent/models/usage_ledger.py)
- [价格目录视图](../../../wd_agent/views/pricing_views.xml)
- [ACL](../../../wd_agent/security/ir.model.access.csv) 与 [Record Rules](../../../wd_agent/security/wd_agent_rules.xml)
- [定向自动化测试](../../../wd_agent/tests/test_pricing_spend.py)
- [产品决策记录](Decision-Record.md)

## 5. 数据库与环境

在获批的本地非生产 Docker Odoo 数据库 `odoo18e_llm` 升级 `wd_agent` 并执行定向测试。升级创建 CC-AUBM-02 新增模型/字段和价格目录视图。测试价格、Usage Run、Response、费用快照及 CI claim 均由用例清理；没有添加生产价目。

测试前后本地 Odoo `127.0.0.1:8070` 均可访问；最终确认容器运行且登录路由返回 HTTP 200。AWS、8069 及其他数据库均未操作。

## 6. 实施历史与偏差

- 首轮自动化运行的 7 个用例中，6 个完成，1 个因测试辅助方法错误读取了 `subtotal` 字段层级而报 `KeyError`。修正测试读取路径后重跑通过。错误不涉及产品代码，首轮原始日志保留在 ATR-RUN-001。
- 后续测试发现并修正了价格新版本不应回写旧版本有效期的实现偏差，最终版本采用纯追加历史；最终版本的定向测试和数据库升级结果见 ATR-RUN-005。
- Odoo 测试日志出现 `Model column.filter.field.info has no table` 环境级日志行及现有 `worlddepot` API 装饰器弃用告警；定向测试仍以退出码 0 完成。没有将这些日志归因到 CC-AUBM-02，也未修改无关代码。
