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
    if value is False and field_type in {"many2one", "date", "datetime"}:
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
    错误地重复或漏掉。
    """
    dataset = collected["dataset"]
    source = table["source"]
    if source == "root":
        return [
            (False, row["id"], row, dataset["root"]["fields"], collected["plan"]["field_types"])
            for row in dataset["root"]["records"]
        ]
    relation = dataset["relations"][source]
    collection_plan = next(item for item in collected["plan"]["collections"] if item["key"] == source)
    records = {row["id"]: row for row in relation["records"]}
    return [
        (parent_id, child_id, records[child_id], relation["fields"], collection_plan["field_types"])
        for parent_id, child_id in relation["pairs"]
    ]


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


def _projection_table(workbook, collected, table):
    """按 M3 原契约严格核对一张逐行明细表。"""
    headers, indexes, rows, formulas = _sheet_rows(workbook, table)
    visible_indexes = [indexes[column["label"]] for column in table["columns"]]
    if visible_indexes != sorted(visible_indexes):
        raise ValidationError("A planned export worksheet's visible columns are out of order.")
    record_id_indexes = [index for index, header in enumerate(headers) if header == "__office_record_id"]
    if len(record_id_indexes) != 1:
        raise ValidationError("A planned export worksheet must contain one record identity column.")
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
    for _row_number, values in rows:
        if any(values[index] not in (None, "") for index in helper_indexes):
            raise ValidationError("A planned export worksheet contains values in unplanned helper columns.")
        if parent_id_index is not None and table["source"] == "root" and values[parent_id_index] not in (None, ""):
            raise ValidationError("A root worksheet's optional parent identity column must be blank.")
        actual_data.append(values)
    expected_data = _table_rows(collected, table)
    if len(actual_data) != len(expected_data):
        raise ValidationError("A planned export worksheet has a missing or extra data row.")
    for actual_row, expected_row in zip(actual_data, expected_data):
        parent_id, record_id, record, _source_fields, field_types = expected_row
        for index, column in enumerate(table["columns"]):
            source_field = column["source_field"]
            expected_value = _cell_value(record.get(source_field), field_types.get(source_field))
            if not _matches(
                actual_row[visible_indexes[index]], expected_value, field_types.get(source_field)
            ):
                raise ValidationError("A planned export cell does not match its selected source value.")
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
