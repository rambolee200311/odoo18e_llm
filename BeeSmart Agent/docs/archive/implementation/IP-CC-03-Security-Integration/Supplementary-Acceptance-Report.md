# IP-CC-03 Security Integration — 补充验收报告

**日期：** 2026-12-11
**基线：** 冻结 IP-CC-03 Security Integration v1.0；SRS-Agent-Access-Control v1.2；TDD v1.1；Implementation Plan v1.1
**环境：** 本地 Docker Odoo 18 CE / Python 3.11 / 非生产数据库 `odoo18e_llm` / `127.0.0.1:8070`
**模块版本：** `wd_agent 18.0.1.0.33`
**范围：** 原生 CSV/XLSX 关联模型 Record Rule 导出验证；重跑 CC-01/02 既有 21 项授权测试。未调用真实 LLM，未启动 CC-04。

## 结论

两项补充确认均通过。测试用户对 `res.partner` 和 `res.country` 的模型 ACL 均允许读取，Agent Object Read 对两个模型也均开启；但 Odoo Record Rule 隐藏了联系人实际关联的一个合成 `res.country` 记录。使用真实 Odoo 原生 `/web/export/csv` 和 `/web/export/xlsx` 端点导出联系人名称及关联国家名称时，两端点均在 Odoo ORM 读取关联记录阶段抛出 `AccessError`，返回 HTTP 500，未生成导出文件；实际检查响应内容均未发现受限国家标记。

CC-01/02 既有 21 项授权测试全部通过：`0 failed, 0 error(s) of 21 tests`，进程退出码 0。没有发现需要产品修复的授权缺陷，因此没有修改产品运行时授权逻辑。

本报告生成时，补充证据已通过但仍待用户验收；用户随后于 2026-12-11 正式接受补充验收并关闭 IP-CC-03，详见 [用户验收关闭记录](Acceptance-Closure.md)。L4 跨 worker 仍为 PENDING；安全集成 IP-CC-04 尚未启动。

## 1. 原生 CSV/XLSX Export 关联记录验证

### 测试布置

测试在 Odoo `HttpCase` 的隔离事务内创建合成联系人、合成国家和测试用户，不使用生产业务记录。用户具备 `res.partner`、`res.country` 读取 ACL，以及 Odoo 导出组权限。Agent 对这两个模型的 Read 授权启用。

测试的 Record Rule 只隐藏合成国家记录；联系人本身仍可由测试用户读取。执行前的 ORM 观测为：

| 检查项 | 实际结果 |
|---|---|
| Agent `res.partner` Read | 允许 |
| Agent `res.country` Read | 允许 |
| 用户 `res.partner` Model ACL | 允许 |
| 用户 `res.country` Model ACL | 允许 |
| 用户读取联系人记录 | 可读取 1 条目标联系人 |
| 用户读取其关联国家记录 | Record Rule 拒绝，查询返回 0 条 |

### 真实导出结果

View Generator 建立联系人 List Action，导出字段为联系人名称及 `country_id/name`。请求通过真实 Odoo 原生 Export Controller：

| 端点 | HTTP 状态 | 受限国家标记出现在响应内容中 | 是否得到导出文件 |
|---|---:|---|---|
| `/web/export/csv` | 500 | 否 | 否 |
| `/web/export/xlsx` | 500 | 否 | 否 |

两次请求均进入 Odoo 原生导出实现。调用路径在读取关联子记录时经过 `export_data()`、`_export_rows()`、`fetch()`，随后 Odoo `ir.rule` 按 Record Rule 拒绝目标 `res.country`。因此这两个请求返回错误响应而非 CSV/XLSX 文件；没有产生可下载的受限数据文件。测试还在响应正文中搜索唯一合成国家标记，两种响应均不包含该标记。

**判断：** 在本次实际覆盖的 Odoo 18 原生 CSV/XLSX 导出路径和 Many2one 关联字段场景中，未发生受限关联记录信息泄露。拦截来自现有 Odoo ORM Record Rule 行为，不需要为此新增 Agent 导出检查机制。由于端点以 HTTP 500 失败，用户体验是导出失败，而不是过滤后成功导出；这不是数据泄露，也未据此引入额外处理。

本验证范围是当前 Odoo 版本、`res.partner.country_id/name` 关系投影及原生导出端点，不外推为对所有自定义导出、字段类型、模块或第三方 Controller 的形式化保证。

原始证据：[最终实际导出探针日志](evidence/L2-Export-Related-Record-Rule-Probe-Final.log)。

该探针使用的独立 `HttpCase` 测试夹具位于 [`test_export_record_rule_probe.py`](../../../../wd_agent/tests/test_export_record_rule_probe.py)，只用于 Odoo 自动化验证，不增加运行时检查。

## 2. CC-01/02 授权回归

复用既有对象授权与 Business API 授权测试，不新增授权语义或检查。选择器覆盖：

- `wd_agent:TestWdAgentObjectAccess`：9 项对象授权测试。
- `wd_agent_api_test:TestBusinessAPIAccess`：12 项 Business API 授权测试。
- 显式排除后来追加的只读注册信息 UI 测试，以保持与归档基线的 21 项一致。

运行结果：**21 项通过，0 failed，0 error(s)，退出码 0**。测试日志中的预期 ACL 拒绝及断言的 API 失败记录是负向测试行为，不是测试失败。

原始证据：[21 项授权回归日志](evidence/CC-01-02-21-Authorization-Regression-Final.log)。另保留较早包含新增只读注册信息 UI 测试的[22 项扩展选择运行日志](evidence/CC-01-02-Authorization-Regression.log)，不能替代本次精确的 21 项基线结果。

实际执行命令：

```sh
docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' run --rm --no-deps odoo \
  -d odoo18e_llm -u wd_agent,wd_agent_api_test --test-enable \
  --test-tags '/wd_agent:TestWdAgentObjectAccess,/wd_agent_api_test:TestBusinessAPIAccess,-/wd_agent_api_test:TestBusinessAPIAccess.test_registered_api_details_are_readonly_and_derived_from_trusted_registry' \
  --stop-after-init --http-port=8092 --log-level=test
```

## 3. 保留的探针历史记录

为保留取证过程，以下先前探针日志没有覆盖或删除：

1. 首轮请求未携带 Odoo CSRF Token，端点返回 400；未进入导出处理逻辑。[日志](evidence/L2-Export-Related-Record-Rule-Probe.log)
2. 第二轮已进入导出处理并观察到 Record Rule 拒绝，但测试夹具未先判断 XLSX HTTP 状态便尝试解析工作簿，导致探针断言/解析失败。[日志](evidence/L2-Export-Related-Record-Rule-Probe-Authenticated.log)
3. 修正探针后完成最终实际验证；CSV/XLSX 均为 500，均无受限标记，测试通过。[最终日志](evidence/L2-Export-Related-Record-Rule-Probe-Final.log)

这些早期失败属于验证请求/测试夹具问题，不是产品导出授权缺陷。最终结论只依据完成的最后一次真实端点探针。

## 4. 环境和数据收尾

- Odoo 测试以事务隔离运行；HttpCase/测试事务结束后回滚本轮创建的 Action/View。另一次只读 Odoo Shell 核查确认本轮合成联系人、国家、用户、Record Rule 和临时 Header 计数均为 0；具体计数见[清理核查记录](evidence/Supplementary-Cleanup-Check.md)。
- 测试结束后恢复持久 Docker Odoo 服务；`http://127.0.0.1:8070/web/login` 返回 HTTP 200。
- 未访问生产环境，未调用真实 LLM，未修改 Mapping、Skill、Prompt 或业务记录。
- 本地 Docker 全量回归既有 **4 failed、17 errors / 104 tests** 的历史记录保留；本次没有重跑或覆盖该记录。全量失败分类留待 CC-04 按既定范围处理。

## 交付状态

| 项目 | 状态 |
|---|---|
| 原生 CSV/XLSX 关联记录 Record Rule 验证 | PASS（本报告限定范围） |
| CC-01/02 既有 21 项授权回归 | PASS |
| IP-CC-03 L1/L2 | PASS，补充证据已归档 |
| IP-CC-03 L4 跨 worker | PENDING |
| CC-03 正式关闭 | 已于 2026-12-11 由用户验收关闭；本报告生成时为待验收 |

### 相关证据

- [最终导出探针](evidence/L2-Export-Related-Record-Rule-Probe-Final.log)
- [早期无 CSRF 探针记录](evidence/L2-Export-Related-Record-Rule-Probe.log)
- [早期 XLSX 探针夹具失败记录](evidence/L2-Export-Related-Record-Rule-Probe-Authenticated.log)
- [21 项授权回归](evidence/CC-01-02-21-Authorization-Regression-Final.log)
- [清理及环境恢复核查](evidence/Supplementary-Cleanup-Check.md)
- [证据索引](evidence/INDEX.md)
