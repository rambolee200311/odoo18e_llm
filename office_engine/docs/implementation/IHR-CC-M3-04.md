# CC-M3-04 实施记录（IHR）

**日期：** 2026-11-25  
**实施状态：** 代码、自动化、真实 Provider 组件集成和指定 HVR 已执行；待负责人关闭评审。  
**数据库：** 仅 `odoo18e_llm`；未访问生产库、未创建数据库、未修改业务记录。

## 1. 根因与目标

独立 A/B TV 证明：把 228 条完整 Collector JSON 填进 `input_text` 并不使这些数据自动出现在 Hosted Code Interpreter 文件系统；此次 A 路线 CI 生成了空表。B 将同一数据序列化为 `dataset.json`，通过 Files API 上传并放入 `container.file_ids`，CI 实际读取文件后生成 228 行且与 Oracle 完全一致。

本实施把这个物理交接方式接入现有 M3 Collector 和 M2 Route B；不建立新的 Excel Writer、业务规划器、公开 Tool 或数据模型。

## 2. 实际代码变更

| 文件 / 扩展点 | 实施内容 |
|---|---|
| `odoo-llm/llm_openai/services/responses_adapter.py` | 既有 Responses Adapter 增加可选 `input_files`；Files API 上传补充文件，将返回 ID 放入当前 Code Interpreter `container.file_ids`；请求完成/失败后清理；结果回执保留输入文件 ID / 清理状态。旧调用不提供该参数时不增加 `file_ids`。 |
| `office_engine/office_engine_m3/services/data_handoff.py` | 确定性 canonical JSON envelope，包含 Collector payload、摘要、字节长度与 provider projection；返回独立 `dataset.json` 和精简指令。完整业务 JSON 不再复制到 `input_text`。 |
| `office_engine/office_engine_m3/services/export_orchestrator.py` | 通过既有 Adapter 的可选补充文件输入交付 `dataset.json`；记录文件 SHA、字节、profile 和 Provider lineage 到既有 Candidate receipt。 |
| `office_engine/office_engine_m3/models/office_action.py` | 若既有 `edit` action 错带 `source_query`，仍路由到 M3 Collector/handoff；无 `source_query` 的普通 M2 edit 保持原路由。 |
| `office_engine/office_engine_m3/services/export_verification.py` | Char 等文本字段的 ORM 空字符串与 XLSX 空白按同一文本空值语义比较；布尔 false 和数字 0 保持原值。 |
| `office_engine/office_engine_m3/models/llm_tool.py`、`services/dataset_collector.py`、`models/llm_thread.py` | 为用户明确要求的单父行语义转换列提供通用输出表示：`semantic_transform` 下 `source_field=null`，不把它当成 ORM 字段，不改变 Collector 读取集；Agent 与 Hosted CI 指令保持一行父记录及语义边界。 |
| `office_engine/office_engine_m3/tests/test_export.py` | 增加 supplemental 文件回执、Computed output 计划 Schema、M2 路由兼容、空字符串核验和候选投影测试。 |
| `office_engine/office_engine_m3/__manifest__.py` | M3 版本提升到 `18.0.7.0.17`，测试运行更新了现有开发库模块。 |

### 2.1 必须显式提交评审的偏离

CC-M3-04 v0.1 Draft §4 规定不修改公开 Tool Schema。HVR-05 的实际失败显示现有输出计划只允许列映射到源字段；Agent 只能把描述列误当作 Odoo 字段，或改为与“每订单一行”相冲突的单独明细表。最小通用修复让既有 `source_field` 可为 `null`，但仅在 `semantic_transform` 下接受。这是既有 `office` Schema 的可选兼容扩展，并非新增 Tool 或 action。该变化真实存在，不能以“Schema 不变”表述；是否接纳作为 CC 实施偏离，提交负责人评审。

`semantic_transform` 不由本地业务计算器验证。版本回执仍标注 `INSUFFICIENT_EVIDENCE / PARTIALLY_VERIFIED`，由现有 Candidate 用户确认机制决定是否接受。

## 3. 失败与修复顺序

- 首次空值核验失败：原因是 Odoo Char 空值 `""` 与 XLSX 回读空白 `None` 表示不同；修复为文本字段空值规范化，不把数值零或 false 当空。
- 首轮后续修改误走 M2 `edit`：原因是 action 路由没有将 `source_query` 作为 M3 数据操作信号；现已通用路由至 M3，普通 edit 不受影响。
- 产品描述列第一次被误当作未发现的 Odoo 字段，下一次被移入独立明细 Sheet；在保持源字段、数据集与 Collector 契约后，增加可空来源字段语义并由 Hosted CI 在同一父行生成描述。中间失败 Candidate 均通过现有 UI Reject，Current 未被错误推进。

## 4. 测试与 HVR

实际 Odoo / Python 测试、真实 Provider 合成组件调用、HVR-04/05 的数量、身份、SHA、耗时、失败记录和限制均见 `ATR-CC-M3-04.md` 与 `evidence/CC-M3-04/HVR-04-05_20261125.md`。

- M3 全模块：84/84 通过。
- M2 相关定向套件：28/28 通过；未运行或声称 M2 全量回归。
- Responses Adapter 离线 SDK Mock：38/38 通过。
- 真实 GPT-5.6 Luna Adapter 合成文件集成：输出 1 行，与合成 Oracle 一致；文件清理完成。
- HVR-04 首轮：228 张订单与五列值匹配，Candidate 1031 接受/Finalize并下载。
- HVR-05 同 Thread：Candidate 1056 保留同一 228 张订单及原字段，382 关联明细逐项匹配；用户 Accept/Finalize 后真实浏览器下载并核对 SHA。

Odoo 测试日志有 `column.filter.field.info` 无表的 ERROR 级 Registry 诊断，但 Registry 最终加载，M3/M2 测试汇总各为 0 failed / 0 error。该诊断未在本 CC 归因；不据此判定环境根因。

## 5. 安全、兼容和操作状态

- Collector、当前用户 ACL / Record Rules、数据结构、handoff SHA/身份校验、M2 文件安全、Candidate / Current / Accept / Reject / Finalize 和版本校验保留。
- 未生成本地业务 Excel 内容；工作簿均由 GPT-5.6 Luna + Hosted Code Interpreter 产出。
- HVR 通过 Odoo UI 操作。独立 Oracle 是只读检查；测试未修改出库订单或关联产品记录。
- Administrator 的临时密码已还原为修改前保存的加密哈希；新 Odoo Shell 会话确认字节级相同，临时密码/恢复文件已删除。
- 本地 Odoo 8091 保持运行，使用 `odoo.conf` 的现有 `odoo18e_llm` 开发库。
- 未执行 Git 提交或推送。

**实施结论：** 技术路径、自动化、真实 Provider 集成和业务 HVR 证据均已提交；存在一项公开 Schema 可选扩展与 CC Draft 原句不一致的范围偏离，待负责人审阅后决定关闭。
