# CC-01 Implementation Evidence

**基线：** [CC-01 v0.2 — Unified Authorization Resolution & Resource Ownership](../../design/dynamic-view-security/CC-01-Unified-Authorization-Resolution-and-Resource-Ownership-v0.2.md)
**环境：** 本地 Docker Odoo，数据库 `odoo18e_llm`；HTTP 服务恢复于 `127.0.0.1:8070`。
**状态：** CC-01 CLOSED；实现和验收证据冻结。
**范围：** L1 自动化、L2 组件集成；不含 CC-02、完整浏览器 HVR、真实 LLM 或生产验证。

## 交付文件

- [IHR — Implementation History Report](IHR-CC-01.md)
- [ATR — Acceptance Test Report](ATR-CC-01.md)
- [SRS Addendum](SRS-Addendum-CC-01-v0.2.md)
- [TDD Addendum](TDD-Addendum-CC-01-v0.2.md)
- [CC-01 Final Acceptance Report](Final-Acceptance-Report-CC-01.md)

## 测试日志

`evidence/cc01-l1-l2-run-01.log` 至 `run-09.log` 保留了全部尝试，包括无测试执行的标签语法校验、发现问题的运行、修复后回归和最终运行。最终证据为 `run-09.log`：43 条 `Starting Test` 记录，测试命令退出码 0；未出现测试 `FAIL` 或 `ERROR: Test` 记录。历史失败未覆盖。

日志还包含本地环境启动期的 `column.filter.field.info has no table` 注册器错误和现有模块的 DeprecationWarning；它们没有导致最终定向测试命令失败。Object Access 唯一约束用例故意触发的重复键 SQL 错误是断言对象，不是未捕获测试失败。
