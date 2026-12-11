# View Generator 验证链路分析

用途：归档两次 TV-01 联系人查询验证的执行证据，为后续 TDD 设计提供依据。本文件只记录问题与观察，不提出或实施运行时修复。

## 归档证据

- `tv01-view-generator-run-2026-12-04.json`：优化前指令下的首次验证报告。
- `tv01-view-generator-rerun-2026-12-04.md`：优化指令后的重跑报告。
- `tv01-view-generator-rerun-2026-12-04.json`：重跑的逐次 Responses 与 Function Calling 诊断数据。

## 对照结果

| 指标 | 优化前 | 优化后重跑 |
|---|---:|---:|
| Runtime 耗时 | 27.973 秒 | 32.652 秒 |
| Responses 请求 | 6 | 5 |
| Function Calling | 5 | 4 |
| Token 合计 | 8,525 | 8,557 |

优化后少 1 次 Responses 和 1 次工具调用，但耗时增加 4.679 秒，Token 增加 32。减少调用数没有带来端到端耗时或 Token 改善。

## 重跑链路

Agent 输入中自动包含 Contact Business Mapping，指出联系人模型为 `res.partner`。Agent 没有调用 `discover_models`，直接执行：

1. `describe_model(res.partner)` 查询 `name, street, city, zip, country_id`。
2. `describe_model(res.country)` 查询 `name, code`，以获取关联国家模型的字段元数据。
3. `create_view` 使用 `country_id.code` 创建 List View，失败。
4. 收到工具错误后，Agent 再次调用 `create_view`，移除 `country_id.code`，成功创建 Action 973 / View 3424。
5. Agent 返回 `/odoo/action-973`，说明国家代码没有进入视图并结束。

用户任务只提交一次。第 4 步是 Agent 在同一任务内自主发起的第二次 `create_view`，并非人工重发任务。

## 待后续 TDD 处理的问题

### 字段发现与视图表达能力不足

模型发现阶段能识别 `res.partner.country_id → res.country`，也能查询到 `res.country.code`。但 Agent 把国家代码表示为 `country_id.code` 传给 `create_view` 后，工具无法接受这一字段；Agent 最终通过删除字段完成了部分视图交付。后续 TDD 需要界定关联字段的发现结果如何映射到 Odoo 原生 List View 可展示字段，并覆盖请求字段无法表达时的行为。

### 工具错误反馈不准确

`create_view` 的返回文本称“当前用户不能读取请求的记录”，同时异常信息称“一个或多个请求字段对当前用户不可用”。这把字段有效性问题表述成记录读取权限问题，可能让模型走向错误诊断。后续 TDD 需要依据实际失败原因返回准确、可操作的技术错误信息。

以上问题本轮只记录，不修改 Tool Schema、Runtime、权限逻辑、Prompt 或其他产品功能；不引入业务数据正确性核对。
