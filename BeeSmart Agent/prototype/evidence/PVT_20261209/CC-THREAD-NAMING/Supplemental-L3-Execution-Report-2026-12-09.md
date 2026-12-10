# CC-THREAD-NAMING L3 补充执行报告

## 结论

在未修改 `wd_agent 18.0.1.0.18`、Prompt、Mapping 或 Skill 的情况下，新建真实 Thread 并用 GPT-6 Luna / Auto 模式完成两项指定任务。首次任务自动生成标题 **`Sunrise当前库存`**，Runtime 记录 `title_state=auto`；同一 Thread 的后续任务完整交付 List View 后，标题仍为 **`Sunrise当前库存`**。第二个 List View 链接已在真实浏览器打开。

本补充验证通过。结合此前已完成的手工重命名、手工名称优先、后续任务不覆盖及刷新/重新打开持久化证据，CC-THREAD-NAMING 的 **L1/L2/L3 技术验收均 PASS**。首次验收的旧 Thread Run 02 `GeneratorExit` 保留为历史 INCOMPLETE，不由本报告改写。业务数据正确性未核对，留由用户判断。

## 环境与配置

- Odoo：本地 Docker Odoo 18 CE，数据库 `odoo18e_llm`，浏览器 `http://127.0.0.1:8070`。
- 模块清单：`wd_agent 18.0.1.0.18`。
- 真实 Runtime 记录模型：`gpt-6-luna`。
- 同一新 Thread ID：`24570`；UI 建立时显示默认名称 `New Agent Thread`，知识模式为 Auto。
- 未打开或修改既有 `8091` SSH 转发。
- 架构依据：归档索引及《ERP Agent 架构设计思想 V1.2》《ERP Agent 建设与验证指南 V1.1》《ERP Agent 负向架构设计原则 V1.3》。本轮只执行已批准的真实任务，不改变设计或建设范围。

## 场景与结果

### 第一次任务：自动标题

- Message `288`，Run `967988a9b28b441ba1b85f633099771d`。
- 用户原文：`查询 Sunrise 当前库存`
- Manifest SHA-256：`5746e4b3fcabeee2b06deb085bc9b61540e8cf7a825008917cba5b6707ea8a9d`；知识块 SHA-256：`06ef2d0608818938080a5d19ad1cac4be42179dc4f48c57439fe7666d77b0c1f`。
- 实际知识：`mapping.stock` v1、`skill.stock` v1；模式 Auto。
- 首个 Responses 输出中带有内部标记 `[[WD_AGENT_THREAD_TITLE:Sunrise当前库存]]`，同一响应还调用了正常的 `describe_model`。Run 完成时诊断事件记录 `title_state=auto`、`generated_title_applied=true`。最终 Assistant 回复没有内部标记。
- 返回 `/odoo/action-1220`；原生 List View 由 Agent 正常交付。当前验收只记录标题及交付链路，不独立核验库存内容。

### 第二次任务：自动标题在后续成功任务后保持不变

- Message `290`，Run `40bf3be44ed6415aabb872c9834bdd59`。
- 用户原文：`再把范围收窄到当前可用库存数量大于 0 的记录，其他条件保持不变。`
- Manifest SHA-256：`fe5e99c43ca2259b9ad7bedc68be1c76e3aa4ca854fe45be9e57add9e3980fcf`；知识块 SHA-256 与首 Run 相同。实际知识仍为 `mapping.stock` v1、`skill.stock` v1，模式 Auto。
- Agent 最终交付：`已将范围收窄为可用数量大于 0，其他筛选条件和列保持不变`，返回 `/odoo/action-1221`。完成后 Thread 标题仍显示 `Sunrise当前库存`，未出现新的标题生成事件或内部标题标记。
- 通过真实浏览器打开 `http://127.0.0.1:8070/odoo/action-1221`，页面标题为 `[BeeSmart Agent Action] 2 SUNRISE 当前可用库存（>0）`。只验证链接可访问，不核对数据记录或业务正确性。

## Responses 逐次统计

下表每行依次为 Provider 返回的 Input / Output / Cached Input Token，以及该请求耗时。完整请求结构、输入、输出和 Function 参数/返回在 [补充 Runtime Trace](supplemental-runtime-trace.jsonl) 中。

### Run 1

| Req | Input / Output / Cached | 耗时 | 模型行为 |
|---|---:|---:|---|
| 1 | 8,890 / 311 / 8,887 | 7,357 ms | 输出标题标记；`describe_model(stock.quant)`。 |
| 2 | 9,606 / 637 / 8,887 | 7,541 ms | 首次库存查询；本次条件返回 0。 |
| 3 | 10,682 / 563 / 9,603 | 6,733 ms | `describe_model(project.project)`；另一次候选库存查询返回 0。 |
| 4 | 11,791 / 199 / 10,679 | 4,717 ms | 搜索 `project.project` Sunrise 样本，得到 1 条。 |
| 5 | 12,078 / 639 / 11,788 | 7,125 ms | 按项目 ID 与托盘来源关系执行本地库存查询，工具报告 41 条。 |
| 6 | 13,156 / 102 / 12,075 | 4,393 ms | `create_dataset_view`，创建 Action 1220。 |
| 7 | 13,410 / 288 / 13,153 | 5,495 ms | 普通最终答复。 |

合计：7 Responses、7 Function Calls；输入 79,613、输出 2,739、缓存输入 75,072 Token；Runtime 45.642 秒；模型请求耗时合计 43.361 秒；本地工具执行合计约 338 ms。

### Run 2

| Req | Input / Output / Cached | 耗时 | 模型行为 |
|---|---:|---:|---|
| 1 | 13,655 / 122 / 8,784 | 4,955 ms | 尝试用前一 Run 的结果引用执行 `transform_result`；返回 `result_unavailable`。 |
| 2 | 13,815 / 450 / 13,652 | 6,396 ms | 重新 `search_records` 提取本 Run 数据集，工具报告 41 条。 |
| 3 | 14,704 / 78 / 13,812 | 4,492 ms | `transform_result` 按 `available > 0` 筛选。 |
| 4 | 15,209 / 952 / 14,701 | 9,292 ms | 尝试 `execute_local_script`；返回 `script_sandbox_unavailable`，Worker 镜像未配置。 |
| 5 | 16,207 / 443 / 15,206 | 7,381 ms | 额外 `transform_result` 按 `quantity > 0` 生成临时集。 |
| 6 | 17,070 / 215 / 16,204 | 6,312 ms | 额外 `transform_result` 按 `quantity < 0` 生成空结果。 |
| 7 | 17,707 / 239 / 17,067 | 5,285 ms | `create_dataset_view` 使用 Req 3 生成的 `available > 0` 结果，创建 Action 1221。 |
| 8 | 18,100 / 70 / 17,704 | 5,135 ms | 正常最终答复及链接。 |

合计：8 Responses、7 Function Calls，全部 Responses 均返回 Token；输入 126,467、输出 2,569、缓存输入 117,130 Token；Runtime 49.748 秒；模型请求耗时合计 49.248 秒；本地工具执行合计约 319 ms。

## 调用链路分析

1. **标题是否增加请求或 Function：没有。** 首 Run 标题在 Req 1 普通输出中返回；Run 共 7 次正常 Responses 请求，未出现标题专用请求或 Function。四种状态、标题过滤和续调一致性另由已通过的 L1/L2 测试覆盖。
2. **Run 1 的探索调用：** `stock.quant` 元数据发现有用；最初按产品名和货主名搜索的两个库存候选查询都返回 0，之后模型查询项目样本并改用项目 ID 与托盘来源关系查询。候选查询没有进入最终结果集，增加了约 14.3 秒的模型等待；这是本次模型探索轨迹，不构成新增 Runtime 规则的依据。
3. **Run 2 的结果引用：** 复用 Run 1 的 `result_ref` 得到明确的 `result_unavailable`，因此模型重新提取本 Run 数据。这次重复提取是当前工具反馈后的恢复路径；Trace 未证明跨 Run 引用可复用。
4. **Worker 调用：** `execute_local_script` 因未配置预加载 Worker 镜像而失败。该环境限制已存在，模型随后使用 `transform_result` 完成任务；脚本调用对最终交付没有贡献。
5. **无效/冗余变换：** Run 2 的 `quantity > 0` 和 `quantity < 0` 两个结果未被最终 View 引用；最终 View 使用的是此前 `available > 0` 的结果。这两次调用没有改变最终交付，具体为何调用只能视为模型探索，Trace 没有给出明确解释。
6. **性能瓶颈：** 两次 Run 的 Provider 等待约 43.4 秒与 49.2 秒，而本地工具执行约 0.34 秒与 0.32 秒；耗时主要在 Responses 请求。缓存输入分别为 75,072 和 117,130 Token。合计 15 次 Responses、14 次 Function Calling，Input 206,080、Output 5,308、Cached Input 192,202 Token；未从环境获取可核实的费用，未估算费用。
7. **更短链路：** Run 1 可减少无结果的候选库存搜索；Run 2 在工具语义允许时可用一次本地变换和 View 交付，避免 Worker 探索与未被 View 使用的两次变换。以上是基于本次 Trace 的分析，不固化为强制路径，也不作为本 CC 的产品改动。

## 证据与状态

- [首 Run 完成截图](supplemental-task-1-complete.png)
- [后续 Run 完成截图](supplemental-task-2-complete.png)
- [后续 List View 页面截图](supplemental-list-view-task-2.png)
- [脱敏逐事件 Runtime Trace](supplemental-runtime-trace.jsonl)

完整业务数据没有提交给模型；本报告只引用工具摘要和 Token/时延。没有执行独立 Oracle 或业务数据核对。
