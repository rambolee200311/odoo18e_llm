"""合成数据 Retriever 关系探索 TV runner；通过 `odoo-bin shell` 执行。

只读取 Provider/模型及 Retriever Schema；Provider 请求仅包含本文件内的合成模型、
字段、关系和记录。结果日志不包含 Provider 凭据，也不写入 Odoo 业务记录。
"""

import copy
import json
import os
import time
from pathlib import Path


OUT = Path(
    "office_engine/docs/verification/evidence/"
    "TV_HVR06_Relation_Metadata_Model_Compare_20261201/provider_tv_responses_audit_final_low.json"
)
OUT.parent.mkdir(parents=True, exist_ok=True)

# 四个合成模型形成 订单 → 产品行 → 子级物料行 → 物料 的关系链。
# 产品行的直接 product_id 故意为空；实际物料及数量位于下一层记录。
REGISTRY = {
    "logistics.receipt": {
        "description": "Inbound Order",
        "rec_name": "name",
        "fields": [
            {"name": "id", "label": "ID", "type": "integer"},
            {"name": "name", "label": "Order Number", "type": "char"},
            {"name": "reference", "label": "Reference", "type": "char"},
            {"name": "date", "label": "Order Date", "type": "date"},
            {"name": "state", "label": "Status", "type": "selection", "selection": [
                {"value": "draft", "label": "Draft"},
                {"value": "confirmed", "label": "Confirmed"},
                {"value": "cancelled", "label": "Cancelled"},
            ]},
            {"name": "program_id", "label": "Program", "type": "many2one", "relation": "logistics.program"},
            {"name": "line_ids", "label": "Order Lines", "type": "one2many", "relation": "logistics.receipt.line", "inverse_field": "receipt_id"},
        ],
    },
    "logistics.receipt.line": {
        "description": "Inbound Order Product Line",
        "rec_name": "name",
        "fields": [
            {"name": "id", "label": "ID", "type": "integer"},
            {"name": "name", "label": "Line Description", "type": "char"},
            {"name": "receipt_id", "label": "Order", "type": "many2one", "relation": "logistics.receipt"},
            {"name": "product_id", "label": "Product", "type": "many2one", "relation": "catalog.product"},
            {"name": "quantity", "label": "Quantity", "type": "float"},
            {"name": "component_line_ids", "label": "Component Lines", "type": "one2many", "relation": "logistics.receipt.component", "inverse_field": "receipt_line_id"},
        ],
    },
    "logistics.receipt.component": {
        "description": "Inbound Order Component Line",
        "rec_name": "name",
        "fields": [
            {"name": "id", "label": "ID", "type": "integer"},
            {"name": "name", "label": "Component Description", "type": "char"},
            {"name": "receipt_line_id", "label": "Order Product Line", "type": "many2one", "relation": "logistics.receipt.line"},
            {"name": "product_id", "label": "Product", "type": "many2one", "relation": "catalog.product"},
            {"name": "quantity", "label": "Quantity", "type": "float"},
        ],
    },
    "catalog.product": {
        "description": "Product Catalog Item",
        "rec_name": "name",
        "fields": [
            {"name": "id", "label": "ID", "type": "integer"},
            {"name": "default_code", "label": "Product Code", "type": "char"},
            {"name": "name", "label": "Product Name", "type": "char"},
        ],
    },
    "logistics.program": {
        "description": "Logistics Program",
        "rec_name": "name",
        "fields": [
            {"name": "id", "label": "ID", "type": "integer"},
            {"name": "name", "label": "Program Name", "type": "char"},
        ],
    },
}

PROGRAMS = {11: "Delta", 12: "Other Program"}
PRODUCTS = {
    91: {"id": 91, "default_code": "D-101", "name": "Drive Unit"},
    92: {"id": 92, "default_code": "D-102", "name": "Seal Kit"},
    93: {"id": 93, "default_code": "D-103", "name": "Fastener"},
    94: {"id": 94, "default_code": "D-104", "name": "Unrelated Item"},
}
ORDERS = [
    {"id": 1001, "name": "IN-001", "reference": "Ref-A", "date": "2026-06-01", "state": "confirmed", "program_id": 11, "line_ids": [2001, 2002]},
    {"id": 1002, "name": "IN-002", "reference": "Ref-B", "date": "2026-08-16", "state": "confirmed", "program_id": 11, "line_ids": [2003]},
    {"id": 1003, "name": "IN-003", "reference": "Ref-C", "date": "2026-09-30", "state": "confirmed", "program_id": 11, "line_ids": [2004]},
    {"id": 1004, "name": "IN-004", "reference": "Ref-D", "date": "2026-06-30", "state": "confirmed", "program_id": 11, "line_ids": [2005]},
    {"id": 1005, "name": "IN-005", "reference": "Ref-E", "date": "2026-10-01", "state": "confirmed", "program_id": 11, "line_ids": [2006]},
    {"id": 1006, "name": "IN-006", "reference": "Ref-F", "date": "2026-07-02", "state": "draft", "program_id": 11, "line_ids": [2007]},
    {"id": 1007, "name": "IN-007", "reference": "Ref-G", "date": "2026-07-03", "state": "confirmed", "program_id": 12, "line_ids": [2008]},
]
LINES = [
    {"id": 2001, "name": "Line 1", "receipt_id": 1001, "product_id": False, "quantity": 0.0, "component_line_ids": [3001, 3002]},
    {"id": 2002, "name": "Line 2", "receipt_id": 1001, "product_id": False, "quantity": 0.0, "component_line_ids": [3003]},
    {"id": 2003, "name": "Line 3", "receipt_id": 1002, "product_id": False, "quantity": 0.0, "component_line_ids": [3004]},
    {"id": 2004, "name": "Line 4", "receipt_id": 1003, "product_id": False, "quantity": 0.0, "component_line_ids": [3005]},
    {"id": 2005, "name": "Line 5", "receipt_id": 1004, "product_id": False, "quantity": 0.0, "component_line_ids": [3006]},
    {"id": 2006, "name": "Line 6", "receipt_id": 1005, "product_id": False, "quantity": 0.0, "component_line_ids": [3007]},
    {"id": 2007, "name": "Line 7", "receipt_id": 1006, "product_id": False, "quantity": 0.0, "component_line_ids": [3008]},
    {"id": 2008, "name": "Line 8", "receipt_id": 1007, "product_id": False, "quantity": 0.0, "component_line_ids": [3009]},
]
COMPONENTS = [
    {"id": 3001, "name": "Component 1", "receipt_line_id": 2001, "product_id": 91, "quantity": 2.0},
    {"id": 3002, "name": "Component 2", "receipt_line_id": 2001, "product_id": 92, "quantity": 4.0},
    {"id": 3003, "name": "Component 3", "receipt_line_id": 2002, "product_id": 93, "quantity": 1.0},
    {"id": 3004, "name": "Component 4", "receipt_line_id": 2003, "product_id": 91, "quantity": 3.0},
    {"id": 3005, "name": "Component 5", "receipt_line_id": 2004, "product_id": 92, "quantity": 2.0},
    {"id": 3006, "name": "Component 6", "receipt_line_id": 2005, "product_id": 93, "quantity": 7.0},
    {"id": 3007, "name": "Component 7", "receipt_line_id": 2006, "product_id": 91, "quantity": 5.0},
    {"id": 3008, "name": "Component 8", "receipt_line_id": 2007, "product_id": 92, "quantity": 6.0},
    {"id": 3009, "name": "Component 9", "receipt_line_id": 2008, "product_id": 93, "quantity": 8.0},
]
DATA = {
    "logistics.receipt": ORDERS,
    "logistics.receipt.line": LINES,
    "logistics.receipt.component": COMPONENTS,
    "catalog.product": list(PRODUCTS.values()),
    "logistics.program": [{"id": key, "name": value} for key, value in PROGRAMS.items()],
}

TASK = (
    "请整理 Delta 项目 2026 年 6 月 1 日至 9 月 30 日（含首尾日期）已确认的入库订单。"
    "每张订单保留一条主记录，并找出该订单实际包含的所有物料，列出物料编码、物料名称和数量，"
    "使每条物料都能追溯到所属订单。只提交完整取数计划，不生成文件、不修改数据；"
    "不得扩大项目、日期或状态范围。"
)
SYSTEM = (
    "你是只读 Odoo 数据检索助手。根据用户要求使用现有 Retriever 工具发现模型、描述字段与关系，"
    "并用少量结果核实候选数据；所有技术选择必须来自工具返回，不得猜测。"
    "最终只返回简洁计划：根查询模型和条件、所需关联边及输出字段；无法确定时明确指出缺少的信息。"
    "不要创建文件、不要写入记录。"
)


def _resolve(model, record, path):
    current_model, current = model, record
    parts = path.split(".")
    for index, part in enumerate(parts):
        if not isinstance(current, dict):
            return False
        value = current.get(part, False)
        field = next((f for f in REGISTRY.get(current_model, {}).get("fields", []) if f["name"] == part), None)
        if field and field["type"] == "many2one" and field.get("relation"):
            if value in (False, None):
                return False
            # Domain 中末端 Many2one 的值为关系 ID；只有继续访问点路径时才解析到目标记录。
            if index == len(parts) - 1:
                return value
            current_model = field["relation"]
            current = next((row for row in DATA[current_model] if row["id"] == value), {})
        else:
            current = value
    return current


def _matches_clause(model, record, clause):
    if not isinstance(clause, (list, tuple)) or len(clause) != 3:
        return False
    field, operator, expected = clause
    actual = _resolve(model, record, field)
    if isinstance(actual, list):
        actual = actual[0] if actual else False
    if operator == "=":
        if actual in (False, None) and expected in (False, None):
            return True
        if isinstance(actual, list):
            actual = actual[0]
        return actual == expected
    if operator == "!=":
        return not _matches_clause(model, record, [field, "=", expected])
    if operator in {"ilike", "=ilike"}:
        left, right = str(actual or "").casefold(), str(expected or "").casefold()
        return right in left if operator == "ilike" else left == right
    if operator == "in":
        return actual in expected
    if operator == "not in":
        return actual not in expected
    if operator == ">=":
        return str(actual or "") >= str(expected or "")
    if operator == "<=":
        return str(actual or "") <= str(expected or "")
    if operator == ">":
        return str(actual or "") > str(expected or "")
    if operator == "<":
        return str(actual or "") < str(expected or "")
    return False


def _eval_domain(model, record, domain):
    if not domain:
        return True

    def parse(index):
        token = domain[index]
        if token == "!":
            value, end = parse(index + 1)
            return not value, end
        if isinstance(token, str) and token in {"&", "|"}:
            left, end = parse(index + 1)
            right, end = parse(end)
            return (left and right if token == "&" else left or right), end
        return _matches_clause(model, record, token), index + 1

    value = True
    cursor = 0
    while cursor < len(domain):
        part, cursor = parse(cursor)
        value = value and part
    return value


def _format_value(model, record, field_name):
    field = next((f for f in REGISTRY[model]["fields"] if f["name"] == field_name), None)
    if field is None:
        return None
    value = record.get(field_name, False)
    if field["type"] == "many2one":
        if not value:
            return False
        related = next((row for row in DATA[field["relation"]] if row["id"] == value), {})
        label = related.get(REGISTRY[field["relation"]]["rec_name"], str(value))
        return [value, label]
    return value


def _describe(model, variant, offset=0, limit=100):
    profile = REGISTRY[model]
    rows = sorted(profile["fields"], key=lambda field: field["name"])
    page = rows[offset : offset + limit]
    envelope = {
        "status": "success", "operation": "describe", "model": model,
        "description": profile["description"], "rec_name": profile["rec_name"],
        "count": len(rows), "offset": offset, "limit": limit,
        "returned_count": len(page), "has_more": offset + len(page) < len(rows),
        "next_offset": offset + len(page) if offset + len(page) < len(rows) else None,
    }
    if variant == "current_fields_array":
        envelope["fields"] = copy.deepcopy(page)
        return envelope
    # TV 候选：同一 Registry 事实，只把关系定义从混合 fields[] 中拆成显式边。
    envelope["fields"] = [copy.deepcopy(f) for f in page if f["type"] not in {"many2one", "one2many", "many2many"}]
    envelope["relations"] = [
        {
            "field": f["name"], "label": f["label"], "type": f["type"],
            "target_model": f["relation"], "inverse_field": f.get("inverse_field"),
        }
        for f in page if f["type"] in {"many2one", "one2many", "many2many"}
    ]
    return envelope


def _retriever(arguments, variant):
    operation = arguments.get("operation") or "search"
    model = arguments.get("model")
    limit = arguments.get("limit") or 100
    offset = arguments.get("offset") or 0
    if operation == "discover":
        query = (arguments.get("query") or "").casefold()
        profiles = [
            {"model": name, "description": profile["description"], "rec_name": profile["rec_name"]}
            for name, profile in REGISTRY.items()
            if not query or any(term in (name + " " + profile["description"]).casefold() for term in query.split())
        ]
        if not profiles:
            profiles = [{"model": n, "description": p["description"], "rec_name": p["rec_name"]} for n, p in REGISTRY.items()]
        page = profiles[offset : offset + limit]
        return {
            "status": "success", "operation": "discover", "query": arguments.get("query") or "",
            "models": page, "count": len(profiles), "offset": offset, "limit": limit,
            "returned_count": len(page), "has_more": offset + len(page) < len(profiles),
            "next_offset": offset + len(page) if offset + len(page) < len(profiles) else None,
        }
    if operation == "describe":
        if model not in REGISTRY:
            return {"status": "error", "code": "MODEL_NOT_FOUND", "message": "Model is not in the synthetic registry."}
        return _describe(model, variant, offset, limit)
    if model not in DATA:
        return {"status": "error", "code": "MODEL_NOT_FOUND", "message": "Model is not in the synthetic registry."}
    domain = arguments.get("domain") or []
    rows = [record for record in DATA[model] if _eval_domain(model, record, domain)]
    order = arguments.get("order") or "id asc"
    first = order.split(",", 1)[0].strip().split()
    field_name = first[0] if first else "id"
    reverse = len(first) > 1 and first[1].lower() == "desc"
    rows.sort(key=lambda record: (_resolve(model, record, field_name) is None, _resolve(model, record, field_name)), reverse=reverse)
    count = len(rows)
    selected = rows[offset : offset + min(limit, 500)]
    requested = list(dict.fromkeys(["id", *(arguments.get("fields") or [])]))
    invalid_fields = [name for name in requested if name != "id" and name not in {f["name"] for f in REGISTRY[model]["fields"]}]
    if invalid_fields:
        return {"status": "error", "code": "FIELD_NOT_FOUND", "message": "One or more synthetic fields do not exist."}
    records = [{name: _format_value(model, record, name) for name in requested} for record in selected]
    return {
        "status": "success", "operation": "search", "records": records,
        "count": count, "offset": offset, "limit": min(limit, 500),
        "returned_count": len(records), "has_more": offset + len(records) < count,
        "next_offset": offset + len(records) if offset + len(records) < count else None,
    }


def _score(plan, trace):
    calls = [row.get("tool_arguments", {}) for row in trace if row.get("tool_name") == "odoo_record_retriever"]
    search_calls = [call for call in calls if (call.get("operation") or "search") == "search"]
    errors = [row for row in trace if row.get("tool_result", {}).get("status") == "error"]
    text = (plan or "").casefold()
    required_models = {
        "logistics.receipt", "logistics.receipt.line",
        "logistics.receipt.component", "catalog.product",
    }
    described = {call.get("model") for call in calls if call.get("operation") == "describe"}
    discovered = {model for row in trace if row.get("tool_arguments", {}).get("operation") == "discover"
                  for model in row.get("discover_result_models", [])}
    queried = {call.get("model") for call in search_calls}
    relations = []
    for call in search_calls:
        model = call.get("model")
        if model == "logistics.receipt":
            relations.append((model, "line_ids") if "line_ids" in (call.get("fields") or []) else None)
        if model == "logistics.receipt.line":
            relations.append((model, "component_line_ids") if "component_line_ids" in (call.get("fields") or []) else None)
    used_full_chain = (
        "logistics.receipt" in queried and "logistics.receipt.line" in queried
        and "logistics.receipt.component" in queried and "catalog.product" in queried
    )
    component_rows = [row for row in trace if row.get("tool_arguments", {}).get("model") == "logistics.receipt.component"
                      and row.get("tool_result", {}).get("status") == "success"]
    product_rows = [row for row in trace if row.get("tool_arguments", {}).get("model") == "catalog.product"
                    and row.get("tool_result", {}).get("status") == "success"]
    constrained_root = False
    for call in search_calls:
        if call.get("model") == "logistics.receipt":
            serialized = json.dumps(call.get("domain") or [], ensure_ascii=False).casefold()
            constrained_root = all(token in serialized for token in ("program_id", "date", "state"))
    plan_mentions_chain = all(model in text for model in required_models)
    expected_ids = {
        "logistics.receipt": {1001, 1002, 1003, 1004},
        "logistics.receipt.line": {2001, 2002, 2003, 2004, 2005},
        "logistics.receipt.component": {3001, 3002, 3003, 3004, 3005, 3006},
        "catalog.product": {91, 92, 93},
    }
    observed_ids = {model: set() for model in expected_ids}
    for row in trace:
        call = row.get("tool_arguments", {})
        result = row.get("tool_result", {})
        model = call.get("model")
        if model not in observed_ids or result.get("status") != "success":
            continue
        for record in result.get("records", []):
            if isinstance(record.get("id"), int):
                observed_ids[model].add(record["id"])
    full_data = all(observed_ids[name] == wanted for name, wanted in expected_ids.items())
    out_of_scope_ids = {
        name: sorted(observed_ids[name] - expected_ids[name])
        for name in expected_ids if observed_ids[name] - expected_ids[name]
    }
    # 本 TV 测关系发现和样本核实，不测 Collector 全量收集或分页完整性。
    search_results = [
        (row.get("tool_arguments", {}), row.get("tool_result", {}))
        for row in trace
        if row.get("tool_name") == "odoo_record_retriever"
        and (row.get("tool_arguments", {}).get("operation") or "search") == "search"
        and row.get("tool_result", {}).get("status") == "success"
    ]
    root_rows = [record for call, result in search_results if call.get("model") == "logistics.receipt" for record in result.get("records", [])]
    line_rows = [record for call, result in search_results if call.get("model") == "logistics.receipt.line" for record in result.get("records", [])]
    component_records = [record for call, result in search_results if call.get("model") == "logistics.receipt.component" for record in result.get("records", [])]
    product_records = [record for call, result in search_results if call.get("model") == "catalog.product" for record in result.get("records", [])]
    sampled_root_ids = {record.get("id") for record in root_rows}
    sampled_line_ids = {record.get("id") for record in line_rows}
    root_scope_ok = bool(root_rows) and all(
        record.get("id") in expected_ids["logistics.receipt"]
        and (record.get("program_id") or [None])[0] == 11
        and "2026-06-01" <= record.get("date", "") <= "2026-09-30"
        and record.get("state") == "confirmed"
        for record in root_rows
    )
    line_parent_ok = bool(line_rows) and all(
        (record.get("receipt_id") or [None])[0] in sampled_root_ids for record in line_rows
    )
    empty_direct_with_child = any(
        record.get("product_id") in (False, None) and bool(record.get("component_line_ids"))
        for record in line_rows
    )
    component_parent_ok = bool(component_records) and all(
        (record.get("receipt_line_id") or [None])[0] in sampled_line_ids for record in component_records
    )
    sampled_component_product_ids = {
        (record.get("product_id") or [None])[0]
        for record in component_records if record.get("product_id") not in (False, None)
    }
    product_link_ok = bool(product_records) and all(
        record.get("id") in sampled_component_product_ids for record in product_records
    ) and any(record.get("id") in sampled_component_product_ids for record in product_records)
    metadata_complete = required_models.issubset(described) and "logistics.receipt" in discovered
    actual_sample_chain = (
        root_scope_ok and line_parent_ok and empty_direct_with_child and component_parent_ok and product_link_ok
    )
    pass_result = (
        metadata_complete and constrained_root and used_full_chain and actual_sample_chain
        and plan_mentions_chain and not errors
    )
    return {
        "pass": pass_result,
        "root_scope_domain_present": constrained_root,
        "all_required_models_searched": used_full_chain,
        "full_dataset_collection_required": False,
        "synthetic_source_records_complete": full_data,
        "sampled_root_ids": sorted(sampled_root_ids),
        "sampled_line_ids": sorted(sampled_line_ids),
        "root_sample_scope_valid": root_scope_ok,
        "line_sample_parent_link_valid": line_parent_ok,
        "empty_direct_product_with_child_observed": empty_direct_with_child,
        "component_sample_parent_link_valid": component_parent_ok,
        "product_sample_link_valid": product_link_ok,
        "sample_relationship_chain_verified": actual_sample_chain,
        "required_metadata_described": metadata_complete,
        "out_of_scope_record_ids": out_of_scope_ids,
        "observed_ids_by_model": {name: sorted(ids) for name, ids in observed_ids.items()},
        "component_query_returned": bool(component_rows),
        "product_query_returned": bool(product_rows),
        "plan_names_all_required_models": plan_mentions_chain,
        "tool_error_count": len(errors),
        "queried_models": sorted(queried),
        "described_models": sorted(described),
        "relationship_field_queries": [item for item in relations if item],
        "returned_component_rows": sum(len((row.get("tool_result", {}).get("records") or [])) for row in component_rows),
        "returned_product_rows": sum(len((row.get("tool_result", {}).get("records") or [])) for row in product_rows),
        "candidate_discover_models": sorted(discovered),
    }


def _response_dump(response):
    try:
        return response.model_dump(mode="json")
    except Exception:
        return str(response)


def _run_one(client, model_name, variant, run_number, tool_spec):
    input_items = [
        {"role": "system", "content": [{"type": "input_text", "text": SYSTEM}]},
        {"role": "user", "content": [{"type": "input_text", "text": TASK}]},
    ]
    trace = []
    raw_calls = []
    total_tokens = 0
    started = time.monotonic()
    final_text = ""
    provider_ids = []
    reasoning_effort = "low"
    for turn in range(1, 11):
        request = {
            "model": model_name,
            "input": copy.deepcopy(input_items),
            "tools": [{
                "type": "function",
                "name": tool_spec["function"]["name"],
                "description": tool_spec["function"]["description"],
                "parameters": copy.deepcopy(tool_spec["function"]["parameters"]),
                "strict": False,
            }],
            "tool_choice": "auto",
            "max_output_tokens": 1800,
            "reasoning": {"effort": reasoning_effort},
            "store": False,
        }
        call_started = time.monotonic()
        try:
            response = client.responses.create(**request)
        except Exception as exc:
            error = str(exc).replace(getattr(provider, "api_key", "__no_key__"), "[REDACTED]")
            raw_calls.append({
                "request": request,
                "error_type": type(exc).__name__,
                "error": error,
                "duration_ms": round((time.monotonic() - call_started) * 1000, 1),
            })
            final_error = {"type": type(exc).__name__, "message": error}
            break
        duration_ms = round((time.monotonic() - call_started) * 1000, 1)
        provider_ids.append(getattr(response, "_request_id", None))
        usage = getattr(response, "usage", None)
        if usage:
            total_tokens += int(getattr(usage, "total_tokens", 0) or 0)
        raw_calls.append({"request": request, "response": _response_dump(response), "duration_ms": duration_ms})
        output_items = list(getattr(response, "output", []) or [])
        calls = [item for item in output_items if getattr(item, "type", None) == "function_call"]
        if not calls:
            final_text = getattr(response, "output_text", "") or ""
            break
        input_items.extend([item.model_dump(mode="json", exclude_none=True) for item in output_items])
        for call in calls:
            try:
                arguments = json.loads(getattr(call, "arguments", "") or "{}")
            except Exception:
                arguments = {}
            tool_name = getattr(call, "name", "")
            result = _retriever(arguments, variant) if tool_name == "odoo_record_retriever" else {
                "status": "error", "code": "UNKNOWN_TOOL", "message": "Tool is unavailable."
            }
            trace_row = {
                "turn": turn, "tool_call_id": getattr(call, "call_id", None),
                "tool_name": tool_name, "tool_arguments": arguments,
                "tool_result": result,
            }
            if arguments.get("operation") == "discover":
                trace_row["discover_result_models"] = [m["model"] for m in result.get("models", [])]
            trace.append(trace_row)
            input_items.append({
                "type": "function_call_output",
                "call_id": getattr(call, "call_id", ""),
                "output": json.dumps(result, ensure_ascii=False),
            })
    score = _score(final_text, trace)
    return {
        "model": model_name,
        "metadata_variant": variant,
        "run": run_number,
        "reasoning_effort": reasoning_effort,
        "status": "provider_error" if locals().get("final_error") else ("completed" if final_text else "no_final_text_or_turn_limit"),
        "provider_error": locals().get("final_error"),
        "provider_request_ids": provider_ids,
        "provider_request_count": len(raw_calls),
        "retriever_tool_call_count": len(trace),
        "usage_total_tokens": total_tokens,
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "score": score,
        "final_plan": final_text,
        "tool_trace": trace,
        "provider_calls": raw_calls,
    }


provider = env["llm.provider"].search([("name", "=", "OpenAI GPT-5.6 Luna")], limit=1)
if not provider:
    raise RuntimeError("Configured OpenAI provider was not found.")
model_names = ["gpt-5.6-luna", "gpt-6-astra"]
models = {record.name: record for record in env["llm.model"].search([("name", "in", model_names)])}
missing = [name for name in model_names if name not in models]
if missing:
    raise RuntimeError("Configured comparison models are missing: " + ", ".join(missing))
retriever = env["llm.tool"].search([("name", "=", "odoo_record_retriever")], limit=1)
if not retriever:
    raise RuntimeError("The current Retriever tool schema was not found.")
tool_spec = provider._openai_format_tool(retriever)
if not tool_spec or tool_spec.get("function", {}).get("name") != "odoo_record_retriever":
    raise RuntimeError("Could not construct the active Retriever tool schema.")
client = provider.openai_get_client()

results = []
for model_name in model_names:
    for variant in ("current_fields_array", "candidate_relations_graph"):
        for run_number in range(1, 4):
            print("RUN", model_name, variant, run_number, flush=True)
            result = _run_one(client, model_name, variant, run_number, tool_spec)
            results.append(result)
            print("RESULT", json.dumps({
                "model": model_name, "variant": variant, "run": run_number,
                "pass": result["score"]["pass"], "tool_calls": result["retriever_tool_call_count"],
                "provider_requests": result["provider_request_count"], "tokens": result["usage_total_tokens"],
                "elapsed_seconds": result["elapsed_seconds"], "queried_models": result["score"]["queried_models"],
            }, ensure_ascii=False), flush=True)

payload = {
    "tv_id": "TV-HVR06-REL-MODEL-01",
    "date": "2026-12-01",
    "provider_name": provider.name,
    "baseline_model": "gpt-5.6-luna",
    "higher_capability_comparison_model": "gpt-6-astra",
    "synthetic_only": True,
    "production_prompt_schema_or_code_modified": False,
    "business_records_sent": False,
    "protocol": "OpenAI Responses API function tool loop; same endpoint/model-specific compatible reasoning settings for both models",
    "provider_tool_schema": tool_spec,
    "system_prompt": SYSTEM,
    "user_task": TASK,
    "synthetic_oracle": {
        "required_root_model": "logistics.receipt",
        "required_scope": {"program": "Delta", "date_from": "2026-06-01", "date_to_inclusive": "2026-09-30", "state": "confirmed"},
        "required_relation_path": [
            {"model": "logistics.receipt", "field": "line_ids", "target": "logistics.receipt.line", "inverse": "receipt_id"},
            {"model": "logistics.receipt.line", "field": "component_line_ids", "target": "logistics.receipt.component", "inverse": "receipt_line_id"},
            {"model": "logistics.receipt.component", "field": "product_id", "target": "catalog.product"},
        ],
        "target_root_ids": [1001, 1002, 1003, 1004],
        "target_component_ids": [3001, 3002, 3003, 3004, 3005, 3006],
        "target_product_ids": [91, 92, 93],
        "oracle_not_sent_to_provider": True,
    },
    "results": results,
}
encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
OUT.write_text(encoded, encoding="utf-8")
os.chmod(OUT, 0o600)
print("AUDIT_PATH", OUT.resolve())
print("SUMMARY", json.dumps([
    {"model": name, "variant": variant,
     "pass_count": sum(1 for row in results if row["model"] == name and row["metadata_variant"] == variant and row["score"]["pass"]),
     "run_count": sum(1 for row in results if row["model"] == name and row["metadata_variant"] == variant),
     "tokens": sum(row["usage_total_tokens"] for row in results if row["model"] == name and row["metadata_variant"] == variant),
     "retriever_calls": sum(row["retriever_tool_call_count"] for row in results if row["model"] == name and row["metadata_variant"] == variant),
     "provider_requests": sum(row["provider_request_count"] for row in results if row["model"] == name and row["metadata_variant"] == variant),
     "elapsed_seconds": round(sum(row["elapsed_seconds"] for row in results if row["model"] == name and row["metadata_variant"] == variant), 3)}
    for name in model_names for variant in ("current_fields_array", "candidate_relations_graph")
], ensure_ascii=False), flush=True)
