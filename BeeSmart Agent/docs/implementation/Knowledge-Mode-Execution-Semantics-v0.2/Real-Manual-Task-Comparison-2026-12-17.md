# Knowledge Mode 执行语义优化 v0.2 — 三次真实 Manual 任务对比

**日期：** 2026-12-17（UI：Asia/Shanghai；日志时间转换为 Asia/Shanghai）  
**环境：** 本地非生产 Odoo 8070，数据库 `odoo18e_llm`  
**模型：** `gpt-6-luna`  
**用户：** TV-PRIVATE-SKILL-A，用户 ID `1344`  
**输入：** 原始 TV01 提示词；三个独立新 Thread，各仅提交一次。没有人工纠正、额外用户消息或重试。

> 本报告保留失败的 Function 调用。Responses 在同一用户任务内继续调用工具属于该 Run 的调用链，不是重新提交任务。

## 固定条件和知识证据

Private Skill：`出库订单与关联仓库单查询`，知识文档 ID `2027`，私有 Skill 编码 `private.skill.1344.dea45aa4d1c34cf6b9cf22b87c0c5018`，已发布版本 `v1`（版本记录 ID `2133`）。版本正文 SHA256：

```text
03073cbec2f496b25184a57d50cda9fd917a0ab625f32885f7739dde75d0297f
```

三个 Thread 均为 Manual，且只选该 Private Skill。Runtime Manifest 均记录其来源为 `manual`、版本为 `1`。Skill 关联的 `skill.outbound_order` 及 `mapping.outbound_order`、`mapping.project`、`mapping.stock` 被作为参考知识加载。没有额外手选 Public Skill。

三次任务的 Knowledge block SHA256 完全相同：

```text
77a03475dee9c83837f91afb91415b3a5dff92b416c89ae1d320e14728943f74
```

三次 Responses Instructions SHA256 完全相同：

```text
a92b227ce091dffc41a6b917f52b28542e3863e9619ff85fdf1ffbb715d71461
```

各 Thread 的整体 Manifest Hash 因 Thread/运行证据不同而不同，分别记录于下表。三次的模型、用户、Skill 版本、Knowledge block、Instructions 和提示词相同。

原始提示词：

> 请列出项目名称包含 Hoymiles、订单日期为 2026 年 9 月的出库订单，生成可打开的列表视图，包含订单号、订单日期、Reference、关联出库单号和出库日期。

## 结果摘要

| 运行 | Thread / Message / Run | 本地时间 | Action | 模型与调用数 | 结果 |
|---|---|---|---|---|---|
| 1 | `41598 / 1873 / 6f39ffb3d90c447ca3ce45cad0dc3046` | 11:13:57–11:15:27 | [Action 1504](http://127.0.0.1:8070/odoo/action-1504) | 10 Responses，11 Function calls | 完成，174 行；每行一张关联仓库单 |
| 2 | `41599 / 1875 / a1b83990a860423da321c21d0a26db18` | 11:16:07–11:16:45 | [Action 1505](http://127.0.0.1:8070/odoo/action-1505) | 5 Responses，4 Function calls | 完成，174 行；每行一张关联仓库单 |
| 3 | `41600 / 1877 / 881874afd2c5448db1c1474ab318f841` | 11:17:16–11:18:14 | [Action 1506](http://127.0.0.1:8070/odoo/action-1506) | 6 Responses，5 Function calls | 完成，174 行；每行一张关联仓库单 |

三个 UI Action 均实际打开并显示 174 行分页结果及订单号、订单日期、Reference、关联仓库单号、仓库单完成时间和作业类型列。Action 1506 的浏览器记录已核实页面标题、`1–80 / 174` 分页及表格内容。

三次最终回复均明确采用 `stock.picking` 与 `outbound_order_id` 关联路径，结果粒度为每张关联仓库单一行；保留所有作业类型（包括 internal），并说明 `date_done` 是仓库单完成时间，不等同于订单上的 `o_date`。该执行模式与用户指定 Skill 的关系路径和粒度要求一致。

## 完整 Responses 与 Function 调用链

以下列出每一条 Provider Response ID 及其中返回的 Function Call ID、名称和结果。除表中标明失败的调用外，其余 Function 调用均完成。

### Thread 41598 / Run `6f39ffb3d90c447ca3ce45cad0dc3046`

Manifest SHA256：`1d51f7e75fbdbfddb02bfc3ebc8ee3129f06f04946c87c686082a0ea29873208`

| Response 序号 | Response ID | Function calls（按返回顺序） |
|---:|---|---|
| 1 | `resp_03b91c5094f47503006b235379f23481979cbc3c8a6e367e9f` | `call_r3ypG872gLbMOCHAeMzgqiZ4` describe_model ✓；`call_6iqjCGLbiVifY0DgjT2Jko8Z` describe_model ✓ |
| 2 | `resp_03b91c5094f47503006b235382a6b081979b013fe6395dae28` | `call_JCx6XkpkL1bIospB8TOTyfun` search_records — 失败；错误细节未能从结构化事件进一步确认 |
| 3 | `resp_03b91c5094f47503006b23538978ac8197b5f953ef17952bc6` | `call_G46gMWEdhY6gR7oc2twQ3vDG` search_records ✓ |
| 4 | `resp_03b91c5094f47503006b23538f3aec819796fa4c5e76ea6209` | `call_5T748UoyW6flnIY6qvXWs5we` search_records ✓ |
| 5 | `resp_03b91c5094f47503006b23539565d8819782bf91b67c44491b` | `call_R5ltBDkcuga8obR99tHCbLEV` search_records ✓；`call_k2wHISZy2EJT7V9Vtyb2dbc7` search_records — `invalid_domain_or_order` |
| 6 | `resp_03b91c5094f47503006b2353a2af688197913a6c90267c35a3` | `call_VL3BJBPk5TS8PdeEAPylKpdb` search_records ✓ |
| 7 | `resp_03b91c5094f47503006b2353a8dfa4819795d12881624b2895` | `call_i4AXdykFHMCHISV1zoMp4MD1` execute_local_script — `script_sandbox_unavailable` |
| 8 | `resp_03b91c5094f47503006b2353b524788197b0122156a72dd9aa` | `call_mVew5GKq3Ai639SEoY0THgcP` search_records ✓ |
| 9 | `resp_03b91c5094f47503006b2353c05d9c8197b97e2c6d4f454ebc` | `call_OkvKvceYnwY1xi3vwFCfZRtS` create_dataset_view ✓，生成 Action 1504 |
| 10 | `resp_03b91c5094f47503006b2353c6700c819796ca637b69565e4a` | 最终文本响应 ✓ |

### Thread 41599 / Run `a1b83990a860423da321c21d0a26db18`

Manifest SHA256：`f22722ee1b98ed08f2f1412699944d18e0a415ad230d870b4fe9a940d603ad2e`

| Response 序号 | Response ID | Function calls（按返回顺序） |
|---:|---|---|
| 1 | `resp_03bc5c95a061352f006b2353fae6dc81979543610a0cab6328` | `call_4Y6N9N0Ze8lxiXI6oyubdfHg` search_records — `invalid_domain_or_order` |
| 2 | `resp_03bc5c95a061352f006b23540607848197950b6695a32f025f` | `call_9jw0zEiEelnEn5G7OxCx1qYI` describe_model ✓ |
| 3 | `resp_03bc5c95a061352f006b23540a60648197baf9e7e2d29b6c65` | `call_HhwjELJ4Qw0UivGQMwYk6Wp0` search_records ✓ |
| 4 | `resp_03bc5c95a061352f006b23541186bc819787bb94acd74ccc0a` | `call_GVVjkNDF5V9k6Is4FSxm6Wm1` create_dataset_view ✓，生成 Action 1505 |
| 5 | `resp_03bc5c95a061352f006b23541783c88197bf984cf339782e5d` | 最终文本响应 ✓ |

### Thread 41600 / Run `881874afd2c5448db1c1474ab318f841`

Manifest SHA256：`58f4323241fe5c2adadfbf417eedb5da1f2853f6dc874eec4e2661854225515b`

| Response 序号 | Response ID | Function calls（按返回顺序） |
|---:|---|---|
| 1 | `resp_0a802469b634ef7d006b2354430b548193a88467be2a8e45aa` | `call_np0cIp2g5TINsd4oYU78kyqo` search_records — `invalid_domain_or_order` |
| 2 | `resp_0a802469b634ef7d006b23544f48b481939e20669360bce2ef` | `call_1Tzld9W7Hg1UCHsPFhWoJbDx` describe_model ✓ |
| 3 | `resp_0a802469b634ef7d006b235459162881938f059c17909f8181` | `call_2mTroLbV1vnXBshpMESPr9l3` describe_model ✓ |
| 4 | `resp_0a802469b634ef7d006b23545ec8c48193a87106a2a6843e7f` | `call_xJiEFuWAgYCZkVRdvD0QNIFb` search_records ✓ |
| 5 | `resp_0a802469b634ef7d006b2354656b6c8193b3dfdada5461060c` | `call_2nAINGNrR2L0iZGzdxJrGLfF` create_dataset_view ✓，生成 Action 1506 |
| 6 | `resp_0a802469b634ef7d006b23546b56388193ac4462ccb13f34a0` | 最终文本响应 ✓ |

## Usage、成本与时延

Usage 来自本地 BeeSmart Usage 记录及已完成 Responses 的实际 Provider 返回值。费用是本地价格快照核算，不是 OpenAI 账单或 Provider 对账结果。

| Run | Responses | Function calls | Input tokens | Cached input | Output tokens | 执行时间 | 本地已知成本（USD） |
|---|---:|---:|---:|---:|---:|---:|---:|
| `6f39ffb3…` | 10 | 11 | 212,628 | 187,210 | 5,736 | 90.026 秒 | 0.007916600 |
| `a1b83990…` | 5 | 4 | 92,362 | 89,813 | 2,119 | 37.783 秒 | 0.002275880 |
| `881874af…` | 6 | 5 | 110,671 | 108,180 | 1,942 | 57.621 秒 | 0.002363725 |
| **合计** | **21** | **20** | **415,661** | **375,203** | **9,797** | **185.430 秒** | **0.012556205** |

三次均有最终 Usage，响应状态完成；账本没有标记待核实费用。未记录 Hosted Code Interpreter 调用。第一次有一次 `execute_local_script` Function 失败，不能把它记作成功 CI 执行。

## 对比结论与限制

- 三次相同的执行指导正文和 Instructions Hash、Manifest 中相同的手选 Private Skill v1、LLM 最终采用 `stock.picking.outbound_order_id` 路径，以及三个可打开的 Dataset List View，构成用户指定 Skill 执行语义生效的直接证据。
- 第一次运行更长，发生更多 Function 调用，并有 `search_records`、`execute_local_script` 失败；之后仍在同一任务中查询并建立视图。第二、三次各出现一次 `invalid_domain_or_order`，随后在同一任务内继续成功。这些原始失败均保留；没有用户侧自动重试或人工纠正。
- 首次路径中的临时 Python Worker 不可用仍是该任务内部失败证据；该问题不属于本次 Knowledge Mode 改动，也未在本次修复。
- 本报告不判定业务数据是否正确，也不把 174 个仓库单等同于 174 张订单。业务口径和最终结果由用户验收。
