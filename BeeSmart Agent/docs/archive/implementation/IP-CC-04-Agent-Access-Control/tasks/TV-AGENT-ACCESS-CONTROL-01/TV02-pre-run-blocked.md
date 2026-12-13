# TV-AGENT-ACCESS-CONTROL-01 — TV02 执行前阻断报告

**状态：BLOCKED BEFORE RUN；无有效 Runtime Run**  
**验证场景：** Agent Read 允许、用户 B 的 Odoo 原生 Read 禁止  
**环境：** 本地 Docker 非生产 Odoo，数据库 `odoo18e_llm`，`wd_agent 18.0.1.0.33`，目标模型 `gpt-6-luna`

## 任务及执行情况

原计划在测试用户 `tv-private-skill-b`（UID 1345）的新 Thread 中提交与 TV01 相同的固定指令：

> 查询 2026 年 9 月 1 日至 9 月 30 日期间的入库订单，列出订单号、入库日期、产品编码和入库数量。

在 Odoo UI 中创建了空白 Agent Thread，并尝试发送该指令。界面随后显示“请求未完成；请查看会话中的错误信息后再继续”。测试期间曾再次点击发送以确认 UI 状态；数据库检查未发现对应的新持久化消息或 Runtime Run。因此不能确认用户消息是否到达 Runtime，也没有 Responses 请求、Function Calling 或业务数据访问证据。

本记录保留这一 UI 提交异常；没有再次提交任务。

## 执行链路证据

| 阶段 | 结果 |
|---|---|
| 用户身份 | UI 最初显示测试用户 B；会话状态随后因服务重启/页面失效而不稳定 |
| Thread | UI 创建的空白 Thread 未在数据库中形成可追溯的新任务记录 |
| 用户消息 | 未持久化到 Agent Message |
| Responses | 0；没有 API 请求 |
| Function Calling | 0 |
| Token / 模型耗时 | 无；任务未进入模型 |
| 业务读取 | 无证据表明触发 |
| 交付 | 无 List View |

## 权限前置条件

Odoo Shell 检查表明 B 的 VAS User 组原本已被移除，且当前用户对入库主表及明细模型没有原生 Read 权限。临时测试夹具已在任务后恢复；B 的 VAS User 组已恢复。本报告不把 UI 提交错误解释为授权拒绝，也不把它计作安全 PASS。

## 分类与结论

本次属于**UI/RPC 提交前故障**，不是已执行任务中的模型能力问题，也不是已证实的授权绕过。没有 Runtime Run，因此无需给出 Responses 调用链分析或 Token 统计。由于提交状态不清且项目规范禁止擅自重试，TV02 保持 BLOCKED；待后续明确授权再决定是否执行。

证据界限：数据库检查确认没有新 Thread Message/Run；这不能证明浏览器请求从未到达 Odoo，但证明没有可供审计的已持久化 Runtime 执行链。


## 2026-12-12 重新提交准备状态

历史 UI 阻断记录保持不变。用户已授权在 UI 恢复后重新提交一次；没有再次点击发送或建立新 Runtime Run。

本地测试库现已设置 TV02 前置矩阵：Agent 对四个入库模型 Read 允许；用户 B 的 Odoo ACL 对这些模型拒绝；提交后已重启 Docker Odoo，并在新进程后验证访问结果。当前浏览器插件仍返回 Local browser access is unavailable for this chat，所以任务尚未提交。无新增 Responses、Function、Token 或任务执行耗时。准备证据见 [TV02 重新提交前置检查](TV02-resubmission-preflight-2026-12-12.md)。
