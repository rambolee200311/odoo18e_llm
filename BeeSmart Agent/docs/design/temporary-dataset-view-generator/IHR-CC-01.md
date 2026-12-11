# IHR — CC-01 Temporary Result Set Storage

## 0. 文档治理

- 本 IHR 唯一关联 `CC-01`；历史条目只追加，当前摘要可更新。
- IHR 记录实现事实；自动测试细节见 [ATR-CC-01](ATR-CC-01.md)，不在本文件复制测试运行记录。
- 本文不修改 SRS、TDD 或 CC 的规范性内容，也不作 CC Closure / Merge / Release 判定。

## 1. 执行元数据

| 字段 | 值 |
|---|---|
| IHR 文档 | `IHR-CC-01.md` |
| Intent ID | `CC-01` |
| CC 引用 | [04-CC-01.md](04-CC-01.md)，用户评审通过并授权实施；文件未标注独立版本号 |
| 上游基线 | SRS v0.4、TDD、总体技术方案及 Implementation Plan（均按项目记录冻结） |
| 模块 | `wd_agent`，Odoo 18 CE |
| 工作类型 | 新增临时结果集基础存储与生命周期组件 |
| 实施负责人 | Codex |
| 开始时间 | 2026-12-07（仅保留日期，未记录准确时刻） |
| 最后更新 | 2026-12-07 |
| 当前实施状态 | Implementation Complete（仅表示 CC-01 编码阶段结束） |
| Git 基线 | HEAD `74384b9` + 未提交工作树；代码/测试清单 SHA-256：`d3ceb544f466719c0006e78424ecb8399ec6a309e650bc5a2b2f2424ddc37783` |
| 模块版本 | `18.0.1.0.5` |

未创建 Git commit。`BeeSmart Agent/` 在仓库根目录整体为未跟踪目录；单独提交本轮文件会形成不完整项目快照。

## 2. Coding Contract 基线

本节只引用 CC，不重述或改写要求。

| 项 | 引用 |
|---|---|
| 范围与边界 | CC-01 §2–3 |
| 必须实现 | Header/Typed Row、无数据库外键、直接 owner 隔离、用户只读、Null/0 区分、统一 30 天资源清理 |
| 保留行为 | CC-01 §2「直接模型 View 兼容性」及 §4 `CC01-REG-01` |
| 自动测试约定 | CC-01 §4 `CC01-MOD-01`、`CC01-DB-01`、`CC01-MOD-02`、`CC01-DATA-01`、`CC01-SEC-01`、`CC01-LC-01`、`CC01-REG-01` |
| 上游技术约束 | TDD §2、§2.2.1、§2.3、§4.3、§5 |
| 停止条件 | CC-01 §6；本次未触发需回退上游设计的条件 |

CC-01 使用 `CC01-*` 测试合同编号，没有单独的 `CC-CHANGE-*`、`CC-PRESERVE-*` 或 `CC-DEC-*` 编号；本记录按冻结 CC 的实际编号追溯，不另造编号。

## 3. 当前实施状态摘要

| 项 | 状态 |
|---|---|
| CC-01 实施范围 | 完成 |
| Preservation Impact | Potential Impact；View Generator 资源登记触及既有直接模型 View 创建路径，`CC01-REG-01` 自动化回归通过；未做浏览器验证 |
| Deviation | None |
| Stop Condition 触发 | No |
| Open Issues | 0（CC-01 范围内） |
| Revert 发生 | No |
| 当前状态 | Implementation Complete |

## 4. 实施历史条目

### IHR-001 — 建立 Header / Typed Row 基础模型

| 字段 | 记录 |
|---|---|
| 时间 | 2026-12-07，CC-01 实施阶段 |
| 阶段 | Implementation |
| Action | 新增 `wd.agent.result.set`、`wd.agent.result.row`；Header 保存运行、Schema、公司、有效期和资源清单；Row 使用直接 Integer `result_set_id`、`owner_id` 及 32×6 静态类型槽位；加入只用于 Row 的 Null-preserving Integer/Float 字段适配器。 |
| Reason | 落实 CC-01 的临时结果集基础存储和 TDD Null/0 存储要求。32 个槽位通过模型类定义时的固定循环声明，Registry 接收静态字段，不在运行时动态创建模型或字段。 |
| Files / Components | `models/result_set.py`、`models/__init__.py`、`__manifest__.py` |
| Contract Reference | CC-01 §2、`CC01-MOD-01`、`CC01-MOD-02` |
| Upstream Reference | TDD §2.1–2.2.1、§4.3 |
| Result | Completed |
| Deviation | None |
| Follow-up | 无 |

### IHR-002 — 实施权限隔离、资源登记及清理

| 字段 | 记录 |
|---|---|
| 时间 | 2026-12-07，CC-01 实施阶段 |
| 阶段 | Implementation |
| Action | Header/Row 关闭 `_log_access`；新增只读 ACL 和直接 `owner_id` Record Rule；内部写方法使用局部 `sudo()`；View Generator 将 Action/View 登记至 Header；每日 Scheduled Action 按登记顺序清理资源、Rows、Header；Runtime 将当前 Run ID 传给资源登记。 |
| Reason | 落实 CC-01 的用户隔离、统一 TTL 和可复用资源清理。 |
| Files / Components | `security/ir.model.access.csv`、`security/wd_agent_rules.xml`、`data/view_generator_cron.xml`、`models/view_generator.py`、`models/agent_runtime.py` |
| Contract Reference | CC-01 §2、`CC01-SEC-01`、`CC01-LC-01`、`CC01-REG-01` |
| Upstream Reference | TDD §2.3、§5 |
| Result | Completed |
| Deviation | None |
| Follow-up | 无 |

### IHR-003 — 修正 Json 空集合持久化

| 字段 | 记录 |
|---|---|
| 时间 | 2026-12-07，ATR-RUN-002 失败后 |
| 阶段 | Fix |
| Action | 将 Header 的空 Schema 与资源登记空集合存为非空 Json 对象，避免 Odoo Json 转换器把空列表写成 SQL `NULL`。 |
| Reason | 初次 ORM 测试复现必填 Json 列写入 SQL `NULL`；Null-preserving 数值适配器已在 IHR-001 实施。 |
| Files / Components | `models/result_set.py` |
| Contract Reference | CC-01 §2、`CC01-DATA-01` |
| Upstream Reference | TDD §4.3 |
| Result | Completed |
| Deviation | None |
| Follow-up | ATR-RUN-006 重测通过；详细运行证据见 ATR |

### IHR-004 — 调整权限测试用户夹具

| 字段 | 记录 |
|---|---|
| 时间 | 2026-12-07，ATR-RUN-002 失败后 |
| 阶段 | Fix |
| Action | 权限测试改用数据库内两个现有内部用户作为隔离对照；不再在该数据库创建测试用户。 |
| Reason | 新用户夹具触发该数据库 `res_partner.autopost_bills` NOT NULL 不一致；无需创建用户即可验证 ACL 与 Record Rule。 |
| Files / Components | `tests/test_result_set_storage.py` |
| Contract Reference | CC-01 §2、`CC01-SEC-01`、`CC01-LC-01` |
| Upstream Reference | TDD §2.3 |
| Result | Completed |
| Deviation | None |
| Follow-up | ATR-RUN-006 通过；数据库业务模型未修改 |

### IHR-005 — 增加资源归属诊断断言

| 字段 | 记录 |
|---|---|
| 时间 | 2026-12-07，ATR-RUN-003 失败后、ATR-RUN-004 前 |
| 阶段 | Fix |
| Action | 在清理组件测试中断言已登记 Action/View 的 owner group、资源名称及归属匹配。 |
| Reason | 使 `cleanup` 返回 0 个 Header 的失败可定位到资源归属判断，而不是只看到汇总断言失败。 |
| Files / Components | `tests/test_result_set_storage.py` |
| Contract Reference | `CC01-LC-01` |
| Upstream Reference | TDD §2.3、§5 |
| Result | Completed |
| Deviation | None |
| Follow-up | 诊断确认 Odoo 测试 Root 不适合作为私有 group 拥有者；见 IHR-006 |

### IHR-006 — 使用普通管理员作为清理测试资源拥有者

| 字段 | 记录 |
|---|---|
| 时间 | 2026-12-07，ATR-RUN-004 失败后 |
| 阶段 | Fix |
| Action | 清理和直接 View 回归测试用 `base.user_admin` 创建生成资源；Root 仍用于调用后台清理方法。 |
| Reason | Root 环境不能代表普通 Odoo 用户加入私有访问组；测试夹具需使用真实可加入该组的普通用户。 |
| Files / Components | `tests/test_result_set_storage.py` |
| Contract Reference | `CC01-LC-01`、`CC01-REG-01` |
| Upstream Reference | TDD §2.3 |
| Result | Completed |
| Deviation | None |
| Follow-up | ATR-RUN-006 完整模块测试通过 |

## 5. 实际变更清单

| 文件 | 动作 | 实际变更 | CC 来源 | IHR |
|---|---|---|---|---|
| `wd_agent/models/result_set.py` | Added | Header/Row、空值适配器、内部写入、资源登记及清理 | CC-01 §2 | IHR-001–003 |
| `wd_agent/models/__init__.py` | Modified | 注册结果集模型 | CC-01 §2 | IHR-001 |
| `wd_agent/__manifest__.py` | Modified | 版本升至 `18.0.1.0.5` | CC-01 实施 | IHR-001 |
| `wd_agent/security/ir.model.access.csv` | Modified | Header/Row 用户只读 ACL | `CC01-SEC-01` | IHR-002 |
| `wd_agent/security/wd_agent_rules.xml` | Modified | Header/Row 直接 owner 规则 | `CC01-SEC-01` | IHR-002 |
| `wd_agent/data/view_generator_cron.xml` | Modified | 每日任务调用 Header 统一清理 | `CC01-LC-01` | IHR-002 |
| `wd_agent/models/view_generator.py` | Modified | 创建 Action/View 时统一登记资源 | `CC01-REG-01`、`CC01-LC-01` | IHR-002 |
| `wd_agent/models/agent_runtime.py` | Modified | 将运行时 Run ID 内部传入 View Generator | CC-01 生命周期登记 | IHR-002 |
| `wd_agent/tests/test_result_set_storage.py` | Added / Modified | 存储、权限、外键、Null/0、TTL 与兼容回归测试及测试夹具修正 | CC-01 §4 | IHR-004–006 |
| `wd_agent/tests/__init__.py` | Modified | 注册新自动化测试 | CC-01 §4 | IHR-004 |
| `docs/design/temporary-dataset-view-generator/04-CC-01.md` | Modified | 写入执行结果并引用 IHR/ATR/FR | CC-01 证据 | 本记录 |

## 6. 偏离与停止条件记录

- Deviation：None。实际改动在用户授权 CC-01 和冻结 TDD 范围内。
- Stop Conditions：None。
- 上游 SRS、TDD、总体方案及 Implementation Plan 未修改。
- 测试失败后的实现/夹具修复均在 CC-01 明确允许的可复现工程缺陷范围内；细节与重测结果见 ATR。

## 7. 遗留问题与后续

Open Issues: None（CC-01 范围内）。

Odoo 启动日志包含 `column.filter.field.info has no table` 环境记录，来源是 `column_reorder` 的 `_auto=False` 服务模型；不属于本次改动，未影响最终 `wd_agent` 测试结果。本轮未跨模块修改。

## 8. 移交摘要（Handoff to ATR / HVR / FR）

```text
Implemented：CC-01 临时结果集存储、权限隔离、统一资源登记、30 天清理及 Null/0 存储区分
Actual Files：见 §5
Open Issues：None（CC-01 范围）
Deviation：None
Stop Conditions Triggered：None
ATR：见 ATR-CC-01.md；包含全部执行尝试与最终有效运行
HVR：本 CC 明确不要求；未执行浏览器验证或 PVT
```

## 附录 A — 基线变更历史

无 SRS / TDD / CC 基线变更。

## 附录 B — 版本历史

| 版本 | 日期 | 变更说明 | 状态 |
|---|---|---|---|
| v0.1 | 2026-12-07 | 建立 CC-01 实施历史初版 | Superseded |
| v0.2 | 2026-12-07 | 补齐元数据及保留行为影响状态，校准历史交叉引用 | Current |

## 附录 C — 维护规则

- §4 为仅追加历史；不得删除首次失败、修复或停止记录。
- §1、§3、§5、§7、§8 为当前快照，可更新但不得掩盖历史事实。
- 测试命令和 PASS/FAIL 详情只写入 ATR。
