# IP-CC-04 环境与测试夹具报告

日期：2026-12-11  
环境：本地 Docker 非生产 Odoo 与 AWS Ubuntu 非生产测试实例

## 本地测试夹具（2026-12-11 历史状态）

- 测试用户 A：UID 1344；测试用户 B：UID 1345。
- TV01 真实 Agent Run 的数据库证据：Thread 34280，Message 1119，Run `b915d2a126aa4067b384c1053d3728f0`，完整 Trace 见 TV01 报告及 `tv01-runtime.log`。
- TV01 运行时首次访问 `world.depot.inbound.order.products.pallet` 遇到 Odoo ACL 拒绝；随后访问 `world.depot.inbound.order.summary` 被 Agent Object Access 拒绝。后续排查确认该 Run 不具备有效正向前置条件：长驻 Worker 对刚变更的用户组权限缓存未刷新，且测试时未授权第二个模型。不得重跑该用户任务，TV01 不作为正向安全 PASS。
- 为准备后续独立授权探针，本轮临时新增 Object Access 记录 ID 304–307，以及只读 `ir.model.access` ID 1623。收尾已删除这 5 条临时记录。
- A 曾临时获得 `Settings`（组 ID 4）与 `Administrator`（组 ID 44）；收尾已移除。B 曾移除 VAS User（组 ID 101）；收尾已恢复。当前验证结果：A/B 均仅保留测试前确认的 VAS User 相关成员状态；临时 Agent grants 和临时 ACL 均不存在。
- 账户临时密码曾在既有授权下重设，未写入报告；本轮未输出密码。
- 本地 Docker 容器仍为 Up，绑定 `127.0.0.1:8070`。本轮 IAB 重新连接后位于 Odoo `/web/login?db=odoo18e_llm`；页面快照只有站点页眉/页脚，`main` 为空，登录输入控件不可见，截图捕获失败，随后可访问性定位等待超时。没有执行新的登录或任务提交。该情况使本轮真实 UI 继续验证无法进行；不能用 ORM/HTTP 测试替代 UI 结论。
- TV02 的 UI 提交出现未完成 Toast，数据库中没有对应新 Message/Run；原始记录已归档于 [`TV02-pre-run-blocked.md`](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-AGENT-ACCESS-CONTROL-01/TV02-pre-run-blocked.md)。
- 直接 Business API Dispatcher 探针所有临时授权、规则、合成联系人数据均在同一 Odoo Shell 事务回滚。报告见 `tasks/TV-BUSINESS-API-ACCESS-01/dispatcher-report.md`。
- TV08 底层探针由 UID 1344 执行：Odoo ORM 对 `world.depot.inbound.order` 的 `search_count([])` 可读（仅记录计数 1675，不输出记录内容）；在无 Agent Object Read grant 时，直接调用 Runtime `_search_records` 被 `AgentObjectAccessError/object_agent_denied` 拒绝。无业务行被返回。该证据只覆盖本地单进程底层函数，不替代真实 UI 场景或跨 worker L4。

## AWS Ubuntu 测试实例（2026-12-11 历史状态）

- 独立测试 Odoo 端口：8091；另一服务实例端口：8069。两实例共用 `/www/wwwroot/odoo18ce/venv`。
- 本轮曾把非生产 8091 暂停并尝试以 CC 当前模块升级。升级在 Registry 初始化之前因共享虚拟环境缺少 `openai` 中止；没有完成模块升级。
- `pip install openai==2.54.0` 在共享虚拟环境执行后升级了依赖。之后只读检查发现共享环境包版本为 `openai 2.54.0`、`anyio 4.16.0`、`pydantic 2.14.4`、`httpx 0.29.0`、`idna 2.10`。8069 仍返回 HTTP 200；这只是 HTTP 健康响应，不代表所有业务功能经回归。
- 由于 8069 与 8091 共用该环境，自动审批拒绝了恢复/改写共享虚拟环境依赖版本的操作，拒绝理由为可能影响 8069。没有尝试绕过该拒绝，也未再改动远端依赖。
- 8091 当前已恢复原始 `wd_agent 18.0.1.0.18` 模块目录、`workers=0` 配置并启动；HTTP 仍为 500。日志根因已确认：`onlyoffice_odoo` 导入 `jwt` 时 `ModuleNotFoundError: No module named 'jwt'`。8069 在同一只读检查中返回 HTTP 200。
- 8091 与 8069 之间的虚拟环境隔离或依赖修复需要用户明确选择并授权后再操作。本轮没有在远端执行 LLM 任务或跨 worker 权限验证。

## 环境恢复要求（2026-12-11 历史状态，已被下文更新取代）

本地临时权限夹具已恢复。AWS 8091 的代码与 Odoo 配置已恢复到原始 `.18`、`workers=0` 状态；共享 venv 依赖仍为上述安装后的版本，8091 不能正常服务。应在用户明确授权共享依赖恢复或批准隔离方案后完成环境恢复，再继续 CC-04。


## 2026-12-12 补充：测试环境恢复与有效前置条件

本节为最新状态；上文 2026-12-11 的 AWS 8091 .18 / HTTP 500 是当时的历史状态，已由本次隔离环境恢复取代。原始诊断仍保留在 evidence/aws-8091-environment-diagnostic.txt。

### AWS 8091 独立运行环境

- 8091 目标实例使用数据库 odoo18e_llm，独立 Python 环境为 /home/ubuntu/beesmart-cc03/venv-18.0.1.0.33，不再依赖 8069 所用的 /www/wwwroot/odoo18ce/venv。
- 实际运行进程：PID 237128，启动命令使用上述独立 venv 和 /home/ubuntu/beesmart-cc03/odoo.conf；监听 127.0.0.1:8091，/web/login 返回 HTTP 200。 当前 Odoo 配置 workers=0，尚不能作为跨 worker L4 通过证据。
- 数据库中 wd_agent 已安装版本 18.0.1.0.33；wd_agent_api_test 已安装版本 18.0.1.0.2。
- 独立 venv 项目依赖：openai 2.54.0、PyJWT 2.15.1、anyio 4.14.2、pydantic 2.13.4、httpx 0.29.0、idna 3.20、mcp 2.3.0、emoji 2.16.0、markdown2 2.5.5、jsonschema 4.26.0、PyYAML 6.0.3。pip check 实测为 No broken requirements found。
- 8091 的模块升级和服务恢复已完成。本轮没有向 8069 安装包、重启服务或更改其配置。

### 8069 共享 venv 只读审计

- 8069 仍由 PID 181611 运行，进程启动时间仍为 2026-12-09；监听端口 8069 的 /web/login 返回 HTTP 200。本轮没有重启、降级或修改它。
- 共享 venv 当前包版本：openai 2.54.0、anyio 4.16.0、pydantic 2.14.4、httpx 0.29.0、idna 2.10；PyJWT、mcp、emoji、markdown2、jsonschema、PyYAML 未安装。该状态与本次为 8091 单独安装的 venv 不同。
- 共享 venv 的只读 pip check 发现两项依赖约束不满足：autobahn 26.11.2 要求 cryptography >=50，但实际为 3.4.8；service-identity 26.1.0 要求 cryptography >=47，但实际为 3.4.8。HTTP 200 只证明端口可响应，不能证明依赖相关功能完整正常。
- 先前在共享环境执行的 openai 安装及其后观察到的包状态作为历史保留；本轮无法证明每个当前版本差异的具体变更来源，也没有对 8069 做完整业务回归。可能影响依赖 TLS/WebSocket/HTTP 客户端的功能，当前实际影响未验证。按用户要求，不擅自修复。

### 本地 Docker 测试用户及授权矩阵

- 本地 Docker 容器 bee-smart-ipcc03-l2-odoo-1 使用数据库 odoo18e_llm、wd_agent 18.0.1.0.33；宿主端口 8070。修改测试夹具前，用户 A/B 都能读入库主表、都不能读明细，且没有任何 wd.agent.access 记录，因此历史 TV01/TV02 的正向授权前置条件无效。
- 为当前已授权的 TV01/TV02 前置准备，对既有专用测试账号 tv-private-skill-a（UID 1344）增加 Settings、Project Administrator、Stock Administrator 组（组 ID 4、44、61）；对 tv-private-skill-b（UID 1345）移除导致入库主表可读的 VAS User 组（ID 101）。其他组未改。没有修改 ir.model.access 或 Record Rule 定义。
- 在本地非生产测试库为四个入库模型及 product.product 建立五条 Agent Object Read 授权；Create、Write、Unlink 均关闭。
- 新进程启动后的只读 ORM 检查结果：A 对入库主表、产品明细、托盘产品、汇总模型、产品模型的 ACL/Record Rule 有效读取计数分别为 1675、6286、7229、5690、3205；Agent 授权检查均为 ALLOW。B 对四个入库模型的 ACL 均拒绝且不能搜索记录，Agent 检查结果为 odoo_model_access_denied；B 对 product.product 的 ACL 和 Agent Read 允许。这满足 TV01、TV02 的交叉授权前置条件。
- 本地相关 Record Rules：入库主表规则 386、汇总规则 383 对 Project Administrator 组的 domain 为 False；A 属于对应组。OFOUNDATION 规则不适用于 A/B。入库产品明细和托盘产品模型未查到 Read Record Rule；本次没有新建或修改规则。B 在 ACL 层被拒绝，因此不能把它描述为经过受限 Record Rule 后的空结果。
- 权限写入时间为 2026-12-12 07:10:26；Docker Odoo 容器新启动时间为 2026-12-12T07:10:46Z。启动发生在权限提交之后，旧长驻进程缓存已由进程重建清除。重启后的只读 ORM/Agent 检查再次得到上列矩阵。浏览器会话级状态未能检查，因为本聊天没有连接 Codex 内置浏览器。
- 这些本地组成员和五条 Object Access 是临时 CC 测试夹具。CC 完成后按原记录恢复：从 A 移除组 4、44、61；将组 101 加回 B；删除本次新增的五条 Object Access。恢复前重新核实并在报告留证。

### AWS 测试账号交叉授权核查

- AWS 非生产库另有 cc04-tv-a-20261212（UID 1342）与 cc04-tv-b-20261212（UID 1343）。五个模型的 Agent Read 均启用。
- AWS A 对四个入库模型及产品模型分别可读取 1675、6286、7229、5690、3205 条记录；Agent 检查均允许。AWS B 在四个入库模型 ACL 层拒绝，对产品模型读取允许；其四个入库模型的 Agent 访问结果为 Odoo model access denied。入库主表和汇总的适用 Administrator Record Rule domain 为 False；A 的组使其适用，B 不适用；明细模型没有匹配的 Read 规则。对象授权和用户权限分别核查。
- 这两个 AWS 账号均无密码写入报告；测试凭据保留在服务器受限文件中。本次未读取或输出凭据。
- AWS A/B 和 Object Access 记录写入时间为 2026-12-12 07:03:10；8091 新进程启动时间为 2026-12-12 08:05:08，晚于权限提交。8091 启动后 HTTP 200；未使用旧共享 venv。

### 浏览器状态及任务提交边界

- 本地 Docker 容器重启后状态为 Up，http://127.0.0.1:8070/web/login 返回 HTTP 200。打开 Odoo URL 到当前 Codex 窗口的请求已排队，并导航回当前会话；但内置浏览器插件随后仍返回 Local browser access is unavailable for this chat，没有 IAB 标签可读取。
- 因此，本地 Odoo 服务已恢复，但真实浏览器操作能力在本聊天仍未恢复。没有登录 UI、没有提交任何新任务，也没有产生新 Thread Message/Runtime Run。不能用本地 ORM、HTTP 状态、独立 Playwright 或 SSH 代替真实 UI。
- 原 TV01 标记为 INVALID TEST PRECONDITION。用户已授权在正确前置条件下重做一次；执行尚未发生。TV02 原先未形成 Runtime Run；用户已授权在 UI 恢复后提交一次；执行尚未发生。TV08 和 Business API Dispatcher 组件证据复用，不重跑。
- 本次没有调用 LLM：新增 Responses=0、Function Calling=0、Token=0、模型任务耗时不适用。CC-04 仍 OPEN；真实 UI 任务及跨 worker 验收未完成。

详细脱敏证据见 [2026-12-12 环境恢复与权限矩阵](evidence/environment-recovery-2026-12-12.md)、归档的 [TV01 重跑前置检查](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-AGENT-ACCESS-CONTROL-01/TV01-rerun-preflight-2026-12-12.md) 和 [TV02 重新提交前置检查](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-AGENT-ACCESS-CONTROL-01/TV02-resubmission-preflight-2026-12-12.md)。TV-AGENT-ACCESS-CONTROL-01 已由用户阶段性验收通过并关闭；当前 Docker 依赖问题不属于已归档 TV 的修复范围。

## 2026-12-12 本地真实 UI Security TV 后状态（最新）

- 当前浏览器工具成功控制 Chrome 里的本地 Odoo 标签页；Agent Chat 当前用户为 A。页面读取、任务提交、Agent List 打开、刷新、分页及搜索点击均已完成并观察结果。
- 关闭本地 Security TV 前，A 临时加入的 Settings / Project Administrator / Stock Administrator / Export 组（4/44/61/8）已移除；B 的 VAS User 组 101 已恢复。Object Access 310–314 与 Export 复测期间临时新增的订单 grant 315 均已删除。
- 新只读 Odoo Shell 会话核实：A 不含临时组 4/44/61/8；B 含组 101；grant 315 与订单模型 grants 不存在；310–314 不存在；四个入库模型及 product.product 当前没有 Agent grants；历史临时 ACL 1623 不存在。
- 本轮未修改 ir.model.access 或 Record Rule 定义。用户在对话中自行重置的临时密码没有再次重置，也没有写入报告。
- TV01、TV06 和 TV07 生成的 Agent Action 分别为 1319、1320、1321，作为验收产物保留。1319/1320 是在 Read 授权状态下创建的结果视图；1321 是源模型 Action，撤权后刷新/分页/搜索均被 Agent Object Read 拒绝。Action/结果视图不构成永久 Agent Read 授权。
- 初次检查时 A 不属于 `base.group_allow_export`（组 ID 8），源 Agent Action 菜单无 Export。为完成 TV07，测试期间临时加入组 8、确认 Export 入口，再在撤销 Agent Read 状态下提交导出；服务端返回 HTTP 403 `Agent Object Access denies read on world.depot.inbound.order`，没有导出文件。随后移除组 8，并复核 A 的临时组和 grant 均已清理。
- 本地 Docker Odoo 服务在测试后仍保持运行；没有为本轮再次重启服务、重新部署或升级代码。TV-AGENT-ACCESS-CONTROL-01 阶段性关闭，IP-CC-04 整体仍有其他未完成项，见[归档 TV 报告](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-AGENT-ACCESS-CONTROL-01/Security-TV-UI-acceptance-2026-12-12.md)。
