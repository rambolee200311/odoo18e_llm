"""使用历史已接受的独立 ORM Oracle 对 Thread 5721 (GPT-5.6 Sol) 候选工作簿做只读业务核验。"""
from __future__ import annotations

import importlib.util
import json
from collections import Counter
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
ORACLE = Path(__file__).resolve().parents[4] / "verification" / "evidence" / "TV_MultiRoot_HVR06_20261127" / "oracle_raw_source.json"
VERIFIER = ORACLE.parent / "verify_multi_root_outputs.py"

spec = importlib.util.spec_from_file_location("hvr06_oracle_verifier", VERIFIER)
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)
oracle = json.loads(ORACLE.read_text(encoding="utf-8"))
expected_details, source_consistency = verifier._expected_detail_rows(oracle)
expected_summary, expected_summary_rows, expected_counts, duplicates = verifier._expected_aggregates(oracle)

candidate = ROOT / "candidate.xlsx"
workbook = load_workbook(candidate, read_only=True, data_only=True)
actual_sheets = workbook.sheetnames
required_sheets = ["月度汇总", "入库订单明细", "出库订单明细"]
if actual_sheets != required_sheets:
    raise ValueError(f"worksheet mismatch: {actual_sheets!r}")
inbound_actual, inbound_meta = verifier._actual_detail_rows(workbook["入库订单明细"])
outbound_actual, outbound_meta = verifier._actual_detail_rows(workbook["出库订单明细"])
summary_actual, summary_ordered, counts_actual = verifier._actual_summary(workbook["月度汇总"])
workbook.close()

detail_diffs = {
    "inbound": verifier._counter_diff(expected_details["inbound"], inbound_actual),
    "outbound": verifier._counter_diff(expected_details["outbound"], outbound_actual),
}
summary_diff = verifier._counter_diff(expected_summary, summary_actual)
summary_sorted = summary_ordered == sorted(summary_ordered, key=lambda row: (row[0], row[1]))
expected_count_pairs = {
    month: (counts["inbound"], counts["outbound"])
    for month, counts in expected_counts.items()
}
counts_match = counts_actual == expected_count_pairs
passed = (
    not any(diff["missing_rows"] or diff["extra_rows"] for diff in detail_diffs.values())
    and not summary_diff["missing_rows"]
    and not summary_diff["extra_rows"]
    and summary_sorted
    and counts_match
    and not source_consistency["inbound_parent_quantity_mismatches"]
    and not duplicates
)
result = {
    "candidate": str(candidate),
    "candidate_sha256": verifier._sha256_file(candidate),
    "candidate_bytes": candidate.stat().st_size,
    "oracle_file": str(ORACLE),
    "oracle_database": oracle["database"],
    "oracle_project": oracle["project_name"],
    "oracle_source": "此前独立 ORM Oracle 快照；未提供给 Provider 或 Hosted CI。",
    "sheet_names": actual_sheets,
    "oracle_counts": {
        "inbound_orders": sum(1 for row in oracle["orders"] if row["direction"] == "inbound"),
        "outbound_orders": sum(1 for row in oracle["orders"] if row["direction"] == "outbound"),
        "inbound_product_rows": len(expected_details["inbound"]),
        "outbound_product_rows": len(expected_details["outbound"]),
        "monthly_summary_rows": len(expected_summary_rows),
        "monthly_order_counts": {month: list(pair) for month, pair in expected_count_pairs.items()},
    },
    "actual_detail_rows": {"inbound": inbound_meta["row_count"], "outbound": outbound_meta["row_count"]},
    "detail_diffs": detail_diffs,
    "actual_summary_rows": len(summary_ordered),
    "summary_diff": summary_diff,
    "summary_sorted_by_month_and_product_code": summary_sorted,
    "monthly_order_counts_match": counts_match,
    "actual_monthly_order_counts": {month: list(pair) for month, pair in counts_actual.items()},
    "source_quantity_consistency": source_consistency,
    "duplicate_visible_product_identities": duplicates,
    "status": "PASS" if passed else "FAIL",
}
path = ROOT / "independent_oracle_result.json"
path.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
path.chmod(0o600)
print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
