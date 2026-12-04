"""独立核对 HVR-02 候选工作簿与已封存 Oracle。

参数：无；读取同目录的 Oracle JSON 和通过 Odoo UI 下载的 XLSX。
返回：以 JSON 写出逐行身份、明细值、汇总和 SHA-256 核验结果；不访问 Odoo 或修改业务数据。
"""

from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
import sys

from openpyxl import load_workbook


EVIDENCE_DIR = Path(__file__).parent
ORACLE_PATH = EVIDENCE_DIR / "sales_hvr_oracle.json"
WORKBOOK_PATH = EVIDENCE_DIR / "HVR02_postfix_candidate_v889.xlsx"
PROVIDER_SHA256 = "c39b9f8ec009eef8ea8e3871ceba2cdc62ed889a3a6fdae50dbe0ccfc6a233e1"


def decimal_value(value):
    """把数值标准化至分，供 Excel 与 Oracle 的金额/数量比较。"""
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def main(workbook_path=WORKBOOK_PATH):
    """核对工作簿明细身份与值、分组汇总及 Provider 返回的文件摘要。"""
    oracle = json.loads(ORACLE_PATH.read_text(encoding="utf-8"))
    workbook_path = Path(workbook_path)
    report_path = EVIDENCE_DIR / f"{workbook_path.stem}_oracle_verification.json"
    actual_sha256 = hashlib.sha256(workbook_path.read_bytes()).hexdigest()
    assert actual_sha256 == PROVIDER_SHA256, "下载文件 SHA-256 与 Candidate 回执不一致"

    orders = oracle["target_orders"]
    expected_details = Counter()
    expected_identities = Counter()
    expected_groups = defaultdict(lambda: [Decimal("0"), Decimal("0")])
    for order in orders:
        for line in order["lines"]:
            expected_details[(
                order["number"],
                order["partner_name"],
                order["date"],
                line["product_name"],
                decimal_value(line["quantity"]),
                decimal_value(line["unit_price"]),
                decimal_value(line["subtotal"]),
            )] += 1
            expected_identities[(order["id"], line["id"])] += 1
            group = expected_groups[(order["partner_name"], line["product_name"])]
            group[0] += Decimal(str(line["quantity"]))
            group[1] += Decimal(str(line["subtotal"]))

    book = load_workbook(workbook_path, data_only=False, read_only=False)
    assert book.sheetnames == ["报价及商品明细", "客户商品汇总"], book.sheetnames
    detail = book["报价及商品明细"]
    summary = book["客户商品汇总"]
    detail_headers = [cell.value for cell in detail[1]]
    summary_headers = [cell.value for cell in summary[1]]
    assert detail_headers == [
        "报价编号", "客户", "日期", "商品", "数量", "单价", "未税金额",
        "__office_parent_id", "__office_record_id",
    ], detail_headers
    assert summary_headers == ["客户", "商品", "数量", "未税金额"], summary_headers
    assert detail.column_dimensions["H"].hidden and detail.column_dimensions["I"].hidden

    actual_details = Counter()
    actual_identities = Counter()
    for row in detail.iter_rows(min_row=2, values_only=True):
        actual_details[(
            str(row[0]), str(row[1]), str(row[2])[:10], str(row[3]),
            decimal_value(row[4]), decimal_value(row[5]), decimal_value(row[6]),
        )] += 1
        actual_identities[(int(row[7]), int(row[8]))] += 1

    assert actual_details == expected_details, {
        "missing_detail_rows": sum((expected_details - actual_details).values()),
        "unexpected_detail_rows": sum((actual_details - expected_details).values()),
    }
    assert actual_identities == expected_identities, {
        "missing_identity_pairs": sum((expected_identities - actual_identities).values()),
        "unexpected_identity_pairs": sum((actual_identities - expected_identities).values()),
    }

    actual_groups = Counter()
    for row in summary.iter_rows(min_row=2, values_only=True):
        actual_groups[(str(row[0]), str(row[1]), decimal_value(row[2]), decimal_value(row[3]))] += 1
    expected_group_rows = Counter(
        (customer, product, decimal_value(values[0]), decimal_value(values[1]))
        for (customer, product), values in expected_groups.items()
    )
    assert actual_groups == expected_group_rows, {
        "missing_summary_groups": sum((expected_group_rows - actual_groups).values()),
        "unexpected_summary_groups": sum((actual_groups - expected_group_rows).values()),
    }

    result = {
        "status": "PASS",
        "oracle_database": oracle["database"],
        "thread_id": 2655,
        "candidate_version_id": 889,
        "downloaded_filename": workbook_path.name,
        "candidate_downloaded_sha256": actual_sha256,
        "candidate_size_bytes": workbook_path.stat().st_size,
        "worksheets": book.sheetnames,
        "detail_row_count": sum(actual_details.values()),
        "detail_identity_pair_count": sum(actual_identities.values()),
        "unique_order_count": len({order["id"] for order in orders}),
        "unique_line_identity_count": len({line_id for _order_id, line_id in expected_identities}),
        "summary_group_count": sum(actual_groups.values()),
        "detail_values_match": True,
        "parent_child_identity_pairs_match": True,
        "summary_values_match": True,
        "identity_columns_hidden": True,
        "provider_candidate_sha_match": True,
    }
    book.close()
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else WORKBOOK_PATH)
