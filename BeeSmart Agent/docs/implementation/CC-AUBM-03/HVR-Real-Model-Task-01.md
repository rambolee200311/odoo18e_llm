# HVR-Real-Model-Task-01 — GPT-6 Luna Hosted CI Usage 任务报告

| 属性 | 内容 |
|---|---|
| 日期/环境 | 2026-12-14；本地 Docker Odoo `127.0.0.1:8070`，数据库 `odoo18e_llm` |
| 执行用户 | 普通内部用户 `tv-private-skill-b` |
| 模型 | `gpt-6-luna`，由该 Odoo 环境实际返回 |
| 状态 | Task 与 Response 完成；Usage 完整；费用 partial |
| 台账证据 | [ledger extract](evidence/HVR-RUN-001-ledger-extract.json)、[合成输入](evidence/aubm_synthetic_ci.csv) |

## 1. 任务与调用链

输入为只有三行数值的合成 CSV。用户实际提交的文本为：“请使用 Python tool / Code Interpreter 读取附件 aubm_synthetic_ci.csv。计算数据行数、value 列的精确合计，并返回简短结果。请说明使用了 Hosted Code Interpreter；不要调用业务 API。”模型返回：“数据行数：3；value 列精确合计：6.00。已使用 Hosted Code Interpreter 读取并计算；未调用业务 API。”

```text
普通用户 UI
  → POST /wd_agent/send（Odoo 登录会话与 CSRF）
  → Odoo controller 持久化 Thread/Message/附件并检查月预算
  → Agent Runtime 创建 Usage Run 和 pending Response 独立台账记录
  → OpenAI Responses API streaming create（gpt-6-luna，code_interpreter enabled）
  → Hosted Code Interpreter 读取合成 CSV
  → response.completed；Runtime 收到 Usage、tool/container facts
  → Usage Ledger 独立保存完成状态与 Response facts
  → Pricing 写入 Response snapshot，Run aggregate 刷新
  → Odoo SSE 返回结果给 UI
  → Analytics/Spend/Budget 使用最新 snapshot 的精确值
```

运行入口为 [Controller `/wd_agent/send`](../../../wd_agent/controllers/main.py#L84)、[Responses Runtime](../../../wd_agent/models/agent_runtime.py#L251)、[Responses request 及完成事件处理](../../../wd_agent/models/agent_runtime.py#L698)、[独立 Usage Ledger](../../../wd_agent/models/usage_ledger.py#L180)。

## 2. 持久化与执行事实

| 字段 | 实际值 |
|---|---|
| Thread / Conversation | Thread 36774；Conversation `conv_6b1f63c6d85081978ec30b3dc53f8f6d036081d3023867f3` |
| User Message | 1436，附件 `aubm_synthetic_ci.csv` |
| Usage Run | record 196；Run ID `560a46fb31724852aa944371699fc007`；task_status `completed` |
| Run 时间 | 2026-12-14 03:34:28–03:34:48 UTC；Runtime elapsed 19,243 ms |
| Response | record 208；`resp_036081d3023867f3006b1f63c9b7988197991636b420a0377e`；request sequence 1；status `completed` |
| Response 时间 | 2026-12-14 03:34:32–03:34:48 UTC；Response elapsed 15,442 ms；Controller request elapsed 20.074 s |
| Responses 请求 | 1 次成功完成；随后为取证 GET 读取已存 Response（HTTP 200、状态 completed），未生成第二个模型响应 |
| Function Calls | 0 |
| Hosted CI Calls / Session | 3 次 / 1 个唯一 session；session container reference 的 SHA-256 见 ledger extract |
| Usage 字段 | input 18,110；cached read 0；cache write 16,619；output 441；reasoning 97；total 18,551 |

Assistant SSE/UI 返回结果；Run、Response 和 message `usage_json` 都可持久读取。没有 Odoo Worker termination、HTTP timeout 或事务回滚；没有重试、中断或失败。

## 3. 每 Response 成本明细

本次请求未传 `prompt_cache_options`。Response 返回了汇总 `cache_write_tokens=16,619`，没有返回 TTL 子分类；按 OpenAI 文档，Responses 30m 是默认 cache-write 生命周期，因此应用 30m 价。GPT-6 Luna Standard 价格为 input `$0.10/M`、cached input `$0.01/M`、30m cache-write `$0.125/M`、output `$0.50/M`。官方文档也明确输入费用按 uncached/cached/cache-write 分类计，Cache Write 不是在完整 Input 之上额外加收。[Prompt Caching](https://developers.openai.com/api/docs/guides/prompt-caching)、[API Pricing](https://developers.openai.com/api/docs/pricing)、[Responses retrieve schema](https://developers.openai.com/api/reference/resources/responses/methods/retrieve)。

| 计价行 | 数量 | 生效价格版本 | 精确金额 |
|---|---:|---:|---:|
| Uncached Input | `18,110 - 0 - 16,619 = 1,491` | price 118, revision 1，`$0.10 / 1M` | `$0.0001491` |
| Cached Input | 0 | 0 tokens，not applicable | `$0` |
| Cache Write Input | 16,619 | price 120, revision 1，`$0.125 / 1M` | `$0.002077375` |
| Output | 441 | price 121, revision 1，`$0.50 / 1M` | `$0.0002205` |
| Hosted CI Session | 1 | 找不到适用本地价目 | `rate_missing` |
| **已知费用** | | | **`$0.002446975 USD`** |

费用状态为 `partial`，`pending_usage=0`、`rate_missing=1`。没有把未定价 Hosted CI 当成零，也没有用 3 次代码调用替代 session 定价；总真实费用仍未知。此本地计算是内部估算，不是 Provider 月账单对账。

## 4. 快照历史、修正和预算审计

| Generation | ID | Trigger | 状态/金额 | 说明 |
|---|---:|---|---|---|
| 1 | 281 | `pending` | pending / `$0` | 请求开始时的待核实快照。 |
| 2 | 282 | `response_finalized` | partial / `$0.004108875` | 历史错误：把完整 18,110 Input 都按 uncached 计价，又另计 16,619 cache-write。保留不改。 |
| 3 | 356 | `calculation_correction` | partial / `$0.002446975` | 当前 latest；按官方字段拆分重新计算。 |

管理员建立 budget 37：initial limit `$0.004108875`，再通过 adjustment 5 加 `$0.01` 验证达到额度时阻止新任务、余额转正时恢复。成本更正后，预算额度和调整历史不回写；current limit `$0.014108875`、known consumed `$0.002446975`、remaining `$0.011661900`。Analytics 与 Budget 仅汇总 Generation 3 一次。

历史 Gen 2 使 80%/100% 站内提醒记录 36/37 于 2026-12-14 03:41:49 UTC 发送。更正后不再达到阈值。已发送提醒保留为审计历史、不撤回；校正过程没有重复发送。用户需判断这项历史运营偏差是否可接受。

## 5. HVR 结论和不确定性

- Task/Response 成功、Usage 持久化和真实 Hosted CI 调用均有本地记录。
- 已知 GPT-6 Luna token 费用按有效官方价目精确计算；CI session 价缺失，因此总费用未定，状态按设计保留 `rate_missing`。
- 最初 HVR 对错误成本 Generation 2 进行过一次预算提醒；这段真实历史不能重写。最新 corrected snapshot、dashboard 和预算合计已验证。
- 未读取或发送任何真实客户业务数据；未将本地测试任务与 OpenAI Platform 月度账单做对账。

