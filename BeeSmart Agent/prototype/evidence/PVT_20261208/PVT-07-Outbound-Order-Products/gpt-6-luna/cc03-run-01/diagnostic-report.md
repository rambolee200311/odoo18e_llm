# PVT-07 失败诊断补充：create_view 字段路径与错误映射

## 结论

这次失败**不是已证实的业务模型读取权限不足，也不是排序错误**。最早触发的是直接模型 View Generator 的字段名可用性检查：Agent 把八个跨模型展示列作为带点号的字段路径传给出库订单产品行模型；直接模型分支只用该模型自身的 `fields_get()` 检查字段名，不解析关联路径。校验因此把这些列列为不可用，并抛出 `AccessError`。

随后 Runtime 将所有未专门分类的 `AccessError` 一律映射为 `access_denied` 和“当前用户无法访问所请求资源”。模型只收到这条泛化错误，于是最终答复把字段路径不受此分支支持，误述成用户无权访问视图。日志保留了原始异常，因此可以和模型收到的错误分开辨认。

## 1. `create_view` 完整调用参数与返回

Run `f171424b61f14cfe8b4752eb79a43ec4` 的第 3 次 Responses 输出 `create_view` Function Call，第 5 次工具调用执行以下参数：

```json
{
  "name": "Hoymiles 2026年9月已确认正常出库订单产品明细",
  "view_type": "list",
  "model": "world.depot.outbound.order.product",
  "domain": [
    ["outbound_order_id.project.owner.name", "ilike", "Hoymiles"],
    ["outbound_order_id.date", ">=", "2026-09-01"],
    ["outbound_order_id.date", "<", "2026-10-01"],
    ["outbound_order_id.type", "=", "outbound"],
    ["outbound_order_id.state", "=", "confirm"]
  ],
  "fields": [
    "outbound_order_id.billno",
    "outbound_order_id.reference",
    "outbound_order_id.date",
    "outbound_order_id.unload_company",
    "outbound_order_id.delivery_country_id",
    "product_id.default_code",
    "product_id.name",
    "quantity",
    "product_id.uom_id"
  ],
  "order": "outbound_order_id.date asc, outbound_order_id.billno asc, product_id.default_code asc"
}
```

工具调用在 **0 ms** 内失败。Runtime 诊断日志记录：

- 原始 `exception_type`: `AccessError`
- 原始 `exception`: `One or more requested fields are unavailable to the current user.`
- Function Calling 返回给模型的内容：

```json
{"error":{"type":"access_denied","message":"The current user cannot access the requested resource.","details":{}}}
```

以上完整调用参数、调用 ID、请求序号及工具事件在 [`runtime-trace.json`](runtime-trace.json) 中。

## 2. 源码触发顺序

直接模型入口见 [`view_generator.py:20`](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/view_generator.py:20>)：

1. `_readable_model()` 在第 31 行取得模型；其第 206 行执行 `record_model.check_access("read")`。
2. 第 33 行在订单产品行模型上执行 `fields_get(allfields=selected_fields, ...)`。
3. 第 34 行把不在 `fields_get` 返回字典里的完整字符串放进 `missing_fields`。
4. 第 36 行对非空列表抛出上述固定文案的 `AccessError`。
5. `normalize_order()` 在第 38–41 行才运行；Domain/Order 的 ORM `search()` 在第 44 行。
6. 用户组、资源登记 Header、`ir.ui.view` 和 Window Action 在第 46 行以后才创建。

因此这次执行在第 4 步终止：Domain 没有被该 `create_view` 分支试查，Order 没有被规范化或交给 ORM 校验，视图、Action 和登记资源也尚未创建。

## 3. 五类原因判定

| 类别 | 本次判定 | 证据与边界 |
|---|---|---|
| 真正的模型读取权限不足 | **没有证据；控制流显示模型读取检查已通过。** | `_readable_model()` 的 `check_access("read")` 先于字段检查。运行记录的原始异常与 View Generator 第 36 行的自定义异常文本完全一致，说明流程已进入字段检查。用户也提供了可正常打开的[出库订单记录链接](http://127.0.0.1:8091/odoo/action-708/1399/world.depot.outbound.order/world.depot.outbound.order/15)。但本次没有执行记录 Domain 查询，所以不能据此声称 Domain 下每条记录的 record rule 均已验证。 |
| 字段不存在 | **关联目标上的字段有元数据证据；复合点路径不是订单产品行模型的直接字段。** | 第 1 次 `describe_model` 返回行模型直接字段 `outbound_order_id`、`product_id`、`quantity`，并显示前两个是 Many2one。后续元数据返回订单的 `billno/reference/date/unload_company/delivery_country_id` 和产品的 `default_code/name/uom_id`。因此业务字段分别存在于关联模型；但 `outbound_order_id.billno` 等完整点路径不是行模型 `fields_get` 的直接键。日志没有记录 `missing_fields` 的具体数组，不能把某个单字段缺失说成 Runtime 明确记录的异常。 |
| 关联字段不受当前直接 View 分支支持 | **这是触发本次失败的根因。** | `create_view()` 把原样字段列表传给目标行模型的 `fields_get`，没有逐段解析 Many2one 路径；`build_list_arch()` 也只是按字段名建列。八个关联字段因此被判为 unavailable。`quantity` 是唯一直接列。这里的 “unavailable” 是 View Generator 的统一字段检查结果，不等同于用户无权读取关联业务记录。 |
| 排序不支持或排序错误 | **不是本次触发点；无法据本轮断言直接排序是否通过。** | 字段检查先于 `normalize_order()` 和 `business_model.search(..., order=...)`。日志证明排序字符串已被模型传入，但排序校验/ORM 执行均未发生。直接分支的 `normalize_order()` 语法正则允许点号字段名，但这不证明 Odoo ORM 最终接受该关系排序。结果集分支则明确按逻辑列验证并生成多字段排序；该分支本轮没有调用。 |
| 其他技术错误 | **未观察到。** | 请求在字段检查处终止；无 XML View、Action 创建错误，也没有 Domain、数据库或排序异常日志。 |

### 元数据探索中的单位字段

第 2 次 Responses 还查询了订单产品行上的 `product_uom`、`product_uom_id`、`uom_id`，返回空字段集。这次探索结果本身不是 `create_view` 的失败原因：最终参数用了 `product_id.uom_id`，而 `describe_model(product.product)` 已返回 `uom_id` 关联 `uom.uom`。问题仍是直接视图分支不解析点路径。

## 4. 原始异常如何变成误导性的 `access_denied`

Runtime 在 [`agent_runtime.py:251`](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:251>) 的异常分支捕捉工具错误，诊断日志同时保存 `exception_type`、原始 `exception` 和映射后的 `result`。随后 [`_tool_error()`](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:1377>) 对任意 `AccessError` 都返回相同的 `access_denied` 类型、泛化消息和空 `details`；它没有区分：

- `_readable_model().check_access("read")` 的实际模型 ACL 拒绝；
- `fields_get` 缺少字段时由 View Generator 主动抛出的 `AccessError`；
- 关联路径目标读取权限问题；
- 其他 Odoo `AccessError`。

第 4 次 Responses 的实际输入只有泛化的 `access_denied` 返回值，不含原始异常文本或缺失字段信息。模型最后复述“当前 Odoo 用户无权访问”是对 Runtime 映射结果的误读；源头的错误分类把字段校验失败伪装成权限拒绝。这解释了 UI 结论为什么错误，而不是证明用户不能访问记录。

## 5. Agent 是否使用 CC-02 临时结果集能力

**没有使用。** 这次调用链只有 `describe_model` 和直接模式 `create_view`；未出现 `search_records`、`result_mode="local"`、`columns`、`result_ref`、`transform_result` 或结果集引用。

本次首个 Responses 请求实际提供的 `_INSTRUCTIONS` 已明确：投影/计算结果应使用 `search_records(result_mode="local", columns)`，Many2one 路径可作为 `source`，本地完整物化只向模型返回 `result_ref`、列结构、数量和技术摘要；再用 `create_view(result_ref, order_by)` 创建 List View。工具 Schema 也同时包含这些参数。相关源码：

- [`_INSTRUCTIONS`，agent_runtime.py:83](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:83>)。
- `search_records` 本地投影：[`agent_runtime.py:595`](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:595>)、[`agent_runtime.py:636`](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:636>)。
- Many2one 路径解析：[`agent_runtime.py:778`](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:778>)。
- `result_ref` List View：[`view_generator.py:94`](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/view_generator.py:94>)。

PVT-07 所需的列以出库产品行作为数据粒度，行上已有到订单及产品的 Many2one。所需列可作为本地逻辑列从这些关联路径投影；排序可用逻辑列 `order_by`。此方案本会把完整投影保留在 Odoo 临时结果集里，不向模型发送完整业务行。

从可观察证据能确定的是：模型进行了元数据探索后选了直接视图参数，并没有使用已提供的 CC-02 工具路径。日志不含模型隐藏推理，因此不能断言它内部为何做此选择。最稳妥的判断是**这轮 Agent 的工具路径选择未匹配“多模型字段投影”任务**；不是 CC-02 能力未加载或工具 Schema 不存在。

## 6. 证据边界与本轮状态

- 本诊断只读取了本轮 Runtime 日志、首个请求中实际发送的 Prompt/工具 Schema，以及当前对应源码；没有重提任务、执行数据查询或读取结果行。
- Runtime 的 `agent_runtime.py` 文件 SHA-256 与本轮 preflight 记录一致：`ab2e47ad322e6642795e21e4bd90d6f3e1157909c614eff438208bc1e889638e`。
- 没有 List View URL；用户记录链接不是本次任务交付的 List View，因此不将其当成交付结果。
- 本轮结论：**工具调用路径与字段校验失败；权限不足未被证实；排序未执行；CC-02 本地投影能力未被 Agent 使用；PVT-07 未交付。**

详细逐次输入/输出仍见 [`runtime-trace.json`](runtime-trace.json)，原始执行报告见 [`report.md`](report.md)。
