# CC-M4-05 实施历史记录（IHR）

## 1. 执行元数据

| 字段 | 值 |
|---|---|
| Intent ID | CC-M4-05 |
| CC 引用 | [CC-M4-05 v0.2](CC-M4-05_最终集成与真实UI验收_v0.2.md)，FROZEN，负责人批准实施 |
| 模块 | `office_engine_m2`、`office_engine_m3` 及其现有 LLM 集成 |
| 工作类型 | 最终集成与真实 UI 验收 |
| 实施负责人 | Codex；本轮 Administrator UI HVR 按负责人指示执行，非用户本人操作 |
| 开始日期 | 2026-11-23 |
| 最后更新 | 2026-11-27 |
| 当前实施状态 | HVR-05 第三轮已改用正确的入库作业明细路径；v1285 下载 SHA 与 Candidate 一致，225 张订单、旧7列及目标位置逐单 Oracle 对照通过，已完成 Accept/Finalize。708 与4,547是不同关系子图的计数，详见 IHR-026。HVR-04 Thread 3666 两轮数据 Oracle 通过并完成生命周期，但第二轮新增列隐藏，后续 UI 格式修正未生成 Candidate，补测 FAIL。CC-M4-05 未关闭 |
| 代码变更 | 保留此前 GET 兼容、Provider 输出诊断与明细/汇总身份验证诊断；本轮为 M3 数据交接、计划指引及精确验证诊断的最小修复，详见 IHR-018。没有修改 M2 公共契约或冻结 CC |

## 2. Coding Contract 基线

| 项目 | 引用 |
|---|---|
| 范围及限制 | 冻结 CC-M4-05 §3 |
| 变更边界 | 冻结 CC-M4-05 §7 |
| 测试契约 | 冻结 CC-M4-05 §8，CC-TEST-001～009 |
| 停止条件 | 冻结 CC-M4-05 §10 |
| 完成条件 | 冻结 CC-M4-05 §9 |
| 技术基线 | 冻结 M4 TDD v0.2；冻结 Implementation Plan v0.1 阶段 5；适用的 M2/M3 冻结契约 |

## 3. 当前实施状态摘要

| 项目 | 状态 |
|---|---|
| 产品代码改动 | 本轮 M3 修复：在数据交接中确定性投影 Collector 已核对的父子关系；明确 Agent 的 collection 字段位置及 aggregate profile；扩展验证器失败定位。没有增加业务专用模型/字段规则，没有削弱完整性门禁 |
| Preservation Impact | 保留 Odoo EventSource GET、Retriever ACL、M2 Candidate / Accept / Finalize、SHA 及用户确认契约。HVR-02 Candidate 总体验证状态仍为 `PARTIALLY_VERIFIED`；Oracle 独立核验业务结果通过 |
| Deviation | 依负责人明确指示使用 Administrator 执行本轮 HVR；原冻结 CC 未改写，偏差提交负责人关闭评审 |
| Stop Condition 触发 | 无。Provider、浏览器、当前 Session 均可用；修复后 HVR-02 实际完成并保留原失败候选 |
| Open Issues | Thread 2730 的首次失败保留；Thread 2807 下载数据经精确项目/日期 ORM 复核为错误业务范围，合成数据不应作为目标结果。Office 回执仍为 `PARTIALLY_VERIFIED`，CC-TEST-001/007 和 Administrator 验收范围等既有部分状态仍待负责人评审 |
| 当前状态 | HVR-05 第三轮 v1285 数据 Oracle、Accept/Finalize、下载验收通过；HVR-04 Thread 3666 两轮数据均匹配 Oracle，但第二轮业务列被隐藏且 UI 修正失败，故补测 FAIL。CC-M4-05 整体仍等待负责人评审，未自行宣布 CLOSED |

## 4. 实施历史条目（仅追加）

### IHR-001 — 冻结 CC 并开始实施

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 阶段 | Implementation |
| Action | 负责人批准 CC-M4-05 v0.2 冻结并授权实施；保留 v0.2 Draft，建立冻结版本 |
| Files / Components | `docs/implementation/CC-M4-05_最终集成与真实UI验收_v0.2.md` |
| Contract Reference | CC-M4-05 §0、§9 |
| Result | Completed |
| Deviation | None |

### IHR-002 — 核实并启动获准开发环境

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 阶段 | Implementation |
| Action | 使用 `odoo.conf` 指定配置启动 Odoo；通过只读 ORM 核实数据库为 `odoo18e_llm`，M2/M3 模块均已安装。随后停止 Web 服务执行自动化回归，并在回归后重新启动 8091 服务 |
| Files / Components | 现有 Odoo runtime；数据库 `odoo18e_llm` |
| Contract Reference | CC-M4-05 §§0、4、8 |
| Result | Completed |
| Deviation | None |

### IHR-003 — Browser 接管失败并停止 HVR

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 阶段 | Implementation |
| Action | 使用 `mcp__node_repl__js` 尝试调用 Browser runtime；原始返回 `setupBrowserRuntime is not defined`。失败发生在选择浏览器或标签页之前，未读取、点击或修改 Odoo 页面 |
| Files / Components | 证据 `docs/implementation/evidence/CC-M4-05/browser_preflight.txt` |
| Contract Reference | CC-M4-05 §§4、8、10；CC-TEST-001～004、007、009 |
| Result | Blocked |
| Deviation | None |
| Follow-up | 等待当前会话暴露 Browser 接管工具后，继续三类真实 UI HVR；不得用其他方式替代 |

### IHR-004 — 自动化 M2/M3 定向回归

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 阶段 | Implementation |
| Action | 在现有开发库执行 M3 全量 75 项与 M2 定向 28 项回归；命令、结果及日志仅记入 ATR |
| Files / Components | `docs/implementation/evidence/CC-M4-05/ATR-RUN-001_M3_full.log`、`ATR-RUN-002_M2_targeted.log` |
| Contract Reference | CC-M4-05 CC-TEST-008 |
| Result | Completed；报告范围见 ATR |
| Deviation | None |

### IHR-005 — 重启 Odoo 并通过 UI 升级 M2/M3

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 阶段 | Runtime / Module Upgrade |
| Action | 确认 8091 原无监听进程；使用 `venv/bin/python odoo-bin -c odoo.conf --dev=all` 启动。确认 `odoo.conf` 仅指向现有开发库 `odoo18e_llm`。在 Odoo Apps UI 分别点击 `Office Engine M2 Orchestration`、`Office Engine M3 Retriever` 和依赖模块 `Office Engine Odoo Request Persistence` 的 Upgrade；三次操作完成后均返回已登录 Odoo Home。 |
| Files / Components | `office_engine_m2`、`office_engine_m3`、`office_engine_odoo`；证据 `evidence/CC-M4-05/browser_restart_upgrade_20261123.txt` |
| Contract Reference | CC-M4-05 §§0、4、8 |
| Result | Completed（UI 升级动作完成；未重复运行已 PASS 的 M2/M3 回归） |
| Deviation | None |

### IHR-006 — 恢复内置浏览器接管并核实 HVR 身份前置条件

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 阶段 | Browser Preflight |
| Action | 使用 `mcp__cua_repl.js` 接管 browser ID `2`（ChatGPT in-app browser）的现有 Odoo tab ID `1`。读取 Offline 页面快照；服务启动后 reload，读取已登录 Odoo Home 快照，随后经 UI 打开 Apps、完成 M2/M3 升级，并打开 LLM Chat 页面。通过账户偏好界面只读确认当前用户为 `Administrator`。 |
| Files / Components | `evidence/CC-M4-05/browser_restart_upgrade_20261123.txt` |
| Contract Reference | CC-M4-05 §§4、8、10；CC-TEST-001～009 |
| Result | Browser 接管 / 快照 / 点击 PASS；真实业务 HVR 未开始 |
| Deviation | None |
| Follow-up | 需要普通业务用户登录后继续 HVR-01～03；当前账号不能替代 CC 要求的业务用户验收 |

### IHR-007 — 重新确认浏览器会话与 HVR 登录前置条件

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 阶段 | Browser / HVR Preflight |
| Action | 继续使用 `mcp__cua_repl.js` 读取现有 IAB Odoo 页面。点击 Home 菜单后，实际页面显示 `Odoo Session Expired`；在同一标签页 reload 后，实际快照为 `/web/login?redirect=%2Fodoo%3F`，含 Email、Password、Log in 控件。将标签页标记为 handoff，未读取或输入凭据。 |
| Files / Components | `evidence/CC-M4-05/browser_session_handoff_20261123.txt` |
| Contract Reference | CC-M4-05 §§8～11；CC-TEST-001～009 |
| Result | Browser 接管、页面读取和前置点击 PASS；登录后的普通用户业务 HVR 仍未开始 |
| Deviation | None |
| Follow-up | 需用户在同一标签页登录现有普通业务账号。不得以先前 Administrator 会话替代 STD-03 人工验收 |

### IHR-008 — 用户重新登录后的角色核验

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 阶段 | Browser / HVR Role Preflight |
| Action | 用户表示已登录后，使用 `mcp__cua_repl.js` 读取同一 Odoo Home 页面，打开 User → Preferences；真实页面标题显示 `Administrator`。Email 未读取或记录，未改偏好设置。 |
| Files / Components | `evidence/CC-M4-05/browser_authenticated_role_check_20261123.txt` |
| Contract Reference | CC-M4-05 §§8、11；CC-TEST-009 |
| Result | 认证状态已恢复；角色仍不符合要求的非 Administrator 业务用户 |
| Deviation | None |
| Follow-up | 请在同一 Odoo UI 切换为现有非 Administrator 业务用户后，再开始 HVR-01～03 |

### IHR-009 — 创建模拟业务用户并核验权限

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 阶段 | HVR Test User Preparation |
| Action | 在现有开发库 `odoo18e_llm` 创建专用用户 `M4 HVR Synthetic Tester`（id 629，login `m4.hvr.tester`），仅分配 Internal User 与 Sales / User 组；未分配 Settings/Administrator 或 LLM Manager 权限。以该用户上下文做只读 ACL 预检。未设置密码、未发送邀请或邮件。 |
| Files / Components | `evidence/CC-M4-05/fixture_setup_verification_20261123.txt` |
| Contract Reference | 冻结 CC-M4-05 §§3、8；STD-03 普通业务用户验收 |
| Result | 用户创建与非管理员权限预检完成：sale.order 可读/创建/写入、无删除；sale.order.line 可读/创建/写入/删除；product.product 与 res.partner 只读；llm.thread、office.document.request、office.workbook.version、office.mapping.session 可读/创建/写入。具体 UI Agent 权限仍须在 HVR 确认 |
| Deviation | None |
| Follow-up | 由用户在 Odoo UI 设置该模拟用户密码并登录；未登录前不开始 HVR |

### IHR-010 — 准备并核验合成销售数据

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 阶段 | HVR Data Preparation |
| Action | 使用合成客户、产品和销售订单准备 HVR 数据：148 条目标 draft 报价单、296 条明细、12 个客户/产品汇总组，并加入 12 条同日期窗口的 sent decoy、15 条窗口外 draft decoy。Oracle 单独保存，不提供给 Agent。 |
| Files / Components | `evidence/CC-M4-05/prepare_sales_hvr_fixture.py`、`evidence/CC-M4-05/sales_hvr_oracle.json`、`evidence/CC-M4-05/fixture_setup_verification_20261123.txt` |
| Contract Reference | 冻结 CC-M4-05 HVR-01～03 的数据准备和独立 Oracle 要求 |
| Result | 只读 ORM 复核确认 175 条合成订单对测试用户可见，其中目标 148 条、目标明细 296 条；Oracle SHA-256 与本地文件一致。首次准备命令在显式 commit 后报 savepoint 释放错误；记录已提交且复核通过，因此未重跑以免重复造数。准备脚本随后修正并通过 AST 语法检查 |
| Deviation | None；命令退出错误及后续验证边界已如实保留 |
| Follow-up | UI 登录后由真实 Agent 执行场景；独立 Oracle 只用于事后核对 |

### IHR-011 — 按用户指示采用 Administrator 路径并尝试 HVR-01

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 阶段 | Real UI HVR Attempt |
| Action | 在 Odoo LLM UI 的 Thread 2495 中确认 Provider 为 OpenAI GPT-5.6 Luna、模型为 `gpt-5.6-luna`，`odoo_record_retriever` 与 `office` 已选（Tools (2)）。按用户最新指示使用 Administrator 身份提交 HVR-01 合成报价导出任务两次 |
| Files / Components | `evidence/CC-M4-05/browser_hvr01_ai_service_error_20261123.txt` |
| Contract Reference | 冻结 CC-M4-05 HVR-01 / CC-TEST-002；用户指示要求 Administrator 路径 |
| Result | 两次 UI HVR 提交均出现 `Lost connection to AI service. Please try sending your message again.`；随后不带工具的 `READY` 连通性控制也出现同一错误。关闭提示后 Thread 为空，没有可见 Provider 返回、Retriever/Office 调用、Candidate 或文件。Provider 是否收到请求 UNKNOWN。HVR-01 BLOCKED；HVR-02/03 未到达 |
| Deviation | Administrator 身份不符合冻结 CC 的普通业务用户验收要求；按用户最新明确指示执行，结果仅可作为管理员路径尝试，不可记为标准 HVR PASS |
| Follow-up | 先解决 Odoo AI service 连接路径，再按获准的 HVR 顺序继续；仍需满足或由负责人明确接受角色偏差 |

### IHR-012 — 修复 EventSource GET 路由兼容性并执行定向回归

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 阶段 | Compatibility Fix / Automated Regression |
| Action | 修复前端 EventSource `GET /llm/thread/generate` 与 M3 Controller 显式 `methods=["POST"]` 不兼容的问题：移除显式 POST 限制；增加活动 Odoo 路由 GET 匹配回归，并执行既有 SSE 事务缓冲测试 |
| Files / Components | `office_engine_m3/controllers/llm_thread.py`、`office_engine_m3/tests/test_silent_retrieval.py`、`office_engine_m3/__manifest__.py`；`evidence/CC-M4-05/ATR-RUN-003_SSE_route_regression.log` |
| Contract Reference | 冻结 CC-M4-05 §7；原生 Odoo EventSource 路由兼容契约 |
| Result | 定向测试 **2/2 PASS**；运行时路由可匹配 GET，POST 仍可匹配。该测试证明路由注册/方法匹配，未覆盖完整 HTTP 客户端分发与 SSE 响应 |
| Deviation | None; no upstream route/API contract changed |
| Follow-up | 执行真实 UI 复验并补充完整 HTTP 协议集成测试；不将此定向测试当作 HVR PASS |

### IHR-013 — 路由修复后的 UI HVR 重试遇到 Odoo Session Expired

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 阶段 | Post-fix Real UI HVR Attempt |
| Action | 使用 `mcp__cua_repl.js` 操作当前 IAB；通过 Odoo UI 新建 Thread 2498，选择 `gpt-5.6-luna`、`odoo_record_retriever` 与 `office`，发送合成报价导出自然语言请求。页面短暂显示 `AI is thinking...`，随后 Thread 显示为空；点击 New Thread 时出现 Odoo Session Expired 对话框 |
| Files / Components | `evidence/CC-M4-05/browser_session_expired_hvr_attempt_20261123.txt` |
| Contract Reference | 冻结 CC-M4-05 §§3、4、8；CC-TEST-001/002 |
| Result | HVR-01 仍 BLOCKED。没有可见用户消息、Provider 回复、工具执行、Candidate 或文件。Provider 是否收到请求，以及会话在服务端完成请求前还是之后过期，均 UNKNOWN；不将此尝试归因于 SSE 路由缺陷 |
| Deviation | 通过 Administrator 路径执行，符合用户此前的备用指示，但不符合冻结 CC 的普通业务用户门槛 |
| Follow-up | 由用户在当前内置浏览器重新登录后继续；不得由 Agent 代填或更改密码 |

### IHR-014 — 执行 HVR-01～03 并记录真实 UI 结果

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 阶段 | Real UI HVR |
| Action | 经 Odoo UI 在 Thread 2498/2499/2500 依次执行简单导出、多条件关联与汇总导出、同线程连续追加/修改任务。发送前 UI 显示 GPT-5.6 Luna 与 `odoo_record_retriever`、`office` 已选择；所有业务操作仅走 UI。 |
| Files / Components | `evidence/CC-M4-05/browser_hvr01_03_attempts_20261123.txt`、`HVR-CC-M4-05.md` |
| Contract Reference | 冻结 CC-M4-05 §3.2、§8；HVR-01～03 / CC-TEST-002～004 |
| Result | HVR-01 FAIL：Office 返回 `provider_response_incomplete`，160 条源记录被 Agent 解释为 draft+sent；因“未确认”有歧义且无 XLSX，内容 Oracle 核验 UNKNOWN。HVR-02 FAIL：Collector/handoff 148 父/296 子记录，但 Office `provider_response_incomplete`，无 XLSX。HVR-03 PARTIAL/NOT PASS：首轮 Agent 报告 PARTIALLY_VERIFIED 但文件未检查；第二轮聚合导出 `export_integrity_failed`，Candidate 未发布；第三轮用户修正发送后 reload，Odoo 会话过期，未观察到回复。未执行 Accept/Finalize/下载，未修改业务记录。 |
| Deviation | 使用 Administrator；这是用户明确要求的尝试路径，但仍偏离冻结 CC 的普通业务用户验收要求。 |
| Follow-up | 用户恢复当前 Odoo 会话后，先定位/复测失败路径，再以符合冻结 CC 角色的普通业务用户完成真实任务、Oracle 文件核对、Accept/Finalize/下载及 HVR-03 连续修改。不得把本次失败记为通过。 |

## 5. 实际变更清单

| 类型 | 文件 / 组件 | 说明 |
|---|---|---|
| 冻结基线 | `CC-M4-05_最终集成与真实UI验收_v0.2.md` | 负责人批准冻结的 CC |
| 实施证据 | `evidence/CC-M4-05/` | M2/M3 回归日志、Browser 原始证据、模拟业务用户及合成销售 HVR 夹具和独立 Oracle |
| 产品源码 | `office_engine_m3/controllers/llm_thread.py`、`office_engine_m3/tests/test_silent_retrieval.py`、`office_engine_m3/__manifest__.py` | 最小 EventSource GET 兼容修复和回归测试；没有修改上游 `odoo-llm` |

## 6. 偏离与停止条件

| 日期 | 事件 | 处理 | 状态 |
|---|---|---|---|
| 2026-11-23 | 早先 Browser runtime 函数不存在，真实 UI HVR 无法开始 | 当时停止受影响 HVR；后续已由 CUA 接管同一内置浏览器并解除此项当前阻断；原始工具名与错误保留 | Resolved as current blocker; historical event retained |
| 2026-11-23 | 用户要求改用 Administrator 完成 HVR；早期提交显示 AI service 连接失败 | 保留历史尝试；本轮后续真实 UI 试跑已产生工具执行回执，早期错误不代表本轮业务结果 | Historical |
| 2026-11-23 | HVR-01/02 Office 导出返回 `provider_response_incomplete` | 历史端到端失败原样保留；2026-11-24 当前响应未复现该状态，具体历史 `incomplete_details` 仍 UNKNOWN；本轮 HVR-02 另以无文件/完整性失败记 FAIL | Historical / cause UNKNOWN |
| 2026-11-23 | HVR-03 汇总版触发 `export_integrity_failed`，第三轮后 Odoo 会话过期 | 记录工具拒绝与会话状态；不得将 Agent 的首轮文件声明当作交付；保留普通用户角色限制 | Open |

没有批准或未批准的设计偏离。测试日志中的既有环境日志详见 ATR，不在本节重新归因。

## 7. 遗留问题

| ID | 问题 | 状态 | 解除 / 处理情况 |
|---|---|---|---|
| IHR-OPEN-001 | HVR-02 多条件、跨模型关联、分组及全量导出未形成可交付文件 | RESOLVED（2026-11-24 修复复测） | v844 失败候选已精确核对并保留；Thread 2655 的 v889 完整通过独立 Oracle、Accept、Finalize 和真实下载。具体根因及差异见 IHR-018 与 HVR-02 轨迹 |
| IHR-OPEN-002 | 2026-11-23 历史 `provider_response_incomplete` 的原始 Provider `incomplete_details` 未保存 | HISTORICAL UNKNOWN | 输出预算已提高，Adapter 现可记录受控原因；2026-11-24 无同类 incomplete 响应，历史具体原因不可回溯 |
| IHR-OPEN-003 | 2026-11-23 身份列拒绝对应的原始工作簿及具体工作表/单元格已不可取得 | HISTORICAL UNKNOWN | 当前测试覆盖汇总表不按明细身份列规则校验；HVR-03 当前明细及汇总均通过。不能据此断言原历史失败工作表 |
| IHR-OPEN-004 | 2026-11-23 Session / CSRF 失效的精确根因 | HISTORICAL UNKNOWN | 2026-11-24 当前会话真实 UI 发送、工具执行、Accept、Finalize 与下载成功；历史请求级证据不足以确定原触发原因 |
| IHR-OPEN-005 | Provider 原始请求体及完整 Tool Schema 与 UI Thread / Tool Execute 的逐项关联证据 | PARTIAL / EVIDENCE GAP | UI 选择、真实 Provider response/request ID 和工具回执已记录；原始请求体未留存，CC-TEST-001 仅部分可证 |
| IHR-OPEN-006 | Administrator 执行与冻结 CC 代表用户角色条件的差异 | RECORDED DEVIATION | 本轮按负责人明确指示使用 Administrator；已完成 HVR，不作为继续操作的阻断项；冻结 CC 原文未修改 |

## 8. 移交摘要

- HVR-01/02/03 的功能场景已在负责人指定的 Administrator UI 路径通过 Oracle；HVR-02 完成真实 Accept、Finalize、最终下载和 SHA 核对。负责人关闭评审待定，本记录不自行关闭 CC。
- M3 最终全模块回归 80 项、0 failed / 0 error；各次修复回归见 ATR-RUN-013～018。
- 原 v844 失败工作簿的工作表、规则和差异已精确确定；不要再将本轮 v844 的根因写成 UNKNOWN。更早不可取回的失败工作簿与 2026-11-23 Provider incomplete_details / Session 原因仍属历史 UNKNOWN。
- Provider 请求体未持久化；response/request ID、token 用量、配置及 Adapter 参数构造边界可查，未冒称保存完整线上报文。
- Odoo 开发环境按 `odoo.conf` 指向 `odoo18e_llm`；无生产库操作。

### IHR-015 — 提高 Provider 输出预算并保留不完整原因

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-24 |
| 阶段 | Provider 诊断 / 配置 |
| Action | 按负责人批准，将 `odoo.conf` 的 `office_engine_m2_provider_max_output_tokens` 从 4096 调至 16384。Adapter 使用该配置构造 Responses API 参数；增加 `incomplete_details` 的安全白名单原因提取，不记录原始 Provider 自由文本或凭据。 |
| Files / Components | `odoo.conf`、`odoo-llm/llm_openai/services/responses_adapter.py`、`odoo-llm/llm_openai/tests/test_responses_adapter.py`；ATR-RUN-012 |
| Contract Reference | CC-M4-05 Provider / Hosted Code Interpreter 故障排查要求 |
| Result | 配置文件值为 16384，Adapter 构造 Responses API 参数时从配置取该值；两个定向 Adapter 测试通过。真实 HVR-03 用量为 4444 output tokens 并成功交付，超过旧 4096 上限，是提高预算已产生实际效果的证据。未保存原始出站请求体，故不能独立审计每次 Provider 请求的实际参数值。当前 HVR-02 缺文件回执是 completed response 的文件提取失败，输出 5615 tokens，不支持 token 截断解释。历史 Provider 原始 `incomplete_details` 未留存；本轮没有真实 incomplete 响应可供解析，历史根因仍 UNKNOWN。 |
| Deviation | 无；未修改公开 Tool Schema 或用户 Prompt |

### IHR-016 — 区分明细与汇总表的身份校验并复测

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-24 |
| 阶段 | 最小诊断修复 / 回归 |
| Action | 保留投影完整性门禁；改进错误信息以定位缺失身份列的工作表，并增加回归：明细投影表必须有记录身份，纯汇总表不按明细身份规则检查。 |
| Files / Components | `office_engine/office_engine_m3/services/export_verification.py`、`office_engine/office_engine_m3/tests/test_export.py`；ATR-RUN-010 |
| Contract Reference | CC-M4-05 HVR-03 公式/汇总工作簿验证要求；既有 M3 完整性契约 |
| Result | M3 Export 定向测试 33/33 PASS。HVR-03 的当前明细表与汇总表均 `VERIFIED`，与独立 Oracle 一致；原始失败 XLSX 已不可取得，故不能声称查明 2026-11-23 历史具体工作表/单元格。完整性要求未放宽。 |
| Deviation | 无 |

### IHR-017 — Administrator 路径完成 HVR-01～03 复测

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-24 |
| 阶段 | 真实 UI HVR / 诊断 |
| Action | 按负责人最新明确指示，以 Administrator 通过 Odoo UI 完成 HVR-01～03。使用 GPT-5.6 Luna 与现有 Retriever/Office 工具；业务请求、Accept、Finalize 与文件下载均经页面操作。独立 Oracle 仅用于事后核验。 |
| Files / Components | `evidence/CC-M4-05/browser_hvr_admin_retest_20261124.txt`、`HVR-CC-M4-05.md`、`ATR-CC-M4-05.md`；HVR-01/03 下载 XLSX |
| Contract Reference | 冻结 CC-M4-05 HVR-01～03 / CC-TEST-002～009；负责人最新角色指示 |
| Result | HVR-01 PASS（管理员范围）：15/15 记录身份与指定字段匹配 Oracle，Candidate→Accept→Finalize→真实下载，SHA 一致。HVR-02 FAIL：两条独立 Thread 均取到 148 父记录/296 明细，但 Provider 输出缺文件或候选文件单元格校验失败，未产生可交付文件。HVR-03 PASS（管理员范围）：连续日期修正保留其他条件，15 订单/30 明细/10 汇总组与 Oracle 一致，Accept、Finalize 与下载 SHA 一致。未修改业务报价。 |
| Observation | 当前 GET/UI 消息、Provider 工具调用及 Session 可用；历史 Session/CSRF 的精确根因 UNKNOWN。历史 identity-column 失败的具体工作表/单元格 UNKNOWN。HVR-02 候选调用参数存在错误关系/数据映射线索，但工具未定位具体错配单元格。 |
| Deviation | 按负责人指示使用 Administrator；仅记录为冻结验收角色偏差，不作为本轮执行阻断。冻结 CC 文本未修改。 |
| Follow-up | HVR-02 按失败项保留，不声称 CC 关闭；CC-TEST-009 仍 BLOCKED。未提交 Git。 |

### IHR-018 — HVR-02 精确 RCA、最小修复与管理员 UI 复验

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-24 |
| 阶段 | HVR-02 RCA / M3 修复 / 自动化与真实 UI 复验 |
| Action | 对 v844 保留候选与独立 Oracle 逐行核对；查明失败涉及 `报价商品明细` 的身份列规则、关系值及 `客户商品汇总`。按 Collector pair 生成确定性的 Provider projection；修正通用计划指引与字段错误回执；保持验证器严格并提高诊断精度。用 Thread 2655 在 UI 重做原业务目标，接受 Candidate 889、Finalize 并真实下载。 |
| Exact RCA | v844 有 296 个物理明细行，但没有 `__office_parent_id` / `__office_record_id`；首个可定位错值为 `报价商品明细!B4`，S00002 实际 Customer Red、Oracle 为 Customer Blue。全量有 264 条 expected/actual 行实例不匹配、132 个报价的明细值不匹配，12/12 汇总组不匹配。Collector/Oracle 数据范围完整；交接表示要求 Hosted CI 自行重建父子关系，是本轮确认的根因。验证器正确拒绝了它。 |
| Files / Components | `office_engine_m3/services/data_handoff.py`、`dataset_collector.py`、`export_verification.py`、`models/llm_thread.py` 及其自动化测试；详细差异 `evidence/CC-M4-05/HVR02_postfix_failed_v844_diff_analysis.json`；完整调用轨迹 `evidence/CC-M4-05/HVR02_postfix_ui_trace_20261124.md` |
| Provider / handoff | Response `resp_0138debfe37eeac2016b0503c223f087d0b863d9c2b1ce68da`；request `req_5b91f72ef9d24305a67437d27953ea34`；input/output 98,490/4,548；handoff SHA `33f3bbac35f1cc708d918fc32c17e8da8328871c114098bd8fc702f0a132f797`；source 148 / relation 296 / pair 296 |
| Result | Candidate v889 总体状态 `partially_verified`，projection 回执 `VERIFIED`；隐藏 Oracle 确认 296 明细行、296 身份关系对、148 个报价、296 个明细身份及 12 个汇总组完全一致。Accept 后 Current/Last Valid=889；Finalize delivered；真实下载 SHA 与 Candidate / Finalize 回执同为 `c39b9f8ec009eef8a8e3871ceba2cdc62ed889a3a6fdae50dbe0ccfc6a233e1`。未修改报价。 |
| Automated Regression | ATR-RUN-018：M3 全模块 `0 failed, 0 error(s) of 80 tests`。本轮代码更改仅在 M3；未重复 M2 自动化全套，M2 状态生命周期经真实 HVR 路径覆盖。 |
| Deviation / Evidence Boundary | 使用 Administrator 按负责人直接要求；冻结 CC 未改。`odoo.conf` 配置 16384，Adapter 从该配置传入 `max_output_tokens`；Provider 原始 HTTP 请求体未留存，线上 wire 字段不作独立审计声明。 |
| Follow-up | 提交 CC-M4-05 关闭评审；不自行 CLOSED、不执行 Git 提交。 |

### IHR-019 — 负责人追加 HVR-04：出库订单导出及同 Thread 追加明细

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-24 |
| 阶段 | 真实 Odoo UI / Provider HVR-04 |
| Action | 使用 Codex 内置浏览器、Administrator、现有开发库 `odoo18e_llm`，在同一 Thread 2730 逐字发送两轮业务请求；不向 Agent 提供模型、字段或关系答案。第二轮早先遇到过期会话重定向，按 UI 登录后重送同一条第二轮请求并实际到达 Provider。 |
| Provider / Tools | OpenAI GPT-5.6 Luna / `gpt-5.6-luna`。首轮发送前 UI 为 Tools (2)：`odoo_record_retriever`、`office`；重新登录后第二轮 UI / Thread 持久化显示 6 个勾选项，含 Retriever 与 Office 及其已有辅助工具。两轮的调用 ID、工具参数与回执见 HVR-04 轨迹。 |
| Files / Components | `evidence/CC-M4-05/HVR04/HVR04_ui_trace_20261124.md`、`HVR04_oracle_comparison_20261124.json`、截图 `01_preflight_tools.png`、`02_second_round_prompt_ready.png`、`03_two_rounds_outcome.png` |
| Contract Reference | 负责人追加的 M3/M4 原始业务需求最终 HVR；作为 CC-M4-05 关闭评审的补充场景，不修改冻结 CC |
| Result | 首轮发现并描述了正确的出库订单模型，但项目等值查询返回 0 后 Agent 将其放宽到 `ilike`，最终命中合成子项目 7 单并生成 Candidate v890。只读 Oracle：主 `HOYMILES` 项目按 Order Date 为 228 单/382 明细，按 Outbound Date 为 0；日期解释影响结果，Agent 未澄清。第二轮 Agent 描述了关联明细和产品模型，但 Office `edit` 使用 `workbook_source=current` 时返回 `A current Office workbook upload is unavailable.`。 |
| Lifecycle / Side Effects | Candidate v890 保持待审核且整体状态为 `partially_verified`；session 841 的 Current 与 Last Valid 均为空。因范围已知错误，没有 Accept；无 Finalize、无真实浏览器下载、无第二个 Candidate。没有改写 Odoo 业务订单。 |
| Session Evidence | 第二轮早期发送于服务端 03:59:14、04:00:08、04:02:52 因登录会话指向被 dbfilter 拒绝的数据库而 303；重新登录后同一用户消息于 04:07:02 完成生成并返回 200，日志可见 4 次 Provider Chat Completions HTTP 200。具体日志行见 HVR04 轨迹引用。 |
| Deviation / Conclusion | Thread 2730 首次 HVR-04 FAIL：Agent 未保留项目范围并未澄清日期歧义；错误 Candidate 未被接受。该失败记录不覆盖。 |
| Follow-up | 见 IHR-020 的 Thread 2807 复测。 |

### IHR-020 — HVR-04 复测：同 Thread 两轮导出及真实下载

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-24 |
| 阶段 | 真实 Odoo UI / Provider / 独立 Oracle HVR-04 复测 |
| Action | 在现有开发库 `odoo18e_llm` 中以 Administrator 登录真实 Odoo UI，在同一 Thread 2807 先导出用户澄清后的 Hoymiles 名称包含范围和 2026 年 9 月 Outbound Date 订单；再按用户原文追加产品明细描述。未向 Agent 提供模型名、字段名、Domain 或关系路径。按其请求确认转换，并分别完成 Candidate 审核、Accept、Finalize 与附件菜单真实下载。 |
| Provider / Tools | OpenAI GPT-5.6 Luna / `gpt-5.6-luna`；UI 显示 Tools (6)，含 `odoo_record_retriever` 和 `office`。首轮 Office 调用 `call_oMtuHccJisygfgGAZfkYUt6z`，Accept `call_UyY7PIp632P4mpiyevZyJ2sx`、Finalize `call_B8C9aBLowsW6EASZ66m78HN8`；第二轮 Office `call_DWQovlPQlplPdool0ht4AI0z`，Accept `call_GLkJYh6QROPPXEJYlq1V1iVp`、Finalize `call_tGyrVFICGHE4nDgTmU6WVed5`。Provider request/response、Code Interpreter 调用和输出用量见复测报告。 |
| Result / Oracle | 原复测按宽泛 contains 查询范围核对了 7 个合成订单与其测试 Oracle，第二轮的 16 条产品组合也与该测试夹具相符。后续按用户指出的精确项目 ID 1 `HOYMILES` 及 `o_date` 重核为 0 条；原 7 行来自 project ID 29，故此前将其作为目标业务结果通过的结论被 IHR-021 更正。UI lifecycle 步骤事实保留。 |
| Artifact Integrity | 第一轮 Candidate/下载 SHA-256 `9f0724dad4784200cf4634e1002927c82117b6e021fda6fff0e245fe83444eea`。第二轮 Candidate 与最终下载 SHA-256 均为 `62363ce4d2b5f2827e188fa0648f2777cd2a6dcd1dde646798873f1bb4539f7c`。独立 XLSX 读取和 Oracle 通过；Office 回执保持 `PARTIALLY_VERIFIED`，没有宣称完整 OOXML 语义均已验证。工作簿可见 `__office_record_id` 辅助列，作为呈现限制记录，所有要求的业务字段均存在。 |
| Historical Evidence | Thread 2730 的错误项目范围、未澄清日期、未接受 Candidate 和未完成第二轮保持原始 FAIL 记录，不覆盖、不删除。 |
| Files / Components | `evidence/CC-M4-05/HVR04/HVR04_rerun_thread2807_20261124.md`、三个下载/候选 XLSX、三份 Oracle JSON、截图 `HVR04/20261124_rerun/16`～`24`。 |
| Follow-up | 不修改冻结 CC，不自行关闭 CC，不提交 Git。临时 Administrator 认证状态已恢复，验证会话已退出，临时认证材料已删除；未在报告中保留密码。 |

### IHR-021 — HVR-04 下载文件与目标 ORM 范围复核

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-24 |
| 阶段 | 只读 ORM 与最终下载文件核对 |
| Action | 使用已授权的现有开发库 `odoo18e_llm` 通过 `odoo-bin shell -c odoo.conf -d odoo18e_llm` 只读检查 Registry、项目和出库订单；读取 Thread 2807 第二轮最终 XLSX。没有直接 SQL、写入数据库、调用 Provider 或修改文件。 |
| ORM 解释 | `world.depot.outbound.order.project` 是指向 `project.project` 的 Many2one。HVR-04 的验收字段仍是此前确认的 `o_date`（Outbound Date），project ID 1 在 2026-09 为 0 单。用户后来贴出的 `date` Domain 经 ORM 原样复核为 228 单/382 明细，仅作 Order Date 与 Outbound Date 的差异对照，不构成 HVR 范围变更。 |
| 对照 | `project.name ilike 'hoymiles'` 会包含 ID 29/30/31 的合成测试项目，9 月 `o_date` 下实际只有 7 单，且全部属于 ID 29。下载 XLSX 的 7 个记录身份均为该项目；BillNo/Reference 含 M4TV 测试数据标记，产品名亦含 M4TV。7 行的 `delivery_street`、`delivery_city`、`delivery_zip` 均为 False。下载文件与保存证据副本 SHA 相同：`62363ce4d2b5f2827e188fa0648f2777cd2a6dcd1dde646798873f1bb4539f7c`。 |
| 边界样例 | 用户举例记录 272 属于项目 ID 1，但 Order Date 是 2025-10-20 且 Outbound Date 为空，不满足本次 `o_date` 条件。若把月份字段改为 `date`（Order Date），精确项目结果是 228 单/382 明细；不得将其静默当成用户指定的 Outbound Date。 |
| 登录错误 | 内置浏览器显示 `400 | My Website`、`Oops! Something went wrong.`；用户提供的 traceback 是 `BadRequest('Session expired (invalid CSRF token)')`。这是登录 POST 的 Session/CSRF 校验失败，不是密码错误。服务日志另有明确事件：会话绑定到 `odooce_karlrapp` 后被当前 `dbfilter` 拒绝并注销，之后 `odoo18e_llm` 登录成功；但没有请求关联 ID 能证明该 dbfilter 事件就是本次 CSRF 页面的直接原因。结论：会话/数据库上下文不一致是已证实的环境问题，是否直接触发这次 CSRF 错误仍 UNKNOWN。 |
| Result / Conclusion | Thread 2807 的真实 UI 生命周期已完成，但原 HVR-04 `o_date` 条件为 0 条时仍生成 7 行合成数据，业务判 FAIL；旧“PASS”评估已更正。Order Date 对照查询为 228 单/382 明细，不改变验收字段。相关报告追加更正，不改写冻结 CC、原始调用轨迹和历史 Oracle 文件。 |
| Evidence | `evidence/CC-M4-05/HVR04/HVR04_scope_recheck_20261124.md`、下载 XLSX、原下载 SHA、ORM shell 输出（本次执行结果）及原 HVR04 报告。 |

### IHR-022 — HVR-05 第一轮真实 UI 验收（Thread 3289）

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-25 |
| 阶段 | 真实 Odoo UI / GPT-5.6 Luna / ORM 独立 Oracle |
| 运行环境 | 本地开发库 `odoo18e_llm`。恢复过期的 Administrator UI 会话后，新建 Thread 3289；Provider 为 OpenAI GPT-5.6 Luna，模型 `gpt-5.6-luna`，UI 预检为 Tools (2)，仅选 `odoo_record_retriever` 与 `office`。验证后原 Administrator 密码哈希已恢复；临时认证材料未写入报告、代码或 Git。 |
| Agent 输入与澄清 | 第一轮按冻结追加验收原文发送。Agent 先询问月份对应日期语义，用户仅以业务语言确认按入库订单日期；随后 Agent 发现 4 个同名项目并询问范围，用户仅确认 HOYMILES 主项目、不含 M4 测试项目。没有向 Agent 提供技术模型名、字段名、Domain 或关联路径。 |
| Agent 规划与 Office 调用 | Office `export_records` call `call_Mq3lLHxpun1ysWACGY9cGQm2` 选择了正确的 HOYMILES 项目、日期范围和已确认状态，字段投影与用户要求相符，但没有添加“实际入库订单”子类型条件。Collector 回执：`source_record_count=228`、`projected_rows=228`、`identity_verified=true`、`projection_verification=VERIFIED`；Candidate v1114 SHA-256 `19394b80b076881c394420f07f3a63d01728c46af01f4cd2cb7e6a8254f9a8d1`，总体验证等级 `PARTIALLY_VERIFIED`。Provider 回执记录 request `req_432701e7593f4d6481700650a1d3541d`、response `resp_0029a160b483719a016b06bd65b64c87d0884983b1516caecc`、40,336 total tokens、73,840 ms；此处依据 Odoo 保留的调用回执，不声称独立捕获 Provider wire body。 |
| 独立 Oracle | Administrator 仅通过 Odoo ORM 对相同项目/日期/已确认范围作只读核验：不加订单子类型条件时 228 条，其中 `inbound=225`、`service=3`；按“入库订单”限定子类型后应为 225 条。故 Candidate 的 228 行中多 3 条服务类记录。Oracle 摘要位于 `evidence/CC-M4-05/HVR05/04_round1_oracle_scope_comparison.json`，SHA-256 `54df38aec61519283c7c85401bd8cd5fb528964b56f94c945d5dc6753bb41a44`。 |
| Candidate 处置 | 负责人以业务语言拒绝 Candidate。第一次带说明的拒绝回执为 `review_decision_invalid`（Office 要求单独的精确决策词）；随后单独发送“拒绝”，Office call `call_nx8RRXsYgFrVNExgTbgTX17g` 返回 `candidate_rejected`，Candidate v1114 状态为 `rejected`，Current 与 Last Valid 未改变。未 Accept、未 Finalize、未下载。 |
| 结论与后续 | **HVR-05 第一轮 FAIL**：业务范围错误，尽管候选工作表对 Agent 自己交付的 228 行通过身份投影检查。失败直接原因是查询计划缺少订单子类型条件；其更深层原因（Agent 为何漏掉该条件）没有足够内部推理证据，标记 UNKNOWN。由于不存在正确的 v1，第二、三轮依赖 v1 的连续修改验收均为 NOT REACHED；不以当前 Candidate 继续。 |
| 证据 | `evidence/CC-M4-05/HVR05/01_preflight_gpt56_tools2.png`、`02_round1_candidate1114_wrong_scope.png`、`02_round1_thread_snapshot.txt`、`03_round1_candidate1114_rejected.png`、`03_round1_reject_thread_snapshot.txt`、`04_round1_oracle_scope_comparison.json`。文件 SHA 清单见 ATR。 |

### IHR-023 — HVR-05 Many2one 关联新增列最小修复及第二轮复测

| 字段 | 记录 |
|---|---|
| 日期 | 2026-11-26（Asia/Shanghai） |
| 修复依据 | 获批 RCA：历史真实调用理解了业务口径，但 `collections=[]`，关联记录未收集。Collector 能力已由源码/组件测试支持，缺口是 Office Schema / Agent 规划指引没有明确说明何时及如何声明关联集合。 |
| 实施范围 | 修改现有 Office Schema `collections` 与 source/output 字段描述；加强 Agent 每次导出前的数据依赖核对；新增多轮新增关联字段上下文回归。未新增工具、模型、服务、校验门禁或业务专用逻辑；未改 Collector / Office 验证器。 |
| 源码位置 | `office_engine/office_engine_m3/models/llm_tool.py`（collections 及字段说明）；`office_engine/office_engine_m3/models/llm_thread.py`（mandatory data-dependency check）；`office_engine/office_engine_m3/tests/test_silent_retrieval.py`（多轮回归及 Schema 测试）；模块版本 `18.0.7.0.21`。 |
| 自动化验证 | 完整 `office_engine_m3` 套件：86 tests，0 failed、0 errors。日志 `evidence/CC-M4-05/HVR05/HVR05_00_regression_m3_86tests.log`，SHA-256 `62aeecb4df2a617af0a32fa87034d5f44c2ff950d491c97c251bd9c1fa34910e`。 |
| 第一轮基线 | Thread 3307 的 v1 文件 `HVR05_round1_downloaded.xlsx` SHA-256 `970aaa90c223f64066d0bee8e1f7d76ea367db21a390a32c2036cf0afe3e1224`；225 行、225 个唯一 identity。Oracle scope：HOYMILES project ID 1；2026-06-01 ≤ date < 2026-10-01；state=confirm；type=inbound。 |
| 第二轮 UI 任务 | 在 Thread 3307 追加“按已确认口径增加关联入库单据完成状态和日期”，未给 Agent 技术字段、模型或关系路径。最终 Office call `call_TjpjD3UbO6Ockb8PaLZs67wl` 自主规划 Many2one collection `stock_picking_id → stock.picking`，读取状态和完成日期；主表仍一单一行。 |
| 关联查询与 Provider 回执 | 225 root、224 related records、224 parent pairs。handoff SHA `de95b80d5ae8af752210ac7e6c1362f14ac442acda0f69f5ecdafd29fbffe81f`；request `req_0e39d134b55d43949ebb3a880ac246fa`，response `resp_03019b2936f73e1f016b07d31a263c87d0a38591c82197962f`；53,628 input / 2,704 output / 56,332 total tokens，59,936 ms。Provider input SHA 与 v1 相同。 |
| 下载与 Oracle | v1187 经 Odoo UI Accept、Finalize 和原生 Download；候选/下载 SHA 均为 `14eb1fe33010ef2ff7ba601a6f01ee9a4fca7f2b43a64b9467544fab58404629`。225 行/225 唯一 ID；相对 v1 身份集合无新增、遗漏或重复；四个原字段逐值匹配 v1，差异 0。ORM Oracle 的四个基础字段差异数为 0；完成状态 217 是 / 8 否；217 个完成日期非空并全部与 Oracle 匹配。完整摘要见 `HVR05_12_round2_oracle_comparison.json`。 |
| 验证边界 | Office verifier 保持 `PARTIALLY_VERIFIED` / `INSUFFICIENT_EVIDENCE`，没有更改语义。表头实际为“入库单完成日期”，原任务措辞为“入库单生效日期”；数据按已确认 date_done 口径匹配，标签差异单独记录。 |
| 第三轮状态 | 同 Thread 第三轮已提交。Agent 询问“目标货位”是入库单级目标位置还是明细行级目标位置；待负责人选择。第三轮尚未调用 Retriever / Office，HVR-05 未完成。 |
| 证据 | `evidence/CC-M4-05/HVR05/HVR05_11_round2_candidate1187_result.png`、`HVR05_11_round2_thread3307_snapshot.txt`、`HVR05_12_round2_finalized_downloaded.png`、`HVR05_12_round2_finalized_thread3307_snapshot.txt`、`HVR05_12_round2_v1187_download.xlsx`、`HVR05_12_round2_oracle_comparison.json`；第三轮待澄清截图和快照：`HVR05_13_round3_business_clarification.png`、`HVR05_13_round3_thread3307_pending.txt`。 |



### IHR-024 — CC-M3-05 关闭后继续 HVR-05 第三轮

| 字段 | 记录 |
|---|---|
| 日期 | 2026-11-27 |
| 前置授权 | 负责人批准 CC-M3-05 关闭，并授权将 `export_verification.py` 对嵌套数据结构的必要适配纳入该 CC；要求保留披露的遗留事项和测试边界、不扩大 M3-05 范围。随后要求依次执行 HVR-05 第三轮和 HVR-04 补测。 |
| HVR-05 线程及运行条件 | 同一 Odoo Thread 3307，Administrator UI、OpenAI GPT-5.6 Luna，使用 `odoo_record_retriever` 与 `office`。用户已明确目标是入库明细行级“目标位置”。未向 Agent 提供技术字段、模型、关联路径或预计算汇总。 |
| 正式路径结果 | Agent 经真实 Provider 和正式 Retriever/Office 路径生成 Candidate v1284。工具回执报告 225 根订单、708 条关联数据。候选 SHA-256：`01cc31f26b7f0d988bf9b308fe748e3cc2665d08c120a6a1a87317fdaa531892`。该回执仅证明 Candidate 已产生，不证明内容正确。 |
| Provider 回执 | request `req_f675b4b518c5484d8f822572c62d7eae`；response `resp_0b92e759954f3189016b08dce4ed9887d09951f4bd7b833e9d`；14,067 input、3,107 output、17,174 total tokens；79,348 ms。此为 Odoo 调用回执，不声称为独立捕获的 Provider wire body。 |
| 下载阻断 | Odoo 页面链接为 `sandbox:/web/content/14642?download=true`。Browser `downloadMedia()` 返回协议策略拒绝：仅允许 `http:`/`https:`，且明确禁止通过直接 HTTP、curl、ORM、原始 CDP 或其他浏览器表面绕过。原始结果见 `evidence/CC-M4-05/HVR05/HVR05_50_browser_download_policy_block_20261127.txt`。 |
| 状态与后续 | 实际 XLSX 未取得，不能 Oracle 核验；v1284 未 Accept、未 Finalize、未发布，Current 仍为 v1187。HVR-05 第三轮 BLOCKED，业务正确性 UNKNOWN。HVR-04 补测尚未开始，以遵守“先完成第三轮”的顺序。 |


### IHR-025 — HVR-05 第三轮手工下载身份及 708/4,547 ORM 复核

| 字段 | 记录 |
|---|---|
| 日期 | 2026-11-27 |
| 下载文件 | 用户手工下载件已保存为 `evidence/CC-M4-05/HVR05/HVR05_52_round3_manual_download.xlsx`；SHA-256 `41cb4abe5357e39ad5f3fe517284701530d3956175d416dfa234aca055d6b14f`。它与 Candidate v1284 回执 SHA `01cc31f26b7f0d988bf9b308fe748e3cc2665d08c120a6a1a87317fdaa531892` 不同，并与先前已拒绝 v1198 文件 SHA/字节数完全一致。下载文件不能作为 v1284 验收件。为何实际字节来自旧版本目前 UNKNOWN。 |
| 只读 ORM 方法 | 现有开发库 `odoo18e_llm`，`odoo-bin shell -c odoo.conf -d odoo18e_llm`，UID 1。以 v2 XLSX 中225个身份为范围，只读检查 Registry、关系记录、目标位置和既有 Oracle；未写数据库。 |
| 根记录完整性 | v2 的225个 ID 全部存在，业务域再次返回225条。 |
| 708 口径 | 225个订单通过 One2many 关系得到354条 `world.depot.inbound.order.product`，再得到354条 `world.depot.inbound.order.products.pallet`；总数708与 Candidate receipt 一致。354个托盘 `cspaceid` 均为空。 |
| 4,547 口径 | 订单 `stock_picking_id` 关联224个 `stock.picking`；其 `move_line_ids`（反向 `picking_id`）共4,547个唯一 `stock.move.line`。每行位置来自 `location_dest_id.complete_name`，4,547行均有目标位置名称。225单按该路径逐单结果与 `HVR05_35` Oracle 的记录行数及位置集合比较，差异均为0；219单有目标位置，6单为空。 |
| 原因判定 | 708 是产品/托盘关系节点的合计，不是同一类明细被截成708。v1284 实际计划选择订单→产品→托盘关系，并读取 `cspaceid`，未包含本次 Oracle 已确认的订单→Picking→库存移动明细路径。因此它是 Agent 关系路径/数据依赖选择与目标口径不匹配，当前不能作为正确候选接受。 |
| 状态 | v1284 未 Accept/Finalize，Current 仍为 v1187。手工文件身份与候选回执不匹配，不能代替 v1284 Oracle。请负责人重新从 Thread 3307 最新 09:32 版本1284链接取得独立文件并提供；先比对 SHA，再决定是否继续验收。HVR-04 未开始。 |
| 证据 | `HVR05/HVR05_55_round3_download_and_orm_relation_audit_20261127.md`、`HVR05_52_round3_manual_download.xlsx`、`HVR05_53_candidate1284_ui_snapshot_20261127.txt`、`HVR05_54_candidate1284_expanded_call_20261127.txt`、`HVR05_34_round3_v1198_oracle_comparison.json`、`HVR05_37_round3_v1198_detail_line_oracle_comparison.json`、`HVR05_35_round3_detail_line_oracle.json`。 |

### IHR-026 — HVR-05 第三轮完成及 HVR-04 补测

| 字段 | 记录 |
|---|---|
| 日期 | 2026-11-27 |
| HVR-05 Thread / 运行条件 | Thread 3307；真实 Odoo UI、Administrator、OpenAI GPT-5.6 Luna；第三轮业务口径为入库明细行级目标货位。未向 Agent 提供技术模型、字段、关系路径或预计算结果。 |
| HVR-05 关系与数量 RCA | 708 是354条 `world.depot.inbound.order.product` 加354条托盘记录；它们与实际入库作业明细不是同一集合。正确路径为225订单→224个 Picking→4,547条唯一库存移动明细；4,771 为224个 Picking 与4,547条明细的 receipt 合计。数量与逐单目标位置由只读 ORM Oracle 交叉核对；219单有位置、6单无位置。详见 `HVR05/HVR05_55_round3_download_and_orm_relation_audit_20261127.md`。 |
| HVR-05 Candidate 与文件 | Agent 在同 Thread 自主改为实际作业明细关系，生成 v1285。真实 UI 下载文件 `HVR05_58_round3_v1285_ui_download.xlsx` SHA-256 `09d8b0d3ab282bf96117ac282edf0bee64bd66506998d60d54a3c62720a26ac2`，与 Odoo Candidate SHA 一致。 |
| HVR-05 独立 Oracle | 225/225订单身份一致；与 v2 对照的原7列和值全部不变；新增位置按每单核对，225单差异0，4,547条明细 Oracle 一致。UI 完成 Accept、Finalize、真实附件下载。新列标题实际为英文 `Target Location`，与任务要求的中文“目标货位”语义对应，该标签差异披露保留。Candidate 内建验证等级仍为 `PARTIALLY_VERIFIED`，不改写为 VERIFIED。 |
| HVR-04 Scope / Thread | Thread 3666。日期按用户澄清的订单日期；项目按用户确认，包含名称带有 Hoymiles 的相关项目；Agent 自主发现4个项目并查询248张订单。没有向 Agent 提供模型名、字段名、Domain 或关联路径。此前 Thread 2730、2807 的历史失败及原 `o_date` 口径记录不覆盖。 |
| HVR-04 第一轮 | v1286 因把空文本输出为布尔 `False` 被完整性校验拒绝。用户仅作业务层空值澄清后，Agent 生成 v1287；真实 UI Accept、Finalize、Download。实际下载 SHA `393a70debd1217e69a1b63dc052602b22eb5fea790cbfbbf44abbcdccde2b2c4`。Oracle：248/248身份、5个业务字段及空白值全部一致。 |
| HVR-04 第二轮数据内容 | v1288、v1289 被拒绝：分别出现旧空白值被写成 `False`，以及产品项格式不符。v1290 的 Candidate 和最终 UI 下载 SHA 均为 `5b2b87d9c3e38a3af7b1ee29eb26eabe9152ebba2f5199dc0146225d467dd419`。独立 Oracle 核对248/248身份、第一轮5列和值逐格不变、435条产品明细逐单匹配；无明细的订单 id 3565 保持空白。两轮均完成 Accept、Finalize 与真实下载。 |
| HVR-04 交付缺陷与补救结果 | 下载文件检查发现 `产品明细描述` 列隐藏，业务用户无法直接看到。Agent 经真实 UI 收到两次仅修改显示状态的请求，均未生成 Candidate。第二次实际参数为 `action=edit`、`workbook_source=current`，但传入空对象 `source_query`、空 `tables`；执行回执为 `export_rejected` / `export_plan_or_integrity_invalid`，提示缺少 tables plan。工作簿未被更改。确认用户不可见的直接原因是 XLSX 隐藏列属性；该属性最初由 Provider/CI 写入的内部原因 UNKNOWN。 |
| HVR-04 判定 | 两轮数据身份和值正确，且生命周期完成；但新增业务列隐藏，UI 修正没有成功生成新版本。**HVR-04 补测最终 FAIL，不以数据内容 PASS 替代可见交付。** 不手工改文件、不绕过 Candidate 生命周期、不修改下载策略或产品代码。 |
| 证据 | HVR-05：`HVR05/HVR05_57_candidate1285_ui_20261127.txt`、`HVR05/HVR05_58_round3_v1285_ui_download.xlsx`、`HVR05/HVR05_59_v1285_oracle_comparison.json`（SHA-256 `879b2cadf8dbde46d35e20f42df6cc6c276c336d1b41e0d1c0b34a741ce9882a`）、`HVR05/HVR05_60_finalized_v1285_ui_20261127.txt`。HVR-04：`HVR04/HVR04_69_round1_v1287_ui_download.xlsx`、`HVR04/HVR04_70_round1_ui_download_oracle_20261127.json`、`HVR04/HVR04_89_candidate_v1290_preaccept.xlsx`、`HVR04/HVR04_93_round2_v1290_ui_download.xlsx`、`HVR04/HVR04_94_download_oracle_check.py`、`HVR04/HVR04_96_round2_final_download_oracle_20261127.json`（本轮重核 SHA-256 `852bed88869eb7e2a89f181f1dba64130786ba503114ec2de0921beea546227d`）、`HVR04/HVR04_98_visibility_correction_attempts_20261127.txt`、`HVR04/HVR04_99_visibility_correction_failure_20261127.png`、`HVR04/HVR04_100_ui_download_event_20261127.txt`。 |

### IHR-027 — HVR-04 修正关闭、HVR-05 负责人关闭及 HVR-06 失败证据

| 字段 | 记录 |
|---|---|
| 日期 | 2026-11-27 |
| HVR-04 可见列根因 | v1290 的产品明细描述列在 XLSX 第6列，hidden=true；该物理列在先前工作簿中曾用于隐藏身份数据。v1324 仅将此列设为可见。Provider/Hosted CI 的具体写入语句未保存，精确生成原因 UNKNOWN。 |
| HVR-04 路由根因边界 | Thread 3666 的真实 UI 工具参数含 action=edit 与空导出参数，结果却为 action=export_records / export_plan_or_integrity_invalid。错误边界是服务端路由运行时。当前源码以显式 action 分派，Schema/Agent 指引说明纯编辑不需 Retriever/tables；模块加载前的历史运行时快照缺失，是否为旧实例未重新加载无法唯一确认。 |
| HVR-04 修正验收 | v1324 Candidate 与实际 Odoo UI 下载 SHA 均为 f3c193fd8568b6a5b3f4accd27857803dd6e4de7c2c3613557a6945a32a09d9e；248个订单身份、全部单元格内容与 v1290 0差异；产品列可见、身份列隐藏。Accept、Finalize、真实下载完成。独立 Oracle JSON：HVR04/HVR04_106_v1324_final_download_oracle_20261127.json，SHA-256 5bc1958578b199bf6d096bd702c3d8c359adb433147faadab3ce44a568333e58。 |
| 回归 | ATR-RUN-019 M3：90 tests，0 failed、0 errors。日志：ATR-RUN-019_M3_route_fix_regression_20261127.log。 |
| HVR-05 | 负责人接受第三轮并批准关闭；Target Location 英文标题记为非阻断缺陷。详细事实沿用 IHR-026/既有第三轮证据，不重复执行。 |
| HVR-06 初始 Candidate | Thread 3784，Candidate v1325 仅有出库订单、出库产品明细、产品汇总；缺少入库订单明细、按月产品汇总、月度双向订单数，真实 UI 已拒绝。候选 SHA 3cc46efff1e7cdae1f8caf9f52258cf2abcdc62cc31b6e0240eb34d335ccfaa3。 |
| HVR-06 独立 ORM Oracle | 开发库 odoo18e_llm，普通 ORM 只读。项目 ID 1、订单日期 2026-06-01 至 2026-10-01（不含）、状态 confirm：入库基础228，其中 inbound 225、service 3；出库基础619，其中 outbound 619；产品明细行分别354、1,174。Agent 后续报告443/1,546与此结果不符。 |
| HVR-06 查询失败 | Agent 报告 Retriever 返回 INVALID_QUERY，并说明字段列表参数名损坏为 fields [；重试后相同错误停止。Odoo mail.message 只存工具执行开始与 assistant 总结，没有原始 Provider 参数，因此模型输出与中间序列化之间无法定责。未取得明细 handoff 或后续候选；三表输出、业务值、Accept、Finalize、下载均未到达。 |
| 当前处理 | HVR-04 补测 PASS；HVR-05 CLOSED（负责人批准）；HVR-06 FAIL / 未完成。CC-M4-05 仍开放，等待 HVR-06 后续处置和最终验收。 |
| 证据 | HVR-04：evidence/CC-M4-05/HVR04/HVR04_108_root_cause_and_fix_20261127.md、HVR04_104～107；HVR-06：HVR06_02～05、HVR06_04 UI 快照及截图。 |



### IHR-028 — HVR-06 多根导出续测及契约阻断记录

| 字段 | 记录 |
|---|---|
| 日期 / Thread | 2026-11-27；Thread 3786；真实 Odoo UI、Administrator、OpenAI GPT-5.6 Luna；UI 选中 Retriever 与 Office。 |
| UI 范围 | 原始业务目标与澄清保持 HOYMILES 主项目、2026年6—9月、已确认、仅入库与出库、按订单产品数量。没有给 Agent 技术字段或关系答案。 |
| 实际根查询 | 225张入库及619张出库完整返回；出库按500+119分页。只读 ORM Oracle 对产品明细为354及1,174行。 |
| Office 失败 | 534676 的表格列来源与采集计划不匹配；534698 声明不存在的出库关系边。两次均被接口拒绝、未创建 Candidate。最后轮534700之后只有 discover 534702，无该轮完整重查及 Office 请求。 |
| 核心限制 | export_records 只接受单 root 与已验证关系边；在本次目标数据中，没有 Registry/ORM 已验证的完整共同关系根。create 函数可附加同轮 Retriever 数据，但会 direct V1，违反 M3 T-M3-VERSION-001；没有用它绕过 Candidate。 |
| 代码/数据库 | 本条不修改产品代码、Prompt、Schema、数据库或服务状态。开发库只读检查普通 ORM，无 sudo。未新建数据库。 |
| 判定 | HVR-06 FAIL / 未完成；没有完整明细、三表 XLSX、Candidate、Accept、Finalize 或下载。Agent 深层规划原因 UNKNOWN；两个无效 Office 计划及其实际错误已确认。 |
| 证据 | `evidence/CC-M4-05/HVR06_09_multi_root_export_root_cause_20261127.md`；快照、截图、工具轨迹及关系根覆盖 JSON 的 SHA 见该报告第6节。 |



### IHR-029 — CC-M3-06 关闭后 HVR-06 Thread 4179 真实 UI 续测

| 字段 | 记录 |
|---|---|
| 日期 / Thread | 2026-11-27；Thread 4179；真实 Odoo 内置浏览器 UI；Administrator；OpenAI GPT-5.6 Luna / `gpt-5.6-luna`。Thread 绑定 Retriever 与 Office。 |
| 业务口径 | HOYMILES 主项目；订单日期2026-06-01至2026-10-01（不含）；状态 confirm；入库/出库订单类型；不含服务类及测试项目；按产品数量。用户只作业务口径确认，没有给模型、字段、Domain或关系路径。 |
| 根记录 | Tool Execution 544819 返回225/225入库订单；544821和544823返回500+119=619/619出库订单。只读 Odoo ORM Oracle 为225/619，根范围一致。 |
| 入库产品行 | 544817无效 Domain 返回 `INVALID_QUERY`；544833之后返回354条父级产品行。只读 ORM 查得354条父级产品行的直接产品关联全空，但其 One2many 下有354条真实子级产品行、产品关联缺失0，父子数量总和均为78,404。Agent未查询该实际产品子级，未完成入库明细所需数据依赖。源码依据：`addons/worlddepot/models/inbound_order.py:631-654,737-760`。 |
| 出库分页 | 首次三页调用544849/544851/544853以不同父订单ID列表617/627/627查询，count由1174升至1200；共返回1200行、1174唯一、26重复，Oracle差异为缺7、多7、2个范围外订单。显式范围重试544857/544861/544863的ID列表为626/627/628，count由1170升至1173；结果1173唯一行，对Oracle 1174行为缺2、多1，一个范围外订单。具体参数摘要与Tool Call ID见 `HVR06_12_thread4179_tool_trace_20261127.json`。 |
| Office/文件阶段 | 没有 Office Tool Call、Hosted CI、Candidate、Accept、Finalize或下载。多根交付业务 E2E 为 NOT REACHED；没有 Excel 可做工作表级 Oracle。 |
| 用户可见答复 | 最终 UI 答复直接展示技术模型、字段及关联对象名称，并将父级 `product_id` 为空概括为没有可核验产品来源；只读 ORM 证明实际产品行存在于下一层关系。记录为独立的业务交互边界缺陷，不是数据未交付的根因。 |
| 判定与边界 | HVR-06 FAIL / 未完成。确认的 Agent 行为缺口是未追踪入库子级产品依赖，以及跨页查询每次重建不同父ID列表；更深层模型内部原因 UNKNOWN。没有证据表明 M3-06 Collector/Handoff 在本次被调用或失败。没有修改代码、Prompt、业务数据或配置。CC-M4-05 保持开放。 |
| 证据 | `evidence/CC-M4-05/HVR06/HVR06_12_thread4179_execution_20261127.md`；Tool/Oracle JSON SHA-256 `4424d61bf275958b788402cd815f9497e02b661f0d498810029895f0845d85eb`；UI截图 SHA-256 `8c960c1075cd15ad15948322906c4fb06cd08401738b6d1564a45a3a8fa6324f`。 |
