# M3 Hosted Code Interpreter JSON 文件交付 A/B 最小验证报告

**执行日期：** 2026-11-25（Asia/Shanghai）  
**结果：** A 失败；B 通过  
**范围：** 现有开发库只读 ORM 取数与两次真实 Responses / Hosted Code Interpreter 调用。未调用 Office Engine 的业务编排器、Collector handoff builder 或输出校验器；未执行 HVR；未写入 Odoo 业务记录或修改产品代码。

## 1. 数据范围与输入

经 Odoo ORM 在 `odoo18e_llm` 读取 228 条出库订单。按负责人刚确认的 `date` 字段筛选；运行时字段标签为 `Order Date`。Outbound Date (`o_date`) 与本次口径不同：此前 ORM 预检发现这些 228 条的 `o_date` 为空。

```text
project.name ilike 'Hoymiles'
project.name not ilike 'M4TV-20261117-7F2A'   # 排除已知合成测试项目
 date >= 2026-09-01
 date < 2026-10-01
order by id asc
```

输入 JSON：38,336 bytes，SHA-256 `a9e39584d0b67978e08ae00f9d95ed19b7bbe78bb1833b9f54f088eb59f36c19`。JSON 含同一批 228 条记录的五个输出字段：`billno`、`reference`、`delivery_street`、`delivery_city`、`delivery_zip`。`billno` 唯一。空值按空单元格处理。空白工作簿与 M3 当前静态载体字节一致：1,512 bytes，SHA-256 `8765c9813e9a3917b518b7cdbd933dde62ed0215e44e5088e42f7b0e5d40bde6`。

输出列顺序：`订单编号`、`Ref`、`收货地址`、`收货城市`、`收货邮编`。源字段标签分别为 BillNo、Reference、Delivery Street、Delivery City、Delivery Zip。

## 2. 相同 Provider 与请求参数

两次使用同一 ORM 配置的 Provider `OpenAI GPT-5.6 Luna`、模型 `gpt-5.6-luna`，并共用以下参数：

| 参数 | 值 |
|---|---:|
| Timeout | 120 秒 |
| SDK max retries | 0 |
| `max_output_tokens` | 16,384 |
| Code Interpreter memory | 1 GB |
| Network policy | disabled |
| `tool_choice` | required |
| `store` | false |

未读取或记录 Authorization/API key。请求证据保存的是 Responses SDK 实际请求参数，不含认证 Header。B 的 Files API 上传单独留存文件名、用途、SHA、字节数、file id 和请求 ID。

## 3. A：完整 JSON 放在 `input_text`，空白 XLSX 为 `input_file`

- **实际 Provider 请求：** `request_A.json`。完整 JSON 被嵌入 `input_text`；唯一的 `input_file` 是空白 `input.xlsx`。Code Interpreter 工具没有 `container.file_ids`。
- **实际响应：** `raw_response_A.json`；4 次 Code Interpreter 调用的代码分别见 `ci_execution_A_01.py` 至 `ci_execution_A_04.py`。Provider 返回的各 CI `outputs` 没有 stdout/log 负载；assistant 最终文本报告 0 条。
- **实际 CI 轨迹：** 代码尝试查看容器文件、打开输入 XLSX、再次列出文件，然后只新建含五列表头的 workbook。4 段 CI 代码合计 757 bytes，代码中命中订单编号 0/228 次，也没有 `dataset.json` 文件引用。它没有把 prompt 中的业务行转送进 CI 代码或容器文件。
- **耗时与用量：** Adapter 总时长 36,701 ms（包括下载和 Adapter 清理）；input 15,152 tokens，output 2,315 tokens，reasoning 2,118 tokens，总计 17,467 tokens。
- **返回文件：** `result_A_input_text.xlsx`，4,963 bytes，SHA-256 `8c2ce6b8ec0204332ff24c4204d542c43b672b7e6057aaa96049e81a60bc325a`；容器清理状态 `completed`。
- **openpyxl 独立核验：** XLSX 可读，五列表头正确，但实际 0 行；期望 228 行，缺失 228 行，FAIL。

## 4. B：`dataset.json` 与空白 XLSX 作为 Code Interpreter 容器文件

- **文件输入：** 两个文件以 Files API `purpose=user_data` 上传，随后使用 Code Interpreter `container.file_ids` 直接挂载：`dataset.json` 与 `blank_carrier.xlsx`。上传证据见 `file_uploads_B.json`；实际 Responses 请求见 `request_B.json`。B 的 `input_text` 不含业务 JSON。
- **实际响应与代码：** `raw_response_B.json`；5 次 CI 调用代码见 `ci_execution_B_01.py` 至 `ci_execution_B_05.py`。模型先发现容器文件的实际名称带有 file ID 前缀，随后读取 JSON、打开空白 XLSX，逐条写入五列并返回文件。CI `outputs` 没有 stdout/log 负载；assistant 最终文本报告 228 条。
- **耗时与用量：** 文件上传 2,211 ms；Responses 25,681 ms；下载 2,022 ms；上传至下载完成合计 29,922 ms。该合计不含之后的远端清理时间。input 3,601 tokens，output 1,789 tokens，reasoning 679 tokens，总计 5,390 tokens。
- **返回文件：** `result_B_container_files.xlsx`，17,270 bytes，SHA-256 `ed4b8dc007919897317deb6f58dc065dbf0902454a676469d0bb8d02e03c0945`。
- **openpyxl 独立核验：** 文件可读、工作表一张、五列表头完全匹配、228 条数据行；以五字段 tuple 多重集合逐条核对，缺失 0、错误/多余 0；无公式、无第六列数据，PASS。
- **远端清理：** Hosted CI 容器已删除；两个上传的 Files API 文件均已删除。清理回执见 `summary.json`。

## 5. 结果对比

| 项目 | A：JSON in `input_text` | B：JSON file in CI container |
|---|---:|---:|
| 数据文件出现在 CI 容器输入中 | 否；仅空白 XLSX 是输入文件 | 是；通过 `container.file_ids` 挂载 JSON 与 XLSX |
| Provider input tokens | 15,152 | 3,601 |
| Provider output tokens | 2,315 | 1,789 |
| Provider total tokens | 17,467 | 5,390 |
| 返回数据行 | 0 | 228 |
| 独立五字段核验 | FAIL | PASS |
| 返回 XLSX | 4,963 bytes | 17,270 bytes |

A 的 elapsed 包括 Adapter 清理；B 的 29,922 ms 只计到下载完成，未计之后清理。两者端到端计时边界并非完全相同，应以分项时间为准，不将这两次运行当作稳定性能基准。

## 6. 技术结论

### 6.1 为什么现有设计把完整 JSON 放在 `input_text`

设计基线记录：M3 冻结前的 Responses Adapter 支持单个 XLSX `input_file` 加一个 `input_text`，没有通用 supplemental-file 参数；M3 的 TDD 因而要求先验证交接载体，不预先选定 JSON/CSV/XLSX。原始最小 Spike 只验证了 XLSX sentinel 可由 Hosted CI 读取，并未比较“JSON 在 `input_text`”与“JSON 文件挂载”两种方式。后续 M3 实现选择 `hosted_ci_instruction_json_v1`，把完整 Collector payload 放入 instruction 字符串，同时将空白 XLSX 当作 Route B 的技术载体。

所以，`input_text` 是沿用了既有 Adapter 输入面的一种实现选择；现有 Spike 证据没有证明它是必要选择，也没有证明 Hosted CI 能从纯文本提示直接把 JSON 作为文件读取。

### 6.2 模型是否必须通过生成 Python 代码重新传递业务数据

**在当前 A 形态下，必须有一次从模型上下文到 CI 执行环境的数据桥接。** Responses 请求把 JSON 放在模型的 `input_text`，而 CI 的文件输入只有空白 XLSX，没有 `dataset.json`。官方 API 契约提供的是：Code Interpreter 可通过 `container.file_ids` 接收已上传文件，且模型输入中的文件会提供给容器；它没有把普通 `input_text` 自动变成容器内文件的契约。[Code Interpreter 文档](https://developers.openai.com/api/docs/guides/tools-code-interpreter)；[Responses API `container.file_ids` 字段](https://platform.openai.com/docs/api-reference/responses/create)。

因此，若继续采用 A，模型需要将行数据重新编码到 Python 工具调用中，或用工具代码将数据写成 CI 可读文件。现有 M3 instruction 要求“生成简洁代码、不要打印或复述行”，却没有定义这个必要的传递步骤。此次实际 A 请求中模型没有完成桥接，结果就是 0 行。不能说 M3 总是必然产出 0 行；能确认的是该载体把关键传递责任留给模型，而且本次 228 行调用失败。

### 6.3 JSON 文件路径可行性

**B 已实证可行。** 相同数据、模型和主要执行参数下，JSON 作为文件直接挂载至 Hosted Code Interpreter，代码读取完整数据并生成 228 行，五个字段均与独立 ORM Oracle 完全相符。A/B 的 input-token 实测亦显示 B 少 11,551 tokens；这是单次样本，不代表稳定性能承诺。

若后续要产品化该方式，需要在现有 Provider Adapter 输入契约中表达一个额外数据文件，并保存文件上传、容器挂载、下载及远端删除的可审计状态；本次未修改 Adapter，也未实施该设计。

## 7. 证据清单与边界

本目录包含：`dataset.json`（两次调用完全相同的业务数据）、`oracle_expected.json`、`blank_carrier.xlsx`、`request_A.json`、`request_B.json`、`file_uploads_B.json`、`raw_response_A.json`、`raw_response_B.json`、A/B 的 CI 代码与 `ci_output_*.json`、两份返回 XLSX、`summary.json` 以及可复跑的只读 Shell runner `run_ab_tv.py`。文件权限为 owner-only；请求证据未采集凭据。CI `outputs` 中没有 stdout/log，报告使用保存的实际代码、Responses 最终文本和下载文件独立核验，不补造控制台日志。

本报告只验证数据传递载体、实际 CI 代码路径和本次五列明细输出；不是 Agent UI HVR，也没有触发 M3/M2 Candidate 生命周期或 Office Engine 输出校验器。

## 8. 依据

- M3 TDD v0.4 §2 记录当时 Adapter 只有 XLSX + `input_text` 且无 supplemental file 参数；附录 B 的 TD-004 明确先用 Spike 决定物理载体。
- `TV_CC_M3_02_Preimplementation_Spikes_20261115.md` §1 只测试了 XLSX sentinel，不涉及 JSON 文件与文本的 A/B 比较。
- `office_engine/office_engine_m3/services/data_handoff.py` 构造包含完整 dataset 的 instruction 字符串。
- `odoo-llm/llm_openai/services/responses_adapter.py` 把 XLSX 作为 `input_file`，把 instruction 作为 `input_text`；其 Code Interpreter 工具请求没有 `container.file_ids`。
- `office_engine/docs/implementation/evidence/CC-M3-02/ATR-CC-M3-02-complete-data-office.md` 记录先前 148 / 251 合成 Provider 导出 PASS；这些历史结果保留，适用范围不被本次 A 失败覆盖。本次新试验显示，在不同且明确要求模型生成实际五列数据的独立请求中，A 没有把输入文本中的记录桥接到 CI 执行代码。


## 9 正式项目证据归档说明

本报告是正式项目中的证据摘要，保留原始 A/B 测试事实和统计。原始请求/响应、CI 执行代码、数据集、独立 Oracle 及返回 XLSX 存放在本机受限目录 `/private/tmp/office_engine_json_file_tv_20261125/`，未复制到仓库：其中数据与 Oracle 含授权开发库业务字段和值。本报告给出的哈希可用于在该受限目录中核验字节一致性。Provider 凭据、Authorization Header 和 Cookie 不在证据中。

正式归档位置：`office_engine/docs/verification/m3_tv/TV_Hosted_Code_Interpreter_JSON_File_Handoff_20261125.md`。本报告证明 A/B 交付载体能力，不证明产品 Adapter 集成、M3 Candidate 生命周期或真实 UI 验收；这些项目由 CC-M3-04 的后续自动化、组件集成和 HVR 记录单独判定。
