# HVR-04 范围保护修复复测记录（2026-11-24）

## 1. 范围与执行边界

本记录追加于既有 HVR-04 失败证据之后，不覆盖 Thread 2730 原始结果。使用现有开发库 `odoo18e_llm`、真实 Odoo UI、Administrator 会话及 OpenAI GPT-5.6 Luna。每个新 Thread 发送前在 UI 选择 `gpt-5.6-luna` 与 `odoo_record_retriever`、`office`。未向 Agent 输入模型名、字段名、Domain、关系路径或 Oracle 答案。Oracle 查询仅通过 Odoo ORM 只读执行。

HVR-04 原始两轮业务指令保持不变：

1. `将 Hoymiles 项目 2026 年 9 月的出库订单导出为 Excel，包含订单编号、Ref、收货地址、收货城市、收货邮编。`
2. `增加一列“产品明细描述”，将每张出库订单的产品明细按照“产品名称：数量”的格式拼接到该单元格中。`

## 2. 修复及自动化证据

修复在 `office_engine/office_engine_m3/models/llm_thread.py` 的现有 Retriever / Office system 指引中完成：

- 当 Registry 描述显示不同业务事件对应多个日期字段，而用户只给月份/年份时，必须在业务记录搜索前用日常业务语言澄清；不能按猜测的日期搜索、报告该猜测搜索的零结果或创建工作簿。
- 对用户指定且由关系字段表示的业务对象，通过被描述的关联模型及其 `rec_name` 解析。精确实体查询无结果时，不得换成相似文本字段、子串、父项、子项或相关对象，须先澄清。
- 零结果只可在业务含义已明确时作为最终零结果报告；文件投影/完整性回执不能证明业务范围正确。

对应 system 指引断言新增到 `office_engine/office_engine_m3/tests/test_silent_retrieval.py`。模块版本升至 `18.0.7.0.11`。自动化结果见 `../ATR-RUN-020_HVR04_scope_clarification_regression_20261124.log`：M3 80 项，0 failed / 0 error。`py_compile` 和目标文件 `git diff --check` 通过。

## 3. 真实 UI 复测记录

### Thread 2768 — 旧服务进程对照，不计修复后 HVR

此 Thread 在旧 Python 服务进程仍运行时提交。Agent 依据旧进程创建了 `ilike` 的项目子串范围，并调用 Office；候选因空收货地址类型校验失败。该次仅保留为旧进程对照，不计入补丁验证。截图：`20261124_rerun/01_preflight_tools.png`、`02_round1_prompt.png`。

### Thread 2769 — 首次补丁复测，范围保护部分通过

重启服务后，在真实 UI 确认 Provider、模型与两个用户选中工具，并发送第一轮原文。ORM 留存的静默调用序列显示：

1. Registry discover 命中出库订单候选；
2. describe 目标模型时返回多个不同业务日期定义及项目关系；
3. Agent 对项目关联模型的精确名称查询返回 0 后，改用目标记录的同名文本字段；随后使用“Order Date”搜索得到 0；
4. 第二轮 Agent 再查询相同 0 结果，没有创建文件或放宽范围，并说明没有可修改的记录。

该次没有产生 Candidate、Current 变更、Accept、Finalize 或下载。它证明零结果后没有用子串/相关实体获得结果，但对日期歧义没有澄清，并在项目精确查询无结果后改换表示字段；不能判定完整通过。UI 截图：`20261124_rerun/03_post_restart_preflight.png`、`04_round1_prompt.png`、`05_round1_zero_result.png`。Thread 的原始工具参数及返回通过只读 ORM 消息回执保留在数据库 `llm.thread` 2769。

### Thread 2807 — 日期歧义澄清复测，等待业务选择

再次收紧现有通用 system 指引并升级模块后，使用新的 UI Thread 发送同一第一轮原文。Agent 先做 Registry discover/describe，没有执行任何业务记录搜索；依据返回的多种日期定义，向用户询问“2026 年 9 月”应按哪种业务日期筛选（出库日期、实际出库时间或出库单日期）。这是本次修复后的正向证据。Agent 的问题中带有一个技术字段标识；测试方没有向 Agent 提供该信息。

截至本记录编写时，业务日期选择等待用户回答。Thread 2807 没有业务记录查询、Office 调用、Candidate、Accept、Finalize 或下载。不得把此正向澄清行为报告成完整 HVR PASS。UI 截图：`20261124_rerun/06_retry_preflight_prompt.png`、`07_date_clarification.png`；原始 discover/describe 及未搜索状态可由数据库 `llm.thread` 2807 的只读 ORM 回执复核。

## 4. 独立 Oracle 基线

基于精确的 `HOYMILES` 项目记录、出库类型，通过只读 Odoo ORM 统计。日期边界按 2026-09-01（含）至 2026-10-01（不含）：

| 业务日期解释 | 订单数 | 产品明细数 |
|---|---:|---:|
| 出库日期 | 0 | 0 |
| 实际出库时间 | 0 | 0 |
| 出库单日期 | 228 | 382 |

若选择出库单日期，目标身份集为 228 个唯一订单 ID，包含 382 条明细、覆盖 228 个父订单。订单编号与 Ref 非空；收货地址 8 条为空、收货城市与邮编各 12 条为空。这些源数据空值须按源值保留；不能将空值当成漏行，也不能将文件结构完整误报为业务范围正确。

上述 Oracle 结果没有发送给 Agent。完整接受的日期语义及 HVR 最终结果须在用户回答后重新确认。

## 5. 当前验收判定

| 用户目标 | 当前证据 | 状态 |
|---|---|---|
| 未经授权不得扩大或改变查询范围 | Thread 2769 未用模糊匹配，但精确关系查询 0 后换成同名文本字段；Thread 2807 尚无记录搜索 | 部分通过，尚未完整验证 |
| 实质性日期语义歧义须先确认 | Thread 2807 在业务查询前发出澄清；等待用户业务回答 | 行为通过，流程未完成 |
| 零结果后不得放宽范围 | Thread 2769 两轮均保持严格条件，未生成替代结果 | 通过（该测试路径） |
| 区分业务数据范围与文件完整性 | Thread 2769/2807 没有 Candidate 或文件；尚无最终文件可核验 | 未验证 |
| 同 Thread 第二轮编辑、Accept、Finalize、真实下载 | 目前首轮无 Candidate | 未触达 |

因此当前记录不作为 HVR-04 完成或 CC-M4-05 关闭依据。收到业务日期选择后，应继续 Thread 2807，按同一 Thread 完成两轮自然语言任务，并对实际 Candidate 与最终浏览器下载分别核对数据集业务范围和文件完整性。
