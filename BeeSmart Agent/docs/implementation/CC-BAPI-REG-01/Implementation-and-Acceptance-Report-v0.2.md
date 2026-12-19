# CC-BAPI-REG-01 实施与验收报告 v0.2

**结论：** v0.2 Frozen 已实施；本次受影响的定向测试、provider 卸载/重装验证及双 Worker 启动检查通过。现有 Odoo 开发服务已恢复并可访问。未执行完整安全矩阵、真实 LLM 调用或生产操作。

## 1. 实施内容

- 新增 [Business API Registry 模型](../../../wd_agent/models/business_api_registry_model.py) 和管理员专用只读 List/Form。目录从受信任 Python Registry 同步，展示 API 定义、注册状态、Access 授权状态、授权组和批准版本，并能打开关联 Access 表单。
- Registry 和 Access 通过唯一 `registry_id` Many2one 关联；`api_code`、`registry_id` 由同步器维护。Access 不允许手工创建/删除，外部写入仅允许管理员修改启停和授权组；批准继续走既有管理员审批动作。
- `_register_hook()` 在 Odoo Registry 构建后执行 ORM 同步。同步按 API Code 幂等 upsert，数据库唯一约束和 savepoint 处理并发首次创建；重复执行不覆盖有效授权。契约版本变化只清除旧批准；API 定义移除或 provider 不可用时撤销启用、授权组及批准，并保留历史目录行。重新出现的定义不会恢复撤销授权。
- 沿用现有 `_dispatch_function()` 和 fresh Access 授权检查；没有增加第二套 API 调用拦截。Handler 执行期间的进程内 ContextVar 标记用于拒绝管理对象变更。Agent 通用对象访问将 Registry、Access 列入受保护模型，错误配置 Object Access 也不能开放管理对象。
- Registry、Access 菜单和模型 ACL 限 `base.group_system`。Registry 服务端拒绝外部 create/write/unlink；Access 服务端拒绝手工 create/unlink、非管理员写入、API Code/关联/审批字段直接写入，以及 Agent Handler 执行期间的内部同步/管理操作。

关键实现位置：

- [Registry 模型与生命周期同步](../../../wd_agent/models/business_api_registry_model.py)
- [Access 授权与统一执行路径](../../../wd_agent/models/business_api_access.py)
- [Agent 受保护模型清单](../../../wd_agent/models/agent_access.py)
- [Registry List/Form](../../../wd_agent/views/business_api_registry_views.xml)
- [定向自动化测试](../../../wd_agent_api_test/tests/test_business_api_access.py)
- 冻结契约：[CC-BAPI-REG-01 v0.2 Frozen](../../design/business-api-registry/CC-BAPI-REG-01-Business-API-Registry-Management-v0.2-Frozen.md)

## 2. 生命周期与多 Worker 验证

### `_register_hook()` 覆盖

源码检查及执行结果表明：

- 模块安装、升级和 Odoo Registry 重载会构建 Odoo Registry 并运行模型 `_register_hook()`，对当前可信静态注册进行同步。
- 正常 Odoo 多 Worker 启动中，master 先 preload Registry，之后 fork HTTP Worker；双 Worker 实际启动日志显示同步完成后两个 `WorkerHTTP` 启动，HTTP 返回 200。
- 仅从 Python 静态 API 清单无法看见的已持久化记录会作为 `definition_removed` 或 `provider_uninstalled` tombstone 保留，并撤销对应 Access。provider 卸载后重装验证确认授权不会恢复。
- 同一 Registry 环境及两个独立 ORM cursor 的重复同步测试确认记录不重复且授权状态不被恢复。

实际 provider 生命周期验证使用既有测试模块中的 `partner.lookup_address`：通过 Odoo ORM 暂时启用并审批，调用 Odoo 原生模块卸载，再执行原生安装；检查卸载期间状态为 provider unavailable 且 Access 关闭、授权组清空、审批撤销，重装后 Registry 回到 `registered`，Access 仍关闭、无组、未批准。完成后测试 provider 保持安装，临时授权保持撤销。

**并发边界：** 本环境验证了重复同步、数据库唯一约束/savepoint 的冲突重读路径，以及 Odoo master preload 后 fork 两个 Worker 的启动路径。没有启动两个独立 Odoo master 并发写同一个 Registry；该拓扑不属于当前开发部署配置，不能将现有结果表述为跨 master 并发压测。并发首次创建通过唯一键和 savepoint 收敛；报告不声称验证了独立 master 级锁竞争。

证据：[provider 卸载/重装 ORM 脚本](evidence/provider-lifecycle-check.py)、[卸载/重装日志](evidence/provider-lifecycle-run-r2.log)、[双 Worker 启动日志](evidence/multiworker-startup.log)。

## 3. 安全与回归测试

在既有 Docker Odoo 和 `odoo18e_llm` 开发测试库，使用 Odoo 原生模块升级及 `wd_agent_api_test` 定向测试。执行范围包括 Business API Access/Registry 与私有适配器 HTTP 测试类，覆盖：

- 注册定义、默认拒绝 Access、Registry–Access 关系、状态显示和跳转。
- 同一环境重复同步、独立 cursor 重复同步及唯一关联。
- API 合同版本变化时撤销旧批准；保持启用和授权组，由管理员重新审批后才可执行。
- provider 卸载、定义移除和重装时撤销权限且不恢复旧授权。
- 管理员直接 ORM/RPC 修改 Registry/Access 定义被拒；普通用户管理访问被拒。
- 即使错误赋予 Registry/Access Agent Object Access，Agent 通用 ORM Function 仍不可访问这两个模型。
- 管理员身份的 Business API Handler 尝试通过公开管理方法和内部同步入口修改 Registry/Access 均被拒。
- 原统一 dispatcher 的 fresh API 授权检查、API 授权组和 `agent.use` capability 路径继续工作。

**最终自动化结果：33 个定向测试，0 failed、0 error。** 原始日志：[最终定向测试日志](evidence/odoo18e_llm-targeted-ccsec01-r7.log)。测试结束后原 Odoo 服务恢复，`127.0.0.1:8070/web/login` 返回 HTTP 200。

最后一次 ORM 状态核对：`wd_agent` 已安装；7 条 Registry、7 条 Access，全部建立关联；6 条当前注册，1 条 `definition_removed` tombstone；0 条启用、0 条已批准、0 条未关联。该 tombstone 是早期失败试验中创建的临时测试 API 历史行，已按删除定义保留历史的契约规则撤权，不再可调用；未清除该历史行。

## 4. 构建与静态检查

- Python 编译、XML 解析、`git diff --check` 通过。
- 模块升级加载 Registry 与 Access 新视图和 ACL 成功。
- 全程复用现有 Docker Compose、现有 `odoo18e_llm`，没有创建容器以外的测试环境、数据库或数据卷；没有直接执行 SQL/psql，没有调用真实 LLM，没有访问生产环境。
- 临时双 Worker 验证结束后移除本次启动的临时 Odoo run 容器并恢复原服务；没有使用 `--remove-orphans`，现有其他退出容器未触碰。

## 5. 失败尝试与环境限制

保留所有前期执行日志，不以失败尝试冒充通过：

- 首轮测试参数标签错误，导致 0 个测试被选择；见 `evidence/odoo18e_llm-targeted-ccsec01.log`。
- 第二轮动态临时 API 用例暴露 Registry 快照问题及测试数据序列冲突，未通过；测试改用静态注册 API 和独立 cursor 重复同步后复测通过；见 `evidence/odoo18e_llm-targeted-ccsec01-r2.log`。
- 曾尝试 TransactionCase 内线程并发，因测试事务/线程模型不适配而挂起并中止；见 `evidence/odoo18e_llm-targeted-ccsec01-r4.log`。本次未再重复该测试，也未声称线程并发通过。
- provider 生命周期首次 shell 命令使用了错误入口，在 Odoo 拒绝启动 shell 命令后即停止；随后改用 Odoo 原生 Shell 执行 ORM 生命周期检查并通过，见 `evidence/provider-lifecycle-run.log` 与成功日志 `evidence/provider-lifecycle-run-r2.log`。
- 模块升级日志重复出现既有 `column.filter.field.info` 模型无表诊断；升级、Registry 同步及本次测试仍完成。该不相关模型诊断未在本 CC 中修复。

## 6. 验收结论

CC-BAPI-REG-01 v0.2 Frozen 的实现及本次影响范围内验收通过。统一 Business API dispatcher 授权机制保持原样；注册、显示授权和管理入口已补足，Agent 管理路径被服务端隔离，生命周期撤权和授权不复活通过测试及实际 ORM 安装流程确认。

本结论限于上述代码、现有开发数据库和列明的测试范围；不等同于生产发布批准，也不覆盖独立多 master 并发压测或完整 CC-SEC-01 矩阵。
