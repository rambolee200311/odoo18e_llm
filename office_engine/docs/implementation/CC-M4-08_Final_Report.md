# CC-M4-08 Final Report

**状态：** **CC-M4-08 CLOSED — 负责人于 2026-12-03 接受组件验收并批准关闭。**  
**HVR-07：** 本轮真实 Agent 验证 FAIL，原始 UI HVR 完整流程未通过。

## 结论

CC-M4-08 v0.2 的契约已实施：M3 `export_records` 支持 `workbook_source="upload"`，复用 M2 私有原始上传解析与 initial Candidate；M2/M3 `edit`、`export_records` 与工作簿来源描述已对齐；Nullable 参数不改变显式 action 路由。M2/M3 manifest patch versions 更新，TDD 与 Implementation Plan 已同步。

定向自动化回归成功运行 20 次（存在重叠），18 个不同测试方法通过。一次中间测试错误为新测试断言作用域放置错误，修正后通过。

一次真实 GPT-6 Luna 组件集成完成 Collector → dataset.json 文件 handoff → Hosted CI → XLSX → M2 initial Candidate。独立 Oracle 验证输出中的三条联系人记录和模板结构正确，Candidate 输入/输出 SHA 与 Odoo 附件一致。实际 Provider 回执仍为 `MISMATCH`，Candidate `PARTIALLY_VERIFIED`；因此仅确认集成链路可运行，不宣称应用验证回执正确，也不宣称业务 HVR 通过。

## HVR-07

按原始任务和 CMR 模板执行 Thread 5744。Retriever 自主发现订单和产品行，但 Collector 读取 `world.depot.outbound.order.pack.product` 时遭当前验收用户 ACL 拒绝。uid 2 的非 sudo ORM 只读核验确认该模型 `read_acl=False`，Provider 收到 AccessError 后报告失败。没有生成 Candidate 或输出文件，Hosted CI、独立文件 Oracle、A4 输出版式、Accept/Finalize 与下载未触达。

当前 Browser 插件连接正常，但标签页列表为空；本地 Odoo 打开请求 queued 后列表仍空。UI 阶段没有执行，且不改变上述业务失败原因。没有绕过权限或更改 ACL。

## 遗留与评审事项

1. `world.depot.outbound.order.pack.product` 是否应授权给 HVR 验收用户，待负责人决定；本轮未修改权限。
2. 上传模板工作表名与 Agent `tables[].name` 不匹配时，当前投影回执会报告缺失工作表，尽管独立 Oracle 见实际表和数据正确。此问题没有扩大为本 CC 的验证器改造。
3. HVR-07 的文件生成、独立 Oracle、版式、用户确认和下载均未完成，保持 FAIL/NOT REACHED，不得改写为 PASS。
4. Hosted CI 上传数据的本地审计包装器未保存原始 file-like 数据流副本；实际 Handoff receipt 保存 JSON 大小/SHA，Files 响应、Responses `file_id`、CI 执行代码及输出候选均保存。该取证边界已在 IHR 记录。

## 报告索引

- IHR：`office_engine/docs/implementation/IHR-CC-M4-08.md`
- ATR：`office_engine/docs/implementation/ATR-CC-M4-08.md`
- HVR-07 复验：`office_engine/docs/implementation/evidence/CC-M4-08/HVR07_CMR_Rerun_Report.md`
- 组件审计与文件：`office_engine/docs/implementation/evidence/CC-M4-08/`

## 负责人关闭记录

2026-12-03，负责人接受 CC-M4-08 组件验收结果并批准关闭。M408-001～007 的提交状态和本报告所述自动化、真实 Provider/Hosted CI 证据按实际结果保留。关闭仅覆盖 CC-M4-08 组件范围。

HVR-07 继续归属 CC-M4-05，当前真实 Agent 尝试在 Collector 读取 `world.depot.outbound.order.pack.product` 时被 ACL 拒绝，Candidate 未生成；因此 CMR Oracle、A4 版式、Accept/Finalize 和下载仍未完成。关闭 CC-M4-08 不覆盖或改写 HVR-07 的 FAIL。ACL 核查及待负责人批准的最小修正建议见 HVR-07 复验记录；批准前不修改权限，也不重跑 Provider。

## HVR-07 追加状态 — 2026-12-03

上述负责人关闭记录保持为当时的历史状态。负责人随后批准 pack.product 只读 ACL，修正已升级并验证；CC-M4-08 仍 CLOSED。HVR-07 使用真实 Agent/Provider 继续执行并生成 Candidate v1904，独立数据核对及 CMR 主表 A4 单页检查完成，但 Candidate 仍为 `partially_verified`，UN 3480 主表呈现及第 13 栏 references 位置待用户审阅。用户确认、Accept/Finalize、真实 UI 下载未取得，故 HVR-07 当前为 **PARTIAL / 未通过**，不改变 CC-M4-08 的关闭状态。详情见 [`evidence/CC-M4-08/HVR07_CMR_Rerun_Report_20261203_Addendum.md`](evidence/CC-M4-08/HVR07_CMR_Rerun_Report_20261203_Addendum.md)。

