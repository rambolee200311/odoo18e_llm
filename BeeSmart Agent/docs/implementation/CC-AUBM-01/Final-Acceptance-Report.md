# Final Acceptance Report — CC-AUBM-01 Durable Usage Ledger

| 项目 | 值 |
|---|---|
| CC | CC-AUBM-01 — Durable Usage Ledger v0.1 |
| 状态 | **CLOSED** |
| 关闭日期 | 2026-12-14 |
| 关闭依据 | 用户批准关闭，并接受 ATR-RUN-006 定向自动化及 ORM/Runtime 集成结果 |
| 实现记录 | [IHR.md](IHR.md) |
| 自动化证据 | [ATR.md](ATR.md) |

## 验收结论

| 验收维度 | 状态 | 结论 |
|---|---|---|
| Security | PASS（CC-AUBM-01 范围） | 普通用户只读本人 Usage 行的 ACL/Record Rule 有定向测试证据。管理员跨用户查询组策略未在本 CC 中决定或声明通过，留到 CC-AUBM-03 前按 PD-AUBM-10 处理。 |
| Technical Delivery | PASS | ATR-RUN-006 的 11 项定向自动化及集成用例通过，wrapper exit code 0。验证覆盖 Run/Response 持久化、状态/Usage 分离、事务回滚、Thread 删除保留、工具/耗时聚合、写入失败隔离及用户数据范围。 |
| Usage Accuracy | PASS（合成 Provider 数据） | Known zero、unknown、partial、token 分项、Function/Hosted CI 聚合和待核实状态均按已知证据保存；没有真实 Provider 或 Hosted CI 调用。 |
| Business Acceptance | DEFERRED | 本 CC 不安排独立 HVR。完整业务链路统一在 CC-AUBM-03 验收。 |

## 产品决策与历史

- PD-AUBM-09 已批准：**不回填历史 Usage**。统计从新 Usage Ledger 启用开始；旧 `usage_json` 不转换成逐 Response Usage，也不伪造未知值为零。
- 保留 ATR-RUN-001 的两项历史失败、ATR-RUN-003 未确认运行，以及其他限制和未验证事项，不追加测试、不改写结果。
- 不进行额外 HVR、真实模型调用或完整 `wd_agent` 模块回归。

## 范围与归档

实现、IHR、ATR、六次目标运行日志及 R006 结果记录归档在 `BeeSmart Agent/docs/implementation/CC-AUBM-01/`。CC 的当前状态已更新为 Closed，原 Frozen v0.1 范围保持不变。提交时仅包含 CC-AUBM-01 代码、设计状态、验收报告和证据；工作树中与 CC-04 有关的修改不属于本次归档。
