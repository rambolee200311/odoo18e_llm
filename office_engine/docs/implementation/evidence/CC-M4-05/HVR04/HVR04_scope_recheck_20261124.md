# HVR-04 范围与下载文件复核（2026-11-24）

## 结论

Thread 2807 的第二轮下载件与当时生成的 Candidate 一致，但不符合原 HVR-04 的验收范围。该验收范围此前已澄清为 `Outbound Date` (`o_date`)；project ID 1 `HOYMILES` 在此日期范围内为 **0 条订单、0 条明细**。用户后来贴出的 `date`（Order Date）ORM 查询，本次仅作为另一个日期字段的对照查询执行，结果为 **228 条订单、382 条明细**，全部属于 project ID 1；这不是对 HVR-04 日期条件的变更。下载件仍有 7 条合成 project ID 29 的记录，不符合原 `o_date` 验收范围，因此 HVR-04 业务结果为 **FAIL**。

Thread 2807 的原始调用、Candidate、Accept、Finalize、下载及原有 Oracle 报告均保留，不改写历史轨迹。原 Oracle 验证的是名称包含 Hoymiles 的合成项目；其 7 行既不符合原 HVR-04 的 `o_date` 范围，也不等于 Order Date 对照查询的 228 单结果。

## 查询定义

`world.depot.outbound.order.project` 是指向 `project.project` 的 Many2one，不能直接将字符串作为 Many2one ID。原 HVR-04 使用 `Outbound Date`。为解释 0 条结果，先按 project ID 1 查询 `o_date`；用户随后贴出的 `date` Domain 仅作为独立对照原样执行，不更改 HVR 验收字段：

```python
projects = env['project.project'].search([('name', '=ilike', 'hoymiles')])
orders = env['world.depot.outbound.order'].search([
    ('project', 'in', projects.ids),
    ('o_date', '>=', '2026-09-01'),
    ('o_date', '<=', '2026-09-30'),
], order='o_date, id')
```

Order Date 对照查询（非 HVR-04 验收条件）：

```python
orders = env['world.depot.outbound.order'].search([
    ('project.name', 'ilike', 'Hoymiles'),
    ('project.name', '!=', 'M4TV-20261117-7F2A Hoymiles Europe'),
    ('date', '>=', '2026-09-01'),
    ('date', '<', '2026-10-01'),
])
```

数据库为 `odoo18e_llm`。只读 ORM 返回：

| 检查 | 实际结果 |
|---|---|
| 项目名称包含 `hoymiles` | ID 1 `HOYMILES`；ID 29 `M4TV-20261117-7F2A Hoymiles Europe`；ID 30 `M4TV-20261117-7F2A Hoymiles Europe East`；ID 31 `M4TV-20261117-7F2A hoymiles Europe South` |
| 项目名称精确匹配 `HOYMILES`（`=ilike`） | 仅 ID 1 |
| ID 1 + Outbound Date `o_date` 2026-09 | 0 张订单，0 条产品明细；这是此前 HVR 澄清采用的日期字段 |
| 用户所贴 `date` Domain（仅对照，不改变 HVR 条件） | 228 张订单、382 条产品明细；全部属于项目 ID 1 `HOYMILES` |
| 用户此前举例订单 ID 272 | 项目 ID 1 `HOYMILES`；Order Date `2025-10-20`；Outbound Date 为空，不符合本次日期条件 |
| 子串查询 `project.name ilike 'hoymiles'` + `o_date` 2026-09 | 7 张订单，全部属于项目 ID 29 的合成 HVR 项目；ID 30、31 没有匹配订单 |

## 下载工作簿核验

核验对象：`HVR04_round2_final_download_Thread2807.xlsx`。本地 Downloads 中用户下载文件的 SHA 与保存的证据副本相同：

`62363ce4d2b5f2827e188fa0648f2777cd2a6dcd1dde646798873f1bb4539f7c`

工作簿有 7 行，身份为 `[3559, 3568, 3577, 3565, 3574, 3562, 3571]`。逐条 ORM 检查确认它们全部关联 project ID 29，而非 project ID 1。其 BillNo 为 `OO202611...`，Reference 含 `M4REF-M4TV...`；产品名也含 `M4TV-20261117-7F2A`，均属于合成测试夹具。7 行的 `delivery_street`、`delivery_city`、`delivery_zip` 均为空 (`False`)，与工作簿中的收货地址/城市/邮编空值一致。

因此，文件本身可读且数据与合成记录一致，但不属于 HVR-04 已确认的 `o_date` 数据范围；该范围是零结果，正确行为应报告无记录并停止。用户后来贴出的 `date` 对照查询有 228 单/382 明细，但不是对 HVR-04 验收条件的修改。Thread 2807 的 7 行也不符合该对照查询。

## 登录错误证据边界

当前内置浏览器实际页面为 `http://127.0.0.1:8091/web/login`，标题 `400 | My Website`，DOM 显示 `Oops! Something went wrong.`。用户提供的 traceback 明确为 Odoo `BadRequest('Session expired (invalid CSRF token)')`，所以这是登录 POST 的 Session/CSRF 校验失败，不是密码错误。服务日志还记录：请求会话曾绑定到 `odooce_karlrapp`，被当前 `dbfilter` 拒绝并注销（例如 2026-11-24 03:59、04:00）；随后有成功登录 `odoo18e_llm` 的 POST 303。该记录证明本地环境确实发生过数据库/Session 上下文不一致，但日志没有请求关联 ID，无法确认它就是用户当前截图对应的那次 POST 的直接原因；具体因果仍为 UNKNOWN。

安全的用户侧恢复方式是重新打开一个新鲜的 `/web/login` 页面后再提交登录；不要重复提交已过期的旧表单。当前证据不支持重置密码作为修复措施。

## 根因与影响

| 分类 | 结论 |
|---|---|
| 查询技术执行 | `project.name ilike` 正确返回 7 条项目 ID 29 的记录；Retriever 按其 Domain 执行。 |
| Agent/验收范围 | Thread 2807 为原 HVR-04 的 `o_date` 零结果范围生成了 7 行合成项目记录；Order Date 对照查询为 228 单，但不改变原验收范围。 |
| 测试夹具 | 用于 M4 验收的合成项目混入了 `Hoymiles` 名称，且 7 行地址字段为空；Oracle 将宽泛名称包含范围当成了目标范围。 |
| 文件验证 | SHA、XLSX 可读性和内容对错误选中记录的匹配不等于业务数据集正确。 |
| 结论 | Thread 2807 的 UI/工具调用和文件生命周期事实保留；HVR-04 原 `o_date` 业务范围为零结果，生成 7 行合成记录属 FAIL。`date` 的 228 单/382 明细仅为独立对照，不更改 HVR-04。 |

没有修改 Odoo 业务数据、代码、Prompt 或工具 Schema。本次只读 ORM 查询和本地工作簿读取。
