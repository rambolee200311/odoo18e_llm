# TV-BUSINESS-API-ACCESS-01 — 授权路径分离实施与定向测试报告

日期：2026-12-12  
环境：本地 Docker 非生产 Odoo，数据库 `odoo18e_llm`，源码版本 `wd_agent 18.0.1.0.34` / `wd_agent_api_test 18.0.1.0.3`  
状态：**自动化路径验证 PASS；真实 UI / Function / LLM 自主调用 PASS**

## 变更范围

按已批准的 Agent Security Authorization Path Separation 方案完成最小代码变更：

- Registry 不再接收、校验或输出 `permission_bindings`。
- Dispatcher 不再导入 Object Access 错误类型或逐项执行 Object/ACL 绑定授权循环；逐次注册状态、API Enabled、固定 adapter 和参数 Schema 检查及 Odoo Savepoint 保留。
- API Access 计算字段和表单中的 `Required Object Access Rights` 已移除。
- 测试 API bindings 声明已删除。隔离受控 sudo 测试 API 在固定 handler 中校验内部用户身份、记录 owner 和 read/write operation，并只对授权测试记录执行 sudo 读写。
- 普通 `res.partner.api_lookup_address` 业务方法只检查自身 Agent API 专用入口 Enabled；它使用当前用户 ORM。Odoo ACL/Record Rules 在真实 search/read 时生效。普通 Odoo 的 `res.partner.search_read` 不经过 API Enabled 检查。

Security Policy、SRS、TDD、Implementation Plan 与 CC-04 验收契约均已增修到新版本；旧冻结契约和 TV01–TV08 证据未覆盖。

## 自动化结果

隔离运行命令：

```sh
docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' run --rm --no-deps odoo \
  -d odoo18e_llm -u wd_agent,wd_agent_api_test --test-enable \
  --test-tags /wd_agent_api_test:TestBusinessAPIAccess --stop-after-init \
  --http-port=8092 --log-level=test
```

按项目 Docker 开发指南先停止常驻 Odoo，测试结束后恢复服务。Odoo 汇总为 **0 failed、0 error(s) of 14 tests**，退出码 `0`。用例覆盖默认拒绝/注册、配置 ACL、Function 暴露、旧工具列表撤权、无 Object grant 调用、当前用户 ORM ACL/Record Rules、普通业务路径与 API Enabled 隔离、调用者/owner 范围内外的 sudo read/write、参数 Schema 和 Savepoint 回滚。原始日志：[targeted test log](evidence/wd-agent-api-v1.0.34-targeted-tests.log)。

日志中的 `wd_agent_api_access_api_code_unique` 冲突来自预期唯一约束负向断言；ORM Service/Model Method 的两个 `ValueError` 来自 Savepoint 回滚探针。启动期仍出现历史 `column.filter.field.info has no table` Registry 错误记录及既有字段弃用告警；测试进程仍完成并报告 0 failed/0 errors。该 Registry 问题不属于本次路径分离改动，未触碰。

## 新授权路径矩阵（L1）

| 场景 | 结果 | 调用/拒绝位置 |
|---|---|---|
| API Enabled、无 `res.partner` / `res.country` Agent Read grants | PASS；地址 API 固定 handler 成功 | Dispatcher 通过 registration/Enabled/schema 后，在普通用户 ORM 执行真实搜索/读取 |
| 当前用户无 partner Model ACL | PASS；API 返回 `business_api_record_access_denied` | handler 的实际 ORM 访问抛出 `AccessError`，Dispatcher 只映射为安全错误 |
| Partner Record Rule 隐藏匹配记录 | PASS；无结果 | handler 的普通 ORM query 受 Record Rule 过滤 |
| Country Record Rule 限制关联地址 | PASS；国家字段过滤为空或由真实 ORM 拒绝 | handler 真实 ORM country read |
| API Disabled，普通 Odoo 业务路径 | PASS；专用 API dispatch 被拒，普通用户 `res.partner.search_read` 仍成功 | Enabled gate 只在 Agent API dispatcher/专用 Model Method 入口 |
| 受控 sudo 的授权 owner read/write 与越界 owner | PASS；范围内完成，范围外读写拒绝且未改目标行 | 固定 test handler 在 `sudo()` 前做 `base.group_user`、owner 和操作检查 |

## 调用链路分析

```text
Agent Function 产生 business_api__partner_lookup_address
  → Runtime 解析可信静态注册项
  → API Access 检查 provider 已安装、API Enabled、adapter 与参数 Schema
  → Odoo Savepoint
  → 固定 res.partner.api_lookup_address 专用入口再次检查 API Enabled
  → 当前用户 ORM search/read (partner + country)
  → Odoo ACL / Record Rules 在真实 ORM 查询处执行
  → 返回固定地址字段并记录脱敏字段级审计
```

`Agent Object Access` 不在此调用链上。直接 `search_records` 的 Object/Odoo 双重检查保持原样。测试的 sudo 调用链在 API handler 中先判定用户组、记录 owner、operation 和字段，然后执行受限 `sudo()`；Dispatcher 只负责注册、Enabled、schema、固定 handler 与事务。该链路没有引入通用 sudo 开关或 ORM 拦截器。

## 真实 UI / Function / LLM 验收

用户批准后仅在本地非生产库临时启用 `partner.lookup_address`，由 GPT-6 Luna 在真实 Agent Chat 中对合成联系人自主选择并调用一次。Thread `34291`、Message `1145`、Run `bd95ef1f2cd43d4b50196d3b20ef5a5`；2 次 Responses、1 次 Function，输入 / 缓存输入 / 输出 Token `4,607 / 2,227 / 162`，Runtime `9.675s`。UI 明确显示 Function completed 和合成地址答复。独立执行报告及完整脱敏事件：[真实 UI / Function / LLM 执行报告](real-ui-function-llm-acceptance-2026-12-12.md)、[Runtime JSONL](evidence/ui-function-run-2026-12-12.jsonl)。

本次没有 `res.partner` 或 `res.country` 的 Agent Object Read grant。调用通过可信 Registry、Enabled、固定 adapter、参数 Schema、Savepoint 和当前用户 ORM，最终返回约定六个地址字段。测试后 `partner.lookup_address` 已保存为 Disabled；临时 Settings 组已从 UID `1344` 移除；合成联系人已归档。自动化测试的普通 Odoo 路径与 Enabled 隔离用例及本次真实 Agent Function 路径共同支持授权边界结论。

## 安全结论

- 新版 Business API 的授权分支自动化验证：**PASS**。
- Function 在真实 Agent UI 的暴露与 dispatch：**PASS**。
- LLM 自主选择 `partner.lookup_address`：**PASS**。
- API 调用不要求对应模型的 Agent Object grant：**PASS**。
- 普通 Odoo 用户路径不受 API Enabled 影响：**自动化验证 PASS**；真实 UI Run 验证的是 Agent 专用入口。
- API 最终 Disabled、Settings 临时组移除、合成联系人归档：**PASS**。
