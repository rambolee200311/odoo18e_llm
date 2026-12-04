"""独立核对 HVR-04 第二轮的真实 UI 下载文件与第一轮及 ORM Oracle。"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).parent
V1_FILE = ROOT / "HVR04_69_round1_v1287_ui_download.xlsx"
DOWNLOADED_FILE = ROOT / "HVR04_93_round2_v1290_ui_download.xlsx"
V1_ORACLE_FILE = ROOT / "HVR04_61_round1_oracle_thread3666.json"
DETAIL_ORACLE_FILE = ROOT / "HVR04_75_product_detail_oracle_thread3666.json"
RESULT_FILE = ROOT / "HVR04_96_round2_final_download_oracle_20261127.json"
OLD_COLUMNS = ["订单编号", "Ref", "收货地址", "收货城市", "收货邮编"]
DETAIL_COLUMN = "产品明细描述"
ID_COLUMN = "__office_record_id"


def sha256(path: Path) -> str:
    """计算证据文件 SHA-256。"""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_rows(path: Path) -> tuple[list[str], dict[int, dict[str, object]]]:
    """读取首个工作表，以稳定记录 ID 建立逐行映射。"""
    sheet = load_workbook(path, read_only=True, data_only=True).active
    headers = [cell.value for cell in next(sheet.iter_rows(min_row=1, max_row=1))]
    id_index = headers.index(ID_COLUMN)
    rows: dict[int, dict[str, object]] = {}
    for values in sheet.iter_rows(min_row=2, values_only=True):
        if all(value is None for value in values):
            continue
        record_id = int(values[id_index])
        rows[record_id] = dict(zip(headers, values))
    return headers, rows


def detail_pairs(value: object) -> Counter[tuple[str, Decimal]]:
    """将描述列拆为产品名与数量对，不改写产品名本身。"""
    if value in (None, ""):
        return Counter()
    pairs: Counter[tuple[str, Decimal]] = Counter()
    for item in re.split(r"[;；]", str(value)):
        name, quantity = item.rsplit("：", 1)
        pairs[(name, Decimal(quantity.strip()).normalize())] += 1
    return pairs


def source_value_matches(actual: object, expected: object) -> bool:
    """将 Excel 空白单元格与 ORM 空字符串视为相同空值。"""
    if actual in (None, "") and expected in (None, ""):
        return True
    return actual == expected


v1_headers, v1_rows = read_rows(V1_FILE)
v2_headers, v2_rows = read_rows(DOWNLOADED_FILE)
v1_oracle = json.loads(V1_ORACLE_FILE.read_text())
detail_oracle = json.loads(DETAIL_ORACLE_FILE.read_text())
expected_records = {int(record["id"]): record for record in v1_oracle["records"]}
expected_details = {
    int(record["order_id"]): Counter(
        (detail["product_name"], Decimal(str(detail["quantity"])).normalize())
        for detail in record["details"]
    )
    for record in detail_oracle["records"]
}

id_set = set(v2_rows)
expected_id_set = set(expected_records)
missing_ids = sorted(expected_id_set - id_set)
extra_ids = sorted(id_set - expected_id_set)
old_cell_mismatches = []
source_value_mismatches = []
detail_mismatches = []

for record_id in sorted(expected_id_set & id_set):
    first = v1_rows.get(record_id)
    second = v2_rows[record_id]
    oracle = expected_records[record_id]
    for label in OLD_COLUMNS:
        if first is None or first.get(label) != second.get(label):
            old_cell_mismatches.append({"id": record_id, "column": label,
                                        "v1": None if first is None else first.get(label),
                                        "v2": second.get(label)})
        oracle_field = {
            "订单编号": "billno", "Ref": "reference", "收货地址": "delivery_street",
            "收货城市": "delivery_city", "收货邮编": "delivery_zip",
        }[label]
        if not source_value_matches(second.get(label), oracle.get(oracle_field)):
            source_value_mismatches.append({"id": record_id, "column": label,
                                           "actual": second.get(label),
                                           "expected": oracle.get(oracle_field)})
    actual_pairs = detail_pairs(second.get(DETAIL_COLUMN))
    expected_pairs = expected_details.get(record_id, Counter())
    if actual_pairs != expected_pairs:
        detail_mismatches.append({"id": record_id,
                                  "missing_pairs": list((expected_pairs - actual_pairs).elements())[:10],
                                  "extra_pairs": list((actual_pairs - expected_pairs).elements())[:10]})

headers_valid = (v2_headers[:5] == OLD_COLUMNS and DETAIL_COLUMN in v2_headers
                 and ID_COLUMN in v2_headers and len(v2_headers) == 7)
unique_rows = len(v2_rows) == len(id_set)
data_status = "PASS" if all([
    headers_valid, len(v1_rows) == 248, len(v2_rows) == 248, unique_rows,
    not missing_ids, not extra_ids, not old_cell_mismatches,
    not source_value_mismatches, not detail_mismatches,
]) else "FAIL"
v2_workbook = load_workbook(DOWNLOADED_FILE, read_only=False, data_only=True)
v2_sheet = v2_workbook.active
hidden_columns = {
    str(v2_sheet.cell(row=1, column=column).value): bool(
        v2_sheet.column_dimensions[v2_sheet.cell(row=1, column=column).column_letter].hidden
    )
    for column in range(1, v2_sheet.max_column + 1)
}
presentation_status = "FAIL" if hidden_columns.get(DETAIL_COLUMN, True) else "PASS"
status = "PASS" if data_status == "PASS" and presentation_status == "PASS" else "FAIL"

result = {
    "status": status,
    "data_status": data_status,
    "presentation_status": presentation_status,
    "database": "odoo18e_llm",
    "thread_id": 3666,
    "version_id": 1290,
    "downloaded_file": DOWNLOADED_FILE.name,
    "download_source": "Odoo Discuss UI Download button; Browser download event",
    "download_sha256": sha256(DOWNLOADED_FILE),
    "v1_download_sha256": sha256(V1_FILE),
    "v1_oracle_attachment_sha256": v1_oracle["attachment_sha256"],
    "headers": v2_headers,
    "hidden_columns": hidden_columns,
    "v1_rows": len(v1_rows),
    "v2_rows": len(v2_rows),
    "unique_v2_record_ids": len(id_set),
    "expected_orm_record_ids": len(expected_id_set),
    "missing_ids": missing_ids,
    "extra_ids": extra_ids,
    "old_column_cell_mismatches": len(old_cell_mismatches),
    "oracle_source_value_mismatches": len(source_value_mismatches),
    "oracle_detail_lines": detail_oracle["detail_line_count"],
    "details_without_products": detail_oracle["orders_without_product_details"],
    "product_detail_mismatches": len(detail_mismatches),
    "mismatch_samples": {
        "old_cells": old_cell_mismatches[:5],
        "source_values": source_value_mismatches[:5],
        "product_details": detail_mismatches[:5],
    },
}
RESULT_FILE.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(result, ensure_ascii=False, indent=2))
