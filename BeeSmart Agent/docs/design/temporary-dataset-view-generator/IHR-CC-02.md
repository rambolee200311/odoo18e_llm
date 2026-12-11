# IHR — CC-02 Result Projection, Transform and Native List View

## 0. 文档治理

- 本 IHR 记录 CC-02 的实际实现；测试执行事实只记录在 [ATR-CC-02](ATR-CC-02.md)。
- 上游规范仍为冻结的 SRS v0.4、TDD、总体技术方案及 Implementation Plan；本轮未修改这些文件。
- 本报告记录实施事实；用户验收与 CC Closure 决定见 [FR-CC-02](07-FR-CC-02.md)。

## 1. 执行元数据

| 字段 | 值 |
|---|---|
| Intent ID | `CC-02` |
| CC | [06-CC-02](06-CC-02.md)，用户评审通过并授权实施 |
| 数据库 | 现有 `odoo18e_llm`；未创建或复制数据库 |
| 模块 | `wd_agent`，Odoo 18 CE |
| 模块版本 | `18.0.1.0.6` |
| 开始 / 完成日期 | 2026-12-07 |
| 实施状态 | Implementation and automated verification complete；用户于 2026-12-08 验收通过并关闭，见 FR-CC-02 |
| Git 基线 | HEAD `74384b9`；BeeSmart Agent 项目目录整体为未跟踪文件，故以 ATR 中源码清单 SHA-256 标识本次验证基线 |
| Odoo 服务 | 最终 Runtime 改动后已重启；PID `53064` 在 `8091` 监听，加载当前模块代码 |

未调用大模型、未执行浏览器验证、未启动 PVT 或后续 CC。未创建提交；仓库将整个 `BeeSmart Agent/` 及根目录未跟踪项 `-` 显示为未跟踪，未对整体项目暂存或提交。

## 2. 实际实现历史

### IHR-001 — 本地 ORM 投影及稳定全量分页

- 扩展 `search_records(result_mode="local")` 接受最多 32 个逻辑列定义，并读取根模型及任意层 Many2one 标量路径。
- Selection 转换为当前用户可见标签；Many2one 终点投影为显示名。One2many/Many2many 扇出路径返回明确技术错误。
- 使用 `normalize_order()` 确保源 ORM 分页排序包含唯一 `id` 尾键；按 500 条一批查询并写入 CC-01 Typed Row，持续到 ORM 数据耗尽。
- 工具输出仅含 `result_ref`、列 Schema、模型名、计数、批次数及耗时，不含业务行或记录 ID 清单。
- 保留原 `result_mode="sample"` 和无 `columns` 的本地 Recordset / `result_field` 行为。

### IHR-002 — Typed Slot 计算与独立结果转换

- 投影列可定义按列顺序引用之前数值列的四则运算；复用 CC-01 Null-preserving Integer / Float 槽位。
- 新增 `transform_result`：在当前用户可读的 Typed Row 上按逻辑列筛选，追加数值计算，并按多个结果列排序后创建新 Header/Rows。
- 输入 Result Set 不变；新结果单独使用 `result_ref`。空值传播为 Null，数值 0 保持数值 0；除零、类型错误、非有限值等失败回滚新结果。
- 继续使用 CC-01 owner、run、有效期解析和只读 Record Rule；未新增持久模型、字段、外键、ACL 或清理周期。

### IHR-003 — Result Set 原生视图交付

- 保留原直接业务模型 `create_view` API；新增单个 `result_ref` 结果视图分支。
- 结果分支创建 Odoo 原生 List View、Search View 和 Window Action；列标题、类型槽、可见列、搜索列及逻辑排序来自 Header Schema。
- Action 的模型固定为 `wd.agent.result.row`，Domain 固定为对应 Header；资源登记继续写入同一 Header 清单。
- 同一个结果可以建立多个独立视图；既有 `result_refs` Recordset 合并/去重路径未移除。

### IHR-004 — 工具说明、错误反馈及回归测试

- 更新 `_INSTRUCTIONS` 和 Function Calling 描述，说明本地投影、转换、结果视图和不回传数据行的能力；无 PVT 专项查询逻辑。
- 技术错误返回具名结构 `{type, message, details}`；错误详情不包含业务行、记录 ID、凭据或堆栈。
- 新增 `test_result_projection.py`，覆盖两层 Many2one、完整稳定分页、四则计算、Null/0、筛选与排序、原结果不变、失败原子性、多视图、Result View 固定 Domain、Result Run 隔离、Tool Schema、Sample 保留等。
- 现有 `TestWdAgentLocalViewResults` 与 `TestWdAgentResultSetStorage` 回归用例保持并通过。

### IHR-005 — 测试夹具修正、模块升级和服务重载

- 首次运行发现数据库现存 `res_partner.autopost_bills` NOT NULL/schema 差异，不在 CC 范围内修改数据库或业务模型；投影测试改为读取现有伙伴记录，大批合成记录改用 `wd.agent.thread`。
- 调整 Run 失效测试，断言安全的 `result_unavailable` 工具错误，不要求外泄原始 AccessError。
- `wd_agent` 版本升级到 `18.0.1.0.6`；在现有 `odoo18e_llm` 执行模块升级和完整自动测试；最终错误分类调整后再次升级/测试，并重启 Odoo 使 8091 上服务加载最终代码。

## 3. 实际文件清单

| 文件 | 动作 | 内容 |
|---|---|---|
| `wd_agent/models/agent_runtime.py` | Modified | 本地投影/分页、转换、结果视图分流、Tool Schema/Instructions、结构化安全错误 |
| `wd_agent/models/result_set.py` | Modified | 复用 Header Schema 和 CC-01 Rows；同用户/Run/有效期引用解析及批写入口 |
| `wd_agent/models/view_generator.py` | Modified | 新增结果集 List/Search View 与 Action 交付，保留直接模型函数 |
| `wd_agent/models/view_generator_utils.py` | Modified | 结果 List/Search Arch 构造 |
| `wd_agent/tests/test_result_projection.py` | Added | 投影、全量分页、计算、转换、视图及兼容测试 |
| `wd_agent/tests/__init__.py` | Modified | 注册新增测试模块 |
| `wd_agent/__manifest__.py` | Modified | 版本升级至 `18.0.1.0.6` |
| `docs/design/temporary-dataset-view-generator/06-CC-02.md` | Modified | 评审、实施及 ATR 结果记录 |
| `docs/design/temporary-dataset-view-generator/IHR-CC-02.md` | Added | 本实施历史 |
| `docs/design/temporary-dataset-view-generator/ATR-CC-02.md` | Added | 测试合同映射及所有运行记录 |
| `docs/design/temporary-dataset-view-generator/evidence/*CC-02*` | Added | 最终 Odoo 日志及失败运行摘要 |

Business Mapping、Business Skill、ACL/Record Rule、Header/Typed Row 字段结构、清理 Scheduled Action 及其他模块均未修改。

## 4. 偏离、停止条件与未涵盖事项

- 上游 SRS/TDD/Implementation Plan 偏离：None。
- 新模型、字段、外键、关系字段、权限结构或 TTL 变更：None。
- 停止条件：None。
- 不在本 CC：Join、Union、聚合、日期运算、Pivot、Graph、Excel/Office、PVT 和浏览器验证；均未实施。
- Odoo 启动日志继续报告既有其他模块 `column.filter.field.info has no table`；来源为 `column_reorder`，本轮未修改，未影响 `wd_agent` 测试汇总。

## 5. 移交

```text
Implementation: Complete
Module: wd_agent 18.0.1.0.6
Database: existing odoo18e_llm
Odoo Tests: 18 passed; 0 failed; 0 errors (ATR-RUN-007)
Source/Data Model Scope: CC-02 only; CC-01 storage and owner/TTL semantics preserved
LLM / Browser / PVT / next CC: Not run
ATR: ATR-CC-02.md
CC state: Implemented, tested, accepted, and closed by the user on 2026-12-08; see FR-CC-02.md
```
