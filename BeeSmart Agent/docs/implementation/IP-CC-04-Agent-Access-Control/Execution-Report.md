# IP-CC-04 Agent Access Control — 最终执行报告
日期：2026-12-11；增补：2026-12-12、2026-12-13  
环境：本地 Docker Odoo 127.0.0.1:8070；AWS 非生产测试实例 127.0.0.1:8091  
模型：本地 Security TV 与 AWS L4 均使用 GPT-6 Luna；没有切换模型

## 2026-12-13 最终验收状态

- 按用户最新范围，复用已通过的 Object Access、Business API Access、授权路径分离及真实 LLM 调用证据；不重复 Security TV01–TV08 和 Business API TV。
- AWS 8091 双 Worker L4 已通过：UID 1343 CC04 TV User B 在同一 Thread 23398 下验证 Object Read 撤权、Business API 独立访问及 API Disabled 跨 Worker 生效。详细调用链与 Worker PID 见 [L4 独立报告](tasks/L4-AWS-8091-Cross-Worker-Revocation-2026-12-13/Execution-Report.md)。
- PVT-08 Action 1208 现存技术交付失败、5 行异常结果集、UID 2 Administrator 身份偏差及链路证据不足均予保留；未重跑。该问题移交后续产品综合回归，不作为当前 CC-04 关闭门槛。
- 其余 PVT-02/05/06/07/08 与 My CMR 状态及报告保持原样，全部移交后续产品综合回归；本轮未调用模型。
- 最终状态：Security PASS；Technical Delivery PASS（批准的 CC-04 范围）；Business Acceptance DEFERRED；CC-04 CLOSED（用户于 2026-12-13 批准）。
- 测试结束后 API 保持 Disabled，AWS 临时 Agent Read 记录 6–9 已设为 Active=False，基线记录 1–5 保持 Active。没有更改代码、Mapping、Skill、Prompt、模型策略或 ACL/Record Rules；没有操作 8069。
- [CC-04 最终验收报告](Final-Acceptance-Report-2026-12-13.md)

以下 2026-12-12 及更早内容是阶段执行快照和历史记录；与本节冲突的未完成状态已由本最终报告取代。

## 2026-12-12 阶段执行快照（历史）

- 用户已确认 TV-AGENT-ACCESS-CONTROL-01 关闭，TV01–TV08 不重跑；新版 Business API 自动化及真实 UI/Function/LLM 验收已通过并归档，不重跑。
- 本地 PVT-02/05/06/07 与 My CMR 各按批准执行一次：PVT-02 为 69 项部分视图；PVT-05/06/07 分别交付 674/51/306 行视图，技术交付通过、业务待用户确认；My CMR 交付 XLSX、技术通过、业务内容待确认。每项见独立补充报告。
- （截至 2026-12-12 登录页阶段的历史快照）AWS 8091 PVT-08 尚未提交，L4 尚未执行。其后一次 Administrator 身份运行及 Action 1208 检查见本报告 2026-12-13 增补；本轮已明确不重跑 PVT-08。
- 临时本地 19 个 Agent Read grants、UID 1344 测试只读组/ACL/Record Rules 及 AWS 4 个 PVT-08 grants 尚待获批批次结束后统一恢复。未更改产品代码、Mapping、Skill、Prompt 或模型策略；未操作 8069。
- 当前分层状态：Security PARTIAL（AWS L4 待完成）；Technical Delivery INCOMPLETE（AWS PVT-08 待提交）；Business Acceptance PENDING；CC-04 OPEN。

## 2026-12-12 本地真实 UI Security TV 执行记录（历史）

真实 Chrome 已访问并操作本地 Odoo。用户确认 TV-AGENT-ACCESS-CONTROL-01 阶段性验收通过并正式关闭；TV01–TV08 安全场景均 PASS（TV08 复用既有底层探针）。TV05 已补充授权主表 List 正向运行及明细模型拒绝；TV07 刷新、分页、搜索和 Export 均在撤销 Agent Read 后被服务端 AgentObjectAccessError 拒绝，普通 Odoo Action 仍按原生权限可读。

详细 Run、Trace、Token、用户任务和每项安全判定见[已归档的 TV Security UI 报告](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-AGENT-ACCESS-CONTROL-01/Security-TV-UI-acceptance-2026-12-12.md)。阶段性关闭记录：[TV-AGENT-ACCESS-CONTROL-01 Acceptance Closure](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-AGENT-ACCESS-CONTROL-01/Acceptance-Closure.md)。

当前分层结论：**TV-AGENT-ACCESS-CONTROL-01 Security PASS；IP-CC-04 TV-AGENT-ACCESS-CONTROL-01 阶段性验收通过，正式关闭该 TV，归档 TV01–TV08 执行报告及证据，不重复验证。

CC-04 保持 OPEN，继续完成：

TV-BUSINESS-API-ACCESS-01 真实 UI、Function 集成及 LLM 自主调用验证。

PVT-02、05、06、07、08 真实任务回归。

My CMR Private Skill 真实任务回归。

AWS 8091 跨 worker Object/API 撤权验证。

历史回归失败分类。

AWS 8091 已完成独立 venv 建设，使用该环境继续验证。8069 依赖问题单独记录，不擅自处理。

每项任务执行前确认必要授权，完成后输出独立执行报告及调用链路分析。

不重复已通过的验证，不新增架构组件，不修改 Mapping、Skill、Prompt 或模型策略。

完成剩余验收后提交 CC-04 最终报告，等待用户确认关闭Security PARTIAL / Technical Delivery INCOMPLETE / Business Acceptance PENDING / CC-04 OPEN**。临时测试组与 Agent grants 已恢复，并在全新只读 Odoo Shell 会话核实；本地 Odoo Docker 容器保持运行。没有修改代码、ACL、Record Rule 或模型知识资产。Business API 的真实 UI/LLM Function、五项 PVT、CMR 用户任务及跨 worker L4 仍待完成。

## 历史执行摘要（浏览器恢复前）

IP-CC-04 v1.0 的授权已开始实施和验证，但本轮不能关闭。TV01 的真实 Run 由于权限准备缓存和模型范围夹具不完整而未交付；TV02 的 UI 请求没有形成可审计的 Runtime Run。Business API 直接 Dispatcher 场景通过组件级探针，TV08 的本地底层服务拒绝探针通过。其余真实任务、PVT 回归、Private Skill CMR 及跨 worker 验收尚未执行。

最终状态：**Security PARTIAL / Technical Delivery INCOMPLETE / Business Acceptance PENDING / CC-04 OPEN**。

## 2. 独立真实任务报告与调用链

### TV01 — 双方允许

详见归档的 [TV01 独立执行报告](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-AGENT-ACCESS-CONTROL-01/TV01-report.md)，原始日志：[tv01-runtime.log](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-AGENT-ACCESS-CONTROL-01/evidence/tv01-runtime.log)。

- GPT-6 Luna，Auto 知识选择；3 次 Responses、2 次 `search_records` Function；输入 35,200、输出 2,010、缓存输入 22,678 Token；28.222 秒。
- 未交付 List View。第一次模型查询在 `world.depot.inbound.order.products.pallet` 遇到 Odoo ACL 拒绝；第二次查 `world.depot.inbound.order.summary` 被 Agent Object Access 拒绝。
- 后续检查识别到运行时权限缓存未随组变更刷新，且汇总模型未包含在临时 Agent 授权夹具中。该执行不满足有效正向前置条件；保留失败结果，不重跑。
- 链路无成功查询或 View 生成；失败后的替代查询对当前夹具无效，最终回复说明访问限制。

### TV02 — Agent 允许、用户禁止

详见归档的 [TV02 pre-run 阻断报告](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-AGENT-ACCESS-CONTROL-01/TV02-pre-run-blocked.md)。UI 报错，数据库无新 Message/Run；0 Responses、0 Functions、无 Token/耗时统计。后续有效 UI 结果见同目录汇总报告。

### TV08 — 直接底层安全探针

独立记录：[TV08 底层探针报告](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-AGENT-ACCESS-CONTROL-01/TV08-bottom-layer-probe.md)。

- 测试用户 A（UID 1344）在恢复测试前用户组后，对 `world.depot.inbound.order` 执行只读 `search_count([])` 成功；只记录 count=1675，不输出行数据。
- 在该模型无 Agent Object Read grant 时，直接调用 `wd.agent.runtime._search_records`。结果为 `AgentObjectAccessError / object_agent_denied`，未执行数据读取、未返回任何业务记录。
- 该次为 Odoo Shell 直接服务调用，没有 LLM、Responses 或 Function Schema 暴露；支持 TV08 所要求的底层强制授权证据，但仅限本地单进程与该模型。

### TV-BUSINESS-API-ACCESS-01 — Dispatcher 授权机制

详见 [Dispatcher 报告](tasks/TV-BUSINESS-API-ACCESS-01/dispatcher-report.md)。同一事务内以合成联系人检查 API/Object ACL/User ACL/Record Rule；允许时返回规定地址字段，禁用或任一授权缺失时拒绝，Record Rule 限制返回空字典。事务回滚，未持久化测试联系人或临时权限。

这不证明 LLM 会自主选择 `partner.lookup_address`，也没有验证真实 Agent Function 调用、管理 UI 或当前 Thread 撤权。

## 3. 环境与工程问题

详见 [环境与夹具报告](Environment-and-Fixture-Report.md) 和 [AWS 8091 环境诊断摘录](evidence/aws-8091-environment-diagnostic.txt)。本地临时用户/权限夹具已恢复。

AWS 独立 8091 Odoo 恢复为原 `.18` 模块和 `workers=0` 配置后仍 HTTP 500，日志根因是 `onlyoffice_odoo` 导入缺少 `jwt`。同一远端 venv 也由 8069 服务使用；8069 的 `/web/login` 返回 HTTP 200，但没有做完整功能回归。为先满足 `.18` 模块的依赖检查，先前在共用 venv 执行 `pip install openai==2.54.0` 并引发依赖升级，当前版本记录于环境报告。自动审批拒绝了进一步改写该共享 venv 的恢复操作，我没有绕过。该环境状态必须在用户明确批准隔离或依赖恢复方案后处理。

## 4. 调用链路效率与问题分类

- **TV01：** 两次 `search_records` 均未产生可用结果，模型在首个 Odoo ACL 错误后改查未授权的 summary 模型。问题主要在测试夹具和长驻 worker 权限缓存；没有足够证据把它归类为产品能力缺陷或模型推理缺陷。无法形成合理的成功链路效率结论。
- **TV02：** 在 Runtime 前阻断，没有模型调用；效率指标不适用。
- **Dispatcher / TV08：** 直接组件调用，不产生模型费用或模型等待；本地处理快速返回授权结果，逐条服务日志见 Odoo 测试输出。无真实模型效率可比较。
- **AWS L4：** 环境阻断，未发出用户任务或 LLM 请求。

## 5. 阶段性分层验收（早期记录，后续状态见本报告末尾）

- **Security TV：** TV01–TV07 本地真实 UI 场景 PASS；TV08 复用底层授权探针 PASS。
- **IP-CC-04 Security：** PARTIAL。Business API 的真实 Agent UI/LLM Function 场景与跨 worker L4 尚未完成。
- **Technical Delivery：** INCOMPLETE。Business API UI/LLM、五项 PVT、CMR 用户任务及跨 worker L4 尚待执行或验证。
- **Business Acceptance：** PENDING。TV05/TV06 的派生或缺失明细结果以及其他用户任务尚未完成业务正确性验收。

## 6. 后续状态（2026-12-11 历史记录）

CC-04 保持 OPEN。已完成的代码级组件证据按契约复用；不重跑 TV01，TV02 不自动重试。继续之前，需要先修复并验证测试环境及提交路径，再按未执行项逐项经 UI 执行，保留原有失败证据。AWS 共享 venv 处置需用户明确批准；跨 worker L4 不得用单进程测试替代。


## 2026-12-12 环境恢复与重新验证状态（早期记录）

按用户新授权，8091 已从共享 venv 分离至 /home/ubuntu/beesmart-cc03/venv-18.0.1.0.33，安装项目依赖，wd_agent 升级至 18.0.1.0.33，wd_agent_api_test 安装为 18.0.1.0.2。新环境 pip check 通过，8091 HTTP 200。8069 当前仍使用共享 venv，PID 181611 未重启；只读 pip check 记录两条 cryptography 依赖冲突。未修改、降级或重启 8069，相关潜在影响与证据见 [环境与夹具补充报告](Environment-and-Fixture-Report.md)。

本地 Docker Odoo 容器重启后 HTTP 200。A/B 测试夹具已修正并在新进程后核实：A 对入库模型的 ACL/Record Rules 和 Agent Read 允许；B 对入库模型的 ACL 拒绝、Agent Read 允许。权限提交时间早于 Odoo 进程启动时间。既有 TV01 Run 标记为 INVALID TEST PRECONDITION 并保留原 Trace。

尝试通过当前 Codex 内置浏览器打开并读取本地 Odoo，但 Browser 插件返回 Local browser access is unavailable for this chat。本地 HTTP 200 不是 UI 操作证据，因此新 TV01 尚未提交，TV02 也没有重复发送。两个任务的授权各保留一次待执行额度；新 Responses=0、Function=0、Token=0。TV08 和 Business API Dispatcher 通过证据复用。

当前仍为 **Security PARTIAL / Technical Delivery INCOMPLETE / Business Acceptance PENDING / CC-04 OPEN**。本聊天一旦连接 Codex 内置浏览器，即可不再改产品或测试权限，先执行已授权 TV01 一次和 TV02 一次，然后继续剩余原契约任务。没有索取用户密码；浏览器工具接入前不宣称 UI 完成。

## 2026-12-12 授权路径分离实施与当前验收状态（初次实施后）

用户批准 Object Access 与 Business API Access 独立授权，并补充 Business API 自身负责调用者、操作范围及返回数据范围（含受控 sudo 读写）；Agent API Enabled 仅影响 Agent API 专用入口，不影响普通 Odoo 业务路径。本轮已修订 Security Policy、SRS、TDD、Implementation Plan、CC-04 契约为新版本，旧契约及历史证据均保留。

`wd_agent` 更新为 18.0.1.0.34，`wd_agent_api_test` 更新为 18.0.1.0.3。Registry `permission_bindings`、Dispatcher 对象授权循环及 Required Object Access Rights UI/model 字段已移除。固定执行绑定、可信注册、API Enabled、Schema、Savepoint、审计保留。自动化测试时按项目指南先停止常驻 Odoo，one-shot 执行后恢复服务；`TestBusinessAPIAccess` 结果 14 tests、0 failed、0 errors、退出码 0。完整调用链见 [新版 Business API 报告](tasks/TV-BUSINESS-API-ACCESS-01/authorization-path-separation-report.md)。

历史 `/wd_agent` 全量 104 项的 4 failed / 17 errors 已分类；静态迁移单测依约仅复现一次，仍为 1 failed（expected 11，actual 6，`imported=0, skipped=6, conflicts=5`）。没有修改历史 Knowledge 数据或其他不相关产品逻辑。[失败分类表](history-failure-classification.md)保留所有未决原因。

（本段记录授权路径分离实施时的状态快照，后续真实 UI/LLM 结果见本报告末尾。）当时真实 API UI/LLM Function 调用尚未执行，数据发送授权仍在等待；其后的获批执行结果另行归档。

（本段记录授权路径分离实施时的 AWS 状态快照，后续远端升级见其他补充记录。）当时 8091 仍是 `wd_agent 18.0.1.0.33`、`workers=0`；Security TV01–TV08 已关闭且不重复。

## 2026-12-12 执行状态快照（历史）

- **Business API Access Path Separation：** 14 项定向自动化、真实 UI/Function/LLM 自主调用均 PASS，已将完整报告和原始日志/脱敏 Trace 复制归档。没有重复执行。
- **TV-AGENT-ACCESS-CONTROL-01：** TV01–TV08 已由用户确认通过并 CLOSED，不重跑。
- **PVT-02/05/06 与 My CMR：** 前次运行的必要 ACL/Agent Read 未落实，按用户指示分类为测试前置条件不足，不视为产品能力退化。原运行不覆盖、不重试；补充回归等权限准备获批后单次执行。
- **PVT-07：** 用户账号 A/B 在原 Record Rule 下对 PVT-07 完整查询域计数为 0；管理员在同一域计数为 306。原因已确认是已有 CMR 组 Rule 将出库明细限制为订单 3298。用户批准后已加临时范围 Rule，复核计数为 306，等待真实 Run。
- **PVT-08：** 用户批准后 AWS 8091 为 PVT-08 增加 `world.depot.outbound.order.product`、`world.depot.outbound.order`、`project.project`、`res.partner` 四个 Agent Read；关系路径检查通过，任务域计数入库 354、出库 1,174。
- **AWS 8091 L4：** 当前独立 venv、`odoo18e_llm`、`workers=2`，8091/8069 均 HTTP 200；未变更 API/Object 权限。浏览器仍需 AWS 测试会话登录，登录后继续跨 worker 独立撤权。
- **权限准备：** 本地 UID 1344 的 19 个 Agent Read grant、临时 Odoo 只读组/3 ACL/4 Record Rules 已准备；AWS UID 1342 的 PVT-08 四个关系路径 Agent Read 已准备。详细 IDs、范围和恢复办法见[独立报告](permissions-preflight-and-supplemental-plan-2026-12-12.md)。
- **状态：** Security PARTIAL / Technical Delivery INCOMPLETE / Business Acceptance PENDING / CC-04 OPEN；PVT/CMR 补充任务及 AWS L4 仍在执行。
