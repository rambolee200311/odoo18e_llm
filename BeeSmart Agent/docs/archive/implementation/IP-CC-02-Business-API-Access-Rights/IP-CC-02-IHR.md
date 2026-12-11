# IP-CC-02 Implementation History Record (IHR)

| 属性 | 内容 |
|---|---|
| 状态 | 实施及用户验收完成；L1 PASS；L2 PASS；IP-CC-02 正式关闭 |
| 日期 | 2026-12-11 |
| 产品版本 | `wd_agent` 18.0.1.0.30 |
| 数据库 | 本地非生产测试库 `odoo18e_llm` |
| 执行依据 | 冻结 SRS-Agent-Access-Control v1.2、TDD v1.1、Implementation Plan v1.1、IP-CC-02 v1.0 |
| 范围 | Business API 全局启停、静态可信注册、Function 暴露与 dispatch 授权、三类隔离验证适配器 |

## 1. 已交付

1. 新增 `wd.agent.api.access`，业务配置仅持久化唯一 `api_code` 和默认关闭的 `enabled`；Odoo 标准访问日志字段按模型默认行为保留。名称及说明从当前安装的可信注册项计算，不保存执行器、方法、URL、凭证或参数定义。
2. 增加仅系统管理员可维护的标准 List/Form 和 `Configuration → Agent Security → Business API Access Rights` 同级菜单。
3. 新增静态服务端注册表。允许注册代码只声明 `model_method`、`orm_service`、`http_stub` 固定类型、参数 Schema、Object 权限绑定、副作用和事务边界；数据库表单只控制启停。
4. Runtime 仅为已注册且启用的 API 暴露独立 Function。每次 dispatch 重新核对注册、启用、参数、所有 Agent Object 权限及当前用户 Model ACL；实际目标记录的 Record Rules 由对应 ORM 操作执行。停用一个 API 不影响其他工具，旧工具清单不能绕过服务器端复核。
5. 以 Cursor Savepoint 包住 API 执行；结构化区分授权、参数及执行错误。Runtime Trace 仅保留参数名/类型和返回字段名/类型，不记录地址值；异常诊断仅记录 API Code 和异常类型。
6. 新增独立、非自动安装的 `wd_agent_api_test` 隔离测试附加模块。仅该模块注册 `partner.lookup_address` 和保存失败回滚测试用的适配器。地址查询通过当前用户 ORM、`name ilike`、`id asc`、`limit=1` 读取，不使用 `sudo`，不写业务数据。它不进入产品基础模块的生产注册清单。
7. 在 Compose 测试服务中只读挂载该测试附加模块，供实际 Odoo Registry/ORM/ACL/Record Rules 集成测试使用。

## 2. 授权执行语义

- API 未注册/未启用、Agent Object 权限拒绝、当前用户 Model ACL 拒绝、参数不合约：均在处理器执行前拒绝。
- Record Rules 不通过额外预查询模拟；目标记录的真实 ORM 读取执行时由 Odoo 过滤或拒绝。不会因为 Record Rule 场景强求处理器尚未启动，也不重复查询业务记录。
- API 的 Agent Object binding 是该 API 声明的最小授权锚点；业务访问仍使用当前请求用户 Environment。
- 外部 HTTP 测试适配是固定本地 Stub，不联网。没有新增生产 HTTP API。

## 3. 架构与范围核对

符合 IP-CC-02 冻结边界：不建设通用权限代理、ORM 拦截器、API 管理平台、通用写入能力或业务验证器；不改 Prompt、Mapping、Skill、已有查询 Function 和完整 Runtime 安全接入。不调用真实 LLM，不执行 PVT，不启动 CC-03/04。
