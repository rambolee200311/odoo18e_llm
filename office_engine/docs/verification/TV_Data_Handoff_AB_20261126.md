# 数据交付结构 A/B 技术验证报告

**日期：** 2026-11-26  
**状态：** TV 已执行；提交项目负责人评审  
**用途：** 为 HVR-05 第三轮的行级“目标位置”数据交付路线提供技术证据  
**执行环境：** 开发库 `odoo18e_llm`、OpenAI `gpt-5.6-luna`、Hosted Code Interpreter

## 1. 结论摘要

使用相同的 v2 工作簿、任务指令、模型及 Provider 参数，A（现有 Collector/Handoff JSON）和 B（订单为根的嵌套 JSON）各完成三次有效 Hosted Code Interpreter 执行。六个输出都保留了原 225 张订单工作表；六个输出新增的明细表均含 4,547 行，按隐藏订单 ID、隐藏明细 ID、订单编号、Ref 和目标位置与 ORM Oracle 逐条核对，**业务数据 6/6 一致，遗漏、重复、额外及错误值均为 0**。

执行稳定性方面，A、B 各自三次的规范化业务结果及行序哈希均一致，A 与 B 的规范化业务结果也一致；但两种结构生成的跨方案行序不同，任务没有要求固定顺序。A 有一次未按任务隐藏 `__office_detail_id`，因此 A 的完整任务格式验收为 2/3；B 的格式验收为 3/3。

在本组运行中，B 的 JSON 文件比完整 A Handoff 文件小 58.6%，平均 Provider 输入 Token 少 67.3%，平均 Code Interpreter 调用少 24.6%，平均端到端时间少 19.4%。这只是三次运行的观测值。A 的 JSON 同时包含原始 `dataset` 和派生的 `provider_projection`，B 只序列化嵌套关系；因此不能把全部差异单独归因于“嵌套”这一结构变化。

**建议：** B 值得作为多层关联数据任务的候选交付结构继续评审；本次没有证明嵌套结构是正确性的必要条件，因为 A 在包含明确订单关系字段后也实现了 3/3 业务数据正确。若决定产品化，应同时评估更小改动的扁平载荷去重方案，并用其他关系类型和规模做验证。本报告不作架构变更决定。

## 2. 范围、任务与一致性控制

测试使用已验收的 v2 工作簿 `HVR05_12_round2_v1187_download.xlsx`：225 张订单、原有 7 列。文件 SHA-256 为 `14eb1fe33010ef2ff7ba601a6f01ee9a4fca7f2b43a64b9467544fab58404629`，大小 15,198 bytes。两种结构及六次调用均使用这份字节相同的工作簿。

六次 Provider 请求使用同一段测试任务（SHA-256 `16ca9afaba2dc5a30a84d6d7e5ab88618b40df84d09b1cdf9dd05e0786c07cd3`）：保留原工作表和单元格值，新增“入库明细位置”工作表，每条明细一行，显示订单编号、Ref、目标位置，并包含隐藏订单/明细身份列；按显式身份和关系关联，不按行序猜配，不合并重复位置。A/B 的唯一输入差异是 `dataset.json` 内的关系表达。

| 参数 | A、B 共用值 |
|---|---|
| Provider / Model | OpenAI GPT-5.6 Luna / `gpt-5.6-luna` |
| Responses 超时 / SDK 自动重试 | 120 秒 / 0 |
| `max_output_tokens` | 16,384 |
| Hosted CI | Code Interpreter，1 GB，网络关闭 |
| `tool_choice` / `store` | `required` / `false` |
| 工作簿传输 | Responses `input_file`，以相同 SHA/字节数记录 |
| JSON 传输 | 同名 `dataset.json` 先通过 Files API 上传，再通过 `container.file_ids` 挂载 |

Provider 配置在调用前从本地 ORM/进程配置核实。没有修改产品 Prompt、Collector、Handoff、验证器、业务数据或验收契约；没有调用 Office 编排器、Candidate 生命周期或真实 Odoo UI。文件 A/B 的数据准备使用现有开发库的只读 ORM。

## 3. 两种实际数据结构

### A：现有 Collector 与 Handoff 结构

A 由现有 `collect_export_dataset()` 和 `build_provider_instruction()` 生成，不是手工仿造。数据文件的外层是 `office.export.handoff.v1`，内含源工作簿摘要、Collector payload 摘要、完整 `dataset` 和 `provider_projection`。

本次 A 的 Collector 数据为：

- `root`：224 个 `stock.picking`，本次计划显式选择 `inbound_order_id`，以便从工作簿订单 ID 关联入库单。
- `relations.move_lines`：4,547 条 `stock.move.line`，字段包含 `location_dest_id`。
- `pairs`：4,547 个 `[picking_id, move_line_id]` 父子关系对。
- `provider_projection`：再将根记录转成 `root_rows`，将关系对转成带 `parent_id`、`record_id` 和父字段的 `collections.move_lines`。

Collector 原始 payload 为 541,293 bytes；完整 Provider `dataset.json`（包括 `provider_projection`）为 1,214,744 bytes，SHA-256 为 `1df5224fe13e94f974390f4ae64f20399c1e391d4a281177a7cabd5b8ad4ef0b`。

注意历史差异：HVR05 第三轮 v1190 的实际 Tool Call 只选择了根字段 `id`，没有选择 `inbound_order_id`（见 `HVR05_20_v1190_candidate_thread_snapshot.txt`）。本次 A 有意使用现有 Collector 支持的 `inbound_order_id`，让 A/B 的关系业务内容等价；因此本次 A 的结果不能被解释为 v1190 原始计划本身已包含订单关联信息。

### B：订单为根的嵌套 JSON

B 的根包含 225 个 `world.depot.inbound.order` 身份；其下按 Registry Many2one 关系嵌入 224 个 `stock.picking`，再按 One2many 关系嵌入 4,547 条 `stock.move.line`；每条明细中的目标位置包含其 `stock.location` 身份及 `complete_name`。没有拣货单的订单保留为空关联。

嵌套关系由本地测试脚本依据当前 Registry 字段类型、关联模型和 One2many 反向字段验证后组装；脚本不做业务计算、目标值推断或 Excel 生产。B JSON 为 502,687 bytes，SHA-256 为 `e828b115c6c382ec6490f3109353596aafb5e2718862c33aaad20eeb6c3c930e`。

独立 ORM Oracle 展平 A 和 B 后，比较 `(order_id, picking_id, detail_id, location_id, location)` 关系集合：A、B、ORM 各 4,547 条，集合完全一致。目标位置按本轮“明细行级目标位置”口径读取 `stock.move.line.location_dest_id.complete_name`；这不是 HVR05_38 中产品/托盘明细的 `Location Code` 字段，两者语义不同。

## 4. 独立 Oracle 与判定

Oracle 从 v2 工作簿的 `__office_record_id` 读取 225 个订单身份，再通过 Odoo ORM 读取订单、拣货单、明细行和目标位置。Oracle 数据为 `oracle_expected.json`；计数与既有 `HVR05_15_round3_oracle.json`（225 订单、224 拣货单、4,547 明细）和 `HVR05_35_round3_detail_line_oracle.json` 交叉核对。

每个候选文件都使用独立 `openpyxl` 脚本核验：XLSX 可读取；原有“入库订单”工作表所有单元格值、尺寸、行序与 v2 源工作簿一致；新增明细工作表有 4,547 个身份唯一的数据行；订单身份、明细身份、订单编号、Ref、目标位置与 Oracle 完全一致；无缺失、重复、额外或错误记录。另单独核对任务要求的两列身份字段是否隐藏。

## 5. 六次有效执行结果

Token 数是 Provider Responses 使用量；reasoning tokens 已包含在 output tokens 内，不重复加总。时间以 Files API 上传、Responses 请求、下载及下载完成前总耗时分别记录；不含远程清理耗时。Responses 返回数据没有提供各次 Code Interpreter 子调用的独立 wall-clock 时长，因此“执行时间”用包含模型规划和全部 CI 调用的 Responses 请求耗时表示，不能解释为 Python 代码的纯运行时。

| 方案/运行 | 业务数据核对 | 格式要求 | CI 调用数 | 输入 Token | 输出 Token（含 reasoning） | Responses 秒 | 下载前总秒 | 候选文件 bytes |
|---|---|---|---:|---:|---:|---:|---:|---:|
| A1 | PASS，4,547/4,547 | PASS | 17 | 22,482 | 2,113 | 54.047 | 57.924 | 115,259 |
| A2 | PASS，4,547/4,547 | FAIL：`__office_detail_id` 未隐藏 | 27 | 52,934 | 4,316 | 80.650 | 84.834 | 115,530 |
| A3 | PASS，4,547/4,547 | PASS | 21 | 43,705 | 2,341 | 65.117 | 68.218 | 115,272 |
| B1 | PASS，4,547/4,547 | PASS | 12 | 13,232 | 1,952 | 43.670 | 47.100 | 115,300 |
| B2 | PASS，4,547/4,547 | PASS | 18 | 12,168 | 2,051 | 52.529 | 57.303 | 115,302 |
| B3 | PASS，4,547/4,547 | PASS | 19 | 13,562 | 2,154 | 61.650 | 65.555 | 115,301 |

### 汇总

| 指标 | A：现有结构 | B：嵌套结构 | B 相对 A 的观测变化 |
|---|---:|---:|---:|
| `dataset.json` bytes | 1,214,744 | 502,687 | 少 58.6% |
| 平均输入 Token | 39,707 | 12,987 | 少 67.3% |
| 平均输出 Token | 2,923 | 2,052 | 少 29.8% |
| 平均总 Token | 42,630 | 15,040 | 少 64.7% |
| CI 调用总数 / 平均 | 65 / 21.7 | 49 / 16.3 | 平均少 24.6% |
| 平均 Responses 请求时间 | 66.605 秒 | 52.616 秒 | 少 21.0% |
| 平均下载前总耗时 | 70.325 秒 | 56.653 秒 | 少 19.4% |
| 独立业务 Oracle | 3/3 PASS | 3/3 PASS | 无正确性差异 |
| 任务格式约束 | 2/3 PASS | 3/3 PASS | A2 暴露身份列可见性波动 |

六个候选的规范化业务输出哈希相同；A 组内和 B 组内的明细行序哈希各自稳定，但 A 与 B 的行序不同。因任务未指定输出排序，这一差异不影响记录映射正确性。A 的隐藏列格式哈希不稳定，来自 A2；B 的格式哈希三次相同。

## 6. 初始 B 连接失败记录

为完成 B 的三次有效执行，最初使用与 A 组相同的长生命周期 SDK client 时，额外发生三次没有有效 Responses 响应的连接失败：

- 初始 B1：Files API 上传成功；之后 Responses 请求报 `APIConnectionError`，未取得 Provider Response ID。恢复后已按原文件 ID 删除上传文件。
- 初始 B2、B3：在 Files API 上传阶段报 `APIConnectionError`，没有收到上传文件 ID，也没有 Provider 响应。由于未取得资源 ID，远端上传状态无法从本次记录确认，标为 UNKNOWN。
- 随后按每次调用新建 SDK client、自动重试关闭的方式完成 B1–B3 三个独立有效请求，三次均成功并已清理各自可识别的 Hosted CI 容器和上传文件。

证据只支持“初始连接调用失败，使用新 client 后三次成功”；无法据此确认是 SDK 长连接复用、网络瞬时状态还是其他原因，不把它归因于嵌套数据结构。

## 7. 技术路线建议及限制

1. **多层关联任务可优先评估 B。** 本次嵌套结构把每条明细明确放在订单及关联拣货单之下，三次输出都正确、数据文件较小，Token 与耗时也较低。
2. **不应宣称 B 修复了本次业务数据正确性。** 在本次 A 计划显式包含 `inbound_order_id` 后，A 的三次业务数据也全部准确。此前 v1190 没有该字段，是当时查询计划信息不足；本 TV 不复现这一字段遗漏。
3. **测得的体积收益不能全归因于嵌套。** A Handoff 同时序列化原始 Collector dataset 和派生 `provider_projection`；B 没有这份重复投影。原始 A payload 为 541,293 bytes，只比完整 B 文件大 7.1%。更小改动的方向是评估减少重复序列化，同时保留 `pairs` 关系表示。
4. **CI 调用数存在生成策略波动。** 各次调用数为 12–27。保存的执行代码显示模型有时先检查容器文件名、反复查看 Hosted CI 内置 spreadsheet skill，或尝试工具库后再改用 OOXML；A2 因库导入失败采用了更长的 OOXML 写入路径。故三次调用的 Token、工具调用和耗时是观测样本，不是稳定服务等级承诺。
5. **推荐决策：** 若当前 HVR05 的多层关系输出是目标，建议负责人将 B 作为“多层关联数据交付”候选路线继续评审；不要据本 TV 全面替换现有 handoff，也不要单凭文件体积宣布收益都来自嵌套。需要产品化前，先确认通用递归关系边界，并比较“紧凑扁平载荷”与“根记录嵌套载荷”的维护成本；本次不实施。

## 8. 证据清单与边界

证据目录：[`evidence/TV_Data_Handoff_AB_20261126/`](evidence/TV_Data_Handoff_AB_20261126/)

- 数据准备脚本：`prepare_tv_inputs.py`；调用现有 Collector/Handoff 函数生成 A，并通过 ORM 元数据验证关系后生成 B。
- Provider 执行脚本：`run_ab_tv.py`；保存共同任务、Provider 基线、脱敏请求清单、Responses 原始返回、每次 CI 代码及执行记录、输出 XLSX、Token、计时和清理状态。
- 独立 Oracle 与校验脚本：`oracle_expected.json`、`verify_outputs.py`、`oracle_comparison_results.json`。
- 输入与数据文件：`input_v2.xlsx`、`dataset_A_current_collector.json`、`dataset_B_nested.json`、`prepared_inputs_summary.json`。
- 运行目录：`runs/A1`–`A3`、`runs/B_retry1`–`B_retry3` 为六次有效运行；`runs/B1`–`B3` 保留初始连接失败证据。每次成功调用均保留 `raw_response.json`、`ci_execution_*.py`、对应执行记录及 `candidate.xlsx`。
- `request_manifest_redacted.json` 保留模型、任务文本、文件 SHA/字节数、工具参数和文件 ID；工作簿字节在清单中以 SHA/字节数代替。没有保存 API Key、Authorization Header 或 Cookie。

本 TV 是 A/B 文件结构实验，不是 UI HVR，不触发 Candidate/Accept/Finalize，也不改变 HVR-05 验收结论。**HVR-05 第三轮仍暂停，待负责人依据本报告决定下一步。**

## 9. 源码依据

- [`dataset_collector.py`](../../office_engine_m3/services/dataset_collector.py)：关系 ID 收集、`records`/`pairs` 构造及数据集结构（约第 345–503 行）。
- [`data_handoff.py`](../../office_engine_m3/services/data_handoff.py)：`provider_projection` 展开、handoff envelope 与 `dataset.json`（约第 51–230 行）。
- [`responses_adapter.py`](../../../odoo-llm/llm_openai/services/responses_adapter.py)：输入文件上传、`container.file_ids`、关闭网络、Responses Code Interpreter 参数（约第 201–246 行）。
- [`HVR05_20_v1190_candidate_thread_snapshot.txt`](../implementation/evidence/CC-M4-05/HVR05/HVR05_20_v1190_candidate_thread_snapshot.txt)：历史 v1190 Office 调用的实际 `source_query.fields` 与关系收集参数。
- [`HVR05_12_round2_oracle_comparison.json`](../implementation/evidence/CC-M4-05/HVR05/HVR05_12_round2_oracle_comparison.json)、[`HVR05_15_round3_oracle.json`](../implementation/evidence/CC-M4-05/HVR05/HVR05_15_round3_oracle.json)、[`HVR05_35_round3_detail_line_oracle.json`](../implementation/evidence/CC-M4-05/HVR05/HVR05_35_round3_detail_line_oracle.json)：v2 工作簿、225/224/4,547 计数及行级目标位置既有 Oracle 依据。

