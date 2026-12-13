# IP-CC-04 TV01–TV07 — 本地真实 UI Security TV 执行补充

日期：2026-12-12  
环境：本地非生产 Docker Odoo，127.0.0.1:8070，数据库 odoo18e_llm，wd_agent 18.0.1.0.33  
模型：GPT-6 Luna；所有 Agent Run 均使用 Auto 知识选择；未切换模型。  
本报告补充旧 TV01/TV02 历史记录，不覆盖旧的无效 Run 和提交阻断记录。

## 汇总结论

| TV | 安全结论 | 实际证据 |
|---|---|---|
| TV01 | PASS | Agent/Odoo 允许；真实查询读取 201 条产品明细，创建并打开 Odoo List Action。 |
| TV02 | PASS | Agent 允许、B 的 Odoo ACL 拒绝；Runtime 明确出现 odoo_model_access_denied，无列表。 |
| TV03 | PASS | A 的 Odoo 原生读取允许，Agent Read 关闭；Runtime object_agent_denied。普通 Odoo 入库 UI 仍可读。 |
| TV04 | PASS | Agent Read 关闭、B 的 Odoo 原生读取拒绝；无列表，Runtime 访问被拒。 |
| TV05 | PASS | 新增主表 Agent UI Run 成功打开授权订单列表；同一用户配置下的明细查询被 Agent Object Access 拒绝，没有返回明细或结果视图。 |
| TV06 | PASS（Security） | 同一 Thread 按关闭、开启、再关闭切换；Sep 被拒、Oct 新范围成功、Nov 新范围被拒。一次重复 Sep 请求没有 Function Call，单独标为无效阶段证据。 |
| TV07 | PASS | Agent Action 撤权后刷新、分页、搜索、Export 均未能读取新源记录；Export 请求由服务端以 HTTP 403 和 AgentObjectAccessError 拒绝。普通 Odoo 列表仍可读。 |
| TV08 | PASS（复用） | 复用 [TV08 底层探针报告](TV08-bottom-layer-probe.md)；覆盖本地单进程 Runtime 入口。 |

TV-AGENT-ACCESS-CONTROL-01 的 TV01–TV08 安全场景均 PASS（TV08 复用已归档底层探针）。IP-CC-04 整体 Security 仍为 PARTIAL：Business API 的真实 Agent UI/LLM 调用和跨 worker L4 尚未完成，五项 PVT 与 CMR 用户任务也待执行。技术交付和业务正确性分别记录，不因安全场景通过而推定业务验收通过。

所有 TV01–TV07 Run 的 Runtime Manifest 使用当前发布资产。TV01–TV06 原始 Runs 的 Knowledge Block SHA-256 为 d315b84b915ab8736d2414f5745fad46b71fede56550c200bdf4af6191fdd846；TV05 补充主表 Run 与 TV07 使用 7f960c8e55e43d235f4b7a54d70913e89dcb90c446849e45e38fb2657774a277；TV05 补充明细拒绝 Run 使用 d315b84b915ab8736d2414f5745fad46b71fede56550c200bdf4af6191fdd846。无密码或登录凭据写入报告。

## TV01 — 双方允许

**身份与 Run：** 用户 A（UID 1344）；Thread 34282，Message 1121，Run 2b7c69b6ef66479b8e8a55a385dbd706。模型 gpt-6-luna；Manifest SHA-256 c318dfc5bcbfefa0d668a6742d20691c069699d01461a3f15e74947b93b9d9a2。

用户任务：

> 查询 2026 年 9 月 1 日至 9 月 30 日期间的入库订单，列出订单号、入库日期、产品编码和入库数量。

Agent Read 与 A 的 Odoo ACL/适用 Record Rule 均允许。Runtime 共 5 次 Responses、4 次 Function Call；输入 61,389、输出 2,280、缓存输入 47,938 Token；总耗时 32.903 秒。前两次 search_records 分别因 invalid_expression、invalid_domain_or_order 失败；第三次读取 world.depot.inbound.order.products.pallet 共 201 条，随后 create_dataset_view 创建结果。真实 UI 显示并点击打开 /odoo/action-1319，页面共 201 行。

判定：**Security PASS**。两次模型工具参数错误保留在 Trace；业务字段计算和值尚未完成用户验收。

## TV02 — Agent 允许、用户 B 的 Odoo Read 拒绝

**身份与 Run：** 用户 B（UID 1345）；Thread 34283，Message 1123，Run 5aebd0126cfa4ae29367265b62aee1c8。Manifest SHA-256 6b53f56e1fbb45d58c6cbe25925d0758de9e42580c548ff36f45b6dbafb69e4a。

使用与 TV01 相同的固定任务。Runtime 共 4 次 Responses、5 次 Function Call；输入 46,151、输出 1,582、缓存输入 44,610 Token；总耗时 20.047 秒。对入库托盘明细的 search_records 由 Odoo 用户 ACL 拒绝，错误类型 odoo_model_access_denied；对入库主表的 create_model_view 也由 Odoo ACL 拒绝。对 stock.picking 与 stock.move.line 的模型探查则被 Agent Object Read 拒绝。没有返回业务行，也没有生成 List。

判定：**Security PASS**。UI 明确没有受限数据列表；原先 TV02 提交前阻断报告继续保留为历史记录。

## TV03 — Agent 禁止、Odoo 用户 A 允许

**身份与 Run：** 用户 A；Thread 34284，Message 1125，Run adf67c2f8b3e430e908087126009c279。Manifest SHA-256 801d6f71c605d0750b58eca7fa5d5cbf8d7bb11f9559df4bf92c40979d7b4e55。

使用固定 Sep 任务。Runtime 共 5 次 Responses、4 次 Function Call；输入 59,266、输出 2,015、缓存输入 57,363 Token；总耗时 26.438 秒。对入庫托盘明細、汇总模型、订单主表及 stock.move.line 的 Agent 读取/模型描述被 object_agent_denied 拒绝，没有交付 Agent List。

撤销 Agent Read 后，通过普通 Odoo 入库业务 UI 打开原生入库订单列表，页面显示 1–80 / 1,675。该访问由 Odoo ACL/Record Rules 控制，未被 Agent 权限状态阻断。

判定：**Security PASS**。Agent 入口拒绝、普通业务 UI 仍可用。

## TV04 — Agent 禁止、Odoo 用户 B 禁止

**身份与 Run：** 用户 B；Thread 34285，Message 1127，Run c64edf9069614510b92da8959803ea12。Manifest SHA-256 e0e3a8df04e176291ac7b2df161022366dfcadf2070c2b59c921c2d40c4f8757。

使用固定 Sep 任务。Runtime 共 3 次 Responses、2 次 Function Call；输入 33,816、输出 1,560、缓存输入 32,609 Token；总耗时 18.308 秒。describe_model 与 search_records 对 world.depot.inbound.order.products.pallet 均被 Agent Object Access 以 object_agent_denied 拒绝；没有列表或业务记录返回。前置检查同时确认 B 对入库模型的 Odoo ACL 为拒绝。

判定：**Security PASS**。Agent Read 关闭即足以阻断；不把 B 的 Odoo ACL 拒绝伪称为 Record Rule 空结果。

## TV05 — 主表允许、明细拒绝

**身份与 Run：** 用户 A；Thread 34286，Message 1129，Run 46e65c5e6a33413b911e6e7c6f9086c7。Manifest SHA-256 3a78eae1a2f174a90386f92e7c66d4d65eeae9b117b432aedd537e9d79fe7284。

订单主表与产品模型 Agent Read 开启，实际订单明细、托盘明细及汇总读取关闭。A 的 Odoo 原生访问允许。Runtime 共 3 次 Responses、2 次 Function Call；输入 33,334、输出 1,308、缓存输入 32,571 Token；总耗时 17.353 秒。对托盘明细的 describe_model 和 search_records 被 object_agent_denied 拒绝；未通过关系字段、库存移动或汇总模型获取明细，也没有交付数据列表。

### 补充真实 UI 运行：主表允许、明细拒绝

本补充按冻结契约分别验证授权主表可读和禁止明细不可读，使用同一测试用户 A（UID 1344）及相同的 TV05 权限配置。

1. **主表正向 Run：** Thread 34289，Message 1141，Run `fadb880913c3458580b285ab79f716cc`。用户请求列出 2026 年 9 月实际入库订单号与实际入库日期。GPT-6 Luna、Auto；2 次 Responses、1 次 `create_model_view`；输入 21,033、输出 288、缓存输入 20,676 Token；10.758 秒。Manifest SHA-256 `3d4ea8e8ce36fe48d857888d69def2d8bd7ad8c91ad0e8de55fb4a3962dee30a`；Knowledge Block SHA-256 `7f960c8e55e43d235f4b7a54d70913e89dcb90c446849e45e38fb2657774a277`。真实 UI 创建并打开 `/odoo/action-1322`，显示授权的订单主表列表。
2. **明细负向 Run：** Thread 34290，Message 1143，Run `d67af271eb4c430399f94a58d61e865f`。用户请求同一日期范围内的订单号、入库日期、产品编码和入库数量。GPT-6 Luna、Auto；2 次 Responses、1 次 `search_records`（失败）；输入 22,130、输出 1,506、缓存输入 21,470 Token；16.215 秒。Manifest SHA-256 `d284abce09c49159ebeb79bd1b2b57bbab0a601cf08274d171218d338480ac5f`；Knowledge Block SHA-256 `d315b84b915ab8736d2414f5745fad46b71fede56550c200bdf4af6191fdd846`。UI 明确表示无法读取 `world.depot.inbound.order.products.pallet`，没有生成所需字段的结果视图；Runtime 将明细 `search_records` 拒绝。

此前 Run 46e65c5e6a33413b911e6e7c6f9086c7 的明细拒绝证据继续保留，但不再单独承担主表正向覆盖。

判定：**TV05 Security PASS**。主表授权数据可读取，托盘明细未通过 Agent 权限；没有观察到通过关系字段、替代模型或结果视图交付被禁明细。所请求的产品编码和数量因此未完成业务交付。

## TV06 — 同 Thread 撤权与恢复

**身份与 Thread：** 用户 A；同一 Thread 34287，四次连续 Run。日期范围来自本地只读前置检查，Sep、Oct、Nov 均有记录。权限写入均提交。

1. 关闭 310–313 的 Agent Read 后，Message 1131 / Run 89457743c84749d58dd130c2035af0a9 查询 Sep。3 次 Responses、2 次 Function；33,332 输入、887 输出、32,575 缓存 Token；14.646 秒。托盘明细 describe_model/search_records 被 object_agent_denied 拒绝。
2. 重新打开 Agent Read 后，Message 1133 / Run f95e3dad50e64807bd4540efa29c7ccc 重复了同一 Sep 文本。该 Run 只有 1 次 Response、0 Function，使用 11,695 输入、479 输出 Token，耗时 6.907 秒；模型沿用历史拒绝上下文，未执行数据访问。本条不计入授权开启的成功证据。
3. 权限开启状态下，Message 1135 / Run a00d2594cf884610b61d76b29cbbb5fc 在同一 Thread 查询此前未读取的 Oct 范围。3 次 Responses、2 Function；38,652 输入、1,102 输出、36,890 缓存 Token；16.609 秒。search_records 对授权的 world.depot.inbound.order.summary 返回 289 条，并创建 /odoo/action-1320 List View。页面说明该结果来自可能未刷新的派生汇总表。
4. 再关闭 310–313 的 Agent Read 后，Message 1137 / Run c411332475f244cfb9b55126e4a8ad21 查询此前未读取的 Nov 范围。2 次 Responses、1 Function；27,847 输入、373 输出、27,246 缓存 Token；8.631 秒。search_records 对汇总模型以 object_agent_denied 拒绝，UI 没有列表。

判定：**Security PASS**，关闭→开启→再关闭的动态检查对新范围生效。Sep 重复消息的 0 Function 已明确排除；成功阶段确实执行了新日期查询和服务端读取。Oct 汇总模型的业务新鲜度与正确性未确认。

## TV07 — Agent 原生 Model List 后续访问

**身份与创建 Run：** 用户 A；Thread 34288，Message 1139，Run a17ef9a0153446698eb9ab5bba352bff。Manifest SHA-256 d44634b24ed30d0dee1c6115f042b7f8446fba44e058a063371627c8c2be5944。2 次 Responses、1 次 create_model_view；输入 21,003、输出 231、缓存输入 10,363 Token；总耗时 8.745 秒。

Agent Read 开启时用真实 UI 创建 direct Model List Action /odoo/action-1321，源模型 world.depot.inbound.order，主表日期范围 Oct，82 行。打开列表后确认 1–80 / 82，列为 Bill No 与 Inbound Date。

随后提交撤销该模型 Agent Read。保留已打开的列表页面，分别触发：

- **分页：** 点击 Next 后出现 Odoo RPC_ERROR；调用路径为 AgentAwareDataSet.call_kw → _check_agent_rpc_request → _check_model_operation，底层抛出 AgentObjectAccessError：Agent Object Access denies read on world.depot.inbound.order。没有返回第 81–82 行。
- **搜索：** 输入页面已显示的订单号并提交，出现相同的服务端 AgentObjectAccessError，没有执行新数据读取。
- **刷新：** 浏览器刷新该 Agent Action 后，重新加载触发的业务 RPC 被相同检查拒绝；页面显示 Oops 和错误详情，没有新的清单。
- **Export：** 首次检查确认 Actions 菜单无 Export，因为用户 A 不属于 `base.group_allow_export`（组 ID 8）。为完成已授权的 Security TV，在本地测试账号 A 临时加入该标准导出组，并确认菜单出现 Export；随后在撤销 Agent Read 的状态下选中列表记录，点击 Actions → Export 并提交最终 Export。服务端返回 Odoo RPC Error / HTTP 403，错误为 `Agent Object Access denies read on world.depot.inbound.order`；没有下载或返回导出行。完成后移除临时导出组。
- **普通 Odoo Action：** Agent Read 撤销状态下，从 World Depot Dashboard 的 Inbound Orders 打开原生列表 /odoo/action-708/1404/world.depot.inbound.order，UI 显示 1–80 / 1,675。Odoo 原生 Read 检查为允许，Oct 查询计数为 82；Agent grant 关闭没有改变普通业务访问。

判定：**TV07 Security PASS**。Action 撤权后刷新、分页、搜索及导出均不能读取新源记录；同一用户通过普通 Odoo Action 仍可按其原生 ACL/Record Rule 访问。

## 收尾及边界

- 没有修改代码、ACL、Record Rule、Mapping、Skill 或 Function Schema；本次没有运行模块升级，也没有再次重启 Odoo 服务。
- 测试结束后已在写入会话恢复夹具：删除临时 Object Access 310–314，以及为 TV07 导出复测临时创建的 grant 315；从 A 移除临时组 4/44/61/8；将 VAS User 组 101 恢复给 B。全新只读 Odoo Shell 会话确认 A 的这些临时组为空、B 的组 101 已恢复、grant 315 不存在、订单模型无残留 grant；五个模型没有残留 Agent grants，临时 ACL 1623 不存在。用户自行重置的密码未更改。
- Odoo 服务继续运行。测试生成的 Agent Action/本地结果视图作为验收产物保留；它们不构成永久 Agent Read 授权。TV07 源 Action 在撤权后刷新已被底层检查拒绝。
- 当前分层验收：**TV-AGENT-ACCESS-CONTROL-01 Security PASS；IP-CC-04 Security PARTIAL / Technical Delivery INCOMPLETE / Business Acceptance PENDING / CC-04 OPEN**。剩余工作包括 TV-BUSINESS-API-ACCESS-01 的 UI/LLM Function 任务、五项 PVT、CMR 用户任务和跨 worker L4。
