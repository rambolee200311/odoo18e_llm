"""Deterministic, current-user ORM collection for a resolved export plan."""

from __future__ import annotations

import hashlib
import json
import re

from odoo import _, fields
from odoo.exceptions import AccessError, ValidationError

from .m4_tv_test_hooks import configured_fault, consume_fault


_PAGE_SIZE = 100
_MAX_PAGE_SIZE = 500
_MAX_DOMAIN_LIST = 1000
_MAX_ROOT_ROWS = 25000
_MAX_RELATION_ROWS = 50000
_MAX_PAGES = 1000
_MAX_HANDOFF_BYTES = 1_000_000
_COLLECTION_KEY = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")


def _canonical_json(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
        default=str,
    )


def _sha(value):
    return hashlib.sha256(value).hexdigest()


def _unique(values, label):
    """检查计划列表中没有重复项。

    参数：``values`` 是待校验的名称序列；``label`` 用于生成错误提示。
    返回：保持输入顺序的列表；发现重复名称时抛出 ``ValidationError``。
    """
    result = []
    seen = set()
    for value in values:
        if value in seen:
            raise ValidationError(_("Duplicate %(label)s in the export plan.", label=label))
        seen.add(value)
        result.append(value)
    return result


def _as_relation_ids(value, *, many2one=False):
    """将 Odoo ORM 关系值转换为真实记录 ID 列表。

    参数：``value`` 是 ``search_read`` 返回的关系值；``many2one`` 表示单值关系。
    返回：关系记录 ID；遇到无法识别的 ORM 形状时抛出 ``ValidationError``。
    """
    if value in (False, None):
        return []
    if isinstance(value, int) and not isinstance(value, bool):
        return [value]
    if not isinstance(value, (list, tuple)):
        raise ValidationError(_("The ORM returned an invalid relation value."))
    if (
        many2one
        and len(value) == 2
        and isinstance(value[0], int)
        and not isinstance(value[0], bool)
        and isinstance(value[1], str)
    ):
        return [value[0]]
    result = []
    for item in value:
        if isinstance(item, int) and not isinstance(item, bool):
            result.append(item)
        elif isinstance(item, (list, tuple)) and item and isinstance(item[0], int) and not isinstance(item[0], bool):
            result.append(item[0])
        else:
            raise ValidationError(_("The ORM returned an invalid relation identity."))
    return result


def _chunks(values, size):
    """按指定上限顺序切分 ID 或值序列，供 ORM 批量查询使用。

    参数：``values`` 是输入序列；``size`` 是每批元素上限。
    返回：依输入顺序产生的切片，不复制或重排元素。
    """
    for start in range(0, len(values), size):
        yield values[start : start + size]


def _read_pages(
    model, domain, fields, order, *, page_size, max_rows, row_budget=None,
    page_budget=None, test_thread_id=None
):
    """按稳定顺序读取全部分页，并仅在隔离测试 Thread 上执行受控故障注入。

    参数：``model``、``domain``、``fields`` 和 ``order`` 描述 ORM 查询；
    page_size、max_rows、row_budget 与 page_budget 限制单次读取和请求累计范围；
    ``test_thread_id`` 仅供精确白名单测试故障使用，普通调用不传入。
    返回：记录列表、可见总数和实际读取页数。
    """
    if not 1 <= page_size <= _MAX_PAGE_SIZE:
        raise ValidationError(_("The export page size is outside its configured bound."))
    page_budget = _MAX_PAGES if page_budget is None else page_budget
    if type(page_budget) is not int or page_budget < 1:
        raise ValidationError(_("The export exceeded its configured page limit."))
    domain = list(domain or [])
    count = model.search_count(domain)
    if count > max_rows:
        raise ValidationError(_("The requested dataset exceeds the configured row limit."))
    rows = []
    identities = set()
    offset = 0
    pages = 0
    while True:
        pages += 1
        if pages > min(_MAX_PAGES, page_budget):
            raise ValidationError(_("The export exceeded the configured page limit."))
        page = model.search_read(
            domain,
            fields=fields,
            limit=page_size,
            offset=offset,
            order=order,
        )
        if not isinstance(page, list) or len(page) > page_size:
            raise ValidationError(_("The ORM returned an invalid page."))
        if not page and offset < count:
            raise ValidationError(_("The export page made no progress before the counted result was complete."))
        for row in page:
            record_id = row.get("id") if isinstance(row, dict) else None
            if type(record_id) is not int or record_id < 1 or record_id in identities:
                raise ValidationError(_("The export contains a missing or duplicate record identity."))
            identities.add(record_id)
            rows.append(row)
            if len(rows) > max_rows or (row_budget is not None and len(rows) > row_budget):
                raise ValidationError(_("The export exceeded its configured row budget."))
        next_offset = offset + len(page)
        has_more = next_offset < count
        if pages == 1 and has_more and test_thread_id:
            injected = consume_fault(
                model.env,
                test_thread_id,
                "collector_page_failure",
                "after_first_page_before_next_page",
                page_count=pages,
                returned_count=len(rows),
                expected_count=count,
            )
            if injected:
                raise ValidationError(
                    "M4 test injection: Collector stopped after the first page before the complete dataset was collected. "
                    "No Candidate was created."
                )
        if has_more and len(page) != page_size:
            raise ValidationError(_("The counted export changed while it was being collected."))
        if not has_more:
            break
        if next_offset <= offset:
            raise ValidationError(_("The export page did not advance."))
        offset = next_offset
    if len(rows) != count or len(identities) != count:
        raise ValidationError(_("The collected record count does not match the ORM count."))
    return rows, count, pages


def _validate_single_root_plan(env, source_query, collections, tables, verification_profile):
    """验证 Agent 已确定的查询、关系图及输出计划。

    参数：``env`` 是当前用户的 ORM 环境；其他参数描述根查询、按拓扑顺序
    声明的关系边、工作表列和验证类型。关系表的 ``parent.<field>`` 指向该边
    的直接父节点。返回带 Registry 字段类型与稳定排序的规范化执行计划。
    """
    if not isinstance(source_query, dict):
        raise ValidationError(_("source_query must be an object."))
    model_name = source_query.get("model")
    fields = source_query.get("fields")
    domain = source_query.get("domain", [])
    order = source_query.get("order") or ""
    if not isinstance(model_name, str) or not model_name:
        raise ValidationError(_("An export model is required."))
    if not isinstance(fields, list) or any(not isinstance(name, str) or not name for name in fields):
        raise ValidationError(_("Export fields must be a list of field names."))
    if not isinstance(domain, list) or not isinstance(order, str) or len(order) > 512:
        raise ValidationError(_("The export domain or order is invalid."))
    if verification_profile not in {"record_projection", "grouped_aggregate", "semantic_transform"}:
        raise ValidationError(_("An export verification profile is required."))
    if not isinstance(collections, list) or not isinstance(tables, list) or not tables:
        raise ValidationError(_("The export requires a tables plan and an optional collections list."))

    retriever = env["llm.tool"].search([("name", "=", "odoo_record_retriever")], limit=1)
    if not retriever:
        raise ValidationError(_("The existing Odoo Retriever is unavailable."))
    root_model = retriever._retriever_model(model_name)
    normalized_domain = retriever._retriever_validate_domain(root_model, domain)
    retriever._retriever_validate_order_fields(root_model, order)
    stable_order = retriever._retriever_stable_order(order)
    selected_fields = _unique(fields, "root field")
    for name in selected_fields:
        if name == "id":
            continue
        field = root_model._fields.get(name)
        if not field:
            raise ValidationError(_("An export field does not exist on the selected model."))
        if field.type in {"one2many", "many2many"}:
            # 明确指出计划字段位置，方便 Agent 在只读拒绝后精确修订，不改变查询契约。
            raise ValidationError(_(
                "One2many or Many2many fields belong only in collections, not source_query.fields; "
                "remove '%(field)s' from source_query.fields and declare the relation once in collections.",
                field=name,
            ))
        retriever._retriever_validate_field_path(root_model, name)
    root_field_types = {
        name: ("integer" if name == "id" else root_model._fields[name].type)
        for name in selected_fields
    }

    normalized_collections = []
    collection_keys = set()
    model_by_key = {"root": root_model}
    fields_by_key = {"root": set(selected_fields)}
    for item in collections:
        if not isinstance(item, dict):
            raise ValidationError(_("Each collection plan must be an object."))
        key = item.get("key")
        parent_key = item.get("parent_key", "root")
        if parent_key is None or parent_key == "":
            parent_key = "root"
        relation_field_name = item.get("relation_field")
        relation_model_name = item.get("relation_model")
        child_fields = item.get("fields")
        inverse_field_name = item.get("inverse_field")
        child_order = item.get("order") or ""
        if (
            not isinstance(key, str)
            or not _COLLECTION_KEY.fullmatch(key)
            or key in collection_keys
            or not isinstance(parent_key, str)
            or parent_key not in model_by_key
            or not isinstance(relation_field_name, str)
            or not isinstance(relation_model_name, str)
            or not isinstance(child_fields, list)
            or any(not isinstance(name, str) or not name for name in child_fields)
            or not isinstance(child_order, str)
            or len(child_order) > 512
        ):
            raise ValidationError(_("A collection plan contains invalid identifiers or fields."))
        parent_model = model_by_key[parent_key]
        parent_fields = fields_by_key[parent_key]
        relation = parent_model._fields.get(relation_field_name)
        if not relation or relation.type not in {"many2one", "one2many", "many2many"}:
            raise ValidationError(_("The selected collection field is not a supported relation on its parent model."))
        retriever._retriever_validate_field_path(parent_model, relation_field_name)
        if relation.comodel_name != relation_model_name:
            raise ValidationError(_("The collection model does not match the Registry relation."))
        if relation.type == "one2many":
            actual_inverse = getattr(relation, "inverse_name", None)
            if not actual_inverse or inverse_field_name != actual_inverse:
                raise ValidationError(_("The One2many inverse field does not match the Registry."))
        elif inverse_field_name not in (None, False, ""):
            raise ValidationError(_("inverse_field is only valid for One2many collections."))
        child_model = retriever._retriever_model(relation_model_name)
        retriever._retriever_validate_order_fields(child_model, child_order)
        clean_child_fields = _unique(child_fields, "collection field")
        for name in clean_child_fields:
            if name == "id" or name == inverse_field_name:
                continue
            field = child_model._fields.get(name)
            if not field:
                raise ValidationError(_("A collection field does not exist on its related model."))
            if field.type in {"one2many", "many2many"}:
                # 将关系边字段误放入普通字段列表时，指出其应成为下一级集合边，便于只读纠错。
                raise ValidationError(_(
                    "Relation field '%(field)s' cannot appear in collection '%(collection)s' fields. "
                    "Declare it once as a separate collection edge with parent_key='%(collection)s'.",
                    field=name,
                    collection=key,
                ))
            retriever._retriever_validate_field_path(child_model, name)
        child_field_types = {
            name: ("integer" if name == "id" else child_model._fields[name].type)
            for name in clean_child_fields
        }
        parent_field_types = {
            f"parent.{name}": ("integer" if name == "id" else parent_model._fields[name].type)
            for name in parent_fields
        }
        normalized = {
            "key": key,
            "parent_key": parent_key,
            "relation_field": relation_field_name,
            "relation_type": relation.type,
            "relation_model": relation_model_name,
            "inverse_field": inverse_field_name or (getattr(relation, "inverse_name", None) or None),
            "fields": clean_child_fields,
            "field_types": {**child_field_types, **parent_field_types},
            "parent_field_types": parent_field_types,
            "order": retriever._retriever_stable_order(child_order),
        }
        normalized_collections.append(normalized)
        collection_keys.add(key)
        model_by_key[key] = child_model
        fields_by_key[key] = set(clean_child_fields)

    normalized_tables = []
    table_names = set()
    for table in tables:
        if not isinstance(table, dict):
            raise ValidationError(_("Each output table plan must be an object."))
        name, source, columns = table.get("name"), table.get("source"), table.get("columns")
        if (
            not isinstance(name, str)
            or not name.strip()
            or len(name) > 31
            or any(char in name for char in "[]:*?/\\")
            or name.casefold() in table_names
            or not isinstance(source, str)
            or source not in {"root", *(item["key"] for item in normalized_collections)}
            or not isinstance(columns, list)
            or not columns
        ):
            raise ValidationError(_("An output table name, source, or columns list is invalid."))
        table_names.add(name.casefold())
        source_fields = fields_by_key[source]
        parent_source_fields = set() if source == "root" else set(
            next(item for item in normalized_collections if item["key"] == source)["parent_field_types"]
        )
        clean_columns = []
        for column in columns:
            source_field = column.get("source_field") if isinstance(column, dict) else None
            label = column.get("label") if isinstance(column, dict) else None
            is_computed = source_field is None
            if (
                not isinstance(column, dict)
                or "source_field" not in column
                or not isinstance(label, str)
                or not label
                or (
                    not is_computed
                    and (
                        not isinstance(source_field, str)
                        or source_field not in source_fields | parent_source_fields
                    )
                )
                or (is_computed and verification_profile != "semantic_transform")
            ):
                raise ValidationError(_(
                    "An output column must reference a selected source field; only semantic_transform may "
                    "declare a computed column with source_field=null. Relation tables may use parent.<field> "
                    "only for a selected field on their immediate parent node."
                ))
            operation = column.get("aggregate_operation")
            if operation is not None and (
                not isinstance(operation, str) or not operation.strip() or len(operation) > 64
            ):
                raise ValidationError(_("An aggregate operation must be a non-empty string."))
            if is_computed and operation:
                raise ValidationError(_("A computed semantic column cannot declare an aggregate operation."))
            if operation and verification_profile != "grouped_aggregate":
                raise ValidationError(_("Aggregate operations require the grouped_aggregate verification profile."))
            clean_column = {"label": label, "source_field": source_field}
            if operation:
                clean_column["aggregate_operation"] = operation.strip().lower()
            clean_columns.append(clean_column)
        if verification_profile == "grouped_aggregate" and len(
            {column["label"] for column in clean_columns}
        ) != len(clean_columns):
            raise ValidationError(_("An output table cannot contain duplicate planned column labels."))
        normalized_tables.append({"name": name.strip(), "source": source, "columns": clean_columns})
    if verification_profile == "record_projection":
        planned_sources = {table["source"] for table in normalized_tables}
        if "root" not in planned_sources or any(item["key"] not in planned_sources for item in normalized_collections):
            raise ValidationError(_("A record projection must include a table for the root and each selected collection."))
    return {
        "model": model_name,
        "model_obj": root_model,
        "domain": normalized_domain,
        "fields": selected_fields,
        "field_types": root_field_types,
        "order": stable_order,
        "collections": normalized_collections,
        "tables": normalized_tables,
        "verification_profile": verification_profile,
        "retriever": retriever,
    }


def _validate_plan(env, source_query, collections, tables, verification_profile, sources=None):
    """统一校验旧单根与多根查询计划，并解析表和列的数据来源引用。

    参数：source_query / collections 是旧单根格式；sources 是新格式，每项含唯一
    root key、根查询及其关系边。返回统一根计划及单一工作簿输出计划。多根计划只校验
    依赖引用，不在本地执行跨根 join 或业务计算。
    """
    if sources is None:
        if any(
            table.get("source_nodes") is not None
            or any(column.get("source_refs") is not None for column in table.get("columns", []) if isinstance(column, dict))
            for table in tables or [] if isinstance(table, dict)
        ):
            raise ValidationError(_("Legacy single-root tables cannot mix source_nodes or source_refs."))
        plan = _validate_single_root_plan(env, source_query, collections or [], tables, verification_profile)
        plan.update({"root_key": "root", "roots": [plan], "multi_root": False})
        return plan

    if source_query is not None or collections not in (None, []):
        raise ValidationError(_("Use either the legacy single-root request or sources, not both."))
    if not isinstance(sources, list) or len(sources) < 2:
        raise ValidationError(_("A multi-root export requires at least two sources."))
    if verification_profile not in {"record_projection", "grouped_aggregate", "semantic_transform"}:
        raise ValidationError(_("An export verification profile is required."))
    if not isinstance(tables, list) or not tables:
        raise ValidationError(_("The export requires a tables plan."))

    roots = []
    root_keys = set()
    for source in sources:
        if not isinstance(source, dict):
            raise ValidationError(_("Each source plan must be an object."))
        key = source.get("key")
        if not isinstance(key, str) or not _COLLECTION_KEY.fullmatch(key) or key in root_keys:
            raise ValidationError(_("Each source must have a unique valid key."))
        query = source.get("source_query")
        edges = source.get("collections")
        if not isinstance(query, dict) or not isinstance(edges, list):
            raise ValidationError(_("Each source requires its own query and collections list."))
        # 复用单根 Registry / Domain / 关系图校验；虚拟输出列只满足旧校验器前置条件，
        # 不参与业务数据收集、envelope 或最终输出计划。
        internal_table = [{
            "name": "_source_plan",
            "source": "root",
            "columns": [{"label": "_source_plan", "source_field": None}],
        }]
        root_plan = _validate_single_root_plan(
            env, query, edges, internal_table, "semantic_transform"
        )
        root_plan.pop("tables", None)
        root_plan["key"] = key
        roots.append(root_plan)
        root_keys.add(key)

    retriever = roots[0]["retriever"]
    roots_by_key = {root["key"]: root for root in roots}

    def node_fields(root_key, node_key):
        """返回指定根节点或关系节点实际声明的字段集合。"""
        root = roots_by_key.get(root_key)
        if not root:
            return None
        if node_key == "root":
            return set(root["fields"])
        edge = next((item for item in root["collections"] if item["key"] == node_key), None)
        return set(edge["fields"]) if edge else None

    normalized_tables = []
    table_names = set()
    declared_nodes = {(root["key"], "root") for root in roots}
    declared_nodes.update(
        (root["key"], edge["key"]) for root in roots for edge in root["collections"]
    )
    for table in tables:
        if not isinstance(table, dict):
            raise ValidationError(_("Each output table plan must be an object."))
        name = table.get("name")
        source_nodes = table.get("source_nodes")
        columns = table.get("columns")
        if (
            not isinstance(name, str) or not name.strip() or len(name) > 31
            or any(char in name for char in "[]:*?/\\") or name.casefold() in table_names
            or table.get("source") is not None
            or not isinstance(source_nodes, list) or not source_nodes
            or not isinstance(columns, list) or not columns
        ):
            raise ValidationError(_("A multi-root output table has an invalid name, source_nodes, or columns list."))
        table_names.add(name.casefold())
        normalized_nodes = []
        for ref in source_nodes:
            if not isinstance(ref, dict):
                raise ValidationError(_("Each source node reference must be an object."))
            root_key, node_key = ref.get("root_key"), ref.get("node_key")
            node_identity = (root_key, node_key)
            if node_identity not in declared_nodes or node_identity in normalized_nodes:
                raise ValidationError(_("A source_nodes reference is invalid or duplicated."))
            normalized_nodes.append(node_identity)

        clean_columns = []
        for column in columns:
            if not isinstance(column, dict) or column.get("source_field") is not None:
                raise ValidationError(_("Multi-root columns must use source_refs, not source_field."))
            label, refs = column.get("label"), column.get("source_refs")
            if not isinstance(label, str) or not label or not isinstance(refs, list):
                raise ValidationError(_("Each multi-root column requires a label and source_refs list."))
            clean_refs = []
            for ref in refs:
                if not isinstance(ref, dict):
                    raise ValidationError(_("Each source reference must be an object."))
                root_key, node_key, field_name = ref.get("root_key"), ref.get("node_key"), ref.get("field")
                fields_for_node = node_fields(root_key, node_key)
                if (
                    (root_key, node_key) not in normalized_nodes
                    or not isinstance(field_name, str)
                    or fields_for_node is None
                    or field_name not in fields_for_node
                ):
                    raise ValidationError(_("A source_refs entry does not refer to a selected source node field."))
                clean_refs.append({"root_key": root_key, "node_key": node_key, "field": field_name})
            operation = column.get("aggregate_operation")
            if operation is not None and (
                not isinstance(operation, str) or not operation.strip() or len(operation) > 64
            ):
                raise ValidationError(_("An aggregate operation must be a non-empty string."))
            if operation and verification_profile != "grouped_aggregate":
                raise ValidationError(_("Aggregate operations require the grouped_aggregate verification profile."))
            if not clean_refs and verification_profile != "semantic_transform":
                raise ValidationError(_("A source reference is required unless the output is a semantic transform."))
            if verification_profile == "record_projection":
                if len(normalized_nodes) != 1 or len(clean_refs) != 1 or (
                    clean_refs[0]["root_key"], clean_refs[0]["node_key"]
                ) != normalized_nodes[0]:
                    raise ValidationError(_("A record projection column must directly reference its table source node."))
            clean_column = {"label": label, "source_refs": clean_refs}
            if operation:
                clean_column["aggregate_operation"] = operation.strip().lower()
            clean_columns.append(clean_column)
        normalized_tables.append({
            "name": name.strip(),
            "source_nodes": [{"root_key": root_key, "node_key": node_key} for root_key, node_key in normalized_nodes],
            "columns": clean_columns,
        })

    if verification_profile == "record_projection":
        projected_nodes = {
            (node["root_key"], node["node_key"])
            for table in normalized_tables for node in table["source_nodes"]
        }
        if projected_nodes != declared_nodes:
            raise ValidationError(_("A record projection must include each selected root and relation node."))
    return {
        "roots": roots,
        "tables": normalized_tables,
        "verification_profile": verification_profile,
        "retriever": retriever,
        "multi_root": True,
    }


def _collect_one_root(env, plan, root_key, *, page_size, test_thread_id, usage):
    """在请求级共享预算内收集一个根及其关系图，不单独序列化交付文件。"""
    outgoing_fields = {"root": []}
    for edge in plan["collections"]:
        outgoing_fields.setdefault(edge["parent_key"], []).append(edge["relation_field"])
        outgoing_fields.setdefault(edge["key"], [])
    root_fields = list(dict.fromkeys([
        "id", *[name for name in plan["fields"] if name != "id"], *outgoing_fields["root"]
    ]))
    root_remaining = _MAX_ROOT_ROWS - usage["root_records"]
    if root_remaining < 0:
        raise ValidationError(_("The complete export exceeds the configured root-row limit."))
    root_rows, root_count, root_pages = _read_pages(
        plan["model_obj"], plan["domain"], root_fields, plan["order"],
        page_size=page_size, max_rows=root_remaining,
        page_budget=_MAX_PAGES - usage["pages"], test_thread_id=test_thread_id,
    )
    usage["root_records"] += root_count
    usage["pages"] += root_pages
    root_ids = [row["id"] for row in root_rows]
    root_nodes = {
        row["id"]: {
            "id": row["id"],
            "fields": {name: row.get(name) for name in plan["fields"] if name != "id"},
            "relations": {},
        }
        for row in root_rows
    }
    nodes_by_key = {"root": {record_id: [node] for record_id, node in root_nodes.items()}}
    rows_by_key = {"root": {row["id"]: row for row in root_rows}}
    relations = []
    relation_digests = {}
    relation_total = 0
    relation_record_total = 0
    for collection in plan["collections"]:
        parent_key = collection["parent_key"]
        relation_type = collection["relation_type"]
        expected_pairs = set()
        parent_rows = rows_by_key[parent_key]
        for row in parent_rows.values():
            related_ids = _as_relation_ids(
                row.get(collection["relation_field"]), many2one=relation_type == "many2one"
            )
            if len(related_ids) != len(set(related_ids)):
                raise ValidationError(_("The ORM returned a duplicate relation identity."))
            if relation_type == "many2one" and len(related_ids) > 1:
                raise ValidationError(_("A Many2one field returned more than one relation."))
            for related_id in related_ids:
                expected_pairs.add((row["id"], related_id))
        if usage["relation_pairs"] + relation_total + len(expected_pairs) > _MAX_RELATION_ROWS:
            raise ValidationError(_("The related dataset exceeds the configured relation-row limit."))
        relation_remaining = _MAX_RELATION_ROWS - usage["relation_records"] - relation_record_total
        if relation_remaining < 1 and expected_pairs:
            raise ValidationError(_("The related dataset exceeds the configured relation-record limit."))

        child_model = plan["retriever"]._retriever_model(collection["relation_model"])
        query_fields = list(dict.fromkeys([
            "id",
            *[name for name in collection["fields"] if name != "id"],
            *outgoing_fields.get(collection["key"], []),
            *([collection["inverse_field"]] if relation_type == "one2many" else []),
        ]))
        child_by_id = {}
        observed_pairs = set()
        ordered_child_ids = []
        if relation_type == "one2many":
            parent_ids = list(parent_rows)
            for parent_chunk in _chunks(parent_ids, _MAX_DOMAIN_LIST):
                rows, _count, _pages = _read_pages(
                    child_model,
                    [(collection["inverse_field"], "in", parent_chunk)],
                    query_fields,
                    collection["order"],
                    page_size=page_size,
                    max_rows=relation_remaining,
                    row_budget=relation_remaining,
                    page_budget=_MAX_PAGES - usage["pages"],
                    test_thread_id=test_thread_id,
                )
                usage["pages"] += _pages
                for row in rows:
                    parent_ids = _as_relation_ids(row.get(collection["inverse_field"]), many2one=True)
                    if len(parent_ids) != 1 or parent_ids[0] not in parent_rows:
                        raise ValidationError(_("A related record points outside its selected parent dataset."))
                    if row["id"] in child_by_id:
                        raise ValidationError(_("A related record was returned more than once."))
                    child_by_id[row["id"]] = row
                    ordered_child_ids.append(row["id"])
                    observed_pairs.add((parent_ids[0], row["id"]))
        else:
            child_ids = sorted({child_id for _parent_id, child_id in expected_pairs})
            # 同一条全局 ORM 查询维持显式 order 在所有父记录间的排序；
            # 当前关系行预算限制了 ID 数量，因此无需逐父查询或分块重排。
            if child_ids:
                rows, _count, _pages = _read_pages(
                    child_model,
                    [("id", "in", child_ids)],
                    query_fields,
                    collection["order"],
                    page_size=page_size,
                    max_rows=relation_remaining,
                    row_budget=relation_remaining,
                    page_budget=_MAX_PAGES - usage["pages"],
                    test_thread_id=test_thread_id,
                )
                usage["pages"] += _pages
                for row in rows:
                    if row["id"] in child_by_id:
                        raise ValidationError(_("A related record was returned more than once."))
                    child_by_id[row["id"]] = row
                    ordered_child_ids.append(row["id"])
            # Many2one / Many2many 父记录字段是关系边的事实来源；已按 ID
            # 读取并逐项验证目标记录，仅在结构化回执中保留这些边。
            observed_pairs = expected_pairs

        expected_child_ids = {child_id for _parent_id, child_id in expected_pairs}
        if set(child_by_id) != expected_child_ids or observed_pairs != expected_pairs:
            raise ValidationError(_("The related records visible to this user do not match the selected relationship set."))
        relation_total += len(observed_pairs)
        relation_record_total += len(expected_child_ids)
        if usage["relation_records"] + relation_record_total > _MAX_RELATION_ROWS:
            raise ValidationError(_("The related dataset exceeds the configured relation-record limit."))
        if usage["relation_pairs"] + relation_total > _MAX_RELATION_ROWS:
            raise ValidationError(_("The related dataset exceeds the configured relation-row limit."))
        child_nodes_by_id = {}
        parent_nodes = nodes_by_key[parent_key]
        parent_children = {}
        for parent_id, child_id in expected_pairs:
            parent_children.setdefault(parent_id, []).append(child_id)
        child_order_index = {record_id: index for index, record_id in enumerate(ordered_child_ids)}
        edge_pairs = []
        edge_identity_ids = set()
        for parent_id, parent_row in parent_rows.items():
            child_ids = parent_children.get(parent_id, [])
            child_ids.sort(key=lambda record_id: child_order_index.get(record_id, len(child_order_index)))
            parent_node_copies = parent_nodes.get(parent_id)
            if not parent_node_copies:
                raise ValidationError(_("A relation plan references a parent identity absent from the nested dataset."))
            nested_nodes = []
            for child_id in child_ids:
                child_row = child_by_id[child_id]
                child_node = {
                    "id": child_id,
                    "fields": {name: child_row.get(name) for name in collection["fields"] if name != "id"},
                    "relations": {},
                }
                nested_nodes.append(child_node)
                child_nodes_by_id.setdefault(child_id, []).append(child_node)
                edge_identity_ids.add(child_id)
                edge_pairs.append([parent_id, child_id])
            for parent_node in parent_node_copies:
                parent_node.setdefault("relations", {})[collection["key"]] = (
                    nested_nodes[0] if relation_type == "many2one" and nested_nodes else
                    None if relation_type == "many2one" else nested_nodes
                )
        rows_by_key[collection["key"]] = child_by_id
        nodes_by_key[collection["key"]] = child_nodes_by_id
        parent_model_name = (
            plan["model"]
            if parent_key == "root"
            else next(item["relation_model"] for item in plan["collections"] if item["key"] == parent_key)
        )
        identity_digest = _sha(_canonical_json([
            [root_key, collection["key"], collection["relation_model"], record_id]
            for record_id in sorted(edge_identity_ids)
        ]).encode("utf-8"))
        pair_digest = _sha(_canonical_json([
            [root_key, collection["key"], parent_model_name, pair[0], collection["relation_model"], pair[1]]
            for pair in sorted(edge_pairs)
        ]).encode("utf-8"))
        relation_digests[(root_key, collection["key"])] = {
            "identity_sha256": identity_digest,
            "pair_sha256": pair_digest,
        }
        relations.append({
            "key": collection["key"],
            "parent_key": parent_key,
            "relation_field": collection["relation_field"],
            "relation_type": relation_type,
            "relation_model": collection["relation_model"],
            "inverse_field": collection["inverse_field"],
            "fields": collection["fields"],
            "record_count": len(edge_identity_ids),
            "pair_count": len(edge_pairs),
        })

    root_entry = {
        "key": root_key,
        "root": {
            "model": plan["model"],
            "fields": plan["fields"],
            "records": list(root_nodes.values()),
            "record_count": root_count,
        },
        "relations": relations,
    }
    root_identity_digest = _sha(_canonical_json([
        [root_key, plan["model"], record_id] for record_id in root_ids
    ]).encode("utf-8"))
    usage["relation_records"] += relation_record_total
    usage["relation_pairs"] += relation_total
    return {
        "root_entry": root_entry,
        "root_identity_sha256": root_identity_digest,
        "relation_digests": relation_digests,
        "root_count": root_count,
        "root_page_count": root_pages,
        "relation_record_count": relation_record_total,
        "relation_pair_count": relation_total,
        "plan": plan,
    }


def collect_export_dataset(
    env, source_query, collections, tables, verification_profile, *,
    sources=None, page_size=None, test_thread_id=None
):
    """收集单根或多根计划，并只序列化一份 canonical roots envelope。

    旧 source_query / collections 请求先规范化为 key=root 的单根计划；新 sources
    请求为每个根独立收集。页数、根行数、关系记录和关系配对均按一次请求累计。
    """
    collection_started_at = fields.Datetime.to_string(fields.Datetime.now())
    tv_fault = configured_fault(env, test_thread_id) if test_thread_id else None
    if page_size is None and tv_fault and tv_fault.get("fault") == "collector_page_failure":
        page_size = tv_fault.get("page_size", 5)
    page_size = _PAGE_SIZE if page_size is None else page_size
    if type(page_size) is not int or not 1 <= page_size <= _MAX_PAGE_SIZE:
        raise ValidationError(_("The export page size is invalid."))
    plan = _validate_plan(
        env, source_query, collections or [], tables, verification_profile, sources=sources
    )
    usage = {"root_records": 0, "relation_records": 0, "relation_pairs": 0, "pages": 0}
    root_results = []
    for root_plan in plan["roots"]:
        root_key = root_plan.get("key", "root") if plan["multi_root"] else "root"
        root_results.append(_collect_one_root(
            env,
            root_plan,
            root_key,
            page_size=page_size,
            test_thread_id=test_thread_id,
            usage=usage,
        ))
    dataset = {
        "schema_version": "office.export.multi_root_dataset.v1",
        "roots": [item["root_entry"] for item in root_results],
        "tables": plan["tables"],
        "verification_profile": verification_profile,
    }
    payload = _canonical_json(dataset).encode("utf-8")
    if len(payload) > _MAX_HANDOFF_BYTES:
        raise ValidationError(_("The complete export exceeds the configured handoff byte limit."))

    safe_roots = []
    for result in root_results:
        root_plan = result["plan"]
        query_plan = {
            "model": root_plan["model"],
            "domain": root_plan["domain"],
            "fields": root_plan["fields"],
            "order": root_plan["order"],
            "collections": root_plan["collections"],
        }
        safe_roots.append({
            "key": result["root_entry"]["key"],
            **query_plan,
            "query_plan_sha256": _sha(_canonical_json(query_plan).encode("utf-8")),
            "field_types": root_plan["field_types"],
            "page_count": result["root_page_count"],
            "record_count": result["root_count"],
            "identity_sha256": result["root_identity_sha256"],
            "relation_digests": {
                edge_key: digest
                for (_root_key, edge_key), digest in result["relation_digests"].items()
            },
            "relation_record_count": result["relation_record_count"],
            "relation_pair_count": result["relation_pair_count"],
        })

    safe_plan = {
        "roots": safe_roots,
        "tables": plan["tables"],
        "verification_profile": verification_profile,
        "multi_root": plan["multi_root"],
    }
    if not plan["multi_root"]:
        # 保留既有单根 verifier / receipt 所需的内部计划键；handoff 仍只有 roots[]。
        root_plan = root_results[0]["plan"]
        safe_plan.update({
            "model": root_plan["model"],
            "domain": root_plan["domain"],
            "fields": root_plan["fields"],
            "field_types": root_plan["field_types"],
            "order": root_plan["order"],
            "collections": root_plan["collections"],
            "root_key": "root",
        })
    relation_digests = {
        (f"{root_key}:{edge_key}" if plan["multi_root"] else edge_key): digest
        for result in root_results
        for (root_key, edge_key), digest in result["relation_digests"].items()
    }
    security_scope_sha256 = _sha(_canonical_json({
        "user_id": env.uid,
        "company_ids": sorted(env.companies.ids),
    }).encode("utf-8"))
    root_count = sum(item["root_count"] for item in root_results)
    relation_record_count = sum(item["relation_record_count"] for item in root_results)
    relation_pair_count = sum(item["relation_pair_count"] for item in root_results)
    root_identity_sha256 = _sha(_canonical_json([
        [root["key"], root["model"], record["id"]]
        for root_result in root_results
        for root in [{
            "key": root_result["root_entry"]["key"],
            "model": root_result["root_entry"]["root"]["model"],
        }]
        for record in root_result["root_entry"]["root"]["records"]
    ]).encode("utf-8"))
    return {
        "plan": safe_plan,
        "dataset": dataset,
        "payload": payload,
        "handoff_sha256": _sha(payload),
        "root_identity_sha256": root_identity_sha256,
        "relation_digests": relation_digests,
        "root_count": root_count,
        "root_page_count": sum(item["root_page_count"] for item in root_results),
        "total_page_count": usage["pages"],
        "root_page_counts": {item["root_entry"]["key"]: item["root_page_count"] for item in root_results},
        "relation_record_count": relation_record_count,
        "relation_pair_count": relation_pair_count,
        "payload_bytes": len(payload),
        "collection_started_at": collection_started_at,
        "collection_completed_at": fields.Datetime.to_string(fields.Datetime.now()),
        "source_view": "single_odoo_transaction",
        "read_consistency": "repeatable_read",
        "security_scope_sha256": security_scope_sha256,
        "root_receipts": safe_roots,
    }
