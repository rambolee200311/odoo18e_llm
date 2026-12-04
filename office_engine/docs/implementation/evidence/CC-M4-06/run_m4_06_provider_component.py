"""在指定开发库执行 CC-M4-06 的合成数据真实 Provider 与 Hosted CI 组件验收。"""

import hashlib
import json
import os
import re
import time
import uuid
from datetime import datetime, timezone
from io import BytesIO
from unittest.mock import patch

from openpyxl import load_workbook


EVIDENCE_DIR = os.environ["CC_M4_06_EVIDENCE_DIR"]
RUN_ID = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
CHAT_AUDIT_PATH = os.environ["OFFICE_M4_TV_PROVIDER_AUDIT_PATH"]


def _write_private(path, content):
    """以仅当前用户可读的权限保存测试证据。"""
    if isinstance(content, str):
        content = content.encode("utf-8")
    descriptor = os.open(path, os.O_CREAT | os.O_TRUNC | os.O_WRONLY, 0o600)
    try:
        os.fchmod(descriptor, 0o600)
        os.write(descriptor, content)
    finally:
        os.close(descriptor)


def _safe(value, key=""):
    """脱敏审计事件，凭据不落盘，二进制仅记录大小和 SHA。"""
    if re.search(r"(?i)(api.?key|authorization|secret|password|access.?token)", key):
        return "[REDACTED]"
    if hasattr(value, "model_dump"):
        try:
            return _safe(value.model_dump(mode="json"), key)
        except Exception:
            return str(value)[:500]
    if isinstance(value, dict):
        return {str(item_key): _safe(item, str(item_key)) for item_key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_safe(item) for item in value]
    if isinstance(value, bytes):
        return {"bytes": len(value), "sha256": hashlib.sha256(value).hexdigest()}
    if isinstance(value, str) and value.startswith("data:") and ";base64," in value:
        import base64

        body = value.split(";base64,", 1)[1]
        try:
            raw = base64.b64decode(body, validate=True)
        except Exception:
            raw = body.encode("utf-8")
        return {"inline_file": True, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    return value


class _ProviderResourceAuditProxy:
    """在 Responses 与 Files SDK 资源边界记录调用和测试证据。"""

    def __init__(self, target, events, run_index, resource):
        self._target = target
        self._events = events
        self._run_index = run_index
        self._resource = resource

    def __getattr__(self, name):
        target = getattr(self._target, name)
        if name == "with_options":
            def with_options(*args, **kwargs):
                return _ProviderResourceAuditProxy(target(*args, **kwargs), self._events, self._run_index, self._resource)

            return with_options
        if name == "create" and self._resource == "responses":
            def create(*args, **kwargs):
                self._events.append({
                    "event": "responses.create.submitted",
                    "run_index": self._run_index,
                    "payload": _safe(kwargs),
                })
                response = target(*args, **kwargs)
                try:
                    response_data = response.model_dump(mode="json")
                except Exception:
                    response_data = _safe(response)
                self._events.append({
                    "event": "responses.create.returned",
                    "run_index": self._run_index,
                    "response": _safe(response_data),
                })
                return response

            return create
        if name == "create" and self._resource == "files":
            def create_file(*args, **kwargs):
                file_value = kwargs.get("file")
                if isinstance(file_value, tuple) and len(file_value) >= 2:
                    filename, stream = file_value[0], file_value[1]
                    if hasattr(stream, "getvalue"):
                        file_bytes = stream.getvalue()
                    elif hasattr(stream, "read"):
                        position = stream.tell() if hasattr(stream, "tell") else None
                        file_bytes = stream.read()
                        if position is not None:
                            stream.seek(position)
                    else:
                        file_bytes = b""
                    file_record = {
                        "event": "files.create.submitted",
                        "run_index": self._run_index,
                        "filename": filename,
                        "content_type": file_value[2] if len(file_value) > 2 else None,
                        "bytes": len(file_bytes),
                        "sha256": hashlib.sha256(file_bytes).hexdigest(),
                    }
                    self._events.append(file_record)
                    if filename == "dataset.json":
                        path = os.path.join(EVIDENCE_DIR, f"RUN-{self._run_index:02d}_dataset.json")
                        _write_private(path, file_bytes)
                        file_record["evidence_file"] = os.path.basename(path)
                response = target(*args, **kwargs)
                self._events.append({
                    "event": "files.create.returned",
                    "run_index": self._run_index,
                    "response": _safe(response),
                })
                return response

            return create_file
        if callable(target):
            return target
        return target


class _ClientAuditProxy:
    """透传 Provider 客户端并包装 Responses / Files 两个实际执行入口。"""

    def __init__(self, target, events, run_index, path="client"):
        self._target = target
        self._events = events
        self._run_index = run_index
        self._path = path

    def __getattr__(self, name):
        target = getattr(self._target, name)
        path = f"{self._path}.{name}"
        if name == "with_options":
            def with_options(*args, **kwargs):
                return _ClientAuditProxy(target(*args, **kwargs), self._events, self._run_index, self._path)

            return with_options
        if name in {"responses", "files"}:
            return _ProviderResourceAuditProxy(target, self._events, self._run_index, name)
        if callable(target):
            return target
        return _ClientAuditProxy(target, self._events, self._run_index, path)


def _finish(generator):
    """穷尽 Odoo 事件生成器，并返回生成器的最终 ORM 消息。"""
    while True:
        try:
            next(generator)
        except StopIteration as stop:
            return stop.value


def _message_data(message):
    """读取当前合成 Thread 上工具消息的结构化回执。"""
    return message.get_tool_data() if message else {}


def _ids_in_fixture(user_env, model_name, domain, fixture_ids):
    """仅当只读查询结果完全位于本次合成夹具中时允许其执行。"""
    if model_name not in fixture_ids:
        return False
    try:
        found_ids = set(user_env[model_name].search(domain or []).ids)
    except Exception:
        return False
    return found_ids.issubset(fixture_ids[model_name])


def _collections_stay_in_fixture(user_env, model_name, domain, collections, fixture_ids):
    """执行前确认每条声明关系边只会读取当前合成夹具内的记录。"""
    if model_name not in fixture_ids:
        return False
    try:
        root_records = user_env[model_name].search(domain or [])
        if not set(root_records.ids).issubset(fixture_ids[model_name]):
            return False
        records_by_key = {"root": root_records}
        for edge in collections or []:
            parent_records = records_by_key.get(edge.get("parent_key") or "root")
            relation_model = edge.get("relation_model")
            relation_field = edge.get("relation_field")
            edge_key = edge.get("key")
            if (
                parent_records is None
                or relation_model not in fixture_ids
                or not relation_field
                or not edge_key
            ):
                return False
            related_ids = set()
            for parent in parent_records:
                related_ids.update(parent[relation_field].ids)
            if not related_ids.issubset(fixture_ids[relation_model]):
                return False
            records_by_key[edge_key] = user_env[relation_model].browse(sorted(related_ids))
        return True
    except Exception:
        return False


def _queries(arguments):
    """从 Office 请求中提取独立根查询，不改变原请求。"""
    result = []
    if isinstance(arguments.get("source_query"), dict):
        result.append(arguments["source_query"])
    for source in arguments.get("sources") or []:
        if isinstance(source, dict) and isinstance(source.get("source_query"), dict):
            result.append(source["source_query"])
    return result


def _call_is_safe(user_env, name, arguments, fixture_ids):
    """限制 Provider 只能读取本次合成记录，并只允许进入现有 Office 导出入口。"""
    if name == "odoo_record_retriever":
        operation = arguments.get("operation", "search")
        if operation in {"discover", "describe"}:
            return True
        if operation != "search":
            return False
        return _ids_in_fixture(
            user_env,
            arguments.get("model"),
            arguments.get("domain"),
            fixture_ids,
        )
    if name == "office" and arguments.get("action") == "status":
        # 新建的合成 Thread 没有现存候选；允许读取其空状态，不会触及业务记录。
        return not arguments.get("candidate_version_id")
    if name != "office" or arguments.get("action") != "export_records":
        return False
    sources = arguments.get("sources") or []
    if sources:
        return all(
            _collections_stay_in_fixture(
                user_env,
                (source.get("source_query") or {}).get("model"),
                (source.get("source_query") or {}).get("domain"),
                source.get("collections"),
                fixture_ids,
            )
            for source in sources
        )
    query = arguments.get("source_query")
    if not isinstance(query, dict):
        return False
    return _collections_stay_in_fixture(
        user_env,
        query.get("model"),
        query.get("domain"),
        arguments.get("collections"),
        fixture_ids,
    )


def _header_map(rows):
    """在工作表开头寻找任务要求的字段标题行。"""
    aliases = {
        "customer": {"客户", "客户名称", "customer", "customername"},
        "product_code": {"产品编码", "产品代码", "productcode", "sku", "internalreference"},
        "product_name": {"产品", "产品名称", "productname", "itemname"},
        "quantity": {"订购数量", "订购数量合计", "汇总订购数量", "数量合计", "总订购数量", "数量", "orderedquantity", "totalquantity", "quantity"},
    }
    for row_index, row in enumerate(rows[:8]):
        normalized = [re.sub(r"[\s_\-：:（）()]+", "", str(value or "")).casefold() for value in row]
        result = {}
        for key, names in aliases.items():
            result[key] = next((index for index, value in enumerate(normalized) if value in names), None)
        if all(index is not None for index in result.values()):
            return row_index, result
    return None, None


def _city_header_map(rows, include_tags=False):
    """在工作表开头寻找地点名称、城市及可选分类标签标题。"""
    aliases = {
        "office": {"地点", "地点名称", "办公地点", "办公地点名称", "办公室", "分支机构", "地址名称", "location", "office", "officename"},
        "city": {"城市", "所在城市", "city"},
    }
    if include_tags:
        aliases["tags"] = {"分类标签", "分类", "标签", "类别", "tags", "categories"}
    for row_index, row in enumerate(rows[:8]):
        normalized = [re.sub(r"[\s_\-：:（）()]+", "", str(value or "")).casefold() for value in row]
        result = {}
        for key, names in aliases.items():
            result[key] = next((index for index, value in enumerate(normalized) if value in names), None)
        if all(index is not None for index in result.values()):
            return row_index, result
    return None, None


def _normalize_quantity(value):
    """把 Excel 数量转换为 Oracle 可比较的数值。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return value
    return int(value) if float(value).is_integer() else float(value)


def _workbook_oracle(xlsx_bytes, expected_groups, expected_offices):
    """只读检查 Hosted CI 返回工作簿的分组业务结果及地点结果。"""
    workbook = load_workbook(BytesIO(xlsx_bytes), read_only=True, data_only=True)
    actual = {"sheetnames": workbook.sheetnames, "groups": [], "offices": []}
    errors = []
    if "客户产品汇总" not in workbook.sheetnames:
        errors.append("missing customer/product summary worksheet")
    if "办公地点" not in workbook.sheetnames:
        errors.append("missing office locations worksheet")
    if len(workbook.sheetnames) != 2:
        errors.append("workbook does not contain exactly the two requested worksheets")
    if "客户产品汇总" in workbook.sheetnames:
        rows = list(workbook["客户产品汇总"].iter_rows(values_only=True))
        header_row, columns = _header_map(rows)
        if columns is None:
            errors.append("summary headers not identifiable")
        else:
            for row in rows[header_row + 1:]:
                if not row or not any(value is not None for value in row):
                    continue
                actual["groups"].append((
                    str(row[columns["customer"]] or "").strip(),
                    str(row[columns["product_code"]] or "").strip(),
                    str(row[columns["product_name"]] or "").strip(),
                    _normalize_quantity(row[columns["quantity"]]),
                ))
    if "办公地点" in workbook.sheetnames:
        rows = list(workbook["办公地点"].iter_rows(values_only=True))
        include_tags = bool(expected_offices and len(expected_offices[0]) >= 3)
        header_row, columns = _city_header_map(rows, include_tags=include_tags)
        if columns is None:
            errors.append("office/city headers not identifiable")
        else:
            for row in rows[header_row + 1:]:
                if not row or not any(value is not None for value in row):
                    continue
                values = (
                    str(row[columns["office"]] or "").strip(),
                    str(row[columns["city"]] or "").strip(),
                )
                if include_tags:
                    values += (str(row[columns["tags"]] or "").strip(),)
                actual["offices"].append(values)
    workbook.close()
    expected_groups = sorted(expected_groups)
    expected_offices = sorted(expected_offices)
    actual["groups"] = sorted(actual["groups"])
    actual["offices"] = sorted(actual["offices"])
    return {
        "actual": actual,
        "expected": {"groups": expected_groups, "offices": expected_offices},
        "pass": not errors and actual["groups"] == expected_groups and actual["offices"] == expected_offices,
        "errors": errors,
    }


def _collect_primitives(value, result=None):
    """递归提取嵌套数据集中的标量，仅供测试 Oracle 检查是否交付所需源值。"""
    result = result if result is not None else []
    if isinstance(value, dict):
        for item in value.values():
            _collect_primitives(item, result)
    elif isinstance(value, list):
        for item in value:
            _collect_primitives(item, result)
    elif value is None or isinstance(value, (str, int, float, bool)):
        result.append(value)
    return result


def _task(marker, refs, company_name):
    """为盲测生成仅含业务语言和值的用户任务，不含模型、字段或路径答案。"""
    refs_text = "、".join(refs)
    return (
        f"请为样例数据生成一个 Excel 工作簿，包含两个工作表，名称分别为‘客户产品汇总’和‘办公地点’。"
        f"第一个工作表只统计客户参考号为 {refs_text} 的销售订单，按客户、产品编码和产品名称分组，"
        "计算每种组合的订购数量合计，每个客户与产品组合只保留一行，并按客户名称、产品编码升序排列。"
        f"第二个工作表单独列出客户账户‘{company_name}’直接登记的办公联系地址名称、所在城市和分类标签，每个地点一行；"
        "这里的办公联系地址是该账户直接登记的普通联系地址，不包含客户账户自身地址、发票地址或交货地址，"
        "也不包含这些办公联系地址下级的地址。若一个办公联系地址关联多个分类标签，在同一单元格按标签名称升序用‘、’拼接。"
        "只使用这些样例记录，不添加其他订单或地点。请根据实际 Odoo 资料确认所需信息，再完成两个结果。"
    )


def _run_one(user_env, model, fixture, run_index):
    """在独立真实 Provider Thread 完成数据探索、完整收集、Hosted CI 与 Oracle 核对。"""
    marker = fixture["marker"]
    refs = fixture["refs"]
    companies = fixture["company_names"]
    task = _task(marker, refs, companies[0])
    thread = user_env["llm.thread"].create({
        "name": f"CC-M4-06 synthetic component run {run_index} {uuid.uuid4().hex[:8]}",
        "provider_id": model.provider_id.id,
        "model_id": model.id,
    })
    user_message = thread.message_post(
        body=task,
        llm_role="user",
        author_id=user_env.user.partner_id.id,
    )
    thread._office_bind_tools()
    selected = {tool.name for tool in thread.tool_ids}
    expected_tools = {"odoo_record_retriever", "office"}
    if not expected_tools.issubset(selected):
        return {
            "run_index": run_index,
            "thread_id": thread.id,
            "status": "blocked",
            "reason": "required tools were not bound",
            "selected_tools": sorted(selected),
        }

    parameter = user_env["ir.config_parameter"].sudo()
    previous_ids = parameter.get_param("office_engine.m4_tv.audit_thread_ids") or ""
    allowed_ids = [item.strip() for item in previous_ids.split(",") if item.strip().isdigit()]
    if str(thread.id) not in allowed_ids:
        allowed_ids.append(str(thread.id))
    parameter.set_param("office_engine.m4_tv.audit_thread_ids", ",".join(allowed_ids))

    import odoo.addons.office_engine_m3.services.export_orchestrator as orchestrator

    dependencies = orchestrator._provider_dependencies(user_env, thread)
    if not dependencies:
        return {
            "run_index": run_index,
            "thread_id": thread.id,
            "status": "blocked",
            "reason": "M3 Provider dispatch is unavailable",
        }
    adapter, provider_client, provider_model, limits = dependencies
    ci_events = []
    wrapped = adapter, _ClientAuditProxy(provider_client, ci_events, run_index), provider_model, limits
    start = time.monotonic()
    trace = []
    candidate_bytes = None
    office_arguments = None
    office_result = None
    blocked_call = None
    with patch.object(orchestrator, "_provider_dependencies", return_value=wrapped):
        for step in range(14):
            assistant = _finish(thread._generate_assistant_response())
            if not assistant:
                trace.append({"step": step + 1, "status": "no_assistant_message"})
                break
            calls = assistant.get_tool_calls() or []
            trace.append({
                "step": step + 1,
                "assistant_message_id": assistant.id,
                "assistant_text": assistant.body or "",
                "tool_calls": _safe(calls),
            })
            if not calls:
                break
            for call in calls:
                function = call.get("function") or {}
                name = function.get("name")
                try:
                    arguments = json.loads(function.get("arguments") or "{}")
                except (TypeError, ValueError):
                    blocked_call = {"tool": name, "reason": "invalid tool arguments JSON"}
                    break
                if not _call_is_safe(user_env, name, arguments, fixture["ids_by_model"]):
                    blocked_call = {
                        "tool": name,
                        "arguments": _safe(arguments),
                        "reason": "test oracle blocked access outside this run's synthetic records",
                    }
                    break
                result_message = _finish(thread._execute_tool_call(call, assistant))
                data = _message_data(result_message) or {}
                trace.append({
                    "tool": name,
                    "tool_message_id": result_message.id if result_message else None,
                    "arguments": _safe(arguments),
                    "result": _safe(data),
                })
                if name == "office":
                    office_arguments = arguments
                    office_result = data.get("result") or {}
                    candidate_id = office_result.get("candidate_version_id") or office_result.get("version_id")
                    version = user_env["office.workbook.version"].browse(candidate_id).exists() if candidate_id else user_env["office.workbook.version"]
                    if version and version.output_attachment_id:
                        candidate_bytes = version.output_attachment_id.raw
                        path = os.path.join(EVIDENCE_DIR, f"RUN-{run_index:02d}_candidate.xlsx")
                        _write_private(path, candidate_bytes)
                        office_result["evidence_file"] = os.path.basename(path)
                        office_result["candidate_sha256_independent"] = hashlib.sha256(candidate_bytes).hexdigest()
                if office_result and candidate_bytes:
                    break
            if blocked_call or candidate_bytes:
                break
        elapsed_ms = round((time.monotonic() - start) * 1000, 2)

    ci_path = os.path.join(EVIDENCE_DIR, f"RUN-{run_index:02d}_hosted_ci_sdk_audit.jsonl")
    _write_private(ci_path, "\n".join(json.dumps(item, ensure_ascii=False, default=str) for item in ci_events) + ("\n" if ci_events else ""))
    retriever_calls = [item for item in trace if item.get("tool") == "odoo_record_retriever"]
    office_calls = [item for item in trace if item.get("tool") == "office"]
    dataset_path = os.path.join(EVIDENCE_DIR, f"RUN-{run_index:02d}_dataset.json")
    dataset_result = {"present": os.path.isfile(dataset_path)}
    if dataset_result["present"]:
        dataset_bytes = open(dataset_path, "rb").read()
        dataset_result.update({"bytes": len(dataset_bytes), "sha256": hashlib.sha256(dataset_bytes).hexdigest()})
        try:
            dataset = json.loads(dataset_bytes)
            dataset_result["schema_version"] = dataset.get("schema_version")
            dataset_result["roots"] = [
                {
                    "key": root.get("key"),
                    "model": (root.get("root") or {}).get("model"),
                    "record_count": (root.get("root") or {}).get("record_count"),
                    "relations": root.get("relations", []),
                }
                for root in dataset.get("roots", [])
            ]
            primitives = _collect_primitives(dataset)
            primitive_strings = [item for item in primitives if isinstance(item, str)]
            required_values = set(fixture["required_values"])
            # Many2one 展示值可能同时含有多个源值（例如编码和名称）。
            # 此处核对源文本是否已交付；最终工作簿仍由独立 Oracle 精确校验。
            missing_values = [
                required
                for required in required_values
                if not any(required.casefold() in available.casefold() for available in primitive_strings)
            ]
            dataset_result["all_fixture_source_values_present"] = not missing_values
            dataset_result["missing_fixture_source_values"] = sorted(missing_values)
            dataset_result["root_count"] = len(dataset.get("roots", []))
        except Exception as error:
            dataset_result["parse_error"] = f"{type(error).__name__}: {str(error)[:300]}"
    else:
        dataset_result["missing_reason"] = "No dataset.json upload was observed."

    oracle = None
    if candidate_bytes:
        oracle = _workbook_oracle(candidate_bytes, fixture["expected_groups"], fixture["expected_offices"])
    hosted_calls = [item for item in ci_events if item.get("event") == "responses.create.submitted"]
    hosted_usage = []
    for item in ci_events:
        if item.get("event") == "responses.create.returned":
            usage = (((item.get("response") or {}).get("usage")) or {})
            if usage:
                hosted_usage.append(usage)
    status = "pass" if (
        oracle and oracle["pass"] and dataset_result.get("present")
        and dataset_result.get("all_fixture_source_values_present") is True
        and dataset_result.get("root_count") == 2 and hosted_calls
        and office_arguments and office_arguments.get("action") == "export_records"
        and len(office_arguments.get("sources") or []) == 2
    ) else "fail"
    result = {
        "run_index": run_index,
        "status": status,
        "database": user_env.cr.dbname,
        "provider": model.provider_id.name,
        "model": model.name,
        "thread_id": thread.id,
        "user_message_id": user_message.id,
        "selected_tools": sorted(selected),
        "elapsed_ms": elapsed_ms,
        "retriever_call_count": len(retriever_calls),
        "office_call_count": len(office_calls),
        "office_arguments": _safe(office_arguments),
        "office_result": _safe(office_result),
        "dataset": dataset_result,
        "hosted_ci_call_count": len(hosted_calls),
        "hosted_ci_usage": hosted_usage,
        "oracle": oracle,
        "guard_blocked_call": blocked_call,
        "trace": trace,
        "hosted_ci_audit_file": os.path.basename(ci_path),
    }
    _write_private(
        os.path.join(EVIDENCE_DIR, f"RUN-{run_index:02d}_trace.json"),
        json.dumps(_safe(result), ensure_ascii=False, indent=2, default=str),
    )
    return result


def _create_fixture(user_env):
    """用 ORM 创建销售订单及独立办公地点样例，并生成不向 Agent 暴露的 Oracle。"""
    from odoo.fields import Command

    marker = "M406" + uuid.uuid4().hex[:10].upper()
    customers = user_env["res.partner"].create([
        {"name": f"{marker} Customer North", "is_company": True, "email": f"{marker.lower()}-north@example.invalid"},
        {"name": f"{marker} Customer South", "is_company": True, "email": f"{marker.lower()}-south@example.invalid"},
    ])
    templates = user_env["product.template"].create([
        {"name": f"{marker} Alpine Widget", "default_code": f"{marker}-P-A", "type": "consu", "sale_ok": True},
        {"name": f"{marker} Harbor Widget", "default_code": f"{marker}-P-B", "type": "consu", "sale_ok": True},
        {"name": f"{marker} Field Kit", "default_code": f"{marker}-P-C", "type": "consu", "sale_ok": True},
    ])
    products = templates.mapped("product_variant_id")
    order_specs = [
        (customers[0], f"{marker}-REF-01", [(products[0], 2), (products[1], 3)]),
        (customers[0], f"{marker}-REF-02", [(products[0], 5)]),
        (customers[1], f"{marker}-REF-03", [(products[1], 4), (products[2], 2)]),
    ]
    orders = user_env["sale.order"]
    for partner, reference, lines in order_specs:
        orders |= user_env["sale.order"].create({
            "partner_id": partner.id,
            "client_order_ref": reference,
            "order_line": [
                Command.create({
                    "product_id": product.id,
                    "product_uom": product.uom_id.id,
                    "product_uom_qty": quantity,
                    "price_unit": 1.0,
                })
                for product, quantity in lines
            ],
        })
    facility_company = user_env["res.partner"].create({
        "name": f"{marker} Facilities Company",
        "is_company": True,
        "email": f"{marker.lower()}-facilities@example.invalid",
    })
    office_tags = user_env["res.partner.category"].create([
        {"name": f"{marker} Coastal Tag"},
        {"name": f"{marker} Inland Tag"},
    ])
    offices = user_env["res.partner"].create([
        {"name": f"{marker} Riverside Office", "parent_id": facility_company.id, "type": "contact", "city": "Synthetic Riverside", "category_id": [(6, 0, office_tags.ids)]},
        {"name": f"{marker} Hilltop Office", "parent_id": facility_company.id, "type": "contact", "city": "Synthetic Hilltop", "category_id": [(6, 0, office_tags[:1].ids)]},
        {"name": f"{marker} Port Office", "parent_id": facility_company.id, "type": "contact", "city": "Synthetic Port", "category_id": [(6, 0, office_tags[1:].ids)]},
    ])
    expected = {}
    for order in orders:
        for line in order.order_line:
            product = line.product_id
            key = (order.partner_id.name, product.default_code or "", product.name)
            expected[key] = expected.get(key, 0) + line.product_uom_qty
    expected_groups = [(*key, int(value) if float(value).is_integer() else value) for key, value in expected.items()]
    expected_offices = [
        (office.name, office.city or "", "、".join(sorted(office.category_id.mapped("name"))))
        for office in offices
    ]
    fixture_ids = {
        "sale.order": set(orders.ids),
        "sale.order.line": set(orders.order_line.ids),
        "res.partner": set(customers.ids + facility_company.ids + offices.ids),
        "res.partner.category": set(office_tags.ids),
        "product.template": set(templates.ids),
        "product.product": set(products.ids),
    }
    required_values = set()
    required_values.update(customer.name for customer in customers)
    required_values.update(product.default_code for product in products)
    required_values.update(product.name for product in products)
    for office in offices:
        required_values.update((office.name, office.city))
        required_values.update(office.category_id.mapped("name"))
    return {
        "marker": marker,
        "orders": orders,
        "customers": customers,
        "products": products,
        "company": facility_company,
        "offices": offices,
        "refs": [order.client_order_ref for order in orders],
        "company_names": [facility_company.name],
        "expected_groups": expected_groups,
        "expected_offices": expected_offices,
        "ids_by_model": fixture_ids,
        "required_values": sorted(required_values),
    }


def _main():
    """运行三条独立 Provider Thread，保存逐次证据并回滚所有 Odoo 合成数据。"""
    if env.cr.dbname != "odoo18e_llm":
        raise RuntimeError("Refusing to run outside the authorized development database.")
    admin = env.ref("base.user_admin")
    user_env = env(user=admin.id, context={"allowed_company_ids": admin.company_ids.ids or [admin.company_id.id]})
    model = user_env["llm.model"].search([
        ("name", "ilike", "gpt-5.6-luna"),
        ("provider_id.service", "=", "openai"),
    ], limit=1)
    if not model:
        raise RuntimeError("Configured OpenAI GPT-5.6 Luna model is unavailable.")
    parameter = user_env["ir.config_parameter"].sudo()
    previous_audit_ids = parameter.get_param("office_engine.m4_tv.audit_thread_ids")
    summary = {
        "run_id": RUN_ID,
        "database": env.cr.dbname,
        "provider": model.provider_id.name,
        "model": model.name,
        "synthetic_only": True,
        "oracle_sent_to_provider": False,
    }
    try:
        fixture = _create_fixture(user_env)
        _write_private(
            os.path.join(EVIDENCE_DIR, "hidden_oracle.json"),
            json.dumps({
                "marker": fixture["marker"],
                "expected_groups": fixture["expected_groups"],
                "expected_offices": fixture["expected_offices"],
                "fixture_ids_by_model": {key: sorted(value) for key, value in fixture["ids_by_model"].items()},
                "note": "This independent test oracle was not included in any Provider or Hosted CI input.",
            }, ensure_ascii=False, indent=2),
        )
        results = []
        for run_index in range(1, 4):
            try:
                result = _run_one(user_env, model, fixture, run_index)
            except Exception as error:
                result = {
                    "run_index": run_index,
                    "status": "fail",
                    "error_type": type(error).__name__,
                    "error": str(error)[:1200],
                }
                _write_private(
                    os.path.join(EVIDENCE_DIR, f"RUN-{run_index:02d}_trace.json"),
                    json.dumps(_safe(result), ensure_ascii=False, indent=2),
                )
            results.append(result)
        summary["runs"] = results
        summary["result_counts"] = {
            status: sum(1 for item in results if item.get("status") == status)
            for status in ("pass", "fail", "blocked")
        }
        _write_private(
            os.path.join(EVIDENCE_DIR, f"CC-M4-06_provider_component_{RUN_ID}.json"),
            json.dumps(_safe(summary), ensure_ascii=False, indent=2, default=str),
        )
        print(json.dumps({
            "run_id": RUN_ID,
            "database": env.cr.dbname,
            "provider": model.provider_id.name,
            "model": model.name,
            "results": [
                {
                    "run_index": item.get("run_index"),
                    "status": item.get("status"),
                    "thread_id": item.get("thread_id"),
                    "elapsed_ms": item.get("elapsed_ms"),
                    "retriever_call_count": item.get("retriever_call_count"),
                    "office_call_count": item.get("office_call_count"),
                    "hosted_ci_call_count": item.get("hosted_ci_call_count"),
                    "oracle_pass": (item.get("oracle") or {}).get("pass"),
                    "root_count": (item.get("dataset") or {}).get("root_count"),
                }
                for item in results
            ],
            "summary_file": f"CC-M4-06_provider_component_{RUN_ID}.json",
            "chat_audit_file": os.path.basename(CHAT_AUDIT_PATH),
        }, ensure_ascii=False))
    except Exception as error:
        summary.update({"status": "error", "error_type": type(error).__name__, "error": str(error)[:1500]})
        _write_private(
            os.path.join(EVIDENCE_DIR, f"CC-M4-06_provider_component_{RUN_ID}.json"),
            json.dumps(_safe(summary), ensure_ascii=False, indent=2, default=str),
        )
        raise
    finally:
        parameter.set_param("office_engine.m4_tv.audit_thread_ids", previous_audit_ids or "")
        env.cr.rollback()


_main()
