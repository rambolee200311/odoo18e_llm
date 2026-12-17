# TV03A — Sunrise 项目库存尝试执行报告（历史失败保留）

## 执行范围

- 环境：AWS 测试主机 `3.79.7.8` 上的隔离克隆库 `cc02_hvr_20261216`；非生产。
- 模块：`wd_agent 18.0.1.0.45`；普通用户 CC04 TV User B（UID 1343），非系统管理员。
- 模型：`gpt-6-luna`；Knowledge Mode：Auto；API Base URL 未设置，SDK 使用默认地址。
- Thread / Message / Run：23402 / 286 / `54dd0378966d437c983abc6d46761a6b`。
- 任务原文：

> 请按产品编码和产品名称汇总 Sunrise 项目当前库存的现存数量与预留数量，并计算可用数量（现存数量减预留数量），生成一个可打开的列表视图。

## 结果与根因

Responses 和 Runtime Run 均完成，但没有完整 Dataset、汇总结果或 List View。不得将 `task_status=completed` 当作业务交付成功。

日志确认执行受权限前置条件阻断：

- `describe_model` 对 `stock.quant.package` 和 `world.depot.inbound.order.actual.pallet` 的读取被 Agent Object Access 拒绝，原因为 `no_agent_grant`。
- `search_records` 对 `stock.quant` 的一次查询触发当前用户 Odoo 搜索 `AccessError`。
- 后续 `search_records` 读取 `stock.quant.package.package_id` 再次因缺少 Agent Read grant 被拒绝。
- 最终没有创建 Dataset View。日志中的拒绝属于既有 ACL/Agent Read 前置条件，不构成 CC-02 代码缺陷证据。

这是用户后来将筛选目标从“Sunrise 项目”改成“产品分类包含 Sunrise”之前的原始项目范围失败记录，继续保留，不由后续任务覆盖。

## Responses、Usage 与调用链

7 个 Responses 均为 `completed`；Usage Ledger 记录 `complete`，模型为 `gpt-6-luna`。累计 Input 89,551、Cached Input 75,691、Output 1,691；Function 8 次、累计 Function 耗时 225 ms；Runtime 耗时 36,554 ms。Hosted CI 未启用，0 次调用、0 会话。

| Seq | Response ID | Input / Cached / Output | Response 耗时 ms | Function 调用及结果 |
|---:|---|---:|---:|---|
| 1 | `resp_092669d1d882bd95006b226f17a7948195a9c7f97d1f688531` | 11,822 / 0 / 215 | 5,980 | `call_x3Bvqth70cejJv48rh6taQSq` `describe_model`，25 ms，完成 |
| 2 | `resp_092669d1d882bd95006b226f1d1b1c8195991cab198f5c29dc` | 12,105 / 11,819 / 56 | 4,243 | `call_jtMEVG3bTPU2yN0OBeJ8m6fG` `search_records`，28 ms，完成 |
| 3 | `resp_092669d1d882bd95006b226f20aba881958838941702aa99f4` | 12,227 / 12,102 / 218 | 4,990 | `call_aN4trVs8YR5xBK759QlqbSoy` `describe_model`，11 ms，完成；`call_i4DcV1E5TWYRMOIHZeoy22sp` 和 `call_K28h8EW4xGlVVPQh1JTApx0s` `describe_model`，分别 2/1 ms，`object_agent_denied` |
| 4 | `resp_092669d1d882bd95006b226f25c5a08195a27ad405da7a5bd1` | 12,756 / 12,224 / 497 | 5,885 | `call_ms0Va7HAKBL5LU60GkEgQRCd` `search_records`，14 ms，`business_data_access_denied` |
| 5 | `resp_092669d1d882bd95006b226f2bb7808195b1700c957fa2d152` | 13,297 / 12,753 / 162 | 3,838 | `call_w8kkHgmln7QANfIhRdw99bwF` `search_records`，5 ms，`object_agent_denied` |
| 6 | `resp_092669d1d882bd95006b226f2fa1f48195933ebe5046982b2b` | 13,502 / 13,294 / 71 | 3,202 | `call_w7Rn1v3MtUX0W6QYo4Wmk1k4` `search_records`，135 ms，完成 |
| 7 | `resp_092669d1d882bd95006b226f3317a081958eadb750d2fd95af` | 13,842 / 13,499 / 472 | 5,657 | 最终答复，无 Function |

### 费用与边界

费用快照为 `partial`，gpt-6-luna 的输入、缓存、缓存写入和输出计价项为 `rate_missing`。Ledger 的已知小计 `0` 是“当前没有已知费用”的投影值，不是实际费用为零；不据此报告美元成本。没有联网核价或补价。完整脱敏事件可见 [AWS 补充 Runtime 证据](evidence/cc02-aws-hvr-runtime-events.jsonl)。
