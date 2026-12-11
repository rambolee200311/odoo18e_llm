# IP-CC-03 Security Integration — 访问路径追溯图

本图对应 `wd_agent 18.0.1.0.33` 和本地单进程 Odoo 18 实测范围。Agent 全局授权与当前用户原生 Odoo 权限分别检查；两者任一拒绝，适用的 Agent 访问即拒绝。跨 worker 语义留在 IP-CC-04 L4。

```mermaid
flowchart TD
    subgraph RUNTIME[Agent Runtime / 数据准备]
        RF[ORM Runtime Function] --> RM[agent_runtime._model_for_read 等入口]
        RM --> OA[wd.agent.access: _check_model_operation / _check_model_paths]
        OA --> BOTH{Agent Model Read AND 当前用户 ACL / Record Rules}
        BOTH -->|任一拒绝| DENY[AccessError / 不交付数据]
        BOTH -->|允许| ORM[当前用户 Odoo Environment 与 ORM]
        ORM --> PROJ[投影 / domain / order / export 字段检查]
    end

    subgraph VIEW[View Generator]
        VG[create_model_view / create_recordset_view] --> VGCHK[模型与字段关系授权]
        VGCHK --> ACT[持久 ir.actions.act_window + Header resource_refs]
        ACT --> ACTIONURL[浏览器打开同源 /odoo/action-ID]
    end

    subgraph READRPC[Agent 原生 List 读取]
        ACTIONURL --> RPC[DataSet.call_kw]
        RPC --> LOC{服务端是否能定位 Agent Action?}
        LOC -->|Agent Context 标识| RESOLVE[_resolve_agent_action]
        LOC -->|无 Context；同源 Referer 指向 Action| RESOLVE
        LOC -->|Context 与 Referer 均无| NATIVE[普通 Odoo RPC：仅 Odoo ACL / Record Rules]
        RESOLVE --> PERSIST[数据库复核 Action / Header / owner / TTL / resource_refs / model / 用户范围]
        PERSIST --> PRE[请求前核验 Agent Model Read 与请求关系字段]
        PRE -->|通过| ODOO[Odoo 原生 web_search_read / web_read_group / web_read]
        ODOO --> POST[响应前核验实际返回的关系记录 ID]
        POST -->|全部可读| UI[返回 List UI]
        PRE -->|拒绝| DENY
        PERSIST -->|资源无效、过期、归属或模型不符| DENY
        POST -->|Agent 或用户规则不允许| DENY
        META[精确例外：ir.exports.search_read 导出预设元数据] --> ODOO
    end

    subgraph EXPORT[原生 CSV / XLSX Export]
        UI --> EXPUI[Odoo Export 对话框]
        EXPUI --> META
        EXPUI --> EP[/web/export/csv 或 /web/export/xlsx]
        EP --> EC[同源 Context / Referer 定位 Action]
        EC --> EH[持久 Action / Header / owner / TTL / refs / model 检查]
        EH --> EXACC[Agent Model Read + 关系导出字段检查]
        EXACC --> EXODOO[Odoo 原生 ExportFormat + 当前用户 ORM]
        EXACC -->|拒绝| DENY
    end

    subgraph DATASET[Local Data Workspace 方案 A]
        PROJ --> WS[Header / Typed Row 本地结果集]
        WS --> DATAACT[Dataset List Action]
        DATAACT --> DSUI[owner / Run / TTL / 结果模型 ACL 与 Record Rules]
        DSUI --> DSREAD[Dataset List]
    end
```

## 访问入口及职责

| 入口 | 代码位置 | 检查及边界 |
|---|---|---|
| Runtime ORM | `wd_agent/models/agent_runtime.py` 中 `_model_for_read`、`_search_records`、`_materialize_projection`、`_export_records` 等 | 使用 Object Access 服务逐层检查实际访问的模型和显式关联路径；业务读取由当前用户 Environment 执行。 |
| Object Access | `wd_agent/models/agent_access.py` 中 `_check_model_operation`、`_check_model_paths`、`_check_web_read_spec_models`、`_check_web_read_relations` | 检查 Agent 全局 Object grant、当前用户原生 Model ACL 和实际记录的 Record Rules；Web Model 返回关联记录时，按实际 ID 再检查。 |
| View Generator | `wd_agent/models/view_generator.py` 的 View 创建与 Agent Action RPC 检查方法 | 生成时检查模型；后续以数据库中的 Action/Header、owner、有效期、`resource_refs`、模型及可访问用户范围确认 Agent 资源。 |
| 原生 List RPC | `wd_agent/controllers/agent_action_security.py::AgentAwareDataSet.call_kw` | 仅对 Odoo List 的 `web_search_read`、`web_read_group`、`web_read` 执行 Agent Action 识别与授权。检查前后仍调用 Odoo 原生实现；未识别到 Agent 来源时不更改普通 Odoo RPC 权限语义。 |
| Export | `AgentAwareCSVExport.web_export_csv`、`AgentAwareExcelExport.web_export_xlsx` | 实际导出仍检查持久 Agent Action、Object Read 与导出关系字段，再调用 Odoo 原生 ExportFormat；仅 Export 对话框的 `ir.exports.search_read` 元数据请求按标准 Odoo 权限处理。 |
| Workspace Dataset | `wd.agent.result.set` / `wd.agent.result.row` 与既有 Dataset Action | 保持方案 A：owner、Run、TTL 和结果模型 ACL/Record Rules；不重新检查源模型授权，不引入 lineage。 |

## Context 删除及人工访问安全边界

Odoo `DataSet.call_kw` 请求不包含独立的 Action ID。客户端 Agent Context 和 HTTP Referer 都只是**定位线索**，不能单独授予访问。测试及 UI 实测确认：

1. 删除 Action Context 中的 `wd_agent_header_id` / `wd_agent_action_id` 后，同源 Referer 仍指向 `/odoo/action-<id>`；服务端从中定位候选 Action，再复核数据库 Action/Header、owner、TTL、`resource_refs`、模型和用户范围。Agent Read 仍允许时可访问，已提交撤权后同一 Action 的下一次读取被拒绝。
2. 显式 Agent Context 的资源标识与请求模型冲突时失败关闭。Referer-only 情况下，Odoo 页面可能同时发起无关后台请求；若该后台 RPC 模型不匹配，则不误归为当前 Agent 业务读取，回到 Odoo 原生权限检查。
3. Context 与 Referer 都被移除时，请求协议没有信息可将该调用与合法人工 Odoo RPC 区分。此时按当前用户的原生 ACL/Record Rules 处理，保证 Agent deny 不影响合法人工 Action。真实 UI 中，关闭 Agent `res.partner` Read 后，普通 Contacts Action 仍可打开。

以上定位边界不把 Context 当作唯一安全控制，也不声称可在请求中不存在任何 Agent 来源信息时强行区分调用来源。实际 HttpCase、真实 UI 与截图链接见 [L2 验证记录](evidence/L2-Real-UI-RPC-Results.md)。

## Odoo 关联 Record Rules 与 List RPC 的实际行为

在当前 Odoo 18 测试环境先用隔离数据实测，再实施最小集成：根模型 `search` 按 Record Rule 过滤；本次 relation Domain 探测未暴露隐藏父记录；但原生 `web_read` / `web_search_read` 的 Many2one 显示值和 `web_read_group` 的关联分组值可能带出被目标模型 Record Rule 隐藏记录的 ID/名称。故 Agent List 的原生 Web Model 响应在交付浏览器前检查实际关联 ID。结论限于实际探测的 Odoo 版本、测试用户、字段及规则；不推断所有关联查询都安全。详见 [Source Behavior Probe](evidence/Source-Behavior-Probe.md) 与最终组件测试日志。

## 确切的元数据 RPC 例外

Odoo 标准 Export 对话框会在 Agent List Context 下调用 `ir.exports.search_read` 读取导出预设。这是 Export UI 元数据，不是对 Agent Action 业务模型的读取。因此仅对精确的 `(model, method) = ("ir.exports", "search_read")` 交由 Odoo 原生 ACL/Record Rules。这个例外不授权任意 `ir.exports` 方法，也不跳过 CSV/XLSX 正式导出路径的 Agent Object Read 检查。初次阻断和修复后实测分别保存在 [L2-Export-UI-Blocker.log](evidence/L2-Export-UI-Blocker.log) 与 [L2-Real-UI-RPC-Results.md](evidence/L2-Real-UI-RPC-Results.md)。

## 不包含的控制

没有新增全局 ORM 拦截器、权限平台、通用查询/数据处理引擎、业务验证器、源数据血缘或逐行撤权复核。没有以单进程测试代替跨 worker 验证；跨 worker 授权撤销为 IP-CC-04 L4。
