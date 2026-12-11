# IP-CC-03 Security Integration — 执行报告

**日期：** 2026-12-11  
**基线：** 冻结 IP-CC-03 Security Integration v1.0；SRS-Agent-Access-Control v1.2；TDD v1.1；Implementation Plan v1.1  
**环境：** 本地 Docker Odoo 18 CE / Python 3.11 / 非生产数据库 `odoo18e_llm` / `127.0.0.1:8070`  
**模块版本：** `wd_agent 18.0.1.0.33`  
**结论：** L1 PASS；L2 PASS；提交用户验收；CC-03 尚未正式关闭。未调用真实 LLM，未执行完整业务任务或 PVT。

## 实施与验证摘要

将 CC-01/02 的 Agent 全局 Object/API 授权检查接入已批准的 Runtime、显式关联读取、View Generator、Agent 原生 List RPC、导出和撤权路径。Object/API 授权与当前 Odoo 用户 ACL/Record Rules 分别检查，执行权限取两者交集。关联模型 Record Rules 先用当前 Odoo 18 的 ORM/Web Model 实际行为探测，再针对已观察到的关联显示值及分组值暴露，在响应交付前检查目标记录。

原生 Action 的识别不把客户端 Context 当授权凭据：Context 和同源 Referer 只帮助定位；服务端继续核验数据库中的 Action、Header、owner、TTL、`resource_refs`、模型和用户可访问范围。Context 删除但 Referer 仍标识 Agent Action 时，撤销 Agent Read 后同一 Action 的下一次读取被拒绝。Context 与 Referer 均缺失时，标准 Odoo `call_kw` 不携带可区分 Agent/人工来源的独立 Action 标识，按普通 Odoo 原生 ACL/Record Rules 处理，保留合法人工访问语义。

Workspace 保持方案 A：Dataset 使用现有 owner、Run、TTL 和结果模型访问规则；不新增源权限逐行复核或数据血缘。跨 worker 验证属于 IP-CC-04 L4，不作为 CC-03 单进程环境的关闭条件。

## L1 / L2 结果

| 层级 | 结果 | 证据 |
|---|---|---|
| L1 定向自动化 | PASS：最终 7 项（6 TransactionCase、1 HttpCase）启动执行，无测试失败/错误，进程退出码 0 | [最终定向日志](evidence/L1-L2-Final-Component-Tests.log)、[命令及状态](evidence/L1-L2-Final-Component-Tests-Status.md) |
| L2 实际 Odoo UI/RPC | PASS：List 加载、分页、搜索、排序、Context 删除后的 Agent Action 识别、撤权拒绝、标准导出及撤权拒绝、普通 Odoo Contacts 人工访问、Workspace 方案 A Dataset 展示均有实际证据 | [L2 UI/RPC 记录](evidence/L2-Real-UI-RPC-Results.md) 及截图索引 |
| Odoo 关系行为 | PASS：当前测试范围内探测并覆盖根模型规则、关系 Domain、Many2one 显示值及关联分组返回行为；最终 Agent 响应检查阻止不可读关联标识/值交付 | [源码行为探测](evidence/Source-Behavior-Probe.md) 与最终定向测试 |
| L4 跨 worker | 未执行，按冻结契约留待 IP-CC-04 L4 | 不影响本次 CC-03 单进程 L1/L2 结论 |

最终模块版本已独立核实为 installed/latest `18.0.1.0.33`。Odoo 常驻容器恢复为 Up，`GET /web/login` 返回 200；临时授权、合成记录、Dataset 行、Action、View、Menu 和 Header 已清理。无业务数据修改。

## 根因与最小修复

L2 初次使用真实 Agent List 的标准导出对话框时，Odoo 前端以 Agent Action Context 调用 `ir.exports.search_read` 读取导出预设。原有 Action/model mismatch 处理把此 UI 元数据请求误判成对 Agent 业务模型的访问，阻断 Export UI。日志证据见 [L2-Export-UI-Blocker.log](evidence/L2-Export-UI-Blocker.log)。

最小修复只允许精确的 `("ir.exports", "search_read")` 元数据 RPC 走 Odoo 原生权限；它不放宽其他模型的 mismatch 检查，也不替代真实 `/web/export/csv`、`/web/export/xlsx` 端点上的 Action/Header 与 Agent Read 校验。真实 UI 验证确认允许时导出请求完成，撤权后导出被拒绝。对 Odoo 运行结果的字典/列表类型初次断言错误另行保留；修正测试断言后最终 7 项定向套件通过。该初始失败是测试断言错误，不是产品缺陷。

先前 View Generator 空白页截图仍作为历史证据保留；其后真实 Agent Action List 已可正常显示并完成上述 UI 验证。不得删除或覆盖历史截图及早期记录。

## 完整回归及历史记录

此前 `/wd_agent` 全量回归在 104 项中报告 **4 failed、17 errors**，仍保留在 [原始全量回归日志](evidence/Full-Wd-Agent-Regression-After-Cleanup.log)。失败包含 Knowledge continuation 断言、Agent 权限夹具状态未准备、测试数据库 `res_partner.autopost_bills` 非空约束与当前 Registry 不一致等非本次最终定向测试范围问题。该全量套件没有在最终变更后重跑，因此不宣称全量回归通过；也不以其失败否定最终针对 CC-03 组件的定向结果。Registry 的 `column.filter.field.info has no table` 和第三方 `@api.model create` 弃用告警同样原样保留，不在本 CC 扩修。

本次对测试失败分类：

- 工程缺陷：标准 Export UI 预设读取被 Action/model mismatch 误挡；已作精确例外并由 UI/RPC 和定向测试验证。
- 测试断言缺陷：`ir.exports.search_read` 返回 list，测试曾误作 dict；断言修正后通过。
- 环境/历史回归：当前数据库遗留列与 Registry 不匹配、全量测试夹具授权/Knowledge 状态差异；未扩修。
- 未完成项：跨 worker 语义保留 L4；不属于本 CC L1/L2 阻断项。

## 调用链路与效率分析

本轮未运行模型用户任务，因此没有 Responses、Function Calling、Token 或模型耗时数据。CC-03 所需安全访问路径为：

1. Runtime/数据准备入口调用既有 Object Access 服务，按请求实际模型及关联模型检查 Agent Read 与当前用户权限。
2. View Generator 创建原生 Action 时验证模型权限，并将 Action/Header/owner/TTL/资源引用持久化。
3. 浏览器访问 Action 后，Odoo 原生 `DataSet.call_kw` 处理 `web_search_read`、`web_read_group`、`web_read`。Controller 仅在 Action 定位到 Agent 资源时执行 Agent 授权；服务端核对实际持久资源，RPC 成功后检查 Odoo Web Model 返回的关联记录。
4. 标准 Export 预设读取仅为 Odoo UI 元数据；实际 CSV/XLSX Export 仍经过 Agent Action 和模型权限检查。
5. Workspace Dataset 保持 owner/Run/TTL，不回溯查询源模型授权。

为达成既定安全结果所必需的是 ORM/Runtime 检查、持久 Action 识别、原生 List RPC 的前后检查和 Export 检查。额外工作仅来自一次真实 UI 发现的 Export 预设技术元数据请求；以单个精确 Odoo RPC 元数据例外解决，没有增加通用代理或额外 Function。用户任务链路、重复模型调用和 Token 效率未在本 CC 测量，也不推测。

## 范围与关闭状态

- 未新增权限平台、全局 ORM 拦截器、查询引擎、数据血缘、业务验证器、运行时任务门禁或通用 ORM 写入能力。
- 未修改 Prompt、Mapping、Skill 或 Function Schema。
- 未调用真实 LLM、未执行 Security TV/完整业务任务、未启动 CC-04。
- 本报告提交 L1/L2 技术验收；等待用户验收，不代表 CC 已正式关闭。

## 交付物

- [IHR](IHR.md)
- [ATR](ATR.md)
- [访问路径追溯图](Access-Path-Trace.md)
- [L2 UI/RPC 证据](evidence/L2-Real-UI-RPC-Results.md)
- [证据索引](evidence/INDEX.md)
- [原始证据文件](evidence/)

## 补充验收（2026-12-11）

用户要求的两项补充确认已完成，详见[补充验收报告](Supplementary-Acceptance-Report.md)。Odoo 原生 CSV/XLSX Export 在模型 ACL 和 Agent Read 均允许、但相关 `res.country` 记录被当前用户 Record Rule 隐藏时，两个端点均由原生 ORM Record Rule 拒绝，响应 HTTP 500，未生成文件且未返回合成受限国家标记。复用 CC-01/02 的 21 项对象与 Business API 授权测试全部通过（9 + 12，0 failed、0 error）。没有发现实际泄露或需要修改产品授权逻辑的缺陷。

早期无 CSRF 探针及第二次 XLSX 测试夹具失败记录均保留，最终结论仅采用修正后的实际端点探针。Docker Odoo 服务已恢复并确认 HTTP 200。全量回归遗留问题保持未处理；CC-03 仍等待用户验收，L4 为 PENDING。
