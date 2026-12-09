# CC 实施报告：Knowledge 注入机制修复

**日期：** 2026-12-09
**目标环境：** 本机 Docker Ubuntu 24.04 / Python 3.11 / Odoo 18 CE，数据库 `odoo18e_llm`
**模块：** `wd_agent 18.0.1.0.17`

## 交付结论

本次实现按要求将当前 Run 选出的 Knowledge Block 从用户 `input` 移至 Responses API 顶层 `instructions`。每个 Run 在首次 Responses 请求前组装一次静态 `_INSTRUCTIONS` 与该 Run 的 Knowledge Block，后续 Function Calling 续调复用同一字符串和 SHA-256。知识选择、Manifest、权限、Conversation 和 Function Schema 均未改动。

定向 Runtime 回归通过。真实 PVT-10 四轮任务均由 GPT-6 Luna 完成并交付原生 List View，四个链接均在真实浏览器打开。业务数据由用户判定，本次没有进行业务数据核对。全模块测试未全绿，未将无关失败扩展为本 CC 的修改。

## 实现内容

- [agent_runtime.py](/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart%20Agent/wd_agent/models/agent_runtime.py:204)：`_prepare_user_input_with_manifest` 将 `knowledge_block` 独立返回；`user_input` 只保留任务、现有页面上下文和附件说明。`run_turn` 在循环外构造一次 `instructions` 并计算 SHA-256。
- 同文件的 `_stream_response` 将传入的同一 Instructions 放入每次 `responses.create` 的顶层 `instructions`。每个 `responses_request_started` 事件继续记录脱敏后的实际请求载荷，并新增 `instructions_sha256`、`instructions_characters`；同一事件保留当前 Run 的 Manifest SHA-256、Knowledge Block SHA-256、知识来源及版本证据。
- [test_runtime_knowledge.py](/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart%20Agent/wd_agent/tests/test_runtime_knowledge.py:162)：覆盖 Knowledge 不再进入用户 input、Knowledge Block/Manifest 哈希对应已发布知识、诊断写入失败回退，以及 Function Calling 续调保持完全相同的 Instructions。
- [test_knowledge_catalog.py](/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart%20Agent/wd_agent/tests/test_knowledge_catalog.py:311)：更新 Catalog 版本切换测试，确认版本正文只在独立 Knowledge Block 中变化，用户 input 不变。

静态 `_INSTRUCTIONS` 内容、Mapping、Skill 正文、四种知识选择规则、工具定义、Runtime 架构及 Conversation ID 管理均未修改。未新增模型、字段、数据迁移或清理历史 Conversation。

OpenAI 当前文档将顶层 `instructions` 定义为系统/开发者指令，并说明它只适用于提交该参数的请求；Conversation 保存跨 Response 的 item 历史。因此 Runtime 在每个 Response 和同一 Run 的续调中显式复用 Instructions，同时继续使用原 Conversation 保存用户、助手及工具历史。[Responses API Reference](https://developers.openai.com/api/reference/resources/responses/methods/create) · [Conversation state](https://developers.openai.com/api/docs/guides/conversation-state)

## 验证记录

| 验证 | 结果 | 证据 |
|---|---|---|
| Python 编译检查 | PASS | `test-results.json` |
| `git diff --check` | PASS | `test-results.json` |
| Runtime Knowledge 测试类及 Catalog 当前发布版本回归 | PASS，13 项 | `test-results.json`；命令含 `/wd_agent:TestWdAgentRuntimeKnowledge` 及 `test_runtime_uses_the_current_published_catalog_version` |
| 全模块 `wd_agent` 测试 | PARTIAL，63 项中 3 failed、7 errors | `test-results.json` |
| 本地 Docker Odoo 服务恢复 | PASS，`127.0.0.1:8070/web/login` 返回 HTTP 200 | `test-results.json` |

全模块测试的已观察失败不属于本次修改范围：Docker 本地未配置预加载 Python Worker 镜像，相关测试返回 `script_sandbox_unavailable`；Catalog 静态迁移测试期待 11 个资产但实际统计 6 个并报告 5 个数据库已发布 Skill 内容冲突；一个 ACL 回归 fixture 创建 `res.partner` 时未填当前 Registry 要求的非空 `autopost_bills`。未修改 Worker、Catalog 正文、用户数据或该 fixture。针对本次修改的 13 项定向回归随后单独通过。

## 架构评审：负向架构原则逐项对照

| 原则 | 判定 | 本次依据 |
|---|---|---|
| NP-01 不建设替代 LLM 的本地任务规划器 | 符合 | 只调整 API 参数位置。 |
| NP-02 不预先设计未知用户任务的解决方案 | 不适用 | 未定义任务求解路径。 |
| NP-03 不以本地工程补偿所有模型能力不足 | 符合 | 未新增模型能力补偿逻辑。 |
| NP-04 不让 LLM 反复探索企业已经掌握的知识 | 符合 | 复用现有知识选择结果，不改选择规则。 |
| NP-05 不用复杂 Prompt 替代业务知识 | 符合 | 静态指令原文不变；Knowledge 正文仍来自 Catalog。 |
| NP-06 不针对单一验证任务编写专用 Skill | 符合 | 未改 Skill。 |
| NP-07 不过度建设知识管理平台 | 符合 | 未新增知识管理能力。 |
| NP-08 不将完整业务数据集提交给 LLM | 符合 | 不改 ORM/Workspace 数据路径。 |
| NP-09 不以任意行数限制替代完整数据处理能力 | 不适用 | 不涉及行数限制。 |
| NP-10 不重复建设 ERP ORM 和数据库能力 | 符合 | 未改查询实现。 |
| NP-11 不将临时数据处理与正式业务数据耦合 | 不适用 | 不涉及数据处理或写入。 |
| NP-12 不建设替代 Python 的数据处理引擎 | 符合 | 未新增处理引擎。 |
| NP-13 不让 LLM 承担大规模数据计算执行 | 符合 | 未改变数据加工路径。 |
| NP-14 不将复杂度转移到中间层 | 符合 | 没有中间层或新协议。 |
| NP-15 不建设替代用户判断的业务验证器 | 符合 | 未核对或判断业务数据。 |
| NP-16 不将业务风险与技术风险混为一谈 | 符合 | 仅验证请求序列化、追踪及 UI 可达性。 |
| NP-17 不过度限制隔离区内的智能执行 | 不适用 | 不涉及 Worker 隔离。 |
| NP-18 不允许智能程序直接污染正式业务数据 | 符合 | 未新增业务写入能力。 |
| NP-19 不重复建设 ERP 已有的结果展示能力 | 符合 | 仍由现有 Odoo List View 交付。 |
| NP-20 不强制所有任务采用同一条执行链路 | 符合 | 未改变已有工具路径。 |
| NP-21 不将单次任务失败直接转化为开发需求 | 符合 | 只实施已批准的注入修复。 |
| NP-22 不将开发验证要求转化为生产运行时门禁 | 符合 | 测试不进入 Runtime。 |
| NP-23 不因诊断记录失败阻断用户任务 | 符合 | 保留已有 Manifest/日志回退；无新增日志门禁。 |
| NP-24 不重复建设和重复验证已经成立的能力 | 符合 | 复用 Runtime、Catalog、Manifest、Conversation 及 View Generator。 |
| NP-25 不在完整业务功能形成前强制人工验收 | 不适用 | 不改变现有验收流程。 |
| NP-26 不以架构先进性为理由扩大产品范围 | 符合 | 修改局限于 Knowledge 参数传递。 |
| NP-27 不将架构设计原则转化为新的工程门禁 | 符合 | 无运行时或审批门禁。 |
| NP-28 不以底层代码复用为理由混淆 Function 语义 | 符合 | Function Schema 未改。 |
| NP-29 不让 LLM 通过反复试错理解工具隐含规则 | 符合 | 工具契约未改。 |
| NP-30 不用通用错误信息掩盖可操作的技术错误 | 符合 | 错误分类未改。 |
| NP-31 不将 Local Data Workspace 变成强制数据中转层 | 符合 | 未改现有数据来源及交付路径。 |
| NP-32 不在工具契约未经确认时将失败归因于模型能力 | 符合 | Runtime Trace 与 Manifest 用于追溯实际请求，不作模型归因门禁。 |

## 已知限制

顶层 Instructions 不会自动写入后续 Responses 请求；当前实现通过每次请求显式传入同一 Run 的 Instructions 满足模型上下文需要。Knowledge 仍会作为当前请求输入被计 Token（其中部分可缓存），此改动解决的是 Knowledge Block 不再被附加并累积进 OpenAI Conversation Items，并不消除每次请求重新提供当前 Run Instructions 的 Token 成本。原生 Conversation 继续保留历史用户/助手/工具 Items，故后续请求仍随真实对话历史略有增长。

本次只完成当前实现及 PVT-10 验证；业务数据和字段最终是否符合用户要求由用户确认。
