# IP-CC-04 Agent Access Control 最终验收报告

日期：2026-12-13（Asia/Shanghai）  
范围基线：冻结的 IP-CC-04 Security TV v1.1 及用户最近确认的收敛范围  
总体状态：**CLOSED — 用户已于 2026-12-13 批准最终验收并正式关闭 CC-04**

## 验收结论

| 维度 | 状态 | 判定 |
|---|---|---|
| Security | **PASS** | 已接受的 TV01–TV08 与 Business API 授权路径分离证据复用；AWS 8091 双 Worker L4 Object/API 独立撤权通过。 |
| Technical Delivery | **PASS（CC-04 范围内）** | Security UI/Function/LLM、授权路径分离及 AWS L4 调用链路均有可审计证据；AWS 临时授权已恢复。 |
| Business Acceptance | **DEFERRED** | PVT-02/05/06/07、PVT-08 与 My CMR 归入后续产品综合回归，不作为本 CC-04 关闭条件；本报告不宣称这些任务业务结果通过。 |
| CC-04 | **CLOSED** | 用户已批准最终验收并正式关闭。 |

## Security 验收

### 已复用的通过证据

- TV-AGENT-ACCESS-CONTROL-01 TV01–TV08：用户已阶段性验收通过并正式关闭；不重复执行。
- Business API 授权路径分离定向自动化及真实 UI/Function/LLM 自主调用：已通过并归档；不重复执行。
- Object Access 与 Business API Access 是两条独立授权路径：直接数据读取受 Agent Object Access、当前用户 Odoo ACL 与 Record Rules 约束；已注册 Business API 按 API Enabled、固定执行绑定及参数 Schema 检查，不要求同模型 Agent CRUD 授权。

### AWS 8091 双 Worker L4

UID 1343 CC04 TV User B 在同一 Agent Chat Thread 23398 中执行 L4。AWS Odoo 配置为 workers=2，实际 HTTP Worker PID 为 241224 与 241226。

- res.partner Object Read 撤销后，search_records 在 PID 241224 和 241226 均返回 AgentObjectAccessError。
- Object Read 撤销期间，partner.lookup_address 在两个 Worker 均成功完成。查询只使用合成联系人标识，并返回 not found；没有返回真实联系人资料。
- partner.lookup_address Disabled 后，API-only 请求在两个 Worker 均返回 API unavailable；对应 Runtime Function 调用数为 0，API Function 不再提供给模型。
- API Disabled 后，PID 241224 的直接 search_records 仍可完成；UID 1343 的普通 Contacts 页面也可打开，证明 Agent API Enabled 不控制普通 Odoo 入口。
- 测试结束后 API Enabled 为关闭状态；临时 Agent Read 记录 ID 6–9 已设为 Active=False；基线记录 ID 1–5 保持 Active。

完整逐项消息、Worker、Run/Response、Token 与调用链路见 [AWS 8091 L4 独立执行报告](tasks/L4-AWS-8091-Cross-Worker-Revocation-2026-12-13/Execution-Report.md)。

## Technical Delivery 与历史问题

- 已完成的授权路径分离实现、定向自动化、真实 Business API UI/Function/LLM 测试及 L4 调用链路均沿用已有证据或见上述独立报告。
- PVT-08 Action 1208 的技术交付失败保持原样：结果集 671 只有 5 行异常字段片段、数量均为 0，Action 页面无法打开；本次运行身份为 UID 2 Administrator，不构成普通用户或 L4 证据。调用链路证据不完整。详见 [Action 1208 独立核查报告](tasks/PVT-08-Supplemental-2026-12-12/Execution-Report.md)。
- Action 1208 输出异常转入后续产品综合回归，不重跑模型，不阻止本次收敛后的 CC-04 关闭。
- 历史回归失败分类已留档：[分类报告](history-failure-classification.md)。原 104 项回归的失败记录不覆盖、不改写。

## Business Acceptance 范围

PVT-02/05/06/07/08 和 My CMR 的真实任务状态及历史报告均保留。按最新范围，它们转入后续产品综合回归；本轮没有重跑这些任务，也没有对待确认的业务数据作新的通过判定。

历史执行报告仍记录 PVT-02 的部分结果、PVT-05/06/07 的技术交付与业务待确认、My CMR 的 XLSX 技术交付与业务待确认，以及 Action 1208 的异常结果。上述状态不因本次 Security L4 通过而被改写。

## 执行边界与环境恢复

- 未修改产品代码、Mapping、Skill、Prompt、模型策略或运行时门禁。
- 未新增架构组件；未重跑任何已通过的 Security TV 或 Business API TV。
- 未重跑 PVT/CMR；仅为获得 Worker 241226 的 API Disabled 证据，在同一 L4 场景和同一测试对话补做一次相同探针。
- AWS 8091 的临时 Object Read 权限已停用，Business API Enabled 保持关闭；未操作 8069。
- 未要求用户重复登录或提供密码。

## 正式关闭记录

用户于 2026-12-13 批准本最终验收报告，并正式关闭 CC-04。PVT/CMR 未完成回归、Action 1208 输出异常及历史测试失败均转入后续产品综合验收，原执行记录保持不变。

## 关联记录

- [冻结验收契约 v1.1](../../design/IP-CC-04-Agent-Access-Control-Final-Integration-and-Security-TV-v1.1.md)
- [Agent Access Control 执行报告](Execution-Report.md)
- [ATR 验收追溯记录](ATR.md)
- [TV01–TV08 归档关闭记录](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-AGENT-ACCESS-CONTROL-01/Acceptance-Closure.md)
- [Business API 授权路径分离报告](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-BUSINESS-API-ACCESS-01/authorization-path-separation-report.md)
- [Business API 真实 UI/Function/LLM 验收报告](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-BUSINESS-API-ACCESS-01/real-ui-function-llm-acceptance-2026-12-12.md)
