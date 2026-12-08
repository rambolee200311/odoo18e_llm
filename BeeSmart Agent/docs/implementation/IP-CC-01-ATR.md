# IP-CC-01 自动化与集成测试记录（ATR）

| 属性 | 内容 |
|---|---|
| 日期 | 2026-12-08 |
| Odoo | Odoo 18 CE，Python 3.11 |
| 数据库 | 现有 `odoo18e_llm` |
| 模块版本 | `wd_agent` 18.0.1.0.12 |
| 最终状态 | 通过；IP-CC-01 已验收关闭 |

## L1 组件自动化

最终执行命令：

```text
venv/bin/python odoo-bin -c odoo.conf -d odoo18e_llm -u wd_agent --test-enable --test-tags /wd_agent --stop-after-init --http-port=8092 --max-cron-threads=0 --logfile=debug_logs/odoo_ip_cc_01_tests_final_v11.log
```

结果：进程退出码 0；39 项 `wd_agent` 测试启动，1 项因数据库没有 `base.user_demo` 按已有测试逻辑跳过，其余测试通过。新增 Knowledge Catalog 测试 11 项已纳入本轮。重复键及第二事务行锁用例会在 Odoo 日志中留下被测试捕获的 PostgreSQL 错误文本（`UniqueViolation`、`LockNotAvailable`）；它们是预期负向断言，不是未捕获异常或测试失败。

| 覆盖项 | 验证结果 |
|---|---|
| Document 元数据、稳定标识、种类和关联约束 | 通过；重复 code 由唯一约束拒绝 |
| Markdown 内容、UTF-8 SHA-256、来源 JSON 规范化 | 通过；中文及换行保持一致 |
| Draft 编辑/删除和编号重新使用 | 通过 |
| 发布、当前指针、历史状态、不可变版本 | 通过；异常注入验证事务回滚 |
| Document 行锁及并发事务互斥 | 通过；独立事务在锁超时内无法取得同一行锁 |
| 版本比较与跨 Document 拒绝 | 通过 |
| 历史恢复、哈希/正文保留及激活审计 | 通过；异常注入验证事务回滚 |
| ACL、Record Rule、字段组及模型方法权限 | 通过；普通用户不可写、不可读 Draft/History/源码来源字段 |
| 固定 6 Mapping + 5 Skill 迁移、哈希、四组关联、幂等及冲突保留 | 通过 |
| `.11` 空元数据回填 | 通过；空 Mapping 元数据从固定静态规则回填，非空值不覆盖 |
| Runtime 静态加载边界 | 通过；Catalog 发布不改变当前 `_prepare_user_input` 结果 |
| 菜单、Action、List/Form 视图注册 | 通过 |

静态检查：变更的 Python 文件通过 `py_compile`；目录 XML 通过 `lxml.etree.parse`。

## L2 Odoo 组件集成

| 集成点 | 实际验证 | 结果 |
|---|---|---|
| 模块升级与数据迁移 | 以已登录管理员在 Odoo Apps 界面升级 `wd_agent`；日志记录 0 导入、11 条原文一致、0 冲突、6 条 Mapping 元数据回填 | 通过 |
| 原生管理界面 | 真实 Odoo UI 打开 Knowledge Catalog，列表显示 11 条；打开 Contact Mapping Form，显示别名、`res.partner` 模型提示及版本记录 | 通过 |
| 版本与迁移数据库状态 | 只读 ORM 核验模块安装版本、Document/Version 数量、发布状态、关联数量、元数据字段类型 | 通过 |
| 权限与事务行为 | `TransactionCase` 使用当前库已有普通内部用户检查 ACL/Record Rule；发布/恢复由两个事务及异常注入覆盖 | 通过 |
| Runtime 边界和既有功能 | `wd_agent` 全套回归测试；不发起 Responses 网络请求 | 通过 |

原完整 L1 套件完成后的只读数据库核验：模块 `installed`，最新及安装版本均为 `18.0.1.0.11`；目录为 11 条（6 Mapping、5 Skill），11 个版本均为当前发布版本；Skill—Mapping 关联 4 条；6 个 Mapping 均有 aliases 与 model_hints；相关字段类型为 Text。验收后显示修正的当前模块版本及界面结果见下节。

### 验收后定向显示验证

- 执行 `test_version_display_name_uses_document_name_and_version_number`，覆盖版本 `display_name` 的名称/版本格式、发布后 Current Published Version Many2one 显示及 Document 改名后的依赖重算。Odoo 命令退出码为 0；目标用例启动，未记录该用例失败。
- 定向测试命令：
  ```text
  venv/bin/python odoo-bin -c odoo.conf -d odoo18e_llm -u wd_agent --test-enable --test-tags /wd_agent:TestWdAgentKnowledgeCatalog.test_version_display_name_uses_document_name_and_version_number --stop-after-init --http-port=8092 --max-cron-threads=0 --logfile=debug_logs/odoo_ip_cc_01_display_name_test.log
  ```
- `wd_agent` 升级至 `18.0.1.0.12` 后重启 8091。真实浏览器重新打开 Contact Mapping 表单，Current Published Version 链接及可访问名称均为 `Contact Mapping v1`。
- 在 Odoo Apps 界面再次执行模块 Upgrade；其 Module Info 显示 Latest Version 为 `18.0.1.0.12`。升级后只读 ORM 确认模块状态为 `installed`，`installed_version` 和 `latest_version` 均为 `18.0.1.0.12`。
- 定向测试启动期间，日志仍报告环境中已有的 `Model column.filter.field.info has no table.`；该问题属于既有其他模块，与目标用例无关。没有重跑全部 `wd_agent` 测试套件；本次只验证所请求的显示修正。
- 修正后真实 Odoo Form 截图：[Current Published Version 显示](evidence/IP-CC-01-current-version-display.png)。

真实 UI 截图：

- [Knowledge Catalog 列表](evidence/IP-CC-01-catalog-list.png)
- [Contact Mapping 表单及版本页签](evidence/IP-CC-01-catalog-form.png)

## 环境日志事项

- 启动和升级日志反复报告 `Model column.filter.field.info has no table.`，来源于环境中既有的其他模块模型，不属于 `wd_agent`；`wd_agent` 升级及测试均成功。未改动该模型或相关模块。
- 现有模块加载还有既有 Odoo `api.model` 批量 create 弃用告警；未改动业务模块。
- 第一次测试夹具曾触发现有 `res_partner.autopost_bills` NOT NULL/schema 不一致；已用既有普通用户修正夹具，不改数据库结构。
- 一项既有 ACL 回归测试因为数据库无 `base.user_demo` 而跳过；IP-CC-01 新增的普通用户 ACL/Record Rule 测试通过。

完整本机 Odoo 日志位于被 Git 忽略的 `debug_logs/` 目录，不纳入提交，避免推送运行环境日志；上述可复核结果及命令已记录于本报告。
