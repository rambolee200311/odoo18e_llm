# IP-CC-03 Security Integration — IHR

**执行日期：** 2026-12-11  
**基线：** IP-CC-03 Security Integration v1.0；SRS-Agent-Access-Control v1.2；TDD v1.1；Implementation Plan v1.1  
**环境：** 本地 Docker Odoo 18 CE，非生产数据库 `odoo18e_llm`，UI `http://127.0.0.1:8070`  
**最终模块版本：** `wd_agent 18.0.1.0.33`（installed/latest 均已在测试后独立核实）  
**建议状态：** L1 PASS；L2 PASS；提交用户验收，尚未正式关闭 CC-03

## 实施内容

| 组件 | 变更 |
|---|---|
| `wd_agent/models/agent_access.py` | 复用既有 `_check_model_operation()`；补齐显式关系字段、Domain、View specification、排序、分组与 Web List 返回关系值的 Agent Read 和当前用户 Record Rule 检查。 |
| `wd_agent/models/agent_runtime.py` | Runtime 的模型发现、字段描述、sample/local ORM 投影及 Export 入口使用现有 Object Access；关系访问在既有查询路径逐级检查。 |
| `wd_agent/models/view_generator.py` | 直接模型及 Recordset View 的公开服务检查 Agent/Odoo Read；Agent Action 请求从同源 Referer 或 Context 定位后，按数据库中的 Action、Header、owner、TTL、resource_refs、model 和用户组校验。Dataset 继续使用 Workspace 方案 A。 |
| `wd_agent/controllers/agent_action_security.py` | 仅挂接 Odoo DataSet 的 `web_search_read`、`web_read_group`、`web_read`，以及原生 CSV/XLSX Export；新增精确的 Odoo 导出预设元数据 RPC 例外，其他 Agent 业务模型不匹配仍拒绝。 |
| `wd_agent/tests/test_security_integration.py` | 6 个 TransactionCase 与 1 个 HttpCase，覆盖 Agent/Odoo 权限交集、Odoo 关系显示名及分组泄露行为、Local Projection、View Generator、Context 删除、Referer、撤权、Export 预设元数据 RPC 与 Workspace 方案 A。 |
| `wd_agent/__manifest__.py` | 版本为 `18.0.1.0.33`。 |

没有新增授权模型、用户组授权、全局 ORM 拦截器、查询/数据处理引擎、数据血缘、逐行撤权、业务验证器、写 API 或 Runtime 门禁。没有修改 Prompt、Mapping、Skill 或 Function Schema。

## 可复现工程缺陷与最小修复

在真实 Agent Action List UI 中打开标准 Odoo Export 对话框时，Odoo 会以当前页面的 Action Context 调用 `ir.exports.search_read` 读取保存的导出预设。若将这个技术元数据 RPC 当成对 Agent Action 业务模型的读取，模型名不匹配检查会拒绝标准 Export UI。原始服务端证据见 [L2-Export-UI-Blocker.log](evidence/L2-Export-UI-Blocker.log)。

最小修复是在 `AgentAwareDataSet.call_kw` 内只让 `("ir.exports", "search_read")` 按 Odoo 原生权限处理。没有放宽普通业务模型的 Action/model 匹配；显式 Agent 标识指向其他业务模型仍失败关闭。实际 `/web/export/csv`、`/web/export/xlsx` 仍经过持久 Action/Header 校验和 Agent Object Read 检查，测试及真实 UI 均验证撤权拒绝。该修复不构成任意模型 RPC 例外。

另将 Referer-only 且 Action 模型与 RPC 模型不一致的无关背景请求交还 Odoo 原生权限处理；存在显式 Agent Context 且业务模型不匹配仍拒绝。删除客户端 Context 后，浏览器同源 Referer 定位到持久 Action/Header，后续 Agent Read 撤销仍被阻止。

## 验证及部署记录

1. 在本地 Odoo Apps UI 查看并执行 `wd_agent` Upgrade。Odoo Shell 随后确认 `state=installed`、`installed_version=latest_version=18.0.1.0.33`。
2. 最终代码状态下停止共享测试库的持久 Odoo 容器，执行以下定向升级与回归，再恢复服务：

   ```sh
   docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' stop odoo
   docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' run --rm --no-deps odoo -d odoo18e_llm -u wd_agent --test-enable --test-tags /wd_agent:TestWdAgentSecurityIntegration,/wd_agent:TestWdAgentActionRpcHttp --stop-after-init --http-port=8092 --max-cron-threads=0
   docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' up -d odoo
   ```

   最终定向进程退出码为 0；7 个安全集成测试均启动且无测试失败/错误，完整日志见 [L1-L2-Final-Component-Tests.log](evidence/L1-L2-Final-Component-Tests.log)。期间有测试断言曾错误地把 `ir.exports.search_read` 的 list 返回值当成字典；保留的初次失败为测试断言错误，修正后重跑通过，见 [L1-L2-Export-Metadata-Fix-Initial-Assertion-Failure.log](evidence/L1-L2-Export-Metadata-Fix-Initial-Assertion-Failure.log) 与通过日志。
3. 真实 Odoo UI 检查直接模型 List Action 的首屏/分页、搜索、排序、Context 移除、授权撤销、CSV/XLSX 导出对话框及导出授权；在 Agent Read 撤销时打开标准 Contacts Action，确认普通 Odoo 人工访问不受 Agent deny 影响。细节和截图见 [L2-Real-UI-RPC-Results.md](evidence/L2-Real-UI-RPC-Results.md)。
4. Odoo 18 关系 Record Rules 与 Web List 行为仍以 [Source-Behavior-Probe.md](evidence/Source-Behavior-Probe.md) 的实际 ORM/Web Model 输出为依据，并由最终定向测试回归：`web_read` / `web_search_read` 的 Many2one 显示名及 `web_read_group` 关联分组可能返回被 Record Rule 隐藏对象；响应交付前的服务端关系检查拒绝这些值。关系 Domain 的现有探测未发现隐藏记录；结论只适用于该测试数据与规则。
5. 使用现有 `_cron_cleanup()` 清理本轮 3 个临时 Header、7 个登记 Action/View、3 行 Dataset 数据；删除本轮新增的 `res.partner` Agent Grant 及 81 条合成联系人。新 Shell 事务确认 Header、Row、Action、View、Menu、Grant 和合成联系人均无残留。历史 `res_partner.autopost_bills` 列仍为 `column_default=NULL, is_nullable=NO`。
6. Docker Odoo 恢复运行，容器状态 Up，`GET /web/login` 返回 200；浏览器恢复至 Business API Access Rights 页面。源文件 `py_compile` 与 `git diff --check` 均通过。

## 历史全量回归

保留此前 `/wd_agent` 全量回归的 **4 failed、17 errors / 104 tests**，没有以定向通过覆盖历史，也没有扩修无关问题。失败类别为既有 Knowledge Catalog 源码/预存记录冲突、当前测试环境缺少 Python Worker 镜像配置、历史 `res_partner.autopost_bills NOT NULL` 列与 Registry 不一致、以及一项既有 Runtime Knowledge continuation 断言。原始日志见 [ATR](ATR.md) 中链接的两份 Full Regression 证据。本次最终定向回归以最终变更状态通过；本轮没有重跑全量套件。

## 范围与后续边界

- 没有调用真实 LLM、执行 PVT 或完整业务用户任务。
- Workspace 保持方案 A：快照继续使用 owner/Run/TTL 隔离，不新增源权限重查或数据血缘。
- 跨 worker 授权缓存验证保留 IP-CC-04 L4，不作为本 CC L1/L2 关闭条件。
- 两项 Security TV、真实用户任务及最终整体验收仍在 IP-CC-04。

## 补充验收确认（2026-12-11）

- 原生 `/web/export/csv` 与 `/web/export/xlsx` 均在读取受 Record Rule 隐藏的关联 `res.country` 时被 Odoo ORM 拒绝，返回 HTTP 500，未生成文件，响应中没有受限记录标记；该验证范围内未发现导出泄露，不增加 Agent 导出机制。
- 精确复用 CC-01/02 已有 21 项对象及 Business API 授权测试，结果 `0 failed, 0 error(s) of 21 tests`。
- Docker Odoo 服务已恢复并经 HTTP 200 确认。详细证据与测试探针历史见[补充验收报告](Supplementary-Acceptance-Report.md)及[证据索引](evidence/INDEX.md)。
- IP-CC-03 的 L1/L2 保持 PASS，L4 仍 PENDING；CC-03 等待用户验收，不因此自动关闭。

