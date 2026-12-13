# TV-BUSINESS-API-ACCESS-01 — 真实 UI / Function / LLM 验收

状态：**PASS**（单次本地合成联系人探针）。本次证明真实 Agent Chat 已向 GPT-6 Luna 暴露已注册 Business API Function，模型自主选择并调用，固定 handler 返回地址字段，随后模型完成回答。

## 执行边界

- 环境：本地非生产 Odoo，`http://127.0.0.1:8070`，数据库 `odoo18e_llm`。
- API：`partner.lookup_address`，注册记录 ID `109`。初始 Disabled；仅在本次测试中临时启用，完成后保存为 Disabled。
- 数据：仅合成联系人 `CC04-API-TV-TEST-20261212-01`（记录 ID `78231`），不含真实联系人资料。
- 账户：UID `1344`。按用户批准短时加入 Administration/Settings，仅用于保存 Enabled 状态；随后已移除并核验不再属于该组。
- Thread / Message / Run：`34291` / `1145` / `bd95ef1f2cd43d4b50196d3b20ef5a5`。
- 模型：`gpt-6-luna`；知识模式 Auto；模型在一次真实任务内自主选择 Function。

## 实际结果

用户任务要求查询该合成联系人的通讯地址。Responses #1 返回 `business_api__partner_lookup_address` Function Call，Runtime 记录参数 Schema 为 `name: str`，固定 Function 返回 `city`、`country_code`、`country_name`、`street`、`street2`、`zip` 六个字段。Responses #2 返回最终答案：`42 Synthetic Way`、`Unit 4`、`Test City`、`TV4 0CC`、Belgium。

Runtime 共 2 次 Responses、1 次 Function；输入 / 缓存输入 / 输出 Token 为 `4,607 / 2,227 / 162`。Responses 请求耗时 `4.432s + 3.348s`，Function 本地耗时 `15ms`，Runtime 总耗时 `9.675s`。脱敏事件：[ui-function-run-2026-12-12.jsonl](evidence/ui-function-run-2026-12-12.jsonl)。

真实 Odoo UI 显示 Function 状态 `completed` 和完整合成地址响应。Agent Object Access 没有为 `res.partner` 或 `res.country` 建立 Read grant；API 成功证明该 Business API 调用链不依赖 Object Access grant。

## 调用链路分析

```text
真实 Agent Chat 输入
  → GPT-6 Luna Responses #1 自主选择 business_api__partner_lookup_address
  → Runtime 解析可信静态 Registry
  → 检查 API Enabled、固定 adapter 及参数 Schema
  → Odoo Savepoint
  → res.partner.api_lookup_address 专用入口
  → 当前用户 ORM 查询合成联系人及国家字段
  → 返回六个约定地址字段
  → GPT-6 Luna Responses #2 组织并显示答案
```

Business API handler 使用当前用户 ORM；本次没有 `sudo()`，也没有 Object grant。通过真实 UI/Function 调用验证了 API 注册与暴露、参数绑定、派发、返回字段和模型自主选择。API UI 的 Enabled 开关只参与 Agent API 专用链路；普通 Odoo 业务路径不经过此 Dispatcher，且该隔离已有定向自动化用例覆盖。

## 清理与最终状态

- `partner.lookup_address` Enabled：最终 Disabled（表单已保存并显示 Value `0`）。
- UID `1344`：临时 Administration/Settings 组已移除并复核。
- 合成联系人 ID `78231`：已归档（`active=False`），地址记录仍可恢复。
- 无 Object Read grant 被建立；未修改 Mapping、Skill、Prompt、模型策略或产品代码。

## 验收

- Function 被真实 UI 暴露：**PASS**。
- GPT-6 Luna 自主调用：**PASS**。
- 可信 API 固定绑定及 Schema 调用链：**PASS**。
- API 调用不要求对应模型 Agent Object grant：**PASS**（同时有 14 项定向自动化测试证据）。
- 测试后 API 与临时权限状态恢复：**PASS**。
