# IHR — CC-02 Local Data Workspace 与动态 List View

| 项目 | 记录 |
|---|---|
| 基线 | CC-02 v0.2 Frozen |
| 实施日期 | 2026-12-16 |
| 模块版本 | `18.0.1.0.46` |
| 环境 | 本地 Docker Odoo；数据库 `odoo18e_llm`；端口 8070 |
| 实施状态 | Dataset-only 架构、迁移、L1/L2 和批准范围内的 HVR 已完成；2026-12-17 按用户指示关闭 CC-02。Security、Technical Delivery 在 CC 范围内通过；未解决业务口径及探索项保留并转入 v1.0 产品发布验收，不改写为通过 |
| 环境边界 | 未操作生产环境；未改 Odoo 核心、普通业务 Action/View/菜单、用户组或权限策略；未改变模型路由 |

## 实施摘要

### Agent 查询结果只能从 Dataset 交付

- Runtime 的工具清单不再暴露 `create_model_view` 和 `create_recordset_view`；Dispatcher 对旧名称无副作用地返回 `unsupported_result_view_source`。
- `search_records(result_mode="local")` 要求 Dataset columns 并完整物化；Recordset 结果不再作为查询 List View 来源。系统指令要求 Agent 先生成完整 Dataset，再调用唯一的 `create_dataset_view`。
- Dataset View Generator 将结果模型固定为 `wd.agent.result.row`，固定 Header domain/context，并为 List/Search View ID 显式绑定专属 Action。
- Dataset 结果列表设为只读；UI 与服务端 RPC 写入保护复用现有 Odoo ORM ACL 与 CC-01 所有权校验。受控 Dataset 转换、脚本计算及清理接口保留。
- Dataset 投影使用稳定分页完整物化；Sample、单页和截断结果不能作为完整 List View 交付。

### 默认视图与历史 Agent 资源

- 新 Dataset View 使用较大的选择 priority，并从 Odoo 隐式默认视图候选中排除；Agent Action 显式绑定自己的 View/Search View。
- 升级前快照登记了 13 个带精确 Workspace Header 引用的历史源模型 Agent Action/View。`.45` post-migrate 将这 13 个 Header 的有效期设为过去时间，并停用唯一关联 View 13/13；原 Action 行及其模型、domain/context 与 View 绑定保留，Action 本身不删除或改写为另一模型。Odoo 原生 Action Load 在源模型 View 解析前先检查 Header TTL 并返回资源过期错误，因此旧链接不能回落到源业务模型默认列表。
- 迁移前无菜单引用；13 个登记 View 均无其他共享 Action/View 引用。迁移前记录见 [legacy-resource-pre-migration.json](evidence/legacy-resource-pre-migration.json)。迁移后只读 ORM 查询确认 13 个 Action 与 13 个 View 仍存在、所有 View 为 `active=false`；原 Action 的 res_model、domain/context 与 View 绑定保留。旧入口安全性由服务端先行检查过期 Header 保证，不依赖清除 domain 或移除 View 绑定。
- 27 个未由 Header 精确登记的 Agent 前缀 Action 未被自动迁移；它们依既有 CC-01 机制失败关闭，不作来源猜测。未修改任何业务菜单或普通业务视图。
- post-migrate 可重复运行；L1/L2 覆盖重复执行及不安全/不明确资源跳过行为。

## 主要实现组件

| 组件 | 实施 |
|---|---|
| `models/agent_runtime.py` | Dataset-only Function 定义、系统指令、旧 Function 拒绝、完整结果链路 |
| `models/view_generator.py` | 固定结果模型、显式 View 绑定、只读 Action/View、legacy 资源迁移和旧链接失效检查 |
| `models/ir_ui_view.py` | 默认视图选择隔离 |
| `models/result_set.py` | Dataset/Row 只读与 owner 范围保护 |
| `controllers/agent_action_security.py` | Odoo Agent Action Load/RPC 入口拒绝检查 |
| `migrations/18.0.1.0.45/post-migrate.py` | 基于精确登记信息的一次性安全迁移 |
| `tests/test_local_view_results.py`, `test_result_projection.py`, `test_result_set_storage.py`, `test_view_priority.py`, `test_cc02_migration.py` | Function 来源、完整物化、投影、只读、优先级和迁移覆盖 |

## 复核

- `git diff --check`：通过。
- Python 源码编译检查：通过。
- 本地模块升级及 post-migrate：成功；模块状态为 installed、版本 `18.0.1.0.45`。
- 本地 Odoo 8070 服务恢复运行。
- 组件 L1/L2 及历史 run-03 分类详见 [ATR-CC-02.md](ATR-CC-02.md)。
- 首轮 TV01–TV03 与普通用户浏览器核验已执行；TV01/TV02 部分交付、本地首轮 TV03 因 script_sandbox_unavailable 未生成汇总结果。普通用户 A 的跨 owner 服务端读取均拒绝，A 会话原生出库菜单仍正常。后续用户修订的分类筛选任务单独记于下文，不替代首轮失败记录。

## 用户修订提示词后的 HVR 补充

本 IHR 所记本地 TV03 失败是历史结果，保持不变。用户随后指定将 Sunrise 筛选提示词改为“产品分类名称包含 Sunrise”。依据此前明确授权，使用测试主机 `3.79.7.8` 的独立克隆库完成补充 HVR：项目关联范围的单独尝试因记录的 Odoo/Agent Read 权限前置条件未交付；用户修订的分类范围任务则成功完成 1,317 行明细物化、218 行汇总 Dataset 和只读 Action 1217。没有修改源码、原 Odoo 实例或权限策略。逐 Response/Function/Usage 及 `rate_missing` 记录见 [TV03A](TV03A-AWS-Project-Association-Execution-Report.md)、[TV03B](TV03B-AWS-Category-Revision-Execution-Report.md) 和补充 [脱敏事件](evidence/cc02-aws-hvr-runtime-events.jsonl)。此前记录的 OPEN 状态为当时状态；CC-02 当前结论见最终验收报告，已按用户指示关闭。

证据归档后已停止隔离 Odoo 进程并删除本次专用克隆数据库、其 Filestore/配置/临时密码/日志及上传的模块临时包。原有 Odoo 实例与数据库、预载 Worker Image 未更改；克隆库内临时 `stock.quant` Agent Read grant 随克隆库一并移除。

## TV01 / TV02 用户请求重跑记录

2026-12-16 使用本地非生产库和普通用户 A 新建 Thread，Auto Knowledge Mode 下各独立提交一项原始任务。没有修改产品源码、ACL、Agent Read grants、Mapping、Skill、Worker 或模型路由。

- TV01 新建 Thread 41501 / Run `3ed6c3528de7436cb82b33252734ab5b`，生成 Action 1491；Header 1248 与结果表均为 248 行。普通用户 UI 可以打开只读视图。关系投影 `picking_Out` 仍在 Runtime `odoo_source_field_read` 检查处返回 `business_data_access_denied` / `AgentObjectAccessError`，因此关联出库单号仍缺。详见 [TV01 重跑报告](TV01-Rerun-20261216-Execution-Report.md)。
- TV02 新建 Thread 41502 / Run `9b8b337935444f1da11b48cfc3d018f4`，在首个 Responses 流收到 `RemoteProtocolError`，无 Response ID、最终 Usage 或 Function 调用，没有交付数据视图。详见 [TV02 重跑报告](TV02-Rerun-20261216-Execution-Report.md)。
- Runtime wall-clock 时间戳与 monotonic elapsed 出现差异，原因未确认。截图已归档到 `evidence/cc02-tv01-rerun-20261216-*` 和 `evidence/cc02-tv02-rerun-20261216-error.png`。

重跑报告不覆盖首轮 HVR、L1/L2 或既有 Action 1489/1490 结果；没有追加自动化测试或再次重试。该段记录时 CC-02 尚未关闭；后续关闭状态见 Final Acceptance Report。

## 2026-12-17 权限路径核查、关系上下文修复及补充 HVR

- `wd_agent` 升至 `18.0.1.0.46`。Runtime 在 Many2one 投影中捕获 `AgentObjectAccessError` 时保留实际检查层、拒绝模型/字段/操作/原因，并同时记录源模型、完整源字段路径和目标模型。没有更改 ACL、Agent Read 授权、Record Rules 规则、Mapping、Skill、Prompt、模型路由、Workspace 或 Worker。
- 针对性自动化覆盖：（a）当前用户对来源模型有权读取、目标国家记录被明确 Read Record Rule 拒绝时，Function 错误仍携带 `res.partner.country_id.name` → `res.country`、`odoo_check_access` 上下文且不留下部分 Dataset；（b）目标模型 `res.country` 没有任何 active Read Record Rules 时，具备 Odoo/Agent Read 的普通用户可以直接查询该模型，并能经 `res.partner.country_id.name` 物化 Many2one Dataset。两项测试均完成，测试进程退出码 0。证据日志：[cc02-projection-access-context-l1.log](evidence/cc02-projection-access-context-l1.log)。日志中既有 `Model column.filter.field.info has no table` registry ERROR 与本次用例无关，未扩大处理。
- 源码路径仍以 Odoo 原生访问为准：`_model_for_read` 与 `_check_model_operation` 执行模型 Agent grant / Odoo ACL 检查；查询由当前用户环境的 ORM `search` 执行 Record Rules；相关记录用当前用户环境重新 browse 后调用 Odoo `check_access(operation)`。代码没有自行枚举/组合 `ir.rule`，也没有要求逐记录授权。无适用 Read Record Rules 不会单独构成拒绝条件；Record Rules 仍由 Odoo ORM 按其原生规则语义处理。
- 新建测试用户 UID 1629，仅用既有普通业务读取组；不含 `base.group_system` 或 `TV-PRIVATE-SKILL-01 CMR Read Only`。TV01、TV02 权限预检通过。旧 A/B 用户与专项限制规则保留原状，供限制规则拒绝及所有权测试。
- TV01 独立新 Run `e98db834467b460da284a7726ce4665c`，创建 Action 1492，完整物化 248 行；`picking_Out.name` 关系投影成功。TV02 独立新 Run `d84d5aa04b7441ed82236e1672c8312a`，按用户此前指定的产品分类名称包含 Sunrise 筛选创建 Action 1493，完整物化 968 行，产品/仓库/库位/批次关联投影成功。两个 Action 均通过真实浏览器打开。独立执行报告：[TV01](TV01-Rerun-20261217-Execution-Report.md)、[TV02](TV02-Rerun-20261217-Execution-Report.md)；[浏览器证据记录](evidence/cc02-tv01-tv02-rerun-20261217-ui.md)。
- TV01 实际出库日期列来自订单 `o_date`，未证明等于 Picking `date_done`；TV02 Runtime 加入 `quantity > 0`，而用户提示词未指定该下限。两项业务口径均留待用户判断，不据技术交付自行接受。
- 本地 Docker Odoo 8070 服务恢复运行。Worker 部署配置未更改，继续单独登记。
