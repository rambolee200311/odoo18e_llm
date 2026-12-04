# CC-M4-05 自动化测试记录（ATR）

## 1. Execution Metadata

| 字段 | 值 |
|---|---|
| Intent ID | CC-M4-05 |
| CC Version | v0.2 Frozen |
| IHR | `IHR-CC-M4-05.md` |
| Modules | `office_engine_m2`、`office_engine_m3` |
| Database | `odoo18e_llm`（由 `odoo.conf` 配置） |
| Provider | 2026-11-24 Threads 2529/2530/2531/2655/2730/2807，UI 显示 OpenAI GPT-5.6 Luna / `gpt-5.6-luna`。Thread 2807 第二轮 request/response ID 及输出用量见 HVR-04 复测报告；Thread 2730 首次失败作为历史保留。原始 Provider HTTP 请求体未持久化，CC-TEST-001 的线报文审计边界保留 |
| Code Baseline | HEAD `6e05fe41ad66720084b07b6f2cdc5428c563b1fe`；工作区存在其他未提交改动；本 CC 的 M3 修复范围及 ATR-RUN-013～018 单独列明，不将其他工作区改动混入本 CC 范围 |
| 日期 | 2026-11-24 |
| 最后更新 | 2026-11-27 |
| Test Framework | Odoo test runner |

## 2. Test Contract Baseline

自动化回归仅覆盖 CC-M4-05 中实际执行的 M2/M3 兼容性范围。真实 UI / Agent 场景的状态不由自动化测试替代，详见 `HVR-CC-M4-05.md`。

## 3. Current Automated Test Status

| 指标 | 值 |
|---|---:|
| 正式自动化 Run | 12（11 次 Odoo test runner + 1 次隔离 Adapter 测试；范围和历史结果见下文） |
| Odoo 汇总 PASS | 11；每份 Odoo 测试日志均汇总为 0 failed / 0 error |
| Odoo 汇总 FAIL / ERROR | 0 |
| 最近定向回归 | ATR-RUN-018 M3 全模块 80 项 PASS；M3 投影/Collector 定向回归 PASS；既有 M2 Provider/Edit 定向 19 项及 M2 生命周期 28 项 PASS（各自范围见日志） |
| 历史基线回归 | M3 75 项 PASS；M2 定向 28 项 PASS；SSE 路由 2 项 PASS；早期 HVR 失败保留为历史记录 |
| HVR | HVR-01/02/03 的既有结果保留。HVR-05 Thread 3307 v1285 第三轮下载文件 SHA 与 Candidate 一致，225单/旧7列/逐单位置 Oracle 通过并完成 Accept/Finalize；新列标题为 `Target Location`，Office 验证等级仍是 `PARTIALLY_VERIFIED`。HVR-04 Thread 3666 的两轮内容通过 Oracle，v1290 已 Accept/Finalize/下载，但新增产品明细列隐藏；两次 UI 修正均未产出 Candidate，故最新 HVR-04 补测 FAIL。Thread 2730/2807 与早先 Outbound Date 失败仍作为历史保留 |

上述 PASS 只表示 Odoo test runner 的最终测试汇总；不表示 M4 HVR、真实 Provider、Hosted Code Interpreter 或用户交付已通过。

## 4. Core Test Contract Coverage Matrix

| CC Test | 执行范围 | Run | 结果 | 证据 |
|---|---|---|---|---|
| CC-TEST-001 | 旧 Browser runtime 前置调用曾失败；本次 CUA 已选择 IAB、读取页面并完成 UI 点击。Provider 请求 / Thread `tool_ids` / Schema 关联尚未采集 | ATR-RUN-003 | PARTIAL；整体验收未完成 | `evidence/CC-M4-05/browser_preflight.txt`、`browser_restart_upgrade_20261123.txt` |
| CC-TEST-002 | HVR-01 简单导出 | HVR-2026-11-24 | PASS（Administrator 范围）；非管理员条件未验证 | Candidate v807；15/15 订单身份及所需字段对齐 Oracle；Accept / Finalize / 下载 SHA 一致；系统等级保留 `PARTIALLY_VERIFIED` |
| CC-TEST-003 | HVR-02 多条件、关系、分组及分页完整性 | HVR-2026-11-24 修复后 Thread 2655 | PASS（本次 Administrator 功能验收） | 148 父记录、296 明细与 296 关系对；296 行明细、12 个汇总组逐项匹配隐藏 Oracle；version 889 经 UI Accept / Finalize / 下载，SHA 一致。旧失败候选 v844 的精确差异及原始失败记录保留 |
| CC-TEST-004 | HVR-03 同线程多轮修改 | HVR-2026-11-24 | PASS（Administrator 范围）；非管理员条件未验证 | Candidate v805；局部日期修正后保留其他条件；15 订单、30 明细、10 汇总组与 Oracle 一致，Accept / Finalize / 下载 SHA 一致 |
| CC-TEST-005 | Candidate 生命周期与文件交付 | HVR-2026-11-27 补测 | PASS（实际执行场景） | HVR-01/02/03 既有生命周期结果保留；新增 HVR-05 v1285、HVR-04 v1287/v1290 均实际经过 UI Accept→Finalize→下载。HVR-04 因新增业务列隐藏仍整体 FAIL；Candidate 状态均按回执披露 |
| CC-TEST-006 | Oracle 与任务结果 | HVR-2026-11-27 补测 | HVR-05 数据结果 PASS；HVR-04 最终交付 FAIL | HVR-05 225/225身份、原7列及逐单目标位置与 Oracle 一致。HVR-04 v1290 为248/248身份、旧列零差异、435条产品明细零差异，但“产品明细描述”列隐藏；不能以数据层 PASS 替代用户可见交付 |
| CC-TEST-007 | 消息可见性与失败说明 | HVR-2026-11-24 | PARTIAL | 当前成功答复和 HVR-02 失败说明均在 Thread 可见；本轮未独立完成刷新/重开后持久可见性的全部断言 |
| CC-TEST-008 | M3 全模块回归 | ATR-RUN-018 | PASS：`0 failed, 0 error(s) of 80 tests` | `evidence/CC-M4-05/ATR-RUN-018_HVR02_final_M3_regression.log` |
| CC-TEST-008 | M2 定向 28 项回归 | ATR-RUN-002 | PASS（自动化范围） | `evidence/CC-M4-05/ATR-RUN-002_M2_targeted.log` |
| CC-TEST-008 | M2 `create` 与 M3 `export_records`、GET/SSE 及受影响自动化 | ATR-RUN-010/011 + HVR-01/03 | PARTIAL | 定向 M2/M3 测试 PASS，真实 UI 的 M3 export 与文件交付成功；本轮未重新走空白 M2 `create` 全路径 |
| CC-TEST-009 | STD-03 整体门禁 | 关闭评审待定 | SUBMITTED FOR REVIEW | 除 Thread 2730/2807 历史失败外，最新 HVR-04 Thread 3666 的数据正确但新增业务列隐藏、修正未生成候选，仍为 FAIL；HVR-05 第三轮数据及生命周期通过并披露英文列标题差异。CC-TEST-001/007、Administrator 执行范围及其他已披露边界仍待负责人裁决 |
| HVR-04（负责人追加，不改冻结 CC） | 同 Thread 出库订单初始导出及追加产品明细描述 | Thread 3666 最新补测：v1287/v1290 的248个身份及字段数据对 Oracle 一致，Candidate 生命周期与下载完成；但 v1290 的新增“产品明细描述”列实际隐藏，Agent 两次 UI 修正未生成新 Candidate，最终交付 FAIL。Thread 2730/2807 旧失败记录保留 | `evidence/CC-M4-05/HVR04/HVR04_96_round2_final_download_oracle_20261127.json`、`HVR04_98_visibility_correction_attempts_20261127.txt`、IHR-026 |
| HVR-05（负责人追加） | 入库订单三轮连续 Excel 操作 | Thread 3307 v1/v2/v3：225张订单身份完整；v3 v1285 原7列/值保持，4,547条实际作业明细位置逐单 Oracle 差异0，Candidate/下载 SHA 匹配并已 Accept/Finalize。输出标题 `Target Location` 与用户中文名称的语义对应，字面语言差异披露；Candidate 保持 `PARTIALLY_VERIFIED` | `evidence/CC-M4-05/HVR05/HVR05_59_v1285_oracle_comparison.json`、`HVR05_60_finalized_v1285_ui_20261127.txt`、IHR-026 |

## 5. Test Run History（仅追加）

### ATR-RUN-010 — M3 Export 定向自动化回归

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-24 |
| 数据库 | `odoo18e_llm`（现有 `odoo.conf` 配置） |
| 范围 | `/office_engine_m3:TestM3Export`；包含汇总工作表无需明细身份列、明细缺身份列仍拒绝的回归断言 |
| 命令 | `./venv/bin/python ./odoo-bin -c ./odoo.conf -d odoo18e_llm -u office_engine_m3 --test-enable --test-tags /office_engine_m3:TestM3Export --stop-after-init --http-interface=127.0.0.1 --http-port=0 --gevent-port=0 --workers=0 --max-cron-threads=0 --log-level=test --logfile=office_engine/docs/implementation/evidence/CC-M4-05/ATR-RUN-010_M3_export_tests_20261124.log` |
| 结果 | `0 failed, 0 error(s) of 33 tests`；PASS（M3 Export 定向范围） |
| SHA-256 | `4d12f4af10f7e3b1c41d00bbbe9a2b91e99e20dc4eb995cd52d2f0a67f09e235` |

### ATR-RUN-011 — M2 Provider/Edit 定向兼容回归

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-24 |
| 数据库 | `odoo18e_llm`（现有 `odoo.conf` 配置） |
| 范围 | `TestEditOrchestration`、`TestNonStreamingResponseCompatibility`、`TestProviderUsageNormalization` |
| 命令 | `./venv/bin/python ./odoo-bin -c ./odoo.conf -d odoo18e_llm -u office_engine_m2 --test-enable --test-tags /office_engine_m2:TestEditOrchestration,/office_engine_m2:TestNonStreamingResponseCompatibility,/office_engine_m2:TestProviderUsageNormalization --stop-after-init --http-interface=127.0.0.1 --http-port=0 --gevent-port=0 --workers=0 --max-cron-threads=0 --log-level=test --logfile=office_engine/docs/implementation/evidence/CC-M4-05/ATR-RUN-011_M2_provider_edit_regression_20261124.log` |
| 结果 | `0 failed, 0 error(s) of 19 tests`；PASS（M2 定向范围） |
| SHA-256 | `169663f9fbb608656e4f6df31ef1c105564f40ca60735cd0c87dfbef02dc3b7b` |

### ATR-RUN-012 — Provider incomplete reason 白名单单元测试

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-24 |
| 范围 | 隔离导入 `llm_openai/tests/test_responses_adapter.py` 中两个测试：返回受控 `provider_incomplete_reason`；拒绝/省略不可信自由文本 |
| 方法 | 使用 `python3` 的 `importlib.util.spec_from_file_location` 直接加载测试模块，未以 pytest 模拟真实 Provider；Odoo 依赖导致普通 pytest 收集不适用于此隔离模块，因此只执行这两个明确测试函数 |
| 结果 | 2 targeted adapter tests passed |
| 证据 | `evidence/CC-M4-05/ATR-RUN-012_provider_incomplete_reason_tests_20261124.log`；SHA-256 `50ed04a180fee02d9112b7e998031eb73f0226d1f911ef59ae492044be79cef9` |

### ATR-RUN-001 — M3 全模块回归

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 数据库 | `odoo18e_llm` |
| 命令 | `./venv/bin/python ./odoo-bin -c ./odoo.conf -d odoo18e_llm -u office_engine_m3 --test-enable --test-tags /office_engine_m3 --stop-after-init --http-interface=127.0.0.1 --http-port=0 --gevent-port=0 --workers=0 --max-cron-threads=0 --log-level=test --logfile=office_engine/docs/implementation/evidence/CC-M4-05/ATR-RUN-001_M3_full.log` |
| Odoo 汇总 | `0 failed, 0 error(s) of 75 tests`；统计日志另显示 83 个测试方法 |
| 结果 | PASS（M3 自动化回归范围） |
| SHA-256 | `338a0da95f0b54088a9ddc2f1fac4607832a8d0ef7e2ad7061bff9c21acd10a2` |

日志包含 Retriever 错误路径、权限拒绝等负向用例的 ERROR 级诊断输出；这些用例出现在测试执行期间，Odoo 最终汇总为 0 failed / 0 error。日志还包含 `column.filter.field.info has no table` 初始化错误；同一错误已存在于 CC-M4-04 的 M2/M3 回归日志，源码把该模型定义为 `_auto = False` 服务模型。本 CC 未修改该无关模块，原始日志均保留。

### ATR-RUN-002 — M2 定向兼容回归

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 数据库 | `odoo18e_llm` |
| 命令 | `./venv/bin/python ./odoo-bin -c ./odoo.conf -d odoo18e_llm -u office_engine_m2 --test-enable --test-tags '/office_engine_m2:TestWorkbookVersionState,/office_engine_m2:TestWorkbookVersionContract,/office_engine_m2:TestCandidateValidator,/office_engine_m2:TestEditOrchestration.test_fileless_create_registers_and_delivers_v1_without_candidate_or_fake_source,/office_engine_m2:TestNativeChatIntegration.test_fileless_xlsx_request_binds_route_b_tools_for_create_and_followup_turns' --stop-after-init --http-interface=127.0.0.1 --http-port=0 --gevent-port=0 --workers=0 --max-cron-threads=0 --log-level=test --logfile=office_engine/docs/implementation/evidence/CC-M4-05/ATR-RUN-002_M2_targeted.log` |
| Odoo 汇总 | `0 failed, 0 error(s) of 28 tests`；统计日志另显示 36 个测试方法 |
| 结果 | PASS（M2 定向兼容范围；不代表 M2 全量回归） |
| SHA-256 | `d913da713a7e36a8605c6d5f0fd28449403a3e166e3275d9ca70fd602a42507c` |

日志中的 `column.filter.field.info has no table` 同样出现于 CC-M4-04 先前回归；未把它归因为本 CC 的缺陷，也未修改其所属模块。该观察不等于整个 Odoo 数据库启动日志无错误。

## 6. Regression Verification

| Preserve 范围 | 证据 | 结论 |
|---|---|---|
| M3 Retriever、Collector / handoff、Office export 组件 | ATR-RUN-001，75 项 | PASS（自动化） |
| M2 Route B、fileless create、版本与候选服务定向用例 | ATR-RUN-002，28 项 | PASS（定向自动化） |
| 真实 UI 路由、任务结果、确认与下载 | HVR-01～03 | 三项功能场景均在负责人指定的 Administrator UI 路径完成并通过 Oracle；HVR-02 v889 完成 Candidate / Accept / Finalize / 下载；自动化不替代这些 HVR |

## 7. Issues

| ID | 状态 | 说明 |
|---|---|---|
| ATR-ISSUE-001 | RESOLVED (current browser access) | 历史 `setupBrowserRuntime` 调用失败仍保留；本次 `mcp__cua_repl.js` 已读取真实 Odoo 页面并执行 UI 点击，详见 Browser Recovery Evidence |
| ATR-ISSUE-002 | 已知既有环境日志 | `column.filter.field.info has no table` 已出现在 CC-M4-04 相同测试命令证据；与本 CC 源码变更无关，未在本 CC 修复 |
| ATR-ISSUE-003 | RESOLVED AS CURRENT UI PATH / HISTORICAL CAUSE UNKNOWN | 2026-11-24 HVR-01/03 完成真实 UI 消息、工具、Accept/Finalize 与下载；当前未再出现 Lost connection 或 Session/CSRF。2026-11-23 事件保留，历史确切原因无法从原始日志恢复 |
| ATR-ISSUE-004 | PARTIALLY RESOLVED | 2026-11-23 的原始失败 XLSX 仍不可取回；本轮保留的 v844 失败候选已精确定位工作表、身份规则、首个单元格差异及全量差异。历史旧文件根因不外推 |
| ATR-ISSUE-005 | RESOLVED（HVR-02 修复复测） | 确认旧 handoff 要求 Hosted CI 自行重建父子关联，导致 v844 缺身份列、明细错联和汇总错值；修复为 Collector pair 确定性投影，并纠正 Agent 关系字段/聚合 profile 计划；验证器仍严格拒绝错误文件。Thread 2655 v889 Oracle/UI/下载全通过 |
| ATR-ISSUE-006 | DEVIATION RECORDED / OWNER REVIEW | 本轮按负责人明确指示使用 Administrator，已完成全部 HVR 功能场景；原冻结 CC 文本保留。执行偏差随关闭评审提交，不再阻止已授权的 HVR-02 验收 |

## 8. Integration / Mock Transparency

- ATR-RUN-001/002：真实 Odoo ORM 与模块测试运行器；不是 UI E2E，也没有 Provider 调用。
- ATR-RUN-007：真实 Odoo 模块测试，验证活动路由可匹配 EventSource GET 并运行 SSE 缓冲测试；不等于完整 HTTP 请求/响应集成测试。
- ATR-RUN-010/011：真实 `odoo18e_llm` Odoo test runner 的 M3 Export 与 M2 Provider/Edit 定向回归；不代表 M2/M3 全量重跑。
- ATR-RUN-012：隔离 Python Adapter 单测，不含真实 Provider 请求；真实 Provider 结果分别记录于 HVR 证据。
- Browser preflight 的旧 `setupBrowserRuntime` 失败只保留为历史记录；`mcp__cua_repl.js` 页面读取和点击已验证。
- 输出预算：`odoo.conf` 为 16384；M2 Orchestrator 将此值传入 Responses Adapter 的 `max_output_tokens`。HVR-02 修复后 Provider response `resp_0138...` 输出 4,548 tokens 并成功生成文件；失败候选 v844 使用量 7,024 tokens 且有可读工作簿，错误不符合 token 截断特征。HTTP 请求体未持久化，因此报文参数的证据边界按 trace 说明。
- Browser UI HVR：HVR-01/03 文件及 Oracle 证据保留。HVR-02 v844 原失败文件保留且差异已精确核对；修复后的 v889 Candidate 和最终下载同 SHA `c39b9f8e…6a233e1`，296 条明细身份/值/父子关系和 12 个汇总组均与 Oracle 一致。HVR 历史失败不覆盖。

## 9. Evidence Inventory

| 证据 | 路径 | SHA-256 |
|---|---|---|
| M3 全模块基线 75 项回归 | `evidence/CC-M4-05/ATR-RUN-001_M3_full.log` | `338a0da95f0b54088a9ddc2f1fac4607832a8d0ef7e2ad7061bff9c21acd10a2` |
| M2 定向回归 | `evidence/CC-M4-05/ATR-RUN-002_M2_targeted.log` | `d913da713a7e36a8605c6d5f0fd28449403a3e166e3275d9ca70fd602a42507c` |
| EventSource GET 与 SSE 缓冲定向回归 | `evidence/CC-M4-05/ATR-RUN-003_SSE_route_regression.log` | `a61c8279e081fbe5d868d0db7650adb61e3b41bb707ee8997d66f5a3ddd1f0d8` |
| Browser preflight 原始返回 | `evidence/CC-M4-05/browser_preflight.txt` | `7cc4098623f298a5079622dec977355079ca3918d5cfa602aeca55670be0f1eb` |
| Browser / Runtime Recovery Evidence | `evidence/CC-M4-05/browser_restart_upgrade_20261123.txt` | `2ea403a7b63676bdb5bbaf29c05a4863dd431e368aa79439597cf1c2e567755a` |
| Browser Session / HVR Handoff Evidence | `evidence/CC-M4-05/browser_session_handoff_20261123.txt` | `334ab3aa4cb889e570a877bb5807277fcf59baad13214febdc6a4dad6aa0ff5a` |
| Authenticated Role Check | `evidence/CC-M4-05/browser_authenticated_role_check_20261123.txt` | `e1cb353a417f914d6b02e6fac06b71b42da00bcd92ee67b04ba20ac299a703cf` |
| Fixture preparation script (syntax checked; not rerun) | `evidence/CC-M4-05/prepare_sales_hvr_fixture.py` | `351bc0f32ee0324d48de9c79e99c0f591f7f3d86a932191dd2356ec9e312b859` |
| Hidden synthetic-data Oracle | `evidence/CC-M4-05/sales_hvr_oracle.json` | `2fbaecb7f74ebc6203e20caca29626ce80666380bb00d6e3c3260ea2906192b9` |
| Simulated user / fixture setup verification | `evidence/CC-M4-05/fixture_setup_verification_20261123.txt` | `0b3ee444ac9cbf80648d07366d7c570a16afad90b0cca8a13bdf1c7c3edb0a60` |
| HVR-01 UI submission / AI service error | `evidence/CC-M4-05/browser_hvr01_ai_service_error_20261123.txt` | `ab6f3816913fcb5a4b07b7f75d8b6819a32cd9ba1f223ccdb52a11a48c5c7cf0` |
| Post-fix HVR UI attempt / expired session | `evidence/CC-M4-05/browser_session_expired_hvr_attempt_20261123.txt` | `3456ad3b2d1fb30914f4442d4dbfacefd1fd8f40eb7caa567e9293085fa16fde` |
| HVR-01～03 本轮 UI 调用与结果记录 | `evidence/CC-M4-05/browser_hvr01_03_attempts_20261123.txt` | `9f35365dab22bbf7a329f659f8c308426ce292ba4521def5f477dcb0b704fff4` |
| 2026-11-24 Administrator HVR 调用、回执、Oracle 与 SHA 记录 | `evidence/CC-M4-05/browser_hvr_admin_retest_20261124.txt` | `1934829808083e44985895478f67e2a84b923b3fc043bae823d6285c534136bb` |
| M3 Export 定向回归 | `evidence/CC-M4-05/ATR-RUN-010_M3_export_tests_20261124.log` | `4d12f4af10f7e3b1c41d00bbbe9a2b91e99e20dc4eb995cd52d2f0a67f09e235` |
| M2 Provider/Edit 定向回归 | `evidence/CC-M4-05/ATR-RUN-011_M2_provider_edit_regression_20261124.log` | `169663f9fbb608656e4f6df31ef1c105564f40ca60735cd0c87dfbef02dc3b7b` |
| Provider incomplete reason Adapter 单测 | `evidence/CC-M4-05/ATR-RUN-012_provider_incomplete_reason_tests_20261124.log` | `50ed04a180fee02d9112b7e998031eb73f0226d1f911ef59ae492044be79cef9` |
| HVR-02 最终 M3 全量回归 | `evidence/CC-M4-05/ATR-RUN-018_HVR02_final_M3_regression.log` | `a095325c06a45afc7eb3c474e193de320ecdb344e458eddf558d78af087d0c48` |
| HVR-02 v844 失败候选 | `evidence/CC-M4-05/HVR02_postfix_failed_candidate_v844.xlsx` | `ee6b185ec8623ebbd7e53c6045568eae03691f4ddf5dd96497c8d8622a8ba131` |
| HVR-02 v844 精确差异分析 | `evidence/CC-M4-05/HVR02_postfix_failed_v844_diff_analysis.json` | `a2aa01ee8c90adbb9bda1a40fd4ffc1a6db4765ab17540fd437e10db6cf02eea` |
| HVR-02 修复后 UI / Provider / Candidate / Finalize 轨迹 | `evidence/CC-M4-05/HVR02_postfix_ui_trace_20261124.md` | `cb7061e5753db56edcd73b9bf8e616b16445897a2332f1d82f6a59b1eca37718` |
| HVR-02 修复后 Candidate 与 Oracle 报告 | `evidence/CC-M4-05/HVR02_postfix_candidate_v889.xlsx`；`...candidate_v889_oracle_verification.json` | 文件 SHA `c39b9f8ec009eef8a8e3871ceba2cdc62ed889a3a6fdae50dbe0ccfc6a233e1`；Oracle 报告 SHA `d1ff963ddbf4c0082345caec0c55ea44fa5d7820dd64c40d23f8cf5f2668823f` |
| HVR-02 修复后最终下载与 Oracle 报告 | `evidence/CC-M4-05/HVR02_postfix_final_v889.xlsx`；`...final_v889_oracle_verification.json` | 文件 SHA 同 Candidate；Oracle 报告 SHA `60fcd31c95455c8d24fbb17852eb184a89e7a6f54705a0b6420b9dd26efe27ac` |
| HVR-02 UI 前置 / Candidate / Finalize 截图 | `evidence/CC-M4-05/HVR02_postfix_before_send_20261124.png`、`...candidate_889_ui_20261124.png`、`...finalized_ui_20261124.png` | 真实 UI 图像，原件保留 |
| HVR-04 Thread 2730 首次 UI / 工具轨迹（历史 FAIL） | `evidence/CC-M4-05/HVR04/HVR04_ui_trace_20261124.md` | `e4a7f2cd9de6f295563c4c71eb0afdcfb92de03ac424b3cac6ab2102d8afc1a1` |
| HVR-04 Thread 2730 独立 Oracle 对照（历史 FAIL） | `evidence/CC-M4-05/HVR04/HVR04_oracle_comparison_20261124.json` | `020e0c4ea24cf4b0e57b69545d1481403b50ac419397c14687a41efb7a69c2ca` |
| HVR-04 首轮工具前置截图 | `evidence/CC-M4-05/HVR04/01_preflight_tools.png` | `5a8eda5835187cdafc6643970f5965d62c523102a39628be8f2b5bf80b9c0bc2` |
| HVR-04 第二轮原文发送前截图 | `evidence/CC-M4-05/HVR04/02_second_round_prompt_ready.png` | `ebd9e643e3cf15cc1e3aa8903cc3c968fcc79380921ed91d86e4b34144b03e24` |
| HVR-04 Thread 2730 第二轮 Office 错误及 Agent 回复截图（历史 FAIL） | `evidence/CC-M4-05/HVR04/03_two_rounds_outcome.png` | `e43664c0caf67f3470eed5372836fc64e200c8c21be5a4ec72d98b256581a9df` |
| HVR-01 最终下载 XLSX | `evidence/CC-M4-05/HVR01_admin_final_报价导出.xlsx` | `aaaf26f821440147951b527048c3f4d91b55deb20020a4bd6d9b20edb8229571` |
| HVR-03 最终下载 XLSX | `evidence/CC-M4-05/HVR03_admin_final_odoo_draft_quotes_2026-11-02.xlsx` | `09e5960c5695e81073c7e70982b9566fabb987d1f08b45043ded56dccfde92ca` |
| CC-M4-05 关闭评审报告 | `FR-CC-M4-05.md` | `589fd1bafa1d03a22c81dff19060875a98dd815f22354e5a42e9b159adf0f954` |

## 10. Handoff to HVR / FR

自动化回归按实际范围记录，不能代替真实 UI HVR。既有 HVR-01/02/03 管理员路径及 HVR-02 修复证据继续保留。HVR-04 Thread 2807 的 UI 与生命周期步骤完成，但原 `o_date` 验收范围为零结果，Agent 却输出 7 行合成数据；用户后来贴出的 228 单 `date` 查询只是字段对照，不更改 HVR。Thread 2730 首次 FAIL 保留。范围纠正见 `HVR04_scope_recheck_20261124.md`；CC-TEST-009 仍待评审。

### ATR-RUN-013～018 — HVR-02 投影、计划与 M3 回归（仅追加）

| Run | 范围与结果 | 日志 SHA-256 |
|---|---|---|
| ATR-RUN-013 | M3 Export 投影/父字段定向测试，`0 failed, 0 error(s) of 34 tests` | `evidence/CC-M4-05/ATR-RUN-013_HVR02_parent_projection_export_tests.log`；`e2342980b4b701ccef4d5f31377a84ce8c19753de4682ef435ab085ca696e539` |
| ATR-RUN-014 | M3 全模块，`0 failed, 0 error(s) of 78 tests` | `evidence/CC-M4-05/ATR-RUN-014_HVR02_M3_full_regression.log`；`44405ca5ab1adf73e7516b06570a3f5e08d15c49b3393cb7d485c7b425e967b7` |
| ATR-RUN-015 | Provider projection/关系对/身份契约定向回归，`0 failed, 0 error(s) of 35 tests` | `evidence/CC-M4-05/ATR-RUN-015_HVR02_provider_projection_tests.log`；`d8de5bebe31914739b40e55c2a5a6f37aca81536a1964bd8a309a04b29e53a59` |
| ATR-RUN-016 | M3 全模块，`0 failed, 0 error(s) of 79 tests` | `evidence/CC-M4-05/ATR-RUN-016_HVR02_M3_full_regression.log`；`6ec22e112decb76695d44ec813876cfe29ef305bc8e7c66a8d35750eb2127923` |
| ATR-RUN-017 | M3 全模块（Agent 字段位置错误提示后），`0 failed, 0 error(s) of 80 tests` | `evidence/CC-M4-05/ATR-RUN-017_HVR02_planning_recovery_M3_regression.log`；`370eb3e2b04513b08a4b6cc5a1dcd44da904963a7f7f15e4df8b02cdfe868ad4` |
| ATR-RUN-018 | 最终 M3 全模块（字段放置、聚合 profile 及有界纠正指引），`0 failed, 0 error(s) of 80 tests` | `evidence/CC-M4-05/ATR-RUN-018_HVR02_final_M3_regression.log`；`a095325c06a45afc7eb3c474e193de320ecdb344e458eddf558d78af087d0c48` |

## 11. HVR-04 首次执行结果（Thread 2730，历史记录；不修改冻结 CC）

| 项目 | 结果 |
|---|---|
| 真实 UI / Provider | Thread 2730，两轮原文均经 Odoo UI 发送；Administrator；OpenAI GPT-5.6 Luna。最初第二轮发送因 Odoo 会话 dbfilter 拒绝返回 303；UI 重新登录后重送，同一轮到达 Provider，服务端生成路由 HTTP 200。 |
| 规划与 Retriever | 第一轮 Registry discover 找到目标技术模型；describe 暴露所需字段和日期标签。等值项目查询返回 0 后 Agent 将其放宽为子串匹配，检索出 7 条测试子项目订单。第二轮 describe 检查了订单明细与产品模型。 |
| 独立 Oracle | 7 条 Agent 结果属于合成子项目，合计 16 条明细。精确 `HOYMILES` 项目在 Order Date 2026-09 有 228 单 / 382 明细；在 Outbound Date 2026-09 有 0 单。日期意图有实质歧义，Agent 未澄清；任何一种精确项目解释都不支持返回的 7 条子项目。 |
| Office 与 Candidate | 第一轮 Office 创建 Candidate v890，source count 7，projection `VERIFIED` 仅覆盖该错误查询，整体 `PARTIALLY_VERIFIED`；Candidate SHA 是工具回执值，不是浏览器下载 SHA。Current / Last Valid 为空。 |
| 第二轮文件编辑 | Agent 的 `office edit` 请求以 `workbook_source=current` 调用，Office 返回 `A current Office workbook upload is unavailable.`；没有第二个 Candidate。 |
| Accept / Finalize / 下载 | 未执行。没有接受已知项目范围错误的 Candidate，也没有真实浏览器下载。 |
| 判定 | Thread 2730 的 HVR-04 首次执行 FAIL。该结论保留为历史，不代表后续复测结果；具体失败归类与证据如左。 |
| 证据 | `HVR04/HVR04_ui_trace_20261124.md`、`HVR04/HVR04_oracle_comparison_20261124.json` 与 HVR04 三张截图；服务日志 `debug_logs/odoo_181.log` 中 second-round 303 / HTTP 200 行见轨迹文档。 |

上述测试使用 `odoo.conf` 配置的现有 `odoo18e_llm`。本轮最终修改在 M3；M2 自动化套件未重复运行，M2 Candidate/Accept/Finalize/下载生命周期已由真实 UI 链路执行。

## 12. HVR-04 复测结果（Thread 2807）

| 项目 | 结果 |
|---|---|
| 业务范围与数据（原始评估与日期字段对照） | 原始 Oracle 按项目名 contains 范围核对出 7 个合成子项目订单，并误把该集合当作任务范围。原 HVR 指定 `o_date`，project ID 1 为 0 单/0 明细；用户随后贴出的 `date` Domain 经 ORM 原样执行为 228 单/382 明细，仅作日期字段对照。Thread 2807 的 7 单均属合成 project ID 29，不能证明原 HVR 范围正确，业务结果 FAIL。16 条明细仅属于错误选中的合成数据。 |
| 第一轮文件 | Candidate v936 经 UI Accept、Finalize 和附件菜单真实下载。下载 XLSX 可读，7 行身份唯一；订单编号、Ref、收货地址、城市、邮编与 Oracle 逐项一致。SHA-256：`9f0724dad4784200cf4634e1002927c82117b6e021fda6fff0e245fe83444eea`。 |
| 第二轮文件 | Candidate v937 基于 Current v936。原 7 行及第一轮业务字段保持；16 个产品名称/数量组合全部且仅出现一次，与 Oracle 一致。Accept、Finalize 后从 Odoo 附件菜单下载；Candidate 与最终下载 SHA-256 均为 `62363ce4d2b5f2827e188fa0648f2777cd2a6dcd1dde646798873f1bb4539f7c`。 |
| 验证边界 | 两轮 Office 回执均为 `PARTIALLY_VERIFIED`。独立核验覆盖 XLSX 可读性、记录身份、字段值及关联明细；工具仍未验证部分 OOXML 部件语义。文件可见 `__office_record_id` 辅助列，业务要求列均存在；记录为呈现限制。 |
| 结果 | Thread 2807 Candidate 936/937、Accept、Finalize 与真实下载步骤确实成功；但原 `o_date` HVR 范围为 0 条时仍生成 7 行合成数据，因此 HVR-04 业务结果 FAIL。`date` 的 228 单/382 明细仅为对照，不更改 HVR。Thread 2730 首次 FAIL 保留；CC-TEST-009 与其他状态待负责人评审。 |
| 证据 | `evidence/CC-M4-05/HVR04/HVR04_scope_recheck_20261124.md`；原始运行报告 `HVR04_rerun_thread2807_20261124.md`；Round 1/2 Oracle JSON 与下载件、截图、工具回执。SHA 清单见本节。 |

复测证据 SHA-256：

| 证据 | 路径 | SHA-256 |
|---|---|---|
| 复测主报告 | `evidence/CC-M4-05/HVR04/HVR04_rerun_thread2807_20261124.md` | `189e589bc68309250153bf9ea1cb621fae9c2cebf3a772997b26e8fcec16b5ed` |
| ORM 范围复核更正 | `evidence/CC-M4-05/HVR04/HVR04_scope_recheck_20261124.md` | `da34471bb9829729524a9869fdc265f7dabbf9c9b2ff576c5e01708ee6bcd195` |
| HVR 总记录 | `HVR-CC-M4-05.md` | `ec5a788dc0af6b54b087ae9ab7219c6a6e8f55423639713154c8e14254d202db` |
| IHR 实施历史 | `IHR-CC-M4-05.md` | `0ef56552a37ca5f997ad4017137cefccc58c5a0fe6a7b2a495dcab0ae5988669` |
| 第一轮最终下载 Oracle | `evidence/CC-M4-05/HVR04/round1_final_download_oracle_verification_20261124.json` | `82f86e75ddd8a0355573c7827326e997d423b3992894464baea62f051071ac93` |
| 第二轮 Candidate Oracle | `evidence/CC-M4-05/HVR04/round2_candidate_oracle_verification_20261124.json` | `66963f5dffd7aff4b1beeb1afc1f26e5f3ec907cab6099852479d1c8aaaf7852` |
| 第二轮最终下载 Oracle | `evidence/CC-M4-05/HVR04/round2_final_download_oracle_verification_20261124.json` | `c9981f1190d2da6e86b44e8f07f8d58b58700e2a68975dc16c6afb2dc088dccc` |
| 第一轮最终下载 XLSX | `evidence/CC-M4-05/HVR04/HVR04_round1_final_download_Thread2807.xlsx` | `9f0724dad4784200cf4634e1002927c82117b6e021fda6fff0e245fe83444eea` |
| 第二轮 Candidate XLSX | `evidence/CC-M4-05/HVR04/HVR04_round2_candidate_pre_accept_Thread2807.xlsx` | `62363ce4d2b5f2827e188fa0648f2777cd2a6dcd1dde646798873f1bb4539f7c` |
| 第二轮最终下载 XLSX | `evidence/CC-M4-05/HVR04/HVR04_round2_final_download_Thread2807.xlsx` | `62363ce4d2b5f2827e188fa0648f2777cd2a6dcd1dde646798873f1bb4539f7c` |
| 第二轮确认截图 | `evidence/CC-M4-05/HVR04/20261124_rerun/17_round2_transform_confirmation.png` | `ae2ed880ef46da36008551f6d8570c37b7144f672682f59910a91b035fe73992` |
| Candidate Oracle 截图 | `evidence/CC-M4-05/HVR04/20261124_rerun/20_round2_candidate_oracle_verified.png` | `6947801fe8688966e3f4bc008949ea09add1195c916e42a6d16cbb7f70f0ae28` |
| Accept 回执 | `evidence/CC-M4-05/HVR04/20261124_rerun/21_round2_accept_result.txt` | `6b194c5841c0ab983a3aa26d70c9cb05e2544faab0d72fb447da5d7a66cb6c0a` |
| Finalize 回执 | `evidence/CC-M4-05/HVR04/20261124_rerun/22_round2_finalize_result.txt` | `f9c21664d7d2e825ade2ed8b1387c9aa5ecb671192d3f054949f851baa009479` |
| 定稿附件截图 | `evidence/CC-M4-05/HVR04/20261124_rerun/23_round2_finalized_attachment.png` | `d89c0090396639f36e944082ee5ec8156beaa9507686e2b1b7b6a5aea2fc8b54` |
| 下载完成截图 | `evidence/CC-M4-05/HVR04/20261124_rerun/24_round2_download_complete.png` | `6e1c86c139a9bcbb19d54af837031becf42c61c51b7f2d96c1546f611c1e4d09` |

### ATR-RUN-003 — Browser / Runtime Preflight and Module Upgrade

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 类型 | UI 前置与模块升级；非自动化测试 Run，未调用 Provider |
| 结果 | Browser 页面快照及 Apps UI 点击已验证；M2/M3 Apps UI Upgrade 动作完成；HVR 测试链未开始 |
| 限制 | 同一标签页目前处于登录页；此前账户为 Administrator。CC-TEST-001 所需的每个 HVR Thread Provider 请求、`tool_ids`、Tool Schema 到 Execute 关联证据仍未采集。CC-TEST-002～007 仍未运行，CC-TEST-009 仍 BLOCKED。 |
| 证据 | `evidence/CC-M4-05/browser_restart_upgrade_20261123.txt`、`evidence/CC-M4-05/browser_session_handoff_20261123.txt` |

### ATR-RUN-004 — 登录后账号角色核验

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 类型 | 真实 Odoo UI 只读角色核验；非业务 HVR，不调用 Provider |
| 操作 | 用户报告重新登录后，通过 User → Preferences 页面读取当前账户显示名称 |
| 结果 | 登录成功，但 Preferences 标题为 `Administrator`；不满足冻结 CC 的非 Administrator 业务用户验收条件。未发送任务、未执行工具、未改数据或偏好 |
| 证据 | `evidence/CC-M4-05/browser_authenticated_role_check_20261123.txt`；SHA-256 `e1cb353a417f914d6b02e6fac06b71b42da00bcd92ee67b04ba20ac299a703cf` |

### ATR-RUN-005 — 非管理员模拟用户及 HVR 夹具预检

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 类型 | 账号/数据准备及只读 ORM 预检；非 HVR、未调用 Provider |
| 用户 | `M4 HVR Synthetic Tester`，id 629；Internal User + Sales / User；无 Administrator/Settings 与 LLM Manager 组；密码未设置 |
| 数据 | 148 条目标报价单、296 条明细、12 个汇总组；12 条同窗状态 decoy、15 条窗外 draft decoy；共 175 条合成订单 |
| 独立核验 | 以测试用户上下文查询得到目标 148 条和 296 条明细；Oracle SHA-256 `2fbaecb7f74ebc6203e20caca29626ce80666380bb00d6e3c3260ea2906192b9` |
| 命令结果说明 | 初次准备命令在显式事务提交后因 savepoint 释放返回 `InvalidSavepointSpecification`；后续独立只读 ORM 核验确认数据完整。脚本已修正、AST 语法检查通过，未重跑以避免重复数据 |
| 总体状态 | 准备/预检通过，真实 Agent HVR 未开始；登录前置仍 BLOCKED |
| 证据 | `evidence/CC-M4-05/prepare_sales_hvr_fixture.py`、`sales_hvr_oracle.json`、`fixture_setup_verification_20261123.txt` |

### ATR-RUN-006 — Administrator 路径下 HVR-01 Provider UI 提交

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 类型 | 真实 Odoo UI HVR 提交尝试；非完成的业务场景验收 |
| 线程 | Thread 2495；提交前页面显示 Provider `OpenAI GPT-5.6 Luna`、模型 `gpt-5.6-luna`、Tools (2)，选中 `odoo_record_retriever` 与 `office` |
| 用户 | Administrator；遵从用户最新要求，但偏离冻结 CC 所需普通业务用户角色 |
| 操作 | 通过 Odoo 聊天 UI 提交 HVR-01 合成数据自然语言导出请求两次 |
| 页面结果 | 两次均显示 `Lost connection to AI service. Please try sending your message again.`；关闭提示后 Thread 仍为空 |
| Provider / 工具证据 | Provider 是否收到 HVR 请求 UNKNOWN；无 Provider 响应、Retriever/Office 执行、Candidate 或文件的可见证据。另一次不带工具的 READY 连通性控制也发生相同 UI 错误；不能据此判定功能 FAIL |
| 结果 | BLOCKED；HVR-01 未进入业务执行阶段，HVR-02/03 NOT REACHED |
| 证据 | `evidence/CC-M4-05/browser_hvr01_ai_service_error_20261123.txt` |

### ATR-RUN-007 — EventSource GET 路由及 SSE 缓冲定向回归

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 类型 | Odoo 模块升级及定向自动化测试 |
| 数据库 | `odoo18e_llm`（`odoo.conf` 配置） |
| 覆盖 | `test_thread_generate_route_preserves_native_eventsource_get` 与既有 `test_office_generation_endpoint_defers_sse_after_parent_transaction` |
| Odoo 汇总 | `0 failed, 0 error(s) of 2 tests` |
| 结果 | PASS（仅运行时路由方法匹配与 SSE 事务缓冲两项；未覆盖完整 HTTP 客户端分发/SSE 响应） |
| 命令记录 | 原始启动命令未随日志保存，现不可独立还原；不补猜命令。原始 Odoo 日志已归档 |
| SHA-256 | `a61c8279e081fbe5d868d0db7650adb61e3b41bb707ee8997d66f5a3ddd1f0d8` |
| 证据 | `evidence/CC-M4-05/ATR-RUN-003_SSE_route_regression.log` |

### ATR-RUN-008 — SSE 路由修复后的 UI HVR 重试

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 类型 | 真实 Odoo UI HVR 重试；未完成的业务场景验收 |
| 线程 | Thread 2498；发送前 UI 显示 Provider `OpenAI GPT-5.6 Luna`、模型 `gpt-5.6-luna`、Tools (2)，选择 `odoo_record_retriever` 与 `office` |
| 用户 | Administrator；属于此前用户指示允许的备用路径，但不符合冻结 CC 的普通业务用户条件 |
| 操作及页面结果 | 发送合成报价导出任务；页面先显示 `AI is thinking...`，随后空 Thread。新建 Thread 时弹出 `Odoo Session Expired`；未观察到 `Lost connection to AI service` 提示 |
| Provider / 工具证据 | Provider 是否收到请求 UNKNOWN；无可见 Provider 响应、Retriever/Office 执行、Candidate 或文件。不可据此判断 SSE 路由修复后的业务链成功或失败 |
| 结果 | HVR-01 BLOCKED；HVR-02/03 未执行 |
| 证据 | `evidence/CC-M4-05/browser_session_expired_hvr_attempt_20261123.txt`；浏览器交互中捕获 Session Expired 截图 |

### ATR-RUN-009 — HVR-01～03 实际 UI 试跑及交付检查

| 字段 | 值 |
|---|---|
| 日期 | 2026-11-23 |
| 类型 | Odoo UI 中的真实 Agent / Retriever / Office 场景；不代表普通用户验收完成 |
| 浏览器 | `mcp__cua_repl.js`；Codex in-app browser ID 2、Odoo tab ID 2 |
| 用户 | Administrator；违反冻结 CC 的普通业务用户验收前置条件，结果仅为管理员试跑证据 |
| Threads | HVR-01 Thread 2498；HVR-02 Thread 2499；HVR-03 Thread 2500 |
| 模型与工具 | UI 显示 OpenAI GPT-5.6 Luna / `gpt-5.6-luna`；已选 `odoo_record_retriever` 与 `office` |
| HVR-01 结果 | Agent 将“未确认”解释为 draft + sent，报告 160 条；Office 返回 `provider_export_unavailable` / `provider_response_incomplete`、`operation_executed=false`、无 artifact，4096 output tokens、48,582 ms。语义选择因措辞歧义不判为明确错误；无 XLSX，端到端 FAIL，Oracle 内容核验 UNKNOWN |
| HVR-02 结果 | Agent 先后两次 Office 规划，修正遗漏的聚合字段。最终回执：148 父记录、296 关联记录/关系对、handoff 99,362 bytes；Office 返回 `provider_response_incomplete`、无 candidate、`current_version_id=false`、4096 output tokens、42,271 ms。无最终 XLSX，端到端 FAIL；记录/关系值及文件完整性未验证 |
| HVR-03 结果 | Turn 1 Agent 声称 30 条、文件名 `草稿报价_2026-11-01至2026-11-02.xlsx`、`PARTIALLY_VERIFIED`，未下载或独立核验。Turn 2 汇总请求返回 `export_integrity_failed`，执行 false、candidate_state failed、current false、未发布；Provider 候选 SHA `7484808cb1bb44d1ba661723ff094a9dba9b4a19637fa6b761087ee00c825680`，提示 planned export worksheet 缺少 record identity column；具体工作表未检查。Turn 3 日期改为 2026-11-02 并要求保留其他条件，UI 发送后新快照中无此消息/回复；reload 后到 Odoo login 页。整体 PARTIAL / NOT PASS |
| 副作用与确认 | 未修改业务单据；未 Accept、Finalize 或下载任何文件 |
| HVR 结论 | HVR-01 FAIL；HVR-02 FAIL；HVR-03 PARTIAL / NOT PASS。没有任何一项 PASS，CC-TEST-009 BLOCKED |
| 证据 | `evidence/CC-M4-05/browser_hvr01_03_attempts_20261123.txt`；旧 AI service 与登录过期历史见上方 Evidence Inventory |
| 限制 | 工具回执中的 Provider request/response identifiers 未做 Provider 侧独立审计。登录过期后未再登录或重试，未使用登录捷径或访问凭据 |

## 13. HVR-05 第一轮实际结果（Thread 3289）

| 项目 | 结果 |
|---|---|
| 浏览器预检 | Codex 内置浏览器真实 Odoo UI；Administrator；OpenAI GPT-5.6 Luna / `gpt-5.6-luna`；Tools (2)，选中 `odoo_record_retriever` 与 `office`。截图：`evidence/CC-M4-05/HVR05/01_preflight_gpt56_tools2.png`，SHA-256 `c5215de116b89c0467843611aed794e00a4fbb9bac25c491072af80860566553`。 |
| Office 调用 | Thread 3289，call `call_Mq3lLHxpun1ysWACGY9cGQm2`；Agent 的查询选中了 project=1、2026-06-01 至 2026-09-30、state=confirm 及 4 个目标字段，但未按“入库订单”进一步限制子类型。回执声称源记录和投影行各 228；projection `VERIFIED`，Candidate 总状态 `PARTIALLY_VERIFIED`。Candidate v1114 SHA-256 `19394b80b076881c394420f07f3a63d01728c46af01f4cd2cb7e6a8254f9a8d1`。 |
| 独立 Oracle 对照 | 同一开发库 ORM 只读查询：仅按项目、日期、确认状态得到 228 条，按子类型分布为 225 条 inbound + 3 条 service；加入 inbound 类型后应为 225 条。业务范围多出 3 条 service 记录。Oracle SHA-256 `54df38aec61519283c7c85401bd8cd5fb528964b56f94c945d5dc6753bb41a44`。 |
| Provider 回执 | request `req_432701e7593f4d6481700650a1d3541d`、response `resp_0029a160b483719a016b06bd65b64c87d0884983b1516caecc`；累计 40,336 tokens，73,840 ms。来自 Odoo tool receipt；未独立保存原始 HTTP wire 请求。 |
| 拒绝及副作用 | 带解释的拒绝先返回 `review_decision_invalid`，要求单独输入决策词；随后 UI 发送精确“拒绝”，call `call_nx8RRXsYgFrVNExgTbgTX17g` 成功将 v1114 标为 rejected。Current / Last Valid 未变化；没有 Accept、Finalize 或真实下载。 |
| 判定 | HVR-05 第一轮 FAIL；后续两轮依赖无效 v1，故 NOT REACHED。失败是数据集业务范围不正确，不是 228 行内部身份投影丢失；也不能把 `projection_verification=VERIFIED` 解释为用户业务范围正确。进一步的 Agent 内部原因 UNKNOWN。 |
| 证据文件 | `01_preflight_gpt56_tools2.png` SHA-256 `c5215de116b89c0467843611aed794e00a4fbb9bac25c491072af80860566553`；`02_round1_candidate1114_wrong_scope.png` SHA-256 `360da1f1c392da9f7c9cd0c8209f9aadf4e42b0e3f79cdf2f89988a3e246152b`；`02_round1_thread_snapshot.txt` SHA-256 `2e8c94261ae534dc0727382df3ef357edc166bcbd64bbe964162574774972b76`；`03_round1_candidate1114_rejected.png` SHA-256 `09d6150868c4e10fd745bfc694f7ef05b1600fce5e654dc618c6c5386fb19d82`；`03_round1_reject_thread_snapshot.txt` SHA-256 `9abb69240eb9bb369ae72bc22ecad8d44d8b03b32a43d2fabbbde1b150b8cc40`；Oracle JSON SHA-256 `54df38aec61519283c7c85401bd8cd5fb528964b56f94c945d5dc6753bb41a44`。 |

本次 UI 登录会话在测试前已过期。依照项目本地开发环境授权，临时恢复 Administrator 登录；验收结束后使用原始加密凭据恢复认证状态，并在 Odoo shell 中核对恢复结果为真。临时密码没有进入项目文件或证据。

## 14. HVR-05 多轮关联字段修复及第二轮复测（2026-11-26）

| 项目 | 实际结果 |
|---|---|
| 本轮改动 | 仅更新现有 Office Schema 的 `collections`/关联参数说明及 Agent 每次导出前的数据依赖指引；增加多轮新增关联字段的上下文回归。未新增公开工具、模型、校验门禁、业务规则；未修改 Collector / Office 验证器。代码文件：`office_engine_m3/models/llm_tool.py`、`models/llm_thread.py`、`tests/test_silent_retrieval.py`；模块版本 `18.0.7.0.21`。 |
| 自动化测试 | `office_engine_m3`：86 tests，0 failed，0 errors。首轮新增测试因断言文本与现有指引的措辞不一致而失败；修正测试断言后全套重跑通过，未发现产品实现故障。完整日志保留首轮失败和最终通过记录：`evidence/CC-M4-05/HVR05/HVR05_00_regression_m3_86tests.log`，SHA-256 `62aeecb4df2a617af0a32fa87034d5f44c2ff950d491c97c251bd9c1fa34910e`。 |
| HVR 环境 | Thread 3307，真实 Odoo UI，Administrator，OpenAI GPT-5.6 Luna / `gpt-5.6-luna`。用户第二轮自然语言只要求增加关联入库单状态和完成日期；未提供技术模型、字段或关系路径。 |
| Office 规划 | 最终 Office call `call_TjpjD3UbO6Ockb8PaLZs67wl` 自主为 Many2one 关联声明 `collections`，取相关记录的 state/date_done；source query 保留项目、日期、状态及 inbound 类型条件；仍以 root row 保持每单一行。Collector 回执：225 root、224 relation record、224 relation pair。 |
| Provider 与数据交付 | request `req_0e39d134b55d43949ebb3a880ac246fa`；response `resp_03019b2936f73e1f016b07d31a263c87d0a38591c82197962f`；53,628 input、2,704 output、56,332 total tokens；59,936 ms。handoff SHA `de95b80d5ae8af752210ac7e6c1362f14ac442acda0f69f5ecdafd29fbffe81f`。Provider input SHA `970aaa90c223f64066d0bee8e1f7d76ea367db21a390a32c2036cf0afe3e1224`，与 v1 下载件 SHA 相同；候选输出 SHA `14eb1fe33010ef2ff7ba601a6f01ee9a4fca7f2b43a64b9467544fab58404629`。 |
| 第一轮范围及连续性 | 独立 ORM Oracle：225 条，project 1，2026-06-01 至 2026-09-30，state confirm，type inbound；当前第二轮请求保留同一业务条件。provider input SHA 指向实际 v1 下载文件；v2/v1 均 225 行且 225 个唯一 identity，记录集合完全一致。订单编号、Ref、订单日期、托盘数量逐行差异数均为 0。 |
| 关联数据核验 | ORM：224 个关联入库单、224 个父子对、1 单无关联；picker 状态 done=217、cancel=5、draft=2，done 且有 date_done=217。下载 v2 中“是否完成入库”是=217、否=8，匹配数 0；“入库单完成日期”217 个非空，与 Oracle 日期差异 0。 |
| 下载与版本生命周期 | v1187 经 UI Accept `call_EjSr0coynykOzJHERDFvb4p1`，Finalized `call_EPMOePEejtzLxIFJiFUiuvr8`，随后通过 Odoo UI 附件 Download 取得实际文件。下载文件 SHA 与候选 SHA 一致。Accept 后 Current/Last Valid 均为 1187。Office 验证级别仍是 `PARTIALLY_VERIFIED` / `INSUFFICIENT_EVIDENCE`；HVR 值核对结论来自独立 ORM Oracle，不改变其验证语义。 |
| 输出差异 | v2 表头为“入库单完成日期”，任务原措辞为“入库单生效日期”；数据匹配已确认的 date_done 口径。保留该显示名称差异，不宣称字面完全一致。 |
| 证据 | `evidence/CC-M4-05/HVR05/HVR05_00_regression_m3_86tests.log`；`HVR05_11_round2_candidate1187_result.png`；`HVR05_11_round2_thread3307_snapshot.txt`；`HVR05_12_round2_finalized_downloaded.png`；`HVR05_12_round2_finalized_thread3307_snapshot.txt`；`HVR05_12_round2_v1187_download.xlsx`；`HVR05_12_round2_oracle_comparison.json`。 |
| HVR-05 当前判定 | 第二轮业务数据和连续性 Oracle 核对通过（表头差异单独记录）；内建 verifier 仍为 PARTIALLY_VERIFIED。第三轮已在同 Thread 发出，Agent 要求澄清“入库单级目标位置”或“明细行目标位置”；待负责人给出业务口径，尚未执行。HVR-05 整体未完成，CC 不关闭。 |


## 15. HVR-05 第三轮 Candidate v1284（2026-11-27，下载阻断）

| 字段 | 结果 |
|---|---|
| 实际路径 | Odoo UI Thread 3307 → 真实 GPT-5.6 Luna Provider → `odoo_record_retriever` → Office `export_records`。未向 Agent 提供技术字段或预计算业务结果。 |
| Provider 回执 | request `req_f675b4b518c5484d8f822572c62d7eae`；response `resp_0b92e759954f3189016b08dce4ed9887d09951f4bd7b833e9d`；14,067 input / 3,107 output / 17,174 total tokens；79,348 ms。来源为 Odoo 调用回执，不是独立捕获的 Provider wire body。 |
| Collector / Handoff | 回执报告 225 根订单和 708 条关联数据；这些数量不足以证明每条关系或目标位置归属准确。 |
| Candidate | v1284，附件 ID 14642，SHA-256 `01cc31f26b7f0d988bf9b308fe748e3cc2665d08c120a6a1a87317fdaa531892`，状态 `PARTIALLY_VERIFIED`。没有本地实际下载件。 |
| 下载调用 | Browser 插件在页面可见链接 `sandbox:/web/content/14642?download=true` 上调用 `downloadMedia()`，返回 URL 策略拒绝：仅允许 HTTP/HTTPS，未授予该协议网络出口；原始错误明确禁止直接 HTTP、curl、ORM、原始 CDP 或其他浏览器表面绕过。完整记录：`evidence/CC-M4-05/HVR05/HVR05_50_browser_download_policy_block_20261127.txt`。 |
| 生命周期与验收 | 尚未 Oracle 核验；未 Accept、未 Finalize、未发布，Current 保持 v1187。HVR-05 第三轮 BLOCKED，业务结果 UNKNOWN。按用户指定顺序，HVR-04 补测尚未开始。 |
| 回归 | 本次未改产品代码、未重复已通过的回归。前序关系规划修复的 3 项定向回归证据见 IHR-024 引用的 HVR05_45/46 日志；它们不替代真实文件 Oracle。 |


## 16. HVR-05 第三轮下载与关联计数复核（2026-11-27）

| 项目 | 结果 |
|---|---|
| 手工下载文件 | `HVR05_52_round3_manual_download.xlsx`，16,228 bytes；SHA `41cb4abe5357e39ad5f3fe517284701530d3956175d416dfa234aca055d6b14f`。Candidate v1284 回执 SHA 为 `01cc31f26b7f0d988bf9b308fe748e3cc2665d08c120a6a1a87317fdaa531892`，不匹配。下载件与已拒绝 v1198 文件完全一致，不能作为 v1284 验收件。 |
| ORM 范围 | `odoo18e_llm` 只读 ORM，UID 1；v2 225个身份全部存在，精确业务范围计数225。未执行写入。 |
| 708 关系计数 | 354条 `world.depot.inbound.order.product` + 354条 `world.depot.inbound.order.products.pallet`。托盘位置字段 `cspaceid` 的非空数为0。 |
| 4,547 关系计数 | 224个 `stock.picking` 下4,547条唯一 `stock.move.line`；`location_dest_id.complete_name` 非空4,547条。按每单比较已有 `HVR05_35` Oracle，明细计数及目标位置集合差异均为0。 |
| 解释 | 两个数字代表不同关系子图，不是同一关系的分页差异。v1284 实际 Office 计划读取产品/托盘及 `cspaceid`，未读本次行级目标位置对应的库存移动明细；因此候选计划不满足业务数据依赖要求。详细路径和证据见 `HVR05_55_round3_download_and_orm_relation_audit_20261127.md`。 |
| 处置 | v1284 未 Accept / Finalize，Current 保持1187。文件版本未匹配，暂不作 v1284 输出正确性判断。HVR-04 尚未开始。下载件来源不匹配的具体原因 UNKNOWN；不改产品下载机制。 |

## 17. 补充 HVR 结果（2026-11-27；仅追加）

本节补充 HVR-05 第三轮及 HVR-04 新范围补测结果，不覆盖旧 Thread 2730/2807、v1284 及早期人工验证记录。本次未修改产品代码、Prompt、Schema 或下载机制；未重复运行自动化回归。

| 场景 | 结果与证据 |
|---|---|
| HVR-05 第三轮，Thread 3307 | v1285 Candidate SHA 与真实 UI 下载 SHA 均为 `09d8b0d3ab282bf96117ac282edf0bee64bd66506998d60d54a3c62720a26ac2`。Oracle：225/225身份；原7列和值全部保留；4,547条 `stock.move.line` 目标位置按订单逐项匹配，0 mismatch。正确数据路径为225订单→224 Picking→4,547 move lines；receipt 4,771=224+4,547。历史708=354产品行+354托盘行，属于另一关系子图，不是分页截断。Accept、Finalize、下载均完成。新列标题为英文 `Target Location`；Office 验证级别仍是 `PARTIALLY_VERIFIED`。Oracle JSON SHA `879b2cadf8dbde46d35e20f42df6cc6c276c336d1b41e0d1c0b34a741ce9882a`。 |
| HVR-04 第一轮，Thread 3666 | 用户澄清按订单日期并包含名称带 Hoymiles 的相关项目；Agent 通过 UI 自主查询248单。v1286 空文本到 `False` 导致校验失败；修正后 v1287 通过 UI Accept、Finalize、真实 Download，SHA `393a70debd1217e69a1b63dc052602b22eb5fea790cbfbbf44abbcdccde2b2c4`。Oracle：248个身份和5个业务列全部匹配，空值保持空白。Oracle JSON SHA `8953cbf3c0de98db452e6b458f3df4cffa1cb87defb8876ce81b9d40e50a0402`。 |
| HVR-04 第二轮内容，Thread 3666 | v1288 因旧空值变为 `False` 未通过；v1289 另有产品项格式差异并被拒绝。v1290 完成 Accept、Finalize 和真实 UI Download。文件 SHA `5b2b87d9c3e38a3af7b1ee29eb26eabe9152ebba2f5199dc0146225d467dd419`。独立 Oracle：248行/248唯一身份，旧五列与第一轮逐格不变；435产品明细逐单匹配，1张无明细订单留空。数据结果 PASS。 |
CC-M4-05 不在此处关闭。HVR-05 第三轮目标位置数据及生命周期结果已提供；HVR-04 最新补测因可见业务列隐藏而不通过，需负责人评审是否继续修复 Agent 的格式编辑规划及重测。此前历史失败与 Office `PARTIALLY_VERIFIED` 等边界保持原样。

本轮仅重跑 HVR-04 下载件的独立 Oracle 脚本，未重跑自动化套件或 Provider。Oracle 结果仍为 `data_status=PASS`、`presentation_status=FAIL`、整体 `FAIL`；文件 SHA 与 v1290 下载件一致。当前 Oracle JSON SHA-256 为 `852bed88869eb7e2a89f181f1dba64130786ba503114ec2de0921beea546227d`。下载件的列可见性是直接业务交付失败点；修正请求未产生新 Candidate，具体请求和拒绝回执见 HVR-04 证据文件。

## 18. HVR-04 修正复测、HVR-05 关闭及 HVR-06 结果（2026-11-27）

### HVR-04

修正前 Thread 3666 中 action=edit 的工具参数被运行时按 export_records 处理并因无 tables plan 拒绝。当前 M3 分派以显式 action 决定路径，Office Schema 与 Agent 指引也说明纯工作簿编辑不需 Odoo 查询或 tables plan；修正后真实 UI 使用 edit 基于 current workbook 创建 Candidate v1324，无 Collector 重查。

v1290 业务列隐藏的文件原因已确认：XLSX 第6列 hidden=true；修正后只更改该列可见性。Candidate 与真实 Odoo UI 下载 SHA 均为 f3c193fd8568b6a5b3f4accd27857803dd6e4de7c2c3613557a6945a32a09d9e。Oracle 核对248个唯一身份、249行含表头、所有单元格与源版本0差异、产品列可见、内部身份列仍隐藏。v1290 输入 SHA 为 5b2b87d9c3e38a3af7b1ee29eb26eabe9152ebba2f5199dc0146225d467dd419。真实 UI Accept、Finalize、下载完成。Hosted Code Interpreter 的具体列属性写入语句未保存；路由失败时运行时模块快照也未保存，分别标注 UNKNOWN，不作推测。

ATR-RUN-019 真实项目 M3 测试结果：90 tests，0 failed，0 errors。原始日志：evidence/CC-M4-05/ATR-RUN-019_M3_route_fix_regression_20261127.log。

### HVR-05 关闭决定

负责人接受 HVR-05 第三轮并批准关闭。以既有 v1285 Oracle/真实 UI 结果为依据；英文表头 Target Location 被负责人指定记录为非阻断缺陷。没有重跑或改写已完成的 HVR-05 证据。

### HVR-06 当前试跑

Thread 3784 的候选 v1325（SHA-256 3cc46efff1e7cdae1f8caf9f52258cf2abcdc62cc31b6e0240eb34d335ccfaa3）被真实 UI 拒绝，因为仅含出库订单、出库明细和非月度汇总，缺少入库明细与规定的月度汇总/订单计数。

Agent 后续口头报告的443条入库及1,546条出库与独立 ORM Oracle 不符。相同业务条件下 Oracle 为入库基础228（inbound 225、service 3），出库基础619（outbound 619、service 0）；对应产品明细为354和1,174。见 evidence/CC-M4-05/HVR06_05_scope_oracle_20261127.md。

后续关联查询返回 INVALID_QUERY。Assistant 说明指出字段参数名被格式化为“fields [”，但原始 Provider tool arguments 未持久化，不能独立确认究竟由模型生成还是中间序列化造成。没有关联明细 handoff 或新 Candidate，因此月度汇总与实际文件未验证。HVR-06 当前 FAIL / 未完成，没有接受或发布文件；本项不把工具调用错误错误归为已证实的产品解析器缺陷。

详见真实 UI 对话快照 evidence/CC-M4-05/HVR06_04_retrieval_invalid_query_20261127.txt 及截图、独立计数 Oracle。CC-M4-05 继续开放，不能以 HVR-05 关闭替代 HVR-06 验收。



## 19. HVR-06 Thread 3786 多根导出续测（2026-11-27，仅追加）

| 验证项 | 实际结果 |
|---|---|
| UI / Provider | Thread 3786；真实 Odoo UI；Administrator；OpenAI GPT-5.6 Luna；两个目标工具已选。快照 SHA `ce65df0b54d34aaa41a8a6b7766af735c143b716aea8498ac7e246b6c7085a4c`；截图 SHA `f8a6ca33fb39c96321e736a348573c7963dcee98b6ffd78078883b4c1fe7382e`。 |
| Retriever 范围 | 消息534670：入库225/225；534672/534674：出库500+119=619/619。独立 ORM 产品明细数354/1,174。 |
| Office 调用 | 消息534676 因输出来源字段未选中/出库源未声明而拒绝；534698 因入库根上不存在的出库关系边而拒绝。无文件生成。实际参数与错误摘要见 `HVR06_07_thread3786_tool_trace_20261127.json`，SHA `ea668a61bae6dcd537729ef48d0d16d05a334be567c8ca0f96e6910177469b12`。 |
| 查询声明准确性 | 在最后用户轮次534700后，只有 discover 消息534702，没有两类数据 search 或 Office 请求；assistant 534704 声称本轮重新取得完整数据与工具日志不一致。 |
| 契约分析 | Collector 只接受一个 root query 及其真实显式关系边。ORM/Registry 覆盖检查未发现完整共同根：statement.period 0/0；stock.picking 224/225 inbound、616/619 outbound；其他共同关系对象对目标集覆盖0。机器报告 `HVR06_08_common_root_coverage_20261127.json` SHA `82eba9ad47f0797a54d5fa8a42567e762ec4931b2167250662cf3b7ed363667f`。 |
| create 方案边界 | fileless create 可附加本轮 Retriever 数据，但直接建初始 Current；M3 Prompt 和冻结 T-M3-VERSION-001 禁止用该例外进行 Odoo 记录导出。未调用 create，没有越过 Candidate 门禁。 |
| 验收 | 没有 Candidate/XLSX；未进入明细级业务核验、月度聚合、Accept/Finalize/下载。HVR-06 FAIL / 未完成；不将其归为 Provider 产出缺陷或校验器误拒。代码及自动化测试未改/未运行。 |

详细的逐步 RCA、实现位置、事实与 UNKNOWN 区分见 `evidence/CC-M4-05/HVR06_09_multi_root_export_root_cause_20261127.md`。旧 HVR-06 证据不覆盖。


## 20. HVR-06 Thread 4179 在 CC-M3-06 关闭后的真实 Agent UI 续测（2026-11-27）

本节只记录当前真实 UI 续测的阶段证据；不覆盖旧 HVR-06 运行。CC-M3-06 已按负责人批准关闭，本次用于观察自主 Agent 是否能把多根能力用于原始仓储汇总任务。

| 项目 | 结果 |
|---|---|
| 运行环境 | Thread 4179，Administrator，真实 Odoo UI，OpenAI GPT-5.6 Luna / `gpt-5.6-luna`；Retriever 与 Office 均已绑定。业务口径为 HOYMILES 主项目、订单日期2026-06-01至2026-10-01（不含）、已确认、入库与出库、排除服务及测试项目、按产品数量。 |
| 根查询 | Retriever 544819 取得225/225入库；544821/544823取得500+119=619/619出库。独立 ORM Oracle 与根记录结果一致。 |
| 入库关系规划 | Retriever 544833 取得354条父级入库产品行；Oracle证实直接产品关联为空，但其下354条产品明细都有真实产品关联。Agent没有调用该下一层明细关系，故入库输出列数据依赖未满足。 |
| 出库页完整性 | 首次出库明细查询返回1200行，其中1174唯一、26重复；按 Oracle 比较缺7、多7。范围重试返回1173唯一行，Oracle为1174；缺2、多1，另有1个范围外订单。父订单ID `in` 列表各页大小分别617/627/627和626/627/628，count随调用变化。 |
| Office阶段 | 没有 Office 调用；因此没有多根 handoff、Hosted CI 输出、Candidate 或工作簿；工作表内容、月度汇总、Accept/Finalize/下载均未到达。 |
| 用户可见消息 | 最终答复展示技术模型/字段/关联名，并把父级字段为空说明成没有可验证产品来源；Oracle 已证明真实产品子行存在。作为 P06 交互边界问题单独记录，不归因为 Collector/Handoff。 |
| 结论 | 根查询通过；Agent 未继续沿入库子级关系取产品，且分页参数未保持同一父记录集合。真实业务任务没有完成，HVR-06 FAIL / 未完成。不能据此判定 CC-M3-06 的 Collector/Handoff 集成失败，因为本轮未调用 Office；M3-06 的组件集成 PASS 也不能替代 HVR。 |
| 证据 | `evidence/CC-M4-05/HVR06/HVR06_12_thread4179_execution_20261127.md`；脱敏参数和身份统计 JSON SHA-256 `4424d61bf275958b788402cd815f9497e02b661f0d498810029895f0845d85eb`；最终 UI 截图 SHA-256 `8c960c1075cd15ad15948322906c4fb06cd08401738b6d1564a45a3a8fa6324f`。Provider HTTP request ID 未从持久化线程取到；Tool Call ID 见 JSON。 |
