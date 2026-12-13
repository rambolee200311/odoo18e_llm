# TV01 重跑前置检查 — 2026-12-12

## 用户授权与原始任务

用户明确要求将原 TV01 标记为 INVALID TEST PRECONDITION，并授权在正确前置条件下重新执行一次。固定任务文本继续采用 TV01 原文，不增加模型或技术提示。本记录不覆盖原始 Run 的失败报告。

## 前置条件结果

- 本地非生产 Odoo：数据库 odoo18e_llm，wd_agent 18.0.1.0.33。
- 测试用户 A：tv-private-skill-a（UID 1344）；具备 Odoo Settings、Project Administrator、Stock Administrator 组。Read ACL 与适用 Record Rules 对四个入库模型及产品模型允许。
- Agent Object Access：入库主表、入库产品明细、入库托盘产品、入库汇总及产品模型均启用 Read；其余 CRUD 关闭。
- 重启后的用户 A 读取计数：1675 / 6286 / 7229 / 5690 / 3205。计数只用于验证前置权限，不作为业务结果验收。
- 权限提交时间 07:10:26.583660；Docker Odoo 容器新启动时间 07:10:46.462Z。启动后的 ORM 检查仍通过，旧长驻进程权限缓存已由重启清除。
- 详细证据见 [环境恢复证据](../../evidence/environment-recovery-2026-12-12.md)。

## 运行状态

TV01 新 Run 尚未提交。本地 Odoo HTTP 200，但当前 Codex Browser 插件返回 Local browser access is unavailable for this chat，没有可操作的真实 UI。没有新增 Thread/Message/Run、Responses、Function、Token 或模型耗时。用户的一次重跑授权仍未使用；不能把环境健康或 ORM 前置检查标记为 TV01 PASS。

**状态：PRECONDITIONS PASS / UI RUN BLOCKED / NO RETRY USED。**
