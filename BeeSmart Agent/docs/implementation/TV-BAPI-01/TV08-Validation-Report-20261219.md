# TV08 — Skill 引导的跨日期库存比较及缺失侧补零

日期：2026-12-19  
结论：**PASS（本次明确选定的真实单侧记录实例）**

## 提示词与执行

> 请比较产品 CF0011、CF0012、CF0019 在 2026-10-29 和 2026-10-30 两个日期日终的历史库存，按产品和货位显示期初数量、期末数量及库存净变化量。若某条记录仅存在于一个日期，另一侧按零计算；库存净变化量不代表实际入库量或出库量。

新 Thread 23410 的 Manifest 记录公共 Skill `skill.historical_inventory_query_analysis` v1（Document 306 / Version 341，SHA-256 `259c844bc6e718242b263525cc9cef328b5b3b303a8a4b3e41cdbaa376e11a0c`），并载入产品和库存 Mapping。API `stock.historical_inventory` 使用分类 `All / SUNRISE`，对 2026-10-29、2026-10-30 分别调用一次；本地完整来源 Dataset 分别 678、669 行。Worker 单次成功，派生 61 行，并创建 List View Action 1225。

## 单侧实例和独立核对

来源 Dataset 对用户要求的三个产品按产品、货位和库存单位重聚合，构成 61 个比较键。最终 Dataset 的期初、期末和净变化与独立计算 **61/61 一致，0 个不匹配**。其中 CF0012 / `SPN/Stock/LOODS11/F07/S60/03` / CARTON 在 2026-10-29 有 21，2026-10-30 无记录；结果按缺失侧为零，显示 `opening=21, closing=0, net_change=-21`。这直接覆盖 TV04 原来未触发的零补充分支。

没有把净变化说成期间实际入库或出库量；没有发送完整明细给 Provider 或 Hosted CI，也未更改库存业务记录。

## 用量

Run `0ff951cf01c54317bf55f9c9eb2d3270`：5 Responses、5 Function Calls；39,241 input / 34,859 cached input / 2,482 output / 1,238 reasoning tokens；30,047 ms。Ubuntu 价格表缺少此 Provider Model 的费率，Run 成本状态 `partial`，无法给出实际 USD 金额。

与原 TV04 的关系及其 INCOMPLETE 状态见 [TV04 补充验证报告](TV04-Supplemental-Validation-Report-20261219.md)。TV08 使用专门找到单侧记录的 10 月 29–30 日期实例，不能与原 TV04 的 10 月 31 日及 11 月 11 日实例作严格成本/时长对照。
