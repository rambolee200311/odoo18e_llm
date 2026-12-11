# IP-CC-02 Business API Access Rights — 执行报告

## 执行结论

- **L1：PASS** — 12 项 Business API 测试及 9 项既有 Object Access 回归共 21 项通过。
- **L2：PASS** — 真实 Odoo 模块升级、Registry/ORM/ACL/Record Rules/Savepoint 组件集成、独立已提交事务撤权、管理员真实 List/Form 浏览器操作及 Runtime Function 暴露变化验证通过。
- **CC-02：实施验收证据已提交，等待用户最终验收/关闭**。
- 无真实 LLM 请求；未启动 CC-03 或 CC-04。

## 环境和执行过程

目标为本地非生产 `odoo18e_llm` Docker Odoo 环境。测试期间按项目环境规范停止常驻 Odoo，使用一次性 Odoo 服务进程执行模块更新和测试，完成后恢复常驻服务。测试数据库、宿主机 PostgreSQL 和现有 Filestore 沿用开发环境，没有创建或复制数据库。

最终测试命令：

```sh
docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' run \
  --name cc02-l1-final-regression --no-deps odoo \
  -d odoo18e_llm -u wd_agent,wd_agent_api_test \
  --test-enable --test-tags /wd_agent_api_test,/wd_agent:TestWdAgentObjectAccess \
  --stop-after-init --http-port=8092 --log-level=test
```

最终结果来自 [原始日志](evidence/ip-cc-02-business-api-access/IP-CC-02-L1-final-regression.log)：`0 failed, 0 error(s) of 21 tests`。

## 实施内容

新增 `wd.agent.api.access` 管理模型、可信注册表接口、管理员 List/Form 和菜单，Runtime 按注册状态及 Enabled 暴露独立 Function，并在每次 dispatch 复查 API/Object/Model ACL。处理器用当前用户环境执行；Record Rules 留给真实 ORM 读。Savepoint 覆盖本地处理器执行；结构化错误和脱敏 trace 保留诊断能力。非自动安装测试 addon 提供 `partner.lookup_address` 和只用于授权/回滚验证的 Service、Model Method、HTTP Stub 夹具。产品模块版本更新为 `18.0.1.0.30`。

## 失败记录与修复

所有尝试日志均保留在 `evidence/ip-cc-02-business-api-access/`：

1. 初次全量运行 108 项，3 failed、9 error。测试库中已存在的数据使知识迁移测试预期数量不匹配，并造成既有 Object Access/Knowledge 唯一值冲突；本机 Docker 环境没有预载 Worker 镜像；数据库的 `res_partner.autopost_bills` 非空约束与现有 Odoo 测试创建方式不一致。这些不属于本 CC API 代码，未通过改产品或数据库结构掩盖。
2. 初始 API 专项运行发现夹具变量名遗漏、ACL 断言组设置不准确、国家 Record Rule 可能通过过滤结果体现而非抛出访问异常。按真实 Odoo ORM 语义修正测试夹具/断言，未新增预查询或修改权限行为。
3. 定向 API 和 Object Access 合并回归最终 21/21 通过。未对不相关全量失败继续扩修。

最终 21 项测试日志中仍可见既有 `Model column.filter.field.info has no table` Registry 错误行；测试进程以 0 failed、0 error 正常结束。该模型不属于 CC-02，保留证据而未扩大修复。

## L2 验收结果与停止边界

管理员真实 UI 已通过菜单进入 Business API Access Rights，查看默认空列表、创建 `partner.lookup_address`、保存默认关闭、启用后保存、回到列表确认，随后通过 UI 再次保存 Disabled。Enabled 状态由 Odoo Shell 确认相应 API Function 实际暴露；Disabled 状态下该 Function 消失，`search_records`、`describe_model` 等基础 Function 仍存在。最终测试 API 行保持 Disabled，没有临时 Agent Object Access 行。普通用户模型访问拒绝由 Odoo ACL 测试覆盖；配置菜单/Action 只分配给系统管理员组。独立 cursor 已提交状态撤销测试通过，证据单列归档。最后通过真实 Odoo Apps UI 对 `wd_agent` 执行 Upgrade，并在新 Shell 会话确认数据库模块版本仍为 `18.0.1.0.30`。

CC-02 的 L1/L2 技术验收证据已完成并提交；等待用户最终验收/关闭。无真实 LLM/PVT、无范围外扩展，也不自动进入 CC-03/04。

## 文档与证据

- [冻结契约](../design/IP-CC-02-Business-API-Access-Rights-v1.0.md)
- [IHR](IP-CC-02-IHR.md)
- [ATR](IP-CC-02-ATR.md)
- [L1 原始日志索引](evidence/ip-cc-02-business-api-access/INDEX.md)
- [L2 Runtime Function 暴露验证](evidence/ip-cc-02-business-api-access/IP-CC-02-L2-runtime-function-exposure.md)
