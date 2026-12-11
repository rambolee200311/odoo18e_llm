# IP-CC-03 Security Integration — 原始证据索引

本索引对应本地 Docker Odoo 安全集成 CC，不与同编号的 Ubuntu Python Worker 适配记录混淆。没有真实 LLM 调用或业务 PVT。

## 最终定向 L1/L2 组件测试

- [L1-L2-Final-Component-Tests.log](L1-L2-Final-Component-Tests.log) — 最终源代码状态下 Odoo 定向升级/测试原始输出；6 个 TransactionCase、1 个 HttpCase 启动，退出码 0。
- [L1-L2-Final-Component-Tests-Status.md](L1-L2-Final-Component-Tests-Status.md) — 最终命令、测试范围、服务恢复及全量回归边界。
- [L1-L2-Component-Tests-Rerun.log](L1-L2-Component-Tests-Rerun.log) — 较早一次定向测试原始输出，保留历史。
- [L1-L2-Component-Tests-Rerun-Status.md](L1-L2-Component-Tests-Rerun-Status.md) — 较早一次运行的状态说明。
- [L1-L2-Component-Tests.log](L1-L2-Component-Tests.log) — 早期组件测试日志。
- [L1-L2-Export-Metadata-Fix-Initial-Assertion-Failure.log](L1-L2-Export-Metadata-Fix-Initial-Assertion-Failure.log) — `ir.exports.search_read` 实际返回 list，而测试初次误按 dict 断言的历史失败。
- [L1-L2-Export-Metadata-Fix-Pass.log](L1-L2-Export-Metadata-Fix-Pass.log) — 修正测试断言后的定向通过证据。
- [Full-Wd-Agent-Regression-After-Cleanup.log](Full-Wd-Agent-Regression-After-Cleanup.log) — `/wd_agent` 全量 104 项历史回归：4 failed、17 errors；最终定向套件通过不覆盖该记录。
- [Full-Wd-Agent-Regression.log](Full-Wd-Agent-Regression.log) — 全量回归第一次运行日志，保留当时测试授权夹具状态。

## 补充验收

- [L2-Export-Related-Record-Rule-Probe-Final.log](L2-Export-Related-Record-Rule-Probe-Final.log) — 真实 Odoo 原生 CSV/XLSX Export 在关联 `res.country` 记录被 Record Rule 隐藏时均返回 500；响应未包含受限记录标记，最终探针通过。
- [CC-01-02-21-Authorization-Regression-Final.log](CC-01-02-21-Authorization-Regression-Final.log) — 精确复用 CC-01 Object Access 9 项与 CC-02 Business API Access 12 项；21 项通过，无失败或错误。
- [CC-01-02-Authorization-Regression.log](CC-01-02-Authorization-Regression.log) — 含额外只读注册信息 UI 测试的 22 项较早扩展运行；不替代 21 项冻结基线。
- [L2-Export-Related-Record-Rule-Probe-Authenticated.log](L2-Export-Related-Record-Rule-Probe-Authenticated.log) — 保留最终修复前的探针夹具解析失败；实际端点已拒绝读取受限关联记录。
- [L2-Export-Related-Record-Rule-Probe.log](L2-Export-Related-Record-Rule-Probe.log) — 保留首次无 CSRF 的 HTTP 400 探针记录；未进入导出处理。
- [Supplementary-Cleanup-Check.md](Supplementary-Cleanup-Check.md) — Odoo Shell 确认合成探针资源已清理、模块版本未变；持久 UI 服务返回 HTTP 200。
- [补充验收报告](../Supplementary-Acceptance-Report.md) — 结果解释、范围与遗留状态。

## Odoo Record Rule 和原生 List 行为

- [Source-Behavior-Probe.md](Source-Behavior-Probe.md) — Odoo 18 根模型规则、relation Domain、`web_read` / `web_search_read` 关系显示值、分组及导出行为的实测。
- [L2-Real-UI-RPC-Results.md](L2-Real-UI-RPC-Results.md) — 真实浏览器 List、分页、搜索、排序、Context 删除、撤权、Export、人工 Odoo Action、Workspace Dataset 的完整记录。
- [L2-Export-UI-Blocker.log](L2-Export-UI-Blocker.log) — 修复前标准 Export 对话框的 `ir.exports.search_read` 被误判阻断的服务端日志。

## 真实 UI 截图

- [L2-Agent-Action-List-After-Fix.png](L2-Agent-Action-List-After-Fix.png) — Agent 原生 List 展示及分页。
- [L2-Agent-Action-Context-Removed-List.png](L2-Agent-Action-Context-Removed-List.png) — 移除客户端 Agent Context 后由同源 Referer 定位的 List。
- [L2-Agent-Action-Context-Removed-Revoked.png](L2-Agent-Action-Context-Removed-Revoked.png) — Context 已移除且撤销 Agent Read 后的拒绝。
- [L2-Agent-Action-Revoked.png](L2-Agent-Action-Revoked.png) — Context 标识路径的撤权拒绝历史截图。
- [L2-Agent-Export-Allowed.png](L2-Agent-Export-Allowed.png) — Agent Read 允许时 Export UI 操作完成。
- [L2-Agent-Export-Revoked.png](L2-Agent-Export-Revoked.png) — 提交撤权后 Export 请求被拒绝。
- [L2-Native-Contacts-Action-Agent-Denied.png](L2-Native-Contacts-Action-Agent-Denied.png) — Agent Read deny 时标准 Odoo Contacts Action 仍可按用户权限访问。
- [L2-Workspace-Dataset-List.png](L2-Workspace-Dataset-List.png) — Workspace 方案 A 的 Dataset List。
- [L2-Generated-Action-Blank-UI.png](L2-Generated-Action-Blank-UI.png) — 早期 Agent Action 空白页历史现场；后续 Agent List UI 已通过，不删除该记录。

## 早期测试与夹具失败

- [L1-Test-Fixture-Failures.md](L1-Test-Fixture-Failures.md) — 历史 `autopost_bills` 数据库列与 Registry 不匹配时的夹具失败和回滚。
- [L1-Test-Failure-UnboundOrder.log](L1-Test-Failure-UnboundOrder.log)
- [L1-Targeted-Test.log](L1-Targeted-Test.log)
- [L1-Targeted-Test-Fixture-Fix-Pass.log](L1-Targeted-Test-Fixture-Fix-Pass.log)
- [L1-Targeted-Test-Final.log](L1-Targeted-Test-Final.log)

所有历史原始证据保留；最终 PASS 只描述最终定向 L1/L2 套件，不覆盖全量回归或中间失败。
