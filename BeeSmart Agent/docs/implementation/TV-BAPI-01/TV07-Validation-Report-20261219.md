# TV07 — Skill 引导的跨分类合并汇总

日期：2026-12-19  
结论：**PASS**

## 任务

> 请查询产品 EB2-GBB-18EU25、CF0011、CF0012 在 2026-11-11 日终的历史库存，按产品和货位汇总数量，并显示计量单位。

Thread 23409 使用 Manual 模式。Manifest 确认加载公共 Skill `skill.historical_inventory_query_analysis` v1（Version 341，SHA-256 `259c844bc6e718242b263525cc9cef328b5b3b303a8a4b3e41cdbaa376e11a0c`）及其关联的 `mapping.product`、`mapping.stock`。提示词不含 API 技术标识。

## 数据及计算核对

Agent 通过产品直接分类识别 `All / 7go` 和 `All / SUNRISE`，对日期 `2026-11-11` 各调用历史库存 API 一次，来源完整 Dataset 分别 2 行、673 行（共 675 行）。Worker 根据三个明确产品代码筛选 73 行，按产品、货位和库存单位汇总为 56 行，并创建只读 List View Action 1224。

独立 ORM 重算时明确使用提示词中的全部三个产品代码（含 `EB2-GBB-18EU25`），对两个来源 Dataset 筛选并按相同键汇总：预期 56 组、派生 Dataset 56 组，数值不匹配 0、额外组 0。不同库存单位没有混加；完整来源行留在本地。

## 运行数据及对照

Run `18bba826dda0482288c2cf35e75505c5`：6 Responses、6 Function Calls；44,270 input / 40,469 cached input / 1,837 output / 898 reasoning tokens；30,146 ms。Worker 在一个脚本调用内成功，Hosted CI 为 0。

原 TV03 使用同一业务提示且无 Skill，已 PASS，独立结果同为 56 组；TV07 也通过。TV07 比 TV03 少 2 次 Responses 和 2 次 Function Calls，输入 Token 多 3,089，响应时间少 13,507 ms；环境分别是本次 Ubuntu Worker 与原有 Docker 验收实例，且模型有非确定性，这些观测不能单独归因于 Skill。TV07 的费率缺失，成本无法与 TV03 作金额比较。

核对脚本最初的产品代码提取表达式漏掉了混合字母数字 SKU `EB2-GBB-18EU25`，产生了不完整的预期集合；检查提示词后修正验证集合并重新独立重算，最终对比结果为上述 56/56 全部匹配。此为核对脚本修正，不是 Agent 或 Worker 的业务结果缺陷。
