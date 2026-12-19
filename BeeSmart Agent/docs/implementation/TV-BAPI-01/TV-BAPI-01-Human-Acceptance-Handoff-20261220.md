# TV-BAPI-01 人工验收交接

日期：2026-12-20（Asia/Shanghai）  
状态：Administrator 人工验收通过，TV-BAPI-01 已关闭（2026-12-20）。

## 当前版本与实例状态

- Odoo addon：`wd_agent 18.0.1.0.53`（工作区 manifest 版本；Ubuntu 实例版本亦记录为 `.53`）。
- 人工验收环境：Ubuntu `3.79.7.8:8091`，非生产数据库 `odoo18e_llm`。
- 本次只读状态核对：登录页 HTTP 200；通过 Odoo ORM 核实 API `stock.historical_inventory` 为 `registered/enabled`；公共 Skill `skill.historical_inventory_query_analysis` 为 Active，Published v1。
- Docker 8070 开发实例没有停止或修改。
- 本阶段不再执行自动化测试、Provider 调用或源码开发；不再消耗 Provider 预算。

## TV-BAPI-01 相关实现范围

本地分支为 `codex/beesmart-v1rc-deployment`。与 Business API 注册及通用数据交付有关的主要源码位置：

- `wd_agent/models/business_api_registry.py`、`wd_agent/models/business_api_registry_model.py`、`wd_agent/views/business_api_registry_views.xml`：Registry 管理、API 定义与启用状态、Function Discovery/Dispatcher、Dataset 交付设置。
- `wd_agent/models/agent_runtime.py`：基于已启用 API 的 Function 暴露及实时调用；本地 Dataset 处理、List View 和 XLSX 交付；完整业务明细保留在本地 Workspace。
- `wd_agent/models/result_set.py`：Workspace Dataset 的结果引用、读取与派生结果处理。
- `wd_agent/skills/historical_inventory/SKILL.md`：已发布历史库存查询 Skill 的业务指导；不授予 API 调用权限。
- `wd_agent/tests/`、`wd_agent_api_test/tests/`：Registry/权限、Dataset 交付、Knowledge 与 XLSX 相关定向自动化测试资产。既有测试证据保留在各实施报告及原始记录中。

本次 TV 补充验收没有修改历史库存算法或 API 入参。历史库存 API 业务实现和独立正确性证据见 `Historical-Inventory-API-Independent-Validation-Report-20261219.md`。

## 报告索引

- [最终补充验收报告](TV-BAPI-01-Final-Supplemental-Acceptance-Report-20261220.md)：总状态、环境边界及 TV01–TV10 当前结论。
- [TV07 Auto Skill 验证](TV07-Auto-Skill-Validation-Report-20261220.md)。
- [TV09 双 Thread 可重复性验证](TV09-Reproducibility-Validation-Report-20261220.md)。
- [TV10 API 禁用与恢复验证](TV10-API-Authorization-Supplemental-Validation-Report-20261220.md)。
- [Provider 费率与成本对账](TV-BAPI-01-Provider-Cost-Reconciliation-Report-20261220.md)：历史费率补齐、每个 Run 的成本与预算余额。
- [原 TV-BAPI-01 Skill 对比及验收汇总](TV-BAPI-01-Skill-Comparison-and-Acceptance-Summary-20261219.md)：原始验收和本轮补充记录入口。

原始各 TV 报告、失败记录、重试和补充证据均保留。TV02 原始 FAIL、TV04 原始 INCOMPLETE 仍按原报告状态记录；补充验收通过不将其改写为 PASS。

## Administrator 人工验收入口

在验收电脑建立 SSH 本地转发：

```sh
ssh -N -L 18091:127.0.0.1:8091 ubuntu@3.79.7.8
```

浏览器打开 <http://127.0.0.1:18091/web/login>，选择数据库 `odoo18e_llm`，使用 Administrator 登录。验收重点包括：

- Agent 历史库存查询页面及新建 Threads `23413–23417`。
- TV09 List View Actions `1228–1229` 和对应 Excel 附件。
- TV10 禁用时明确拒绝、恢复启用后可正常查询的两条执行证据。
- API Registry 中历史库存 API 保持启用，公共历史库存 Skill 保持 Published v1。

## Git 状态与后续提交边界

工作区曾存在多项尚未提交的变更，包含 Business API/Workspace 实施、发布文档与制品、其他 CC/IFMM 报告等。本次关闭仅提交 TV-BAPI-01 / CC-BAPI-REG-01 所需源码、测试与文档；离线发布、IFMM 等无关变更继续留在工作区，不并入本次提交。
