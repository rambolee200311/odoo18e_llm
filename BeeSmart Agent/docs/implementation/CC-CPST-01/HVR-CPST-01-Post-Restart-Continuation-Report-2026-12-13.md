# HVR-CPST-01 — AWS 8091 配置修复及后续执行报告

| 项目 | 结果 |
|---|---|
| 日期 | 2026-12-13（Asia/Shanghai） |
| 环境 | AWS 直接部署，`3.79.7.8`，数据库 `odoo18e_llm`，HTTP 端口 8091 |
| 测试用户 | CC04 TV User B，UID 1343，普通用户 |
| Thread | `23401`，所有者 UID 1343，Conversation `conv_6b1e8b0bef6481969c1f32c5053b4d00010c4039dd4ee08b` |
| 结果 | Round 1–5 已成功完成并持久化；Create Skill 后续步骤因 8091 部署版本缺少该 UI/JS 功能而阻塞 |
| 工程范围 | 修复 8091 配置并重启；没有修改或部署产品代码，没有操作 Docker、宝塔面板或 8069 |

本报告记录前次 worker 超时后的配置修复及 HVR 继续执行。此前失败的两次尝试仍保留在[原始 Round 1 报告](HVR-CPST-01-Round-01-Execution-Report-2026-12-13.md)中；本报告不改写其历史结果。

## 1. 8091 的 120 秒超时原因和修复

- 原 8091 主进程 PID `241215` 使用 `/home/ubuntu/beesmart-cc03/odoo.conf`，命令行没有设置时间限制；该配置文件也没有 `limit_time_real` 项。
- 用 Odoo 自身配置解析器读取原配置，实际有效值为 `limit_time_real=120`、`http_port=8091`、`workers=2`、`db_name=odoo18e_llm`。部署源码 `odoo/tools/config.py` 将 `limit_time_real` 默认值设为 120 秒。因此，同一时段日志中的 `WorkerHTTP ... timeout after 120s` 是此默认值实际生效的结果。
- 前次失败运行 `run_id=6c3882e901fc4cf6bc187cf0bbdd37fe` 于 11:46:06.736 UTC 启动；Odoo 在 11:48:05.771 UTC 记录 Worker 120 秒超时并终止请求。该请求事务没有提交，数据库中没有该次消息或附件。
- 已在 8091 专用配置的 `[options]` 段设置 `limit_time_real = 1800`。配置文件权限仍为 `0600`，所有者为 `ubuntu`。
- 该部署没有独立的 Odoo systemd service unit；原进程属于退出 SSH 会话留下的 transient scope。已向确认过的 8091 主进程发送 `SIGTERM`，再按同一虚拟环境、代码入口和配置文件以脱离 SSH 会话的方式启动 PID `265244`。
- 重启后用 Odoo 配置解析器确认有效值为 **1800 秒**，端口仍为 8091，Worker 数为 2，数据库仍为 `odoo18e_llm`；远端 `http://127.0.0.1:8091/web/login` 返回 HTTP 200。
- 重启前后 8069 均由原 PID `181611` 监听 `0.0.0.0:8069`，没有向其发送信号或操作该实例。8091 新 PID 监听 `127.0.0.1:8091`。

修复后执行的五个 HVR 任务均写入 `task_completed` 终态，耗时最长 107.446 秒，没有复现 120 秒 Worker 终止。

## 2. 测试用户读取权限前置核实

UID 1343 对 Round 1–5 所需模型的 Odoo Read ACL 通过。对 14 个相关模型执行了当前用户 Odoo Read 与 Agent Object Read 的只读组合核验，全部通过；未查询业务记录值，也未运行隔离性验收。

为补齐前置条件，恢复了先前批准、原本已经存在且仅有 Read 的 6 条 Agent Object Access 记录：

| Grant ID | 模型 | Agent Read | Create / Write / Unlink |
|---:|---|---|---|
| 17 | `world.depot.outbound.order.pack.info` | Active | 均关闭 |
| 18 | `world.depot.outbound.order.pack.product` | Active | 均关闭 |
| 19 | `res.country.state` | Active | 均关闭 |
| 20 | `product.template` | Active | 均关闭 |
| 21 | `product.category` | Active | 均关闭 |
| 22 | `stock.location` | Active | 均关闭 |

其他本轮所需的已启用 Read grant 为：`world.depot.outbound.order`、`world.depot.outbound.order.product`、`res.partner`、`res.company`、`res.country`、`stock.warehouse`、`product.product` 和 `uom.uom`。没有新增 Odoo ACL、修改 Record Rule 或启用写权限。六条临时 grant 仍保持 Active，待 HVR 完成后按原授权统一恢复。

另外，用户在当前已部署版本中对 `wd.agent.knowledge.document` 的 Read、Create、Write ACL 均通过；Create Skill 按钮缺失并非由该用户的 Private Skill ACL 引起。

## 3. Round 1–5 持久化和交付状态

五轮均在同一个 Auto Knowledge Mode Thread `23401` 中分别提交。数据库确认 Thread 所有者 UID 1343、Conversation ID 已写入、共有 10 条消息；5 条用户消息和 5 条 Assistant 回复均持久化。每轮均有独立 `run_id`、GPT-6 Luna Response 和 XLSX 附件。

| 轮次 | Run / User Message | Runtime 起止时间（UTC） | 用时 | Responses | Function Calls | Hosted CI | Input / Output / Cached Input tokens | 输出附件 |
|---:|---|---|---:|---:|---:|---:|---:|---|
| 1 | `36c778a8383f4ba99e1058ac0d2c0cf7` / `276` | 12:09:46.406–12:11:33.852 | 107.446 s | 9 completed | 15 completed，1 failed 后恢复 | 17 completed | 113,360 / 7,625 / 91,877 | ID 17816，`CMR_OO202611092750.xlsx`，9,217 bytes |
| 2 | `de11d0aa031146c7a71176e920e3352e` / `278` | 12:12:46.032–12:13:22.049 | 36.017 s | 6 completed | 5 completed | 1 completed | 162,298 / 1,065 / 134,250 | ID 17817，同名 XLSX，9,157 bytes |
| 3 | `28dea93147484c2c807b8ec433a5ce95` / `280` | 12:14:24.224–12:14:45.843 | 21.619 s | 2 completed | 2 completed | 2 completed | 45,759 / 1,837 / 21,025 | ID 17818，同名 XLSX，9,173 bytes |
| 4 | `a22536d00e454340b140d18659d17857` / `282` | 12:15:08.490–12:15:37.107 | 28.617 s | 2 completed | 1 completed | 4 completed | 48,748 / 1,956 / 22,998 | ID 17819，同名 XLSX，10,924 bytes |
| 5 | `8151433781cd42379b954cf986aa881e` / `284` | 12:15:53.828–12:17:15.760 | 81.932 s | 1 completed | 0 | 10 completed | 39,391 / 10,885 / 22,998 | ID 17820，`CMR_OO202611092750.xlsx`，10,969 bytes |

上述五轮合计 20 个已完成 Responses，累计 **409,556 input、23,368 output、293,148 cached input tokens**；34 个 Hosted Code Interpreter 调用均为 `completed`。Function Calling 共 24 次：23 次 `function_call_completed`，1 次异常后恢复。日志没有可核实的美元费用或 Hosted CI 费用明细，因此不估算金额。

### Responses 明细

以下时间为 Responses 完成时间（UTC）；Token 列依次为 Input / Output / Cached Input。Hosted CI 列为该 Response 输出中的已完成调用数。

| 轮次/# | Response ID | 完成 UTC | Tokens | Hosted CI |
|---|---|---|---:|---:|
| R1/1 | `resp_010c4039dd4ee08b006b1e8b0d4c208196963dbce9b231987a` | 12:10:01.471 | 7,878 / 458 / 7,500 | 4 |
| R1/2 | `resp_010c4039dd4ee08b006b1e8b1a2e7081969be04329de8d1a37` | 12:10:17.318 | 14,563 / 447 / 7,500 | 5 |
| R1/3 | `resp_010c4039dd4ee08b006b1e8b296c088196951245479c886b70` | 12:10:21.799 | 9,502 / 140 / 8,974 | 0 |
| R1/4 | `resp_010c4039dd4ee08b006b1e8b2e05d481969f6d870f8284b56c` | 12:10:28.187 | 9,941 / 373 / 9,499 | 0 |
| R1/5 | `resp_010c4039dd4ee08b006b1e8b345098819688795e5e70472c31` | 12:10:34.469 | 10,808 / 241 / 9,938 | 0 |
| R1/6 | `resp_010c4039dd4ee08b006b1e8b3a98648196b30a02394714ad1a` | 12:10:45.532 | 13,080 / 703 / 10,805 | 2 |
| R1/7 | `resp_010c4039dd4ee08b006b1e8b459f78819693ed1abe7d4d69fc` | 12:10:50.932 | 12,685 / 275 / 11,406 | 0 |
| R1/8 | `resp_010c4039dd4ee08b006b1e8b4b15e4819687bb32e579ce23ef` | 12:11:03.570 | 15,326 / 1,030 / 12,682 | 2 |
| R1/9 | `resp_010c4039dd4ee08b006b1e8b57a9508196adc4edc18e4aaccf` | 12:11:32.786 | 19,577 / 3,958 / 13,573 | 4 |
| R2/1 | `resp_010c4039dd4ee08b006b1e8bbf55208196ae5df6341f852c9b` | 12:12:53.884 | 26,306 / 210 / 0 | 0 |
| R2/2 | `resp_010c4039dd4ee08b006b1e8bc5f9348196921df99f355ce7c2` | 12:12:58.389 | 26,642 / 62 / 26,275 | 0 |
| R2/3 | `resp_010c4039dd4ee08b006b1e8bca7bd481968c56d892fbca3127` | 12:13:03.105 | 26,798 / 74 / 26,639 | 0 |
| R2/4 | `resp_010c4039dd4ee08b006b1e8bcf32b88196b498b2b5b40d7c04` | 12:13:07.726 | 27,183 / 63 / 26,795 | 0 |
| R2/5 | `resp_010c4039dd4ee08b006b1e8bd3d37c8196b7a1f11f2d3c88c1` | 12:13:12.467 | 27,364 / 181 / 27,180 | 0 |
| R2/6 | `resp_010c4039dd4ee08b006b1e8bd88e0c819682274db59fd02623` | 12:13:20.777 | 28,005 / 475 / 27,361 | 1 |
| R3/1 | `resp_010c4039dd4ee08b006b1e8c20cc008196ac46a5fae9a0ce48` | 12:14:30.951 | 21,070 / 286 / 0 | 0 |
| R3/2 | `resp_010c4039dd4ee08b006b1e8c27154c8196a1b8ab7f090b7d7a` | 12:14:44.577 | 24,689 / 1,551 / 21,025 | 2 |
| R4/1 | `resp_010c4039dd4ee08b006b1e8c4d148c81969c101bbc5da0c71a` | 12:15:17.143 | 23,057 / 448 / 0 | 0 |
| R4/2 | `resp_010c4039dd4ee08b006b1e8c55400c819698b167c390c11ca4` | 12:15:35.907 | 25,691 / 1,508 / 22,998 | 4 |
| R5/1 | `resp_010c4039dd4ee08b006b1e8c7ac2148196adb9732e408a3f4a` | 12:17:14.560 | 39,391 / 10,885 / 22,998 | 10 |

### Function Calling 明细

`describe_model` 行列出模型和字段数；`search_records` 行列出模型、请求字段、domain 的字段/操作符、返回行数及 Runtime 记录的 `tool_elapsed_ms`。domain 的具体业务值不在此展开。所有时间为 UTC。

| 轮次 | 序号 | 调用 / 模型 | 参数概要 | 返回 / 耗时 | 结果 |
|---|---:|---|---|---|---|
| R1 | 1 | `describe_model` / `world.depot.outbound.order` | 23 个字段 | schema / 11 ms | completed |
| R1 | 2 | `describe_model` / `world.depot.outbound.order.product` | 4 个字段 | schema / 4 ms | completed |
| R1 | 3 | `search_records` / `world.depot.outbound.order` | domain `billno =`；23 个字段 | 9 ms | `AgentObjectAccessError` |
| R1 | 4 | `search_records` / `world.depot.outbound.order` | domain `billno =`；22 个字段 | 1 row / 56 ms | completed |
| R1 | 5 | `describe_model` / `product.product` | 6 个字段 | schema / 13 ms | completed |
| R1 | 6 | `describe_model` / `world.depot.outbound.order.pack.info` | 5 个字段 | schema / 4 ms | completed |
| R1 | 7 | `describe_model` / `world.depot.outbound.order.pack.product` | 4 个字段 | schema / 3 ms | completed |
| R1 | 8 | `search_records` / `world.depot.outbound.order.product` | `outbound_order_id.billno =`；outbound_order_id, pallets, product_id, quantity | 3 rows / 25 ms | completed |
| R1 | 9 | `search_records` / `world.depot.outbound.order.pack.info` | `outbound_order_id.billno =`；count, outbound_order_id, pack_product_ids, total_quantity | 1 row / 15 ms | completed |
| R1 | 10 | `describe_model` / `res.partner` | 9 个字段 | schema / 9 ms | completed |
| R1 | 11 | `describe_model` / `stock.warehouse` | 3 个字段 | schema / 4 ms | completed |
| R1 | 12 | `describe_model` / `product.product` | 5 个字段 | schema / 1 ms | completed |
| R1 | 13 | `search_records` / `res.partner` | domain `id in`；9 个字段 | 3 rows / 7 ms | completed |
| R1 | 14 | `search_records` / `stock.warehouse` | domain `id =`；name, partner_id | 1 row / 6 ms | completed |
| R1 | 15 | `search_records` / `product.product` | domain `id in`；5 个字段 | 3 rows / 10 ms | completed |
| R1 | 16 | `search_records` / `res.partner` | domain `id =`；7 个字段 | 1 row / 6 ms | completed |
| R2 | 1 | `describe_model` / `stock.warehouse` | 3 个字段 | schema / 7 ms | completed |
| R2 | 2 | `search_records` / `stock.warehouse` | domain `id =`；name, partner_id, company_id | 1 row / 21 ms | completed |
| R2 | 3 | `describe_model` / `res.company` | 10 个字段 | schema / 9 ms | completed |
| R2 | 4 | `search_records` / `res.company` | domain `id =`；10 个字段 | 1 row / 10 ms | completed |
| R2 | 5 | `search_records` / `res.partner` | domain `id =`；7 个字段 | 1 row / 7 ms | completed |
| R3 | 1 | `search_records` / `world.depot.outbound.order.product` | `outbound_order_id.billno =`；product_id, quantity | 3 rows / 29 ms | completed |
| R3 | 2 | `search_records` / `product.product` | domain `id in`；default_code, name, uom_id, weight | 3 rows / 8 ms | completed |
| R4 | 1 | `search_records` / `world.depot.outbound.order` | domain `billno =`；billno, load_ref | 1 row / 5 ms | completed |
| R5 | — | 无 Function Calls | — | 生成和版面处理使用 Hosted CI | completed |

R1 的一次 `AgentObjectAccessError` 后，Runtime 在 56 ms 内用后续 `search_records` 成功取得 1 条订单记录，整轮最终 `task_completed`。该失败事件仅记录异常类别；没有足够日志确定具体关系字段导致该次拒绝。没有为此新增授权或修改权限体系。

## 4. 模型响应中报告的交付内容

以下是各轮 Assistant 回复内容摘要，属于模型对其输出的描述；没有对订单业务值或 CMR 内容做独立正确性判定。

| 轮次 | 模型回复摘要 |
|---:|---|
| 1 | 返回 `CMR_OO202611092750.xlsx`；称保留模板布局，并填入订单产品、数量、收货地址、仓库地点及参考信息；Sender 先用订单 Owner。 |
| 2 | 称 Sender 改为仓库所属公司 World Depot B.V. 和发货仓库地址，Consignee 及其他内容保持不变。 |
| 3 | 称产品编码、名称和出库数量已写入；对返回为 0.0 的产品单位毛重留空。 |
| 4 | 称 Instructions 只含 Loading Reference 原始值 `SPK-1105105-1`，二维码也使用该值。 |
| 5 | 称保留前述修改，设置为 A4 纵向单页，文件名为 `CMR_OO202611092750.xlsx`。 |

Round 1 的实际下载副本：[CMR_OO202611092750_Round1.xlsx](evidence/CMR_OO202611092750_Round1.xlsx)。五轮提交与交付的 UI/DOM 证据见：

- [Round 1 附件已就绪](evidence/HVR-Round-1-post-restart-file-attached-2026-12-13.png)、[Round 1 已交付](evidence/HVR-Round-1-post-restart-delivered-2026-12-13.png)
- [Round 2 提交前](evidence/HVR-Round-2-before-submit-2026-12-13.png)、[Round 2 已交付](evidence/HVR-Round-2-delivered-2026-12-13.png)
- [Round 3 提交前](evidence/HVR-Round-3-before-submit-2026-12-13.png)、[Round 3 已交付](evidence/HVR-Round-3-delivered-2026-12-13.png)
- [Round 4 提交前](evidence/HVR-Round-4-before-submit-2026-12-13.png)、[Round 4 已交付](evidence/HVR-Round-4-delivered-2026-12-13.png)
- [Round 5 提交前](evidence/HVR-Round-5-before-submit-2026-12-13.png)、[Round 5 已交付](evidence/HVR-Round-5-delivered-2026-12-13.png)

## 5. Create Skill 阻塞及 HVR 状态

完成 Round 5 后重新加载了 8091 Thread 页面。当前 Thread 有 10 条消息，用户显示为 CC04 TV User B；顶部操作只有 Rename Thread，没有 `Create Skill`。同时已确认：

- 8091 已部署模块位于 `/home/ubuntu/beesmart-cc03/addons/wd_agent`，该路径中的 `static/src/xml/wd_agent_action.xml` 和 `static/src/js/wd_agent_action.js` 均不存在 Create Skill 按钮或 `createSkill` 实现。
- 工作区中的 `BeeSmart Agent/wd_agent` 源码包含 Thread 顶部 Create Skill 按钮和对应 JS 操作；按钮对活跃 Thread 无额外用户组显示条件。
- 测试用户的 Private Skill 文档 ACL Read/Create/Write 均通过，因此当前阻塞来自 AWS 8091 部署代码版本，不是用户组权限。
- 未将工作区代码部署到 AWS，未升级模块、未改写产品代码；这遵守了本轮“不修改产品代码”的限制。

| HVR 验收项 | 当前状态 |
|---|---|
| Security | 读取权限前置核实通过；未重复 Security TV 或记录级隔离验收 |
| Technical Delivery | Round 1–5：PASS；Create Skill UI/功能：BLOCKED（部署版本缺失） |
| Knowledge Acceptance | 未执行；没有生成、编辑、保存或发布 Skill |
| Business Acceptance | 待用户验收；业务正确性未独立判断 |

因此，本报告只能确认 HVR 的五轮 CMR 迭代已完成，不能将 HVR-CPST-01 整体标记为 PASS。Create Skill、用户编辑/保存/发布以及 Thread B 实际复用均未执行。继续这些步骤需要把工作区已有的 `wd_agent` 实现部署到 AWS 8091 并升级模块；该动作会改变远端正在运行的产品代码，本轮没有执行。
