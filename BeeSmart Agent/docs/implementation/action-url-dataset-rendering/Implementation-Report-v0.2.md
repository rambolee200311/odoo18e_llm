# Action URL 与 Local Dataset 查询窗口实施报告 v0.2

日期：2026-12-20  
实现版本：BeeSmart Agent `18.0.1.0.60`  
状态：已实施，定向自动化测试通过，真实任务复验完成

## 实施范围

按 v0.2 Frozen 方案，完成受信任运行时 Base URL、按业务模型配置的现有 Action 元数据、Local Dataset `order/limit/offset` 窗口物化及完整性说明。没有新增 Function、URL Skill、业务模型、URL 管理配置或 Action；没有改动 ACL、Object Access、Record Rules、Dataset 授权或业务记录。

## 实现结果

### Base URL

`/wd_agent/send` 在认证请求处理期间采集浏览器 `Origin` 和请求 `host_url`，仅将服务端采集的值放入该次 SSE Runtime 的环境上下文。Runtime 规范化 Origin，优先使用浏览器 Origin，其次请求 Origin，最后才使用 `web.base.url`。两个来源不一致时写入 `runtime_base_url_origin_mismatch` 运行事件，保留配置原值；没有自动修改 `web.base.url`。

本次环境中配置地址为 `http://localhost:8091`，浏览器访问地址为 `http://127.0.0.1:8070`。有效链接使用实际浏览器地址，TV01–TV03 的代表性链接均在该实例打开正确记录。

源码：[`main.py`](../../../wd_agent/controllers/main.py#L186)、[`agent_runtime.py`](../../../wd_agent/models/agent_runtime.py#L1454)、[`agent_runtime.py`](../../../wd_agent/models/agent_runtime.py#L511)。

### Business Mapping 的 Action 配置

沿用公开 Business Mapping 中严格解析的 `wd_agent_actions` JSON 块。Action XML ID 作为**具体业务模型**的映射项配置；同一模型可以配置多个有不同 `scenario` 的现有 Window Action。服务端仅在模型可读检查之后解析已映射 XML ID，并核对 Action 类型、目标模型、Form 视图和用户组可见性；Agent 没有获得 `ir.actions.*` 通用读取权限。

本次映射：

- `world.depot.outbound.order`：常规及 SUNRISE 场景 Action，定义见 [`outbound_order.md`](../../../wd_agent/mappings/outbound_order.md#L23)。
- `world.depot.inbound.order`：常规及 SUNRISE 场景 Action，定义见 [`inbound_order.md`](../../../wd_agent/mappings/inbound_order.md#L23)。
- `stock.picking`：现有通用库存作业 Action，定义见 [`stock.md`](../../../wd_agent/mappings/stock.md#L23)。

知识目录中的 `mapping.stock` 已发布为 v2（知识版本记录 2506）；其余 Mapping 按现有公开 Mapping 发布机制加载。本次没有新建 Skill。

Action 元数据解析见 [`agent_runtime.py`](../../../wd_agent/models/agent_runtime.py#L1380)。

### Local Dataset 查询窗口

Local `search_records` 现在将规范化源排序和 `limit/offset` 直接交给当前用户的 ORM 分页查询；每页读取量不超过剩余 limit，达到窗口边界后停止。Dataset Header、Function 返回值及派生 Dataset 的 `source_query` 保留 `order`、`effective_order`、`limit` 和 `offset`。

窗口完整性明确区分：无 limit/offset 时，`complete=true` 指所有匹配记录；有界或偏移查询时，`complete=true` 只表示所请求的有序窗口完整，`completeness_scope="query_window"`，不能称为未截断的所有匹配记录。排序字段、模型访问、Record Rules、来源授权清单和 Dataset 生命周期继续使用既有机制。

实现见 [`agent_runtime.py`](../../../wd_agent/models/agent_runtime.py#L1567)；Function 契约见同文件 `search_records` 定义。TV02 的查询排序与 limit 直接在 ORM 查询执行，不需要 Python Worker 排序/截断；本任务没有重构 Worker。

### 运行时链接规则

Runtime 提供当前实例有效 Base URL，并要求 Agent 用 `describe_model.navigation_actions` 中与业务场景匹配的 Action ID，结合真实 Record ID 生成 `/odoo/action-{action_id}/{record_id}`。URL 继续作为普通 Dataset 数据经已存在的受控字符串计算和 URL widget 显示；链接本身不授予记录访问权限。

## 验证摘要

- 模块版本：`18.0.1.0.60`。
- Odoo 原生目标测试：15 项 post-tests，`0 failed, 0 error(s)`，0.39 秒、851 ORM queries；测试日志另列 wd_agent 17 项统计。
- 使用原始 TV01、TV02、TV03 提示词，在独立 Auto Thread 中完成 Agent 任务；三项 List View 与代表性业务单据链接均在浏览器中打开核验。
- 自动化测试期间出现既有 `column.filter.field.info` 无表的 Registry 日志错误及字段参数警告，但目标测试通过。本次没有处理该无关环境问题。
- Docker Odoo 8070 服务已恢复，HTTP 检查返回 200。

真实任务及证据边界见 [真实任务验收报告 v0.2](Real-Agent-Task-Acceptance-Report-v0.2.md)；测试明细见 [自动化测试报告 v0.2](Automated-Test-Report-v0.2.md)。

## 未改变的安全边界

Action ID 只作为导航数据。生成、存储或点击 URL 不会执行 Action，也不绕过 Odoo ACL、Record Rules、当前用户模型读取检查或现有 Dataset 授权。Action XML ID 来源于已发布 Mapping；未映射或不匹配的 Action 不会被猜测或自动创建。
