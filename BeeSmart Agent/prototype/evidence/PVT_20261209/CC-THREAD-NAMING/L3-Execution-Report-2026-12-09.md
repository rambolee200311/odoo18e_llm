# CC-THREAD-NAMING — L3 真实 UI 任务与调用链路报告

## 结论

环境：本地 Docker Odoo 18 CE（`odoo18e_llm`），真实 Agent UI `http://127.0.0.1:8070/odoo/action-969`，GPT-6 Luna，Thread ID `24569`。Thread 使用 Auto 知识选择。

技术场景结果：首次同一 Responses Run 生成并保存语义标题；用户手工命名后，后续成功任务及页面刷新/重新打开均保留手工标题。第二个后续 Run 在本地结果及 List View 已创建后，末次 Responses 请求发生 `GeneratorExit`，任务未向用户完成交付。按“不重提已执行任务”要求没有重试。因此五项 L3 场景未全部完成，L3 总体为 **PARTIAL**。业务数据未作独立核验，交由用户判断。

完整脱敏逐事件证据见 [Runtime Trace JSONL](runtime-trace-sanitized.jsonl)。其中保留 Responses 请求结构、Input/Output、工具参数/结果、Token、缓存 Token、耗时和错误；移除不透明的加密 reasoning payload。

## Run 01 — 首次查询与自动标题

- Run / Message：`b24daa38b5b1432baadb8ee114843bdb` / `283`。
- 用户原文：`查询 Sunrise 当前库存`
- Manifest：Auto；`mapping.stock` v1 与 `skill.stock` v1；正文哈希分别为 `86487804…05df7`、`da523aa2…36c00`。Manifest SHA-256：`76f168fc…3c1a07`。
- Runtime 结果：标题 `Sunrise当前库存查询`，`title_state=auto`。标题标记与首个正常 Responses 输出一起出现；最终浏览器回复未含标记。
- 4 次 Responses：

| Req | Input / Output / Cached tokens | API 耗时 | 模型输出 / Function Calling |
|---|---:|---:|---|
| 1 | 8,890 / 618 / 0 | 9,179 ms | 输出内部标题标记及进度文本；同一响应调用 `describe_model` ×3（`stock.quant`、`stock.quant.package`、`project.project`）。 |
| 2 | 10,113 / 292 / 8,887 | 5,314 ms | `search_records`，模型 `stock.quant`，当前用户 ORM，本地结果模式；返回 `result_ref`，日志记录源/结果数量 41。 |
| 3 | 10,461 / 148 / 10,110 | 5,274 ms | `create_recordset_view`，List View，返回 `/odoo/action-1217`。 |
| 4 | 10,731 / 100 / 10,458 | 4,056 ms | 普通最终答复，交付 `/odoo/action-1217`。 |

- 合计：4 Responses、5 Function Calls；输入 40,195，输出 1,158，缓存输入 29,455；Run 27,016 ms。Function 本地执行约 686 ms（5、4、5、470、202 ms）。
- 浏览器打开 `http://127.0.0.1:8070/odoo/action-1217`；页面标题显示 “Sunrise 当前库存”。只确认页面可打开，没有检查或判定业务记录正确性。

## Run 02 — 自动标题后的同 Thread 后续查询（未完成）

- Run / Message：`cb1dbdeddbee48dd80ac5d554d3dac4b` / `285`。
- 用户原文：`再把范围收窄到当前可用库存数量大于 0 的记录，其他条件保持不变。`
- Manifest：Auto；`mapping.stock` v1、`skill.stock` v1；Manifest SHA-256 `ecf9b838…5404a`。该 Run 未包含首轮标题生成约定；UI 在手工改名前仍显示自动标题 `Sunrise当前库存查询`。
- 调用及结果：

| Req / FC | Input / Output / Cached tokens | 耗时 | 链路 |
|---|---:|---:|---|
| Req 1 / FC 1 | 10,788 / 710 / 0 | 8,485 ms；工具 11 ms | 首次 `search_records` 尝试计算 `available_quantity`，工具返回结构化 `invalid_expression` 错误：`Each operand must reference one prior column or numeric constant.` |
| Req 2 / FC 2 | 11,545 / 307 / 10,785 | 5,265 ms；工具 210 ms | 模型调整 `search_records` 参数后成功，返回本地 `result_ref`，日志数量 41。 |
| Req 3 / FC 3 | 12,378 / 97 / 11,542 | 4,069 ms；工具 345 ms | `transform_result` 对 `available_quantity > 0` 筛选并排序，返回新 `result_ref`。 |
| Req 4 / FC 4 | 12,988 / 174 / 12,375 | 5,027 ms；工具 68 ms | `create_dataset_view` 创建 `/odoo/action-1218`，工具返回行数 41。 |
| Req 5 | Token 未返回 | 2,138 ms | `responses_request_failed`，异常 `GeneratorExit`；Run 以 `runtime_aborted` 终止，没有模型最终答复或用户可见链接。 |

- 合计：5 次 Responses 尝试（4 次返回 Token）；4 次 Function Calling，其中首次调用失败、后续三次成功。已返回 Token 合计：输入 47,699、输出 1,288、缓存输入 34,702；Run 26,433 ms。已记录工具执行约 634 ms。
- UI 提示请求未完成。内部创建了 action 1218，但没有向用户交付，且没有人工打开或检查业务数据。本 Run 记为 **INCOMPLETE / INTERRUPTED**，没有重试。
- 中断后 UI 快照未显示该 Run 的用户/助手消息气泡；后续 Run 的模型输出沿用了“可用数量大于 0”的筛选条件。只记录两项可见证据，不推断其间的 Conversation/事务根因。

## Run 03 — 手工改名后的后续任务与持久化

- Run / Message：`764ba8989c684fc793096253f2bcd125` / `286`。
- 用户原文：`请将当前 Sunrise 库存列表按库位和产品名称升序排列，并保留现有筛选条件。`
- 手工操作：通过 Agent UI 将名称改为 `Sunrise 库存复核`，保存后界面提示“Thread 名称已更新”。该后续任务结束后，标题仍为手工名称。
- Manifest：Auto；`mapping.product` v1、`mapping.stock` v1、`skill.stock` v1；Manifest SHA-256 `dfe4a473…49fd71`。
- 4 次 Responses：

| Req | Input / Output / Cached tokens | API 耗时 | 模型输出 / Function Calling |
|---|---:|---:|---|
| 1 | 13,962 / 443 / 0 | 6,775 ms | `search_records` 建立本 Run 的本地结果集。 |
| 2 | 14,931 / 92 / 13,959 | 5,943 ms | `transform_result` 筛选 `available_quantity > 0`，并按库位、产品名称排序。 |
| 3 | 15,534 / 107 / 14,928 | 4,957 ms | `create_dataset_view`，返回 `/odoo/action-1219`。 |
| 4 | 15,801 / 69 / 15,531 | 4,469 ms | 正常最终答复及 List View 链接。 |

- 合计：4 Responses、3 Function Calls；输入 60,228，输出 711，缓存输入 44,418；Run 22,506 ms。工具本地执行约 279 ms。
- 浏览器打开 `http://127.0.0.1:8070/odoo/action-1219`；确认 Odoo List View 页面可访问，没有核对记录集合、字段值或业务正确性。
- 随后刷新 Agent 页面，并从侧栏重新打开 `Sunrise 库存复核`。标题及已完成的首次、第三次任务消息均仍可见。截图见 `task-3-post-manual-rename.png`、`list-view-task-3.png`、`reopened-manual-title.png`。

## 效率与失败归因

- **标题开销**：首轮标题随 Req 1 的普通输出携带，Runtime Trace 仍只有正常 4 次 Responses 和 5 次 Function Calls；没有标题专用请求或 Function。测试夹具还证明工具续调沿用相同 Instructions。
- **有用调用**：首 Run 的模型描述、ORM 查询、List View 建立及普通最终答复都完成用户任务所需链路；第三 Run 的查询、筛选/排序和 Dataset View 与后续请求相符。
- **重复/恢复调用**：Run 02 的第一次 `search_records` 因计算表达式技术错误失败。模型调整参数后再次调用并成功，这次重复调用是错误恢复，不是额外业务重试。Run 03 又读取并物化了本地数据集；相比复用先前结果这可能更长，但本次 Trace 不能证明跨 Run `result_ref` 可安全复用，也不能把该观察变成 Runtime 规则。
- **未完成链路**：Run 02 的 Dataset View 工具已返回，但末次 Responses 请求以 `GeneratorExit` 结束，未形成用户可见最终答复。可见日志只确认生成器异常和 Run 中断，不能据此判定是模型、浏览器连接或服务端异常的根因；本 CC 不改 Runtime。
- **上下文和性能**：新 Run 的首个输入 Token 从 8,890 增至 10,788、再增至 13,962；后续上下文继承带来增长，缓存输入占比较高。API 请求等待占主要耗时，工具本地处理时间低于约 0.7 秒/Run。实际费用未从 Runtime 记录中取得，未估算。
- **可能更短链路**：字段说明若能直接由适用 Mapping 提供，可减少相应元数据探索；跨 Run 是否复用先前 Dataset 需由现有产品契约/模型行为证据决定。本次不提出产品改造或强制路径。

## 验收状态

- 首次任务自动命名、无标题标记污染、链接可打开：技术场景通过。
- 自动标题下后续 Run 标题保持：Run 02 的标题保持不变，但 Run 本身未完成，场景记为部分通过。
- 用户手工改名、后续成功任务不覆盖、刷新和重新打开后保留：通过。
- 五项 L3 场景未全部通过，CC 总体 L3 状态为 **PARTIAL**。业务结果未由开发者核对，等待用户验收。
