# 多根嵌套 JSON 数据交付 TV（HVR-06）

**日期：** 2026-11-27  
**状态：** 已执行，提交技术路线评审  
**数据库：** `odoo18e_llm`  
**Provider / Model：** OpenAI GPT-5.6 Luna / `gpt-5.6-luna`

## 1. 结论摘要

**多根嵌套 JSON 文件交付的可行性：3/3 次通过独立 Oracle。** 两个独立订单根数据集分别通过现有 Dataset Collector 分页并收集了任务所需的完整多层关联数据，随后只在 TV 脚本中将 Collector 产生的 `root` / `relations` 结构包进一份通用 `roots[]` JSON 文件。文件经 OpenAI Files API 上传并以 `container.file_ids` 挂载给 Hosted Code Interpreter。GPT-5.6 Luna 三次都生成了 HVR-06 要求的三张工作表；独立 Oracle 对全部订单明细、月度产品汇总、排序、结余和月度订单数的核对均通过。

这项结果证明**数据结构与 Provider 文件通道可支持该业务任务**，支持负责人已经批准的多根交付方向。它不是正式 `office(action="export_records")` 产品路径的验证，也没有经过 Office 验证器、Candidate、Accept、Finalize 或 Odoo UI。HVR-06 的产品级 E2E 验收仍须按原流程完成。

本次没有修改产品代码、Agent Prompt、Tool Schema、验证器、数据库业务数据或 Candidate 生命周期；没有创建/接受工作簿 Candidate，也没有提交 Git。新文件仅为 TV 脚本、请求/响应证据、Oracle 和输出样本，均放在本报告对应的 evidence 目录。

## 2. TV 问题与方法

### 2.1 验证问题

在不通过本地程序预计算业务汇总的前提下，现有 Collector 能否完整收集两个彼此独立的 Odoo 根数据集及关联数据，将它们作为单个通用嵌套 JSON 文件交给 Hosted Code Interpreter，并让模型从同一输入生成符合 HVR-06 原始任务的 Excel？

### 2.2 数据范围与任务

三次 Provider 执行使用完全相同的 `dataset.json`、指令、模型及参数。业务任务取自 HVR-06 原始用户指令：HOYMILES 主项目、2026 年 6—9 月、按订单日期、已确认、排除服务类及测试项目；制作“月度汇总”“入库订单明细”“出库订单明细”三张表；统计产品数量，不统计托盘数。没有向 Provider 指令额外提供技术模型名、字段名、查询 Domain、关系路径或 Oracle 结果；这些元数据只存在于 Collector 生成的源数据文件中。

范围由独立 ORM 结果复核：主项目精确名称为 HOYMILES，数据库为 `odoo18e_llm`；日期使用 `2026-06-01 <= date < 2026-10-01`，状态值为 `confirm`，入库/出库根分别按其业务类别过滤。

### 2.3 多根输入结构

每个根使用一次现有 `collect_export_dataset()`，其根节点和嵌套关系内容保持 Collector 原样；TV 仅移除各单根 Collector 中用于单根导出的 `tables` / `verification_profile` 输出计划，然后写入以下实验性顶层信封：

```json
{
  "schema_version": "office.export.multi_root_dataset.tv.v1",
  "roots": [
    {"key": "root_set_1", "root": {}, "relations": []},
    {"key": "root_set_2", "root": {}, "relations": []}
  ]
}
```

该 TV 格式是**实验载荷，不是已批准的产品契约**。采用 `roots[]` 而非把数据摊平，保留每个根的模型、字段、记录身份与嵌套关联边；最终三表计划由用户任务表达，不把两个单根 `tables` 计划误当成完整工作簿计划。业务任务只通过 `input_text` 提交，结构化数据只通过一个 `dataset.json` 文件提交，没有把 JSON 正文复制进 Prompt。

### 2.4 Provider 参数与隔离

- 通过 Odoo 已配置的 Provider 读取 OpenAI client；每轮新建 SDK client，`max_retries=0`。
- `max_output_tokens=16384`，请求超时 120 秒，Hosted CI 内存 `1g`，网络关闭，`store=false`，要求调用 Code Interpreter。
- 每轮单独上传一次 `dataset.json`（Files API `purpose=user_data`），以 `container.file_ids` 挂载；CI 从文件读数并在容器中生成 XLSX，不输入本地 workbook。
- 每轮保存 Provider request/response ID、完整原始 Response、所有 CI 调用代码与回执、下载工作簿及 SHA。完成证据保存后，三轮的远端容器和上传文件均已删除；清理状态为 `deleted`。
- API 凭据、Authorization Header 和独立 Oracle 文件均未发送或保存在报告中。

### 2.5 独立 Oracle

Oracle 通过另一组普通 ORM `search/read` 查询取得逐订单、逐行原始值，保存为仅本地可读的 `oracle_raw_source.json`，不上传给 Provider。全部三次输出完成后，Oracle 程序才计算期望汇总并逐表比对。入库父行的产品数量使用 Odoo 关联数据中的每托数量与托盘倍率核对；独立核算的每条入库父行产品量之和与 Odoo 计算数量全部一致（354/354）。本地只在输出生成后做独立 Oracle 计算，没有把汇总值、预期工作簿或校验答案放入 Provider 输入。

Oracle 按业务值精确比较；不会去除产品名称等源字段的首尾空白。数量以 Decimal 比较；订单明细以多重集合比较，从而检查缺失、额外和重复行。

## 3. Collector 数据完整性证据

| 根数据集 | 根记录 / 分页 | 关联层及完整记录数 | 关系配对数 | Collector 原始载荷 |
|---|---:|---|---:|---:|
| 入库 | 225 / 3 页 | 入库订单产品行 354；其产品明细 354；关联产品记录 76 | 1,062 | 134,522 B |
| 出库 | 619 / 7 页 | 出库订单产品行 1,174；关联产品记录 90 | 2,348 | 331,368 B |
| **合并** | **844 个根记录** | **1,528 条业务产品明细** | **3,410** | Collector 单根载荷合计 465,890 B |

入库关联路径包含“订单 → 入库订单产品行 → 托盘产品明细 → 产品”；出库关联路径包含“订单 → 出库订单产品行 → 产品”。这些是该开发库中为完成本任务实际存在的关系，不是多根架构对关系种类的限制。

完整的多根 JSON 文件为 464,573 B，SHA-256：`7dedaa0d64907bbdaf1334a453059e5e725d26726776f1cf9857c555eebd7ca9`。Collector 每个根分别完成分页与嵌套关系读取，Oracle 的根身份、叶级产品明细及关联产品字段与载荷一致。文件生成前没有计算月度产品汇总。

## 4. 三次 Hosted CI 结果

所有运行使用相同数据 SHA、相同任务指令哈希、相同参数和独立上传/容器。Token 是 Provider 返回的实际 usage；CI 次数是该 Response 中 `code_interpreter_call` 项的数量。总耗时包括上传、Provider Response 和下载，不包括本地 Oracle 核验及远端清理。

| 运行 | 结果 | 入参 Tokens | 出参 Tokens | Reasoning Tokens | CI 执行次数 | 总耗时 | Provider 响应 | 下载工作簿 SHA-256 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| 1 | PASS | 13,917 | 3,689 | 3,632 | 22 | 74.973 s | 70.546 s | `8ac70b6d4da3639b3065b2fe472be601ed805b3948f60e3bb9a8afbb0bf79882` |
| 2 | PASS | 15,918 | 5,193 | 5,104 | 22 | 81.242 s | 77.251 s | `3a81f5c8a541a3b3f637556d8c6f4eddd50d0557c0372d380d2401ba6f915770` |
| 3 | PASS | 17,456 | 8,207 | 1,726 | 18 | 104.522 s | 99.430 s | `28ebf6601040340d888b46130941a7234ba3494833c9c3450ecbfb3fff60b19f` |
| **合计 / 平均** | **3/3** | **47,291** | **17,089** | **10,462** | **62** | **260.737 s / 86.912 s** | — | 二进制不同，业务数据相同 |

三份文件的字节 SHA 不同，但规范化后的业务数据完全一致。所有运行均生成三张同名且同序的表：

| Oracle 项目 | 期望 | 三轮实得 | 结果 |
|---|---:|---:|---|
| 入库订单产品明细 | 354 行 | 354 / 354 / 354 | PASS；全部字段值、数量及重复频次一致 |
| 出库订单产品明细 | 1,174 行 | 1,174 / 1,174 / 1,174 | PASS；全部字段值、数量及重复频次一致 |
| 月份 × 产品汇总 | 285 组 | 285 / 285 / 285 | PASS；入库、出库和结余数量一致，无缺失/多余/重复组 |
| 月份、产品编码排序 | 升序 | 三轮均升序 | PASS |
| 每月入库 / 出库订单数 | 4 个月 | 三轮均一致 | PASS |

Oracle 月度订单数（入库 / 出库）：2026-06 为 101 / 143，2026-07 为 46 / 184，2026-08 为 38 / 127，2026-09 为 40 / 165。

### 公式与输出稳定性说明

第一次工作簿将 285 个结余结果保存为数值；第二、三次将它们保存为公式（例如 `=D4-E4`），但 Provider 原始文件没有公式缓存值。为核对实际公式结果，Oracle 在每份原文件的隔离副本上运行 LibreOffice 重算，再比较全部 285 个结果。重算副本与 Oracle 一致；原始 Provider 文件没有被更改，重算前后候选 SHA 相同。该处理是验证副本，不是产品验证器或本地 Excel 生产逻辑。

因此，业务公式语义在三轮都正确，但输出形式不稳定；原始第 2、3 份文件在不触发公式重算的预览器中可能显示空的结余缓存。未来产品链路应让现有公式验证/重算过程覆盖这种文件，且不因此改变 Candidate 生命周期。

## 5. 结果解释

### 已验证

1. 现有 Collector 可独立分页收集多个不同模型根，并对每个根执行多层关联组装；本数据量没有触及 Collector 单根 1 MB handoff 限制，合并文件为约 465 KB。
2. 外层通用多根数组没有丢失 Collector 的嵌套身份与关系信息；同一 JSON 文件通过现有 Files API → `container.file_ids` 的 Hosted CI 文件通道可读。
3. Hosted CI 能从该文件按 HVR-06 业务任务生成三张工作表，并在三次独立运行中保持相同业务结果。需求中的产品汇总、两个方向的明细与月度订单数均通过独立 Oracle。
4. Local Collector 负责数据读取、分页和关系结构；所有按产品归组、产品数量合计、结余和工作簿生成由 Hosted Code Interpreter 完成。仅独立 Oracle 在工作簿生成后计算期望值用于核验。

### 不在本 TV 结论内

- 未通过 Odoo `office` 工具的正式 `export_records` 请求；目前公开契约的 `source_query` 仍是单根，当前 Collector 与 Handoff 的产品契约也按单根组织。
- 未执行产品 Candidate → Accept → Finalize、附件下载或真实 UI HVR；本次独立 Hosted CI 返回的工作簿不是 Office Candidate，也不能替代 HVR-06 最终验收。
- 未验证普通非管理员用户、不同 ACL/Record Rules、超大数据资源边界或跨根共享记录安全语义。Collector 使用当前开发 shell 的 UID 1 普通 ORM 环境，没有调用 `sudo()`；这不等同于测试不同业务用户权限。
- 三次成功证明本组固定数据/任务的可行性和输出稳定性，不证明任何模型、关系图、Excel 布局或数据规模都已被正式产品支持。

## 6. 最小通用架构扩展建议（供评审）

建议保留唯一 `office` Tool、现有 Collector 和 M2 Route B；不增加第二套 Collector 或 Excel 生产器。

1. **多根计划采用向后兼容的可选结构。** 保留现有 `source_query + collections` 单根调用；必要时新增可选 `roots[]` 计划，每项有稳定 key、自己的查询及关系边。单根旧调用原样工作，Provider Tool Schema 不再新建独立 Registry/Report Tool。
2. **重复调用现有 Collector。** 对每项根计划按当前用户上下文执行现有计划校验、稳定分页、ACL/Record Rules 检查和嵌套关系收集；对多个根使用一个只序列化一次的 `office.export.multi_root_dataset.v1` 外层 envelope。每个根保留已有 `root` 与显式 relation nodes；最终输出表计划只定义一次，并引用相应 root key / relation key。不要把整份单根 JSON 再复制到 `input_text`。
3. **扩展 receipt 而不扩展业务判断。** 对每个 root 记录模型、根数、页数、稳定身份摘要；对每条关系边记录父子配对数/摘要；顶层记录实际交付文件字节数、SHA 和安全上下文。检查目标仅是查询与交付的客观完整性，不由 Collector 计算月度汇总或判定业务结果。
4. **Office 验证器按来源身份关联。** 既有单根身份验证保留兼容；多根时使用 `(root_key, record_id)` 和关系边身份映射核对原始明细。验证器仍做其职责内的文件、身份、数量、字段值和任务适配结果核对，不替 LLM 规划业务，不在本地重新生产 Excel。
5. **生命周期不变。** 多根只扩展完整数据进入 Route B 的方式。完成数据交付及适用验证后仍按现有 Candidate → 用户 Accept/Reject → Current → Finalize 处理；本 TV 没有改变或绕过这一链路。
6. **限制与行为证据。** 多根的字节、根记录、关联记录预算应按整个 handoff 聚合计算，并逐根保留分页稳定性证明。一次任务涉及多个根不应导致重复序列化或重复上传。以上仅是候选扩展边界，本报告不替代 TDD/CC 评审。

## 7. 证据索引

证据目录：`office_engine/docs/verification/evidence/TV_MultiRoot_HVR06_20261127/`。该目录权限为 `0700`，其中包含真实开发库数据、Provider 响应和工作簿；文件限制为当前用户可读写。

- `prepare_multi_root_tv.py`：只读 ORM、Collector 调用、数据封装与原始 Oracle 快照。
- `dataset.json`：实际上传的多根嵌套 JSON；SHA-256 `7dedaa0d64907bbdaf1334a453059e5e725d26726776f1cf9857c555eebd7ca9`。
- `prepared_inputs_summary.json`：根数、关系计数、Collector digest、字节数及运行环境摘要。
- `oracle_raw_source.json`：独立 ORM 原始数据 Oracle；不发送给 Provider。
- `run_multi_root_tv.py`、`provider_task_instruction.txt`、`provider_baseline.json`：执行脚本、业务任务/最小交接指令及脱敏 Provider 参数。
- `runs/run_01..03/request_manifest_redacted.json`：每轮实际请求结构、数据 SHA、模型、CI 容器和参数。
- `runs/run_01..03/raw_response.json`：每轮完整 Provider response、工具调用和输出引用；同目录 `ci_execution_*.py` 与 `ci_execution_*_record.json` 保存实际 Hosted CI 代码/回执。
- `runs/run_01..03/candidate.xlsx` 与 `run_result.json`：实际下载的 Provider 文件、SHA、token、耗时和远端清理结果。
- `runs/run_02/recalc/candidate.xlsx`、`runs/run_03/recalc/candidate.xlsx`：只用于公式 Oracle 核验的隔离重算副本；原始 candidate 未改动。
- `verify_multi_root_outputs.py`、`independent_oracle_results.json`：逐行/逐组独立核验程序及三轮结果。

关键摘要 SHA-256：

| 文件 | SHA-256 |
|---|---|
| `oracle_raw_source.json` | `0f08c58dfed6143917c1aeb4575a15b7c8b1377e1f47a058acef4c3e52ce5ac5` |
| `prepared_inputs_summary.json` | `2eefa01aca3e2fa066920211fc58520598530ff11e78c46470a45c949f0da6aa` |
| `independent_oracle_results.json` | `c8c4d5404c9a8daafac9881db2b76e6bfea676baebc262d74035b6c971922926` |

## 8. 技术路线评审建议

**建议：批准以通用多根 envelope 扩展现有 Collector/Handoff 的方向，进入设计和实现计划评审；当前 TV 证据无需再做同路线 A/B 比较。** 实施前仍需将这份 TV-only schema 与正式 Tool Schema、receipt、Collector 资源预算及 export verifier 身份契约统一设计，并保持旧单根调用兼容。验收仍应包括自动化多根分页/关联完整性、真实 Provider 组件集成，以及 CC-M4-05 的正式 UI、Candidate/用户确认和最终下载验收。

本 TV 成功不自动关闭 HVR-06 或 CC-M4-05，不替负责人冻结产品契约。
