"""独立核对 Hosted CI A/B 输出与版本 1113 的 225 条源记录。"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parent
DATASET_PATH = ROOT / "dataset.json"
PROJECTION = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
EXPECTED = PROJECTION["provider_projection"]
WORKSHEET = EXPECTED["worksheets"][0]
SOURCE_ROWS = EXPECTED["root_rows"]
VISIBLE_COLUMNS = WORKSHEET["visible_columns"]
IDENTITY_COLUMN = WORKSHEET["identity_columns"][0]


def sha256_file(path: Path) -> str:
    """计算文件 SHA-256，以绑定比较结果和原始 A/B 工件。"""
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def comparable(value):
    """归一化 Excel 日期和数值类型，保持业务值语义进行逐字段比较。"""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float, Decimal)):
        return Decimal(str(value)).normalize()
    if value in (None, ""):
        return None
    return value


def verify_workbook(label: str) -> dict:
    """按隐藏身份列对照候选工作簿，输出完整性、顺序及源字段差异。"""
    path = ROOT / f"candidate_{label}.xlsx"
    workbook = load_workbook(path, read_only=False, data_only=True)
    expected_sheet = WORKSHEET["name"]
    if expected_sheet not in workbook.sheetnames:
        return {"label": label, "error": "expected_worksheet_missing", "sheetnames": workbook.sheetnames}
    sheet = workbook[expected_sheet]
    all_rows = list(sheet.iter_rows(values_only=True))
    headers = list(all_rows[0]) if all_rows else []
    header_indexes = {str(name): idx for idx, name in enumerate(headers) if name is not None}
    required_headers = [column["label"] for column in VISIBLE_COLUMNS] + [IDENTITY_COLUMN["header"]]
    missing_headers = [name for name in required_headers if name not in header_indexes]
    if missing_headers:
        return {
            "label": label,
            "error": "required_header_missing",
            "missing_headers": missing_headers,
            "headers": headers,
            "data_rows": max(0, len(all_rows) - 1),
        }
    identity_index = header_indexes[IDENTITY_COLUMN["header"]]
    rows = []
    for excel_row, row in enumerate(all_rows[1:], start=2):
        values = list(row)
        if not any(value not in (None, "") for value in values):
            continue
        raw_id = values[identity_index]
        try:
            record_id = int(raw_id)
        except (TypeError, ValueError):
            record_id = raw_id
        rows.append({"excel_row": excel_row, "record_id": record_id, "values": values})
    expected_by_id = {row["record_id"]: row["fields"] for row in SOURCE_ROWS}
    actual_ids = [row["record_id"] for row in rows]
    actual_by_id = {}
    duplicates = []
    for row in rows:
        record_id = row["record_id"]
        if record_id in actual_by_id:
            duplicates.append(record_id)
        actual_by_id[record_id] = row
    missing_ids = [record_id for record_id in expected_by_id if record_id not in actual_by_id]
    extra_ids = [record_id for record_id in actual_by_id if record_id not in expected_by_id]
    mismatches = []
    for record_id, actual in actual_by_id.items():
        source = expected_by_id.get(record_id)
        if source is None:
            continue
        for column in VISIBLE_COLUMNS:
            label_name = column["label"]
            source_field = column["source_field"]
            cell_value = actual["values"][header_indexes[label_name]]
            expected_value = source.get(source_field)
            if comparable(cell_value) != comparable(expected_value):
                mismatches.append({
                    "record_id": record_id,
                    "excel_row": actual["excel_row"],
                    "column": label_name,
                    "source_field": source_field,
                    "expected": expected_value,
                    "actual": cell_value,
                })
    ref_values = [
        row["values"][header_indexes["Ref"]]
        for row in rows
        if row["values"][header_indexes["Ref"]] not in (None, "")
    ]
    expected_order = [row["record_id"] for row in SOURCE_ROWS]
    hidden_state = sheet.column_dimensions[
        sheet.cell(row=1, column=identity_index + 1).column_letter
    ].hidden
    return {
        "label": label,
        "file": path.name,
        "file_bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "worksheet": expected_sheet,
        "headers": headers,
        "rows_including_header": len(all_rows),
        "data_rows": len(rows),
        "unique_identity_count": len(set(actual_ids)),
        "missing_count": len(missing_ids),
        "missing_ids": missing_ids,
        "extra_count": len(extra_ids),
        "extra_ids": extra_ids,
        "duplicate_count": len(duplicates),
        "duplicate_ids": duplicates,
        "field_mismatch_count": len(mismatches),
        "field_mismatches": mismatches,
        "row_order_matches_source": actual_ids == expected_order,
        "identity_column_hidden": hidden_state,
        "ref_count": len(ref_values),
        "ref_length_distribution": dict(sorted(Counter(len(str(value)) for value in ref_values).items())),
    }


def main() -> None:
    """检查 A/B 两个 Provider 候选，并将可复核结果保存在证据目录。"""
    source_refs = [row["fields"]["reference"] for row in SOURCE_ROWS]
    result = {
        "test": "Independent identity and field check of Hosted CI A/B outputs",
        "dataset_sha256": sha256_file(DATASET_PATH),
        "source_record_count": len(SOURCE_ROWS),
        "source_unique_identity_count": len({row["record_id"] for row in SOURCE_ROWS}),
        "source_ref_length_distribution": dict(sorted(Counter(len(str(value)) for value in source_refs).items())),
        "provider_receipt_ref_length_distribution": dict(sorted(Counter(len(str(row["fields"]["reference"])) for row in EXPECTED["root_rows"]).items())),
        "results": [verify_workbook("A"), verify_workbook("B")],
    }
    output = ROOT / "ab_tv_integrity.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n")
    output.chmod(0o600)
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
