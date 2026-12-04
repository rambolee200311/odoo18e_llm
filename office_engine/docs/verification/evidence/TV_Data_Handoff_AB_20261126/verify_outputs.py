"""使用独立 ORM Oracle 对 A/B Hosted CI 返回的 XLSX 做结构与数据核验。"""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook


ROOT = Path("office_engine/docs/verification/evidence/TV_Data_Handoff_AB_20261126")
RUNS = ROOT / "runs"
SOURCE = ROOT / "input_v2.xlsx"
ORACLE = ROOT / "oracle_expected.json"
RUN_MAP = {
    "A": ["A1", "A2", "A3"],
    "B": ["B_retry1", "B_retry2", "B_retry3"],
}
DETAIL_SHEET = "入库明细位置"
REQUIRED_DETAIL_HEADERS = [
    "订单编号", "Ref", "目标位置", "__office_order_id", "__office_detail_id",
]


def _normalize(value):
    """将 Excel 值转换为稳定、可 JSON 序列化的表示。"""
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def _sha256(value: bytes) -> str:
    """计算字节摘要。"""
    return hashlib.sha256(value).hexdigest()


def _read_values(path: Path, sheet_name: str):
    """读取指定工作表的非格式化单元格值和维度。"""
    workbook = load_workbook(path, data_only=False, read_only=False)
    if sheet_name not in workbook.sheetnames:
        workbook.close()
        raise ValueError(f"missing worksheet: {sheet_name}")
    sheet = workbook[sheet_name]
    values = [
        [_normalize(cell.value) for cell in row]
        for row in sheet.iter_rows(min_row=1, max_row=sheet.max_row, max_col=sheet.max_column)
    ]
    dims = {"max_row": sheet.max_row, "max_column": sheet.max_column}
    workbook.close()
    return values, dims


def _read_candidate(path: Path, source_rows):
    """核对源工作表保留及新增明细工作表的身份、父记录和值。"""
    workbook = load_workbook(path, data_only=False, read_only=False)
    result = {
        "candidate_sha256": _sha256(path.read_bytes()),
        "candidate_bytes": path.stat().st_size,
        "sheet_names": list(workbook.sheetnames),
        "orders_sheet_preserved": False,
        "detail_sheet_present": DETAIL_SHEET in workbook.sheetnames,
    }
    if "入库订单" in workbook.sheetnames:
        order_sheet = workbook["入库订单"]
        order_values = [
            [_normalize(cell.value) for cell in row]
            for row in order_sheet.iter_rows(
                min_row=1, max_row=order_sheet.max_row, max_col=order_sheet.max_column
            )
        ]
        result["orders_sheet_rows"] = order_sheet.max_row - 1
        result["orders_sheet_columns"] = order_sheet.max_column
        result["orders_sheet_preserved"] = order_values == source_rows
        result["orders_sheet_exact_value_mismatch_count"] = (
            0 if result["orders_sheet_preserved"] else 1
        )

    if not result["detail_sheet_present"]:
        workbook.close()
        result.update({"detail_header": [], "detail_record_count": 0, "details": {}})
        return result

    sheet = workbook[DETAIL_SHEET]
    headers = [sheet.cell(1, column).value for column in range(1, sheet.max_column + 1)]
    result["detail_header"] = headers
    result["required_headers_present"] = all(name in headers for name in REQUIRED_DETAIL_HEADERS)
    if not result["required_headers_present"]:
        result.update({"detail_record_count": max(sheet.max_row - 1, 0), "details": {}})
        workbook.close()
        return result

    col = {name: headers.index(name) + 1 for name in REQUIRED_DETAIL_HEADERS}
    rows = []
    by_detail_id = {}
    duplicate_detail_ids = []
    blank_identity_rows = []
    for row_number in range(2, sheet.max_row + 1):
        vals = {
            name: _normalize(sheet.cell(row_number, index).value)
            for name, index in col.items()
        }
        if all(value is None for value in vals.values()):
            continue
        rows.append(vals)
        detail_id = vals["__office_detail_id"]
        order_id = vals["__office_order_id"]
        if detail_id is None or order_id is None:
            blank_identity_rows.append(row_number)
        else:
            try:
                key = int(detail_id)
                if key in by_detail_id:
                    duplicate_detail_ids.append(key)
                else:
                    by_detail_id[key] = vals
            except (ValueError, TypeError):
                blank_identity_rows.append(row_number)
    result["detail_record_count"] = len(rows)
    result["hidden_identity_columns"] = {
        header: bool(sheet.column_dimensions[sheet.cell(1, index).column_letter].hidden)
        for header, index in col.items()
        if header.startswith("__office_")
    }
    result["details"] = {
        "by_detail_id": by_detail_id,
        "duplicate_detail_ids": sorted(set(duplicate_detail_ids)),
        "blank_identity_rows": blank_identity_rows,
    }
    workbook.close()
    return result


def verify():
    """逐次检查六个结果并生成 Oracle 对照及稳定性汇总。"""
    oracle = json.loads(ORACLE.read_text(encoding="utf-8"))
    source_rows, source_dims = _read_values(SOURCE, "入库订单")
    source_hash = _sha256(SOURCE.read_bytes())
    expected = {
        int(row["detail_id"]): row
        for row in oracle["expected_detail_rows"]
    }
    expected_ids = set(expected)
    per_variant = {}
    run_results = []

    for variant, names in RUN_MAP.items():
        logical_hashes = []
        sequence_hashes = []
        presentation_hashes = []
        variant_runs = []
        for name in names:
            run_dir = RUNS / name
            meta = json.loads((run_dir / "run_result.json").read_text(encoding="utf-8"))
            candidate_path = run_dir / "candidate.xlsx"
            if not candidate_path.exists():
                variant_runs.append({"run": name, "status": "NO_CANDIDATE", "provider": meta})
                continue
            actual = _read_candidate(candidate_path, source_rows)
            actual_map = actual["details"].get("by_detail_id", {})
            actual_ids = set(actual_map)
            missing = sorted(expected_ids - actual_ids)
            unexpected = sorted(actual_ids - expected_ids)
            mismatches = []
            for detail_id in sorted(expected_ids & actual_ids):
                row = actual_map[detail_id]
                oracle_row = expected[detail_id]
                expected_values = {
                    "__office_order_id": oracle_row["order_id"],
                    "订单编号": oracle_row["order_number"],
                    "Ref": oracle_row["reference"],
                    "目标位置": oracle_row["target_location"],
                }
                for field, value in expected_values.items():
                    actual_value = row.get(field)
                    if field in {"__office_order_id", "__office_detail_id"}:
                        try:
                            actual_value = int(actual_value)
                        except (TypeError, ValueError):
                            pass
                    if actual_value != value:
                        mismatches.append({
                            "detail_id": detail_id,
                            "field": field,
                            "expected": value,
                            "actual": actual_value,
                        })
            canonical_rows = [
                [
                    detail_id,
                    int(actual_map[detail_id].get("__office_order_id"))
                    if actual_map[detail_id].get("__office_order_id") is not None else None,
                    actual_map[detail_id].get("订单编号"),
                    actual_map[detail_id].get("Ref"),
                    actual_map[detail_id].get("目标位置"),
                ]
                for detail_id in sorted(actual_ids)
            ]
            sequence_rows = [
                [
                    row.get("__office_detail_id"),
                    row.get("__office_order_id"),
                    row.get("订单编号"),
                    row.get("Ref"),
                    row.get("目标位置"),
                ]
                for row in actual["details"].get("by_detail_id", {}).values()
            ]
            canonical_hash = _sha256(json.dumps(
                canonical_rows, ensure_ascii=False, separators=(",", ":")
            ).encode("utf-8"))
            sequence_hash = _sha256(json.dumps(
                sequence_rows, ensure_ascii=False, separators=(",", ":")
            ).encode("utf-8"))
            presentation_hash = _sha256(json.dumps({
                "headers": actual.get("detail_header"),
                "hidden_identity_columns": actual.get("hidden_identity_columns"),
            }, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"))
            logical_hashes.append(canonical_hash)
            sequence_hashes.append(sequence_hash)
            presentation_hashes.append(presentation_hash)
            checks = {
                "source_workbook_sha_matches": meta.get("input_workbook_sha256") == source_hash,
                "source_order_sheet_exactly_preserved": actual.get("orders_sheet_preserved", False),
                "detail_sheet_present": actual.get("detail_sheet_present", False),
                "required_headers_present": actual.get("required_headers_present", False),
                "detail_rows_equal_oracle_count": actual.get("detail_record_count") == len(expected_ids),
                "detail_id_set_exact": not missing and not unexpected,
                "no_duplicate_detail_ids": not actual["details"].get("duplicate_detail_ids"),
                "no_blank_identity_rows": not actual["details"].get("blank_identity_rows"),
                "all_parent_and_visible_values_match_oracle": not mismatches,
            }
            presentation_checks = {
                "identity_columns_hidden_as_requested": bool(actual.get("hidden_identity_columns"))
                and all(actual["hidden_identity_columns"].values()),
            }
            run_result = {
                "run": name,
                "variant": variant,
                "provider_status": meta.get("status"),
                "code_interpreter_calls": meta.get("code_interpreter_calls"),
                "usage": {
                    "input_tokens": meta.get("input_tokens"),
                    "output_tokens": meta.get("output_tokens"),
                    "reasoning_tokens": meta.get("reasoning_tokens"),
                },
                "timings_ms": {
                    "upload": meta.get("upload_latency_ms"),
                    "responses": meta.get("response_latency_ms"),
                    "response_attempt": meta.get("response_attempt_latency_ms"),
                    "download": meta.get("download_latency_ms"),
                    "total_before_cleanup": meta.get("elapsed_before_cleanup_ms"),
                },
                "candidate": {
                    "bytes": actual["candidate_bytes"],
                    "sha256": actual["candidate_sha256"],
                },
                "source_workbook_dimensions": source_dims,
                "output_sheet_names": actual["sheet_names"],
                "orders_sheet_rows": actual.get("orders_sheet_rows"),
                "orders_sheet_columns": actual.get("orders_sheet_columns"),
                "detail_header": actual.get("detail_header"),
                "detail_rows": actual.get("detail_record_count"),
                "hidden_identity_columns": actual.get("hidden_identity_columns"),
                "missing_detail_ids": missing,
                "unexpected_detail_ids": unexpected,
                "duplicate_detail_ids": actual["details"].get("duplicate_detail_ids"),
                "blank_identity_rows": actual["details"].get("blank_identity_rows"),
                "value_mismatch_count": len(mismatches),
                "value_mismatch_examples": mismatches[:20],
                "logical_output_sha256": canonical_hash,
                "row_sequence_sha256": sequence_hash,
                "presentation_sha256": presentation_hash,
                "business_data_checks": checks,
                "presentation_checks": presentation_checks,
                "business_result": "PASS" if all(checks.values()) else "FAIL",
                "result": "PASS" if all(checks.values()) and all(presentation_checks.values()) else "FAIL",
            }
            variant_runs.append(run_result)
            run_results.append(run_result)
        per_variant[variant] = {
            "runs": variant_runs,
            "logical_output_stable": len(logical_hashes) == 3 and len(set(logical_hashes)) == 1,
            "row_sequence_stable": len(sequence_hashes) == 3 and len(set(sequence_hashes)) == 1,
            "presentation_stable": len(presentation_hashes) == 3 and len(set(presentation_hashes)) == 1,
            "logical_output_hashes": logical_hashes,
            "row_sequence_hashes": sequence_hashes,
            "presentation_hashes": presentation_hashes,
        }

    summary = {
        "source_workbook_sha256": source_hash,
        "expected_order_count": oracle["scope"]["order_count"],
        "expected_picking_count": oracle["scope"]["picking_count"],
        "expected_detail_count": len(expected_ids),
        "variant_results": per_variant,
        "cross_variant_logical_output_identical": (
            bool(per_variant["A"]["logical_output_hashes"])
            and bool(per_variant["B"]["logical_output_hashes"])
            and per_variant["A"]["logical_output_hashes"][0]
            == per_variant["B"]["logical_output_hashes"][0]
        ),
        "cross_variant_row_sequence_identical": (
            bool(per_variant["A"]["row_sequence_hashes"])
            and bool(per_variant["B"]["row_sequence_hashes"])
            and per_variant["A"]["row_sequence_hashes"][0]
            == per_variant["B"]["row_sequence_hashes"][0]
        ),
        "all_six_candidates_pass": len(run_results) == 6 and all(
            run.get("result") == "PASS" for run in run_results
        ),
        "all_six_business_data_results_pass": len(run_results) == 6 and all(
            run.get("business_result") == "PASS" for run in run_results
        ),
        "all_required_successful_runs_logically_stable": all(
            per_variant[name]["logical_output_stable"] for name in RUN_MAP
        ),
        "runs": run_results,
    }
    out = ROOT / "oracle_comparison_results.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out.chmod(0o600)
    print(json.dumps({
        "all_six_candidates_pass": summary["all_six_candidates_pass"],
        "A_logically_stable": per_variant["A"]["logical_output_stable"],
        "A_row_sequence_stable": per_variant["A"]["row_sequence_stable"],
        "B_logically_stable": per_variant["B"]["logical_output_stable"],
        "B_row_sequence_stable": per_variant["B"]["row_sequence_stable"],
        "A_presentation_stable": per_variant["A"]["presentation_stable"],
        "B_presentation_stable": per_variant["B"]["presentation_stable"],
        "cross_variant_logical_output_identical": summary["cross_variant_logical_output_identical"],
        "cross_variant_row_sequence_identical": summary["cross_variant_row_sequence_identical"],
        "runs": [{
            "run": run.get("run"),
            "result": run.get("result"),
            "business_result": run.get("business_result"),
            "detail_rows": run.get("detail_rows"),
            "missing": len(run.get("missing_detail_ids", [])),
            "unexpected": len(run.get("unexpected_detail_ids", [])),
            "duplicate": len(run.get("duplicate_detail_ids", [])),
            "mismatch_count": run.get("value_mismatch_count"),
        } for run in run_results],
    }, ensure_ascii=False, indent=2))


verify()
