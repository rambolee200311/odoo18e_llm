# TV03B — Sunrise 产品分类库存汇总执行报告

## 执行范围与提示词

- 环境：AWS 测试主机 `3.79.7.8` 上的隔离克隆库 `cc02_hvr_20261216`；非生产，不操作原有 8069/8091 实例。
- 模块：`wd_agent 18.0.1.0.45`；执行用户 CC04 TV User B（UID 1343），普通用户、非系统管理员。
- 模型：实际 Usage Ledger 记录 `gpt-6-luna`；Knowledge Mode：Auto；API Base URL 未设置，SDK 使用默认地址。
- Thread / Message / Run：23403 / 288 / `403bfc15ad014a739d1283bb701ec052`。
- 用户在原项目范围任务未交付后明确将提示词范围改为“产品分类含 Sunrise”。保留原项目范围失败报告 [TV03A](TV03A-AWS-Project-Association-Execution-Report.md)，本报告记录独立的新 Thread 与新任务，不覆盖旧结果。
- 实际提交文本：

> 请按产品分类名称包含 Sunrise 的库存，按产品编码和产品名称汇总现存数量与预留数量，并计算可用数量（现存数量减预留数量），生成一个可打开的列表视图。

## 结果

任务完成并实际打开只读 List View Action 1217，标题为“Sunrise 产品分类库存汇总”。执行日志显示匹配库存明细 1,317 行；完整 Dataset Header 675 的 `row_count` 为 1,317，Row 表实际持久化 1,317 行。Local Python 计算生成汇总 Dataset Header 676，`row_count` 与持久化结果行均为 218。

Action 1217 的 `res_model` 为 `wd.agent.result.row`，显式绑定 List View 3733 和 Search View 3734，domain 固定为 Header 676。两个 View 的模型均为 `wd.agent.result.row`，priority 为 9999。List View 架构明确设置 `create=false`、`edit=false`、`delete=false`。普通用户浏览器页面已打开并显示列表，无创建、编辑、删除入口；列为产品编码、产品名称、现存数量、预留数量、可用数量。结果范围没有再按仓库或库位筛选。

本报告确认系统完成了完整物化、Python 汇总、Dataset 创建和只读列表交付；不将模型生成的业务数值视为独立库存核对，也不替用户确认业务正确性。

## Responses、Function Calling 与调用链

5 个 Responses 均为 `completed`，Run 和 Usage 状态为 `completed` / `complete`。累计 Input 53,654、Cached Input 41,536、Output 2,346；Function 4 次、Usage Ledger 累计 Function 耗时 4,275 ms；Runtime 耗时 33,767 ms。Hosted CI 未启用，0 次调用、0 会话。实际 Linux Worker 使用隔离环境中已存在的 rootless Podman 镜像 `localhost/wd-agent-worker:18.0.1.0.41`。

| Seq | Response ID | Input / Cached / Output | Response 耗时 ms | Function 调用及结果 |
|---:|---|---:|---:|---|
| 1 | `resp_0b69ec4a27e5d600006b226fd0f5488196837a51300c755100` | 9,098 / 0 / 588 | 6,221 | `call_9y3Agy437eDL3EVo9PJmBWTr` `search_records`，2,852 ms，完成 |
| 2 | `resp_0b69ec4a27e5d600006b226fda0e2c8196926325b5df1452f3` | 9,936 / 9,095 / 634 | 6,520 | `call_gFHyFHjpyWU4PNaJ67NvafRs` `execute_local_script`，643 ms，第一次计算尝试返回 `script_execution_failed`；同一任务随后继续，读取源 Dataset 三页 |
| 3 | `resp_0b69ec4a27e5d600006b226fe14a548196afc5785070a21a7a` | 10,667 / 9,933 / 908 | 8,707 | `call_ygxc9Zp0LMGodtzeVTAyPKXS` `execute_local_script`，577 ms，重新生成的脚本完成计算并创建汇总 Dataset；读取源 Dataset 三页 |
| 4 | `resp_0b69ec4a27e5d600006b226feaa5988196a755aa3f480a574a` | 11,847 / 10,664 / 113 | 3,324 | `call_4K45U09x1LkeWSoKNoQUXrmL` `create_dataset_view`，201 ms，成功创建 Action 1217 |
| 5 | `resp_0b69ec4a27e5d600006b226fee3f94819693c958933cda644a` | 12,106 / 11,844 / 103 | 3,614 | 最终答复，无 Function |

第一次 `execute_local_script` 是一次任务内 Function 失败，未产生结果；同一 Thread 随后再次生成脚本并成功，最终交付。因此保留该失败事件，但任务没有被用户重跑或切换模型。

## 费用与成本边界

Usage cost status 为 `partial`，费用快照对 gpt-6-luna 所需输入/缓存写入/输出计价项标记 `rate_missing`。数据库已知小计为 `0` 仅代表没有可用价格，不代表实际费用为零。Hosted CI 未调用、无 Hosted CI 费用。没有采用估算价格，也没有声称核对 Provider 账单。

完整 Response/Function 事件、脱敏调用 ID、Usage 汇总及 rate 状态见 [AWS 补充 Runtime 证据](evidence/cc02-aws-hvr-runtime-events.jsonl)。浏览器及数据库只读检查记录见 [HVR UI 证据](evidence/hvr-agent-dataset-ui.md)。

## 结论

按用户修订后的“产品分类名称包含 Sunrise”提示词，技术链路完成：完整物化 → Local Python 分组计算 → 新 Dataset → 只读 Dataset List View。TV03 原项目筛选尝试的权限失败继续作为历史记录；分类筛选任务作为用户明确变更后的 TV03 执行结果。业务数值由用户最终验收。
