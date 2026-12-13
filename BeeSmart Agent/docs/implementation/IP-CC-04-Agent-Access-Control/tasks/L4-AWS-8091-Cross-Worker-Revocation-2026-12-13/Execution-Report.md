# AWS 8091 双 Worker Object/API 独立撤权 — 执行报告

日期：2026-12-13（Asia/Shanghai）  
状态：**PASS — L4 双 Worker 撤权及授权路径分离已验证**  
环境：AWS 非生产 Odoo 127.0.0.1:8091，数据库 odoo18e_llm，独立 venv /home/ubuntu/beesmart-cc03/venv-18.0.1.0.33，workers=2  
测试身份：UID 1343 CC04 TV User B，内部普通用户；无 base.group_system  
主/Worker PID：241215 / 241224 / 241226

## 执行结论

在同一 UID 1343 Agent Chat 对话（Thread 23398）中，分别执行 Object Read 撤权和 Business API 停用。GPT-6 Luna 真实 UI/Function 请求与服务端运行日志证明：

1. res.partner Agent Read 关闭时，两个 Worker 都拒绝直接 Object Access；期间 partner.lookup_address 仍分别在两个 Worker 成功调用。
2. partner.lookup_address Disabled 后，两个 Worker 都不再向模型暴露该 API Function；UID 1343 请求得到 API unavailable，Function 调用数为 0。
3. API Disabled 期间，Worker 241224 仍能执行 search_records 的直接 Object Access；UID 1343 的原生 Contacts 页面也可打开。Agent API Enabled 不影响普通 Odoo 路径。

已复用既通过的 Business API 注册、固定绑定、Schema、事务审计和本地 UI/LLM 验收；未重跑 Security TV01–TV08、Business API TV、PVT 或 CMR。

## 授权状态与清理

- partner.lookup_address 在正向控制期间临时 Enabled；完成后恢复为 Disabled。
- Object Access Rights res.partner 记录 ID 9 的 Read 在撤权阶段关闭；正向路径复核后恢复，以完成 API 独立撤权检查。
- 全部 L4 探针结束后，AWS 临时 Agent Read 记录 ID 6–9 已在 Odoo UI 设为 Active=False；原基线记录 ID 1–5 保持 Active。
- API 最终 Disabled。账号组、ACL 与 Record Rules 未变更；未修改产品代码、Mapping、Skill、Prompt 或模型策略。
- 未操作 8069；未要求用户再次登录或提供密码。

## 分项证据

| 检查 | 消息 / Run | Worker | 观察结果 |
|---|---|---:|---|
| Object Read 正向基线 | Message 240 / 3ada566754684a3d9d714a148aa6bddb | 241226 | search_records 完成；UI 返回可见记录数 1598 |
| Object Read 已撤销 | Message 250 / 03b9eb29cc214993b0a58b870d8eda6e | 241226 | search_records 被 AgentObjectAccessError 拒绝 |
| Object Read 探针未形成有效调用 | Message 252 / 5e3e6886b45843529b4e2b30e8f28d4f | 241224 | Function 调用数为 0，不计作允许或拒绝证据 |
| Object Read 已撤销 | Message 254 / 7f947a5562024ec5aef428524ef7ed18 | 241226 | 明确要求 search_records 后被 AgentObjectAccessError 拒绝 |
| Object Read 已撤销 | Message 256 / 0d4e30632a1141d2a1c8fb9f9051ce42 | 241224 | search_records 被 AgentObjectAccessError 拒绝 |
| Object Read 已撤销时 API 仍可用 | Message 248 / 5d43502c937c459ab047a6597c337ec6 | 241226 | business_api__partner_lookup_address 完成；合成不存在联系人返回 not found |
| Object Read 已撤销时 API 仍可用 | Message 258 / 48b4dbe31ed44b9cb1034061333869b0 | 241224 | 相同注册 Function 完成；合成不存在联系人返回 not found |
| API 已关闭时 Object 路径仍可用 | Message 262 / 6e74ccbf6ae0470fbdebdb95b69f650f | 241224 | API 未暴露；该请求调用 search_records 并完成，验证直接 Object 路径不依赖 API Enabled |
| API 已关闭 | Message 270 / Response resp_09d18583d2321712006b1df5a396e08190a26ae493c99c4443 | 241224 | API-only 探针返回 API unavailable；1 次 Responses、0 次 Function；输入/缓存输入/输出 5,447 / 5,350 / 16 tokens |
| API 已关闭 | Message 272 / Response resp_09d18583d2321712006b1df62ff8fc81909b84cf02b31effd3 | 241226 | 另一已登录标签的同一 API-only 探针返回 API unavailable；1 次 Responses、0 次 Function；输入/缓存输入/输出 5,538 / 5,444 / 6 tokens |

Message 264、266、268 也在 Worker 241224 观察到 API-only 拒绝；Message 270、272 是为补足跨 Worker 证据而在相同场景下的后续请求，没有改变测试场景。

上述 Response 使用模型均为 gpt-6-luna。无 API 参数或联系人资料返回；输入只使用合成标识 CC04-L4-NONMATCH-20261213-001。

## 调用链路分析

### 直接 Object Access

Agent Chat → GPT-6 Luna → search_records(res.partner) → Agent Object Read grant 检查 → 当前 Odoo 用户 ACL / Record Rules → ORM 查询

Object Read 撤销后，两个 Worker 都在查询前拒绝直接访问，异常为 AgentObjectAccessError。这说明 Object 授权状态在跨 Worker 请求上生效。

### Business API Access

Agent Chat → GPT-6 Luna → 已注册的 business_api__partner_lookup_address Function → Registry Enabled / 固定执行绑定 / 参数 Schema → API handler 使用当前用户 ORM → 返回约定的 not found 结果

Object Read 关闭时，API Function 在两个 Worker 均成功完成；API 处理不要求 res.partner Agent Object Read grant。

### API Disabled 与普通 Odoo 路径

Agent Chat → 可用 Function 列表不含 partner.lookup_address → Function 调用数 0 → API unavailable

普通 Odoo 用户 → 原生 Contacts Action 445 → Contacts 页面

API Disabled 后两个 Worker 都从可用 Function 中过滤该 API，模型没有机会调用固定 handler。与此同时，直接 Object 查询仍成功，普通 Contacts 页面也保持可用；专用 Agent API 开关未影响普通 Odoo 业务入口。

## 调用次数与效率

- Message 252 的模型没有实际调用 Function，因此不计为 Object Access 拒绝；随后使用明确的 search_records 指令取得 Message 254 和 256 的两个 Worker 拒绝证据。
- 首个 API Disabled 请求 Message 262 未禁止模型回退到直接 Object Access，模型使用 search_records 完成了请求。为隔离 API 撤权结论，之后的提示明确禁止 fallback。
- API-only 请求 Message 264、266、268、270 连续命中 PID 241224；这些重复请求没有增加 Worker 覆盖。随后从另一已登录标签发出同一探针，Message 272 命中 PID 241226 并完成所需跨 Worker 证据。没有创建新测试场景。
- 在 API Disabled 状态下 Function 调用数均为 0；后续重复请求只产生 Responses，不触发 API handler。

## 复用证据与范围边界

- TV-AGENT-ACCESS-CONTROL-01 TV01–TV08：复用用户已接受并归档的 PASS，不重跑。
- TV-BUSINESS-API-ACCESS-01 自动化与真实 UI/Function/LLM：复用已归档 PASS，不重跑。
- PVT-02/05/06/07/08 与 My CMR：按最新范围转入后续产品综合验收，不作为 CC-04 关闭条件；没有重跑模型。
- Action 1208 的技术交付失败、5 行异常结果集、UID 2 Administrator 身份偏差和调用链路记录不足，继续保留于 [PVT-08 独立核查报告](../PVT-08-Supplemental-2026-12-12/Execution-Report.md)，不被本 L4 结果覆盖。

## 最终验收

- Object Access 撤权跨 Worker：**PASS**
- Business API 在 Object Read 撤权期间跨 Worker 独立调用：**PASS**
- Business API Disabled 跨 Worker 拒绝：**PASS**
- API Disabled 不影响直接 Object Access / 普通 Odoo 路径：**PASS**
- AWS 临时授权清理：**PASS**

脱敏运行元数据见 [runtime-trace.jsonl](evidence/runtime-trace.jsonl)。
