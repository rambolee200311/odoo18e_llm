# IP-CC-04 — PVT-06 Manual 知识选择：提交前阻塞记录

## 状态

- **PVT-06 用户任务未提交，PVT-06 尚未执行。** 在 Manual 模式选择 Inbound Order Skill 时，真实 Agent UI 抛出 JavaScript 错误。
- 没有 Responses 请求、Function Calling、模型 Token 消耗或业务查询；无业务结果可判定。
- 没有修改代码、Prompt、Mapping、Skill、工具定义或配置；没有重试。
- 分类：**Agent UI 工程缺陷 / 提交前阻塞**。Runtime 未运行，不归为模型能力或业务知识问题。

## 验证设置

| 项目 | 实际值 |
|---|---|
| 验证项 | PVT-06 入库订单产品明细，Manual 知识模式 |
| Odoo / 数据库 | Odoo 18 CE，Docker Odoo `127.0.0.1:8070`，`odoo18e_llm` |
| `wd_agent` | `18.0.1.0.15` |
| 模型配置 | 当前 Runtime 配置为 `gpt-6-luna`；本次未发起模型请求 |
| Thread | 在 Agent UI 中创建新空 Thread；未提交 Message，未产生 Runtime Run ID |
| 知识模式 | Manual |
| 手动选择 | 仅点击 `Inbound Order Skill`；未手动选择 Mapping，以保留 Skill→Mapping 自动关联验证意图 |
| 用户任务提交次数 | **0** |
| Responses / Function Calling | **0 / 0** |

## 原始用户任务（未提交）

> 查询 名称包含Hoymiles的 客户 2026 年 9 月份已确认的正常入库订单的产品明细，以订单日期为准。  
> 显示入库订单号、客户参考号、订单日期、托盘号、托盘数量，单托盘产品编码、单托盘产品名称、单托盘产品订单数量及计量单位，数量小计=托盘数量*单个托盘上的产品订单数量  
> 按订单日期、订单号、托盘号及产品编码升序排列。  
> 返回可直接打开的 List View 链接。

未在本次尝试中把上述任务输入 Agent。

## 观察到的界面错误

选择 Inbound Order Skill 后，Odoo 前端显示 `Odoo Client Error`：

```text
UncaughtClientError > TypeError
Uncaught Javascript Error > Cannot read properties of undefined (reading 'state')
TypeError: Cannot read properties of undefined (reading 'state')
  at onKnowledgeSelectionChange (.../web.assets_web.min.js:25024:66)
  at WdAgentAction.hdlr7 (.../web.assets_web.min.js:...)
  at Object.mainEventHandler (.../web.assets_web.min.js:...)
```

发生时间：2026-12-09 10:49:12（Asia/Shanghai），页面 `http://127.0.0.1:8070/odoo/action-969`。

### 源码对应关系

- `wd_agent/static/src/xml/wd_agent_action.xml:72` 的 checkbox handler 调用 `onKnowledgeSelectionChange(document.id, ev)`。
- `wd_agent/static/src/js/wd_agent_action.js:112` 的 `onKnowledgeSelectionChange` 方法访问 `this.state.knowledgeSelectionIds`。
- 前端异常栈指向该 handler；调用表达式与方法对 `this.state` 的访问不匹配，是当前源码中可见的缺陷来源。尚未修改或验证修复。

错误后 DOM 中 checkbox 显示为 checked，但 handler 抛错意味着不能证明组件状态中的知识选择 ID 已更新。本次没有点击 Send，因而没有模型输入或 Manifest，不能声称 Inbound Skill 或其关联 Mapping 已实际加载。

## 链路与验收分析

- 运行在 **提交前** 中止：Manual 选项可选、知识清单可显示，但勾选知识条目触发前端错误。
- `Responses=0`、`Function Calling=0`、Token 和模型耗时不适用。Runtime 日志中该时间点之后没有本次任务的 `task_started`、`responses_request_started` 或工具事件。
- 无工具链路可作效率分析；当前阻塞完全发生在 UI 知识选择环节。
- 该结果不是 Agent 完成/失败用户查询的结果，不可记为业务 FAIL 或业务 PASS；状态为 `BLOCKED BEFORE SUBMISSION`。
- 本次没有重新提交任务，也没有绕过 UI 直接写选择状态或改变执行参数。

## 证据与后续

- [Manual 知识选择错误截图](manual-selection-error.png)
- 对应源码：[wd_agent_action.xml](../../../../../../wd_agent/static/src/xml/wd_agent_action.xml)、[wd_agent_action.js](../../../../../../wd_agent/static/src/js/wd_agent_action.js)

## 后续处置

用户随后明确更新项目工程缺陷处理原则，并授权在当前验收范围内自主修复明确、可复现的工程问题后继续任务。模板回调改为显式调用组件实例方法，`wd_agent` 升级到 `18.0.1.0.16`；同一 Manual 选择动作通过真实浏览器定向回归，原始 PVT-06 任务随后首次提交一次。首次提交前的空 Thread/checkbox 异常不构成用户任务重试。详见 [PVT-06 完整执行报告](../report.md)。本文件保留首次提交前错误证据。
