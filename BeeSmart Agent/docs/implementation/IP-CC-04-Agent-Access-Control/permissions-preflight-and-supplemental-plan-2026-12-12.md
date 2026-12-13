# CC-04 PVT / My CMR 权限前置核查与补充执行计划

日期：2026-12-12（Asia/Shanghai）  
状态：**权限准备已完成并复核；逐项补充验证进行中**

## 1. 范围与本轮结论

> 本节以下原始结果记录权限批准前的只读核查；获批权限准备及实际任务结果见 §4 的实录和本文末尾增补。

核查对象是本地 Docker Odoo `127.0.0.1:8070` 的 `odoo18e_llm` 测试库、AWS 非生产 Odoo `127.0.0.1:8091` 的独立 `odoo18e_llm` 测试库，以及 PVT-02/05/06/07/08 和 My CMR 所需的现有 Agent Read、Odoo ACL 与 Record Rules。

本轮只执行只读 Odoo Shell 和 AWS 服务状态检查。没有变更用户组、ACL、Record Rules、Agent grants 或 API 状态；没有提交模型请求，没有重跑已提交的 PVT/CMR 任务；没有修改产品代码、Mapping、Skill、Prompt 或模型策略。

Business API 授权路径分离的定向自动化、真实 UI/Function/LLM 验收均已有 PASS 证据。本次已把该项完整报告、历史 Dispatcher 探针、自动化日志和 UI Function 脱敏 Trace 原样复制到归档目录；Active 实施目录仍保留同一份可追溯材料。参见[归档索引](../../archive/ARCHIVE-INDEX.md#ip-cc-04-tv-business-api-access-01--授权路径分离验收归档)。

## 2. 本地 `odoo18e_llm` 只读前置结果

本地测试账号 A 为 `TV-PRIVATE-SKILL-A`（UID 1344），也是私有 My CMR Skill 的 owner；账号 B 为 UID 1345。为保持 My CMR 私有 Skill 的现有所有权与可见性，补充回归应继续使用 A，不创建新 Odoo 用户。

下表中的 ACL 是 `check_access_rights('read')` 结果；计数是现有用户和 Record Rules 下的 `search_count([])`，只返回聚合数量，没有读取或输出业务记录。

| 模型 | A（1344）ACL / 可见行 | B（1345）ACL / 可见行 | 管理员可见行 |
|---|---:|---:|---:|
| `product.product` | 允许 / 3,205 | 允许 / 3,205 | 3,205 |
| `product.category` | 允许 / 32 | 允许 / 32 | 32 |
| `uom.uom` | 允许 / 34 | 允许 / 34 | 34 |
| `stock.quant` | 允许 / 301,836 | 允许 / 301,836 | 301,836 |
| `stock.location` | 允许 / 1,614 | 允许 / 1,614 | 1,614 |
| `stock.warehouse` | 允许 / 7 | 允许 / 7 | 7 |
| `stock.lot` | **拒绝** | **拒绝** | 235,184 |
| `stock.quant.package` | 允许 / 24,870 | 允许 / 24,870 | 24,870 |
| `world.depot.inbound.order.products.pallet` | **拒绝** | **拒绝** | 7,229 |
| `world.depot.inbound.order.product` | **拒绝** | **拒绝** | 6,286 |
| `world.depot.inbound.order` | 允许 / 1,675 | 允许 / 1,675 | 1,675 |
| `world.depot.outbound.order.product` | 允许 / 3 | 允许 / 3 | 6,894 |
| `world.depot.outbound.order` | 允许 / 3,227 | 允许 / 3,227 | 3,227 |
| `world.depot.outbound.order.pack.info` | 允许 / 1 | 允许 / 1 | 2,001 |
| `world.depot.outbound.order.pack.product` | 允许 / 0 | 允许 / 0 | 0 |
| `project.project` | 允许 / 25 | 允许 / 25 | 25 |
| `res.partner` | 允许 / 1,600 | 允许 / 1,600 | 1,600 |
| `res.country` | 允许 / 250 | 允许 / 250 | 250 |
| `res.company` | 允许 / 1 | 允许 / 1 | 1 |

上述 19 个模型当前没有任何 Active Agent Object Read grant。`world.depot.outbound.order.pack.product` 在该库管理员查询也是 0 行，不是测试账号 Record Rule 隐藏了现有数据。

### PVT-07 零行结果的核实

UID 1344/1345 都属于组 `TV-PRIVATE-SKILL-01 CMR Read Only`。该组对 `world.depot.outbound.order.product` 和 `world.depot.outbound.order.pack.info` 的 Record Rule 均为 `outbound_order_id = 3298`。因此 A/B 虽有出库产品行 Read ACL，但当前只能看到 3 行产品明细；管理员可见 6,894 行。

按 PVT-07 Run 使用的完整筛选条件（Owner 名称包含 Hoymiles、2026-09-01 至 2026-10-01、已确认、正常出库），只读 `search_count` 得到：A = 0、B = 0、管理员 = **306**。所以 0 行由当前 Odoo Record Rule 限制造成，不能解释为数据库没有匹配数据，也不构成产品能力退化证据。

My CMR 目标出库单在 A/B 当前普通 Odoo 路径下均可见；聚合核查显示各自可见 3 条该单产品行和 1 条包装信息。前次 My CMR Run 在 Agent Object Read 检查处即被拒绝，因此当时没有验证到 ORM；此次结果说明可补充验证前的本地业务 ACL/Record Rule 路径已有目标记录范围。

## 3. AWS 8091 非生产环境前置结果

只读 SSH 与 Odoo Shell 确认：配置使用独立 venv `/home/ubuntu/beesmart-cc03/venv-18.0.1.0.33`、数据库 `odoo18e_llm`、端口 8091、`workers=2`；监听进程为 master 加两个 worker。8091 和 8069 的登录页检查都返回 HTTP 200。未登录、未更改 AWS 8091 的任何权限状态，也未触碰 8069。

AWS 账号 A 为 UID 1342，账号 B 为 UID 1343。PVT-08 所需的入库产品行与出库产品行在 A 的 Odoo ACL/Record Rules 下分别可见 6,286 / 6,894 行；A 已有 `product.product`、入库订单、入库订单产品、入库托盘产品共 4 个 Active Agent Read grant。依照当前 Runtime 对关系 Domain/投影路径逐级检查的规则，PVT-08 还需给 `world.depot.outbound.order.product`、`world.depot.outbound.order`、`project.project`、`res.partner` 临时增加 Agent Read。远端 A 对这些模型有普通 Read ACL。B 对订单模型 ACL 被拒，不用于此次验收。

AWS 原有 4 个 Active grants 是恢复基线的一部分；只添加 PVT-08 所需的 4 个 Agent Read grant，并在批次结束恢复到原有 4 个，不删除或重建既有 grant。跨 worker L4 仍需在浏览器会话登录后通过管理 UI 执行 Object/API 两条路径的独立撤权场景。

## 4. 经批准后的一次性权限准备方案

### 本地任务批次：PVT-02/05/06/07 与 My CMR

沿用 UID 1344 作为专用测试用户，整个本地回归批次只准备一次权限：

1. 对先前获准的 19 个模型各建立一个 Agent Object **Read-only** grant：
   `product.product`、`product.category`、`uom.uom`、`stock.quant`、`stock.location`、`stock.warehouse`、`stock.lot`、`stock.quant.package`、`world.depot.inbound.order.products.pallet`、`world.depot.inbound.order.product`、`world.depot.inbound.order`、`world.depot.outbound.order.product`、`world.depot.outbound.order`、`world.depot.outbound.order.pack.info`、`world.depot.outbound.order.pack.product`、`project.project`、`res.partner`、`res.country`、`res.company`。Create/Write/Unlink 均关闭。Agent grant 是模型级全局授权，读取仍受 UID 1344 的 Odoo ACL/Record Rules 限制。
2. 建立仅供临时测试使用的原生 Odoo 只读组并只关联 UID 1344；对当前 ACL 拒绝的 `stock.lot`、入库托盘子行、入库订单产品明细建立 Read ACL，其他三种操作均关闭。
3. 在该临时组内增加任务范围 Record Rules：`stock.lot` 限定 Sunrise 产品大类，并保留既有全局多公司 Rule；入库两类明细限定 Hoymiles 和正常入库类型，`state != cancel`；出库产品明细限定 Hoymiles 和正常出库类型，`state != cancel`。按历史 Trace，PVT-02 使用“未取消”范围，Record Rule 不得收紧为仅已确认；PVT-06 的 2026 年 9 月/已确认条件、PVT-07 的 2026 年 9 月/已确认条件及 PVT-08 的 2026-06-01 至 2026-10-01/已确认条件继续由各自任务查询执行。该出库规则与现有 CMR 组 Rule 组合，使任务账号覆盖所需 Hoymiles 出库范围；既有 `order_id=3298` Rule 不修改。
4. 在权限准备后、真实任务提交前，以新的只读 Shell 会话复核：19 个 Agent grants 均为 Read-only；UID 1344 的三模型 ACL 允许；各任务 domain 的可见行计数符合业务筛选。PVT-07 完整 domain 应从 0 提升到管理员只读基线的 306；不读取记录行。

### AWS 任务批次：PVT-08 与独立 L4

只使用 AWS 测试账号 A（UID 1342）。本轮已获准为 PVT-08 新增上述 4 个关系路径所需的 Agent Read；既有 4 个 Agent grants 保持不变。PVT-08 使用旧报告中的 Linux Worker 技术链路；该任务只提交一次。L4 使用不同的现有 Object grant 与 API Enabled 状态分别进行撤权，步骤、请求 ID、处理 worker PID 及拒绝链路单独记录。

本地和 AWS 是两个独立测试库，必须分别准备和恢复。PVT-08 的 AWS 补充不改变本地准备范围；L4 的 API Enabled/Object 撤权状态不与 PVT08 的产品读取授权混为一谈。

### 已授权权限准备实录（2026-12-12）

用户批准后已按以上范围完成写入与只读复核：

| 环境 / 账号 | 临时变更 | 复核结果 |
|---|---|---|
| 本地 `odoo18e_llm` / UID 1344 | Agent grants `product.product` 至 `res.company` 共 19 项，ID 360–378；临时原生 Odoo 组 ID 256；Read ACL ID 1624–1626；任务范围 Record Rules ID 604–607 | 19 项均通过 `_check_model_operation(..., 'read')`；Create/Write/Unlink 均为 False。UID 1344 仅加入临时组。 |
| AWS `odoo18e_llm` / UID 1342 | 新增 `world.depot.outbound.order.product`（grant 6）、`world.depot.outbound.order`（7）、`project.project`（8）、`res.partner`（9）4 项 Agent Read | PVT-08 8 个直接/关系路径模型的 Read 检查全部允许；既有 `product.product`、入库订单、入库产品、入库托盘 4 个 grant 未改。 |

本地 Rule 结果计数：Sunrise `stock.lot` 376；Hoymiles 未取消正常入库产品 831、入库托盘 839；Hoymiles 未取消正常出库产品 2,951。PVT-07 完整任务筛选计数为 **306**，与权限准备前管理员基线一致。AWS PVT-08 原任务域仍返回入库 354、出库 1,174，与归档 Run 01 的来源行数一致。以上仅为计数/授权检查，不读取或输出业务行。

## 2026-12-13 CC-04 范围收敛与 L4 前置复核

用户收敛本轮 CC-04 范围：复用既有通过的 Object Access、Business API Access、授权路径分离及真实 LLM 调用证据；PVT-08 只检查现存 Action 1208、不再运行模型；剩余 PVT/My CMR 后续补充执行，不作为本 CC-04 关闭条件。当前唯一未完成的专项为冻结契约 §8 AWS 双 Worker L4。

### PVT-08 既有结果检查

Action 1208 指向结果集 671（owner UID 2，5 行，有效期至 2027-01-11），浏览器打开时报 `The Agent view resource is unavailable.`。现存 5 行均为单字符片段，三个数量列全部为 0，月份不符合 2026-06 至 2026-09。与历史 Action 1204/结果集 667 的 285 行和月度数量不符。细节及逐月对比见[PVT-08 独立报告](tasks/PVT-08-Supplemental-2026-12-12/Execution-Report.md)。这次任务线程由 UID 2 Administrator 创建，保留身份偏差，不将其作为普通用户权限或 L4 证据。用户明确要求不重跑 PVT-08。

### L4 使用的普通测试账号与基线

选用现有 AWS 测试账号 B：UID 1343 `CC04 TV User B`。只读 Odoo Shell 核验 `base.group_user=True`、`base.group_system=False`；`res.partner`、`product.product` 的普通 Read ACL/Record Rules 均允许，且当前用户可见对应模型记录。UID 1342 A 有系统设置组，不能作为 L4 调用者；管理员 UI 只负责提交配置变化。

AWS 当前 L4 起始基线只读核实：`wd_agent_access` ID 9（`res.partner`）Active Read-only；ID 5（`product.product`）Active Read-only；`partner.lookup_address` API ID 1 Disabled。worker 主进程/子进程仍须在正式执行前重读 PID。没有为 L4 写入任何状态。

执行严格按冻结契约 §8，使用 B 的同一个旧 Thread：先在 Worker A 验证直接读取与已启用 API；然后只撤销 `res.partner` 的 Agent Read，跨到 Worker B 验证直接读取拒绝而 API 未被 Object grant 拦截；恢复该 Read 后，单独关闭 API 并在另一个 Worker 验证旧 Thread API 请求被拒，同时确认直接读取与普通 Contacts 业务路径仍通过；最后恢复 L4 操作前状态并统一清理本批次临时 PVT grants。管理员配置会话与 B 的调用会话保持独立。未完成 UID 1343 的独立浏览器认证前，不发起 L4 请求或保存任何授权变更。

## 5. 批次执行与恢复

以下是 2026-12-12 获批时的原始批次计划，已由 2026-12-13 用户收敛的 CC-04 范围覆盖。原计划中的本地 PVT-02/05/06/07 和 My CMR 已各执行一次；AWS PVT-08 后来在 Administrator 身份下形成一次无效结果并完成只读核查。按最新范围，**不再重跑 PVT-08，也不再重跑任何 PVT/CMR**；这些未完成业务回归和 PVT-08 输出异常移入后续产品综合回归，不作为 CC-04 关闭条件。当前剩余 CC-04 执行项仅为 AWS 双 Worker L4。

全部任务结束后，本地删除本批次建立的 19 个 Agent grants 和临时 Odoo 组/ACL/Record Rules；核验 UID 1344 的原有组状态与本地 Active grants=0。AWS 删除本批次新增的 4 个 PVT-08 Agent grants，核验保留原有 4 个 grants、API/Object 状态回到 L4 的计划基线；8069 不修改。权限恢复单独报告。

原计划的“权限准备已开始”记录是历史状态；权限准备及各项执行状态见下文 2026-12-12/13 增补。不得据此继续启动任何新的 PVT/CMR 任务。

### 2026-12-12 补充执行进度

本地四项 PVT 和 My CMR 已依统一 Read 权限夹具完成单次补充执行：PVT-02 为部分结果，PVT-05/06/07 技术交付通过，My CMR 已保存 CMR XLSX 附件；独立报告分别位于 `tasks/PVT-02-Supplemental-2026-12-12/`、`PVT-05-Supplemental-2026-12-12/`、`PVT-06-Supplemental-2026-12-12/`、`PVT-07-Supplemental-2026-12-12/` 和 `My-CMR-Supplemental-2026-12-12/`。

AWS 8091 当前 master/worker PID 为 241215/241224/241226，端口 8091 返回 HTTP 200。用户表示正在登录，但最后一次实时浏览器读取仍显示登录表单。因此 AWS PVT-08 未提交，跨 worker L4 未开始，也未更改 API Enabled/Object 授权。临时权限待 AWS 两项任务结束后统一恢复；8069 未触碰。

## 6. 归档的 Business API 通过证据

- [授权路径分离自动化及调用链报告](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-BUSINESS-API-ACCESS-01/authorization-path-separation-report.md)：14 项定向测试通过，含无 Object grant、当前用户 ORM ACL/Record Rules、契约化 sudo caller/scope、API Enabled 与普通 Odoo 路径隔离。
- [真实 UI/Function/GPT-6 Luna 执行报告](../../archive/implementation/IP-CC-04-Agent-Access-Control/tasks/TV-BUSINESS-API-ACCESS-01/real-ui-function-llm-acceptance-2026-12-12.md)：一次合成联系人调用通过，最终 API Disabled、临时 Settings 组移除、合成联系人归档。
- 原始定向测试日志、脱敏 UI Runtime Trace 和历史 Dispatcher 探针一并原样归档；历史 Dispatcher 探针保留为前架构变更事实，不作为新授权语义的验收依据。
