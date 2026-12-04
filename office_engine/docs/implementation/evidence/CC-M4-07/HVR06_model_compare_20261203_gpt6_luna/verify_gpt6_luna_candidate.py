"""使用独立 ORM Oracle 检查 GPT-6 Luna Candidate，并分开记录列名差异。"""
import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
ORACLE = Path(__file__).resolve().parents[4] / "verification" / "evidence" / "TV_MultiRoot_HVR06_20261127" / "oracle_raw_source.json"
VERIFIER = ORACLE.parent / "verify_multi_root_outputs.py"
# 原验证器文件末尾会直接执行三次历史 TV 汇总；这里只载入其纯计算函数，避免重跑旧轮次。
verifier_source = VERIFIER.read_text(encoding="utf-8")
runner = "\nverify_all_runs()\n"
if not verifier_source.endswith(runner):
    raise RuntimeError("Oracle helper module entry point changed; refusing to execute it implicitly.")
verifier_namespace = {"__name__": "hvr06_oracle_verifier_helpers"}
exec(compile(verifier_source[:-len(runner)], str(VERIFIER), "exec"), verifier_namespace)
verifier = SimpleNamespace(**verifier_namespace)
oracle = json.loads(ORACLE.read_text(encoding="utf-8"))
expected_details, source_consistency = verifier._expected_detail_rows(oracle)
expected_summary, expected_summary_rows, expected_counts, duplicates = verifier._expected_aggregates(oracle)

candidate = ROOT / "candidate.xlsx"
workbook = load_workbook(candidate, read_only=True, data_only=True)
actual_sheets = workbook.sheetnames
inbound_actual, inbound_meta = verifier._actual_detail_rows(workbook["入库订单明细"])
outbound_actual, outbound_meta = verifier._actual_detail_rows(workbook["出库订单明细"])
sheet = workbook["月度汇总"]
summary_rows = list(sheet.iter_rows(values_only=True))
product_header_row = None
product_header = None
count_header_row = None
count_header = None
for row_number, row in enumerate(summary_rows, start=1):
    positions = verifier._header_indices(row)
    if all(name in positions for name in ("月份", "产品编码", "产品名称", "入库数量", "出库数量")) and ("结余数量" in positions or "结余" in positions):
        product_header_row, product_header = row_number, positions
    if all(name in positions for name in ("入库订单数", "出库订单数")) and "月份" in positions:
        count_header_row, count_header = row_number, positions
if product_header is None or count_header is None:
    raise ValueError("Monthly summary tables could not be identified from visible headers")
balance_label = "结余数量" if "结余数量" in product_header else "结余"
balance_col = product_header[balance_label][0]
product_rows = []
for row in summary_rows[product_header_row:]:
    month = verifier._month_text(row[product_header["月份"][0]] if len(row) > product_header["月份"][0] else None)
    if not month:
        break
    product_rows.append((month, verifier._text(row[product_header["产品编码"][0]]), verifier._text(row[product_header["产品名称"][0]]), verifier._decimal(row[product_header["入库数量"][0]]), verifier._decimal(row[product_header["出库数量"][0]]), verifier._decimal(row[balance_col])))
counts_actual = {}
for row in summary_rows[count_header_row:]:
    month_positions = count_header["月份"]
    month_col = month_positions[1] if len(month_positions) > 1 else month_positions[0]
    month = verifier._month_text(row[month_col] if len(row) > month_col else None)
    if not month:
        continue
    pair = (verifier._integer(row[count_header["入库订单数"][0]]), verifier._integer(row[count_header["出库订单数"][0]]))
    counts_actual[month] = pair
workbook.close()

expected_count_pairs = {month: (counts["inbound"], counts["outbound"]) for month, counts in expected_counts.items()}
detail_diffs = {"inbound": verifier._counter_diff(expected_details["inbound"], inbound_actual), "outbound": verifier._counter_diff(expected_details["outbound"], outbound_actual)}
summary_diff = verifier._counter_diff(expected_summary, Counter(product_rows))
summary_sorted = product_rows == sorted(product_rows, key=lambda row: (row[0], row[1]))
counts_match = counts_actual == expected_count_pairs
exact_balance_header = "结余数量" in product_header
business_data_match = (not any(diff["missing_rows"] or diff["extra_rows"] for diff in detail_diffs.values()) and not summary_diff["missing_rows"] and not summary_diff["extra_rows"] and summary_sorted and counts_match and not source_consistency["inbound_parent_quantity_mismatches"] and not duplicates)
result = {
    "candidate_sha256": verifier._sha256_file(candidate),
    "oracle_source": "TV_MultiRoot_HVR06_20261127/oracle_raw_source.json; not supplied to Agent or Hosted CI",
    "worksheet_names": actual_sheets,
    "expected_worksheet_names": ["月度汇总", "入库订单明细", "出库订单明细"],
    "actual_detail_rows": {"inbound": inbound_meta["row_count"], "outbound": outbound_meta["row_count"]},
    "expected_detail_rows": {"inbound": len(expected_details["inbound"]), "outbound": len(expected_details["outbound"])},
    "detail_diffs": detail_diffs,
    "actual_summary_rows": len(product_rows),
    "expected_summary_rows": len(expected_summary_rows),
    "summary_diff": summary_diff,
    "monthly_summary_sorted": summary_sorted,
    "monthly_order_counts_match": counts_match,
    "actual_monthly_order_counts": {month: list(pair) for month, pair in counts_actual.items()},
    "expected_monthly_order_counts": {month: list(pair) for month, pair in expected_count_pairs.items()},
    "balance_header_actual": balance_label,
    "balance_header_expected": "结余数量",
    "exact_required_header_match": exact_balance_header,
    "source_quantity_consistency": source_consistency,
    "duplicate_visible_product_identities": duplicates,
    "business_values_match_oracle": business_data_match,
    "task_result_status": "PASS" if business_data_match and exact_balance_header else "FAIL",
    "failure_detail": None if business_data_match and exact_balance_header else ("Summary balance column is labeled '结余' instead of the requested '结余数量'." if business_data_match else "Oracle found business data differences; see the row diffs."),
}
result_path = ROOT / "independent_oracle_result.json"
result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
result_path.chmod(0o600)
print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
