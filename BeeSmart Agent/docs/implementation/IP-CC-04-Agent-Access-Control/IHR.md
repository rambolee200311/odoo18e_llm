# IP-CC-04 IHR — 中间实施历史记录

日期：2026-12-11；最新增补：2026-12-12  
当前状态：TV01–TV07 本地真实 UI Security 场景通过，TV08 证据复用；用户已确认 Security TV suite 阶段性通过并正式关闭。临时夹具已恢复并复核；IP-CC-04 仍 OPEN。

## 授权基线

按 IP-CC-04 v1.0 冻结契约实施与验收：使用 GPT-6 Luna，不擅自重试或切换模型；执行 TV-AGENT-ACCESS-CONTROL-01、TV-BUSINESS-API-ACCESS-01、五项既定 PVT 回归、一次 My CMR Private Skill 任务及跨 worker 撤权验证；分别报告 Security、Technical Delivery、Business Acceptance。

## 2026-12-11 本轮已完成（历史记录）

1. 冻结并保存 IP-CC-04 v1.0 契约及验收状态。
2. 在本地真实 Agent UI 执行 TV01 一次；真实 Run 未交付，因测试权限缓存与夹具不一致不构成正向验收。完整报告和原始 Runtime Trace 已归档，未重跑。
3. TV02 在 UI 提交阶段出现错误，数据库无对应 Message/Run；未再次提交。详见 TV02 pre-run 报告。
4. 直接 Business API Dispatcher 授权矩阵探针通过其所覆盖的授权机制场景；没有模型 Function 或 LLM 证据。
5. TV08 直接调用 Runtime `search_records` 的本地底层拒绝探针通过：用户 Odoo ACL 允许，Agent Read 缺失，服务拒绝且未返回业务行。
6. 恢复本地测试用户组及临时 Object Access/ACL 夹具。
7. 对 AWS 8091/8069 进行受授权环境检查；8091 不能启动完成，依赖问题影响共享 Python venv 的潜在运行稳定性。详见 Environment-and-Fixture-Report.md。

## 范围与变更

本轮没有修改产品代码、Prompt、Mapping、Skill 或 Function Schema。除冻结契约、状态表和证据报告外没有本 CC 产品实现变更。没有调用 LLM 完成 PVT/CMR 回归，没有完成真实 Business API Function/UI 验收或跨 worker L4。

## 2026-12-11 初始判断（历史快照）

安全证据仅为 TV08 底层读取拒绝探针和 Business API Dispatcher 组件探针；不能据此宣称 Security TV 完成。五项 PVT、CMR 用户任务和跨 worker L4 均未完成。CC-04 保持 IN PROGRESS / PARTIAL，不得关闭。


## 2026-12-12 历史增补：环境恢复与前置条件修正

1. 按用户授权为 AWS 8091 创建独立 venv /home/ubuntu/beesmart-cc03/venv-18.0.1.0.33，按 Odoo 核心及项目依赖安装；执行 pip check 无依赖错误。
2. 在非生产数据库升级 wd_agent 至 18.0.1.0.33 并安装 wd_agent_api_test 18.0.1.0.2；数据库安装版本经 ORM 只读核验。8091 以新 venv 启动并返回 HTTP 200。8069 共享 venv 未修改、未重启、未降级；只读审计发现两条 cryptography 依赖不满足，潜在功能影响已记入环境报告，未作推断或修复。
3. 本地测试库前置条件检查发现旧 A/B 均无法作为 TV01/02 有效用户：A/B 都缺少入库明细 ACL，B 仍可读取入库主表，Agent Object Access 为空。按获准范围修正测试夹具：A 增加组 4/44/61，B 移除 VAS User 组 101；为四个入库模型及产品模型建立仅 Read 的 Agent Object 权限。记录原状态以便 CC 收尾时恢复。
4. 在提交事务后重启本地 Docker Odoo；容器启动时间晚于权限提交，HTTP 200。新进程后 ORM 检查确认 A ACL/Record Rules 与 Agent Read 允许，B 在四个入库模型上被 Odoo ACL 拒绝且 Agent 交叉检查返回 odoo_model_access_denied。AWS A/B 的 ACL、Record Rules 和 Agent Object Read 也分别核实。
5. 本地 Odoo 容器运行正常，但 Node REPL Browser 插件在当前聊天返回 Local browser access is unavailable for this chat。已请求打开本地 Odoo并将 Codex 主窗口导航到当前会话，随后再次检查仍无 IAB。没有以 HTTP/ORM 结果冒充 UI，也没有提交新 TV01/TV02 Run。
6. 原 TV01 Run 已标记 INVALID TEST PRECONDITION，完整历史日志保留。正确前置条件下的一次 TV01 Run 与 TV02 的一次提交均已获用户授权，但现阶段尚未执行。复用 TV08 和 Dispatcher 组件证据，不重跑。没有产品代码、Prompt、Mapping、Skill 或模型策略改动。

本段记录的是浏览器恢复前的状态：环境和用户 ACL 准备已完成；当时真实任务尚未提交，新增 Responses/Function 调用为 0。后续 UI 任务结果见下节。

## 2026-12-12 历史增补：真实浏览器接入及 Security TV

用户恢复并提供测试账号凭据后，真实 Chrome 标签页成功访问本地 Odoo Agent Chat；通过 UI 读取页面、提交任务并点击打开 Odoo List View。未再次重置密码。

按冻结契约完成 TV01–TV07 的本地 UI 执行：TV01–TV07 Security PASS，TV08 复用已归档底层服务探针 PASS。用户已确认 TV-AGENT-ACCESS-CONTROL-01 阶段性验收通过并正式关闭。TV05 已覆盖主表授权读取和明细拒绝；TV07 已通过临时标准导出组显示 Export 入口，并证明撤销 Agent Read 后导出请求被 HTTP 403 / AgentObjectAccessError 拒绝。Run、Message、Manifest、Trace 和 Token 详情见[已归档 Security TV UI 执行补充报告](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-AGENT-ACCESS-CONTROL-01/Security-TV-UI-acceptance-2026-12-12.md)及[阶段性关闭记录](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-AGENT-ACCESS-CONTROL-01/Acceptance-Closure.md)。

TV07 创建了 Agent Model List Action 1321。权限撤销后其刷新、分页、搜索和 Export 均由 AgentObjectAccessError 拒绝；普通 Odoo 入库 Action 仍可读取。为暴露 Export 菜单，测试期间临时给 A 加入标准 `base.group_allow_export` 并临时新增订单 grant 315；撤销 grant 后执行导出得到 HTTP 403，之后已移除临时导出组并删除 grant 315。

验收后按环境报告恢复测试夹具：删除临时 Agent Access 310–315，移除 A 的临时组 4/44/61/8，将 B 的 VAS User 组 101 加回。全新只读 Odoo Shell 会话确认 A 的临时组为空、B 的 101 组已恢复、grant 315 和订单模型授权不存在。没有修改代码、ACL、Record Rule、Skill 或 Mapping；本轮没有重新部署/升级或重启服务。用户自行重置的测试密码未更改且未记录。

当前分层状态：**TV-AGENT-ACCESS-CONTROL-01 CLOSED；IP-CC-04 Security PARTIAL / Technical Delivery INCOMPLETE / Business Acceptance PENDING / CC-04 OPEN**。未完成项包括 Business API UI/Function/LLM、五项 PVT、CMR 用户任务、跨 worker L4 及历史失败分类。

## 2026-12-12 历史增补：授权路径分离与历史失败归档

经用户批准，Object Access 与 Business API Access 使用两条独立授权路径。Registry 移除 `permission_bindings`；Dispatcher 移除 Object/ACL binding gate；API Access UI 移除 Required Object Access Rights。仍保留可信注册、固定执行绑定、API Enabled、参数 Schema、Savepoint、脱敏 API 追踪和既有事务机制。

API handler 负责调用者身份、操作范围、目标记录及返回数据范围，包括受控 sudo 的读写。默认当前用户 ORM 的 ACL/Record Rules 在实际调用处执行。API Enabled 只作用于 Agent Function/专用入口，普通 Odoo 业务路径不读取该状态。测试专用 controlled-sudo handler 校验用户组、owner 和 operation 后才访问其测试数据。

`wd_agent 18.0.1.0.34` / `wd_agent_api_test 18.0.1.0.3` 的隔离目标套件 14 项通过，0 failed/0 errors，退出码 0。测试开始前停止本地常驻实例，结束后恢复服务。真实 UI/LLM API TV 仍待用户确认启用本地合成数据 API；PVT/CMR 的真实数据传输也等待对应目的地与数据范围授权。

原有 CC-03 全量回归 104 项（4 failed/17 errors）按历史证据分类，单次静态知识迁移复现仍失败；详见[历史失败分类](history-failure-classification.md)与归档日志。没有重跑全量测试，也未改 Mapping、Skill、Prompt、Runtime Knowledge、Worker、数据库业务 Schema 或历史证据。

跨 worker L4 尚未开始：AWS 8091 的独立 venv 可用，但现服务仍是 v18.0.1.0.33、`workers=0`。后续需先让非生产 8091 使用本次改动版本和至少两个 worker，再用不同 PID/旧 Thread 请求分别撤销 Object 与 API Enabled。CC-04 维持 OPEN。

## 2026-12-12 历史增补：My CMR 单次真实任务回归

1. 确认本地 Docker 容器 `bee-smart-ipcc03-l2-odoo-1` 的挂载配置和 filestore 对应数据库 `odoo18e_llm`；未使用 8069 的 `ginlong` 数据库。
2. 当前已登录用户为 TV-PRIVATE-SKILL-A（UID 1344）。真实 Agent Chat 选择 Auto + Manual、显式选择 My CMR v2，附原始 `CMR_A4_Template.xlsx`，任务提交一次。
3. 已持久化 Thread 34296 / Message 1155 / Run `c672473248694547a719a38b3607001d`。GPT-6 Luna 发出 `describe_model` 与 `search_records` 两个 `world.depot.outbound.order` 读取调用，均由 Agent Object Access 因缺少 Read grant 拒绝；没有返回业务记录或交付 CMR。
4. Odoo 消息有模板附件；Responses 首次请求日志显示附件进入 Hosted CI 容器，CI 轨迹见模板文件名。Assistant 随后称没有检测到模板，和消息/挂载证据不一致。无法据此证明模型成功读取工作簿。
5. 任务开始前没有实施用户先前批准的该任务最小临时 Read grants，是本轮准备遗漏；当前任务已单次提交并终止，不再尝试。没有新增授权、没有修改 ACL/Record Rules/Skill/Mapping/Prompt 或模型策略。
6. 独立报告与脱敏 Runtime Trace：[My CMR 执行报告](tasks/My-CMR-Private-Skill-Revalidation-2026-12-12/Execution-Report.md)。My CMR 技术交付记 INCOMPLETE，业务验收无输出可判定，CC-04 继续 OPEN。

AWS 8091 当前已升级 `wd_agent 18.0.1.0.34` / `wd_agent_api_test 18.0.1.0.3`，独立 venv `pip check` 通过，`workers=2`，已用 access log 确认两个 worker 均处理请求。8091 UI 仍停留在登录页，故 PVT-08 真实任务和 L4 权限撤销 UI 场景尚未开始；没有操作 AWS 权限状态。

## 2026-12-12 历史增补：统一 PVT / My CMR 权限前置核查

本轮根据用户指示在本地 `odoo18e_llm` 和 AWS 8091 `odoo18e_llm` 执行只读 ACL、Agent grant、Record Rule 和聚合计数核查，没有更改权限或提交任务。

- 本地 UID 1344 当前没有 19 个任务模型的任何 Agent Read grant；其 Odoo ACL 缺少 `stock.lot`、`world.depot.inbound.order.products.pallet` 和 `world.depot.inbound.order.product` Read。解释 PVT-02/05/06 和前次 My CMR 失败的直接授权前置条件；不构成能力退化证据。
- PVT-07 的 `world.depot.outbound.order.product` Record Rule 将 A/B 限于 `outbound_order_id = 3298`。管理员在同一 Hoymiles、2026 年 9 月、已确认正常出库筛选下有 306 行，A/B 各 0 行；零行原因已确认是 Record Rule 范围。
- My CMR 目标单在当前用户路径下有 3 条产品行及 1 条包装信息可见；前次 Run 的读取在 Agent grant 检查阶段被拒，尚无模板成功解析证据变化。
- AWS A（UID 1342）有 PVT-08 入库/出库数据模型的普通 ACL，当前 4 个 Active Agent Read grant 中缺少出库产品行授权；B 的订单 ACL 不完整。8091 独立 venv 和双 worker 仍运行，服务 HTTP 200；本轮未修改 AWS 授权。
- 统一准备、只读计数和恢复基线见[独立权限前置核查及补充执行计划](permissions-preflight-and-supplemental-plan-2026-12-12.md)。用户于 2026-12-12 授权后，本地 19 个 Read grant、UID 1344 临时 Odoo 只读组/ACL/Rule 以及 AWS PVT-08 的 4 个关系路径 Read grant 已配置并复核；失败任务补充 Run 正按用户授权逐项执行。

授权路径分离 TV 的 14 项自动化测试与真实 UI/Function/LLM 验收已确认 PASS。本轮将其原始报告、历史探针、测试日志和脱敏 Trace 原样归档到 `docs/archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-BUSINESS-API-ACCESS-01/`；总索引已更新。此归档关闭该验收项，不关闭 CC-04。TV01–TV08 维持 CLOSED，不重复验证。


## 2026-12-13 最终验收状态

用户已于 2026-12-13 批准最终验收并正式关闭 CC-04。Security PASS；Technical Delivery PASS（批准的 CC-04 范围内）；Business Acceptance DEFERRED。

AWS 8091 双 Worker Object/API 独立撤权 L4 已通过，执行身份为 UID 1343 CC04 TV User B，Worker PID 241224 与 241226 均有实际证据。AWS 临时 Agent Read 记录 6–9 已停用，Business API 保持 Disabled。PVT-02/05/06/07/08 与 My CMR 转入后续产品综合验收；Action 1208 输出异常、Administrator 身份偏差及证据不足记录保留，不重跑 PVT-08。完整结论见 [最终验收报告](Final-Acceptance-Report-2026-12-13.md) 及 [L4 独立执行报告](tasks/L4-AWS-8091-Cross-Worker-Revocation-2026-12-13/Execution-Report.md)。
