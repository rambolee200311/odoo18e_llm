# CC-02 Final Acceptance Report — Workspace Dataset 与动态 List View

## 状态

**CC-02 CLOSED（2026-12-17，按用户明确指示）。** 实施、L1/L2 与批准范围内的技术验收记录已完成；12-16 的重跑失败、首轮部分结果、12-17 后续 Run 与本地规则清理后的 TV01 分别记录，未覆盖历史结果。未完成的业务口径继续标记 DEFERRED，转入 BeeSmart Agent v1.0 产品发布验收，不因关闭 CC 而改写为通过。

| 维度 | 状态 | 证据与限制 |
|---|---|---|
| Security | PASS（CC-02 已验收范围） | L1/L2 owner/run/TTL、只读 UI/RPC、Action Load 与历史迁移测试通过。普通用户跨 owner Header/Row 及 Action 读取被拒，原生 Action 686 仍正常。新增规则语义测试证明目标模型无适用 Read Record Rules 时，有 Odoo ACL Read + Agent Read 的普通用户仍能直接查记录并投影 Many2one；显式目标 Read Rule 拒绝仍保留拒绝及完整上下文。A 的旧 Action 1490 直接访问页曾为空白、无明确拒绝文案，作为历史 UX 限制保留。 |
| Technical Delivery | PASS（CC-02 必做 TV01–TV03 的技术链路） | Dataset-only、完整物化、只读、显式 View 绑定、默认视图隔离及历史迁移 L1/L2 通过。12-17 TV01 Action 1492 / 248 行，`picking_Out.name` 关联投影成功；TV02 Action 1493 / 968 行，产品/仓库/库位/批次关联投影成功；TV03 修订分类范围交付 1,317 行来源、218 行结果及 Action 1217。12-16 TV01/TV02 失败完整保留。 |
| Knowledge Acceptance | NOT ASSESSED | 本 CC 不包含知识生产验收。 |
| Business Acceptance | DEFERRED | 用户批准关闭 CC-02；关闭不代表业务验收通过。TV01 的订单 `o_date`/Picking 关联语义、TV02 `quantity > 0` 范围、TV03 业务数值与首次失败继续保留，转入 v1.0 产品发布验收。 |
| CC-02 | CLOSED（用户批准，2026-12-17） | Security 与 Technical Delivery 在批准范围内通过；Business Acceptance 明确 DEFERRED。TV04 为非阻断探索项，未执行。历史失败和未验证事项保留，不追加测试。 |

## 验收证据

- 冻结契约：[CC-02 v0.2](../../design/dynamic-view-security/CC-02-Workspace-Dataset-and-Dynamic-List-View-v0.2.md)
- 实施报告：[IHR](IHR-CC-02.md)
- 自动化与集成测试：[ATR](ATR-CC-02.md)
- HVR 总报告：[HVR](HVR-CC-02.md)
- 独立任务：[TV01 首轮](TV01-HVR-Execution-Report.md)、[TV01 12-16 重跑](TV01-Rerun-20261216-Execution-Report.md)、[TV01 12-17 重跑](TV01-Rerun-20261217-Execution-Report.md)、[TV02 首轮](TV02-HVR-Execution-Report.md)、[TV02 12-16 重跑](TV02-Rerun-20261216-Execution-Report.md)、[TV02 12-17 重跑](TV02-Rerun-20261217-Execution-Report.md)、[TV03 本地首轮](TV03-HVR-Execution-Report.md)、[TV03A 项目筛选失败](TV03A-AWS-Project-Association-Execution-Report.md)、[TV03B 用户修订分类筛选](TV03B-AWS-Category-Revision-Execution-Report.md)
- 脱敏 Runtime 与 Function 失败调用链：evidence/cc02-hvr-runtime-events.jsonl、evidence/cc02-aws-hvr-runtime-events.jsonl、evidence/cc02-hvr-function-failures.jsonl
- 浏览器记录与历史截图：evidence/hvr-agent-dataset-ui.md、evidence/native-outbound-menu-ui.md、evidence/cc02-tv01-rerun-20261216-thread.png、evidence/cc02-tv01-rerun-20261216-action-1491.png、evidence/cc02-tv02-rerun-20261216-error.png；12-17 新 UI 记录见 [TV01/TV02 浏览器证据](evidence/cc02-tv01-tv02-rerun-20261217-ui.md)
- 关联投影上下文和无 Read Record Rules 自动化：[测试日志](evidence/cc02-projection-access-context-l1.log)、[补充 ATR](ATR-CC-02.md)
- 本地三模型全部 Record Rules 清理后的 TV01、普通用户 ORM 权限核验及逐 Response Usage：[独立 TV01 报告](TV01-Post-Record-Rule-Cleanup-20261217-Execution-Report.md)、[删除前快照](evidence/local-stock-record-rules-before-bulk-delete-20261217.json)、[浏览器证据补记](evidence/cc02-tv01-tv02-rerun-20261217-ui.md)
- 历史 run-03 11 项分类及 1 项无关静态迁移失败继续保留于 ATR；原始日志未覆盖。

本报告记录组件实现完成与真实任务结果，不把模型最终回答状态改写为业务通过。

## 2026-12-17 本地权限配置更新后的补充验收记录

三个指定库存模型当前 Record Rule 数均为 0；其他模型规则、ACL、Agent Object Access 与用户组按精确删除范围保留。用户 A UID 1344 的原生 ORM 读取和 Many2one 投影成功；TV01 Action 1495 完整交付 248 行五列列表。当前证据仍显示 `picking_Out` 直接关联 outgoing/done Picking 仅 3 条，故本次技术结果不证明 248 条订单均已出库。删除前规则内容由预删除捕获快照恢复写入归档文件，但文件本身在批量删除后才落盘；此操作偏差如实记录。

Security 与 Technical Delivery 在本次限定执行范围内得到补充证据；Business Acceptance 为 DEFERRED。用户 A 的组包含 `Access Rights`，本次读取结果不作为最小权限普通业务账号的隔离验收。全部调用与配置边界见 [TV01 后清理独立报告](TV01-Post-Record-Rule-Cleanup-20261217-Execution-Report.md)。

## CC-02 关闭记录

2026-12-17，用户明确指示关闭 CC-02。最终分类如下：

- **Security：PASS（批准的 CC-02 范围）**。既有 CC-01/CC-02 安全机制、Dataset owner/TTL、只读保护、历史迁移及无适用 Read Record Rules 的原生 ORM 路径证据保留。最近的权限配置调整仅限本地测试数据库；它不是生产权限变更，也不是最小权限隔离测试。
- **Technical Delivery：PASS（批准的 CC-02 范围）**。Dataset-only 架构、完整物化、视图绑定与隔离、迁移、L1/L2，以及 TV01/TV02 技术链路已有证据。12-17 删除规则后的 TV01 另有独立记录。
- **Knowledge Acceptance：N/A**。不属于 CC-02 验收范围。
- **Business Acceptance：DEFERRED**。TV01 出库日期/关联 Picking 的业务语义、TV02 数量过滤口径、TV03 业务数值未由用户在本 CC 内确认；本地 TV03 首轮和项目关联范围失败仍为失败；TV04 未执行（契约定义为非阻断探索项）。

下列内容转入 BeeSmart Agent v1.0 产品发布验收：TV01/TV02 业务口径、TV03 未完成场景及业务数值、TV04 探索项是否执行、历史全量测试失败分类。CC-01 run-03 的 11 项核对及 1 项无关静态迁移失败、12-16 RemoteProtocolError、早期关联字段拒绝、权限前置不足与所有成本状态仍保留原始结果。无需为关闭本 CC 再重跑任务或测试。
