# IP-CC-04 — PVT-05 当前库存查询执行报告

## 结论

- **技术交付：PASS。** Agent 在真实 Odoo Runtime 中完成一次查询，创建原生 List View，真实浏览器已打开该视图并展示要求的列、分页与搜索控件。
- **业务结果：PASS。** 用户于 2026-12-09 确认库存数据正确，并正式关闭本轮 PVT-05。
- **运行：** GPT-6 Luna；新 Thread；Auto 知识模式；提交一次原始任务；没有人工补充、重试、代码修改或配置修改。
- **Worker：** 本任务走 ORM Local Result，不需要 Python Worker；PVT-08 的 Ubuntu Worker 环境阻塞已解除，但本轮未运行 PVT-08。

## 固定用户任务

> 查询 Sunrise 产品大类的产品当前仓库内数量大于 0 的实际库存。
> 显示仓库、库位、托盘号、产品编码、产品名称、批次号、保质期、库存数量及计量单位。
> 按仓库、库位、托盘号及产品编码升序排列。
> 返回可直接打开的 List View 链接。

未向 Agent 提供模型名、字段名、Domain、Mapping/Skill 选择提示或执行路径提示。

## 运行环境与标识

| 项目 | 实际值 |
|---|---|
| 日期 / 时区 | 2026-12-09，Asia/Shanghai |
| Odoo | Odoo 18 CE，真实 Docker Odoo UI |
| 数据库 | `odoo18e_llm` |
| `wd_agent` | `18.0.1.0.15`，已安装 |
| 模型配置 | `gpt-6-luna`（Runtime 日志确认） |
| Thread / Message | `23391` / `223` |
| Run ID | `e86e88cba6dd4fccbb83032a06a0662b` |
| 用户点击提交 | 10:42:58.457 |
| Runtime 开始 / 完成 | 10:42:58.612 / 10:43:31.588 |
| Runtime 耗时 | **32.977 秒** |
| Agent 最终答复在 UI 可见 | 约 10:43:43（提交后约 44.9 秒） |
| Responses / Function Calling | **6 / 6**，Function 均成功 |
| Responses API 耗时合计 | **30.346 秒** |
| 本地工具耗时合计 | **0.484 秒** |
| 输入 / 缓存输入 / 输出 Token | **58,932 / 47,920 / 1,147** |
| 输入 + 输出 Token | **60,079**；缓存 Token 是输入 Token 的子集 |

运行日志中没有本次 Run 的异常或终止事件。浏览器返回的最终答复称结果集包含 674 条；以下为本地结果工具的技术摘要，不是业务正确性核验。

## 本 Run 实际加载的知识

Manifest 记录 `selection_mode=auto`、`resolution_status=complete`，Manifest SHA-256 为 `3ef57c2f35c83fc9c0c3f70209053fd31929c3c2596640579cb03efcd0c87907`；Knowledge Block SHA-256 为 `2390c2830e5f4742f7e2ddf2d4c54140d018ffb05936e834e52ac564882a38f1`。

| 类型 | Catalog Code | 版本 | 正文 SHA-256 |
|---|---|---:|---|
| Mapping | `mapping.product` | 1 | `4d1ca255f1b0066a45153e077376a944975535ad192090ed1af465287b7fa0bd` |
| Mapping | `mapping.stock` | 1 | `8648780460f0ffa6c69204bfc4e56271df75a7450b74e35c520e37b62a205df7` |
| Skill | `skill.stock` | 1 | `da523aa20a732ee96204176807863513a335c722db4f2f1b39bfb93f65d36c00` |

Stock Mapping/Skill 由库存相关 Auto Alias 命中；Manifest 也记录 `mapping.stock` 经 `skill.stock` 关联加载。没有加载其他业务知识。

## 逐次 Responses 与工具链路

请求输入与可见模型输出的完整脱敏 Runtime Trace 保存在 [runtime-trace.json](runtime-trace.json)。Trace 包含本 Run 的 Responses 请求输入、可见 Function Calling/最终消息、逐次 Token/耗时、Manifest、工具参数与结果；未保留模型内部 reasoning。工具返回的完整业务行和 ID 未传入模型，也未复制到本报告。

| 请求 | 模型可见输入 / 前序结果 | 模型可见输出 / 工具结果 | 输入 / 缓存 / 输出 Token | 请求耗时 |
|---:|---|---|---:|---:|
| 1 | 原始任务 + Auto 选择的 Product/Stock Mapping 与 Stock Skill | 同一响应发出 `describe_model(stock.quant)` 和 `describe_model(product.category)`；两个工具均成功 | 8,757 / 0 / 198 | 5.975 秒 |
| 2 | 两个模型的字段元数据 | `search_records(product.category)`，条件 `name = "Sunrise"`；返回 0 条 | 9,357 / 8,754 / 73 | 3.716 秒 |
| 3 | 精确名称搜索的 0 条结果 | `search_records(product.category)`，条件 `complete_name ilike "Sunrise"`；返回 1 条类别元数据 | 9,478 / 9,354 / 74 | 5.196 秒 |
| 4 | 类别搜索结果及类别关系元数据 | `search_records(stock.quant)` 本地模式；筛选正数库存、内部库位及产品类别层级，投影 9 列；本地完成 **674** 行，分 **2** 批，返回 `result_ref`/Schema/计数 | 9,635 / 9,475 / 599 | 6.488 秒 |
| 5 | 本地结果引用、Schema、数量和排序字段 | `create_view(result_ref)`；创建 Action 1200，返回 `/odoo/action-1200` | 10,708 / 9,632 / 104 | 4.512 秒 |
| 6 | View 创建成功摘要 | Agent 返回 List View 链接及字段口径说明，任务结束 | 10,997 / 10,705 / 99 | 4.459 秒 |

### Function Calling 参数与结果摘要

| 序号 | 工具 | 实际调用要点 | 结果 / 耗时 |
|---:|---|---|---|
| 1 | `describe_model` | `stock.quant`：库存数量、产品、库位、仓库、批次、托盘、计量单位字段 | 字段元数据；6 ms |
| 2 | `describe_model` | `product.category`：名称、完整名称、父类别字段 | 字段元数据；5 ms |
| 3 | `search_records` | `product.category`，`name = Sunrise`，`complete_name asc`，limit 50 | 0 条；33 ms |
| 4 | `search_records` | `product.category`，`complete_name ilike Sunrise`，`complete_name asc`，limit 100 | 1 条；7 ms |
| 5 | `search_records` | `stock.quant`：`quantity > 0`、`location_id.usage = internal`、`product_id.categ_id child_of 22`；`result_mode=local`；稳定源顺序 `id asc`；投影并排序见下方 | 本地结果 674 行、2 批；363 ms |
| 6 | `create_view` | `result_ref=fb9b5df2307c42c3966eb9e54cbe0795`；List View；仓库、库位、托盘号、产品编码升序 | Action 1200、View 3706；70 ms |

本地投影列为：仓库、库位、托盘号、产品编码、产品名称、批次号、保质期、库存数量、计量单位。数据来源使用对应的仓库/库位/托盘/产品/批次/单位关联字段，完整结果留在 Odoo Local Data Workspace。

## 浏览器交付

- Agent 最终链接：[打开 Sunrise 产品实际库存 List View](http://127.0.0.1:8070/odoo/action-1200)
- 真实浏览器确认新标签页打开成功，页面标题为 `[BeeSmart Agent Action] 2 Sunrise 产品实际库存`。
- UI 显示 9 个字段：仓库、库位、托盘号、产品编码、产品名称、批次号、保质期、库存数量、计量单位。
- Action 的默认排序配置为仓库、库位、托盘号、产品编码升序；UI 可见仓库升序标记。列表显示 `1–80 / 674`，原生 Search 与 Pager 可见。
- 未检查列表中的任何业务记录值，也未判断记录是否属于预期库存范围。

截图：

- [提交前页面](before-send.png)
- [Agent 最终答复](final-response.png)
- [实际打开的 List View](list-view-opened.png)

## 链路效率与失败分类

1. 初次 Responses 同时请求两个 `describe_model`，一次往返取得 Quant 与类别字段信息；这避免了分开两轮探索。
2. 类别名称第一次采用精确相等条件得到 0 条，随后改用 `complete_name ilike` 命中类别。这个零结果搜索是唯一可明确指出的额外往返；如后续同类表达仍用精确名称，可根据已知“包含”语义直接尝试 `ilike`，有机会少一次 Responses 请求和一次 Function Calling。本次没有人为提示或修改。
3. 类别定位后，Agent 直接在 Odoo 本地提取并投影完整结果集，没有把业务行或全量 ID 传给模型；之后一次 `create_view` 完成交付。
4. 6 次 Responses 累计 API 等待 30.346 秒；6 次工具合计 0.484 秒。耗时主要在模型请求，ORM 物化耗时 363 ms，View 创建耗时 70 ms。
5. 六次调用均成功，无工程异常、权限错误或 Worker 错误。精确类别查询返回 0 是正常业务搜索结果，不是工具故障。Agent 随后自行调整搜索并完成任务；不据此推断未暴露的内部推理。
6. 本次可见失败分类：无。Agent 执行报告生成时业务结果尚未由用户确认；随后用户确认库存数据正确并正式判定 `PASS`，当前业务验收状态以本报告结论及用户检查状态为准。

## 用户检查状态

用户于 2026-12-09 检查并确认库存数据正确，正式判定本轮 PVT-05 PASS 并关闭。按项目 `AGENTS.md`，随后仅在收到用户指示后进入下一项。
