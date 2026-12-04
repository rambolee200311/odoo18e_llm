"""独立核对 HVR-04 可见性修正版与已核验的 v1290 工作簿。"""
from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).parent
SOURCE = ROOT / "HVR04_93_round2_v1290_ui_download.xlsx"
FINAL = ROOT / "HVR04_105_v1324_final_ui_download.xlsx"
PRIOR_ORACLE = ROOT / "HVR04_96_round2_final_download_oracle_20261127.json"
OUTPUT = ROOT / "HVR04_106_v1324_final_download_oracle_20261127.json"
DETAIL_HEADER = "产品明细描述"
IDENTITY_HEADER = "__office_record_id"


def sha256(path: Path) -> str:
    """计算本地验收文件的 SHA-256。"""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def workbook_values(path: Path) -> tuple[list[str], list[tuple[object, ...]], object]:
    """读取首个工作表的表头、行值及工作簿对象。"""
    workbook = load_workbook(path, data_only=False, read_only=False)
    sheet = workbook.active
    rows = list(sheet.iter_rows(values_only=True))
    return [str(value) if value is not None else "" for value in rows[0]], rows, workbook


with zipfile.ZipFile(FINAL) as archive:
    archive_integrity = archive.testzip() is None
source_headers, source_rows, source_book = workbook_values(SOURCE)
final_headers, final_rows, final_book = workbook_values(FINAL)
source_sheet = source_book.active
final_sheet = final_book.active

cell_differences = []
for row_index in range(max(len(source_rows), len(final_rows))):
    source_row = source_rows[row_index] if row_index < len(source_rows) else ()
    final_row = final_rows[row_index] if row_index < len(final_rows) else ()
    for column_index in range(max(len(source_row), len(final_row))):
        before = source_row[column_index] if column_index < len(source_row) else None
        after = final_row[column_index] if column_index < len(final_row) else None
        if before != after:
            cell_differences.append({
                "cell": f"{column_index + 1}:{row_index + 1}",
                "source": str(before),
                "final": str(after),
            })

identity_index = final_headers.index(IDENTITY_HEADER)
record_ids = [row[identity_index] for row in final_rows[1:] if any(value is not None for value in row)]
hidden_columns = {
    final_headers[index]: bool(final_sheet.column_dimensions[get_column_letter(index + 1)].hidden)
    for index in range(len(final_headers))
}
source_hidden = {
    source_headers[index]: bool(source_sheet.column_dimensions[get_column_letter(index + 1)].hidden)
    for index in range(len(source_headers))
}
other_visibility_unchanged = all(
    hidden_columns.get(header) == source_hidden.get(header)
    for header in source_headers if header != DETAIL_HEADER
)
prior_oracle = json.loads(PRIOR_ORACLE.read_text())

checks = {
    "xlsx_zip_integrity": archive_integrity,
    "same_sheet_names": source_book.sheetnames == final_book.sheetnames,
    "same_headers": source_headers == final_headers,
    "same_data_row_count": len(source_rows) == len(final_rows) == 249,
    "same_all_cell_values": not cell_differences,
    "248_unique_order_identities": len(record_ids) == len(set(record_ids)) == 248,
    "detail_column_visible": hidden_columns.get(DETAIL_HEADER) is False,
    "internal_identity_column_hidden": hidden_columns.get(IDENTITY_HEADER) is True,
    "other_column_visibility_unchanged": other_visibility_unchanged,
    "source_data_oracle_passed": prior_oracle.get("data_status") == "PASS",
    "candidate_sha_matches_tool_receipt": sha256(FINAL) == "f3c193fd8568b6a5b3f4accd27857803dd6e4de7c2c3613557a6945a32a09d9e",
}
result = {
    "status": "PASS" if all(checks.values()) else "FAIL",
    "thread_id": 3666,
    "source_version_id": 1290,
    "final_version_id": 1324,
    "download_source": "Odoo Discuss attachment Download button via Codex in-app browser",
    "source_file": SOURCE.name,
    "final_file": FINAL.name,
    "source_sha256": sha256(SOURCE),
    "candidate_and_download_sha256": sha256(FINAL),
    "source_candidate_sha256_from_prior_receipt": "5b2b87d9c3e38a3af7b1ee29eb26eabe9152ebba2f5199dc0146225d467dd419",
    "new_candidate_sha256_from_edit_receipt": "f3c193fd8568b6a5b3f4accd27857803dd6e4de7c2c3613557a6945a32a09d9e",
    "worksheet_names": final_book.sheetnames,
    "headers": final_headers,
    "rows_including_header": len(final_rows),
    "record_count": len(record_ids),
    "hidden_columns": hidden_columns,
    "cell_value_difference_count": len(cell_differences),
    "cell_difference_sample": cell_differences[:10],
    "prior_data_oracle": {
        "status": prior_oracle.get("status"),
        "data_status": prior_oracle.get("data_status"),
        "presentation_status": prior_oracle.get("presentation_status"),
    },
    "checks": checks,
}
OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(result, ensure_ascii=False, indent=2))
