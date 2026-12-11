# TV-OFFICE-01 — Formal Run 01 执行报告

日期：2026-12-10（Asia/Shanghai）  
状态：**用户任务已执行一次并交付 Excel；文件技术检查通过；本地 Python Worker 路径未通过本轮验证；业务验收待用户确认。**

## 1. 结论

- GitHub `main` 已包含 `wd_agent 18.0.1.0.18`，AWS 独立 Odoo 测试实例已升级并运行；单独的 8069 实例未修改。
- 在真实 AWS Odoo UI 的新 Thread 中，只提交了固定用户任务一次。运行模型为 GPT-6 Luna，知识模式为 Auto。Thread `23395`、Message `230`、Run `db5317efa938466b8636cebd7b3b2f8e`。
- Agent 在 Odoo UI 中提供了可下载附件 `CMR_OO202611092750.xlsx`。附件下载成功，工作簿可读取，ZIP/XLSX 结构有效。技术性模板结构检查与原模板相符。
- **本轮没有验证到约定的 Local Data Workspace → 本地 Python Worker 路径。** Runtime Trace 显示 22 次 Function Calling 中没有 `execute_local_script`、`transform_result` 或 `create_dataset_view`；Responses 输出中出现 15 个 OpenAI 托管 Code Interpreter 调用。搜索数据使用 `search_records` 默认 sample 模式，没有本地结果集物化。
- 因此，文件交付链路可用，但按原 TV 契约，**本轮整体技术验收为 PARTIAL**。未修改系统来适配模型选择，也没有重试。业务内容是否正确由用户打开文件后判断；本报告不做字段值或业务数据核对。

## 2. 交付物及 UI 证据

- 生成文件：[CMR_OO202611092750.xlsx](CMR_OO202611092750.xlsx)
- 任务文本：[fixed-user-task.txt](fixed-user-task.txt)
- 提交前页面：[before-send.png](before-send.png)
- 模板已附加：[template-attached.png](template-attached.png)
- 提交后运行状态：[after-send-start.png](after-send-start.png)
- 最终 Odoo 回复及附件：[final-response.png](final-response.png)
- 逐次 Runtime 记录：[runtime-trace.jsonl](runtime-trace.jsonl)（40 个事件，约 657 KB，包含每个 Responses 请求对象、完整输出、工具参数及返回值；由现有 Runtime 诊断日志脱敏）
- 知识清单：[knowledge-manifest.json](knowledge-manifest.json)
- 调用摘要：[execution-summary.json](execution-summary.json)
- Agent 最终回复：[final-response.txt](final-response.txt)
- 环境部署记录：[environment-preparation.md](environment-preparation.md)

Odoo 中的输出附件 ID 为 `17793`，页面地址为 `/web/content/17793?download=true`；原模板附件 ID 为 `17792`。UI 中可见的生成文件名为 `CMR_OO202611092750.xlsx`。浏览器下载到用户 Downloads 后，复制到本目录留存。

## 3. 用户任务执行结果

固定任务原文在新 Thread 的 UI 中提交一次，未追加技术提示、未人工修改参数、未中断或重新提交。实际提交时间为 `2026-12-10T01:29:48.752Z`；Runtime 记录开始于 `01:29:49.213Z`，结束于 `01:32:02.365Z`。

Runtime 最终报告称已填写发货人、收货人、装货及交货地点、参考号、三项货物及数量，以及包装记录；并称 CMR 编号、承运人、包装方式等未找到的信息留白。**这些是模型回复中的陈述，不是本轮独立核验结果。**请用户检查文件中的实际内容。

Thread 自动命名为 **CMR for outbound order OO202611092750**；Trace 记录 `generated_title_applied=true`、`title_state=auto`。

## 4. 文件技术检查

只检查文件可读性、工作簿结构及页面设置；没有检查单元格业务值、订单字段是否填对或数量是否正确。

| 检查 | 结果 |
|---|---|
| Odoo 附件下载 | PASS；通过真实 UI 中的附件链接下载 |
| XLSX 容器完整性 | PASS；`unzip -t` 无错误 |
| openpyxl 加载 | PASS |
| 工作表 | 与模板相同：`CMR` |
| 区域 | 与模板相同：`A1:X48` |
| 合并区域数量 | 与模板相同：112 |
| 打印区域 | 与模板相同：`A1:X48` |
| 页面设置 | 与模板相同：A4 纵向、fit-to-page、1 页宽 × 1 页高 |
| 生成文件 SHA-256 | `3e506c297fef016653e9fa56579da331f052e5d965a891c200b5743bfc22b17b` |
| 原模板 SHA-256 | `11e92c52473685759555ecf8830547ee12e3e18943e2e6cb20a5e2718fd82ed1` |

原模板未被修改。结构检查表明工作表范围、合并区域数量和打印设置匹配；没有逐格比较模板样式，也没有核对内容正确性。

## 5. 模型、知识与 Manifest

- 模型：GPT-6 Luna (`gpt-6-luna`)，7 次 Responses 请求均为同一模型。
- 知识选择：Auto。
- Manifest SHA-256：`0c392a36858562e895a270e021e4c65defe3d2d20af4dde5036e779e2f2aefab`。
- Knowledge Block SHA-256：`be33e9fd1e942a955ae43d113a573047cc7a5b5599260829c2224df4a07d2286`。
- Instructions SHA-256：`415be8a6983cc96703470a0c0cdfa6fbed304b76b7c107fef780dfe6e32daf60`；每个 Run 内请求均为 29,581 字符、相同哈希。
- Manifest 在首次 Responses 前解析，写入成功；Trace 标记 `knowledge_manifest_persisted=true`、`knowledge_manifest_event_logged=true`，没有知识追溯缺失。

实际注入的知识版本：

| 文档 | 类型 | 版本 | 正文 SHA-256 |
|---|---|---:|---|
| `mapping.contact` | Mapping | 1 | `3ca5e5c2d525061f75cf63f27a35a9a992b1262d4d57b9ab5c9ef5fa59b3557b` |
| `mapping.outbound_order` | Mapping | 1 | `5b407ff426192b581721ac5de65ad5ec3384bbe19ad4aacee2bb844e3e6d4d41` |
| `mapping.stock` | Mapping | 1 | `8648780460f0ffa6c69204bfc4e56271df75a7450b74e35c520e37b62a205df7` |
| `skill.outbound_order` | Skill | 2 | `a6be23b34324655dbc1aaea131c1abadb5f2a48a1d73ec0e6aeeeec76e4e4131` |
| `skill.stock` | Skill | 2 | `2e22743f23fe64b92783a3a5dcdffad3b575e4e7497cb17e9d426e3f75bf4823` |

## 6. Responses 逐次链路

总输入 Token `147,193`，输出 Token `9,229`，缓存输入 Token `109,696`，未缓存输入 `37,497`。总计 7 次 Responses；Runtime 计时 `133.152 s`。逐请求输入全文、输出对象、Token、缓存 Token、耗时、Response ID 及相同 Instructions 哈希均见 Trace。

| 请求 | 耗时 | 输入 / 输出 / 缓存 Token | 本次输入上下文与输出摘要 |
|---:|---:|---:|---|
| 1 | 7.239 s | 15,204 / 142 / 0 | 用户任务与模板附件、Runtime Instructions；输出 `discover_models`。 |
| 2 | 6.254 s | 15,375 / 328 / 15,187 | 接收模型发现结果；输出 4 次 `describe_model`。 |
| 3 | 15.164 s | 17,961 / 628 / 15,372 | 接收元数据；输出 2 个 Hosted Code Interpreter 调用及 4 次 `search_records`。 |
| 4 | 13.518 s | 20,351 / 707 / 17,212 | 接收查询结果；输出 2 个 Hosted Code Interpreter 调用及 5 次 `describe_model`。 |
| 5 | 8.002 s | 20,829 / 474 / 18,606 | 接收更多字段元数据；输出 5 次 `search_records`。 |
| 6 | 24.675 s | 24,595 / 1,120 / 20,826 | 接收查询结果；输出 5 个 Hosted Code Interpreter 调用及 3 次 `search_records`。 |
| 7 | 53.725 s | 32,878 / 5,830 / 22,493 | 接收前序查询和代码执行上下文；输出 6 个 Hosted Code Interpreter 调用、最终文字及文件交付。 |

7 次 API 响应总耗时 `128.577 s`；第 7 次占任务 Runtime 时间约 40%。Runtime 总 Token 汇总与各请求累加一致。实际费用没有记录在 Runtime Trace 中，本报告不估算费用。

## 7. Function Calling 与本地数据路径

Function Calling 共 22 次，合计工具执行 `193 ms`：

| Function | 次数 | 实际行为摘要 |
|---|---:|---|
| `discover_models` | 1 | 返回 0 个模型。已有 Outbound Order Mapping 已说明业务模型；此发现调用没有贡献结果。 |
| `describe_model` | 9 | 检查出库单、出库产品、包装信息、包装产品、联系人、仓库、Picking 和产品字段；`world.depot.outbound.order.pack.info` 元数据被重复描述。 |
| `search_records` | 12 | 查询指定订单及关联的产品行、包装信息、联系人、仓库、Picking、产品和库位。查询结果合计 18 条记录返回次数，包含跨调用重复记录；其中包装产品查询返回 0 条。 |

这些 `search_records` 均省略 `result_mode`，使用默认 sample 路径；每次都只返回目标订单及相关小范围记录，没有导出完整模型或完整业务数据集。12 次调用中未调用 `export_records`，也没有 Local Data Workspace 结果引用。

**关键执行路径偏差：** Trace 的 Responses `output` 中共有 15 个 `code_interpreter_call`（请求 3、4、6、7 分别为 2、2、5、6 个）；没有 `execute_local_script` Function，也没有 `transform_result`、`create_dataset_view`。因此脚本在 OpenAI 托管 Code Interpreter 中执行，而不是在 Odoo 本地 Python Worker 中执行。当前 Worker 环境参数和镜像均已配置、Podman 为 rootless；本次没有证据显示 Worker 启动失败，因为 Agent 没有调用它。

## 8. 链路效率分析

- **继续请求原因：** 模型逐轮取得模型字段与关联记录，再继续补充查询；最终一轮包含 6 个托管 Code Interpreter 调用并生成附件。没有模型报错或 Runtime 重试。
- **必要调用：** 对目标订单、订单产品行、包装信息，以及联系人/产品/Picking/库位的有限查询为生成表单提供业务上下文。
- **重复或低收益调用：** 已有 Mapping 下仍 `discover_models` 且返回 0；总共 9 次字段描述、重复描述包装模型；订单和包装信息被再次查询以补字段；伙伴和其他相关记录存在重复投影。包装产品查询返回 0。上述调用没有阻止任务完成，但增加了 Responses 轮次和上下文长度。
- **性能瓶颈：** Odoo Function 执行总计约 0.193 秒，不是主要耗时；API 请求占了绝大部分时间。第 7 个 Responses 请求耗时 53.725 秒，且包含多次托管代码执行。诊断日志没有分别提供每个 Hosted Code Interpreter 调用的独立耗时。
- **可能更短的链路：** 直接使用已加载的出库 Mapping；一次描述所需模型字段；合并查询目标订单和关联记录；随后把仅相关数据交给本地 Worker 生成附件。此为事后分析，不是强制执行规则，本轮没有修改工具或提示词。

## 9. 验收分类及范围

| 项目 | 判定 |
|---|---|
| `.18` 发布、AWS 测试实例升级、数据库模块更新 | PASS |
| 真实 Agent UI 单次任务执行及 Odoo 附件可下载 | PASS |
| XLSX 可读、压缩完整、A4 单页模板结构属性 | PASS（仅技术结构） |
| 业务内容与字段值正确性 | **待用户检查**；未进行任何独立核对 |
| 按契约使用 Local Data Workspace / 本地 Python Worker | **未通过本轮验证 / 路径偏差** |
| TV-OFFICE-01 总体 | **PARTIAL，等待用户评审** |

路径偏差是可复现的产品工具选择/暴露问题：Responses 请求允许并实际调用 Hosted Code Interpreter，模型没有选择已配置的本地 Python Worker。依本次授权，我没有修改产品功能、Prompt、Mapping、Skill、工具定义或部署配置，也没有再次提交任务。是否调整可用工具边界或以后重新验证，等待用户评审。

## 10. 环境结束状态

- AWS 测试 Odoo `127.0.0.1:8091` 保持运行；`8069` 实例保持原样。
- `.17` 旧模块备份保留在 `/home/ubuntu/beesmart-cc03/backups/wd_agent-18.0.1.0.17-20261210`；便于环境回滚。
- 本地 SSH 转发会话在归档完成后关闭；远端 Odoo 服务按原状态保持运行。
- 此报告、Runtime Trace、Manifest、文件及 UI 截图为本轮新证据。此前 `BLOCKED BEFORE RUN` 报告未覆盖或改写。

