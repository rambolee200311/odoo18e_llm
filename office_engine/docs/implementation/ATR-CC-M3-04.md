# CC-M3-04 验收测试报告（ATR）

**日期：** 2026-11-25  
**状态：** 实施方证据汇总，提交负责人关闭评审；未自行宣布 CC CLOSED。  
**数据库：** 仅现有开发库 `odoo18e_llm`。  
**Provider：** OpenAI GPT-5.6 Luna；未记录凭据、Authorization Header 或真实业务行内容。

## 1. 验收汇总

| 验收项 | 结果 | 证据 |
|---|---|---|
| JSON 文件交付 A/B TV | A `input_text` 路线 FAIL；B `dataset.json` 挂载路线 PASS | [正式 TV 报告](../verification/m3_tv/TV_Hosted_Code_Interpreter_JSON_File_Handoff_20261125.md) |
| Responses Adapter 离线契约 | PASS，38 passed | [`ATR-RUN-003`](evidence/CC-M3-04/ATR-RUN-003_Adapter_pytest_20261125.log)、[`runner`](evidence/CC-M3-04/run_adapter_tests.py) |
| M3 自动化回归 | PASS，0 failed / 0 error of 84 tests | [`ATR-RUN-001`](evidence/CC-M3-04/ATR-RUN-001_M3_full_regression_20261125.log) |
| M2 定向兼容回归 | PASS，0 failed / 0 error of 28 tests | [`ATR-RUN-002`](evidence/CC-M3-04/ATR-RUN-002_M2_targeted_regression_20261125.log) |
| 真实 Provider 组件集成 | PASS，合成 JSON → Files API / `container.file_ids` → Hosted CI → XLSX → Oracle | 本 ATR §4；[输出文件](evidence/CC-M3-04/Provider_component_output_20261125.xlsx) |
| HVR-04 / HVR-05 | PASS（限定经用户澄清的项目与日期范围） | [真实 UI HVR 记录](evidence/CC-M3-04/HVR-04-05_20261125.md) |
| CC 范围/Tool Schema 偏离 | 待负责人评审 | 本 ATR §7、FR §4 |

没有运行 M2 全模块测试，因此不声明 M2 全量 PASS。原始 A/B TV 的失败结论和本轮 HVR 拒绝候选均保留，未被最终通过覆盖。

## 2. 自动化回归

### 2.1 Responses Adapter：38 passed

运行 `odoo-llm/llm_openai/tests/test_responses_adapter.py` 的真实测试体。当前 venv 未安装 pytest，直接执行 `venv/bin/python -m pytest` 返回 `No module named pytest`，没有运行测试；随后使用系统 Python 3.11 的 pytest 和 venv 依赖路径、临时 addon namespace 隔离加载同一源码/测试文件，最终 `38 passed in 0.53s`。测试全为 SDK Mock，不访问数据库、不发 Provider HTTP 请求。

覆盖既有调用不带 `file_ids` 的兼容形状、JSON supplemental file 上传、文件 ID 被加入 CI container、完整 JSON 不进入 `input_text`、文件名前置检查、MIME / bytes 预算拒绝、失败清理、输出 XLSX 回读及既有错误状态。运行脚本、输出日志和 SHA / 文件大小清单见 `evidence/CC-M3-04/evidence_manifest.json`。

### 2.2 M3：84 项通过

在 `odoo.conf` 指定配置、显式选择数据库 `odoo18e_llm` 的 Odoo 测试进程中升级并运行 `office_engine_m3` 全模块测试。Odoo 最终汇总：`0 failed, 0 error(s) of 84 tests`。覆盖 Collector、分页和关系收集、handoff digest、文件交付回执、Provider 失败关闭、Candidate 生命周期、路由兼容、空文本字段规范化及计算输出列计划验证。完整日志见 `ATR-RUN-001`。

### 2.3 M2：28 项定向通过

使用 Odoo TransactionCase 选取 Workbook Version State / Contract、Candidate Validator、fileless create 和 native chat route 绑定测试，模块更新为 `office_engine_m2`；Odoo 最终汇总：`0 failed, 0 error(s) of 28 tests`。完整日志见 `ATR-RUN-002`。这不是 M2 全量套件结果。

Odoo 加载日志在 M2/M3 测试进程中记录了 `column.filter.field.info` 无表 / 尝试重建表的 ERROR 级诊断，以及既有模型参数弃用警告；该诊断未导致 Registry 启动失败，且最终测试汇总通过。其是否属于现有环境或其他模块问题未在本 CC 调查，故记为 `UNKNOWN / 未归因`，不把日志描述为完全无 ERROR，也不归咎于本次改动。

## 3. 真实 Provider 组件集成

经本地 Odoo Shell 从 Thread `3031` 绑定的 Provider 配置获取现有 Responses Adapter、GPT-5.6 Luna Client 和资源限制；未读取或输出密钥。使用一条合成记录和项目空白 XLSX，通过产品 `build_provider_instruction()` 生成规范 handoff，再走真实 Adapter 上传 `dataset.json` 并挂载 `container.file_ids`。

| 项目 | 实际结果 |
|---|---|
| Provider / Model | OpenAI GPT-5.6 Luna / `gpt-5.6-luna` |
| Provider response / request | `resp_0cb7cf92ebdfc50a016b065361da3487d083d2769ee690caa9` / `req_3d9882cf9b9a4165ace9a76b5b621581` |
| 输入文件 ID | `file-K24AvgiFJMgHsWeYg2j35c`；请求完成后清理状态 `completed` |
| Token | input 4,315；output 1,961；total 6,276；reasoning 463 |
| 耗时 | 40,897 ms |
| XLSX | 5,709 bytes；SHA-256 `b824a9b4619b7d59159592036407b7c029c1cdabd6e252674ad1a08017ce7df2` |
| 独立 Oracle | XLSX 可读；Name / Quantity 两列存在；唯一合成行值 `SYNTHETIC-A`, `7` 精确匹配 |

该合成调用只证明 Adapter → Provider Files API → `container.file_ids` → Hosted CI 输出/清理集成；真实业务任务及 Candidate 生命周期由 HVR-04/05 单独验证。

## 4. HVR-04 / HVR-05

实际 UI、Candidate、用户 Accept / Finalize、浏览器下载及逐值 Oracle 证据见 [`HVR-04-05_20261125.md`](evidence/CC-M3-04/HVR-04-05_20261125.md)。结论：

- HVR-04：228 张订单，各一行，身份唯一，五个用户要求字段与独立 Oracle 全量匹配；浏览器下载 SHA `a393f1d20a73694c000271bd9679e6a2a67f0d63cbd3bea5bfd34de95618a740`。
- HVR-05：同 Thread、同 228 张订单；原五列零变化；382 条产品明细关系/值精确匹配，228 个产品描述单元格均生成；真实下载 SHA `87d16221b78dfc525c544a322cb6849279146fb5b63f7a465019bcf576ac4fc1`。
- 最终版本 `1056` 已成为 Current 并 Finalize，附件 ID `13870`；实际浏览器下载 SHA 与附件 SHA 相同。
- `semantic_transform` 应用回执仍为 `INSUFFICIENT_EVIDENCE / PARTIALLY_VERIFIED`。此次业务任务正确性由独立 Oracle 证明，未伪称产品有通用语义验证器。

## 5. 失败历史

1. A/B TV 的 A 路线将完整 JSON 放进 `input_text`，Hosted CI 输出 0 数据行；B 路线同数据挂载 `dataset.json` 后输出 228 行并完整匹配 Oracle。该初始 A 失败保留为技术根因证据。
2. HVR-05 的 Candidate `1032` 误走普通 M2 edit 且没有输入文件，已由 UI Reject；一次后续计划因计算列被误作 Odoo 源字段而拒绝；Candidate `1044` 将明细改为独立表，不符合用户要求，也已 Reject。修复后 Candidate `1056` 通过，不删除或覆盖前述失败历史。
3. 直接在受限 venv 使用 pytest 的命令因未安装 pytest 未运行测试；成功测试使用已归档隔离 runner 完成。该加载器问题不计作功能测试失败。

## 6. 回归和安全边界

- 所有 HVR 使用本地 Odoo 页面及当前用户工具链；Oracle 只读 ORM 检查，未更改业务记录。
- Provider 只接收本次 Collector 数据及任务指令；测试密钥未写入报告。
- 上传文件和 Hosted CI container 按 Adapter 清理，合成调用状态为 `completed`。
- 未创建新工具、模型、mapping、业务字段、模板或本地 XLSX 内容生成器。
- Administrator 临时密码已用保存的原始加密哈希恢复，并在新 Odoo Shell 会话内比对一致；临时凭据文件已删除。
- Odoo 8091 开发服务保持运行，数据库仍为 `odoo18e_llm`。

## 7. 待评审偏离

为了实现 HVR-05 用户要求的“父记录一行中的关联明细计算列”，既有 `office` 请求 Schema 的 `source_field` 增加了仅对 `semantic_transform` 有效的 `null` 形式。Collector 查询计划、数据集 envelope、Provider Tool 个数和 M2 生命周期均保持原样；但该变化仍是对现有公开 Tool Schema 的向后兼容扩展，与 CC-M3-04 Draft §4 的“不得修改公开 Tool Schema”字面要求不一致。实施方不据此自行豁免原契约，提交负责人决定是否接纳该偏离。

**评审状态：** 自动化、真实 Provider 组件集成及 HVR 结果证据已提交。CC-M3-04 是否 CLOSED 由负责人关闭评审决定。
