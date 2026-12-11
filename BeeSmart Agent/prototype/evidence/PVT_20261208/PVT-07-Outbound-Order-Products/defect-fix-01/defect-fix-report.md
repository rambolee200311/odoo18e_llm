# PVT-07 View Generator 缺陷修复报告

**日期：** 2026-12-08  
**范围：** 修复第一轮 PVT-07 暴露的 `create_view` 技术错误分类缺陷；不执行 PVT-07 第二轮。

## 结果

View Generator 现在能把直接模型 List View 的字段、关联路径、排序及访问错误分开报告。关联字段路径不支持时会返回结构化错误 `unsupported_relation_path`，列出触发错误的字段，并说明可使用已有的 `search_records(result_mode="local")` 通过 `columns.source` 投影可读的 Many2one 标量路径，再用 `create_view(result_ref)` 展示。该提示同时明确 One2many/Many2many 扇出不是当前本地投影支持的关联方式。

真实 `AccessError` 仍原样交给 Runtime，并映射为 `access_denied`。实现没有自动改写参数、重试查询或替 Agent 选择另一条工具路径。

## 错误分类

| 情况 | 结构化错误类型 | 处理 |
| --- | --- | --- |
| 请求的直接字段不存在或对当前用户不可用 | `field_unavailable` | 返回字段名；不把它误报为 ACL 拒绝 |
| 直接模型 List View 请求点分隔的关联字段路径 | `unsupported_relation_path` | 返回字段及已有本地投影能力说明 |
| 排序语法、字段或 Odoo 排序表达式无效 | `invalid_order` | 返回排序输入及技术诊断类型 |
| 当前用户真实访问被拒绝 | `access_denied` | 保留原有权限检查和 Runtime 错误映射 |
| 查询 Domain 无效 | `invalid_domain` | 单独分类，避免混入排序错误 |

## 实施改动

- 将 `SafeToolExecutionError` 放到 View Generator 与 Runtime 共用的工具辅助模块，使 `create_view` 能返回带 `type/message/details` 的技术错误。
- 在创建 View/Action 前验证直接字段、关联路径、排序和 Domain；搜索仍以当前用户执行，真实 `AccessError` 不被包装成技术参数错误。
- 新增 5 个自动化回归用例，覆盖关联路径及本地投影说明、直接字段不可用、排序错误、Domain 错误和真实 ACL 拒绝。
- 将 `wd_agent` 模块版本从 `18.0.1.0.6` 提升到 `18.0.1.0.7`，并通过已登录 Odoo Apps 界面升级。

没有修改 Prompt、Mapping、Skill、Tool Schema 或其他基础能力。

## 验证证据

- 数据库：现有 `odoo18e_llm`；没有创建数据库。
- Odoo Apps 升级：`wd_agent` 的 `button_immediate_upgrade` 请求返回 HTTP 200，日志记录模块加载完成。
- 自动化测试：执行 `/wd_agent` 测试；日志汇总为 23 个测试、0 failed、0 error。新增的 5 个 `TestWdAgentViewGeneratorErrors` 用例均被测试运行器启动。
- Python 编译：`agent_runtime.py`、`view_generator.py`、`view_generator_utils.py` 和新测试文件通过 `py_compile`。
- Odoo 服务：测试后已恢复 8091 服务，连接原数据库。
- 升级和测试日志：`/private/tmp/beesmart-pvt07-defect-fix.log`、`/private/tmp/beesmart-pvt07-defect-fix-tests.log`。

升级和测试日志中均出现既有注册表错误 `Model column.filter.field.info has no table.`，其来源不在本次改动文件内。本轮没有扩展范围处理它。除此之外，本轮未发现 `wd_agent` 测试失败或错误。

## 验证状态

本轮只完成缺陷修复和自动化回归测试。PVT-07 第一轮维持 **FAIL** 判定并关闭；没有重新提交任务、打开或核对新的业务视图，也没有执行第二轮。待评审后再按授权决定是否继续。
