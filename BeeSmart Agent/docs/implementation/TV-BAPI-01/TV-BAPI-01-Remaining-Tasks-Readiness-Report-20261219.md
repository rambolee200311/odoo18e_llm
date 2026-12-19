# TV-BAPI-01 — TV02–TV05 执行前置复核

日期：2026-12-19  
环境：现有 Docker Odoo `8070`、开发库 `odoo18e_llm`  
结论：**TV02–TV05 未提交 Agent Runtime，均为 BLOCKED / INCOMPLETE。**

## 本次检查范围

复核 TV02–TV05 的必要执行路径，未创建 Thread/Run、未调用 Provider、未读取库存业务明细、未更改配置或业务数据，也未执行 SQL。通过 Odoo Shell 只读 ORM 核实开关与 API 注册状态。

| 检查项 | 实际状态 |
|---|---|
| Docker Odoo | `bee-smart-ipcc03-l2-odoo-1` 运行中；8070 登录端点 HTTP 200 |
| 历史库存 API | `stock.historical_inventory` 为 `registered/enabled` |
| Local Data Workspace | `wd_agent.local_data_workspace_enabled=False` |
| Hosted CI | `wd_agent.hosted_ci_runtime_enabled=False` |
| Registry 结果交付字段 | 不存在 `result_delivery_mode` |
| Provider 调用 / Run / Function Call | 0 / 0 / 0 |

## 共同阻断

现有 Dispatcher 将 Business API 完整 JSON 结果作为 Function output 返回；Runtime 会将该 output 放入后续 Provider 请求。当前没有 Business API 结果到 Local Data Workspace Dataset 的通用物化入口。将 TV02–TV05 的库存明细通过 Direct API 返回 Agent，会把完整业务结果送入大模型上下文，违反项目验证规范中“不将完整业务数据集传给大模型”的要求。此前授权的最多 6 行、两次 Provider 样本验证已经完成，不能据此扩大为完整数据集传输。

此前提交的 [`Generic-Business-API-Dataset-Delivery-Design-v0.1-Draft.md`](Generic-Business-API-Dataset-Delivery-Design-v0.1-Draft.md) 是待评审设计稿，尚未获准实施。该通用缺口必须先按已评审并获批准的方案补齐，之后才可安全执行这些任务。

## 各 TV 状态

| 任务 | 状态 | 主要阻断 |
|---|---|---|
| TV02 — 指定产品与货位 | **BLOCKED** | 需要通过标准 API 获得完整结果并在 Workspace 过滤；API→Dataset 通路不存在。 |
| TV03 — 跨存货大类合并 | **BLOCKED** | 除共同阻断外，需要多个完整结果集合并及分组汇总；完整库存行不能经 Direct 路径送入模型。 |
| TV04 — 跨日期变化 | **BLOCKED** | 除共同阻断外，需要本地跨日期对齐、缺失侧补零及差额计算。 |
| TV05 — 复杂二次计算与交付 | **BLOCKED** | 需要 API 完整 Dataset、Worker 计算及 Excel/List View 交付；Workspace 关闭，API Dataset 入口不存在，Hosted CI 关闭。 |

以上任务没有产生 API 参数、返回行数、Workspace Dataset、计算结果或交付物，因此不能评为 PASS 或 FAIL。TV01 小样本结果以及无 Skill / Package Skill 两项调用证据见各自独立报告；不替代 TV02–TV05。

## 后续入口

请先评审并明确批准通用 Business API→Local Data Workspace 设计稿的实施范围，以及测试环境中启用 Workspace / 交付能力的范围。完成并验证通用能力后，逐项执行 TV02–TV05；不向 Provider 发送完整库存数据，且不把任何单项通过记作 TV-BAPI-01 整体验收通过。
