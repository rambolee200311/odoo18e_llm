# IP-CC-01 — Object Access Rights 自动化与集成测试记录（ATR）

| 属性 | 内容 |
|---|---|
| 日期 | 2026-12-11 |
| Odoo | Odoo 18 CE，Python 3.11，Docker Ubuntu 24.04 |
| 数据库 | 现有本地测试库 `odoo18e_llm` |
| 最终模块版本 | `wd_agent` 18.0.1.0.29 |
| 结果 | L1 PASS，L2 PASS；用户验收通过，CC 正式关闭 |

## L1 — 组件自动化测试

执行命令（容器单次运行，常驻 Odoo 已停止，执行后恢复）：

```sh
docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' run --rm --no-deps odoo \
  -d odoo18e_llm -u wd_agent \
  --test-enable --test-tags /wd_agent:TestWdAgentObjectAccess \
  --stop-after-init --http-port=8092
```

最终证据：[IP-CC-01-L1-attempt-12.log](evidence/IP-CC-01-L1-attempt-12.log)。容器进程退出码 `0`；目标测试类的 9 个测试方法均启动。测试代码中 CRUD 四种操作各自覆盖完整四格矩阵，共 16 个 Agent grant × Odoo 原生 ACL 组合。

| 覆盖内容 | 测试结果 |
|---|---|
| Agent 允许 + Odoo ACL 允许；Agent 允许 + Odoo ACL 拒绝；Agent 拒绝 + Odoo ACL 允许；双方拒绝 | 四种 CRUD 操作各自覆盖 4 种组合。仅双重允许通过；任意一方拒绝即拒绝 |
| 管理员在 Agent grant 关闭时仍被拒绝 | 通过 |
| 当前用户 ACL/Record Rule 继续约束 Agent 允许的模型访问 | 通过；包含 Portal 用户可读自身联系人、不可读被规则隐藏记录的情况 |
| 授权行缺失、默认关闭、停用后拒绝 | 通过 |
| 对同一 Model 重复创建授权行，包括既有行停用 | 数据库唯一约束拒绝，测试捕获 `IntegrityError` |
| 授权模型的普通用户 ACL、管理员 ACL、检查方法 RPC 私有性 | 通过 |
| 保护配置模型保持拒绝 | 通过 |
| 标准菜单父子关系、系统管理员组限制、API 同级菜单预留位置 | 通过 |
| 翻译模型名不持久化且列表稳定排序 | 回归测试通过；`search_read` 使用 `model_id, id` 顺序读取成功 |

日志中会出现测试主动触发并捕获的重复键 `IntegrityError`。这是预期的唯一约束负向测试，不是测试运行失败。日志还存在原有 `Model column.filter.field.info has no table.` 诊断项以及其他模块的 `@api.model` 弃用告警；测试命令退出码为 0，未修改这些无关模块。

最终模块版本只读 ORM 核验：`state=installed`，`installed_version=18.0.1.0.29`，`latest_version=18.0.1.0.29`。最终测试后临时管理员用户数为 0，Object Access 权限行数为 0；测试联系人仍存在。

## L2 — Odoo 组件集成与真实 UI

真实 UI 的菜单、List/Form、新建、停用及删除操作在 18.0.1.0.28 列表排序缺陷修复后完成。随后只将 related `name` 元数据恢复为契约要求的必填并升级至 18.0.1.0.29；视图 XML 和排序未再变化。最终版本 18.0.1.0.29 的模块升级与 L1 定向测试均通过。


| 集成项 | 执行及结果 |
|---|---|
| 模块升级 | 对现有 `odoo18e_llm` 执行 `-u wd_agent`；模块安装状态及安装/最新版本均为 18.0.1.0.29 |
| 菜单授权 | 普通测试用户 `TV-PRIVATE-SKILL-B` 的真实 UI 导航仅显示其可用菜单，没有 Configuration；临时系统管理员真实 UI 显示 Configuration 菜单 |
| 菜单路径 | 管理员通过 Configuration 展开 Agent Security，并打开 Object Access Rights；浏览器 DOM 快照确认完整层级 |
| 原生 List View | 管理员真实打开列表，显示 Model、Read、Create、Write、Unlink、Active 列；修复前复现列表 RPC 失败，升级修复后列表正常加载 |
| 原生 Form View | 管理员经 New 创建临时 Contact 权限记录，页面显示所需 Model、Active 和四个 CRUD 复选框，保存成功 |
| 停用和唯一行管理 | 通过真实表单取消 Active 并保存；回到列表可见停用记录（Action 使用 `active_test=False`）；之后通过标准 UI 删除测试记录 |
| 最终清理 | 只读核验 Object Access 行数为 0、临时系统管理员账号数为 0；服务状态 Up，`/web/login` 返回 HTTP 200 |

最终只读数据库核验：[IP-CC-01-final-db-check.log](evidence/IP-CC-01-final-db-check.log)。

真实浏览器截图：

- [管理员 Object Access Rights 列表](evidence/IP-CC-01-admin-list.png)
- [管理员 Object Access Rights 表单](evidence/IP-CC-01-admin-form.png)
- [删除临时行后的空列表](evidence/IP-CC-01-admin-list-clean.png)

## 验证范围边界

未调用真实 LLM、未运行完整业务用户任务、未进行 PVT；未将检查方法接入 Runtime 全路径；未实施 Business API 授权或启动 CC-02。本 ATR 的 PASS 只适用于冻结 IP-CC-01 的 L1/L2 组件范围，不表示后续 CC 或整体 SRS 已验收。
