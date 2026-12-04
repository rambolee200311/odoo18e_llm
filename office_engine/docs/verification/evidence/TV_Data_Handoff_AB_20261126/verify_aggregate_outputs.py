"""使用本地独立 Oracle 核验六份聚合任务工作簿，不向 Provider 发送 Oracle。"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook


ROOT = Path("office_engine/docs/verification/evidence/TV_Data_Handoff_AB_20261126")
RUN_ROOT = ROOT / "runs_aggregate"
SOURCE_XLSX = ROOT / "input_v2.xlsx"
DATASETS = {
    "A": ROOT / "dataset_A_current_collector.json",
    "B": ROOT / "dataset_B_nested.json",
}
ORACLE_PATH = ROOT / "oracle_expected.json"
SHEET_NAME = "入库订单"
LOCATION_HEADER = "目标位置"
SEPARATOR = "、"
ORIGINAL_COLUMN_COUNT = 7
EXPECTED_ORDER_COUNT = 225


def _sha256(value: bytes) -> str:
    """返回字节内容的 SHA-256。"""
    return hashlib.sha256(value).hexdigest()


def _normalize(value):
    """将 Excel 日期等值转换为可稳定比较的表示。"""
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def _read_sheet(path: Path):
    """读取工作表名称、维度和逐单元格值；仅用于独立 Oracle 核验。"""
    workbook = load_workbook(path, read_only=False, data_only=True)
    names = list(workbook.sheetnames)
    if SHEET_NAME not in names:
        workbook.close()
        raise ValueError(f"工作簿缺少工作表：{SHEET_NAME}")
    sheet = workbook[SHEET_NAME]
    rows = [
        [_normalize(sheet.cell(row, column).value)
         for column in range(1, sheet.max_column + 1)]
        for row in range(1, sheet.max_row + 1)
    ]
    result = {
        "sheet_names": names,
        "max_row": sheet.max_row,
        "max_column": sheet.max_column,
        "rows": rows,
    }
    workbook.close()
    return result


def _make_expected_by_order(oracle, source_rows):
    """按 Oracle 明细原序逐单去重目标位置，并覆盖无明细的订单。"""
    headers = source_rows[0]
    try:
        identity_index = headers.index("__office_record_id")
    except ValueError as exc:
        raise ValueError("源工作簿缺少独立订单身份列") from exc
    order_ids = []
    for row in source_rows[1:]:
        if len(row) <= identity_index or row[identity_index] is None:
            raise ValueError("源工作簿存在缺少订单身份的行")
        order_ids.append(int(row[identity_index]))
    if len(order_ids) != EXPECTED_ORDER_COUNT or len(set(order_ids)) != EXPECTED_ORDER_COUNT:
        raise ValueError("源工作簿身份不是 225 张唯一订单")

    locations = defaultdict(list)
    for detail in oracle["expected_detail_rows"]:
        location = detail.get("target_location")
        if location not in (None, False, ""):
            locations[int(detail["order_id"])].append(str(location))

    expected = {}
    for order_id in order_ids:
        distinct = list(dict.fromkeys(locations.get(order_id, [])))
        expected[order_id] = SEPARATOR.join(distinct)
    return order_ids, expected


def _verify_candidate(run_name, variant, source, source_hash, order_ids, expected):
    """核对单次候选是否保留订单、七个原值并正确增加目标位置列。"""
    run_dir = RUN_ROOT / run_name
    meta_path = run_dir / "run_result.json"
    candidate_path = run_dir / "candidate.xlsx"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    result = {
        "run": run_name,
        "variant": variant,
        "provider_status": meta.get("status", "NO_RUN_RESULT"),
        "provider": {
            key: meta.get(key) for key in (
                "provider_request_id", "provider_response_id", "response_model",
                "response_status", "incomplete_details", "input_tokens", "output_tokens",
                "reasoning_tokens", "code_interpreter_calls", "responses_ms", "upload_ms",
                "download_ms", "elapsed_before_cleanup_ms", "dataset_bytes",
                "dataset_sha256", "input_workbook_sha256", "candidate_bytes",
                "candidate_sha256", "cleanup",
            )
        },
    }
    if not candidate_path.exists():
        result.update({"verification_status": "NO_CANDIDATE", "checks": {}})
        return result

    candidate = _read_sheet(candidate_path)
    candidate_rows = candidate["rows"]
    source_rows = source["rows"]
    header = candidate_rows[0] if candidate_rows else []
    source_header = source_rows[0]
    identity_index = source_header.index("__office_record_id")
    order_mismatches = []
    cell_mismatches = []
    actual_order_ids = []
    if len(candidate_rows) > 1:
        for row_index, row in enumerate(candidate_rows[1:], start=2):
            raw_id = row[identity_index] if len(row) > identity_index else None
            try:
                order_id = int(raw_id)
            except (TypeError, ValueError):
                order_id = None
            actual_order_ids.append(order_id)
            wanted_id = order_ids[row_index - 2] if row_index - 2 < len(order_ids) else None
            if order_id != wanted_id:
                order_mismatches.append({
                    "row": row_index,
                    "expected_order_id": wanted_id,
                    "actual_order_id": order_id,
                })
            wanted_location = expected.get(order_id, None)
            actual_location = row[ORIGINAL_COLUMN_COUNT] if len(row) > ORIGINAL_COLUMN_COUNT else None
            # Excel 将空文本序列化为空单元格；两种空值表示按业务空白等价处理。
            if actual_location in (None, "") and wanted_location == "":
                actual_location = ""
            if actual_location != wanted_location:
                cell_mismatches.append({
                    "row": row_index,
                    "order_id": order_id,
                    "expected_target_location": wanted_location,
                    "actual_target_location": actual_location,
                })

    original_values_preserved = True
    original_value_mismatches = []
    for row_index, source_row in enumerate(source_rows):
        candidate_row = candidate_rows[row_index] if row_index < len(candidate_rows) else []
        for column_index in range(ORIGINAL_COLUMN_COUNT):
            expected_value = source_row[column_index] if column_index < len(source_row) else None
            actual_value = candidate_row[column_index] if column_index < len(candidate_row) else None
            if actual_value != expected_value:
                original_values_preserved = False
                original_value_mismatches.append({
                    "row": row_index + 1,
                    "column": column_index + 1,
                    "expected": expected_value,
                    "actual": actual_value,
                })
                if len(original_value_mismatches) >= 200:
                    break
        if len(original_value_mismatches) >= 200:
            break

    duplicate_order_ids = sorted({
        order_id for order_id in actual_order_ids
        if order_id is not None and actual_order_ids.count(order_id) > 1
    })
    missing_order_ids = sorted(set(order_ids) - set(actual_order_ids))
    unexpected_order_ids = sorted(set(actual_order_ids) - set(order_ids))
    canonical_rows = []
    for row in candidate_rows[1:]:
        canonical_rows.append([
            _normalize(row[index]) if index < len(row) else None
            for index in range(ORIGINAL_COLUMN_COUNT + 1)
        ])
    normalized_business_result_sha256 = _sha256(json.dumps(
        canonical_rows, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8"))
    checks = {
        "candidate_sha256_matches_run_manifest": _sha256(candidate_path.read_bytes()) == meta.get("candidate_sha256"),
        "same_source_v2_workbook_sha": meta.get("input_workbook_sha256") == source_hash,
        "single_original_worksheet_only": candidate["sheet_names"] == [SHEET_NAME],
        "225_order_rows_and_header": candidate["max_row"] == EXPECTED_ORDER_COUNT + 1,
        "exactly_original_seven_plus_one_columns": candidate["max_column"] == ORIGINAL_COLUMN_COUNT + 1,
        "original_seven_headers_preserved": header[:ORIGINAL_COLUMN_COUNT] == source_header[:ORIGINAL_COLUMN_COUNT],
        "new_target_location_header": len(header) > ORIGINAL_COLUMN_COUNT and header[ORIGINAL_COLUMN_COUNT] == LOCATION_HEADER,
        "all_original_seven_columns_and_values_preserved": original_values_preserved,
        "225_unique_order_identities_in_original_order": (
            len(actual_order_ids) == EXPECTED_ORDER_COUNT
            and not duplicate_order_ids
            and not missing_order_ids
            and not unexpected_order_ids
            and not order_mismatches
        ),
        "all_225_target_location_values_match_oracle": not cell_mismatches,
    }
    result.update({
        "verification_status": "PASS" if all(checks.values()) else "FAIL",
        "candidate_sha256": _sha256(candidate_path.read_bytes()),
        "normalized_business_result_sha256": normalized_business_result_sha256,
        "candidate_bytes": candidate_path.stat().st_size,
        "sheet_names": candidate["sheet_names"],
        "dimensions": {"rows_including_header": candidate["max_row"], "columns": candidate["max_column"]},
        "checks": checks,
        "oracle_comparison": {
            "expected_orders": len(order_ids),
            "actual_order_rows": len(actual_order_ids),
            "orders_without_target_locations": sum(not value for value in expected.values()),
            "orders_with_target_locations": sum(bool(value) for value in expected.values()),
            "orders_with_multiple_distinct_target_locations": sum(
                len(value.split(SEPARATOR)) > 1 for value in expected.values() if value
            ),
            "missing_order_ids": missing_order_ids,
            "unexpected_order_ids": unexpected_order_ids,
            "duplicate_order_ids": duplicate_order_ids,
            "order_identity_mismatches": order_mismatches,
            "target_location_mismatch_count": len(cell_mismatches),
            "target_location_mismatches": cell_mismatches,
            "original_cell_mismatch_count": len(original_value_mismatches),
            "original_cell_mismatches": original_value_mismatches,
        },
    })
    return result


def verify_all():
    """逐单核验 A1-A3、B1-B3，并写入隔离的完整比较证据。"""
    source = _read_sheet(SOURCE_XLSX)
    source_hash = _sha256(SOURCE_XLSX.read_bytes())
    oracle = json.loads(ORACLE_PATH.read_text(encoding="utf-8"))
    order_ids, expected = _make_expected_by_order(oracle, source["rows"])
    runs = []
    for variant in ("A", "B"):
        for index in range(1, 4):
            name = f"{variant}{index}"
            runs.append(_verify_candidate(name, variant, source, source_hash, order_ids, expected))

    dataset_hashes = {
        variant: _sha256(path.read_bytes()) for variant, path in DATASETS.items()
    }
    for item in runs:
        item["provider"]["expected_dataset_sha256"] = dataset_hashes[item["variant"]]
        item["provider"]["dataset_sha_matches_selected_variant"] = (
            item["provider"].get("dataset_sha256") == dataset_hashes[item["variant"]]
        )
        if item["verification_status"] == "PASS" and not item["provider"]["dataset_sha_matches_selected_variant"]:
            item["verification_status"] = "FAIL"

    summary = {
        "source_workbook_sha256": source_hash,
        "source_sheet": SHEET_NAME,
        "source_dimensions": {"rows_including_header": source["max_row"], "columns": source["max_column"]},
        "oracle_was_sent_to_provider": False,
        "oracle_source": "独立本地文件 oracle_expected.json；按原始明细顺序逐单去重后比较",
        "concatenation_separator_used_in_test": SEPARATOR,
        "order_count": len(order_ids),
        "oracle_detail_count": len(oracle["expected_detail_rows"]),
        "orders_with_target_locations": sum(bool(value) for value in expected.values()),
        "orders_without_target_locations": sum(not value for value in expected.values()),
        "orders_with_multiple_distinct_target_locations": sum(
            len(value.split(SEPARATOR)) > 1 for value in expected.values() if value
        ),
        "normalized_result_hashes_identical": len({
            item.get("normalized_business_result_sha256") for item in runs
            if item.get("verification_status") == "PASS"
        }) == 1 and all(item.get("verification_status") == "PASS" for item in runs),
        "dataset_sha256": dataset_hashes,
        "run_count": len(runs),
        "pass_count": sum(item["verification_status"] == "PASS" for item in runs),
        "fail_or_unverified_count": sum(item["verification_status"] != "PASS" for item in runs),
        "runs": runs,
    }
    out = ROOT / "aggregate_oracle_comparison.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out.chmod(0o600)
    print(json.dumps({
        "pass_count": summary["pass_count"],
        "fail_or_unverified_count": summary["fail_or_unverified_count"],
        "orders": summary["order_count"],
        "oracle_detail_count": summary["oracle_detail_count"],
        "output": str(out),
    }, ensure_ascii=False))
    return summary


if __name__ == "__main__":
    verify_all()
