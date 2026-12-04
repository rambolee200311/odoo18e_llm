"""用不进入 Provider 输入的独立 Oracle 逐项核对 CC-M4-06 候选工作簿。"""

import argparse
import hashlib
import json
import re
from pathlib import Path
from openpyxl import load_workbook


DEFAULT_ROOT = Path(__file__).resolve().parent


def _normalize(value):
    """将标题文本归一化，以容忍空格和标点差异。"""
    return re.sub(r"[\s_\-：:（）()]+", "", str(value or "")).casefold()


def _find_header(rows, aliases):
    """在前若干行定位包含全部验收列的表头。"""
    for row_index, row in enumerate(rows[:10]):
        normalized = [_normalize(value) for value in row]
        columns = {
            key: next((index for index, value in enumerate(normalized) if value in names), None)
            for key, names in aliases.items()
        }
        if all(index is not None for index in columns.values()):
            return row_index, columns
    return None, None


def _quantity(value):
    """转换工作簿中可比较的数量值。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return value
    return int(value) if float(value).is_integer() else float(value)


def verify(run_index, root, oracle):
    """对指定真实 Provider 候选文件核对输出集合、重复项和实际表结构。"""
    path = root / f"RUN-{run_index:02d}_candidate.xlsx"
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheetnames = list(workbook.sheetnames)
    errors = []
    if set(sheetnames) != {"客户产品汇总", "办公地点"} or len(sheetnames) != 2:
        errors.append("worksheet set differs from the task")

    group_aliases = {
        "customer": {"客户", "客户名称", "customer", "customername"},
        "product_code": {"产品编码", "产品代码", "productcode", "sku", "internalreference"},
        "product_name": {"产品", "产品名称", "productname", "itemname"},
        "quantity": {"订购数量", "订购数量合计", "汇总订购数量", "数量合计", "总订购数量", "数量", "orderedquantity", "totalquantity", "quantity"},
    }
    office_aliases = {
        "office": {"地点", "地点名称", "办公地点", "办公地点名称", "办公室", "分支机构", "地址名称", "location", "office", "officename"},
        "city": {"城市", "所在城市", "city"},
    }
    include_tags = bool(oracle.get("expected_offices") and len(oracle["expected_offices"][0]) >= 3)
    if include_tags:
        office_aliases["tags"] = {"分类标签", "分类", "标签", "类别", "tags", "categories"}
    groups = []
    offices = []
    if "客户产品汇总" in sheetnames:
        rows = list(workbook["客户产品汇总"].iter_rows(values_only=True))
        header_row, columns = _find_header(rows, group_aliases)
        if columns is None:
            errors.append("customer/product summary headers not found")
        else:
            for row in rows[header_row + 1:]:
                if row and any(value is not None for value in row):
                    groups.append([
                        str(row[columns["customer"]] or "").strip(),
                        str(row[columns["product_code"]] or "").strip(),
                        str(row[columns["product_name"]] or "").strip(),
                        _quantity(row[columns["quantity"]]),
                    ])
    if "办公地点" in sheetnames:
        rows = list(workbook["办公地点"].iter_rows(values_only=True))
        header_row, columns = _find_header(rows, office_aliases)
        if columns is None:
            errors.append("office/city headers not found")
        else:
            for row in rows[header_row + 1:]:
                if row and any(value is not None for value in row):
                    offices.append([
                        str(row[columns["office"]] or "").strip(),
                        str(row[columns["city"]] or "").strip(),
                    *([str(row[columns["tags"]] or "").strip()] if include_tags else []),
                ])
    workbook.close()

    expected_groups = sorted(oracle["expected_groups"])
    expected_offices = sorted(oracle["expected_offices"])
    actual_groups = sorted(groups)
    actual_offices = sorted(offices)
    return {
        "run_index": run_index,
        "candidate_file": path.name,
        "candidate_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "sheetnames": sheetnames,
        "summary_row_count": len(actual_groups),
        "office_row_count": len(actual_offices),
        "duplicate_group_rows": len(actual_groups) - len(set(tuple(row) for row in actual_groups)),
        "duplicate_office_rows": len(actual_offices) - len(set(tuple(row) for row in actual_offices)),
        "actual_groups": actual_groups,
        "expected_groups": expected_groups,
        "actual_offices": actual_offices,
        "expected_offices": expected_offices,
        "errors": errors,
        "pass": not errors and actual_groups == expected_groups and actual_offices == expected_offices,
}


def main():
    """按独立证据目录逐项验证工作簿，不访问 Provider 或 Odoo。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--runs", type=int, nargs="+", default=[2, 3])
    args = parser.parse_args()
    root = args.evidence_dir.resolve()
    oracle_path = root / "hidden_oracle.json"
    oracle = json.loads(oracle_path.read_text(encoding="utf-8"))
    results = [verify(index, root, oracle) for index in args.runs]
    output = {
        "oracle_source": str(oracle_path),
        "provider_was_not_called": True,
        "results": results,
    }
    result_path = root / "candidate_oracle_rerun.json"
    result_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    main()
