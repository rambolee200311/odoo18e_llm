"""对版本 1113 的交付数据与 Hosted CI 候选执行独立只读核验。

本脚本仅用于 RCA Shell TV，不是产品导出器，也不修改 Odoo 数据。
输入为重建并通过原 Provider 文件 SHA 对照的 dataset.json，以及版本 1113
保存的 Provider 候选和空白工作簿载体。输出包括缺失记录分析及确定性对照 XLSX。
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook, load_workbook


ROOT = Path(__file__).resolve().parent
DATASET_PATH = ROOT / "dataset.json"
CANDIDATE_PATH = ROOT / "provider_candidate_1113.xlsx"
CONTROL_PATH = ROOT / "shell_tv_control_225_rows.xlsx"
RESULT_PATH = ROOT / "shell_tv_result.json"
PROVIDER_META_PATH = ROOT / "provider_receipt_1113.json"


def sha256_file(path: Path) -> str:
    """计算文件 SHA-256，供复核原始输入和生成结果。"""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def comparable(value):
    """将 Excel 日期、数值和空值转换为可重复比较的表示。"""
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


def value_profile(records: list[dict], field_names: list[str]) -> dict:
    """汇总给定记录字段的空值、文本长度与非 ASCII 特征。"""
    profile = {}
    for name in field_names:
        values = [record.get(name) for record in records]
        text_values = [value for value in values if isinstance(value, str)]
        profile[name] = {
            "empty_count": sum(value in (None, False, "") for value in values),
            "text_count": len(text_values),
            "max_text_length": max((len(value) for value in text_values), default=0),
            "non_ascii_text_count": sum(any(ord(char) > 127 for char in value) for value in text_values),
            "duplicate_nonempty_count": len([v for v, count in Counter(values).items() if v not in (None, False, "") and count > 1]),
        }
    return profile


def distribution(records: list[dict], field_name: str) -> dict[str, int]:
    """返回字段值或文本长度的频数分布，便于发现遗漏数据特征。"""
    values = [record.get(field_name) for record in records]
    if field_name in {"billno", "reference"}:
        values = [len(value) if isinstance(value, str) else "<non-text>" for value in values]
    return {str(key): count for key, count in sorted(Counter(values).items(), key=lambda item: str(item[0]))}


def main() -> None:
    """比对候选身份及值，生成无遗漏的离线对照文件和 JSON 结果。"""
    raw = DATASET_PATH.read_bytes()
    envelope = json.loads(raw)
    dataset = envelope["dataset"]
    projection = envelope["provider_projection"]
    table = dataset["tables"][0]
    worksheet_contract = next(item for item in projection["worksheets"] if item["name"] == table["name"])
    expected_rows = projection["root_rows"]
    expected_by_id = {row["record_id"]: row["fields"] for row in expected_rows}
    columns = table["columns"]
    field_names = list(dataset["root"]["fields"])

    source_sha = sha256_file(DATASET_PATH)
    provider_meta = json.loads(PROVIDER_META_PATH.read_text(encoding="utf-8"))
    provider_expected_sha = provider_meta["provider_dataset_file_sha256"]
    if provider_expected_sha and source_sha != provider_expected_sha:
        raise RuntimeError("Reconstructed dataset SHA does not match version 1113 Provider receipt.")

    candidate_book = load_workbook(CANDIDATE_PATH, read_only=True, data_only=True)
    if table["name"] not in candidate_book.sheetnames:
        raise RuntimeError("The failed Provider candidate is missing its planned worksheet.")
    candidate_sheet = candidate_book[table["name"]]
    candidate_rows = list(candidate_sheet.iter_rows(values_only=True))
    candidate_book.close()
    headers = list(candidate_rows[0])
    identity_index = headers.index("__office_record_id")
    actual_ids = [
        int(row[identity_index])
        for row in candidate_rows[1:]
        if identity_index < len(row) and row[identity_index] not in (None, "")
    ]
    actual_set = set(actual_ids)
    expected_set = set(expected_by_id)
    missing_ids = sorted(expected_set - actual_set)
    extra_ids = sorted(actual_set - expected_set)
    duplicate_ids = sorted(record_id for record_id, count in Counter(actual_ids).items() if count > 1)

    column_indexes = {column["label"]: headers.index(column["label"]) for column in columns}
    output_mismatches = []
    for row in candidate_rows[1:]:
        if identity_index >= len(row) or row[identity_index] in (None, ""):
            continue
        record_id = int(row[identity_index])
        source_values = expected_by_id.get(record_id)
        if source_values is None:
            continue
        for column in columns:
            actual_value = row[column_indexes[column["label"]]]
            expected_value = source_values.get(column["source_field"])
            if comparable(actual_value) != comparable(expected_value):
                output_mismatches.append({
                    "record_id": record_id,
                    "column": column["label"],
                    "actual": str(actual_value),
                    "expected": str(expected_value),
                })

    missing_records = [
        {"record_id": record_id, **expected_by_id[record_id]}
        for record_id in missing_ids
    ]
    present_records = [expected_by_id[record_id] for record_id in sorted(actual_set & expected_set)]
    all_records = [row["fields"] for row in expected_rows]

    control_book = Workbook()
    control_sheet = control_book.active
    control_sheet.title = table["name"]
    output_headers = [column["label"] for column in columns]
    identity_columns = worksheet_contract["identity_columns"]
    output_headers.extend(column["header"] for column in identity_columns)
    control_sheet.append(output_headers)
    for source_row in expected_rows:
        values = [source_row["fields"].get(column["source_field"]) for column in columns]
        values.extend(source_row[column["value_from"]] for column in identity_columns)
        control_sheet.append(values)
    for index, identity_column in enumerate(identity_columns, start=len(columns) + 1):
        if identity_column.get("hidden"):
            control_sheet.column_dimensions[control_sheet.cell(row=1, column=index).column_letter].hidden = True
    control_book.save(CONTROL_PATH)

    check_book = load_workbook(CONTROL_PATH, read_only=True, data_only=True)
    check_sheet = check_book[table["name"]]
    control_data = list(check_sheet.iter_rows(values_only=True))
    control_ids = [int(row[len(columns)]) for row in control_data[1:]]
    check_book.close()

    report = {
        "test": "CC-M4-05 RCA version 1113 independent shell replay",
        "provider_dataset_file": {
            "path": DATASET_PATH.name,
            "bytes": len(raw),
            "sha256": source_sha,
            "receipt_expected_sha256": provider_expected_sha,
            "sha_matches_provider_receipt": source_sha == provider_expected_sha if provider_expected_sha else None,
        },
        "source": {
            "expected_records": len(expected_rows),
            "unique_identity_count": len(expected_set),
            "field_profile": value_profile(all_records, field_names),
        },
        "provider_candidate": {
            "path": CANDIDATE_PATH.name,
            "sha256": sha256_file(CANDIDATE_PATH),
            "nonempty_data_rows": len(actual_ids),
            "unique_identity_count": len(actual_set),
            "missing_count": len(missing_ids),
            "extra_count": len(extra_ids),
            "duplicate_count": len(duplicate_ids),
            "missing_records": missing_records,
            "missing_source_ordinals_1based": [
                index + 1 for index, row in enumerate(expected_rows) if row["record_id"] in set(missing_ids)
            ],
            "missing_by_month": {
                month: count
                for month, count in sorted(Counter(
                    expected_by_id[record_id].get("date", "<missing>")[:7]
                    for record_id in missing_ids
                ).items())
            },
            "extra_ids": extra_ids,
            "duplicate_ids": duplicate_ids,
            "matched_identity_value_mismatch_count": len(output_mismatches),
            "matched_identity_value_mismatches": output_mismatches,
            "present_record_field_profile": value_profile(present_records, field_names),
            "missing_record_field_profile": value_profile([expected_by_id[i] for i in missing_ids], field_names),
            "reference_length_distribution_present": distribution(present_records, "reference"),
            "reference_length_distribution_missing": distribution([expected_by_id[i] for i in missing_ids], "reference"),
            "pallet_value_distribution_present": distribution(present_records, "pallets"),
            "pallet_value_distribution_missing": distribution([expected_by_id[i] for i in missing_ids], "pallets"),
        },
        "independent_shell_control": {
            "path": CONTROL_PATH.name,
            "sha256": sha256_file(CONTROL_PATH),
            "data_rows": len(control_data) - 1,
            "identity_count": len(control_ids),
            "unique_identity_count": len(set(control_ids)),
            "missing_count": len(expected_set - set(control_ids)),
            "extra_count": len(set(control_ids) - expected_set),
            "duplicate_count": len(control_ids) - len(set(control_ids)),
            "matches_source_identity_set": set(control_ids) == expected_set,
        },
        "execution_boundary": {
            "used_provider": False,
            "used_odoo_business_write": False,
            "purpose": "Independent deterministic control only; not a product fix or HVR pass.",
        },
    }
    RESULT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
