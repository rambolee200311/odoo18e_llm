# IP-CC-03 L1/L2 最终定向套件状态

**执行日期：** 2026-12-11  
**数据库：** 本地非生产 `odoo18e_llm`  
**模块版本：** `wd_agent 18.0.1.0.33`  
**结果：** PASS

最终代码状态执行的 Odoo 命令：

```sh
docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' stop odoo
docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' run --rm --no-deps odoo \
  -d odoo18e_llm -u wd_agent --test-enable \
  --test-tags /wd_agent:TestWdAgentSecurityIntegration,/wd_agent:TestWdAgentActionRpcHttp \
  --stop-after-init --http-port=8092 --max-cron-threads=0
docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' up -d odoo
```

最终原始日志 [`L1-L2-Final-Component-Tests.log`](L1-L2-Final-Component-Tests.log) 显示 6 个 `TestWdAgentSecurityIntegration` TransactionCase 和 1 个 `TestWdAgentActionRpcHttp` HttpCase 均开始执行，无测试失败或错误，测试进程退出码 0。常驻 Odoo 容器随后恢复 Up，`/web/login` 返回 200。

组件范围包括双授权交集、关联 Record Rule 的实际 Odoo Web Model 返回、投影、Model Action 检查、Context 删除与 Referer 定位、普通 Odoo 人工 RPC 边界、Export 元数据例外、Dataset Workspace 方案 A。定向套件不等于 `/wd_agent` 全量套件；此前全量 104 项中的 4 failed/17 errors 仍保留于 [全量回归日志](Full-Wd-Agent-Regression-After-Cleanup.log)，最后变更后没有重跑该套件。

第一次 Export 元数据测试的错误断言单独保留于 [`L1-L2-Export-Metadata-Fix-Initial-Assertion-Failure.log`](L1-L2-Export-Metadata-Fix-Initial-Assertion-Failure.log)；修正返回类型断言后的通过日志为 [`L1-L2-Export-Metadata-Fix-Pass.log`](L1-L2-Export-Metadata-Fix-Pass.log)。
