# TV-BAPI-01 Provider 费率与实际成本对账

日期：2026-12-20（Asia/Shanghai）  
目标：Ubuntu `3.79.7.8:8091`，数据库 `odoo18e_llm`  
核算模型：`gpt-6-luna`，Provider：OpenAI Responses API 官方默认端点

## 费率证据及配置

验收机 Odoo ORM 只读检查发现此前没有 `gpt-6-luna` 价格行；Provider Base URL 为空（SDK 使用 OpenAI 默认端点），API Key 已配置但凭据未读取或输出。Runtime 请求未设置非标准 Service Tier，也未设置 12 小时缓存策略。

OpenAI 官方 GPT-6 Luna 文档公布 Standard 短上下文（不超过 272K）费率：非缓存输入 USD 0.10/M、缓存输入 USD 0.01/M、默认 30 分钟缓存写 USD 0.125/M、输出 USD 0.50/M；提示缓存文档确认 Responses 默认 TTL 为 30 分钟，12 小时缓存需显式配置。官方模型发布记录为 2026-09-22，作为该修订 `valid_from` 日期。

来源：[GPT-6 Luna 官方模型费率](https://developers.openai.com/api/docs/models/gpt-6-luna)、[OpenAI Prompt Caching 与默认 TTL](https://developers.openai.com/api/docs/guides/prompt-caching)、[GPT-6 Luna 发布记录](https://developers.openai.com/api/docs/changelog)。

在 Ubuntu 验收库使用 uid 2 Administrator 和 Odoo ORM 建立以下不可变 `wd.agent.price` 记录；没有修改产品源码、使用 SQL 或改变 Provider 配置。

| Provider / Model / Condition | Metric | USD / 1M tokens | Valid From |
|---|---|---:|---|
| openai / gpt-6-luna / standard | input_uncached | 0.10 | 2026-09-22 |
| openai / gpt-6-luna / standard | input_cached | 0.01 | 2026-09-22 |
| openai / gpt-6-luna / standard | cache_write | 0.125 | 2026-09-22 |
| openai / gpt-6-luna / standard | output | 0.50 | 2026-09-22 |

## 历史及本轮成本

通过现有 Usage Cost Service 的 `missing_rate_recalculation` 机制补算原有 11 个验收机 Runs，共 71 Responses。服务追加不可变的成本快照，没有覆盖旧快照。新建 5 个 TV Run 在结束时即时计价。最终 ORM 核对发现 16 个验收机 Run 共 95 Responses、91 Function Calls；全部 `cost_status=complete`，最新快照没有 `rate_missing` 或 `pending_usage` 行。

| 验收机 Run | USD |
|---|---:|
| 23e10072f90e433481b9da76e2980915 | 0.001220105 |
| 848f214a6a194615a691a8468f89a5bb | 0.001152735 |
| eeab4aac36264da5ba0b3f4294d55a74 | 0.002630950 |
| 755c03e0aad345068e6b114eb4bfabea | 0.001766800 |
| c9e01daabd5344cc8794d377f0190bb4 | 0.004455725 |
| 481e789e657a4f7d812c5c351628b0c1 | 0.000498045 |
| 941a1f7dd0d142dab855d0083ba83907 | 0.002669720 |
| 18bba826dda0482288c2cf35e75505c5 | 0.001797865 |
| 0ff951cf01c54317bf55f9c9eb2d3270 | 0.002136965 |
| 73fe8b7df0004138aca9da11320d057b | 0.004051570 |
| ef34be92708d46a3b0973dc5fe78c6fa | 0.000554975 |
| 45bb07a91dfd494288b9ecb0afb5fa4e（TV07 Auto） | 0.004117290 |
| 123168816e594fd78ef44fd0370aada1（TV09 A） | 0.002736880 |
| 82e66fafbddf4ef5846db3aa665b1260（TV09 B） | 0.003188415 |
| c5e44fe0842a4e08a2a9ca13d50fbc9a（TV10 disabled） | 0.000631925 |
| a106bd05534b4f52aa5a236495390a40（TV10 restored） | 0.000570750 |
| **验收机合计** | **0.034180715** |

验收机 16 Runs 总计 752,966 Input（661,734 cached；90,947 cache-write）、32,333 Output、14,031 Reasoning tokens，Run 时长合计 608,523 ms。Reasoning token 已包含在 Provider `output_tokens` 中，未重复计费。Hosted CI 未启用、计费 Session 为 0。

原 TV01–TV05 报告已记录并通过的 5 个 Docker Run 成本为 USD 0.000955280、0.000630610、0.002245825、0.003503930、0.002315680，合计 USD 0.009651325；这些历史报告保留原文，不重跑。

因此，本轮 TV-BAPI-01 全部已记录的实际 Run（5 个原始 TV Runs + 验收机 6 个准备 Run、5 个原 Skill 验收 Run、5 个新增补验 Runs）总成本为 **USD 0.043832040**。在此前批准的 USD 5 Provider 预算内，核算余额为 **USD 4.956167960**。缺费率期间的历史快照仍保留；成本以补价后的最新 generation 为准，不把旧 known subtotal 0 当作零成本。

## 记账边界

- Standard 服务档位、默认 30 分钟 Cache Write 与不超过 272K 输入的费率用于本次记录；验收机所有单个 Response 的最大 input 为 13,115 tokens。
- API Function Calls、Workspace 本地计算、List View 和本地 Excel 没有另计 Provider Token 费用；没有 Hosted CI Session。
- 报告保留每个实际 Run 的成本状态与历史证据。总额包含前置/对齐期间真实发生的六个 Run，不只统计 PASS 任务。
