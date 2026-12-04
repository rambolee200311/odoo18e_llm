# Retriever Domain 兼容性与 HVR-06 验收报告

**日期：** 2026-12-03  
**开发数据库：** `odoo18e_llm`  
**Provider：** OpenAI GPT-5.6 Luna (`gpt-5.6-luna`)  
**范围：** Retriever Domain 原生兼容、`INVALID_QUERY` 可诊断性、真实 Provider 错误恢复验证，以及原始 HVR-06 UI 任务复验。

## 结论

- Domain 层已移除本地对操作符和值类型的重复限制，保留基础 Domain 结构和字段路径检查；`any` / `not any` 的关系子 Domain 可递归验证，最终表达式由 Odoo Domain/ORM 处理。
- 自动化回归通过；真实 Provider 隔离探针收到 `INVALID_QUERY` 后继续进行发现、描述和合法查询，说明该错误返回未令 Thread 执行链终止。
- 原始 HVR-06 **FAIL**。HVR 业务查询未出现 Domain 错误；Agent 将入库产品行的 `product_id` 作为产品来源，但 Oracle 中 354 条入库父行该字段均为空，Agent 没有继续探索其子级产品明细关系。文件中的入库产品编码、名称为空，月度产品汇总因此不正确。
- Candidate 1735 未 Accept / Finalize，未成为 Current。错误结果保持待审状态；没有为本次 HVR 失败扩大修复范围。

## 实施内容

### Domain Schema 与执行校验

`office_engine/office_engine_m3/models/llm_tool.py` 中的 `_odoo_domain_schema()` 将 Domain 项值按 Odoo 原生语义交给 ORM，不再把值限定为本地标量或最多 1000 项数组。Schema 支持 `any` / `not any` 的嵌套 Domain，并允许多层关系条件。

`_retriever_validate_domain()` 仍检查外层 Domain、逻辑 token、三项条件结构、字段名及嵌套关系路径；对 `any` / `not any` 递归检查关系子 Domain，调用 Odoo `expression.normalize_domain()` 检查布尔结构。操作符与值语义留给 ORM 执行，未新增重试器、查询修复器、业务规划器或业务门禁。

错误回执现在带有出错路径/索引、实际 JSON 类型、原因和正确结构提示。例如 `domain[1]` 收到字符串时指出应为逻辑 token 或 `[field, operator, value]`。嵌套字段错误保留错误分类与诊断 ID。

### 自动化验证

- Odoo 模块 `office_engine_m3` 在配置数据库升级至 `18.0.7.0.43`。
- `TestRetriever` 日志记录：29 tests，1.35 秒、2110 queries；最终加载数据库结果为 0 failed、0 error(s)（测试日志的汇总行报告 27 tests；保留原始计数，不把两个统计口径合并成单一数字）。
- 覆盖包括：Provider Schema 适配后的数组值类型、`any` / `not any` 多层关系查询与直接 ORM 结果对照、畸形 Domain 的位置/类型提示、嵌套字段错误位置、超过旧 1000 项上限的 `in` 值、错误回执进入 LLM Thread 上下文及 Thread 可继续。
- `py_compile` 通过；最终 `git diff --check` 结果见同目录 `diff_check.txt`。

## 真实 Provider 错误恢复探针

隔离 Thread 5285 中预置了一次 malformed Retriever Tool Call 错误回执。随后真实 GPT-5.6 Luna 收到“请继续刚才的查询”后，先 `discover` 联系人模型，再 `describe` 姓名字段，随后提交合法的精确查询并得到正常零结果，最终准确回答未找到。

此探针证明：实际 Provider 能接收错误回执并继续调用现有工具，合法查询结果可以返回；零结果未被伪报为查询失败。该探针未创建测试联系人，结果为零是预期。原始 Provider 请求/响应与消息链保存在 `provider_error_recovery_thread5285.jsonl`。该测试没有新增自动重试行为。

## HVR-06 真实 UI 执行

Thread 5286 通过 Odoo Discuss UI 执行原始三表库存任务。Provider/模型和工具选择记录见 `thread_5286_messages.json`。用户只补充了业务澄清：使用名称恰好为 HOYMILES 的主项目、不包含测试子项目；入库和出库按订单日期筛选。未向 Agent 提供模型、字段或关系路径。

Agent 的两项根查询均采用有效的标量 Domain：项目、确认状态、订单方向和日期范围；出库 619 条经 500+119 两页完整查询。随后 Agent 将入库明细收集计划设为 `root → inbound_order_product_ids → product_id`，读取产品行的 `product_id/quantity/project`，再尝试由 `product_id` 取得产品编码和名称。但同一 Thread 的 `describe` 回执（消息 567960）已经给出 `inbound_order_product_pallet_ids` One2many 关系及其目标模型；Agent 仍未把该关系加入 Collector 计划。Oracle 显示父行的 `product_id` 为空，而下级产品记录具有产品映射。这说明直接失败点是 Agent 未将已返回的关系元数据用于数据依赖计划；不是 Retriever/Collector 不支持该关系。

独立 ORM Oracle 显示：

- 入库订单 225 张、入库父产品行 354 条；354 条父行的 `product_id` 均为空，每行存在下级产品记录，产品数量合计 78,404。
- 出库订单 619 张、出库明细 1,174 条，产品字段可直接取得。
- 文件保留入库订单编号、Ref、日期、数量共 354 行；这些列与 Oracle 一致，但 354 行产品编码和名称为空。
- 出库 1,174 行订单编号、Ref、日期、产品编码、产品名称及数量与 Oracle 一致。
- 月度订单数四个月均与 Oracle 一致；月度产品汇总应有 285 个不同“月-产品”行，实际生成 252 行，存在 37 个缺失键和 4 个空产品额外行。142 个有入库贡献的“月-产品”组入库数量不匹配。文件写出 252 个 `D-E` 公式表达式，没有发现公式文本结构错误。

故障归类：本次 HVR 失败的直接原因是 **Agent 未使用已发现的下级关系来补足入库产品字段依赖**，使 Collector 计划没有包含产品映射所需的下一层数据。HVR 仅使用项目、状态、方向、日期等普通 Domain，没有调用 `any` / `not any`，也未遇到 `INVALID_QUERY`；因此 Domain 兼容改动不是本次 HVR 业务失败的修复原因。现有证据不支持将该失败归因于 Domain 校验、ORM 查询拒绝或 Retriever/Collector 缺少关联能力。本次不扩大实现范围。

### Candidate 与下载证据

- Candidate Version：`1735`；状态：`partially_verified` / `confirmation_required`。
- 候选文件：`HOYMILES_订单统计_2026-06至2026-09.xlsx`，附件 ID `16804`。
- 下载文件 SHA-256：`e41d5ef1311b3a189233db45b43c92d74a8e676f1985169ce8d1411b19606803`。
- Provider 输入 SHA-256：`8765c9813e9a3917b518b7cdbd933dde62ed0215e44e5088e42f7b0e5d40bde6`。
- Handoff SHA-256：`57718aa4ef067fcee1c109c9e70b4d2378a2b73e1ae639460cf5a0aecb239829`。
- source records 844，relation records 1,618，relation pairs 2,702。
- Hosted CI usage：输入 17,571 tokens、输出 7,416 tokens、总计 24,987 tokens；耗时 109,662 ms。
- `current_version_id=false`；没有 Accept / Finalize。文件由当前会话内置浏览器下载并以独立 Oracle 检查。

## 证据索引

同目录证据：

- `thread_5286_messages.json`：完整持久化 Thread 消息、实际 Tool Call 参数、Retriever/Office 回执和 Candidate 信息。
- `candidate_download.xlsx`：HVR-06 实际浏览器下载文件。
- `candidate_comparison.json`：独立 ORM Oracle 与候选工作簿核对摘要。
- `oracle_source.json`：由授权开发库 `odoo18e_llm` 生成的只读 Oracle 数据快照。
- `provider_error_recovery_thread5285.jsonl`：隔离真实 Provider 错误恢复探针的请求/响应审计。
- `retriever_test_run.log`：Odoo 自动化测试运行日志。
- `diff_check.txt`：最终补丁空白错误检查结果。

Thread 5286 未取得独立 Provider SDK 原始请求审计；其完整的 Odoo 持久化 Tool Call 参数、工具回执和 Provider 生成内容仍在 Thread 消息导出中。5285 隔离探针有原始请求/响应审计。该证据边界已明确记录。

未访问生产环境；未修改业务记录。为本地 UI 验证使用的临时 Administrator 认证状态已恢复，临时凭据未保存到仓库或报告。
