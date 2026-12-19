# TV-BAPI-01 — Skill 引导剩余验收汇总

日期：2026-12-19  
范围：保留 TV01、TV03、TV05 已通过结果；保留 TV02 原始 FAIL；保留 TV04 原始 INCOMPLETE。本次完成 TV04 单侧记录补充、公共历史库存 Skill 发布、TV06–TV10 Skill 引导运行及独立 ORM/Workspace 核对。**不关闭 TV-BAPI-01，等待人工验收。**

## 结果矩阵

| 任务 | 状态 | 核心结果 |
|---|---|---|
| TV01 | PASS，沿用既有报告 | 2 行历史库存 Dataset、List View；不重跑 |
| TV02 | **FAIL，保留** | 无 Skill 时未解析产品分类、未调用 API；不重跑、不改写 |
| TV03 | PASS，沿用既有报告 | 跨两分类、56 个汇总组，独立核对通过；不重跑 |
| TV04 | **原始 INCOMPLETE 保留** | 原 10/31–11/11 样本没有单侧键；独立补充实例验证 61 组且触发单侧补零，详见补充报告 |
| TV05 | PASS，沿用既有报告 | 复杂筛选、Excel、List View；不重跑 |
| TV06 | PASS | 和 TV02 完全相同的提示词；Skill 引导解析三个产品直接分类，API 一次，筛选 3 行及 List View |
| TV07 | PASS | 和 TV03 相同提示词；跨分类 675 行来源，筛选 73 行，56 组独立核对匹配 |
| TV08 | PASS（真实单侧数据实例） | 两日期来源 678/669 行；61 组对齐；CF0012 21→0，净变化 -21；独立核对无差异 |
| TV09 | PASS（保留重试） | 673 行来源；2 行明细/汇总、List View、两 Sheet Excel 全部本地交付且独立核对通过 |
| TV10 | PASS | 和 TV01 同提示词；API 一次、2 行 Dataset、List View |

TV04 的补充报告只覆盖“真实单侧库存键按零参与比较”的分项，不把原 TV04 改为 PASS。Skill 辅助的 TV06–TV10 结果单列，未计入无 Skill 的 TV01–TV05。各任务报告记录了原始提示词、Run/Thread、Manifest、API 参数和次数、Dataset、计算、结果核对、Provider 用量、异常及边界。

## Public Skill

- 源文件：[historical_inventory/SKILL.md](../../../wd_agent/skills/historical_inventory/SKILL.md)
- Odoo Knowledge Catalog：公共 Skill `skill.historical_inventory_query_analysis`，Document 306，Published Version 341，v1；内容 SHA-256 `259c844bc6e718242b263525cc9cef328b5b3b303a8a4b3e41cdbaa376e11a0c`。
- Skill 通过 Markdown 说明精确产品直接分类解析、按“分类×日期”调用标准 API、库存事实和时区口径、跨类/跨日及缺失侧计算、单位与去重、完整 Dataset 在本地 Workspace 处理、List View/Excel 交付和故障限制。
- Skill 关联既有 `mapping.product`、`mapping.stock`；运行 Manifest 确认这些 Mapping 和 Skill v1 实际交给 Runtime。Skill 不授予 API 权限；Registry 启用状态及 Dispatcher 实时权限检查仍是唯一执行授权依据。

## 有/无 Skill 对照

原始无 Skill 指标来自 TV01–TV05 既有报告；Skill 任务为本次 Ubuntu 非生产实例上、API 定义与 8070 实例对齐后的五个最终 Run。两个环境/Run 间 Provider 采样有变化，不能把所有差异归因于 Skill。

| 配对 | 无 Skill | Skill v1 | 观察 |
|---|---|---|---|
| TV02 → TV06（完全相同提示词） | FAIL；3 Responses / 2 Functions；18,047 ms；USD 0.00063061 | PASS；8 / 7；51,965 ms；成本不可核实 | Skill 让 Agent 使用产品直接 `categ_id` 完成分类解析和 API 查询；输入从 11,326 增至 58,418 tokens，耗时增加。业务结果由失败变成功，代价是更多上下文/调用。 |
| TV03 → TV07（同提示词） | PASS；8 / 8；43,653 ms；USD 0.002245825 | PASS；6 / 6；30,146 ms；成本不可核实 | 同为 56 组正确结果。Skill Run 少 2 Responses/Functions，快 13.5 秒，输入多 3,089 tokens。 |
| TV04 → TV08 | 原始 INCOMPLETE；10 / 10；56,504 ms；USD 0.00350393 | 补充实例 PASS；5 / 5；30,047 ms | 日期数据集不同；TV08 专门选择存在单侧键的 10/29–10/30，不能作严格成对比较。 |
| TV05 → TV09（同提示词） | PASS；7 / 8；43,138 ms；USD 0.00231568 | PASS；11 / 11；117,903 ms；成本不可核实 | 结果均正确；TV09 比 TV05 多 4 Responses/3 Functions，耗时更长且出现重试，没有观察到业务正确性提升。 |
| TV01 → TV10（同提示词） | PASS；3 / 2；15,848 ms；USD 0.00095528 | PASS；3 / 2；13,122 ms；成本不可核实 | 同为 2 行和一个 List View，调用次数相同。Skill Run 输入多 6,850 tokens；没有观察到额外结果收益。 |

### 五个最终 Skill Run 的 Provider 总用量

合计 33 Responses、31 Function Calls；258,437 input（其中 cached 231,857）、11,145 output、5,485 reasoning tokens；Run 耗时总和 243,183 ms。所有五个 Run 在 Usage Ledger 中 `cost_status=partial`，`gpt-6-luna` 没有可用费率记录，known subtotal 为 0 仅表示没有可计价项。**实际 USD 成本无法确认；本报告不以 0 报价，也不伪造 Skill 成本对比。**

前置试跑/对齐期间另有 6 个真实 Provider Runs（Thread 23402–23407），包含权限未配好时的拒绝 Run、API 描述/Schema 对齐前的 TV06–TV10 试跑；这些没有作为最终验收结果，但产生的 Token 仍应计入本轮用量：71 Responses、67 Functions，532,025 input（cached 478,803）、23,000 output、10,022 reasoning tokens，耗时总和 449,425 ms。两组合计 11 Runs。所有 11 Run 的费率状态均为 `partial`；本机证据不足以计算本轮 Provider 实际花费，也不能据此断言 USD 5 上限的金额核算已完成。试跑详情保留在验收库 Usage Ledger（Thread 23402–23407）。

## Worker、数据边界与缺陷记录

- Docker 的 Local Python Worker 环境受 Podman 执行限制。依用户授权切换到既有 Ubuntu 非生产验收实例，而非继续反复排查 Docker 特有限制；Worker 使用现有 rootless `/usr/bin/podman` 和 `localhost/wd-agent-worker:18.0.1.0.15`。TV07、TV08 一次脚本即成功；TV09 的一轮 transform 和首个生成脚本调用失败，后续本地 Worker 脚本成功。没有发现 Ubuntu Worker 启动/沙箱故障，无需改 Runtime 或新增计算平台。
- TV06–TV10 完整 API 明细留在本地 Workspace Dataset。Responses 获得的是 API Function 的受限结果引用/结构/行数/摘要；无 Hosted CI 上传，无完整库存明细外传。TV09 Excel 在 Odoo 本机生成并作为附件保存；List View 基于 Workspace Dataset。
- API 使用已对齐的 `stock.historical_inventory` Dataset 定义。历史算法、入参、业务记录均未改；没有针对单项任务添加 API/Function/报表硬编码，没有直接 SQL，也没有修改库存业务记录。
- 独立核对全过程使用 Odoo ORM；在读取 Dataset 行前先通过现有 Header 所有权、TTL、来源授权检查，再按当前管理员自有 Run 的范围读取。已发生的 Agent 只读 Access/Workspace 配置，沿用原数据库和容器，没有新建数据库或测试环境。
- Skill 辅助是业务指导，不替代 API 注册启用授权和 Odoo 原生权限。完整数据集可留在 Workspace，不等于被提交到外部模型。

## 验收实例与服务

实际运行环境：Ubuntu `3.79.7.8` 非生产 Odoo `8091`，数据库 `odoo18e_llm`，`wd_agent 18.0.1.0.53`。Run 由已部署 Odoo 的真实 `wd.agent.runtime.run_turn` 执行，运行用户为验收 Administrator（uid 2），而非 Mock Provider；Thread、Message、Manifest、Run、Workspace 资源和附件由 ORM 持久化。8091 返回 HTTP 200。正式/生产端口 `8069`（数据库 ginlong）只做健康检查，未操作；返回 HTTP 200。原 Docker `8070` 实例未停止，容器仍为 Up，返回 HTTP 200。

用于 Administrator 人工验收的本地入口：`http://127.0.0.1:18091/web/login`，转发到 `3.79.7.8:8091`、数据库 `odoo18e_llm`。建立本地转发后使用 `ssh -N -L 18091:127.0.0.1:8091 ubuntu@3.79.7.8`；转发无需任何远端配置修改。验收可从 Agent 页面检查 Thread 23408–23412 及 TV09 附件。没有代填密码，也没有用浏览器提交任务；本次 Runtime 由 Odoo Shell/ORM 入口调用，真实浏览器 UI 检查留给 Administrator 人工验收。Codex 临时 SSH 转发已结束，用户可在验收时自行建立。此项仍需人工确认，未经确认不关闭 TV-BAPI-01。

## 2026-12-20 最终补充验收与成本对账

以下是后续补充，不改写上文 2026-12-19 当时的费用缺失状态，也不替代或删除任何历史报告。完整证据见：

- [TV07 Auto 模式验证](TV07-Auto-Skill-Validation-Report-20261220.md)
- [TV09 双 Thread 可重复性验证](TV09-Reproducibility-Validation-Report-20261220.md)
- [TV10 API 禁用及恢复授权验证](TV10-API-Authorization-Supplemental-Validation-Report-20261220.md)
- [Provider 费率与 Run 成本对账](TV-BAPI-01-Provider-Cost-Reconciliation-Report-20261220.md)
- [TV-BAPI-01 最终补充验收报告](TV-BAPI-01-Final-Supplemental-Acceptance-Report-20261220.md)

TV07 Auto Manifest 自动选择公共历史库存 Skill v1 并完成两分类 56 组汇总；TV09 两个不同 Thread 使用相同任务和 Skill，分别得到完全相同的 2 条明细、2 组汇总及有效 Excel/List View；TV10 禁用时 Skill 保持 Published 但 API Function 不暴露，Agent 明确拒绝且没有返回伪造库存数据，重新启用后 2 行 Dataset 查询恢复。各项细节及 Worker 重试/核对脚本更正均记录在独立报告。

Provider 费率已用 Odoo ORM 写入 Ubuntu 验收库，并通过既有不可变快照补算历史缺价 Response。Ubuntu 16 个真实 Run（含六个准备/对齐 Run）共 USD 0.034180715，全部最新成本状态 `complete`；原 TV01–TV05 报告已记成本共 USD 0.009651325。全部既有及新增 Run 合计 **USD 0.043832040**，已批准 USD 5 预算余 **USD 4.956167960**。费率来源及逐 Run 金额见对账报告。

本次补充不改变 TV02 原始 FAIL 和 TV04 原始 INCOMPLETE；TV04 单侧键补充仍仅代表该分项 PASS。TV-BAPI-01 仍等待 Administrator 人工 UI 验收，不在本次关闭。

## 2026-12-20 Administrator 人工验收关闭记录

Administrator 已确认人工验收通过。TV-BAPI-01 于 2026-12-20 正式关闭。TV02 原始无 Skill FAIL 与 TV04 原始 INCOMPLETE 及其后续补充结果均按原始证据保留；关闭不表示这两项原始状态被改写，也不构成生产部署批准。最终状态及成本见 [最终补充验收报告](TV-BAPI-01-Final-Supplemental-Acceptance-Report-20261220.md)。
