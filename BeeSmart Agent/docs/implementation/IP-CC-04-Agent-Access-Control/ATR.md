# IP-CC-04 ATR — 验收追溯记录（最终）
日期：2026-12-11；最终增补：2026-12-13（Asia/Shanghai）
总体状态：**CLOSED（用户于 2026-12-13 批准）**。Security PASS；Technical Delivery PASS（批准的 CC-04 范围内）；Business Acceptance DEFERRED。

## 当前 CC-04 范围与最终状态（2026-12-13）

复用用户已接受的 TV01–TV08、Business API 授权路径分离自动化及真实 UI/Function/LLM 调用证据。其余 PVT 与 My CMR 回归按最新范围转入后续产品综合验收，不作为本 CC-04 关闭条件；没有重跑 PVT/CMR。

PVT-08 Action 1208 只读核查失败：页面提示 Agent view resource unavailable；结果集 671 有 5 行异常字段片段且数量均为 0，与历史 Action 1204 / 结果集 667 的 285 行不符。线程由 UID 2 Administrator 执行，身份偏差保留；不作为普通用户权限或 L4 证据。该技术交付异常转入后续产品综合回归。详见 [Action 1208 独立核查报告](tasks/PVT-08-Supplemental-2026-12-12/Execution-Report.md)。

AWS 8091 双 Worker L4 已由 UID 1343 CC04 TV User B（普通内部用户、无 system/settings 组）在同一 Thread 23398 完成。Worker PID 241224 与 241226 均被实际覆盖。Object Read 撤权在两个 Worker 均拒绝；Object Read 关闭期间 Business API 在两个 Worker 均成功；API Disabled 后两个 Worker 均不再暴露 API Function 并返回 API unavailable。API Disabled 后直接 Object Access 和普通 Contacts 页面仍可用。临时 AWS Agent grants 已清理。逐项追溯见 [L4 独立执行报告](tasks/L4-AWS-8091-Cross-Worker-Revocation-2026-12-13/Execution-Report.md)。

| 验收项 | 最终状态 | 证据 |
|---|---|---|
| TV-AGENT-ACCESS-CONTROL-01 TV01–TV08 | PASS — CLOSED | 用户已确认并归档，不重复执行 |
| Business API 授权路径分离自动化 | PASS | 14 项定向测试与既有证据归档 |
| Business API 真实 UI/Function/LLM | PASS | 合成联系人调用成功；API Disabled 状态已恢复 |
| AWS 8091 跨 Worker Object/API 独立撤权 | PASS | 两 Worker 的 Object 拒绝、API 独立调用及 API Disabled 拒绝均有实测记录 |
| PVT-02/05/06/07/08、My CMR | DEFERRED | 保留真实执行状态和历史证据，移交后续产品综合回归 |
| Action 1208 输出异常 | TECHNICAL FAILURE — DEFERRED | 保留 Action、结果集、Administrator 身份偏差及链路证据不足记录；不重跑 |
| 历史回归失败分类 | CLASSIFIED | 原回归失败记录保留，详见 history-failure-classification.md |
| Security | PASS | 已通过 TV 与 AWS L4 证据 |
| Technical Delivery | PASS（CC-04 范围内） | Action 1208 失败单独保留并移交后续综合回归，不作为本收敛范围关闭门槛 |
| Business Acceptance | DEFERRED | 本轮不对转入后续综合回归的业务结果作新通过判定 |
| CC-04 | CLOSED | 用户已批准最终报告；PVT/CMR 与 Action 1208 异常移交后续产品综合验收 |

没有修改产品代码、ACL、Record Rules、Mapping、Skill、Prompt 或模型策略；未新增运行时门禁或组件；未操作 8069。

## 2026-12-12 本地补充任务结果（历史快照）

- PVT-02：单次 Run 建立 69 项产品档案 List View，但入库两类明细来源在 Run 上下文被拒；记为 PARTIAL，运行时拒绝与后续只读授权核验不一致，根因未定。报告：[PVT-02 补充执行](tasks/PVT-02-Supplemental-2026-12-12/Execution-Report.md)。
- PVT-05：674 行当前 Sunrise 正数库存 List View，技术交付 PASS、业务待用户验收。报告：[PVT-05 补充执行](tasks/PVT-05-Supplemental-2026-12-12/Execution-Report.md)。
- PVT-06：51 行 Hoymiles 入库产品明细及小计 List View，技术交付 PASS、业务待用户验收。报告：[PVT-06 补充执行](tasks/PVT-06-Supplemental-2026-12-12/Execution-Report.md)。
- PVT-07：306 行 Hoymiles 已确认正常出库明细 List View，技术交付 PASS、业务待用户验收。报告：[PVT-07 补充执行](tasks/PVT-07-Supplemental-2026-12-12/Execution-Report.md)。
- My CMR：Thread 34301 / Message 1165 / Run `b3720b3…` 使用一致的历史模板并生成 `OO202611092750_CMR.xlsx` 附件；8 次 Responses、16 次 Functions、12 次 Hosted Code Interpreter calls。技术交付 PASS，业务内容待用户确认；详见独立报告。
- AWS 8091：只读状态核验显示进程 PID 241215 为 master，241224 和 241226 为其两个 worker，端口 8091 返回 HTTP 200。用户已表示正在登录；最近实时浏览器观察仍处于登录页，因此 PVT-08 与 L4 尚未开始。

本批次临时权限仍按用户授权保留至 PVT-08 与 L4 完成；恢复状态见后续报告。没有重跑已通过的 Object Access Security TV 或 Business API TV，也没有操作 8069。

## 2026-12-12 授权路径分离增补

用户批准的最小方案已完成文档和代码修订，历史契约与 TV01–TV08 证据保持原状。隔离运行 `TestBusinessAPIAccess` 得到 14 tests、0 failed、0 errors、进程退出码 0；本地 Odoo 随后恢复运行。此处状态是授权路径变更刚实施时的历史追踪；后续真实 UI 和任务执行结果见最新增补。AWS 8091 当前仍为 workers=0，且部署版本为历史 18.0.1.0.33，尚不能证明新版本跨 worker 行为。

## 2026-12-12 剩余验收进度（历史快照）

- TV-BUSINESS-API-ACCESS-01：真实 Agent Chat 中 GPT-6 Luna 自主调用 `business_api__partner_lookup_address` 成功；无 `res.partner` / `res.country` Agent Object Read grants。测试 API 最终 Disabled，临时 Settings 组移除，合成联系人归档。详见[独立执行报告](tasks/TV-BUSINESS-API-ACCESS-01/real-ui-function-llm-acceptance-2026-12-12.md)。
- PVT-02：单次 Run 共 3 Responses、6 Functions；入库明细查询被当前用户普通 Odoo ACL 拒绝，出库与库存数据读取成功并创建 120 行部分 List View。Agent 明确标注缺失入库来源；不构成完整任务 PASS。Agent Read 临时 grant 11 项已全部撤销。详见[PVT-02 报告](tasks/PVT-02-Revalidation-2026-12-12/Execution-Report.md)。
- PVT-05：单次真实 UI Run 创建 0 行 List View；`stock.lot` 当前用户 ACL 阻断批次关系读取。8 个临时 Agent Read grants 已删除；报告与脱敏调用链见 [PVT-05 独立报告](tasks/PVT-05-Revalidation-2026-12-12/Execution-Report.md)。
- PVT-06：单次 Manual Run，手工只选 Inbound Order Skill；当前用户 ACL 拒绝托盘产品明细与订单产品模型，未创建 List View。7 个临时 Agent Read grants 已删除；详见 [PVT-06 独立报告](tasks/PVT-06-Revalidation-2026-12-12/Execution-Report.md)。
- PVT-07：单次 Auto Run 创建 Action 1325，真实 UI 可打开九列列表但为 0 行；8 个临时 Agent Read grants 已删除。只证明 Function/视图链路，不判断业务结果；详见 [PVT-07 独立报告](tasks/PVT-07-Revalidation-2026-12-12/Execution-Report.md)。
- My CMR：Thread 34296 / Message 1155 / Run `c672473248694547a719a38b3607001d` 已单次执行，37,730 输入、971 输出、15,609 缓存输入 tokens，2 Responses、2 Functions、6 Hosted CI calls。`describe_model` 与 `search_records` 均因没有 `world.depot.outbound.order` Agent Read 被拒。Message 附件及 CI 文件挂载证据存在，但没有生成 XLSX；本次准备遗漏已获批的临时 Read 授权，归类为前置条件未落实，不重提。详见[独立报告](tasks/My-CMR-Private-Skill-Revalidation-2026-12-12/Execution-Report.md)。
- PVT-08 与 AWS 8091 跨 worker L4：新版本和双 worker 环境已就绪，两个 worker PID 均处理过 HTTP 请求；当前登录页仍要求人工登录。还没有对 AWS 数据提交 PVT-08，也没有通过管理 UI 更改权限或验证撤权。
- PVT/CMR 业务数据传输授权已获用户批准。后续确需临时授权时，按任务最小化启用并完成即撤销；当前测试用户原生 ACL 对 PVT-02/06 入库明细及 PVT-05 批次模型缺失，未通过 ACL 或用户组变更规避。

## 2026-12-12 权限前置核查与补充计划（历史）

- 本地只读 Odoo Shell 已检查 `odoo18e_llm` 的完整 19 模型集。当前 Agent grants 为 0；UID 1344 的普通 Odoo Read ACL 对 `stock.lot`、`world.depot.inbound.order.products.pallet`、`world.depot.inbound.order.product` 拒绝。该事实解释 PVT-02/05/06 与 My CMR 的测试前置条件不足；这些结果不计产品能力退化。
- PVT-07 当前账号的 outbound-product Record Rule 将可见范围限制到 `outbound_order_id = 3298`。相同任务 domain 的只读计数为账号 A/B 各 0、管理员 306，已确认不是数据库无匹配数据。
- My CMR 目标单在当前 ACL/Record Rule 下对 UID 1344 可见 3 条产品行和 1 条包装信息；前次运行在 Agent Read 层提前拒绝。附件解析仍按历史报告保持未知，不覆盖原运行证据。
- AWS 8091 使用独立 venv、`odoo18e_llm`、双 worker，8091/8069 均 HTTP 200。AWS A（UID 1342）新增 PVT-08 关系路径 Agent Read grant 4 项（ID 6–9）；原有 4 项保留。入库 354 / 出库 1,174 行的历史任务域计数复核通过。
- 本地 19 个 Agent Read grant（ID 360–378）、UID 1344 临时只读组、3 个 ACL、4 个任务范围 Rule 已建立并复核。当前开始逐项补充真实任务；独立准备报告及完整 IDs 见[权限前置报告与补充计划](permissions-preflight-and-supplemental-plan-2026-12-12.md)。
- Business API 新授权路径报告和所有原始测试/UI 证据已复制归档，见[归档索引](../../archive/ARCHIVE-INDEX.md#ip-cc-04-tv-business-api-access-01--授权路径分离验收归档)。不重复此项或已通过 TV01–TV08。

## 历史分层结论（浏览器恢复前）

- **Security：** 已证明特定本地服务入口在 Agent Read 缺失时拒绝 `search_records`；Dispatcher 组件授权矩阵探针通过。TV01 条件无效，其他完整 Security TV 尚缺证据；总体验收未通过。
- **Technical Delivery：** 无新真实 List View、Business API Function UI 调用或 CMR 附件交付。待完成。
- **Business Acceptance：** 本轮没有新业务结果供用户判定。保持未验收。


## 2026-12-12 环境恢复及 UI 执行前验收追踪（历史状态）

| 项目 | 前置验证结果 | 当前状态 |
|---|---|---|
| AWS 8091 版本/依赖 | 独立 venv、wd_agent 18.0.1.0.33、wd_agent_api_test 18.0.1.0.2；pip check 通过；HTTP 200 | 环境恢复 PASS；不等同任务验收 |
| 8069 共享 venv 风险审计 | 只读状态检查；pip check 有两项 cryptography 版本冲突；服务 HTTP 200；未重启、降级或修改 | 风险已报告，实际业务影响未验证 |
| 本地 TV01 用户 A | ACL/适用 Record Rules 与五模型 Agent Read 允许；重启后复查 | 前置条件 PASS；真实 UI Run BLOCKED |
| 本地 TV02 用户 B | 四个入库模型 Odoo ACL 拒绝；五模型 Agent Read 允许；交叉检查为 odoo_model_access_denied | 前置条件 PASS；用户已授权一次提交但尚未形成 Run，IAB 不可用 |
| 历史 TV01 Run | 前置条件无效；完整 Trace 保留 | INVALID TEST PRECONDITION，不计 TV01 PASS |
| TV08 / Business API Dispatcher | 复用已通过的底层及组件证据 | 不重跑 |
| PVT 回归、CMR、API UI/LLM、跨 worker L4 | 未产生新任务执行证据 | PENDING/BLOCKED |

本补充是本地 UI 能力恢复前的状态记录：当时未调用模型，新增 0 Responses、0 Function、0 Token。后续真实 UI 执行结果以本页下方的最新补充为准。

## 2026-12-12 最新真实 UI Security TV 追踪

| 项目 | 证据与状态 |
|---|---|
| TV01 双方允许 | 真实 List Action 201 行交付；Security PASS，业务正确性待用户验收 |
| TV02 Agent 允许、Odoo 拒绝 | Odoo ACL 引发 odoo_model_access_denied；Security PASS |
| TV03 Agent 拒绝、Odoo 允许 | Agent Object Access 拒绝；普通 Odoo UI 仍显示 1–80/1,675；Security PASS |
| TV04 双方拒绝 | 无数据交付，Agent Object Access 拒绝；Security PASS |
| TV05 主表允许、明细拒绝 | 新增授权主表 List 正向 Run；托盘明细 `search_records` 被拒；PASS |
| TV06 同 Thread 关闭→开启→再关闭 | 新范围在开启状态读到 289 条派生汇总行，重新撤权后新范围被拒；Security PASS；一次 0 Function 重复请求不计成功阶段 |
| TV07 Agent Action 后续访问 | 刷新/分页/搜索及 Export 均被服务端拒绝；原生 Odoo Action 仍可读取；PASS |
| TV08 底层强制检查 | 复用本地直接 Runtime 拒绝探针，PASS |
| 夹具恢复 | A 的临时组 4/44/61 已移除；B 的组 101 已恢复；临时 Agent grants 310–314 已删除；新 Shell 会话复核通过 |

**当前状态：Security TV suite PASS；IP-CC-04 Security PARTIAL / Technical Delivery INCOMPLETE / Business Acceptance PENDING / CC-04 OPEN。** Business API UI/LLM、五项 PVT、CMR 用户任务和跨 worker L4 仍有缺口。
