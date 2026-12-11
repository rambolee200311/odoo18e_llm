# IP-CC-02 L2 — 已提交授权状态与新 cursor 验证

**日期：** 2026-12-11
**环境：** 本地 Docker Odoo 18 CE，`odoo18e_llm` 非生产数据库
**结果：** PASS

## 步骤与结果

1. 用管理员 ORM cursor 临时启用 `partner.lookup_address`，为 `res.partner`、`res.country` 临时开启 Agent Read；提交事务。
2. 建立独立 cursor，以同一管理员用户调用真实 Runtime dispatcher `business_api__partner_lookup_address`，传入确定无匹配的名称。方法完成一次真实当前用户 ORM 查询并返回空对象 `{}`：**PASS**。
3. 在配置 cursor 提交 API Disabled。
4. 再建立独立 cursor 发起新 dispatcher 调用，收到 `business_api_disabled`，没有成功进入业务读取：**PASS**。
5. `finally` 中还原或删除本次临时 API/Agent 授权记录并提交：**PASS**。

调用没有使用 `sudo()` 读取业务对象，没有查询实际业务记录或返回任何业务数据；仅对测试 API 的 no-match 字符串执行一次查询。撤权检查在新事务中完成，覆盖已提交设置，而非依赖同一事务缓存。此证据仅验证 API 授权配置提交后的 dispatch 行为，不替代 CC-03 全 Runtime 多 Worker 撤权测试或 CC-04 真实用户任务。

## 执行回显

```text
CC02_CROSS_CURSOR_ENABLED=PASS
CC02_CROSS_CURSOR_REVOKED=PASS
CC02_TEMPORARY_AUTH_STATE_RESTORED=PASS
```

命令通过 Odoo 18 Shell 执行，使用容器中 `/workspace/odoo-bin`、`/tmp/odoo-ipcc03-l2.conf` 与 `odoo18e_llm`；Odoo 启动输出中另有已有 `worlddepot` `@api.model create` deprecation warnings，与本次验证无关。
