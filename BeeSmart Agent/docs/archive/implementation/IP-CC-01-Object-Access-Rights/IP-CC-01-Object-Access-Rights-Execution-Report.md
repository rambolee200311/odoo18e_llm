# IP-CC-01 — Object Access Rights 执行报告

## 结论

按冻结的 IP-CC-01 v1.0 完成 Object Access Rights 基础、L1 自动化测试及 L2 Odoo 集成/UI 验证。最终 `wd_agent` 版本为 `18.0.1.0.29`；L1 PASS、L2 PASS；用户验收通过，IP-CC-01 已正式关闭。

## 实现内容

- 新增 `wd.agent.access` 全局 Model CRUD 授权记录：每个 `ir.model` 唯一一行；四个操作默认拒绝；活动状态控制授权是否有效。
- 增加私有 `_check_model_operation`：Agent grant 与当前 Odoo 用户原生 ACL/Record Rules 取交集；管理员不能绕过 Agent 拒绝；检查方法未接入 Runtime 完整访问路径。
- 仅管理员获得配置模型 ACL；普通用户配置读取/维护受拒绝。
- 提供 Odoo 原生 List/Form，并实现菜单 **Configuration → Agent Security → Object Access Rights**。未来 Business API Access Rights 同级位置保留；本 CC 未创建 API 菜单或授权功能。
- 未改业务模型权限、用户组、Mapping、Skill、Prompt、工具契约或 Runtime；未开放通用业务写入。

## 技术实现文件

- 新增模型：[agent_access.py](../../../../wd_agent/models/agent_access.py)
- 新增管理视图及菜单：[object_access_views.xml](../../../../wd_agent/views/object_access_views.xml)
- 更新 ACL：[ir.model.access.csv](../../../../wd_agent/security/ir.model.access.csv)
- 新增测试：[test_agent_access.py](../../../../wd_agent/tests/test_agent_access.py)
- 模块清单/导入：[__manifest__.py](../../../../wd_agent/__manifest__.py)、[models/__init__.py](../../../../wd_agent/models/__init__.py)、[tests/__init__.py](../../../../wd_agent/tests/__init__.py)

## 测试与工程缺陷

- 最终 L1 使用 Odoo 的 `TestWdAgentObjectAccess` 定向测试，9 个测试方法启动，CRUD × 双授权矩阵共 16 个组合；进程退出码 0。详情和完整日志见 [ATR](IP-CC-01-Object-Access-Rights-ATR.md) 及 [L1 attempt 12](evidence/IP-CC-01-L1-attempt-12.log)。
- L2 使用真实浏览器的系统管理员 UI（版本 18.0.1.0.28 列表排序修复后）完成菜单打开、列表加载、新建保存、停用保存、列表呈现停用记录和 UI 删除；其后仅将 related `name` 必填元数据对齐契约并升级到 18.0.1.0.29，视图 XML 未变化。最终模块版本、临时管理员及授权行清理状态见 [数据库核验](evidence/IP-CC-01-final-db-check.log)。截图见 [列表](evidence/IP-CC-01-admin-list.png)、[表单](evidence/IP-CC-01-admin-form.png)、[清理后列表](evidence/IP-CC-01-admin-list-clean.png)。
- 首次管理员列表真实 RPC 暴露翻译字段 SQL 排序缺陷：Odoo 将 `name` 按 JSONB 翻译列排序，但物理列为 varchar。已改为非存储 related 显示字段并用 `model_id, id` 稳定排序；新增组件回归测试，最终 UI 重测通过。此修复仅限 Object Access 模型/视图。
- 测试夹具期间还修正了 Odoo `ondelete` 约束配置、复用现有未绑定联系人创建测试用户、Portal Record Rule 目标查找及唯一约束异常类型断言。没有修改测试库 schema 或业务权限数据。
- 日志保留了 05–12 次尝试。早期 1–4 次详细记录未单独留存；第 10 次退出码记录因宿主 zsh 变量名冲突而无效；通过结论依据最终 attempt 12（18.0.1.0.29）和真实 UI 证据。

## 环境清理与状态

- 一次性 UI 系统管理员账号、随机凭据文件及临时 Object Access 记录均已删除。只读核验：`TEMP_ADMIN_COUNT=0`、`OBJECT_ACCESS_ROW_COUNT=0`、测试联系人仍存在。
- Docker Odoo 容器已恢复运行，数据库仍为 `odoo18e_llm`，服务映射 `127.0.0.1:8070`，登录页 HTTP 200。
- 为切换管理员账号验证 UI，原 `TV-PRIVATE-SKILL-B` 浏览器会话已注销；未修改或重置该用户密码。浏览器当前在 Odoo 登录页，需要重新认证。

## 不在本次结论中的事项

本次不验证真实 Agent 业务访问路径，不代表 Runtime 已全面执行双授权；该工作留给 IP-CC-03。Business API Access Rights 属于 IP-CC-02，本 CC 未启动。没有调用 LLM、执行完整业务任务或运行 PVT。所有测试只用于开发验收，未进入产品 Runtime。

## 交付状态

- IP-CC-01 v1.0 范围：完成。
- L1：PASS。
- L2：PASS。
- 用户验收/CC 关闭：PASS；用户已正式验收并关闭。
