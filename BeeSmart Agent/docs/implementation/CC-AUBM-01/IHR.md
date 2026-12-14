# IHR — CC-AUBM-01 Usage Ledger

## 0. 文档治理

本文记录 CC-AUBM-01 的实际实施事实。实施历史为追加记录；测试执行结果见 [ATR](ATR.md)，不由 IHR 判定 Coding Contract 已闭环。

## 1. 执行元数据

| 字段 | 值 |
|---|---|
| IHR 文档 | `IHR.md`，Intent ID `CC-AUBM-01-Usage-Ledger` |
| CC 引用 | [CC-AUBM-01 Usage Ledger v0.1](../../design/analytics-usage-budget/CC-AUBM-01-Usage-Ledger-v0.1-Draft.md)，Frozen |
| 模块 | `wd_agent`，版本 `18.0.1.0.35` |
| 工作类型 | 新功能：事务独立 Usage Run/Response 台账 |
| 实施负责人 | Codex |
| 时间 | 2026-12-14，Asia/Shanghai |
| 当前实施状态 | Implementation Complete |
| Branch | `codex/cc-m4-02-intent-planning` |
| Base Commit | `32318f3a84b41e8f15de0017e9a8774459e4f7b6`；实现未提交 |

## 2. Coding Contract 基线

| 项 | 引用 |
|---|---|
| 范围 | CC §1–§4；Usage Run/Response 模型、Runtime 接线、事务外持久化及相应 ACL |
| 主要行为 | CC §2、§5.1–§5.7 |
| 保留边界 | CC §3；不改 Runtime 路由、Prompt、Function 语义、安全授权、任务状态语义；不做真实模型调用 |
| 自动化验收 | CC §5；执行细节与证据见 ATR |

## 3. 当前实施状态摘要

| 项 | 状态 |
|---|---|
| CC 实施范围 | 已完成；未扩展到 UI、定价、Spend、预算、历史回填或 Provider 对账 |
| Preservation Impact | None；Runtime 的业务调用路径和任务返回语义保留 |
| Deviation | None |
| Stop Condition | 未触发 |
| Open Issues | 2 项 Deferred，见 §7 |
| Revert | 未发生 |
| 当前状态 | Implementation Complete；不代表 CC 已获最终关闭 |

## 4. 实施历史条目（仅追加）

| IHR ID | 时间 | 阶段 | Action / Files | Contract Reference | Result | Deviation / Follow-up |
|---|---|---|---|---|---|---|
| IHR-001 | 2026-12-14 | Implementation | 在 `wd_agent` 新增 Usage Run、Usage Response ORM 模型，包含唯一键、查询索引、独立任务与 Usage 状态、Token 已知/完整性字段；Thread/Message 仅保存逻辑 ID。 | CC §2、§5.1 | Completed | None |
| IHR-002 | 2026-12-14 | Implementation | 新增 ledger service，以独立 Odoo cursor 和事务写入；请求前持久化 pending Response，异常只记脱敏诊断事件，不提交 Runtime 主 cursor。 | CC §2、§5.2 | Completed | None |
| IHR-003 | 2026-12-14 | Implementation | 在 Runtime 接入 Run 生命周期、模型/Manifest 标识、每次 Responses 请求及返回、Usage、Function/Hosted CI 聚合、任务终态与耗时；失败和 incomplete 状态与 Usage 完整度分开记录。 | CC §2、§5.1–§5.2 | Completed | None |
| IHR-004 | 2026-12-14 | Implementation | 新增 nullable 数值的 `known` 与聚合 `complete` 标志。Odoo 18 Integer ORM 将数据库 NULL 归一为 Python `0`，因此单靠数值字段不能区分未知与确知为零。 | CC §5.1；SRS Usage known/unknown 语义 | Completed | None |
| IHR-005 | 2026-12-14 | Implementation | 为普通内部用户配置 Usage 行只读 ACL 与按用户隔离的 Record Rules；Runtime writer 仍通过独立服务账户持久化。 | CC §4 权限边界 | Completed | 管理员跨用户访问组策略仍待 PD-AUBM-10 / 后续 CC 决策 |
| IHR-006 | 2026-12-14 | Implementation | 注册定向 Odoo 自动化测试，覆盖事务回滚、失败边界、Thread 删除保留、读权限和工具/耗时聚合。 | CC §5 | Completed | 执行结果只记入 ATR |
| IHR-007 | 2026-12-14 | Follow-up | 记录用户批准的历史 Usage 决策：不回填，统计从新 Ledger 启用开始。 | CC §7；PD-AUBM-09 | Completed | 不重建逐 Response 历史 |

## 5. 实际变更清单

| 文件 | 变更 | CC 关联 |
|---|---|---|
| `BeeSmart Agent/wd_agent/__manifest__.py` | 模块版本升至 `18.0.1.0.35` | 模块升级 |
| `BeeSmart Agent/wd_agent/models/__init__.py` | 注册 Usage Ledger 模型 | CC §2 |
| `BeeSmart Agent/wd_agent/models/usage_ledger.py` | 新增 Run、Response 模型与独立事务写入服务 | CC §2、§5.1–§5.2 |
| `BeeSmart Agent/wd_agent/models/agent_runtime.py` | Runtime 事件接线及工具/任务事实写入 | CC §2 |
| `BeeSmart Agent/wd_agent/models/runtime_logging.py` | 提取 Response Usage 明细并保持现有聚合接口兼容 | CC §2 |
| `BeeSmart Agent/wd_agent/security/ir.model.access.csv` | Usage 模型内部用户只读 ACL | CC §4 |
| `BeeSmart Agent/wd_agent/security/wd_agent_rules.xml` | 普通用户只能读自己的 Usage 行 | CC §4 |
| `BeeSmart Agent/wd_agent/tests/__init__.py` | 注册测试文件 | CC §5 |
| `BeeSmart Agent/wd_agent/tests/test_usage_ledger.py` | 新增 Usage Ledger 自动化及 ORM/Runtime 集成用例 | CC §5 |
| `BeeSmart Agent/docs/implementation/CC-AUBM-01/IHR.md`、`ATR.md` | 新增实施历史与自动化测试记录；原始测试日志单独保存在 `evidence/` | 工程审计 |

测试日志及执行结果位于 `BeeSmart Agent/docs/implementation/CC-AUBM-01/evidence/`，由 ATR 索引。

## 6. 偏离与停止条件

| 事件 | 处理 |
|---|---|
| Unauthorized / Approved Deviation | None |
| Stop Condition | None |
| Revert | None |
| Baseline Change | CC、SRS、TDD 未变更 |

## 7. 遗留问题与后续

| ID | 状态 | 内容 |
|---|---|---|
| IHR-OPEN-001 | Resolved 2026-12-14 | PD-AUBM-09 已批准：历史 `usage_json` 不回填；统计从新 Ledger 启用开始。 |
| IHR-OPEN-002 | Deferred | PD-AUBM-10 管理员跨用户查询权限组未决定；本次只实现普通用户自有记录读取。 |
| IHR-OPEN-003 | Deferred | 完整 `wd_agent` 历史回归、真实 Provider 调用及完整业务 HVR 不属于本 CC；当前仅执行 CC 指定的目标测试。 |

## 8. 移交摘要

实现范围限于 CC-AUBM-01 Usage Ledger。当前代码没有 Git commit，当前分支 HEAD 为上述 Base Commit，工作树含本次代码及文档变更，另有一个与本 CC 无关的 CC-04 验收报告预存修改。自动化执行证据和限制见 [ATR](ATR.md)。后续验收应以冻结 CC、该实现快照及 ATR 的明确覆盖范围为准。
