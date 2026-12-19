# TV04 补充验证 — 单侧库存记录补零

日期：2026-12-19  
结论：**PASS（仅限本报告所述真实单侧记录及 61 个比较组）**

## 执行实例

复用 TV08 Skill 引导 Run `0ff951cf01c54317bf55f9c9eb2d3270`，没有为 TV04 再额外提交一次重复任务。提示词要求比较产品 CF0011、CF0012、CF0019 在 2026-10-29 和 2026-10-30 日终的库存，并明确仅一侧存在的记录另一侧按零计算。因而选取的两个日期与原 TV04 不同，是为找到真实存在的单侧库存记录；原 TV04 的 INCOMPLETE 记录保持不变。

- 当前用户时区：Europe/Amsterdam；分类：`All / SUNRISE`。
- API `stock.historical_inventory` 每个日期调用一次，参数分别为 `2026-10-29` 和 `2026-10-30`。来源 Dataset 分别 678、669 行，明细留在 Ubuntu 本地 Workspace。
- Agent 在 Worker 中按产品、货位、计量单位对齐两期数据并生成 61 个比较组及 List View Action 1225。
- 实际单侧键：CF0012 / `SPN/Stock/LOODS11/F07/S60/03` / CARTON；2026-10-29 数量 21，2026-10-30 无记录，按零参与计算后期末为 0，净变化为 -21。

## 独立核对

通过 Odoo ORM，在验证每个 Dataset Header 的 Owner、TTL 和当前业务 API 数据范围授权后，读取本次完整来源 Dataset 并独立重算。对用户要求的 CF0011、CF0012、CF0019，得到 61 个键，与派生 Dataset 的 61 行逐项对比：**61/61 相符，0 个不匹配**；其中 1 个实际单侧键触发缺失侧补零。净变化解释为时点库存余额之差，没有解释为实际出入库量。未修改库存业务记录，也没有把完整明细发送给 Provider 或 Hosted CI。

## 运行数据

Run `0ff951cf01c54317bf55f9c9eb2d3270`，Thread 23410，模型 `gpt-6-luna`；5 Responses、5 Function Calls、39,241 input / 34,859 cached input / 2,482 output / 1,238 reasoning tokens，30,047 ms。Worker 在一个 `execute_local_script` 调用内完成。费用账本为 `partial`；验收数据库没有该模型的有效费率记录，因此金额不可确认，`0` 的 known subtotal 不代表免费。

### 与原 TV04 的关系

原 TV04（2026-10-31 与 2026-11-11）仍为 INCOMPLETE：其 60 个比较组的余额差额核对正确，但真实样本没有单侧键。本补充只关闭“真实缺失侧按零计算”这一分项，不改写原报告，也不据此声称原 TV04 的整项自主验证通过。
