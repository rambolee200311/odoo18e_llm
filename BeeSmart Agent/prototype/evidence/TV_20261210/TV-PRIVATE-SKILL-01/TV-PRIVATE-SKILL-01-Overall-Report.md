# TV-PRIVATE-SKILL-01 执行报告

日期：2026-12-10（Asia/Shanghai）  
环境：本地 Docker Odoo 18 CE，数据库 `odoo18e_llm`，真实 Odoo Agent UI；模块当前版本 `18.0.1.0.26`。  
总体结论：**知识隔离、组合、版本及共享机制有组件级通过证据；两次规定的 CMR 用户任务均未生成文件，TV04 的目标读取权限前提未成立；TV08 的用户 B 界面创建步骤因等待账号认证未完成。整体验收 PARTIAL，业务任务 INCOMPLETE。**

## 1. 本轮边界与执行规则

- 遵守当前项目 `AGENTS.md` 的产品验证规范及归档的架构方法论文档，复用 Knowledge Catalog、Odoo 权限与版本、Runtime、Manifest 和原生 List/Form UI。没有建设新的知识引擎、递归引用机制或业务验证器。
- 真实 CMR 用户任务只提交了 TV02 一次、TV04 一次；没有重试。
- TV02 / TV04 的完整运行请求和工具入参/结果保存在原始 Runtime 日志；本报告提供逐次调用索引和摘要。模型推理密文仍按 API 原样保存在原始日志，不在报告复制。
- 本轮未执行 PVT、未更新正式 SRS；末尾提供正式 SRS 候选条款。未提交 Git。

## 2. 变更与定向验证

### 产品最小修复

TV06 停用引用测试发现：公共 Skill 停用后，Odoo 的当前用户记录规则会隐藏被引用记录，Runtime 因而既不注入该 Skill，也没有生成约定的非阻断诊断。Runtime 现在只以提升权限读取已发布版本的公共引用元数据，用于发现失效引用；注入仍受当前用户可见、有效、已发布目录集合 `by_id` 限制。此修改不加载停用正文、不授予用户更多 ERP 数据权限、不阻断任务。版本升至 `18.0.1.0.26`。

该修复依据 TV06 可复现缺陷完成，未修改 Prompt、Mapping 正文、Skill 正文、工具 Schema、业务规则或任务路径。初次代码尝试仍漏掉 Odoo 在关系字段取值时的 `active_test` 过滤，首轮回归失败；保留失败日志后修正为在读取关联前设置上下文，再通过最终回归。

### 自动化验证

- `py_compile`：通过。
- `git diff --check`：通过。
- Knowledge/Runtime 定向 Odoo 测试：**23 tests，0 failures，0 errors**；覆盖四种知识选择模式、所有权、指定共享、直接 ID 访问、版本、撤销、单层引用、引用去重、共享 Mapping 去重、同名 Skill 与权限隔离。
- 新增/强化的测试包括：两个 Private Skill 引用同一个 Public Skill 时只解析一次，多个来源的 Mapping 只解析一次；独立共享设置互不影响；被引用 Public Skill 停用时不注入正文并返回诊断。
- 全量测试并未运行。测试启动仍会打印既有 registry 错误 `Model column.filter.field.info has no table`，但本次相关测试通过；作为既存环境问题保留，未扩修。
- 专用 TV06 Public/Private 测试 Skill 在证据保存后设为 inactive，保留不可变版本；没有清理或改动正式业务 Mapping/Skill。

## 3. TV01–TV08 结果

| 场景 | 结果 | 证据与边界 |
|---|---|---|
| TV01 Private Skill 创建 | 技术 PASS | A 在真实 UI 建立 `My CMR`（文档 ID 681），关联 Outbound Order / Stock Public Skills 与 Contact / Project Mapping；发布 v1、创建并发布 v2，能在 Composer Manual 模式选择。创建者、版本及表单截图已保存。停用/启用的权限也由自动化测试覆盖。 |
| TV02 组合与一次任务 | 知识链路 PASS；用户任务 INCOMPLETE | A 只手选 `My CMR`，Manifest 自动纳入两份 Public Skill 和四份 Mapping，去重生效。Responses 运行 11 次，工具 14 次。Hosted Code Interpreter 没有模板文件，且 A 无权读取订单产品行、包装记录、相关作业；没有创建 Excel 文件或预览。未重提。 |
| TV03 私有隔离 | L1 PASS；真实 UI 有已执行记录但缺独立截图 | A 未分享前，B/C 的 My Skills 与 Manual 选择列表中不含 A 的 Skill；直接打开私有 ID 得到 Odoo Access Error。最终 23 项测试验证 Auto / Manual / Auto + Manual / All、版本记录和伪造 ID 均遵守规则，且公共知识发现保持。当前证据目录缺少 B/C 未分享态截图。 |
| TV04 指定共享 | 分享 UI / 只读边界 PASS；CMR 任务 INCOMPLETE | A 分享给 B 后，B 能在 My Skills 和 Manual Composer 看到共享 Skill，表单只读，不能编辑/发布/再次分享；C 未分享。B 的正确 CMR 任务运行一次，但 B 实际没有订单明细权限，Hosted CI 仍未看到模板，故未生成文件。用户任务前提“B 有目标订单权限”未落实，不能判定一次生成通过。 |
| TV05 Private 版本更新 | PASS | A 将主 Skill 发布为 v2（当前版本 ID 921）。A 与 B 的既有消息 Manifest 始终记录历史 v1（ID 811）；下一次解析对 A/B 指向 v2。历史消息 Manifest 字节 SHA 和版本内容哈希未改变。未额外提交 LLM 任务。 |
| TV06 Public 引用更新 / 去重 | PASS（L1 + 本地 Runtime 解析） | 隔离 Public 测试 Skill v1→v2（版本 ID 923→925）；已有 Private Skill 无需重新发布即可解析到 v2。B 选择两份可见 Private Skill 时公共引用只出现一次，Contact Mapping 仅一条，来源列表保留三条关联来源。停用公共引用后不注入正文，产生 `referenced_public_skill_unavailable`；原 Private Skill 自身的直接 Mapping 仍可加载。 |
| TV07 撤销共享 | L1 PASS | 自动化覆盖 B 从 A 的四种模式失去访问、直接 ID 无法选择、历史版本不删除、下次 Run 不重新注入。没有承诺撤回既往合法 Conversation 内容；不重建会话。真实 UI 复核的独立截图未取得。 |
| TV08 同名个人 Skill | L1 PASS；B 的真实 UI 创建步骤未完成 | 自动化验证 A/B 各自拥有同名 `My CMR`，文档/版本/正文独立，互相分享列表互不影响；B 分享给 C 不会改变 A 分享给 B。等待浏览器中 B 认证期间，未创建并提交一个 B 所有的真实 UI Skill，因此该 UI 子项为 PENDING。 |

### 技术验收与业务验收

- 技术：Catalog、共享可见性/只读访问、自动关联 Mapping、单层公共 Skill 引用、Manifest 追溯、版本跟随、引用去重和非阻断失效诊断有测试或 Runtime 证据。
- 业务：TV02 / TV04 均没有可下载 CMR Excel，业务任务都 INCOMPLETE。用户无法判断文件内容，因此不能判为业务 PASS。

## 4. 真实 CMR 任务报告

### TV02 — A Private Skill 手动组合

- Thread / Message / Run：`30350 / 506 / 8aff65096111441bb57e6a2bd4cb2f42`。模型：`gpt-6-luna`。选择方式：`manual`。
- Responses：11；Odoo Function Calling：14（成功 8，失败 6）。
- Token：输入 204,571，输出 2,968，缓存输入 178,648。Responses 耗时合计 93.539s；工具执行耗时合计 0.140s；Runtime Run 耗时 96.615s。
- API 实际金额没有进入 Runtime Trace，也没有调用计费账单；费用记为**未取得，不估算**。

**知识 Manifest：**
- Manifest SHA-256：`32dfd4d592ae58a1deda8bb780f2f279a54efe58dfcc7ce2f7dc1fc21961e066`；Knowledge Block SHA-256：`e5609c334b5529f4b625cdb8c06321af47762d351973af8000580cd52a04c043`。运行时共加载 7 个目录项。详见 [`tv02-knowledge-manifest.json`](tv02-knowledge-manifest.json).
- 两次 Run 均为 Manual：四份 Mapping（Contact、Outbound Order、Project、Stock），A 的 `My CMR` Private Skill v1，以及 Outbound Order / Stock 两份 Public Skill v1。两个公共业务 Skill 由 Private 引用加载；Mapping 来源记录在 Manifest；没有重复注入。

**逐次 Responses：**

| Responses 序号 | 输入 / 输出 Token | 缓存输入 | 请求耗时 | 模型输出概要 |
|---:|---:|---:|---:|---|
| 1 | 21230 / 513 | 0 | 21.081s | Hosted Code Interpreter, Hosted Code Interpreter, Hosted Code Interpreter, Hosted Code Interpreter, Hosted Code Interpreter, Hosted Code Interpreter, 文本回复 116 字符, describe_model |
| 2 | 16949 / 171 | 15592 | 6.795s | describe_model |
| 3 | 17317 / 285 | 16946 | 9.481s | search_records |
| 4 | 17647 / 152 | 17314 | 5.699s | search_records |
| 5 | 17840 / 96 | 17644 | 6.305s | search_records |
| 6 | 18005 / 128 | 17837 | 6.250s | search_records |
| 7 | 18375 / 79 | 18002 | 6.820s | describe_model |
| 8 | 18495 / 214 | 18372 | 6.072s | search_records, search_records, search_records |
| 9 | 18881 / 458 | 18492 | 8.163s | search_records, search_records, search_records |
| 10 | 19574 / 579 | 18878 | 9.421s | search_records |
| 11 | 20258 / 293 | 19571 | 7.452s | 文本回复 289 字符 |

**逐次 Odoo Function Calling：**

| FC 序号（Responses 序号） | Function | 参数摘要 | 结果 | 执行耗时 |
|---|---|---|---|---:|
| 1（1） | `describe_model` | `{"model":"world.depot.outbound.order","fields":["billno","company_id","warehouse","project","unload_company","delivery_company","delivery_partner_id","delivery_street","delivery_city","delivery_zip","delivery_country_id","delivery_phone","delivery_mobile","delivery_email","loa...` | 成功：{"model":"world.depot.outbound.order"} | 0.017s |
| 2（2） | `describe_model` | `{"model":"stock.warehouse","fields":["name","company_id","partner_id","street","street2","city","zip","state_id","country_id","code","view_location_id"]}` | 成功：{"model":"stock.warehouse"} | 0.008s |
| 3（3） | `search_records` | `{"model":"world.depot.outbound.order","domain":[["billno","=","OO202611092750"]],"fields":["billno","date","reference","load_ref","warehouse","warehouse.company_id","warehouse.partner_id","warehouse.partner_id.name","warehouse.partner_id.street","warehouse.partner_id.street2",...` | 失败：technical error /  | 0.015s |
| 4（4） | `search_records` | `{"model":"world.depot.outbound.order","domain":[["billno","=","OO202611092750"]],"fields":["billno","date","reference","load_ref","warehouse","unload_company","delivery_partner_id","delivery_street","delivery_city","delivery_zip","delivery_country_id","delivery_phone","deliver...` | 失败：technical error /  | 0.016s |
| 5（5） | `search_records` | `{"model":"world.depot.outbound.order","domain":[["billno","=","OO202611092750"]],"fields":["billno"],"order":"billno asc","limit":5}` | 成功：world.depot.outbound.order，返回 1 条样本 / 匹配数 1 | 0.012s |
| 6（6） | `search_records` | `{"model":"world.depot.outbound.order","domain":[["billno","=","OO202611092750"]],"fields":["billno","date","reference","load_ref","warehouse","unload_company","delivery_partner_id","delivery_street","delivery_city","delivery_zip","delivery_country_id","delivery_phone","deliver...` | 成功：world.depot.outbound.order，返回 1 条样本 / 匹配数 1 | 0.032s |
| 7（7） | `describe_model` | `{"model":"world.depot.outbound.order.product","fields":["outbound_order_id","product_id","quantity","pallets"]}` | 失败：technical error /  | 0.003s |
| 8（8） | `search_records` | `{"model":"stock.warehouse","domain":[["id","=",4]],"fields":["name","company_id","partner_id"],"order":"name asc","limit":3}` | 成功：stock.warehouse，返回 1 条样本 / 匹配数 1 | 0.011s |
| 9（8） | `search_records` | `{"model":"world.depot.outbound.order.product","domain":[["outbound_order_id","=",3298]],"fields":["outbound_order_id","product_id","quantity","pallets"],"order":"id asc","limit":100}` | 失败：technical error /  | 0.001s |
| 10（8） | `search_records` | `{"model":"world.depot.outbound.order.pack.info","domain":[["outbound_order_id","=",3298]],"fields":["name","count","total_quantity"],"order":"id asc","limit":100}` | 失败：technical error /  | 0.003s |
| 11（9） | `search_records` | `{"model":"res.partner","domain":[["id","=",13]],"fields":["name","street","street2","city","zip","state_id","country_id"],"order":"id asc","limit":1}` | 成功：res.partner，返回 1 条样本 / 匹配数 1 | 0.011s |
| 12（9） | `search_records` | `{"model":"res.company","domain":[["id","=",1]],"fields":["name","partner_id"],"order":"id asc","limit":1}` | 成功：res.company，返回 1 条样本 / 匹配数 1 | 0.005s |
| 13（9） | `search_records` | `{"model":"stock.picking","domain":[["outbound_order_id","=",3298]],"fields":["name","state","date_done","move_ids","move_line_ids"],"order":"id asc","limit":20}` | 失败：technical error /  | 0.002s |
| 14（10） | `search_records` | `{"model":"res.partner","domain":[["id","=",1]],"fields":["name","street","street2","city","zip","state_id","country_id","phone","email"],"order":"id asc","limit":1}` | 成功：res.partner，返回 1 条样本 / 匹配数 1 | 0.004s |

完整请求体、每次 Responses 原始输出、工具调用原始参数与结果见 [原始 Runtime Trace](tv02-runtime-raw.log) 和对应的摘要 JSON。

### TV04 — B 接收指定共享 Skill

- Thread / Message / Run：`30397 / 554 / 54ffd7db93dc4d7e877270ba67d1e83b`。模型：`gpt-6-luna`。选择方式：`manual`。
- Responses：8；Odoo Function Calling：18（成功 11，失败 7）。
- Token：输入 151,638，输出 3,386，缓存输入 140,638。Responses 耗时合计 78.375s；工具执行耗时合计 0.324s；Runtime Run 耗时 81.777s。
- API 实际金额没有进入 Runtime Trace，也没有调用计费账单；费用记为**未取得，不估算**。

**知识 Manifest：**
- Manifest SHA-256：`91b4cd006c4b5fbebd4d34995498b3d4c4e5e8d2bb0775d808a00d8ea905dc2d`；Knowledge Block SHA-256：`e5609c334b5529f4b625cdb8c06321af47762d351973af8000580cd52a04c043`。运行时共加载 7 个目录项。详见 [`tv04-knowledge-manifest.json`](tv04-knowledge-manifest.json).
- 两次 Run 均为 Manual：四份 Mapping（Contact、Outbound Order、Project、Stock），A 的 `My CMR` Private Skill v1，以及 Outbound Order / Stock 两份 Public Skill v1。两个公共业务 Skill 由 Private 引用加载；Mapping 来源记录在 Manifest；没有重复注入。

**逐次 Responses：**

| Responses 序号 | 输入 / 输出 Token | 缓存输入 | 请求耗时 | 模型输出概要 |
|---:|---:|---:|---:|---|
| 1 | 21301 / 650 | 15592 | 23.118s | 文本回复 35 字符, Hosted Code Interpreter, Hosted Code Interpreter, Hosted Code Interpreter, Hosted Code Interpreter, Hosted Code Interpreter, Hosted Code Interpreter, describe_model, describe_model, describe_model |
| 2 | 17106 / 211 | 15592 | 6.700s | search_records |
| 3 | 17358 / 183 | 17103 | 5.873s | search_records |
| 4 | 17610 / 285 | 17355 | 6.742s | search_records, search_records, search_records |
| 5 | 18344 / 523 | 17607 | 11.118s | Hosted Code Interpreter, search_records, search_records, describe_model, describe_model |
| 6 | 19262 / 482 | 18217 | 8.091s | search_records, search_records, search_records |
| 7 | 19916 / 517 | 19259 | 8.293s | search_records, search_records, search_records |
| 8 | 20741 / 535 | 19913 | 8.440s | 文本回复 386 字符 |

**逐次 Odoo Function Calling：**

| FC 序号（Responses 序号） | Function | 参数摘要 | 结果 | 执行耗时 |
|---|---|---|---|---:|
| 1（1） | `describe_model` | `{"model":"world.depot.outbound.order","fields":["billno","company_id","warehouse","project","reference","load_ref","unload_company","delivery_partner_id","delivery_company","delivery_street","delivery_city","delivery_zip","delivery_country_id","delivery_phone","delivery_mobile...` | 成功：{"model":"world.depot.outbound.order"} | 0.016s |
| 2（1） | `describe_model` | `{"model":"world.depot.outbound.order.product","fields":["outbound_order_id","product_id","quantity","pallets"]}` | 失败：technical error /  | 0.009s |
| 3（1） | `describe_model` | `{"model":"world.depot.outbound.order.pack.info","fields":["outbound_order_id","pack_product_ids","count","total_quantity","name","type"]}` | 失败：technical error /  | 0.003s |
| 4（2） | `search_records` | `{"model":"world.depot.outbound.order","domain":[["billno","=","OO202611092750"]],"fields":["billno","project","warehouse","reference","load_ref","unload_company","delivery_partner_id","delivery_company","delivery_street","delivery_city","delivery_zip","delivery_country_id","de...` | 失败：technical error /  | 0.079s |
| 5（3） | `search_records` | `{"model":"world.depot.outbound.order","domain":[["billno","=","OO202611092750"]],"fields":["billno"],"order":"billno asc","limit":1}` | 成功：world.depot.outbound.order，返回 1 条样本 / 匹配数 1 | 0.004s |
| 6（4） | `search_records` | `{"model":"world.depot.outbound.order","domain":[["billno","=","OO202611092750"]],"fields":["project","warehouse","reference","load_ref"],"order":"billno asc","limit":1}` | 成功：world.depot.outbound.order，返回 1 条样本 / 匹配数 1 | 0.041s |
| 7（4） | `search_records` | `{"model":"world.depot.outbound.order","domain":[["billno","=","OO202611092750"]],"fields":["unload_company","delivery_partner_id","delivery_company"],"order":"billno asc","limit":1}` | 成功：world.depot.outbound.order，返回 1 条样本 / 匹配数 1 | 0.013s |
| 8（4） | `search_records` | `{"model":"world.depot.outbound.order","domain":[["billno","=","OO202611092750"]],"fields":["delivery_street","delivery_city","delivery_zip","delivery_country_id","delivery_phone","delivery_mobile","delivery_email"],"order":"billno asc","limit":1}` | 成功：world.depot.outbound.order，返回 1 条样本 / 匹配数 1 | 0.007s |
| 9（5） | `search_records` | `{"model":"world.depot.outbound.order.product","domain":[["outbound_order_id","=",3298]],"fields":["outbound_order_id","product_id","quantity","pallets"],"order":"id asc","limit":50}` | 失败：technical error /  | 0.007s |
| 10（5） | `search_records` | `{"model":"world.depot.outbound.order.pack.info","domain":[["outbound_order_id","=",3298]],"fields":["outbound_order_id","count","total_quantity","name","type"],"order":"id asc","limit":50}` | 失败：technical error /  | 0.001s |
| 11（5） | `describe_model` | `{"model":"stock.warehouse","fields":["name","partner_id","company_id","address_id","view_location_id"]}` | 成功：{"model":"stock.warehouse"} | 0.009s |
| 12（5） | `describe_model` | `{"model":"res.partner","fields":["name","street","street2","zip","city","country_id","phone","mobile","email","parent_id"]}` | 成功：{"model":"res.partner"} | 0.023s |
| 13（6） | `search_records` | `{"model":"world.depot.outbound.order","domain":[["billno","=","OO202611092750"]],"fields":["outbound_order_product_ids"],"order":"billno asc","limit":1}` | 失败：technical error /  | 0.019s |
| 14（6） | `search_records` | `{"model":"world.depot.outbound.order","domain":[["billno","=","OO202611092750"]],"fields":["outbound_order_pack_ids"],"order":"billno asc","limit":1}` | 失败：technical error /  | 0.004s |
| 15（6） | `search_records` | `{"model":"stock.warehouse","domain":[["id","=",4]],"fields":["name","partner_id","company_id"],"order":"name asc","limit":1}` | 成功：stock.warehouse，返回 1 条样本 / 匹配数 1 | 0.018s |
| 16（7） | `search_records` | `{"model":"res.partner","domain":[["id","=",13]],"fields":["name","street","street2","zip","city","country_id","phone","email"],"order":"id asc","limit":1}` | 成功：res.partner，返回 1 条样本 / 匹配数 1 | 0.064s |
| 17（7） | `search_records` | `{"model":"world.depot.outbound.order","domain":[["billno","=","OO202611092750"]],"fields":["state","status"],"order":"billno asc","limit":1}` | 成功：world.depot.outbound.order，返回 1 条样本 / 匹配数 1 | 0.004s |
| 18（7） | `search_records` | `{"model":"res.partner","domain":[["id","=",1646]],"fields":["name","street","street2","zip","city","country_id","phone","mobile","email"],"order":"id asc","limit":1}` | 成功：res.partner，返回 1 条样本 / 匹配数 1 | 0.003s |

完整请求体、每次 Responses 原始输出、工具调用原始参数与结果见 [原始 Runtime Trace](tv04-cmr-run-raw.log) 和对应的摘要 JSON。

### TV02 最终结果

最终回复表示无法交付 CMR：Code Interpreter 容器的附件目录没有 Excel 模板；虽然已找到目标订单基本配送资料及 Loading Reference，A 无法读取产品行、包装内容或相关仓库作业记录。没有生成文件、下载链接或 OnlyOffice 预览。原始附件在 Odoo 消息上可见并已持久化（附件 ID 17824），但 Runtime Trace 中 CI 的目录检查为空；根因仍不能确定为产品代码缺陷或 Hosted CI 附件传递问题。

### TV04 最终结果

最终回复同样没有交付 CMR。浏览器消息上有模板附件，但 Hosted CI 没有取得模板。B 对 `world.depot.outbound.order.product`、`world.depot.outbound.order.pack.info`、相关订单明细及 `stock.picking` 查询均收到真实 `access_denied`。事后 ORM 权限诊断确认：B 的测试用户没有预期的 Project/Manager 组，先前一次 shell 组调整未提交，事务已回滚。没有复跑任务；原始用户前提“B 有目标订单读取权限”因此未满足。

### 额外保留的操作记录

TV04 正确任务前曾误提交一次仅含附件的独立消息（Thread 30395，Run `dd68f8eeeb724c849fd19f75e7ac8b79`）：1 Responses、0 Odoo Functions，输入 15,716 / 输出 364 / 缓存 15,545 Token，13.192s；模型询问订单号。此为操作失误，不计作 TV04 正确任务，也没有重试正确任务。其记录保存在 `tv04-runtime-raw.log`。

## 5. 与 TV-OFFICE-02 三轮 CMR 对照

| 指标 | TV-OFFICE-02 三轮（用户任务完成、业务待验收） | 本 TV 两次规定任务（均未生成文件） |
|---|---:|---:|
| 正确任务数 | 3 | 2 |
| Responses | 12 | 19 |
| Odoo Function Calls | 12 | 32 |
| 输入 Token | 214,606 | 356,209 |
| 输出 Token | 10,757 | 6,354 |
| 缓存输入 Token | 136,674 | 319,286 |
| Responses 耗时累计 | 167.997s | 171.914s |
| Runtime Run 耗时累计 | 176.297s | 178.392s |

指标仅作描述性对照：TV-OFFICE-02 有三轮连续文件编辑与成功下载；本次是两个全新 Thread 的单任务尝试，知识模式、版本、权限状态、文件路径和任务上下文均不同，不构成严格单变量性能实验。本次两次调用就有 32 个 Odoo Function（13 次失败），高于此前三轮总数 12；模型多次重复尝试查询受限订单明细。TV02 首次请求载入约 30.6K 字符 Instructions/知识上下文；之后的请求继续承载 Conversation/工具上下文，缓存输入占比高。主要耗时是 Responses 等待（累计 171.914s），本地 Odoo 工具执行累计仅 0.464s。建议的较短链路仅供分析：在首次明确的权限失败后停止对同一明细的等价查询，基于已允许数据说明限制；不将其固化为强制路径。

两份报告均未记录实际 API 费用。OpenAI Runtime Trace 不含账单金额，无法给出真实费用对比，不推算金额。

## 6. 调用链路分析与失败分类

### 必要调用

- 读取任务知识和相应的模型/字段元数据；定位订单并取得允许访问的公司、仓库、收货地址和 Loading Reference；识别商品与包装明细是 CMR 生成的必要输入。
- Hosted Code Interpreter 是模型自主选择的文件处理工具，按约束没有强制固定路径；但两次均没有获得模板文件。没有 create_view 或附件交付结果。

### 重复与失败调用

- TV02：前一轮订单字段查询中出现 `ValueError`（用户选择了一组字段，其中包含 ORM 投影工具不支持的关系/One2many 路径）；模型随后简化查询并继续探索。之后对产品、包装和 picking 的元数据/记录读取多次收到权限拒绝。全链 14 次工具调用中 6 次失败。
- TV04：18 次工具调用中 7 次因当前用户 ACL/Record Rule 失败。模型对订单明细关系先后做 describe/search，几次重复请求同一批受限产品行、包装及订单关系；这些失败不是视图权限或文件校验错误。
- 响应的继续请求原因是模型仍尝试取得生成文件所需商品与包装信息、校正查询字段并完成附件处理。受限信息最终仍不可读。
- 本地工具耗时占总时间很小，响应次数、Token 与 Hosted CI 附件可见性是主要效率/完成度影响项。

### 分类

| 问题 | 分类 | 证据 |
|---|---|---|
| TV06 首次停用依赖无诊断 | 可复现工程缺陷 | 真实 resolver 证明正文未加载但警告缺失；最小修复和 23 项回归通过。 |
| TV02 模板未出现在 CI 容器 | 环境 / Hosted CI 附件传递问题，根因未定 | Odoo 消息有附件、CI 目录检查为空；没有复跑，不臆断根因。 |
| TV02 A 无产品/包装/picking 读取权 | 当前用户业务访问权限不足 | 工具返回 `access_denied`。 |
| TV04 B 不具备前置权限 | 测试环境配置错误 | 目标用户 Project/Manager 权限变更未提交；实际查询被 ACL 拒绝。 |
| 业务数据/CMR 文件正确性 | 用户未验收 | 未生成文件，无内容可验收。 |
| 模型重复探索 | 模型执行效率问题 | Trace 中重复尝试受限字段，未新增产品修复。 |

## 7. 证据目录

- [TV02 Runtime Trace](tv02-runtime-raw.log)；[TV02 结构化逐次摘要](tv02-runtime-summary.json)；[TV02 Knowledge Manifest](tv02-knowledge-manifest.json)；[TV02 提交前 UI](tv02-before-submit.png)。
- [TV04 正确任务 Runtime Trace](tv04-cmr-run-raw.log)；[完整 TV04 Trace（含误操作历史）](tv04-runtime-raw.log)；[TV04 结构化逐次摘要](tv04-runtime-summary.json)；[TV04 Knowledge Manifest](tv04-knowledge-manifest.json)；[正确任务提交前截图](tv04-correct-task-before-submit.png)；[失败后真实 UI](tv04-final-ui.png)；[事后权限诊断](tv04-orm-access-diagnostic.log)。
- [A Private Skill v1 草稿 UI](tv06-private-a-v1-draft.png)；[TV01 My CMR 发布界面](my-cmr-v1-published.png)；[TV02 Composer 选择界面](tv02-before-submit.png)；[B 共享 Skill 列表](tv04-user-b-my-skills-shared.png)；[B 共享 Skill 只读表单](tv04-user-b-shared-form-readonly.png)；[B Manual 选择列表](tv04-user-b-composer-manual.png)；[A v2 草稿](tv05-v2-draft-saved.png)；[A v2 发布](tv05-v2-published.png)。
- [TV05 历史 Manifest 独立数据库核对](tv05-historical-manifest-final.log)；[TV06 公共版本跟随](tv06-resolver-v2.log)；[TV06 停用引用最终结果](tv06-deactivated-reference-final.log)；[TV06 测试 Skill 清理](test-fixture-cleanup-verify.log)。
- [最终 23 项测试日志](private-skill-tests-v26-final.log)；[较早失败测试日志](private-skill-tests-v26.log)；[最初无诊断的引用探针](tv06-deactivated-reference.log)。历史失败证据未覆盖。

## 8. SRS v1.0 候选需求建议（本报告建议，不直接修改 SRS）

1. 定义 Private Skill 的 owner、内部用户共享、只读被共享访问、未共享不可见和每次 Run 的当前权限重算；权限撤销只影响后续 Run，不追溯撤回历史 Conversation/业务成果。
2. 定义 Public / Private Skill 以及其 Mapping 关联的发布版本快照；Private Skill 可单层引用 Public Skill，引用在后续 Run 解析到 Public Skill 最新有效发布版本；引用或来源不可用不阻断任务，写入诊断。
3. 定义 Auto、Manual、Auto + Manual、All 的可访问 Skill 选择范围；自动加载关联 Mapping，统一去重；Private Skill 不创建私有 Mapping，也不能绕过普通业务权限。
4. 明确知识 Manifest 记录本 Run 实际注入的 Private/Public Skill 和 Mapping 版本、来源与哈希；不承诺限制模型从原生 Conversation 历史获得此前合法注入的上下文。
5. 要求同名 Private Skill 按 owner 隔离、版本独立、共享关系互不影响。
6. CMR 一次生成属于具体业务任务验收，不应将 TV02/TV04 的失败自动变成新产品功能。Hosted CI 文件暴露和 B 用户权限准备分别作为环境/验证前置问题再判断，不据单次模型失败建设额外引擎或业务门禁。

## 9. 最终状态

- 知识管理/解析原型：组件与 Runtime 技术证据 **PASS**；停用引用诊断修复后 23 项定向测试通过。
- TV02 / TV04 CMR 交付：**INCOMPLETE**，没有 Excel 文件或 OnlyOffice 预览。
- TV03/07：核心隔离与撤销由 L1 和已有 UI 证据支持；本次没有独立保存未共享态/撤销态截图。
- TV08：自动化权限/同名版本隔离 PASS，B 实际 UI 创建与编辑 **PENDING**，需要本地登录接管完成。
- TV 总体：**PARTIAL，待用户评审**。没有执行额外 LLM 用户任务，也没有更新正式 SRS。
