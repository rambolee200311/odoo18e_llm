# IP-CC-03 — Odoo 18 关联 Record Rule 与 List RPC 原始行为探测

**时间：** 2026-12-11（Asia/Shanghai）  
**环境：** 本地 Docker Odoo 18，非生产数据库 `odoo18e_llm`，Odoo 访问端口 8070。  
**数据：** 本次探测使用随机合成联系人、用户及 Record Rule；每个探测在 Odoo Shell 的 Savepoint 内执行并回滚，不保留记录。

## 探测方式

使用 Odoo Shell 经 ORM 创建两个合成 `res.partner`（一个可见子联系人关联一个被隐藏父联系人）、一个内部测试用户及只允许子联系人的全局 `res.partner` Read Rule。以该用户调用原生 ORM/Web Model 方法，仅记录访问状态、计数以及合成标记是否出现在响应；不读写生产数据。

```text
docker compose -f "BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml" exec -T odoo \
  python3.11 /workspace/odoo-bin shell \
  -c /tmp/odoo-ipcc03-l2.conf -d odoo18e_llm --no-http
```

## 原始判定值

```json
{
  "root_search_filters_hidden": true,
  "relation_domain_hidden_parent_count": 0,
  "web_read_display_name_succeeded": true,
  "web_read_display_name_leaks_marker": true,
  "web_read_display_name_related_id_present": true,
  "web_search_read_display_name_succeeded": true,
  "web_search_read_display_name_leaks_marker": true,
  "read_group_hidden_id": true,
  "read_group_hidden_marker": true,
  "read_group_summary": "group parent_id=(synthetic hidden partner id, synthetic marker), __count=1",
  "export_error_type": "AccessError",
  "parent_id.name_relation_order": "ValueError"
}
```

Odoo 原生 List 的 `web_read()` 对 Many2one `display_name` 存在 `co_records.sudo()` 分支；隔离探测确认 `web_read` 与 `web_search_read` 响应可包含被 Record Rule 隐藏的关联 ID/名称。`read_group/web_read_group` 的 Many2one 分组亦返回被隐藏关联记录的名称、ID 和根记录计数。相同探测中的关系 Domain 返回 0；关系字段导出抛出 AccessError。以上差异是本 CC 需要处理的可复现技术缺口，不能用单一的“ORM 会自动执行 Record Rules”概括。

## Odoo 数据 RPC / Action 识别探测依据

- Odoo 18 `odoo/addons/web/controllers/dataset.py::DataSet.call_kw` 接收 `model`、`method`、`args`、`kwargs` 和可选 `path`，没有独立的 Window Action ID 参数。
- `web/action/load` 以及 `load_views` 会带 Action ID；后续原生 List 数据 RPC 经 `odoo/addons/web/static/src/core/orm_service.js::ORM.call` 构造 `{model, method, args, kwargs}`，Action context 合并进 `kwargs.context`。
- 因此 Context 中的标记只能定位请求；Action/Header 归属、owner、TTL、模型和资源注册必须由服务端读取持久记录确认。真实 UI 的 Context 删除与同源 Referer 行为列入 L2 验收。

## 限制

此探测针对 `res.partner.parent_id` 与本次生成的全局规则，不推断所有业务模型、字段、计算字段、聚合和自定义 override。后续 L1/L2 使用针对性隔离用例验证本次实现，不以此探测替代 CC-03 验收。
