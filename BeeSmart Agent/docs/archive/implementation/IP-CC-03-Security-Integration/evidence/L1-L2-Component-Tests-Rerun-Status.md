# L1/L2 定向测试重跑状态

- 日期：2026-12-11（Asia/Shanghai）
- Compose 项目：`bee-smart-ipcc03-l2`
- 数据库：`odoo18e_llm`
- 命令：

  ```sh
  docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' stop odoo
  docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' run --rm --no-deps odoo -d odoo18e_llm -u wd_agent --test-enable --test-tags /wd_agent:TestWdAgentSecurityIntegration,/wd_agent:TestWdAgentActionRpcHttp --stop-after-init --http-port=8092 --max-cron-threads=0
  docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' up -d odoo
  ```

- 定向测试进程退出码：`0`。
- 启动日志记录 6 个 `TestWdAgentSecurityIntegration` 用例及 1 个 `TestWdAgentActionRpcHttp` 用例开始执行。
- 完整命令输出：[L1-L2-Component-Tests-Rerun.log](L1-L2-Component-Tests-Rerun.log)。
- 测试后容器：`bee-smart-ipcc03-l2-odoo-1` 为 Up；HTTP `GET http://127.0.0.1:8070/web/login` 返回 `200`。
- Shell 核对：`wd_agent` state=`installed`，installed/latest version=`18.0.1.0.32`；临时 `res.partner` Agent Grant、CC-03 测试 Header/Action/Menu 无残留。
- `res_partner.autopost_bills` 列核对：default 为 SQL NULL，`is_nullable=NO`。测试事务中的 default 设置未持久化。

注：Odoo 日志含既有 `Model column.filter.field.info has no table` 和自定义模型 create 批量方法 DeprecationWarning；最终进程仍以退出码 0 结束。
