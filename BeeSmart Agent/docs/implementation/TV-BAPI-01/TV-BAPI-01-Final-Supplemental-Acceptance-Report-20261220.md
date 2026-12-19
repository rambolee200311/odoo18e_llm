# TV-BAPI-01 最终补充验收报告

日期：2026-12-20（Asia/Shanghai）  
状态：**Administrator 人工验收通过；TV-BAPI-01 已关闭（2026-12-20）。**

原有实施报告、TV01–TV10 报告及历史失败记录均保留。没有重跑已通过的 TV01、TV03、TV05、TV08、既有 TV10 标准查询；没有修改历史库存算法、API 入参、Skill 业务规则或业务源码。

## 本轮新增结果

| 补充项 | 结果 | 报告 |
|---|---|---|
| TV07 Auto Knowledge 自动选 Skill 并跨分类汇总 | PASS；Auto Manifest 命中历史库存 Skill，两个分类 675 行来源，经筛选汇总为 56 组，独立核对 0 差异 | [TV07 Auto 报告](TV07-Auto-Skill-Validation-Report-20261220.md) |
| TV09 双独立 Thread 可重复性 | PASS；相同任务/Skill，两次来源与 2 明细、2 汇总完全一致；List View 和 Excel 均有效 | [TV09 重复性报告](TV09-Reproducibility-Validation-Report-20261220.md) |
| TV10 禁用 API 授权边界与恢复 | PASS；禁用时 Skill 仍 Published、API Function 不暴露，模型明确拒绝且无数据/无伪造；重新启用后正常 API 和 Dataset 恢复 | [TV10 授权补充报告](TV10-API-Authorization-Supplemental-Validation-Report-20261220.md) |
| Provider 费率及所有 Run 成本 | PASS；补齐官方标准费率并补算历史快照，验收机 16 Runs、95 Responses 全部计价完整 | [Provider 成本对账](TV-BAPI-01-Provider-Cost-Reconciliation-Report-20261220.md) |

TV09 第二个 Thread 中两次 Worker 脚本失败，之后重试成功；错误与重试已保留在独立报告。TV09 的独立核对器最初误选明细集合作为汇总集，修正核对条件后两个 TV09 结果均为零差异；没有业务结果缺陷。

## 当前总验收矩阵

| 任务 | 当前记录状态 |
|---|---|
| TV01 | 原 PASS 保留 |
| TV02 | 原始无 Skill FAIL 保留 |
| TV03 | 原 PASS 保留 |
| TV04 | 原始 INCOMPLETE 保留；单侧数据补充项 PASS，不覆盖原状态 |
| TV05 | 原 PASS 保留 |
| TV06 | Skill 引导 PASS 保留 |
| TV07 | Manual PASS 保留；本次 Auto 模式补充 PASS |
| TV08 | 单侧记录缺失侧补零 PASS 保留 |
| TV09 | 原 Task PASS 保留；本次双 Thread 可重复性补充 PASS |
| TV10 | 原标准查询 PASS 保留；本次禁用拒绝及重新启用恢复 PASS |

因此，TV02 FAIL 和 TV04 原始 INCOMPLETE 仍是完整 TV 验收结论中的未通过/未完成项；本报告不把“补充项目完成”表述成五项或十项全部 PASS。

## 费率与预算

Ubuntu Usage Ledger 中 16 个真实 Run（包括此前 6 个准备/对齐 Run）共 USD 0.034180715，均已 `cost_status=complete`。原 TV01–TV05 已记录成本 USD 0.009651325。本轮涉及全部既有及新增验收 Run 的累计成本为 **USD 0.043832040**；此前批准 USD 5 后余 **USD 4.956167960**。费率来源、公式、Run 粒度金额见 Provider 对账报告。

## 环境、边界及人工验收

- 目标环境：Ubuntu `3.79.7.8:8091`，非生产数据库 `odoo18e_llm`，本轮 HTTP 登录页检查返回 200。
- 历史库存 API 最终状态 `enabled=True`、注册状态 `registered`；Public Skill 仍为 Active/Published v1。
- 没有访问或修改生产端口/数据库，没有直接 SQL，没有修改正式库存业务记录，没有新建容器、数据库或测试环境。
- TV07、TV09、TV10 Run 由 Odoo Shell/ORM 以 Administrator uid 2 调用真实 Runtime；本轮没有代 Administrator 登录浏览器或代替人工 UI 验收。
- Codex 建立的 SSH 会话已结束，没有保留远程隧道。人工验收可在本地执行 `ssh -N -L 18091:127.0.0.1:8091 ubuntu@3.79.7.8`，浏览器访问 `http://127.0.0.1:18091/web/login`，数据库 `odoo18e_llm`。8070 Docker 开发服务本轮未操作。

Administrator 已确认人工验收通过。TV-BAPI-01 于 2026-12-20 关闭；本次关闭不改变 TV02 原始 FAIL 与 TV04 原始 INCOMPLETE 的历史记录，也不授权生产部署。
