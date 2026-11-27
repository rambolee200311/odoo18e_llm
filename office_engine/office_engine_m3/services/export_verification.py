"""按已明确的导出计划核对 XLSX 内容；不承担业务规划或文件生成。"""

from __future__ import annotations

import math
import os
import re
import shutil
import subprocess
import tempfile
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from io import BytesIO
from pathlib import Path

from odoo.exceptions import ValidationError

from odoo.addons.office_engine_m2.services.workbook_version_service import MAX_VERSION_BYTES


_UNSAFE_FORMULA_FUNCTIONS = re.compile(
    r"\b(?:NOW|TODAY|RAND|RANDBETWEEN|OFFSET|INDIRECT|WEBSERVICE|FILTERXML|RTD|HYPERLINK)\s*\(",
    re.IGNORECASE,
)
# 该集合只限制可选重算分支，不限制 Excel 文件能否生成或保存。
# 未经验证的函数一律不交给本地计算器执行，按证据不足处理。
_SAFE_LOCAL_RECALC_FUNCTIONS = frozenset({
    "ABS", "AND", "AVERAGE", "COUNT", "COUNTA", "COUNTIF", "IF", "MAX", "MIN",
    "OR", "PRODUCT", "ROUND", "ROUNDDOWN", "ROUNDUP", "SUM", "SUMIF",
})


def _cell_value(value, field_type):
    """把 ORM 读取值转换为 XLSX 中应显示的值。

    参数：``value`` 是 ORM 字段值，``field_type`` 是 Odoo 字段类型。
    返回：Many2one 显示名、空值或原始可比较值。
    """
    if isinstance(value, (list, tuple)) and len(value) == 2 and isinstance(value[0], int):
        return value[1]
    # Odoo 将空的标量业务字段表示为 False；XLSX 中对应的是空单元格。
    # Boolean 的 False 有业务含义，必须保留并与空白严格区分。
    if value is False and field_type in {
        "many2one", "date", "datetime", "char", "text", "html", "selection", "binary", "reference"
    }:
        return None
    # Collector 也可能把空字符字段序列化为 ""；XLSX 会将其存成 None。
    # 仅对文本类字段归一化，避免把数值 0 或 Boolean False 当作空值。
    if value == "" and field_type in {"char", "text", "html", "selection", "reference", "binary"}:
        return None
    if isinstance(value, (list, tuple, dict)):
        return value
    return value


def _comparable(value):
    """规范化日期和时间，供计划值与工作簿值比较。"""
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, (date, time)):
        return value.isoformat()
    return value


def _matches(actual, expected, field_type=None):
    """比较 XLSX 单元格和已收集源值，兼容 Excel 日期序列的读取形式。"""
    if field_type == "date":
        if isinstance(actual, datetime):
            actual = actual.date()
        if isinstance(expected, datetime):
            expected = expected.date()
    actual = _comparable(actual)
    expected = _comparable(expected)
    if expected is None:
        return actual in (None, "")
    if isinstance(expected, (list, tuple, dict)):
        return actual == expected
    if isinstance(expected, bool):
        return type(actual) is bool and actual is expected
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        return type(actual) in (int, float) and math.isclose(
            actual, expected, rel_tol=1e-12, abs_tol=1e-12
        )
    if isinstance(expected, str):
        return actual == expected
    return actual == expected


def _table_rows(collected, table):
    """返回一张计划表对应的源行及其字段类型。

    关系表按 Collector 已验证的 parent-child pair 展开，避免把共享子记录
    错误地重复或漏掉。计划显式使用 ``parent.<field>`` 时，仅从该 pair 对应
    的已收集根记录投影字段；不从工作簿或自然语言推断关联值。
    """
    dataset = collected["dataset"]
    plan = collected["plan"]
    root_entry = dataset["roots"][0]
    source = table["source"]
    root_nodes = root_entry["root"]["records"]

    def node_values(node):
        """组合嵌套节点中已选字段和内部身份，不改写业务值。"""
        if not isinstance(node, dict) or type(node.get("id")) is not int:
            raise ValidationError("A nested dataset node has a missing or invalid identity.")
        values = node.get("fields")
        if not isinstance(values, dict):
            raise ValidationError("A nested dataset node has invalid selected fields.")
        return {**values, "id": node["id"]}

    if source == "root":
        return [
            (False, node["id"], node_values(node), plan["fields"], plan["field_types"])
            for node in root_nodes
        ]

    nodes_by_key = {"root": root_nodes}
    rows_by_edge = {}
    for edge in plan["collections"]:
        key = edge["key"]
        parent_key = edge["parent_key"]
        if parent_key not in nodes_by_key:
            raise ValidationError("A nested dataset edge references an unavailable parent edge.")
        pair_rows = []
        seen_pairs = set()
        child_nodes = []
        # 同一业务节点可能在多个祖先分支中出现；直接关系身份按 parent/child ID 去重，
        # 但所有嵌套实例仍保留，供后续更深层关系核对。
        parents_by_id = {}
        for parent in nodes_by_key[parent_key]:
            parents_by_id.setdefault(parent.get("id"), parent)
        for parent_id, parent in parents_by_id.items():
            parent_relations = parent.get("relations")
            if not isinstance(parent_relations, dict) or key not in parent_relations:
                raise ValidationError("A nested dataset is missing a declared relation edge.")
            related = parent_relations[key]
            if edge["relation_type"] == "many2one":
                related_nodes = [] if related is None else [related]
            else:
                if not isinstance(related, list):
                    raise ValidationError("A nested x2many relation must be represented as an array.")
                related_nodes = related
            for child in related_nodes:
                child_values = node_values(child)
                child_id = child["id"]
                pair = (parent_id, child_id)
                if pair not in seen_pairs:
                    seen_pairs.add(pair)
                    parent_values = node_values(parent)
                    projected = dict(child_values)
                    for source_field in edge["parent_field_types"]:
                        parent_field = source_field.removeprefix("parent.")
                        projected[source_field] = parent_values.get(parent_field)
                    pair_rows.append((parent_id, child_id, projected, edge["fields"], edge["field_types"]))
                child_nodes.append(child)
        rows_by_edge[key] = pair_rows
        nodes_by_key[key] = child_nodes

    if source not in rows_by_edge:
        raise ValidationError("An output table references a missing nested relation edge.")
    return rows_by_edge[source]


def _multi_table_rows(collected, table):
    """读取一个直接映射至单一根/关系节点的多根投影表及复合身份。"""
    source_nodes = table.get("source_nodes") or []
    if len(source_nodes) != 1:
        raise ValidationError("A record-projection table must map directly to one source node.")
    root_key, node_key = source_nodes[0]["root_key"], source_nodes[0]["node_key"]
    root_plan = next(
        (item for item in collected["plan"]["roots"] if item["key"] == root_key), None
    )
    root_entry = next(
        (item for item in collected["dataset"]["roots"] if item["key"] == root_key), None
    )
    if not root_plan or not root_entry:
        raise ValidationError("A projection table references an unavailable root.")

    def node_values(node):
        """返回节点字段和内部 ID，保持业务值原样。"""
        if not isinstance(node, dict) or type(node.get("id")) is not int:
            raise ValidationError("A nested dataset node has a missing or invalid identity.")
        fields = node.get("fields")
        if not isinstance(fields, dict):
            raise ValidationError("A nested dataset node has invalid selected fields.")
        return {**fields, "id": node["id"]}

    if node_key == "root":
        model_name = root_plan["model"]
        return [
            (None, node["id"], node_values(node), root_key, node_key, model_name)
            for node in root_entry["root"]["records"]
        ]

    edge = next((item for item in root_plan["collections"] if item["key"] == node_key), None)
    if not edge:
        raise ValidationError("A projection table references an unavailable relation node.")
    nodes_by_key = {"root": root_entry["root"]["records"]}
    rows_by_key = {}
    for item in root_plan["collections"]:
        parent_nodes = nodes_by_key.get(item["parent_key"])
        if parent_nodes is None:
            raise ValidationError("A nested dataset edge references an unavailable parent node.")
        pairs = []
        children = []
        seen = set()
        for parent in parent_nodes:
            relation = parent.get("relations")
            if not isinstance(relation, dict) or item["key"] not in relation:
                raise ValidationError("A nested dataset is missing a declared relation edge.")
            value = relation[item["key"]]
            child_nodes = [] if value is None else [value] if item["relation_type"] == "many2one" else value
            if not isinstance(child_nodes, list):
                raise ValidationError("A nested x2many relation must be represented as an array.")
            for child in child_nodes:
                pair = (parent["id"], child["id"])
                children.append(child)
                if pair not in seen:
                    seen.add(pair)
                    pairs.append((parent, child))
        nodes_by_key[item["key"]] = children
        rows_by_key[item["key"]] = pairs

    rows = []
    for parent, node in rows_by_key[node_key]:
        rows.append((
            parent["id"], node["id"], node_values(node), root_key, node_key, edge["relation_model"]
        ))
    return rows


def _sheet_rows(workbook, table):
    """读取计划工作表表头、行数据和可见列索引。"""
    if table["name"] not in workbook.sheetnames:
        raise ValidationError("A planned export worksheet is missing.")
    worksheet = workbook[table["name"]]
    iterator = worksheet.iter_rows(values_only=False)
    header_cells = next(iterator, None)
    if header_cells is None:
        raise ValidationError("A planned export worksheet has no header row.")
    headers = [cell.value for cell in header_cells]
    while headers and headers[-1] in (None, ""):
        headers.pop()
    named_headers = [header for header in headers if header not in (None, "")]
    if len(named_headers) != len(set(named_headers)):
        raise ValidationError("A planned export worksheet contains duplicate column headers.")
    indexes = {}
    for column in table["columns"]:
        matches = [index for index, header in enumerate(headers) if header == column["label"]]
        if len(matches) != 1:
            raise ValidationError("A planned export worksheet is missing a unique planned column.")
        indexes[column["label"]] = matches[0]
    rows = []
    formula_cells = []
    for row_number, cells in enumerate(iterator, start=2):
        values = [cell.value for cell in cells]
        if not any(value is not None for value in values):
            continue
        values.extend([None] * max(0, len(headers) - len(values)))
        rows.append((row_number, values))
        for column_index, cell in enumerate(cells):
            if cell.data_type == "f":
                formula_cells.append((row_number, column_index, cell.value))
    return headers, indexes, rows, formula_cells


def _projection_multi_table(workbook, collected, table):
    """按复合来源身份核对单节点多根明细投影，不处理聚合行。"""
    headers, indexes, rows, formulas = _sheet_rows(workbook, table)
    visible_indexes = [indexes[column["label"]] for column in table["columns"]]
    if visible_indexes != sorted(visible_indexes):
        raise ValidationError("A planned export worksheet's visible columns are out of order.")
    identity_indexes = {}
    for header in ("__office_root_key", "__office_node_key", "__office_record_id"):
        matches = [index for index, value in enumerate(headers) if value == header]
        if len(matches) != 1:
            raise ValidationError(f"A directly traceable detail worksheet requires one {header} identity column.")
        identity_indexes[header] = matches[0]
    source_node = table["source_nodes"][0]
    is_relation = source_node["node_key"] != "root"
    parent_matches = [index for index, value in enumerate(headers) if value == "__office_parent_id"]
    if is_relation and len(parent_matches) != 1:
        raise ValidationError("A relation projection requires one __office_parent_id identity column.")
    if not is_relation and len(parent_matches) > 1:
        raise ValidationError("A root projection contains duplicate parent identity columns.")
    parent_index = parent_matches[0] if parent_matches else None
    recognized = set(visible_indexes) | set(identity_indexes.values())
    if parent_index is not None:
        recognized.add(parent_index)
    helper_indexes = set(range(len(headers))) - recognized
    if formulas:
        raise ValidationError("A record-projection output contains formulas instead of source values.")
    if any(any(values[index] not in (None, "") for index in helper_indexes) for _row, values in rows):
        raise ValidationError("A planned export worksheet contains values in unplanned helper columns.")
    expected_rows = _multi_table_rows(collected, table)
    if len(rows) != len(expected_rows):
        raise ValidationError("A planned export worksheet has a missing or extra data row.")
    root_plan = next(item for item in collected["plan"]["roots"] if item["key"] == source_node["root_key"])
    edge_plan = next(
        (item for item in root_plan["collections"] if item["key"] == source_node["node_key"]), None
    )
    field_types = (
        root_plan["field_types"] if edge_plan is None else edge_plan["field_types"]
    )
    for (row_number, actual), (parent_id, record_id, record, root_key, node_key, _model) in zip(rows, expected_rows):
        for index, column in enumerate(table["columns"]):
            ref = column["source_refs"][0]
            source_field = ref["field"]
            expected = _cell_value(record.get(source_field), field_types.get(source_field, "integer" if source_field == "id" else None))
            if not _matches(actual[visible_indexes[index]], expected, field_types.get(source_field)):
                cell = workbook[table["name"]].cell(row=row_number, column=visible_indexes[index] + 1)
                raise ValidationError(
                    "Projection mismatch at worksheet %(sheet)r cell %(cell)s; candidate cell does not match its selected source value." % {
                        "sheet": table["name"], "cell": cell.coordinate,
                    }
                )
        if (
            actual[identity_indexes["__office_root_key"]] != root_key
            or actual[identity_indexes["__office_node_key"]] != node_key
            or actual[identity_indexes["__office_record_id"]] != record_id
        ):
            raise ValidationError("A planned export worksheet has a missing, duplicate, or misassociated composite identity.")
        if is_relation:
            if actual[parent_index] != parent_id:
                raise ValidationError("A planned export worksheet has a missing or misassociated parent identity.")
        elif parent_index is not None and actual[parent_index] not in (None, ""):
            raise ValidationError("A root worksheet's optional parent identity column must be blank.")
    return len(expected_rows), formulas


def _projection_table(workbook, collected, table):
    """严格核对逐行明细表并报告首个不匹配的工作表、单元格和字段映射。"""
    if "source_nodes" in table:
        return _projection_multi_table(workbook, collected, table)
    headers, indexes, rows, formulas = _sheet_rows(workbook, table)
    visible_indexes = [indexes[column["label"]] for column in table["columns"]]
    if visible_indexes != sorted(visible_indexes):
        raise ValidationError("A planned export worksheet's visible columns are out of order.")
    record_id_indexes = [index for index, header in enumerate(headers) if header == "__office_record_id"]
    if len(record_id_indexes) != 1:
        problem = "missing" if not record_id_indexes else "duplicated"
        raise ValidationError(
            f"Detail worksheet {table['name']!r} has a {problem} `__office_record_id` identity column."
        )
    record_id_index = record_id_indexes[0]
    parent_id_indexes = [index for index, header in enumerate(headers) if header == "__office_parent_id"]
    if table["source"] == "root":
        if len(parent_id_indexes) > 1:
            raise ValidationError("A root worksheet contains duplicate parent identity columns.")
        parent_id_index = parent_id_indexes[0] if parent_id_indexes else None
    else:
        if len(parent_id_indexes) != 1:
            raise ValidationError("A relation worksheet must contain one parent identity column.")
        parent_id_index = parent_id_indexes[0]
    recognized_indexes = set(visible_indexes) | {record_id_index}
    if parent_id_index is not None:
        recognized_indexes.add(parent_id_index)
    helper_indexes = set(range(len(headers))) - recognized_indexes
    if formulas:
        raise ValidationError("A record-projection output contains formulas instead of source values.")
    actual_data = []
    for row_number, values in rows:
        if any(values[index] not in (None, "") for index in helper_indexes):
            raise ValidationError("A planned export worksheet contains values in unplanned helper columns.")
        if parent_id_index is not None and table["source"] == "root" and values[parent_id_index] not in (None, ""):
            raise ValidationError("A root worksheet's optional parent identity column must be blank.")
        actual_data.append((row_number, values))
    expected_data = _table_rows(collected, table)
    if len(actual_data) != len(expected_data):
        raise ValidationError("A planned export worksheet has a missing or extra data row.")
    for (row_number, actual_row), expected_row in zip(actual_data, expected_data):
        parent_id, record_id, record, _source_fields, field_types = expected_row
        for index, column in enumerate(table["columns"]):
            source_field = column["source_field"]
            expected_value = _cell_value(record.get(source_field), field_types.get(source_field))
            if not _matches(
                actual_row[visible_indexes[index]], expected_value, field_types.get(source_field)
            ):
                cell = workbook[table["name"]].cell(
                    row=row_number, column=visible_indexes[index] + 1
                )
                actual_type = type(cell.value).__name__
                expected_type = field_types.get(source_field, "unknown")
                raise ValidationError(
                    "Projection mismatch at worksheet %(sheet)r cell %(cell)s "
                    "(column %(label)r, source_field %(source)r, expected_type %(expected)s, "
                    "actual_type %(actual)s); candidate cell does not match its selected source value." % {
                        "sheet": table["name"],
                        "cell": cell.coordinate,
                        "label": column["label"],
                        "source": source_field,
                        "expected": expected_type,
                        "actual": actual_type,
                    }
                )
        if actual_row[record_id_index] != record_id:
            raise ValidationError("A planned export worksheet has a missing, duplicate, or misassociated identity.")
        if table["source"] != "root" and actual_row[parent_id_index] != parent_id:
            raise ValidationError("A planned export worksheet has a missing, duplicate, or misassociated identity.")
    return len(expected_data), formulas


def _group_key_value(value, field_type):
    """把分组值转为工作簿可见语义；无法稳定哈希时返回证据不足。"""
    value = _cell_value(value, field_type)
    value = _comparable(value)
    if isinstance(value, (list, tuple, dict, set)):
        raise TypeError("A group key is not a scalar value.")
    return value


def _decimal_value(value):
    """将明确的数值转为十进制，以避免二进制浮点累加误差。"""
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise TypeError("A sum input is not numeric.")
    try:
        amount = Decimal(str(value))
    except InvalidOperation as exc:
        raise TypeError("A sum input is not finite numeric data.") from exc
    if not amount.is_finite():
        raise TypeError("A sum input is not finite numeric data.")
    return amount


def _is_countable(value, field_type):
    """按 Odoo 空值表示判断 COUNT 指标是否有值；布尔 False 仍是有效值。"""
    if field_type == "boolean":
        return True
    if value is None or value == "":
        return False
    if value is False and field_type not in {"integer", "float", "monetary"}:
        return False
    return True


def _expected_groups(collected, table):
    """按列计划中显式声明的分组键和聚合操作构造独立期望值。"""
    columns = table["columns"]
    group_columns = [column for column in columns if not column.get("aggregate_operation")]
    metric_columns = [column for column in columns if column.get("aggregate_operation")]
    if not metric_columns:
        return None, "No explicit aggregate operation is present."
    rows = _table_rows(collected, table)
    plan_fields = (
        collected["plan"]["field_types"]
        if table["source"] == "root"
        else next(item["field_types"] for item in collected["plan"]["collections"] if item["key"] == table["source"])
    )
    for column in columns:
        if column.get("aggregate_operation") not in (None, "sum", "count"):
            return None, "The requested aggregate operation is not covered by independent verification."
        if column.get("aggregate_operation") == "sum" and plan_fields.get(column["source_field"]) not in {
            "integer", "float", "monetary"
        }:
            return None, "The sum source field is not declared as numeric metadata."
    expected = {}
    visible_group_identity = {}
    for _parent_id, _record_id, record, _source_fields, field_types in rows:
        group_values = tuple(
            _group_key_value(record.get(column["source_field"]), field_types.get(column["source_field"]))
            for column in group_columns
        )
        # Many2one group labels alone cannot distinguish duplicate display names.
        for column, value in zip(group_columns, group_values):
            if field_types.get(column["source_field"]) == "many2one":
                raw = record.get(column["source_field"])
                relation_id = raw[0] if isinstance(raw, (list, tuple)) and raw else False
                identity_key = (column["label"], value)
                previous = visible_group_identity.setdefault(identity_key, relation_id)
                if previous != relation_id:
                    return None, "A displayed Many2one grouping value is ambiguous."
        bucket = expected.setdefault(group_values, {column["label"]: None for column in metric_columns})
        for column in metric_columns:
            operation = column["aggregate_operation"]
            value = record.get(column["source_field"])
            field_type = field_types.get(column["source_field"])
            if operation == "count":
                bucket[column["label"]] = (bucket[column["label"]] or 0) + int(_is_countable(value, field_type))
            else:
                if not _is_countable(value, field_type):
                    continue
                try:
                    amount = _decimal_value(value)
                except TypeError as exc:
                    return None, str(exc)
                bucket[column["label"]] = (bucket[column["label"]] or Decimal("0")) + amount
    # 空源集且无分组键仍有一个可证明的汇总行；带分组键则没有输出组。
    if not rows and not group_columns:
        expected[()] = {
            column["label"]: 0 if column["aggregate_operation"] == "count" else Decimal("0")
            for column in metric_columns
        }
    return {
        "groups": expected,
        "group_columns": group_columns,
        "metric_columns": metric_columns,
        "field_types": plan_fields,
    }, None


def _safe_formula(formula):
    """只允许隔离重算路径中已验证的纯本地函数。"""
    if (
        not isinstance(formula, str)
        or re.search(r"\[[^\]]+\]", formula)
        or _UNSAFE_FORMULA_FUNCTIONS.search(formula)
        or "DDE(" in formula.upper()
    ):
        return False
    # 不执行未知或外接函数；普通工作簿仍可保留这些公式，只是不对结果作正确性声明。
    function_names = re.findall(r"(?<![A-Z0-9_.])([A-Z_][A-Z0-9_.]*)\s*\(", formula.upper())
    return all(name in _SAFE_LOCAL_RECALC_FUNCTIONS for name in function_names)


def _recalculate_copy(content):
    """在独立临时目录重算副本，返回副本字节及结果原因。

    原 Candidate 字节永不传给可写流程；宏、外链、非目标公式、过大文件、
    不可用重算器或超时均返回失败原因，不影响无公式任务。
    """
    from openpyxl import load_workbook

    try:
        workbook = load_workbook(BytesIO(content), read_only=False, data_only=False, keep_links=True)
        has_external_links = bool(getattr(workbook, "_external_links", ()))
        has_vba = getattr(workbook, "vba_archive", None) is not None
        formulas = [cell.value for sheet in workbook.worksheets for row in sheet.iter_rows() for cell in row if cell.data_type == "f"]
        workbook.close()
    except Exception:
        return None, "The workbook formulas could not be inspected safely."
    if has_external_links or has_vba:
        return None, "The workbook contains external links or VBA and was not recalculated."
    if not formulas or any(not _safe_formula(formula) for formula in formulas):
        return None, "The workbook contains a formula outside the safe recalculation boundary."
    binary = os.environ.get("OFFICE_ENGINE_SOFFICE_PATH") or shutil.which("soffice")
    if not binary or not Path(binary).is_file():
        return None, "No optional isolated XLSX recalculator is available."
    if len(content) > MAX_VERSION_BYTES:
        return None, "The workbook exceeds the existing version-size bound for recalculation."
    try:
        with tempfile.TemporaryDirectory(prefix="office-export-verify-") as temporary:
            root = Path(temporary)
            source_dir, output_dir, profile_dir = root / "source", root / "output", root / "profile"
            source_dir.mkdir(mode=0o700)
            output_dir.mkdir(mode=0o700)
            profile_dir.mkdir(mode=0o700)
            source = source_dir / "verification-copy.xlsx"
            source.write_bytes(content)
            completed = subprocess.run(
                [
                    binary,
                    "--headless",
                    f"-env:UserInstallation={profile_dir.as_uri()}",
                    "--convert-to",
                    "xlsx",
                    "--outdir",
                    str(output_dir),
                    str(source),
                ],
                capture_output=True,
                timeout=20,
                check=False,
                env={
                    "PATH": os.environ.get("PATH", os.defpath),
                    "HOME": str(root),
                    "TMPDIR": str(root),
                    "LANG": os.environ.get("LANG", "C"),
                },
            )
            recalculated = output_dir / source.name
            if completed.returncode or not recalculated.is_file():
                return None, "The optional isolated recalculation did not produce an XLSX copy."
            result = recalculated.read_bytes()
            if not result or len(result) > MAX_VERSION_BYTES:
                return None, "The recalculated copy is empty or exceeds the existing version-size bound."
            return result, None
    except (OSError, subprocess.SubprocessError) as exc:
        return None, f"The optional isolated recalculation failed ({type(exc).__name__})."


def _verify_aggregate_table(workbook, data_workbook, collected, table):
    """核对一张聚合表；只依据请求中已明确的分组键和操作。"""
    # 即使操作未覆盖，也先验证计划表和列确实存在，避免把缺失输出归为证据不足。
    headers, indexes, rows, formulas = _sheet_rows(workbook, table)
    expected, reason = _expected_groups(collected, table)
    if reason:
        return {"result": "INSUFFICIENT_EVIDENCE", "reason": reason, "table": table["name"]}, formulas
    data_headers, data_indexes, data_rows, data_formulas = _sheet_rows(data_workbook, table)
    all_formulas = formulas + data_formulas
    if len(rows) != len(data_rows) or [row[0] for row in rows] != [row[0] for row in data_rows]:
        return {"result": "INSUFFICIENT_EVIDENCE", "reason": "Formula and cached workbook layouts differ.", "table": table["name"]}, all_formulas
    actual_groups = {}
    group_columns = expected["group_columns"]
    metric_columns = expected["metric_columns"]
    for (row_number, _formula_values), (_data_row_number, values) in zip(rows, data_rows):
        key = tuple(_comparable(values[data_indexes[column["label"]]]) for column in group_columns)
        if any(isinstance(value, (list, tuple, dict, set)) for value in key):
            return {
                "result": "INSUFFICIENT_EVIDENCE", "reason": "A workbook grouping value is not scalar.",
                "table": table["name"],
            }, all_formulas
        if key in actual_groups:
            return {
                "result": "MISMATCH", "reason": "The workbook contains a duplicate aggregate group.",
                "table": table["name"], "actual_group_count": len(actual_groups) + 1,
            }, all_formulas
        actual_groups[key] = {column["label"]: values[data_indexes[column["label"]]] for column in metric_columns}
    if set(actual_groups) != set(expected["groups"]):
        return {
            "result": "MISMATCH", "reason": "The workbook aggregate groups differ from the collected source groups.",
            "table": table["name"], "expected_group_count": len(expected["groups"]),
            "actual_group_count": len(actual_groups),
        }, all_formulas
    for key, expected_metrics in expected["groups"].items():
        actual_metrics = actual_groups[key]
        for column in metric_columns:
            actual = actual_metrics[column["label"]]
            target = expected_metrics[column["label"]]
            if isinstance(target, Decimal):
                if not isinstance(actual, (int, float)) or isinstance(actual, bool):
                    matches = False
                else:
                    try:
                        actual_decimal = Decimal(str(actual))
                        tolerance = max(abs(target) * Decimal("1e-12"), Decimal("1e-12"))
                        matches = actual_decimal.is_finite() and abs(actual_decimal - target) <= tolerance
                    except (InvalidOperation, ValueError):
                        matches = False
            else:
                matches = _matches(actual, target, expected["field_types"].get(column["source_field"]))
            if not matches:
                return {
                    "result": "MISMATCH", "reason": "An aggregate metric differs from the collected source result.",
                    "table": table["name"], "metric": column["label"],
                }, all_formulas
    return {
        "result": "VERIFIED",
        "table": table["name"],
        "verified_scope": [column["label"] for column in table["columns"]],
        "verified_group_count": len(expected["groups"]),
    }, all_formulas


def _formula_scope(workbook, aggregate_tables):
    """确认工作簿内所有公式都位于本次明确核验的聚合表数据格。"""
    planned = set()
    for table in aggregate_tables:
        worksheet = workbook[table["name"]]
        header_values = [cell.value for cell in worksheet[1]]
        for column in table["columns"]:
            index = next((i for i, value in enumerate(header_values) if value == column["label"]), None)
            if index is not None:
                for row_number in range(2, worksheet.max_row + 1):
                    planned.add((table["name"], row_number, index))
    formulas = []
    for worksheet in workbook.worksheets:
        for row in worksheet.iter_rows():
            for cell in row:
                if cell.data_type == "f":
                    formulas.append((worksheet.title, cell.row, cell.column - 1, cell.value))
    if any((sheet, row, column) not in planned for sheet, row, column, _formula in formulas):
        return None, "The workbook contains formulas outside the planned aggregate result cells."
    if any(not _safe_formula(formula) for _sheet, _row, _column, formula in formulas):
        return None, "The workbook contains a formula outside the safe recalculation boundary."
    return formulas, None


def verify_export_workbook(content, filename, collected):
    """核对文件可读性和计划范围，返回三态内部验证回执。

    记录投影沿用 M3 的严格行身份和值校验。聚合核验只消费 Tool 请求中明示的
    分组键与操作；公式仅在隔离副本重算后才参与比较。语义未能被明确表达时，
    返回证据不足，不从自然语言或工作簿布局推导业务规则。
    """
    if not isinstance(content, bytes) or not content:
        raise ValidationError("The Hosted CI output is empty.")
    if not isinstance(filename, str) or not filename.lower().endswith(".xlsx"):
        raise ValidationError("The Hosted CI output is not an XLSX file.")
    try:
        from openpyxl import load_workbook

        workbook = load_workbook(BytesIO(content), read_only=False, data_only=False, keep_links=True)
    except Exception as exc:
        raise ValidationError("The Hosted CI output cannot be read as an XLSX workbook.") from exc
    try:
        if not workbook.sheetnames:
            raise ValidationError("The Hosted CI output has no worksheets.")
        profile = collected["plan"]["verification_profile"]
        if profile == "record_projection":
            checked_rows = 0
            checked_tables = []
            for table in collected["plan"]["tables"]:
                count, _formulas = _projection_table(workbook, collected, table)
                checked_rows += count
                checked_tables.append(table["name"])
            return {
                "result": "VERIFIED",
                "identity_verified": True,
                "projected_rows": checked_rows,
                "verified_tables": checked_tables,
                "verified_scope": ["record_identity", "selected_values", "parent_child_identity"],
                "worksheet_count": len(workbook.sheetnames),
            }
        if profile != "grouped_aggregate":
            return {
                "result": "INSUFFICIENT_EVIDENCE",
                "identity_verified": None,
                "reason": "The current request does not express independently verifiable transformation rules.",
                "unverified_scope": ["semantic_transform"],
                "worksheet_count": len(workbook.sheetnames),
            }
        tables = collected["plan"]["tables"]
        if collected["plan"].get("multi_root"):
            # 多根聚合由 Hosted CI 按业务任务完成；本地 verifier 不重做跨根 join / 计算。
            # 可直接追溯的明细页仍核对记录值和复合身份，聚合页保持证据不足语义。
            table_results = []
            projected_rows = 0
            for table in tables:
                if any(column.get("aggregate_operation") for column in table["columns"]):
                    # 仍核对工作表与列是否存在；不在本地重做 Hosted CI 的跨根业务计算。
                    _sheet_rows(workbook, table)
                    table_results.append({
                        "result": "INSUFFICIENT_EVIDENCE",
                        "table": table["name"],
                        "reason": "Cross-root aggregate output is not independently recomputed by the local verifier.",
                    })
                else:
                    count, _formula_cells = _projection_table(workbook, collected, table)
                    projected_rows += count
                    table_results.append({
                        "result": "VERIFIED", "table": table["name"], "projected_rows": count,
                    })
            return {
                "result": "INSUFFICIENT_EVIDENCE",
                "identity_verified": True if projected_rows else None,
                "projected_rows": projected_rows,
                "table_results": table_results,
                "verified_scope": ["direct_record_projection"] if projected_rows else [],
                "unverified_scope": ["cross_root_aggregate"],
                "worksheet_count": len(workbook.sheetnames),
            }
        aggregate_tables = [
            table for table in tables if any(column.get("aggregate_operation") for column in table["columns"])
        ]
        if not aggregate_tables:
            return {
                "result": "INSUFFICIENT_EVIDENCE",
                "identity_verified": None,
                "reason": "The grouped aggregate profile has no explicit aggregate operation.",
                "unverified_scope": ["aggregate_result"],
                "worksheet_count": len(workbook.sheetnames),
            }

        formula_locations, formula_reason = _formula_scope(workbook, aggregate_tables)
        if formula_reason:
            return {
                "result": "INSUFFICIENT_EVIDENCE", "identity_verified": None,
                "reason": formula_reason, "unverified_scope": ["formula_result"],
                "worksheet_count": len(workbook.sheetnames),
            }
        data_workbook = workbook
        recalculated_bytes = None
        if formula_locations:
            recalculated_bytes, reason = _recalculate_copy(content)
            if reason:
                return {
                    "result": "INSUFFICIENT_EVIDENCE", "identity_verified": None,
                    "reason": reason, "unverified_scope": ["formula_result"],
                    "worksheet_count": len(workbook.sheetnames),
                }
            try:
                data_workbook = load_workbook(BytesIO(recalculated_bytes), read_only=False, data_only=True, keep_links=False)
            except Exception:
                return {
                    "result": "INSUFFICIENT_EVIDENCE", "identity_verified": None,
                    "reason": "The recalculated temporary copy cannot be read.",
                    "unverified_scope": ["formula_result"],
                    "worksheet_count": len(workbook.sheetnames),
                }

        results = []
        failures = []
        formula_cells = []
        projection_rows = 0
        for table in tables:
            if table in aggregate_tables:
                result, table_formulas = _verify_aggregate_table(workbook, data_workbook, collected, table)
                results.append(result)
                formula_cells.extend(table_formulas)
                if result["result"] != "VERIFIED":
                    failures.append(result)
            else:
                # 仅逐行明细表需要源记录身份；汇总表不会进入此分支，也不要求伪造身份列。
                count, table_formulas = _projection_table(workbook, collected, table)
                projection_rows += count
                results.append({"result": "VERIFIED", "table": table["name"], "projected_rows": count})
                formula_cells.extend(table_formulas)
        states = {item["result"] for item in results}
        final_state = "MISMATCH" if "MISMATCH" in states else "INSUFFICIENT_EVIDENCE" if "INSUFFICIENT_EVIDENCE" in states else "VERIFIED"
        detail_tables = [
            item for item in tables if not any(column.get("aggregate_operation") for column in item["columns"])
        ]
        return {
            "result": final_state,
            "identity_verified": True if projection_rows or detail_tables else None,
            "projected_rows": projection_rows,
            "table_results": results,
            "mismatches": [item for item in failures if item["result"] == "MISMATCH"],
            "verification_gaps": [item for item in failures if item["result"] == "INSUFFICIENT_EVIDENCE"],
            "verified_scope": [
                "explicit_group_keys", "explicit_aggregate_metrics", "source_collection_receipt"
            ] if final_state == "VERIFIED" else [],
            "unverified_scope": ["formula_result"] if final_state == "INSUFFICIENT_EVIDENCE" else [],
            "worksheet_count": len(workbook.sheetnames),
            "recalculated_temporary_copy": bool(recalculated_bytes),
        }
    finally:
        workbook.close()
        if "data_workbook" in locals() and data_workbook is not workbook:
            data_workbook.close()
